#!/usr/bin/env python3
"""Rebuild the template relationship inventory and editable UML package diagram."""

from __future__ import annotations

import ast
import html
import math
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / "src/DjangoBlog"
TEMPLATES = SOURCE / "templates"
DOC = REPO / "doc"
TAG_FILES = [
    SOURCE / "blog/templatetags/blog_tags.py",
    SOURCE / "blog/templatetags/vite_tags.py",
    SOURCE / "comments/templatetags/comments_tags.py",
    SOURCE / "oauth/templatetags/oauth_tags.py",
]
DIRECTIVE = re.compile(r"{%\s*(extends|include|load)\s+(.+?)\s*%}")
ANY_TAG = re.compile(r"{%\s*([A-Za-z_][A-Za-z_0-9]*)\b[^%]*%}")
COMMENT = re.compile(r"{#.*?#}", re.DOTALL)


def source_link(path: Path, line: int) -> str:
    return f"[`{path.relative_to(SOURCE).as_posix()}:{line}`](../src/DjangoBlog/{path.relative_to(SOURCE).as_posix()}#L{line})"


def collect():
    directives = defaultdict(list)
    invocations = defaultdict(list)
    for path in sorted(TEMPLATES.rglob("*.html")):
        for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = COMMENT.sub("", raw)
            for match in DIRECTIVE.finditer(line):
                directives[match.group(1)].append((path, number, match.group(2).strip()))
            for match in ANY_TAG.finditer(line):
                invocations[match.group(1)].append((path, number))
    registrations = []
    custom = []
    for path in TAG_FILES:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for deco in node.decorator_list:
                target = deco.func if isinstance(deco, ast.Call) else deco
                if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "register" and target.attr in ("simple_tag", "filter", "inclusion_tag"):
                    custom.append((path, deco.lineno, node.name, target.attr))
                if (isinstance(deco, ast.Call) and isinstance(deco.func, ast.Attribute)
                        and deco.func.attr == "inclusion_tag" and deco.args
                        and isinstance(deco.args[0], ast.Constant)):
                    registrations.append((path, deco.lineno, node.name, deco.args[0].value))
    return directives, invocations, registrations, custom


def write_inventory(directives, invocations, registrations, custom):
    base = subprocess.check_output(["git", "rev-parse", "origin/develop"], cwd=REPO, text=True).strip()
    lines = [
        "# DjangoBlog 模板与 Template Tag 关系清单",
        "",
        f"分析基线：课程仓库 `origin/develop` `{base[:12]}`；上游 DjangoBlog 固定提交 `0b253735ff1a86f3940e55286052e31d35d7d680`。",
        "本清单由 `doc/tools/build_template_package_artifacts.py` 扫描 `src/DjangoBlog/templates/` 和四个 tag 库生成。",
        "[可编辑 UML 包图](DjangoBlog-template-packages.drawio) · [导出图片](DjangoBlog-template-packages.png)",
        "",
        "## 包与职责",
        "",
        "| 包 | 职责 |",
        "|---|---|",
        "| `share_layout/` | 主站和账户基布局、导航和页脚；`nav_node.html` 是递归子导航片段。 |",
        "| `blog/` | 文章列表、详情、归档、链接、错误页；`blog/tags/` 是页面局部片段。 |",
        "| `comments/` | 评论列表、评论项和表单；现代版由文章详情页直接包含，旧版片段仍存在。 |",
        "| `account/` | 登录、注册、找回密码、操作结果。 |",
        "| `oauth/` | 邮箱确认、绑定成功、第三方登录图标片段。 |",
        "| `plugins/` | 插件 CSS/JS 片段和文章推荐组件；部分由 Python 插件动态渲染。 |",
        "| `search/` | 搜索页；搜索索引文本模板不参与 HTML 页面继承。 |",
        "| `*/templatetags/` | `blog_tags.py`、`vite_tags.py`、`comments_tags.py`、`oauth_tags.py` 注册标签/过滤器；`accounts/templatetags/` 仅有 `__init__.py`。`load` 是导入依赖，`inclusion_tag` 才会渲染指定片段。 |",
        "",
        "## 关系语义",
        "",
        "- **`«extends»`**：子模板继承基布局。箭头从子模板指向父模板。",
        "- **`«include»`**：模板执行 `{% include %}`，包含另一个片段。箭头从调用方指向被包含片段。",
        "- **`«load»`**：模板加载 tag 库，只建立依赖，不代表渲染片段，也不是继承。",
        "- **`«render»`**：`inclusion_tag` 或插件代码在运行时渲染模板；列出函数与目标片段。",
        "- 条件分支可能使某个 `include`/tag 在特定请求中不执行；下表记录的是源码可达关系。",
        "",
        "## 逐条 `extends`（12 处）",
        "",
        "| 子模板 / 证据 | 父模板 |",
        "|---|---|",
    ]
    for path, number, operand in directives["extends"]:
        target = operand.strip("'\"")
        assert (TEMPLATES / target).exists(), target
        lines.append(f"| {source_link(path, number)} | `{target}` |")
    lines += ["", "## 逐条 `include`（10 处）", "", "| 调用方 / 证据 | 目标 |", "|---|---|"]
    dynamic = {
        "share_layout/nav_node.html": "share_layout/nav_node.html（第 10 行 `with` 赋值，自递归）",
        "comments/tags/comment_item_tree.html": "comments/tags/comment_item_tree.html（第 47 行 `with` 赋值，自递归）",
    }
    for path, number, operand in directives["include"]:
        if operand == "template_name":
            target = dynamic[path.relative_to(TEMPLATES).as_posix()]
        else:
            target = operand.strip("'\"")
            assert (TEMPLATES / target).exists(), target
            target = f"`{target}`"
        lines.append(f"| {source_link(path, number)} | {target} |")
    lines += ["", "## 逐条 `load`（67 处）", "", "内置库 `static`、`cache`、`i18n`、第三方库 `compress` 与项目库均列入；同一模板里的重复加载也保留。", "", "| Tag 库 | 模板 / 证据 |", "|---|---|"]
    by_lib = defaultdict(list)
    for path, number, operand in directives["load"]:
        by_lib[operand].append(source_link(path, number))
    for lib, refs in sorted(by_lib.items()):
        lines.append(f"| `{lib}` | {'，'.join(refs)} |")
    lines += ["", "## `inclusion_tag` 渲染关系", "", "| 注册函数 / 证据 | 渲染片段 | 模板调用 / 证据 |", "|---|---|---|"]
    for path, number, name, target in registrations:
        assert (TEMPLATES / target).exists(), target
        calls = invocations.get(name, [])
        call_text = "，".join(source_link(p, n) for p, n in calls) if calls else "当前 HTML 模板未调用（保留的注册能力）"
        lines.append(f"| `{name}` {source_link(path, number)} | `{target}` | {call_text} |")
    lines += ["", "## 其他项目自定义 tag / filter 调用", "", "下表只列出当前 HTML 模板真正调用的项目自定义函数。注册但未使用的函数可在源码中找到，不能据此推断当前页面渲染关系。", "", "| Tag 库与函数 / 注册证据 | 类型 | 模板调用 / 证据 |", "|---|---|---|"]
    unused = []
    for path, number, name, kind in custom:
        if kind == "inclusion_tag":
            continue
        refs = invocations.get(name, []) if kind == "simple_tag" else []
        if kind == "filter":
            pattern = re.compile(r"\|\s*" + re.escape(name) + r"\b")
            for template_path in sorted(TEMPLATES.rglob("*.html")):
                for line_number, raw in enumerate(template_path.read_text(encoding="utf-8").splitlines(), 1):
                    if pattern.search(COMMENT.sub("", raw)):
                        refs.append((template_path, line_number))
        if refs:
            lines.append(f"| `{path.stem}.{name}` {source_link(path, number)} | `{kind}` | {'，'.join(source_link(p, n) for p, n in refs)} |")
        else:
            unused.append((path, number, name, kind))
    lines += ["", "### 已注册但当前 HTML 未调用", "", "这些函数不应画成当前页面的渲染边。", "", "| 库 / 函数 / 注册证据 | 类型 |", "|---|---|"]
    for path, number, name, kind in unused:
        lines.append(f"| `{path.stem}.{name}` {source_link(path, number)} | `{kind}` |")
    lines += [
        "", "## 其他实际渲染路径与边界", "",
        f"- {source_link(TEMPLATES / 'blog/article_detail.html', 141)} 调用 `render_plugin_widgets 'article_bottom'`；{source_link(SOURCE / 'blog/templatetags/blog_tags.py', 583)} 遍历已加载插件，调用 `render_position_widget`。文章推荐插件在 {source_link(SOURCE / 'plugins/article_recommendation/plugin.py', 53)} 中调用 `render_template('bottom_widget.html', ...)`，最终经 {source_link(SOURCE / 'djangoblog/plugin_manage/base_plugin.py', 150)} 拼成 `plugins/article_recommendation/bottom_widget.html` 并由第 153 行 `render_to_string` 渲染。这是运行时插件调用链，不是 `include` 或继承。",
        f"- {source_link(SOURCE / 'plugins/article_recommendation/plugin.py', 83)} 同样可渲染 `sidebar_widget.html`；当前 `blog/tags/sidebar.html` 没有调用 `render_plugin_widgets 'sidebar'`，因此图中将其标为可用组件而非当前页面的直接依赖。",
        f"- {source_link(TEMPLATES / 'share_layout/base.html', 154)} 与 {source_link(TEMPLATES / 'share_layout/base_account.html', 47)} 调用 `vite_js`；实现见 {source_link(SOURCE / 'blog/templatetags/vite_tags.py', 87)}，读取 manifest 或开发服务器 URL 并生成资源标签，不渲染 Django HTML 片段。",
        f"- {source_link(TEMPLATES / 'blog/article_detail.html', 167)} 和 {source_link(TEMPLATES / 'account/login.html', 147)} 调用 `load_oauth_applications`，其 `inclusion_tag` 指向 `oauth/oauth_applications.html`；仅 `{{% load oauth_tags %}}` 本身不会显示登录入口。",
        f"- `comments_tags.show_comment_item` 注册于 {source_link(SOURCE / 'comments/templatetags/comments_tags.py', 23)}，但当前模板未调用；现代评论页直接 `include` 评论项。虽然两个评论列表都 `load comments_tags`，它们并未调用该库的函数。`nav_node.html` 自递归片段在本基线没有从 `nav.html` 被包含，不能画成导航页的实际调用。",
        "", "## 核对方法", "",
        "在仓库根目录运行 `python3 doc/tools/build_template_package_artifacts.py` 会重新扫描并生成本清单、`.drawio`、`.svg` 与 `.png`。脚本校验所有静态目标存在，固定计数为 12 个 `extends`、10 个 `include` 和 67 个 `load`；数量变化时应重新审查图中的包级摘要关系。PNG 导出需要 Pillow；SVG 和 draw.io 文件只用 Python 标准库生成。",
        "",
    ]
    assert len(directives["extends"]) == 12
    assert len(directives["include"]) == 10
    assert len(directives["load"]) == 67
    (DOC / "DjangoBlog-template-relations.md").write_text("\n".join(lines), encoding="utf-8")


NODES = [
    ("layout", "share_layout / 基布局", "base.html\nbase_account.html", 850, 105, 640, 135, "#dbeafe"),
    ("blog", "blog / 页面", "article_index · article_detail\narticle_archives · links_list · error_page", 80, 370, 530, 155, "#e9d5ff"),
    ("search", "search / 页面", "search.html", 665, 370, 360, 155, "#e9d5ff"),
    ("account", "account / 页面", "login · registration_form\nforget_password · result", 1080, 370, 445, 155, "#e9d5ff"),
    ("oauth", "oauth / 页面与片段", "require_email · bindsuccess\noauth_applications", 1580, 370, 420, 155, "#e9d5ff"),
    ("share", "share_layout / 片段", "nav · footer\nnav_node (递归、当前未调用)", 660, 720, 390, 155, "#dbeafe"),
    ("blogparts", "blog/tags / 片段", "article_info · pagination · sidebar\nbreadcrumb · metas · tag_list", 80, 720, 525, 155, "#fef3c7"),
    ("comments", "comments/tags / 片段", "comment_list_modern → item_modern (recursive)\npost_comment_modern · 旧版片段", 1100, 720, 510, 155, "#fef3c7"),
    ("plugins", "plugins / 片段", "css_includes · js_includes\narticle_recommendation/bottom_widget", 1660, 720, 510, 155, "#fef3c7"),
    ("blogtags", "blog_tags.py", "inclusion_tag · 插件渲染", 80, 1130, 510, 125, "#d1fae5"),
    ("commentstags", "comments_tags.py", "旧版 comment_item inclusion_tag", 650, 1130, 430, 125, "#d1fae5"),
    ("oauthtags", "oauth_tags.py", "oauth_applications inclusion_tag", 1140, 1130, 430, 125, "#d1fae5"),
    ("vitetags", "vite_tags.py", "Vite JS/CSS 资源标签", 1630, 1130, 460, 125, "#d1fae5"),
]
EDGES = [
    ("blog", "layout", "«extends»", "#7c3aed"),
    ("search", "layout", "«extends»", "#7c3aed"),
    ("account", "layout", "«extends»", "#7c3aed"),
    ("oauth", "layout", "«extends»", "#7c3aed"),
    ("layout", "share", "«include» nav/footer", "#2563eb"),
    ("blog", "comments", "«include» detail", "#2563eb"),
    ("blog", "blogtags", "«load»", "#059669"),
    ("search", "blogtags", "«load»", "#059669"),
    ("layout", "blogtags", "«load»", "#059669"),
    ("layout", "vitetags", "«load»", "#059669"),
    ("account", "oauthtags", "«load» login", "#059669"),
    ("blog", "oauthtags", "«load» detail", "#059669"),
    ("comments", "commentstags", "«load»", "#059669"),
    ("blogtags", "blogparts", "«render» inclusion_tag", "#ea580c"),
    ("blogtags", "plugins", "«render» plugin", "#ea580c"),
    ("oauthtags", "oauth", "«render» applications", "#ea580c"),
]


def write_drawio():
    mxfile = ET.Element("mxfile", host="app.diagrams.net", modified="2026-09-28T00:00:00.000Z", agent="Codex", version="24.7.17", type="device")
    diagram = ET.SubElement(mxfile, "diagram", id="template-packages", name="模板包关系")
    model = ET.SubElement(diagram, "mxGraphModel", dx="2400", dy="1450", grid="1", gridSize="10", guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1", pageWidth="2300", pageHeight="1370", math="0", shadow="0")
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    for id_, title, members, x, y, w, h, color in NODES:
        label = html.escape(title) + "<br/><br/>" + html.escape(members).replace("\n", "<br/>")
        cell = ET.SubElement(root, "mxCell", id=id_, value=label, style=f"shape=folder;tabWidth=95;tabHeight=24;html=1;whiteSpace=wrap;rounded=1;fillColor={color};strokeColor=#475569;fontColor=#172033;fontSize=16;align=center;verticalAlign=middle;spacingTop=12;", vertex="1", parent="1")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})
    for i, (a, b, label, color) in enumerate(EDGES):
        cell = ET.SubElement(root, "mxCell", id=f"edge{i}", value=label, style=f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=open;endFill=0;strokeWidth=2;strokeColor={color};fontColor={color};fontSize=13;labelBackgroundColor=#ffffff;", edge="1", parent="1", source=a, target=b)
        ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
    (DOC / "DjangoBlog-template-packages.drawio").write_bytes(ET.tostring(mxfile, encoding="utf-8", xml_declaration=True))


def write_images():
    # SVG retains live text; PNG is the shareable export. Both use the same package model.
    width, height = 2300, 1370
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', '<rect width="100%" height="100%" fill="#f8fafc"/>', '<style>text{font-family:Arial,"Hiragino Sans GB",sans-serif;fill:#172033}.title{font-size:31px;font-weight:bold}.name{font-size:22px;font-weight:bold}.body{font-size:18px}.edge{font-size:16px;font-weight:bold}</style>', '<text x="80" y="58" class="title">DjangoBlog 模板 UML 包关系</text>', '<text x="80" y="90" class="body">箭头从使用方指向目标；精确文件和行号见 DjangoBlog-template-relations.md</text>']
    lookup = {n[0]: n for n in NODES}
    def endpoints(na, nb):
        ax, ay = na[3] + na[5] / 2, na[4] + na[6] / 2
        bx, by = nb[3] + nb[5] / 2, nb[4] + nb[6] / 2
        dx, dy = bx - ax, by - ay
        def border(n, cx, cy, vx, vy):
            scale = min((n[5] / 2 + 3) / abs(vx) if vx else float('inf'), (n[6] / 2 + 3) / abs(vy) if vy else float('inf'))
            return cx + vx * scale, cy + vy * scale
        return border(na, ax, ay, dx, dy), border(nb, bx, by, -dx, -dy)
    colors = sorted({edge[3] for edge in EDGES})
    svg.append('<defs>')
    for color in colors:
        key = color[1:]
        svg.append(f'<marker id="a{key}" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="none" stroke="{color}" stroke-width="1.5"/></marker>')
    svg.append('</defs>')
    for a, b, label, color in EDGES:
        na, nb = lookup[a], lookup[b]
        (ax, ay), (bx, by) = endpoints(na, nb)
        # The editable draw.io file uses orthogonal connectors; this export uses compact straight connectors.
        svg.append(f'<line x1="{ax:.0f}" y1="{ay:.0f}" x2="{bx:.0f}" y2="{by:.0f}" stroke="{color}" stroke-width="2" marker-end="url(#a{color[1:]})"/>')
    for id_, title, members, x, y, w, h, color in NODES:
        svg.extend([f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{color}" stroke="#475569" stroke-width="2"/>', f'<rect x="{x+12}" y="{y-18}" width="150" height="26" rx="5" fill="{color}" stroke="#475569" stroke-width="2"/>', f'<text x="{x+24}" y="{y+43}" class="name">{html.escape(title)}</text>'])
        for j, part in enumerate(members.split("\n")):
            svg.append(f'<text x="{x+24}" y="{y+80+j*30}" class="body">{html.escape(part)}</text>')
    svg.append('<text x="80" y="1320" class="body">extends 紫　include 蓝　load 绿　render 橙；箭头均为依赖方向。</text>')
    svg.append('</svg>')
    (DOC / "DjangoBlog-template-packages.svg").write_text("\n".join(svg), encoding="utf-8")

    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    im = Image.new("RGB", (width, height), "#f8fafc")
    draw = ImageDraw.Draw(im)
    font_path = next((p for p in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if Path(p).exists()), None)
    def font(size):
        return ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()
    draw.text((80, 28), "DjangoBlog 模板 UML 包关系", fill="#172033", font=font(32))
    draw.text((80, 70), "箭头从使用方指向目标；精确文件和行号见 DjangoBlog-template-relations.md", fill="#334155", font=font(18))
    for a, b, _, color in EDGES:
        na, nb = lookup[a], lookup[b]
        raw1, raw2 = endpoints(na, nb)
        p1 = tuple(map(int, raw1))
        p2 = tuple(map(int, raw2))
        draw.line([p1, p2], fill=color, width=3)
        angle = math.atan2(p2[1]-p1[1], p2[0]-p1[0])
        wings = [(p2[0]-16*math.cos(angle+a), p2[1]-16*math.sin(angle+a)) for a in (-0.55, 0.55)]
        draw.line([tuple(map(int, wings[0])), p2, tuple(map(int, wings[1]))], fill=color, width=4)
    for _, title, members, x, y, w, h, color in NODES:
        draw.rounded_rectangle((x, y, x+w, y+h), radius=12, fill=color, outline="#475569", width=2)
        draw.rounded_rectangle((x+12, y-18, x+162, y+8), radius=5, fill=color, outline="#475569", width=2)
        draw.text((x+24, y+20), title, fill="#172033", font=font(22))
        for j, part in enumerate(members.split("\n")):
            draw.text((x+24, y+60+j*30), part, fill="#334155", font=font(17))
    draw.text((80, 1305), "extends 紫　include 蓝　load 绿　render 橙；箭头表示依赖方向。", fill="#334155", font=font(17))
    im.save(DOC / "DjangoBlog-template-packages.png")


if __name__ == "__main__":
    relationships, uses, registered, custom = collect()
    write_inventory(relationships, uses, registered, custom)
    write_drawio()
    write_images()
    print("Generated template relations and UML package diagram")
