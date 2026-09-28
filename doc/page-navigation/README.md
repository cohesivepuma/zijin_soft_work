# 任务②：DjangoBlog 界面、路由与页面跳转

负责人：田瑞淼（2315302527，计科五班）。对应 [Issue #7](https://github.com/cohesivepuma/zijin_soft_work/issues/7)。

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

任务①尚未合入 `develop`，因此这里只读取该固定提交的导入命令到仓库外运行，**没有把他人的代码或提交合入本任务分支**。导入命令的 SHA-256、数据来源及数量写入路由证据。仅额外设置站点显示名和不可登录的本地测试作者 `page_audit`，未新增文章或修改六篇文章正文。

运行原有路由、视图、模板和前端构建，未修改 `src/`。验证配置独立放在 [page_audit_settings.py](../tools/page_audit_settings.py)：以 SQLite 避免访问已有 MySQL 数据；启用上游已有 `TESTING` 分支，防止保存演示数据时向搜索引擎发送通知；邮件保存在内存中。本次是页面与跳转验证，不代表 MySQL、邮件、OAuth 或生产部署已验证。

## 2. URL → 视图 → 模板清单

以下路径是本次数据集的真实访问路径。模板名称相对 `src/DjangoBlog/templates/`；动态 URL 应使用模型的 `get_absolute_url()` 获取，不要在业务代码中硬编码示例 ID。

| 页面与截图 | 实测 URL | 视图 | 实际渲染的主模板 |
| --- | --- | --- | --- |
| [首页](screenshots/home.png) | `/` | `blog.views.IndexView` | `blog/article_index.html` |
| [分类](screenshots/category.png) | `/category/xu-qiu-yu-she-ji.html` | `blog.views.CategoryDetailView` | `blog/article_index.html` |
| [标签](screenshots/tag.png) | `/tag/yong-hu-gu-shi.html` | `blog.views.TagDetailView` | `blog/article_index.html` |
| [详情](screenshots/article.png) | `/article/2026/9/28/1.html` | `blog.views.ArticleDetailView` | `blog/article_detail.html` |
| [作者](screenshots/author.png) | `/author/page_audit.html` | `blog.views.AuthorDetailView` | `blog/article_index.html` |
| [归档](screenshots/archives.png) | `/archives.html` | `blog.views.ArchivesView` | `blog/article_archives.html` |
| [友情链接](screenshots/links.png) | `/links.html` | `blog.views.LinkListView` | `blog/links_list.html` |
| [搜索](screenshots/search.png) | `/search?q=需求` | 工厂函数包装 `blog.views.EsSearchView` | `search/search.html` |
| [登录](screenshots/login.png) | `/login/` | `accounts.views.LoginView` | `account/login.html` |
| [注册](screenshots/register.png) | `/register/` | `accounts.views.RegisterView` | `account/registration_form.html` |
| [找回密码](screenshots/forget.png) | `/forget_password/` | `accounts.views.ForgetPasswordView` | `account/forget_password.html` |
| [移动端菜单](screenshots/mobile-menu.png) | `/`，展开菜单 | `blog.views.IndexView` | `blog/article_index.html`，导航见 `share_layout/nav.html` |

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
