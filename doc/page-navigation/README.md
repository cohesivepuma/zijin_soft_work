# 第 4 周《界面设计说明书》

DjangoBlog · 任务②：界面截图、路由映射与页面跳转

负责人：田瑞淼（2315302527，计科五班）。对应 [Issue #7](https://github.com/cohesivepuma/zijin_soft_work/issues/7)。

> 文档整理日期：2026-11-16；截图及运行验证日期：2026-09-28。本文复用既有实测证据，本次只进行资料、源码映射、链接及记录一致性核对，未重新运行应用，也未重新截取页面。第 4 周为课程交付阶段名称，不代表本次编辑日期。

本次实际启动 Django 服务，使用浏览器访问 **11 个代表性页面**，保存 **12 张页面截图**（含移动端菜单），完成 **18 条点击或搜索表单跳转检查**。页面均返回 HTTP 200；浏览器采集到的本地 CSS/JS 等资源无失败响应，未捕获 JavaScript 异常；另行检查发现站点图标 `/favicon.ico` 返回 404。每个结论的原始记录见 [路由及渲染证据](route-evidence.json) 和 [浏览器证据](browser-evidence.json)。

## 1. 版本、输入与运行范围

| 项目 | 本次实际使用 |
| --- | --- |
| 团队基线 | `develop` 提交 `d18916fe6141fcd846a47f9e169bcd56ed88c01e` |
| 上游源码 | DjangoBlog `0b253735ff1a86f3940e55286052e31d35d7d680`，见 [基线说明](../DjangoBlog-baseline.md) |
| 内容数据 | 蒋军的任务① [PR #12](https://github.com/cohesivepuma/zijin_soft_work/pull/12)，固定提交 `d886ca5da0ceb442da8ad3e3d0608156d2072225` 中的 `load_theme_data.py` |
| 系统与运行时 | Windows、Python 3.12.4、Django 5.2.17、Node.js 24.11.1 |
| 浏览器与工具 | Chrome 154.0.8037.57、Playwright 1.62.1；导图 PNG 用 sharp 0.35.4 导出 |
| 数据库与搜索 | 仓库外独立 SQLite 数据库、Whoosh 搜索索引；不是任务①的 MySQL 环境 |
| 数据量 | 3 个分类、7 个标签、6 篇已发布文章；重复导入新增数为 0/0/0 |
| 实测时间 | 2026-09-28；浏览器记录保存 UTC 时间 |
| 本地服务 | `http://127.0.0.1:8765`，仅监听回环地址 |
| 截图视口 | 桌面 1440 × 960，移动端 390 × 844；PNG 为整页截图 |

原实测时任务①尚未合入 `develop`，因此这里只读取该固定提交的导入命令到仓库外运行，**没有把他人的代码或提交合入本任务分支**。导入命令的 SHA-256、数据来源及数量写入路由证据。仅额外设置站点显示名和不可登录的本地测试作者 `page_audit`，未新增文章或修改六篇文章正文。

运行原有路由、视图、模板和前端构建，未修改 `src/`。验证配置独立放在 [page_audit_settings.py](../tools/page_audit_settings.py)：以 SQLite 避免访问已有 MySQL 数据；启用上游已有 `TESTING` 分支，防止保存演示数据时向搜索引擎发送通知；邮件保存在内存中。本次是页面与跳转验证，不代表 MySQL、邮件、OAuth 或生产部署已验证。

## 2. 界面目标、页面用途与实现映射

### 2.1 使用对象与界面组织

本说明书面向课程评审、团队开发者和任务④文档编写者。界面的主要使用对象是匿名读者：通过首页、分类、标签、归档或关键词找到文章，阅读正文，再返回列表继续浏览。账号相关页面提供后续登录和注册的入口，本次没有验证身份认证是否成功。

内容页采用共享的顶部站点标志、分类导航、搜索框、正文区域、桌面侧栏和页脚。文章列表以标题、摘要、分类和标签组织信息，详情页以标题与正文为核心；账号页使用独立居中的表单布局。移动端用可展开菜单承载导航。这里描述的是原项目实际呈现，不宣称重新设计或开发了这些页面。

输入与反馈：搜索框通过 GET 参数 `q` 提交关键词；分类和标签通过链接中的 slug 确定筛选条件；标题链接进入文章详情；站点标志返回首页。友情链接为空时展示实际的 0 条结果。表单字段、校验文案和账号流程只按截图及源码说明，不把页面打开成功等同于业务流程成功。

### 2.2 页面与截图索引

以下路径是本次数据集的真实访问路径。模板名称相对 `src/DjangoBlog/templates/`；动态 URL 应使用模型的 `get_absolute_url()` 获取，不要在业务代码中硬编码示例 ID。

| 图号、页面与原始截图 | 页面用途及验证范围 | 实测 URL | 视图 | 实际渲染的主模板 |
| --- | --- | --- | --- | --- |
| [图01 首页](screenshots/home.png) | 展示最新文章摘要和分类、标签、搜索入口，帮助读者选择内容。 | `/` | `blog.views.IndexView` | `blog/article_index.html` |
| [图02 分类](screenshots/category.png) | 按“需求与设计”筛选文章，便于浏览同一主题；本数据集显示 2 篇。 | `/category/xu-qiu-yu-she-ji.html` | `blog.views.CategoryDetailView` | `blog/article_index.html` |
| [图03 标签](screenshots/tag.png) | 按“用户故事”标签筛选相关文章；本数据集显示 1 篇。 | `/tag/yong-hu-gu-shi.html` | `blog.views.TagDetailView` | `blog/article_index.html` |
| [图04 详情](screenshots/article.png) | 阅读文章正文，查看分类、标签及评论登录入口，并返回列表或首页。 | `/article/2026/9/28/1.html` | `blog.views.ArticleDetailView` | `blog/article_detail.html` |
| [图05 作者](screenshots/author.png) | 集中展示测试作者 page_audit 的 6 篇文章；本次通过地址直接访问。 | `/author/page_audit.html` | `blog.views.AuthorDetailView` | `blog/article_index.html` |
| [图06 归档](screenshots/archives.png) | 按年份、月份组织文章，点击标题进入详情。 | `/archives.html` | `blog.views.ArchivesView` | `blog/article_archives.html` |
| [图07 友情链接](screenshots/links.png) | 展示已启用的友链；本数据集为空列表，仅核验展示，不验证外链跳转。 | `/links.html` | `blog.views.LinkListView` | `blog/links_list.html` |
| [图08 搜索](screenshots/search.png) | 接收关键词 q 并展示匹配文章及高亮；“需求”返回 1 张文章卡片。 | `/search?q=需求` | 工厂函数包装 `blog.views.EsSearchView` | `search/search.html` |
| [图09 登录](screenshots/login.png) | 提供用户名、密码输入及注册、找回密码入口；仅验证展示与页面导航。 | `/login/` | `accounts.views.LoginView` | `account/login.html` |
| [图10 注册](screenshots/register.png) | 提供注册信息填写界面及返回登录入口；未提交注册或验证邮件。 | `/register/` | `accounts.views.RegisterView` | `account/registration_form.html` |
| [图11 找回密码](screenshots/forget.png) | 提供密码重置相关表单和返回入口；未请求验证码或执行密码重置。 | `/forget_password/` | `accounts.views.ForgetPasswordView` | `account/forget_password.html` |
| [图12 移动端菜单](screenshots/mobile-menu.png) | 在窄屏展开分类导航，验证菜单可见并能进入分类列表。 | `/`，展开菜单 | `blog.views.IndexView` | `blog/article_index.html`，导航见 `share_layout/nav.html` |

### 关键源码标注

- [djangoblog/urls.py 第 62 行](../../src/DjangoBlog/djangoblog/urls.py#L62) 挂载博客路由，第 65 行挂载账号路由；[第 71 行](../../src/DjangoBlog/djangoblog/urls.py#L71) 将 `EsSearchView` 传给 `search_view_factory`。因此运行时解析器记录的搜索处理函数是 `haystack.views.search_view`，不能据此误认为没有使用 `EsSearchView`。本次搜索实际使用 Whoosh，类名中的 `Es` 不代表必须启动 Elasticsearch。
- [blog/urls.py](../../src/DjangoBlog/blog/urls.py) 给出首页、分类、标签、详情、作者和归档路径；[accounts/urls.py](../../src/DjangoBlog/accounts/urls.py) 给出账号相关路径。`i18n_patterns(..., prefix_default_language=False)` 使默认语言路径无需 `/zh-hans/` 前缀。
- [blog/views.py 第 34 行](../../src/DjangoBlog/blog/views.py#L34) 的 `ArticleListView` 在第 42 行指定 `blog/article_index.html`。`IndexView`（61）、`CategoryDetailView`（177）、`AuthorDetailView`（224）、`TagDetailView`（258）继承该模板，并非分别存在四份模板。
- [ArticleDetailView 第 89 行](../../src/DjangoBlog/blog/views.py#L89)、[ArchivesView 第 296 行](../../src/DjangoBlog/blog/views.py#L296)、[LinkListView 第 314 行](../../src/DjangoBlog/blog/views.py#L314) 分别指定详情、归档、友链模板。`EsSearchView` 位于第 322 行，实际渲染 `search/search.html` 已由 Django 模板渲染信号核对。
- [accounts/views.py 第 37 行](../../src/DjangoBlog/accounts/views.py#L37)、[第 107 行](../../src/DjangoBlog/accounts/views.py#L107)、[第 202 行](../../src/DjangoBlog/accounts/views.py#L202) 分别指定注册、登录、找回密码模板；账号页继承 `share_layout/base_account.html`，博客内容页继承 `share_layout/base.html`。
- [blog/models.py 第 131 行](../../src/DjangoBlog/blog/models.py#L131) 的详情 URL 使用 **`creation_time` 与文章 ID**，不是 `pub_time`。本次创建日期为 2026-09-28，而文章展示的发布日期为 2026-09-01 起，因此日期不同是有源码依据的。

补充路由：`/page/<int:page>/`、`/category/<slug>/<int:page>.html`、`/tag/<slug>/<int:page>.html`、`/author/<author>/<int:page>.html` 仍对应上述列表视图及模板；搜索翻页用查询参数 `page`。这六篇数据未超过默认分页大小 10，界面没有出现分页按钮，本次不宣称完成了分页点击验证。上传、评论、退出、后台、RSS、健康检查等操作/API 不作为这份匿名代表性页面清单的截图范围。

## 3. 可编辑跳转导图与实际验证

在 diagrams.net 中打开 [page-navigation.drawio](page-navigation.drawio)，其中包含“reading-map”和“account-map”两个可编辑页签。节点、文字、连线均可编辑；导图表达的是页面跳转，**不是模板继承或 UML 包依赖**。SVG 与 PNG 由同一份节点及路径数据生成。

![阅读与检索跳转导图](reading-map.png)

[SVG 矢量版](reading-map.svg)

![账号页面跳转导图](account-map.png)

[SVG 矢量版](account-map.svg)

| 序号 | 实际操作与去向 | 入口源码依据 | 结果 |
| --- | --- | --- | --- |
| 1 | 首页导航“需求与设计” → 分类 | `share_layout/nav.html` 分类循环 | 通过 |
| 2 | 首页文章“用户故事”标签 → 标签 | `blog/tags/article_info.html` 的标签链接 | 通过 |
| 3 | 首页第一篇文章标题 → 详情 | `blog/tags/article_info.html` 的 `article.get_absolute_url` | 通过 |
| 4 | 分类列表第一篇标题 → 详情 | 同一 `article_info.html` | 通过 |
| 5 | 标签列表标题 → 详情 | 同一 `article_info.html` | 通过 |
| 6 | 首页导航“归档” → 归档 | `share_layout/nav.html` 的 `blog:archives` | 通过 |
| 7 | 归档文章标题 → 详情 | `blog/article_archives.html` 的文章循环 | 通过 |
| 8 | 详情“需求与设计” → 分类 | `blog/article_detail.html` 的分类/面包屑入口 | 通过 |
| 9 | 详情“用户故事” → 标签 | `blog/article_detail.html` 的标签循环 | 通过 |
| 10 | 详情顶部站点标志 → 首页 | `share_layout/nav.html` 的 `/` | 通过 |
| 11 | 首页侧栏“登录” → 登录 | `blog/tags/sidebar.html` 的 `account:login` | 通过 |
| 12 | 登录“创建账号” → 注册 | `account/login.html` 的 `hx-get` 与 `hx-push-url` | 通过 |
| 13 | 注册“登录” → 登录 | `account/registration_form.html` 的 `account:login` | 通过 |
| 14 | 登录“忘记密码” → 找回密码 | `account/login.html` 的 `account:forget_password` | 通过 |
| 15 | 登录页站点标志 → 首页 | `account/login.html` 中的 `/` 链接 | 通过 |
| 16 | 首页搜索框输入“需求”并回车 → 搜索 | `share_layout/nav.html` 的 GET 表单、`q` 字段 | 通过 |
| 17 | 搜索结果文章标题 → 详情 | `search/search.html` 调用文章标签模板 | 通过 |
| 18 | 390px 视口展开菜单，点击分类 → 分类 | `share_layout/nav.html` 的移动端菜单 | 通过 |

脚本记录每次真实点击前后的路径，并等待浏览器地址到达预期目标。额外核对首页 6 张文章卡片、分类 2 张、标签 1 张、作者 6 张、搜索“需求”1 张；搜索结果标题检查限定在文章卡片内部，避免侧栏同名文章导致误判。

作者页和友情链接页都实际访问并截图，但在本次渲染的首页/详情页中未找到作者入口或“全部友情链接”入口，因此不画从首页进入这两页的已验证箭头。友情链接展示空列表（0 条），这是任务①数据未创建友链的真实状态。

## 4. 截图阅读与已知边界

所有截图均来自实际运行的 Django 页面，没有用静态 HTML 重绘页面，也没有隐藏页面中的加载失败提示。点击第 2 节的截图链接可查看原尺寸；下方展示主要页面。

<details>
<summary>首页 / · 6 篇软件工程主题文章</summary>

![首页 /](screenshots/home.png)

</details>

<details>
<summary>文章详情 /article/2026/9/28/1.html · 正文、分类、标签与评论登录入口</summary>

![文章详情](screenshots/article.png)

</details>

<details>
<summary>搜索 /search?q=需求 · 实际 Whoosh 检索结果</summary>

![搜索结果](screenshots/search.png)

</details>

<details>
<summary>登录 /login/ · 账号布局</summary>

![登录页](screenshots/login.png)

</details>

<details>
<summary>移动端首页 / · 已展开菜单</summary>

![移动端菜单](screenshots/mobile-menu.png)

</details>

图号与截图文件一一对应；图01—图11为桌面页面，图12为 390 × 844 移动端菜单。图注中的路径为原实测路径，原图不作裁剪、遮挡或重绘；账号页截图只能证明界面展示，不能证明登录、注册或找回密码成功。

已知边界：

- 原模板引用 `/favicon.ico`，但当前基线服务返回 404。浏览器自动图标请求未出现在 Playwright 页面资源事件中，因此另用显式 HTTP GET 核验，结果保存在 `explicit_asset_probes`；`failed_local_resources` 只表示已采集的页面资源事件，不代表图标可用。本任务记录该缺失，不修改应用源码。
- 外部域名 `resource.lylinux.net` 的 GitHub Star/Fork 徽章请求报 `net::ERR_NETWORK_ACCESS_DENIED`，截图保留了图片替代文字；这两项失败已记录在 `external_request_failures`，不属于博客本地资源失败。没有据此宣称所有互联网链接可用。
- 登录、注册、找回密码完成了页面展示和链接跳转验证；未提交真实注册、密码找回或 OAuth 授权，没有发送邮件。测试作者使用不可登录密码，仓库中没有账号密码。
- 未配置 Cloudflare 凭据，原插件按自身逻辑禁用；本次没有验证 CDN 清缓存。
- 账号页存在中英文混合文案，截图保留源码和当前翻译资源的实际呈现。
- 验证库为独立 SQLite，数据结构使用项目已有迁移；MySQL 部署与主题数据设计属于任务①，本任务不重复认领，也不以本次结果替代 MySQL 验证。

## 5. 复现步骤（PowerShell）

从仓库根目录执行。所有数据库、索引、虚拟环境及浏览器工具安装到仓库外的 `work/`，不要提交这些目录。

```powershell
$taskWork = Join-Path (Split-Path (Get-Location).Path -Parent) 'work'
$env:PAGE_AUDIT_WORK_DIR = Join-Path $taskWork 'page-audit'
$taskPython = Join-Path $taskWork 'page-venv\Scripts\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
python -m venv (Join-Path $taskWork 'page-venv')
& $taskPython -m pip install -r src/DjangoBlog/requirements.txt

# 只读取任务①依赖；不切换或合并他人的分支。
git fetch origin
git cat-file -e d886ca5da0ceb442da8ad3e3d0608156d2072225

npm.cmd ci --prefix src/DjangoBlog/frontend
npm.cmd run build --prefix src/DjangoBlog/frontend
& $taskPython doc/tools/page_audit.py seed
& $taskPython doc/tools/page_audit.py inspect
& $taskPython doc/tools/page_audit.py serve
```

最后一条会保持服务运行，在另一个 PowerShell 窗口进入相同仓库目录，再执行：

```powershell
$taskWork = Join-Path (Split-Path (Get-Location).Path -Parent) 'work'
$env:PAGE_AUDIT_WORK_DIR = Join-Path $taskWork 'page-audit'
$taskPython = Join-Path $taskWork 'page-venv\Scripts\python.exe'
$taskNodeTools = Join-Path $taskWork 'page-browser-tools'
npm.cmd install --prefix $taskNodeTools playwright@1.62.1 sharp@0.35.4
$env:NODE_PATH = Join-Path $taskNodeTools 'node_modules'

# 默认使用已安装的 Chrome；也可指定本机 Chrome/Edge 完整路径。
# $env:PAGE_AUDIT_BROWSER = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
node doc/tools/capture_pages.cjs
& $taskPython doc/tools/build_page_map.py
node doc/tools/render_page_maps.cjs
```

`seed` 会执行已有迁移、创建不可登录的演示作者、读取任务①固定版本并连续导入两次，然后更新 Whoosh 索引。重复执行复用本任务的专用验证库，不应将 `PAGE_AUDIT_WORK_DIR` 指向共享数据目录。`inspect` 使用 Django 实际模板渲染信号记录模板名；`capture_pages.cjs` 对真实 HTTP 服务进行截图与点击验证。服务用 Ctrl+C 停止。若任务①远程分支日后删除，应由组长提供上述固定提交或保留该 Git 对象，不能悄悄换一份数据后沿用旧证据。

## 6. 给任务④的交接

- 页面、路径、主模板：使用第 2 节及 `route-evidence.json`。
- 截图：使用 `screenshots/` 原图，并保留页面名和访问路径说明。
- 页面入口与返回路径：使用第 3 节和两张导图；以 `browser-evidence.json` 区分实测入口与仅直接访问的页面。
- 本次实际渲染的局部模板也保存在路由证据中。例如详情页出现 `blog/tags/breadcrumb.html`、`comments/tags/comment_list_modern.html` 和插件片段；是否属于 `include`、tag 渲染或继承，还需对照任务③的包图和源码，不能仅凭渲染列表推断。
- 任务③输入来自汤宇晨的 [PR #10](https://github.com/cohesivepuma/zijin_soft_work/pull/10)。本任务提供其所需的页面证据，不代写任务④的逐页模板编写文档。

## 7. 本次收尾核对与结项证据

### 7.1 核对方法和结论

2026-11-16 核对原 PR #14 的提交 `555cd988cf051ebe288fb7039c82a254e58356df`：PR 仍开放，目标为 `develop`，本次继续更新原 PR，合并由组长负责。

- 资料完整性：截图索引与浏览器记录对应的 12 个 PNG 文件均在原 PR 内；复用原 draw.io 的 `reading-map`、`account-map` 两个页签及对应 PNG/SVG，没有生成替代截图或重复制图。
- 映射一致性：逐项核对 11 条页面路径、HTTP 200 记录、实际主模板，以及源代码中的视图定义。搜索入口是工厂函数包装的 `EsSearchView`，保留运行时记录的 `haystack.views.search_view`，不误报为映射矛盾。
- 跳转一致性：第 3 节的 18 条操作按顺序对应浏览器证据，均有 `passed: true`；点击类记录的源路径、href、目标路径与页面索引相符。桌面分类和移动端分类是两次独立操作，不能合并计数；作者页、友链页仅直接访问，不列为首页已验证入口。
- 结果边界：11 个页面状态和 18 条跳转来自 2026-09-28 的真实测试。本次核对不构成 2026-11-16 的运行回归，也不能证明未来部署环境正常。保留 SQLite、favicon 404、外部徽章受限以及账号、分页、邮件和 OAuth 未验证的记录。
- 文档可追溯性：检查相对链接、截图标注和源码行号引用；页面截图、路由 JSON、浏览器 JSON 和导图形成相互引用。文档中的 localhost 地址是复现入口，GitHub 不会托管运行这个 Django 服务。

### 7.2 可直接用于结项展示的证据

| 证据 | 推荐证明的成果 | 使用时应保留的说明 |
| --- | --- | --- |
| [图01：首页](screenshots/home.png) | 已运行项目，展示 6 篇主题文章和主要导航 | 原实测日期；SQLite；外部徽章未加载 |
| [图02：分类](screenshots/category.png)、[图03：标签](screenshots/tag.png) | 按分类和标签展示 2 篇、1 篇文章 | 应与浏览器跳转记录共同证明筛选入口有效 |
| [图04：详情](screenshots/article.png) | 文章正文、分类、标签及返回入口 | 日期与 ID 属于本地测试数据；不证明评论提交成功 |
| [图06：归档](screenshots/archives.png)、[图08：搜索](screenshots/search.png) | 归档组织和关键词检索结果 | 搜索词为“需求”；跳转成功以 JSON 记录为准 |
| [图12：移动端菜单](screenshots/mobile-menu.png) | 窄屏菜单展开状态及移动端导航 | 视口 390 × 844；跳转记录第 18 条 |
| [图09：登录](screenshots/login.png)、[图10：注册](screenshots/register.png)、[图11：找回密码](screenshots/forget.png) | 账号界面展示与入口组织 | 仅展示证据，不能写为账号业务流程验证通过 |
| [阅读跳转图](reading-map.png)、[账号跳转图](account-map.png) | 已分析页面之间的入口、去向和返回路径 | 这是导图导出，不是应用截图；可编辑源文件为 draw.io |

图05作者页、图07友情链接页也可作补充截图，但应标明“直接访问”和“友链为空”，不作为完整站内入口或外链可用性的证明。推荐结项正文优先使用图01、图02/03、图04、图08、图12及阅读跳转图，其余放附录。

### 7.3 个人贡献摘要（自评参考）

我负责第 4 周任务②的界面分析与验证资料整理：（1）实际运行 DjangoBlog，采集覆盖 11 个代表性页面及移动端菜单的 12 张截图，保存原始路径与验证记录；（2）梳理 URL → 视图 → 模板对应关系，制作两页可编辑页面跳转导图，完成 18 条浏览器操作验证；（3）将材料整理为《界面设计说明书》，核对引用与证据，明确 SQLite 环境、favicon 缺失和未验证账号流程，为任务④和结项评审提供可追溯输入。相关成果见本说明书、[原始截图](screenshots/home.png)、[可编辑导图](page-navigation.drawio)、[验证记录](browser-evidence.json)及 [PR #14](https://github.com/cohesivepuma/zijin_soft_work/pull/14)。
