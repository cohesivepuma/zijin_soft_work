"""Generate editable draw.io navigation maps plus matching SVG exports.

Edges describe the task-② browser evidence, not template inheritance.
"""
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET

OUT = Path(__file__).resolve().parents[1] / 'page-navigation'
FONT = 'Microsoft YaHei, Noto Sans CJK SC, sans-serif'


def graph(name, title, subtitle, width, height, nodes, edges, notes):
    diagram = ET.Element('diagram', name=name, id=name)
    model = ET.SubElement(diagram, 'mxGraphModel', page='1', pageWidth=str(width), pageHeight=str(height))
    root = ET.SubElement(model, 'root')
    ET.SubElement(root, 'mxCell', id='0')
    ET.SubElement(root, 'mxCell', id='1', parent='0')
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L9,5 L0,10" fill="#32618c"/></marker></defs>',
           f'<rect width="{width}" height="{height}" fill="#f8fafc"/>']

    def text(value, x, y, size=20, color='#172b44', anchor='start', bold=False):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" font-weight="{600 if bold else 400}">{escape(value)}</text>')

    def label_cell(id_, value, x, y, w, h, size=20):
        cell = ET.SubElement(root, 'mxCell', id=id_, value=value,
            style=f'text;html=0;align=left;verticalAlign=middle;fontFamily=Microsoft YaHei;fontSize={size};fontColor=#172b44;', vertex='1', parent='1')
        ET.SubElement(cell, 'mxGeometry', x=str(x), y=str(y), width=str(w), height=str(h), **{'as': 'geometry'})

    text(title, 55, 57, 32, bold=True)
    text(subtitle, 55, 96, 18, '#526579')
    label_cell('title', title, 55, 20, width-110, 48, 32)
    label_cell('subtitle', subtitle, 55, 72, width-110, 34, 18)
    for i, (source, target, label, points, label_xy) in enumerate(edges):
        pts = ' '.join(f'{x},{y}' for x,y in points)
        svg.append(f'<polyline points="{pts}" fill="none" stroke="#32618c" stroke-width="2.5" marker-end="url(#arrow)" stroke-linejoin="round"/>')
        lx, ly = label_xy
        lw = len(label)*17+20
        svg.append(f'<rect x="{lx-lw/2}" y="{ly-21}" width="{lw}" height="29" rx="5" fill="#f8fafc"/>')
        text(label, lx, ly, 17, '#32618c', 'middle')
        sx,sy,sw,sh,*_ = nodes[source]
        tx,ty,tw,th,*_ = nodes[target]
        anchors = (f'exitX={(points[0][0]-sx)/sw};exitY={(points[0][1]-sy)/sh};'
                   f'entryX={(points[-1][0]-tx)/tw};entryY={(points[-1][1]-ty)/th};')
        cell = ET.SubElement(root, 'mxCell', id=f'e{i}', value='', source=source, target=target,
            style='edgeStyle=none;rounded=0;endArrow=block;strokeColor=#32618c;strokeWidth=2;'+anchors,
            edge='1', parent='1')
        geom = ET.SubElement(cell, 'mxGeometry', relative='1', **{'as': 'geometry'})
        ET.SubElement(geom, 'mxPoint', x=str(points[0][0]), y=str(points[0][1]), **{'as': 'sourcePoint'})
        ET.SubElement(geom, 'mxPoint', x=str(points[-1][0]), y=str(points[-1][1]), **{'as': 'targetPoint'})
        arr = ET.SubElement(geom, 'Array', **{'as': 'points'})
        for x,y in points[1:-1]:
            ET.SubElement(arr, 'mxPoint', x=str(x), y=str(y))
        label_cell(f'el{i}', label, lx-lw/2, ly-24, lw, 32, 17)

    for id_, (x,y,w,h,lines,primary) in nodes.items():
        fill = '#e8f1fb' if primary else '#ffffff'
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="#9ab3cd" stroke-width="1.5"/>')
        for j,line in enumerate(lines):
            text(line, x+w/2, y+34+j*29, 23 if j==0 else 16, '#172b44' if j==0 else '#526579', 'middle', j==0)
        cell = ET.SubElement(root, 'mxCell', id=id_, value='\n'.join(lines),
            style=f'rounded=1;whiteSpace=wrap;html=0;fillColor={fill};strokeColor=#9ab3cd;fontFamily=Microsoft YaHei;fontSize=18;', vertex='1', parent='1')
        ET.SubElement(cell, 'mxGeometry', x=str(x), y=str(y), width=str(w), height=str(h), **{'as': 'geometry'})
    for i,note in enumerate(notes):
        text(note, 55, height-86+i*28, 17, '#526579')
        label_cell(f'note{i}', note, 55, height-110+i*28, width-110, 30, 17)
    svg.append('</svg>')
    (OUT / f'{name}.svg').write_text('\n'.join(svg), encoding='utf-8')
    return diagram


def main():
    evidence = json.loads((OUT / 'browser-evidence.json').read_text(encoding='utf-8'))
    checked = {(e['from'], e['to']) for e in evidence['transitions'] if e['passed']}
    required = {('home','category'),('home','tag'),('home','archives'),('home','search'),
                ('home','article'),('category','article'),('tag','article'),('archives','article'),
                ('search','article'),('article','home'),('home','login'),('login','register'),
                ('register','login'),('login','forget'),('login','home')}
    assert required <= checked, required-checked
    mxfile = ET.Element('mxfile', host='app.diagrams.net', agent='task-② source generator')
    nodes = {
        'home': (680,150,440,110,['首页 /','IndexView → article_index.html'],True),
        'category': (160,390,330,110,['分类列表','/category/<slug>.html'],False),
        'tag': (545,390,330,110,['标签列表','/tag/<slug>.html'],False),
        'archives': (930,390,330,110,['归档','/archives.html'],False),
        'search': (1315,390,330,110,['搜索结果','/search?q=需求'],False),
        'article': (610,650,580,110,['文章详情','/article/<year>/<month>/<day>/<id>.html','ArticleDetailView → article_detail.html'],True),
    }
    edges = []
    for id_, label, x in [('category','导航分类',325),('tag','文章 / 侧栏标签',710),('archives','导航归档',1095),('search','搜索框提交 GET',1480)]:
        edges.append(('home',id_,label,[(900,260),(900,315),(x,315),(x,390)],(x,363)))
        edges.append((id_,'article','点击文章标题',[(x,500),(x,570),(900,570),(900,650)],(x,544)))
    edges += [('home','article','首页文章标题',[(680,205),(75,205),(75,705),(610,705)],(280,691)),
              ('article','home','点击站点标志返回首页',[(1190,705),(1735,705),(1735,205),(1120,205)],(1460,691))]
    mxfile.append(graph('reading-map','DjangoBlog · 阅读与检索跳转','任务② / 田瑞淼 / 箭头表示已通过浏览器点击或表单提交验证的页面跳转',1800,960,nodes,edges,[
        '列表 → 详情：分类、标签、归档、搜索结果均使用实际文章 URL；详情页还可返回分类和标签（见验证清单）。',
        '首页的移动端菜单 → 分类已验证；六篇主题数据不足十篇，因此未出现分页控件，未宣称分页点击已验证。',
        '底层依据：blog/urls.py、blog/views.py、templates/；完整证据见 route-evidence.json 与 browser-evidence.json。']))
    nodes2 = {
        'home': (100,320,340,110,['首页 /','侧栏登录入口'],True),
        'login': (630,320,340,110,['登录 /login/','LoginView → account/login.html'],True),
        'register': (1190,170,390,110,['注册 /register/','RegisterView → registration_form.html'],False),
        'forget': (1190,520,390,110,['找回密码 /forget_password/','ForgetPasswordView'],False),
    }
    edges2 = [('home','login','侧栏登录',[(440,360),(630,360)],(535,345)),
              ('login','home','返回首页',[(630,410),(440,410)],(535,451)),
              ('login','register','创建账号（HTMX）',[(970,350),(1060,350),(1060,220),(1190,220)],(1100,155)),
              ('register','login','已有账号登录',[(1390,280),(1390,310),(800,310),(800,320)],(1150,297)),
              ('login','forget','找回密码（HTMX）',[(970,400),(1070,400),(1070,575),(1190,575)],(1110,621))]
    mxfile.append(graph('account-map','DjangoBlog · 账号页面与验证边界','实线均为实际点击验证；表单认证、邮件和第三方 OAuth 不属于本次匿名页面验证',1700,870,nodes2,edges2,[
        '登录、注册、找回密码页面均实际截图；为避免发送邮件，本次未提交注册或找回密码表单。',
        '作者页 /author/page_audit.html 与友情链接页 /links.html 已直接访问；不假设首页存在通往它们的入口。',
        '友情链接为空列表：复用任务①原始数据，不为截图添加虚构链接。完整路径和截图见 README.md。']))
    ET.indent(mxfile)
    ET.ElementTree(mxfile).write(OUT/'page-navigation.drawio',encoding='utf-8',xml_declaration=True)
    print('Created editable two-page draw.io file and two SVG exports.')


if __name__ == '__main__':
    main()
