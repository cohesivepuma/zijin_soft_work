"""Build the week-3 DjangoBlog model artifacts without executing upstream code.

Usage: python3 doc/tools/build_model_artifacts.py /path/to/DjangoBlog
Requires Pillow for the PNG preview; parsing/XML/SVG use the standard library.
"""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import html
import json
import math
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont


SHA = "0b253735ff1a86f3940e55286052e31d35d7d680"
REPO = "https://github.com/liangliangyy/DjangoBlog"
APPS = ("accounts", "blog", "comments", "oauth", "servermanager")
WIDTH, HEIGHT = 2500, 1980
FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
)


def literal(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values = [literal(item) for item in node.elts]
        return sorted(values, key=str) if isinstance(node, ast.Set) else values
    if isinstance(node, ast.Dict):
        return {literal(k): literal(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -literal(node.operand)
    return ast.unparse(node)


def kwargs(call):
    return {kw.arg: literal(kw.value) for kw in call.keywords if kw.arg}


def field(call, path, line=None):
    result = kwargs(call)
    result["field_type"] = ast.unparse(call.func).split(".")[-1]
    result["source"] = path
    result["line"] = line or call.lineno
    if result["field_type"] in ("ForeignKey", "OneToOneField", "ManyToManyField"):
        result["to"] = result.get("to", literal(call.args[0]) if call.args else None)
    for key in ("null", "blank", "unique", "primary_key"):
        result.setdefault(key, False)
    return result


def source_models(root):
    result, abstracts = {}, {}
    for app in APPS:
        path = f"{app}/models.py"
        tree = ast.parse((root / path).read_text(encoding="utf-8"))
        for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
            bases = [ast.unparse(base) for base in cls.bases]
            if not any(base in ("models.Model", "BaseModel", "AbstractUser") for base in bases):
                continue
            entry = {"name": cls.name, "app": app, "bases": bases,
                     "source": path, "line": cls.lineno, "declared_fields": {}, "meta": {}}
            for node in cls.body:
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                    kind = ast.unparse(node.value.func).split(".")[-1]
                    if (kind.endswith("Field") or kind == "ForeignKey") and isinstance(node.targets[0], ast.Name):
                        name = node.targets[0].id
                        entry["declared_fields"][name] = field(node.value, path, node.lineno)
                if isinstance(node, ast.ClassDef) and node.name == "Meta":
                    entry["meta"] = {item.targets[0].id: literal(item.value)
                                     for item in node.body if isinstance(item, ast.Assign)}
            (abstracts if entry["meta"].get("abstract") else result)[cls.name] = entry
    return result, abstracts


def migration_state(root):
    state, files, operations = {}, [], {}
    for app in APPS:
        for path in sorted((root / app / "migrations").glob("[0-9]*.py")):
            rel = path.relative_to(root).as_posix()
            files.append(rel)
            tree = ast.parse(path.read_text(encoding="utf-8"))
            migration = next(node for node in tree.body
                             if isinstance(node, ast.ClassDef) and node.name == "Migration")
            assignment = next(node for node in migration.body if isinstance(node, ast.Assign)
                              and isinstance(node.targets[0], ast.Name)
                              and node.targets[0].id == "operations")
            for call in assignment.value.elts:
                kind = ast.unparse(call.func).split(".")[-1]
                operations[kind] = operations.get(kind, 0) + 1
                kw = {item.arg: item.value for item in call.keywords}
                if kind == "CreateModel":
                    name = literal(kw["name"])
                    key = f"{app}.{name.lower()}"
                    state[key] = {"name": name, "fields": {}, "options": literal(kw["options"]) if "options" in kw else {}, "indexes": []}
                    for pair in kw["fields"].elts:
                        fname = literal(pair.elts[0])
                        state[key]["fields"][fname] = field(pair.elts[1], rel)
                    continue
                key = f"{app}.{literal(kw.get('model_name', kw.get('name'))).lower()}"
                entry = state[key]
                if kind in ("AddField", "AlterField"):
                    entry["fields"][literal(kw["name"])] = field(kw["field"], rel)
                elif kind == "RemoveField":
                    del entry["fields"][literal(kw["name"])]
                elif kind == "RenameField":
                    entry["fields"][literal(kw["new_name"])] = entry["fields"].pop(literal(kw["old_name"]))
                elif kind == "AlterModelOptions":
                    entry["options"].update(literal(kw["options"]))
                elif kind == "AddIndex":
                    entry["indexes"].append(kwargs(kw["index"]))
                elif kind == "AlterUniqueTogether":
                    entry["options"]["unique_together"] = literal(kw["unique_together"])
                else:
                    raise ValueError(f"Unsupported migration operation: {rel}: {kind}")
    return state, files, operations


def canonical_target(value, app, name, models):
    if value == "self":
        return f"{app}.{name.lower()}"
    if value == "settings.AUTH_USER_MODEL":
        return "accounts.bloguser"
    if value in models:
        return f"{models[value]['app']}.{value.lower()}"
    return str(value).lower()


def analyze(root):
    models, abstracts = source_models(root)
    migrations, files, operations = migration_state(root)
    differences, relationships = [], []
    for name, model in models.items():
        key = f"{model['app']}.{name.lower()}"
        migrated = migrations[key]
        effective = {}
        if "BaseModel" in model["bases"]:
            effective.update(copy.deepcopy(abstracts["BaseModel"]["declared_fields"]))
        if "AbstractUser" in model["bases"]:
            # Project migrations explicitly serialize Django's inherited fields.
            effective.update(copy.deepcopy({k: v for k, v in migrated["fields"].items()
                                           if k not in model["declared_fields"]}))
        effective.update(copy.deepcopy(model["declared_fields"]))
        if not any(item["primary_key"] for item in effective.values()):
            effective = {"id": {"field_type": "BigAutoField", "primary_key": True,
                                "null": False, "blank": False, "unique": False,
                                "source": "djangoblog/settings.py", "line": 448}, **effective}
        model["fields"] = effective
        model["table"] = model["meta"].get("db_table", f"{model['app']}_{name.lower()}")
        model["migration_fields"] = migrated["fields"]
        model["migration_options"] = migrated["options"]
        model["migration_indexes"] = migrated["indexes"]
        if set(effective) != set(migrated["fields"]):
            differences.append({"model": name, "source_only": sorted(set(effective) - set(migrated['fields'])),
                                "migration_only": sorted(set(migrated['fields']) - set(effective))})
        for fname in set(effective) & set(migrated["fields"]):
            source, target = effective[fname], migrated["fields"][fname]
            for attr in ("field_type", "null", "unique", "primary_key", "max_length", "to", "on_delete"):
                a, b = source.get(attr), target.get(attr)
                if attr == "to" and a is not None and b is not None:
                    a = canonical_target(a, model["app"], name, models)
                    b = canonical_target(b, model["app"], name, models)
                if attr == "on_delete" and a and b:
                    a, b = a.split(".")[-1], b.split(".")[-1]
                if a != b:
                    differences.append({"model": name, "field": fname, "attribute": attr, "source": a, "migration": b})
        for fname, item in model["declared_fields"].items():
            if item["field_type"] in ("ForeignKey", "OneToOneField", "ManyToManyField"):
                relationships.append({"model": name, "field": fname,
                                      "target": canonical_target(item["to"], model["app"], name, models),
                                      "kind": item["field_type"], "null": item["null"],
                                      "on_delete": item.get("on_delete", "").split(".")[-1],
                                      "source": item["source"], "line": item["line"]})
    assert len(models) == 13, f"Expected 13 concrete models, got {len(models)}"
    assert len(files) == 20, f"Expected 20 migrations, got {len(files)}"
    assert sum(item["kind"] == "ForeignKey" for item in relationships) == 9
    assert sum(item["kind"] == "ManyToManyField" for item in relationships) == 1
    if differences:
        raise ValueError(f"Source/migration discrepancy: {json.dumps(differences, ensure_ascii=False)}")
    paths = [f"{app}/models.py" for app in APPS] + files + ["djangoblog/settings.py", "requirements.txt"]
    manifest = [{"path": path, "sha256": hashlib.sha256((root / path).read_bytes()).hexdigest(),
                 "url": f"{REPO}/blob/{SHA}/{path}"} for path in paths]
    return {"repository": REPO, "commit": SHA, "analysis_date": "2026-09-15",
            "scope": list(APPS), "concrete_models": models, "abstract_models": abstracts,
            "relationships": relationships, "migration_files": files,
            "migration_operations": operations, "source_manifest": manifest,
            "source_migration_differences": differences}


def short_field(name, item):
    kind = item["field_type"]
    types = {"CharField": "Char", "TextField": "Text", "DateTimeField": "DateTime",
             "BooleanField": "Boolean", "IntegerField": "Integer", "PositiveIntegerField": "PositiveInt",
             "SlugField": "Slug", "EmailField": "Email", "URLField": "URL"}
    if kind in ("ForeignKey", "ManyToManyField"):
        target = item["to"]
        target = "BlogUser" if target == "settings.AUTH_USER_MODEL" else target
        target = "自身" if target == "self" else target
        value = f"{target}{'[*]' if kind == 'ManyToManyField' else ''}"
    else:
        value = types.get(kind, kind)
        if "max_length" in item:
            value += f"({item['max_length']})"
    flags = []
    if item["primary_key"]:
        flags.append("PK")
    if item["unique"]:
        flags.append("UQ")
    if kind == "ForeignKey":
        flags.append("FK")
    if item["null"]:
        flags.append("NULL")
    return f"+ {name} : {value}" + (" {" + ",".join(flags) + "}" if flags else "")


def layout(data):
    models = data["concrete_models"]
    positions = {
        "AbstractUser": (80, 245, 420, 230), "BlogUser": (80, 570, 420, 325),
        "BaseModel": (650, 245, 420, 240), "Article": (650, 640, 420, 450),
        "Category": (1260, 245, 420, 255), "Tag": (1260, 640, 420, 200),
        "OAuthUser": (80, 1160, 420, 350), "Comment": (650, 1250, 420, 305),
        "CommentReaction": (1260, 1250, 420, 255),
        "Links": (1830, 245, 590, 245), "SideBar": (1830, 515, 590, 215),
        "BlogSettings": (1830, 770, 590, 280), "OAuthConfig": (1830, 1075, 590, 280),
        "commands": (1830, 1390, 590, 215), "EmailSendLog": (1830, 1650, 590, 215),
    }
    selected = {
        "BlogUser": ["id", "nickname", "source", "creation_time", "last_modify_time"],
        "Article": list(models["Article"]["declared_fields"]),
        "Category": list(models["Category"]["declared_fields"]),
        "Tag": list(models["Tag"]["declared_fields"]),
        "OAuthUser": ["id", "author", "openid", "nickname", "type", "token", "email", "metadata"],
        "Comment": ["id", "body", "author", "article", "parent_comment", "is_enable"],
        "CommentReaction": ["id", "comment", "user", "reaction_type", "created_at"],
        "Links": ["id", "name", "link", "sequence", "is_enable", "show_type"],
        "SideBar": ["id", "name", "content", "sequence", "is_enable"],
        "BlogSettings": ["id", "site_name", "site_description", "open_site_comment", "comment_need_review", "color_scheme"],
        "OAuthConfig": ["id", "type", "appkey", "appsecret", "callback_url", "is_enable"],
        "commands": ["id", "title", "command", "describe", "creation_time"],
        "EmailSendLog": ["id", "emailto", "title", "content", "send_result"],
    }
    notes = {
        "BaseModel": ["+ save()", "+ get_absolute_url() {abstract}"],
        "BlogUser": ["+ get_absolute_url()"], "Article": ["+ get_absolute_url()", "+ viewed()"],
        "Category": ["+ get_category_tree()"], "Tag": ["+ get_article_count()"],
        "Comment": ["+ get_reactions_summary(user)"],
        "CommentReaction": ["{UQ: comment, user, reaction_type}"],
        "BlogSettings": ["+ clean() : 单例应用校验，非数据库约束"],
        "OAuthConfig": ["+ clean() : type 唯一的应用校验"],
    }
    nodes = []
    for name, pos in positions.items():
        if name == "AbstractUser":
            rows = ["+ username : Char(150) {UQ}", "+ email : Email(254)", "+ password : Char(128)",
                    "+ groups / user_permissions : M2M", "+ is_active / is_staff : Boolean"]
            subtitle, stereotype = "django.contrib.auth · 不独立建表", "«abstract / framework»"
        elif name == "BaseModel":
            rows = [short_field(k, v) for k, v in data["abstract_models"][name]["declared_fields"].items()]
            subtitle, stereotype = "blog · 不独立建表", "«abstract»"
        else:
            rows = [short_field(k, models[name]["fields"][k]) for k in selected[name]]
            subtitle, stereotype = models[name]["table"], "«model»"
        color = "#E8EDF4" if name in ("AbstractUser", "BaseModel") else ("#E7F0FF" if pos[0] < 1800 else "#E9F4EF")
        nodes.append({"id": name, "pos": pos, "rows": rows, "notes": notes.get(name, []),
                      "subtitle": subtitle, "stereotype": stereotype, "color": color})
    # Endpoint coordinates match connected draw.io vertices and SVG/Pillow paths.
    edges = [
        ("inherit_user", "BlogUser", "AbstractUser", [(290,570),(290,475)], True, []),
        ("inherit_article", "Article", "BaseModel", [(860,640),(860,485)], True, []),
        ("inherit_category", "Category", "BaseModel", [(1260,315),(1070,315)], True, []),
        ("inherit_tag", "Tag", "BaseModel", [(1260,695),(1170,695),(1170,410),(1070,410)], True, []),
        ("author_article", "BlogUser", "Article", [(500,720),(650,720)], False,
         [("1",520,697),("0..*",595,697),("author",555,748)]),
        ("category_article", "Category", "Article", [(1680,470),(1740,470),(1740,1035),(1070,1035)], False,
         [("1",1688,494),("0..*",1085,1020),("category",1560,1016)]),
        ("article_tags", "Article", "Tag", [(1070,770),(1260,770)], False,
         [("0..*",1084,754),("0..*",1213,754),("tags",1147,800)]),
        ("article_comments", "Article", "Comment", [(860,1090),(860,1250)], False,
         [("1",877,1113),("0..*",877,1232),("article",876,1173)]),
        ("author_comments", "BlogUser", "Comment", [(500,855),(560,855),(560,1390),(650,1390)], False,
         [("1",518,840),("0..*",595,1376),("author",576,1355)]),
        ("user_reactions", "BlogUser", "CommentReaction", [(430,895),(430,965),(520,965),(520,1650),(1470,1650),(1470,1505)], False,
         [("1",446,927),("0..*",1488,1536),("user",1150,1634)]),
        ("oauth_author", "BlogUser", "OAuthUser", [(180,895),(180,1160)], False,
         [("0..1",130,926),("0..*",130,1142),("author",195,1060)]),
        ("comment_reactions", "Comment", "CommentReaction", [(1070,1365),(1260,1365)], False,
         [("1",1085,1347),("0..*",1215,1347),("comment",1125,1397)]),
        ("category_parent", "Category", "Category", [(1680,340),(1730,340),(1730,435),(1680,435)], False,
         [("0..1",1684,326),("0..*",1684,460),("parent_category",1560,528)]),
        ("comment_parent", "Comment", "Comment", [(650,1470),(604,1470),(604,1525),(650,1525)], False,
         [("0..1",605,1455),("0..*",605,1554),("parent_comment",668,1584)]),
    ]
    return nodes, edges


def validate_layout(data, nodes, edges):
    """Ensure association coverage and no connector passes through another class."""
    represented = {
        ("Article", "author", "accounts.bloguser"),
        ("Article", "category", "blog.category"),
        ("Article", "tags", "blog.tag"),
        ("Category", "parent_category", "blog.category"),
        ("Comment", "author", "accounts.bloguser"),
        ("Comment", "article", "blog.article"),
        ("Comment", "parent_comment", "comments.comment"),
        ("CommentReaction", "comment", "comments.comment"),
        ("CommentReaction", "user", "accounts.bloguser"),
        ("OAuthUser", "author", "accounts.bloguser"),
    }
    actual = {(rel["model"], rel["field"], rel["target"]) for rel in data["relationships"]}
    assert represented == actual, "Diagram does not cover all declared relationships"
    positions = {node["id"]: node["pos"] for node in nodes}
    for ident, source, target, points, inheritance, labels in edges:
        for name, (px, py) in ((source, points[0]), (target, points[-1])):
            x, y, w, h = positions[name]
            on_boundary = ((px in (x, x+w) and y <= py <= y+h)
                           or (py in (y, y+h) and x <= px <= x+w))
            assert on_boundary, f"Edge {ident} anchor is not on {name} boundary"
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            assert x1 == x2 or y1 == y2, f"Non-orthogonal edge: {ident}"
            for node in nodes:
                if node["id"] in (source, target):
                    continue
                x, y, w, h = node["pos"]
                horizontal = y1 == y2 and y < y1 < y+h and max(min(x1,x2),x) < min(max(x1,x2),x+w)
                vertical = x1 == x2 and x < x1 < x+w and max(min(y1,y2),y) < min(max(y1,y2),y+h)
                assert not (horizontal or vertical), f"Edge {ident} crosses class {node['id']}"


def build_images(data, outdir, font_path):
    nodes, edges = layout(data)
    validate_layout(data, nodes, edges)
    root = ET.Element("mxfile", host="app.diagrams.net", version="26.0.0", type="device")
    diagram = ET.SubElement(root, "diagram", id="djangoblog-week3", name="DjangoBlog 数据模型初稿")
    graph = ET.SubElement(diagram, "mxGraphModel", dx="2500", dy="1980", grid="1", gridSize="10",
                          page="1", pageScale="1", pageWidth=str(WIDTH), pageHeight=str(HEIGHT),
                          math="0", shadow="0")
    cells = ET.SubElement(graph, "root")
    ET.SubElement(cells, "mxCell", id="0")
    ET.SubElement(cells, "mxCell", id="1", parent="0")
    scale = 2
    canvas = Image.new("RGB", (WIDTH*scale, HEIGHT*scale), "white")
    draw = ImageDraw.Draw(canvas)
    fonts = {}
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
           '<rect width="100%" height="100%" fill="white"/>']

    def font(size):
        if size not in fonts:
            fonts[size] = ImageFont.truetype(font_path, int(size*scale))
        return fonts[size]

    def text(value, x, baseline, size=18, color="#243247", width=None, ident=None):
        if width is not None and draw.textlength(value, font=font(size))/scale > width:
            raise ValueError(f"Text does not fit: {value}")
        draw.text((x*scale,baseline*scale), value, font=font(size), fill=color, anchor="ls")
        svg.append(f'<text x="{x}" y="{baseline}" fill="{color}" font-size="{size}" font-family="Arial Unicode MS, Noto Sans CJK SC, sans-serif">{html.escape(value)}</text>')
        if ident:
            cell = ET.SubElement(cells, "mxCell", id=ident, value=value,
                                 style=f"text;html=0;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontFamily=Arial Unicode MS;fontSize={size};fontColor={color};",
                                 vertex="1", parent="1")
            ET.SubElement(cell, "mxGeometry", x=str(x), y=str(baseline-size-1), width=str(width or 1000), height=str(size+8), **{"as":"geometry"})

    def line(points, color="#55677F", width=2):
        draw.line([(x*scale,y*scale) for x,y in points], fill=color, width=width*scale, joint="curve")
        svg.append('<polyline points="' + ' '.join(f'{x},{y}' for x,y in points) + f'" fill="none" stroke="{color}" stroke-width="{width}"/>')

    def rectangle(x,y,w,h,fill,outline="#718198"):
        draw.rectangle((x*scale,y*scale,(x+w)*scale,(y+h)*scale), fill=fill, outline=outline, width=2*scale)
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{outline}" stroke-width="2"/>')

    text("DjangoBlog 数据模型 UML 类图 · 第3周初稿",80,75,36,width=2200,ident="title")
    text(f"分析源码：liangliangyy/DjangoBlog  |  commit {SHA}  |  2026-09-15",80,119,19,width=2300,ident="subtitle")
    text("图例：空心三角 = 继承；实线 = 关联；0..1 = 可选单个；0..* = 零到多个；PK / FK / UQ = 主键 / 外键 / 唯一",80,164,19,width=2300,ident="legend")
    text("核心：内容、账号与互动",80,218,23,width=1500,ident="core_title")
    text("辅助模型：配置、展示与运维（无显式外键）",1830,218,23,width=600,ident="aux_title")
    line([(1785,195),(1785,1840)],"#CFD8E4",1)
    positions = {node["id"]: node["pos"] for node in nodes}
    # Edges first: node backgrounds cover no parts of intended paths.
    for ident, source, target, points, inheritance, labels in edges:
        line(points, "#7F8EA1" if inheritance else "#3F638B")
        if inheritance:
            px,py=points[-1]; qx,qy=points[-2]
            angle=math.atan2(py-qy,px-qx)
            triangle=[(px,py),(px-19*math.cos(angle)+9*math.sin(angle),py-19*math.sin(angle)-9*math.cos(angle)),
                      (px-19*math.cos(angle)-9*math.sin(angle),py-19*math.sin(angle)+9*math.cos(angle))]
            draw.polygon([(int(x*scale),int(y*scale)) for x,y in triangle],fill="white",outline="#7F8EA1",width=2*scale)
            svg.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in triangle)+'" fill="white" stroke="#7F8EA1" stroke-width="2"/>')
        sx,sy,sw,sh=positions[source]; tx,ty,tw,th=positions[target]
        exitx,exity=(points[0][0]-sx)/sw,(points[0][1]-sy)/sh
        entryx,entryy=(points[-1][0]-tx)/tw,(points[-1][1]-ty)/th
        style=(f"noEdgeStyle=1;rounded=0;html=1;strokeColor={'#7F8EA1' if inheritance else '#3F638B'};strokeWidth=2;"
               f"endArrow={'block' if inheritance else 'none'};endFill=0;endSize=18;startArrow=none;"
               f"exitX={exitx};exitY={exity};exitDx=0;exitDy=0;entryX={entryx};entryY={entryy};entryDx=0;entryDy=0;")
        cell=ET.SubElement(cells,"mxCell",id=ident,source=source,target=target,style=style,edge="1",parent="1")
        geometry=ET.SubElement(cell,"mxGeometry",relative="1",**{"as":"geometry"})
        if len(points)>2:
            array=ET.SubElement(geometry,"Array",**{"as":"points"})
            for x,y in points[1:-1]: ET.SubElement(array,"mxPoint",x=str(x),y=str(y))
        for i,(value,x,y) in enumerate(labels): text(value,x,y,17,ident=f"{ident}_label_{i}",width=210)
    for node in nodes:
        name=node["id"]; x,y,w,h=node["pos"]
        rectangle(x,y,w,h,"#FFFFFF")
        rectangle(x,y,w,77,node["color"])
        body_size=17 if x>1800 else 18
        rows=node["rows"]; footer=node["notes"]
        if 94+len(rows)*24+(len(footer)*24+13 if footer else 0)>h:
            raise ValueError(f"Class height insufficient: {name}")
        cell=ET.SubElement(cells,"mxCell",id=name,value="",style="rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#718198;strokeWidth=2;",vertex="1",parent="1")
        ET.SubElement(cell,"mxGeometry",x=str(x),y=str(y),width=str(w),height=str(h),**{"as":"geometry"})
        header_value=(f'<div style="font-size:15px">{html.escape(node["stereotype"])}</div>'
                      f'<div style="font-size:25px"><b>{name}</b></div>'
                      f'<div style="font-size:15px">{html.escape(node["subtitle"])}</div>')
        header=ET.SubElement(cells,"mxCell",id=name+"_header",value=header_value,
                             style=f"rounded=0;html=1;align=left;spacingLeft=14;fillColor={node['color']};strokeColor=#718198;strokeWidth=2;fontFamily=Arial Unicode MS;",
                             vertex="1",parent=name)
        ET.SubElement(header,"mxGeometry",width=str(w),height="77",**{"as":"geometry"})
        text(node["stereotype"],x+14,y+20,15,width=w-28)
        text(name,x+14,y+47,25,width=w-28)
        text(node["subtitle"],x+14,y+68,15,width=w-28)
        for i,value in enumerate(rows): text(value,x+14,y+102+i*24,body_size,width=w-28)
        body_value='<div style="line-height:24px">'+'<br/>'.join(html.escape(value) for value in rows)+'</div>'
        body=ET.SubElement(cells,"mxCell",id=name+"_fields",value=body_value,
                           style=f"text;html=1;align=left;verticalAlign=top;spacingLeft=14;spacingTop=6;strokeColor=none;fillColor=none;fontFamily=Arial Unicode MS;fontSize={body_size};",
                           vertex="1",parent=name)
        ET.SubElement(body,"mxGeometry",y="77",width=str(w),height=str(len(rows)*24+20),**{"as":"geometry"})
        if footer:
            split=y+90+len(rows)*24
            line([(x,split),(x+w,split)],"#AAB7C8",1)
            separator=ET.SubElement(cells,"mxCell",id=name+"_separator",value="",
                                    style="shape=line;strokeColor=#AAB7C8;strokeWidth=1;",vertex="1",parent=name)
            ET.SubElement(separator,"mxGeometry",y=str(split-y),width=str(w),height="0",**{"as":"geometry"})
            for i,value in enumerate(footer): text(value,x+14,split+25+i*24,body_size,width=w-28)
            foot=ET.SubElement(cells,"mxCell",id=name+"_methods",value='<br/>'.join(html.escape(v) for v in footer),
                               style=f"text;html=1;align=left;verticalAlign=top;spacingLeft=14;spacingTop=8;strokeColor=none;fillColor=none;fontFamily=Arial Unicode MS;fontSize={body_size};",
                               vertex="1",parent=name)
            ET.SubElement(foot,"mxGeometry",y=str(split-y),width=str(w),height=str(h-(split-y)),**{"as":"geometry"})
    annotations=[
        ("文章—标签：0..* ↔ 0..*；数据库自动生成 blog_article_tags 中间表。",1090,886),
        ("AbstractUser 与 BaseModel 是抽象父类；继承字段进入子类表，不是父类外键。",80,1720),
        ("各模型仅展示主要属性；完整字段、默认值与源码行号见同目录字段清单和分析说明。",80,1758),
        ("OAuthUser.author 可空；分类/评论的父节点可空。其余图中显式外键均必填。",80,1796),
        ("CommentReaction 的 UQ 是三字段组合；同一用户可对同一评论使用不同 reaction_type。",80,1834),
        ("CASCADE 是删除策略，不直接等同 UML 组合。OAuthConfig 与 OAuthUser 之间未声明外键。",80,1872),
        ("范围：13 个具体模型 + 2 个抽象父类；Django 内置 Group / Permission 等框架表不展开。",80,1910),
    ]
    for i,(value,x,y) in enumerate(annotations): text(value,x,y,18,width=WIDTH-x-50,ident=f"annotation_{i}")
    svg.append('</svg>')
    ET.indent(root,space="  ")
    ET.ElementTree(root).write(outdir/"DjangoBlog-model.drawio",encoding="utf-8",xml_declaration=True)
    (outdir/"DjangoBlog-model.svg").write_text('\n'.join(svg),encoding="utf-8")
    canvas.save(outdir/"DjangoBlog-model.png",optimize=True)
    check=ET.parse(outdir/"DjangoBlog-model.drawio")
    ids=[item.get("id") for item in check.iter("mxCell")]
    assert len(ids)==len(set(ids)), "Duplicate draw.io identifiers"
    assert len(list(check.iter("diagram")))==1
    assert sum(item.get("edge")=="1" for item in check.iter("mxCell"))==14
    return {"drawio_class_count":len(nodes),"drawio_association_count":10,"drawio_inheritance_count":4,
            "png_size":[WIDTH*scale,HEIGHT*scale],"text_fit":"passed","xml":"passed"}


def field_document(data):
    lines=["# DjangoBlog 完整字段清单", "", f"源码版本：`{SHA}`。", "",
           "本清单由安全 AST 解析生成；不执行上游 Python 文件。包含继承字段及隐式主键；M2M 是关系字段，不是主表中的单列。",
           "字段集合、类型、可空、唯一、主键、长度、关联目标和删除策略已与20份迁移静态终态核对。BlogUser 的13个框架继承字段取自项目迁移，未独立运行 Django 框架反射；其余110个有效字段从当前源码及主键配置解析。默认值/choices 保留源码表达式，未宣称执行了数据库迁移。", ""]
    for name,model in data["concrete_models"].items():
        lines += [f"## {name} · `{model['table']}`", "",
                  f"源码：[第{model['line']}行]({REPO}/blob/{SHA}/{model['source']}#L{model['line']})；父类：`{', '.join(model['bases'])}`。", "",
                  "| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |",
                  "| --- | --- | --- | --- | --- |"]
        for fname,item in model["fields"].items():
            flags=[flag for key,flag in [("primary_key","PK"),("unique","UNIQUE"),("null","NULL"),("blank","blank=True")] if item.get(key)]
            if item["field_type"] != "ManyToManyField" and not item["null"]:
                flags.insert(0,"NOT NULL")
            if "to" in item:
                flags.append("→ "+canonical_target(item["to"],model["app"],name,data["concrete_models"]))
            if "on_delete" in item: flags.append(item["on_delete"].split(".")[-1])
            kind=item["field_type"]+(f"({item['max_length']})" if "max_length" in item else "")
            default=json.dumps(item.get("default","未设置"),ensure_ascii=False)
            source=f"`{item['source']}:{item['line']}`"
            lines.append(f"| `{fname}` | `{kind}` | {'; '.join(flags) or 'NOT NULL'} | `{default}` | {source} |")
        lines += [""]
    return '\n'.join(lines).rstrip()+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--font",type=Path)
    args=parser.parse_args()
    actual=subprocess.check_output(["git","-C",str(args.upstream),"rev-parse","HEAD"],text=True).strip()
    if actual!=SHA: raise ValueError(f"Expected source revision {SHA}, got {actual}")
    font_path=args.font or next((Path(path) for path in FONT_CANDIDATES if Path(path).is_file()),None)
    if not font_path: raise ValueError("Pass --font pointing to a CJK-capable font")
    args.output.mkdir(parents=True,exist_ok=True)
    data=analyze(args.upstream)
    (args.output/"DjangoBlog-model-inventory.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding="utf-8")
    (args.output/"DjangoBlog-model-fields.md").write_text(field_document(data),encoding="utf-8")
    visual=build_images(data,args.output,str(font_path))
    report={"commit":SHA,"verification":"static analysis; no database connection, no upstream code execution",
            "concrete_model_count":len(data["concrete_models"]),"migration_count":len(data["migration_files"]),
            "source_migration_differences":data["source_migration_differences"],
            "foreign_key_count":9,"many_to_many_count":1,
            "effective_field_count":sum(len(m["fields"]) for m in data["concrete_models"].values()),
            "framework_inherited_fields_from_project_migration":13,
            "diagram_relationship_coverage":"passed","edge_class_intersections":"none",
            "edge_anchors_on_class_boundaries":"passed",**visual}
    (args.output/"DjangoBlog-model-validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
