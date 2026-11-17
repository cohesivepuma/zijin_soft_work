#!/usr/bin/env python3
"""Rebuild the template relationship inventory and editable UML package diagram."""

from __future__ import annotations

import ast
import html
import hashlib
import json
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


def write_inventory(directives, invocations, registrations, custom, provenance, edges):
    lines = [
        "# DjangoBlog 模板与 Template Tag 关系清单",
        "",
        f"实际分析 checkout HEAD：`{provenance['head']}`；源码树：`{provenance['source_tree']}`。",
        f"分析输入 SHA-256：`{provenance['input_sha256']}`；相对 HEAD 的输入修改：`{', '.join(provenance['modified_inputs']) or '无'}`。",
        "输入摘要覆盖所有 HTML 模板、四个 tag 库及文章推荐插件/模板渲染基类，包含文件路径和内容；不把远端分支或上游导入版本当成当前 checkout。上游导入记录见 [源码基线](DjangoBlog-baseline.md)。",
        "本清单由 `doc/tools/build_template_package_artifacts.py` 扫描 `src/DjangoBlog/templates/` 和四个 tag 库生成。",
        "[可编辑 UML 包图](DjangoBlog-template-packages.drawio) · [PNG](DjangoBlog-template-packages.png) · [SVG](DjangoBlog-template-packages.svg)",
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
        f"## 逐条 `extends`（{len(directives['extends'])} 处）",
        "",
        "| 子模板 / 证据 | 父模板 |",
        "|---|---|",
    ]
    for path, number, operand in directives["extends"]:
        target = operand.strip("'\"")
        assert (TEMPLATES / target).exists(), target
        lines.append(f"| {source_link(path, number)} | `{target}` |")
    lines += ["", f"## 逐条 `include`（{len(directives['include'])} 处）", "", "| 调用方 / 证据 | 目标 |", "|---|---|"]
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
    lines += ["", f"## 逐条 `load`（{len(directives['load'])} 处）", "", "内置库 `static`、`cache`、`i18n`、第三方库 `compress` 与项目库均列入；同一模板里的重复加载也保留。", "", "| Tag 库 | 模板 / 证据 |", "|---|---|"]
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
        f"- {source_link(TEMPLATES / 'blog/article_detail.html', 141)} 调用 `render_plugin_widgets 'article_bottom'`；{source_link(SOURCE / 'blog/templatetags/blog_tags.py', 583)} 遍历已加载插件，调用 `render_position_widget`。文章推荐插件在 {source_link(SOURCE / 'plugins/article_recommendation/plugin.py', 81)} 中调用 `render_template('bottom_widget.html', ...)`，最终经 {source_link(SOURCE / 'djangoblog/plugin_manage/base_plugin.py', 150)} 拼成 `plugins/article_recommendation/bottom_widget.html` 并由第 153 行 `render_to_string` 渲染。这是运行时插件调用链，不是 `include` 或继承。",
        f"- {source_link(SOURCE / 'plugins/article_recommendation/plugin.py', 117)} 同样可渲染 `sidebar_widget.html`；当前 `blog/tags/sidebar.html` 没有调用 `render_plugin_widgets 'sidebar'`，因此只在清单记录该能力，不绘制当前页面的渲染边。",
        f"- {source_link(TEMPLATES / 'share_layout/base.html', 154)} 与 {source_link(TEMPLATES / 'share_layout/base_account.html', 47)} 调用 `vite_js`；实现见 {source_link(SOURCE / 'blog/templatetags/vite_tags.py', 87)}，读取 manifest 或开发服务器 URL 并生成资源标签，不渲染 Django HTML 片段。",
        f"- {source_link(TEMPLATES / 'blog/article_detail.html', 167)} 和 {source_link(TEMPLATES / 'account/login.html', 147)} 调用 `load_oauth_applications`，其 `inclusion_tag` 指向 `oauth/oauth_applications.html`；仅 `{{% load oauth_tags %}}` 本身不会显示登录入口。",
        f"- `comments_tags.show_comment_item` 注册于 {source_link(SOURCE / 'comments/templatetags/comments_tags.py', 23)}，但当前模板未调用；现代评论页直接 `include` 评论项。虽然两个评论列表都 `load comments_tags`，它们并未调用该库的函数。`nav_node.html` 自递归片段在本基线没有从 `nav.html` 被包含，不能画成导航页的实际调用。",
        "", "## 核对方法", "",
        "在仓库根目录运行 `python3 doc/tools/build_template_package_artifacts.py` 会重新扫描并生成本清单、`.drawio`、`.svg` 与 `.png`。脚本校验所有静态目标存在，包级 extends/include/项目库 load 由扫描结果聚合；render 仅包含已调用的 inclusion_tag 和经核对的插件调用链。无 origin/develop、无 remote 的 checkout 均可运行。四份产物共享同一关系模型和源码版本信息；图中不展开内置/第三方 load，完整引用在清单中。PNG 导出需要 Pillow 及 Hiragino Sans GB（macOS）或 Noto Sans CJK SC（Linux）字体；缺失时脚本明确报错，不留下静默缺失的 PNG。",
        "",
    ]
    lines += ["## 包图关系摘要", "", "四个分区中的同名包表示同一个包；每条边注明关系及源码出现次数，内部 include 用两份同名包表示自依赖。render 是源码中的条件运行时路径，不表示每次请求必然执行。", "", "| ID | 使用方 | 关系 | 目标 | 源码依据 |", "|---|---|---|---|---|"]
    for edge in edges:
        lines.append(f"| {edge['id']} | `{NAMES[edge['source']]}` | `«{edge['kind']}»` | `{NAMES[edge['target']]}` | {'，'.join(edge['evidence'])} |")
    lines.append("")
    (DOC / "DjangoBlog-template-relations.md").write_text("\n".join(lines), encoding="utf-8")


# A single semantic model feeds the inventory and all three diagram formats.
NAMES = {
    'layout': 'share_layout / 基布局', 'share': 'share_layout / 片段',
    'blog': 'blog / 页面', 'blogparts': 'blog/tags / 片段',
    'search': 'search / 页面', 'account': 'account / 页面',
    'oauth': 'oauth / 页面与片段', 'comments': 'comments/tags / 片段',
    'plugins': 'plugins / 片段', 'blogtags': 'blog_tags.py',
    'commentstags': 'comments_tags.py', 'oauthtags': 'oauth_tags.py',
    'vitetags': 'vite_tags.py',
}
LIBRARIES = dict(zip(('blog_tags', 'comments_tags', 'oauth_tags', 'vite_tags'),
                     ('blogtags', 'commentstags', 'oauthtags', 'vitetags')))
COLORS = {'extends': '#7c3aed', 'include': '#2563eb', 'load': '#047857', 'render': '#c2410c'}


def source_version():
    """Identify actual inputs, even with absent/stale remotes or dirty sources."""
    def git(*args):
        result = subprocess.run(['git', *args], cwd=REPO, text=True, capture_output=True)
        return result.stdout.strip() if result.returncode == 0 else 'unavailable'
    inputs = sorted(set(TEMPLATES.rglob('*.html')) | set(TAG_FILES) | {
        SOURCE / 'plugins/article_recommendation/plugin.py',
        SOURCE / 'djangoblog/plugin_manage/base_plugin.py',
    })
    manifest, modified = [], []
    for path in inputs:
        relative = path.relative_to(REPO).as_posix()
        manifest.append((relative, hashlib.sha256(path.read_bytes()).hexdigest()))
        if git('hash-object', str(path)) != git('rev-parse', f'HEAD:{relative}'):
            modified.append(relative)
    return {
        'head': git('rev-parse', 'HEAD'),
        'source_tree': git('rev-parse', 'HEAD:src/DjangoBlog'),
        'input_sha256': hashlib.sha256(json.dumps(manifest, ensure_ascii=False).encode()).hexdigest(),
        'modified_inputs': modified,
    }


def package(template):
    parts = Path(template).parts
    if parts[0] == 'share_layout':
        return 'layout' if parts[-1] in ('base.html', 'base_account.html') else 'share'
    if parts[:2] == ('blog', 'tags'):
        return 'blogparts'
    return parts[0]


def package_edges(directives, invocations, registrations):
    grouped = defaultdict(list)
    def add(a, b, kind, evidence):
        assert a in NAMES and b in NAMES
        grouped[a, b, kind].append(evidence)
    for kind in ('extends', 'include', 'load'):
        for path, line, operand in directives[kind]:
            a = package(path.relative_to(TEMPLATES))
            if kind == 'load':
                # Django supports both "load lib1 lib2" and "load tag from lib".
                libs = operand.split(' from ')[-1].split()
                for lib in libs:
                    if lib in LIBRARIES:
                        add(a, LIBRARIES[lib], kind, source_link(path, line))
                continue
            if operand == 'template_name':
                # Resolve the local with-binding; both current cases recurse.
                prior = '\n'.join(path.read_text().splitlines()[:line])
                matches = re.findall(r'template_name\s*=\s*[\'"]([^\'"]+)[\'"]', prior)
                if not matches:
                    raise ValueError(f'Unresolved include: {path}:{line}')
                target = matches[-1]
            else:
                match = re.match(r'[\'"]([^\'"]+)[\'"]', operand)
                if not match:
                    raise ValueError(f'Unresolved {kind}: {path}:{line}')
                target = match.group(1)
            assert (TEMPLATES / target).is_file(), target
            add(a, package(target), kind, source_link(path, line))
    for path, line, name, target in registrations:
        calls = invocations.get(name, [])
        if calls:
            add(LIBRARIES[path.stem], package(target), 'render',
                f"`{name}` {source_link(path, line)}（调用：{'，'.join(source_link(p, n) for p, n in calls)}）")
    # The dynamic plugin dispatch is not an inclusion_tag. Keep its evidence
    # explicit instead of interpreting every registered plugin as active.
    if invocations.get('render_plugin_widgets'):
        plugin = SOURCE / 'plugins/article_recommendation/plugin.py'
        tree = ast.parse(plugin.read_text())
        render = next(n for n in ast.walk(tree) if isinstance(n, ast.Call)
                      and isinstance(n.func, ast.Attribute) and n.func.attr == 'render_template'
                      and n.args and isinstance(n.args[0], ast.Constant)
                      and n.args[0].value == 'bottom_widget.html')
        assert (TEMPLATES / 'plugins/article_recommendation/bottom_widget.html').is_file()
        add('blogtags', 'plugins', 'render',
            f"`render_plugin_widgets → render_template` {source_link(plugin, render.lineno)}（需插件启用、article_bottom 与文章条件满足；调用：{'，'.join(source_link(p, n) for p, n in invocations['render_plugin_widgets'])}）")
    return [dict(id=f'R{i:02}', source=a, target=b, kind=kind, evidence=refs)
            for i, ((a, b, kind), refs) in enumerate(sorted(grouped.items(), key=lambda item: (list(COLORS).index(item[0][2]), item[0][0], item[0][1])), 1)]


def write_diagrams(provenance, edges):
    # Fail before writing any output if the required PNG dependency is missing.
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
    width, height = 2300, 1910
    payload = json.dumps({'provenance': provenance, 'edges': edges}, ensure_ascii=False, sort_keys=True)
    mxfile = ET.Element('mxfile', host='app.diagrams.net', type='device', analysis=payload)
    diagram = ET.SubElement(mxfile, 'diagram', id='template-packages', name='模板包关系')
    model = ET.SubElement(diagram, 'mxGraphModel', page='1', pageWidth=str(width), pageHeight=str(height))
    root = ET.SubElement(model, 'root')
    ET.SubElement(root, 'mxCell', id='0')
    ET.SubElement(root, 'mxCell', id='1', parent='0')
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           f'<metadata>{html.escape(payload)}</metadata>', '<rect width="100%" height="100%" fill="#f8fafc"/>',
           '<style>text{font-family:Arial,"Hiragino Sans GB","Noto Sans CJK SC",sans-serif}</style>']
    im = Image.new('RGB', (width, height), '#f8fafc')
    draw = ImageDraw.Draw(im)
    font_path = next((p for p in ('/System/Library/Fonts/Hiragino Sans GB.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if Path(p).exists()), None)
    if not font_path:
        raise RuntimeError('PNG requires a CJK font: Hiragino Sans GB or Noto Sans CJK SC')
    def font(size):
        return ImageFont.truetype(font_path, size)
    def cell(id_, value, x, y, w, h, style):
        c = ET.SubElement(root, 'mxCell', id=id_, value=value, style=style, vertex='1', parent='1')
        ET.SubElement(c, 'mxGeometry', x=str(x), y=str(y), width=str(w), height=str(h), **{'as': 'geometry'})
    def text(id_, value, x, y, size=22, color='#172033'):
        svg.append(f'<text x="{x}" y="{y+size}" font-size="{size}" fill="{color}">{html.escape(value)}</text>')
        draw.text((x, y), value, font=font(size), fill=color)
        cell(id_, value, x, y, width-x-40, size+12,
             f'text;html=0;align=left;verticalAlign=top;fontSize={size};fontColor={color};')
    text('title', 'DjangoBlog 模板 UML 包关系', 60, 28, 36)
    text('subtitle', '四类关系分区；同名包为同一包。箭头从使用方指向目标，R 编号对应关系清单的源码证据。', 60, 86)
    text('scope', '包级摘要仅展开项目 tag 库；内置/第三方 load、未调用的注册能力见清单。', 60, 124, 20)
    panels = [(60, 195), (1190, 195), (60, 760), (1190, 760)]
    descriptions = {'extends': '模板继承基布局', 'include': '模板包含片段（含递归）',
                    'load': '加载 tag 库：仅导入，不等于渲染', 'render': '已调用标签 / 插件的条件运行时渲染'}
    for (kind, color), (x, y) in zip(COLORS.items(), panels):
        text(f'heading-{kind}', f'<<{kind}>>  {descriptions[kind]}', x, y, 26, color)
        selected = [edge for edge in edges if edge['kind'] == kind]
        for row, edge in enumerate(selected):
            ry = y + 76 + row * 94
            for side, key, bx in [('source', 'source', x), ('target', 'target', x+670)]:
                label, id_ = NAMES[edge[key]], edge['id']+'-'+side
                cell(id_, label, bx, ry, 380, 58,
                     f'shape=folder;tabWidth=60;tabHeight=12;whiteSpace=wrap;html=0;fontSize=20;fillColor=#ffffff;strokeColor={color};')
                svg.append(f'<g id="{id_}"><path d="M{bx},{ry+58} V{ry} H{bx+92} V{ry+12} H{bx+380} V{ry+58} Z" fill="white" stroke="{color}" stroke-width="2"/><text x="{bx+16}" y="{ry+40}" font-size="20" fill="#172033">{html.escape(label)}</text></g>')
                draw.polygon([(bx,ry+58),(bx,ry),(bx+92,ry),(bx+92,ry+12),(bx+380,ry+12),(bx+380,ry+58)], fill='white', outline=color, width=2)
                draw.text((bx+16,ry+20), label, font=font(20), fill='#172033')
            ax, bx, cy = x+386, x+664, ry+36
            label = f"{edge['id']} <<{kind}>> ({len(edge['evidence'])})"
            c = ET.SubElement(root, 'mxCell', id=edge['id'], value=label, edge='1', parent='1',
                source=edge['id']+'-source', target=edge['id']+'-target',
                style=f'endArrow=open;endFill=0;dashed=1;strokeColor={color};fontColor={color};fontSize=16;labelBackgroundColor=#f8fafc;')
            ET.SubElement(c, 'mxGeometry', relative='1', **{'as': 'geometry'})
            svg.append(f'<g id="{edge["id"]}" data-source="{edge["source"]}" data-target="{edge["target"]}" data-kind="{kind}"><path d="M{ax},{cy} H{bx} M{bx-12},{cy-7} L{bx},{cy} L{bx-12},{cy+7}" fill="none" stroke="{color}" stroke-width="2"/><text x="{ax+6}" y="{cy-14}" font-size="17" fill="{color}">{html.escape(label)}</text></g>')
            draw.line((ax,cy,bx,cy), fill=color, width=2)
            draw.line([(bx-12,cy-7),(bx,cy),(bx-12,cy+7)], fill=color, width=2)
            draw.text((ax+6,cy-36), label, font=font(17), fill=color)
    for i, note in enumerate([
        'render 边合并同一 tag 库到片段包的多条路径。',
        'blog_tags → plugins 包含 inclusion_tag 与动态插件渲染。',
        'comments_tags.show_comment_item 未调用，不绘制 render。',
        'Vite 标签只生成资源标签，不绘制模板 render。',
        '自递归 include 是源码关系，不表示该片段被页面入口调用。',
        '括号数字为聚合的源码关系数；精确路径见 R 编号。',
    ]):
        text(f'note-{i}', note, 1190, 1190+i*42, 20)
    text('revision', f"分析 HEAD: {provenance['head']}  |  输入修改: {len(provenance['modified_inputs'])}", 60, 1770, 20)
    text('fingerprint', f"输入 SHA-256: {provenance['input_sha256']}", 60, 1810, 20)
    text('footer', '来源：src/DjangoBlog；模板级证据与职责说明：DjangoBlog-template-relations.md', 60, 1850, 20)
    svg.append('</svg>')
    (DOC / 'DjangoBlog-template-packages.drawio').write_bytes(ET.tostring(mxfile, encoding='utf-8', xml_declaration=True))
    (DOC / 'DjangoBlog-template-packages.svg').write_text('\n'.join(svg), encoding='utf-8')
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text('analysis', payload)
    im.save(DOC / 'DjangoBlog-template-packages.png', pnginfo=metadata)


if __name__ == '__main__':
    relationships, uses, registered, custom = collect()
    provenance = source_version()
    edges = package_edges(relationships, uses, registered)
    write_diagrams(provenance, edges)
    write_inventory(relationships, uses, registered, custom, provenance, edges)
    print(f"Generated four artifacts: {len(edges)} package edges; "
          f"directives: { {k: len(v) for k, v in relationships.items()} }")
