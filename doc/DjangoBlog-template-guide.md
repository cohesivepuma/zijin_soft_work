# DjangoBlog 模板编写文档（任务④）

> 本文档对照 `src/DjangoBlog/` 实际源码，逐页说明 **URL → 视图 → 模板** 的映射关系，以及每页的 `block`（块）、局部片段（`include`/inclusion tag）、`tag`（模板标签/过滤器）与前端资源，并给出一个真实可落地的修改示例。
>
> 适用分支：`zyx_branch`。编写依据：`blog/views.py`、`accounts/views.py`、`comments/views.py`、`oauth/views.py`、各 `urls.py`、`templates/**`、各应用 `templatetags/**`。

### 输入依据与引用

本文档的 URL → 视图 → 模板映射、跳转关系与包依赖均对照以下小组交付物与实际源码逐一核对，可逐条追溯：

| 输入 | 交付物（合并后路径） | 引用 |
|---|---|---|
| 任务② 界面截图与跳转导图 | `doc/page-navigation/README.md`（界面设计说明书）、`doc/page-navigation/screenshots/*.png`（12 张实测截图）、`doc/page-navigation/page-navigation.drawio`（可编辑跳转导图，含 `reading-map` / `account-map` 两页签）及 `reading-map.png/svg`、`account-map.png/svg` | [PR #14](https://github.com/cohesivepuma/zijin_soft_work/pull/14) |
| 任务③ 模板包图与关系清单 | `doc/DjangoBlog-template-relations.md`（21 条包级关系；12 处 extends、10 处 include、67 处 load 逐条清单）、`doc/DjangoBlog-template-packages.drawio` / `.png` / `.svg`（可编辑 UML 包图） | [PR #10](https://github.com/cohesivepuma/zijin_soft_work/pull/10) |

> 截至本文更新，PR #14 与 PR #10 仍开放未合并，合并前请通过上方 PR 链接查看对应文件，合并后文件即落在表中路径。本文与任务③清单口径一致：`{% load %}` 只表示「导入依赖」不写成继承，也不把「已注册但当前模板未调用」的 tag 画成渲染关系。

---

## 1. 模板整体架构

### 1.1 技术栈
- **后端模板引擎**：Django Template Language（DTL）
- **前端资源**：Vite 构建 + Tailwind CSS + Alpine.js + HTMX
- **资源压缩**：django-compressor（`{% compress css/js %}`）
- **代码高亮**：Pygments；**数学公式**：MathJax；**字体**：Open Sans

### 1.2 两个基础布局
| 基础模板 | 用途 | 主要 block |
|---|---|---|
| `share_layout/base.html` | 前台所有公共页面（博客、搜索、错误页、部分结果页） | `header`、`compress_css`、`content`、`sidebar`、`compress_js`、`footer` |
| `share_layout/base_account.html` | 账户 / OAuth 相关页面 | `page_title`、`compress_css`、`content` |

### 1.3 模板继承树（extends）
```
share_layout/base.html
├── blog/article_index.html          首页 / 分类 / 标签 / 作者列表
├── blog/article_detail.html         文章详情
├── blog/article_archives.html       文章归档
├── blog/links_list.html             友情链接
├── blog/error_page.html             404 / 500 / 403 错误页
├── search/search.html               搜索
├── account/result.html              注册 / 邮箱验证结果
└── oauth/bindsuccess.html           OAuth 绑定结果

share_layout/base_account.html
├── account/login.html               登录
├── account/registration_form.html   注册
├── account/forget_password.html     忘记密码
└── oauth/require_email.html         OAuth 补填邮箱
```

### 1.4 关键 include / inclusion tag 关系
- `base.html` → `{% include 'share_layout/nav.html' %}`、`{% include 'share_layout/footer.html' %}`
- `article_detail.html` → `{% include 'comments/tags/comment_list_modern.html' %}`、`{% include 'comments/tags/post_comment_modern.html' %}`
- `comment_list_modern.html` → `{% include 'comments/tags/comment_item_modern.html' %}`
- `comment_item_modern.html` → 递归 `{% include 'comments/tags/comment_item_modern.html' %}`（渲染子评论树）
- `article_index.html` → `{% load_article_detail ... %}`（inclusion tag，渲染 `blog/tags/article_info.html`）、`{% load_sidebar ... %}`、`{% load_pagination_info ... %}`
- `article_detail.html` → `{% load_breadcrumb ... %}`、`{% get_markdown_toc ... %}`、`{% render_article_content ... %}`、`{% load_sidebar ... %}`、`{% render_plugin_widgets ... %}`

---

## 2. base.html（前台基础布局）详解

文件：`templates/share_layout/base.html`

### 2.1 加载的模板库（load）
`static`、`cache`、`i18n`、`compress`、`vite_tags`，并在 `<head>` 内 `load blog_tags`。

### 2.2 定义的 block
| block | 位置 | 默认内容 | 典型覆盖者 |
|---|---|---|---|
| `header` | `<head>` 内 | 注释（SEO 插件注入） | 各页面写入 `<title>`、`meta description/keywords` |
| `compress_css` | `{% compress css %}` 内 | 空 | 页面级 CSS |
| `content` | `#main` 内 | 空 | **所有页面主体内容** |
| `sidebar` | `#main` 内（content 之后） | 空 | 需要独立侧栏的页面 |
| `compress_js` | `{% compress js %}` 内 | 空 | 页面级 JS |
| `footer` | `<body>` 末尾 | 空 | 页面级尾部脚本 |

### 2.3 关键 tag 与前端资源
- **防闪烁脚本**：内联 `<script>` 在 CSS 前设置 `data-theme`，防止深色模式闪白。
- `{% head_meta %}`：插件 SEO 元信息。
- `{% vite_js 'src/main.js' %}`：加载 Vite 打包的 Tailwind CSS + Alpine.js + HTMX 入口。
- `{% compress css %}{% plugin_compressed_css %}{% endcompress %}`：压缩合并插件 CSS。
- `{% compress js %}{% plugin_compressed_js %}{% endcompress %}`：压缩合并插件 JS。
- 字体：`blog/fonts/open-sans.css`；代码高亮：`pygments/default.css`；MathJax：`blog/js/mathjax-loader.js`（defer）。
- HTMX 属性：`#main` 上 `hx-boost` / `hx-target` / `hx-swap` 实现局部刷新导航。

---

## 3. 逐页模板说明

### 3.1 首页
| 项目 | 值 |
|---|---|
| URL | `/` 与 `/page/<int:page>/` |
| 视图 | `blog.views.IndexView`（继承 `OptimizedArticleQueryMixin, ArticleListView`） |
| 模板 | `blog/article_index.html` |
| extends | `share_layout/base.html` |
| 覆盖 block | `header`（`<title>`/`meta`）、`content` |
| 局部片段 | `{% load_article_detail article True user %}` → `blog/tags/article_info.html`；`{% load_sidebar user "p" %}` → `blog/tags/sidebar.html`；`{% load_pagination_info page_obj page_type tag_name %}` → `blog/tags/article_pagination.html` |
| 使用 tag | `load_article_detail`、`load_sidebar`、`load_pagination_info`、`trans` |
| 前端资源 | 继承 `base.html`；`article_info.html` 内用 `render_article_content`（摘要模式）、`highlight_search_term` |

### 3.2 文章列表（分类 / 标签 / 作者）
三个 URL 共用同一模板 `article_index.html`，靠 `page_type` 区分标题区。

| 页面 | URL（第 1 页） | URL（分页，`<page>` 为页码） | 视图 |
|---|---|---|---|
| 分类 | `/category/<category_name>.html` | `/category/<category_name>/<page>.html` | `CategoryDetailView` |
| 标签 | `/tag/<tag_name>.html` | `/tag/<tag_name>/<page>.html` | `TagDetailView` |
| 作者 | `/author/<author_name>.html` | `/author/<author_name>/<page>.html` | `AuthorDetailView` |

> 分类 / 标签 / 作者的分页 URL 使用 `/<page>.html`（带 `.html` 后缀），与首页分页 `/page/<page>/`（无后缀）不同。分页链接由 `blog_tags.load_pagination_info`（inclusion tag）按 `page_type` 反向解析生成：分类 → `blog:category_detail_page`、标签 → `blog:tag_detail_page`、作者 → `blog:author_detail_page`（见 `blog/templatetags/blog_tags.py`）。分类 / 标签分页段取 `slug`，作者分页段取 `username`。

- 模板 / extends / block / 片段 / tag 与首页一致。
- 区别：`page_type` 分别为「分类目录归档 / 分类标签归档 / 作者文章归档」，标题区据此显示不同文案；`tag_name` 为分类名 / 标签名 / 作者名。

### 3.3 文章详情页
| 项目 | 值 |
|---|---|
| URL | `/article/<year>/<month>/<day>/<article_id>.html` |
| 视图 | `blog.views.ArticleDetailView` |
| 模板 | `blog/article_detail.html` |
| extends | `share_layout/base.html` |
| 覆盖 block | `header`（SEO + canonical）、`content` |
| 局部片段 | `{% load_breadcrumb article %}` → `blog/tags/breadcrumb.html`；`{% include 'comments/tags/comment_list_modern.html' %}`；`{% include 'comments/tags/post_comment_modern.html' %}`；`{% load_sidebar user "p" %}` |
| 使用 tag | `load_breadcrumb`、`get_markdown_toc`、`render_article_content`、`load_sidebar`、`render_plugin_widgets`、`load_oauth_applications`、`cache` |
| 前端资源 | 继承 `base.html`；评论组件 `commentSystem()`（Alpine.js）、`hx-post` 提交评论 |

详情页结构：面包屑 → 标题 → meta（分类/日期/浏览/评论数）→ 目录（可选 `show_toc`）→ 正文（`render_article_content`）→ 标签 → 上/下一篇 → 插件 widget（`article_bottom`）→ 评论区。

### 3.4 文章归档页
| 项目 | 值 |
|---|---|
| URL | `/archives.html` |
| 视图 | `blog.views.ArchivesView`（`paginate_by = None`，不分页） |
| 模板 | `blog/article_archives.html` |
| extends | `share_layout/base.html` |
| 覆盖 block | `header`、`content` |
| 使用 tag | `load blog_tags`、`cache`、`i18n` |

### 3.5 友情链接页
| 项目 | 值 |
|---|---|
| URL | `/links.html` |
| 视图 | `blog.views.LinkListView`（`model=Links`，`queryset=Links.objects.filter(is_enable=True)`） |
| 模板 | `blog/links_list.html` |
| extends | `share_layout/base.html` |
| 覆盖 block | `header`、`content` |
| 使用 tag | `load blog_tags`、`cache`、`i18n` |

### 3.6 搜索页
| 项目 | 值 |
|---|---|
| URL | `/search`（`search_view_factory(view_class=EsSearchView)`） |
| 视图 | `blog.views.EsSearchView`（继承 haystack `SearchView`） |
| 模板 | `search/search.html` |
| extends | `share_layout/base.html` |
| 使用 tag | `load blog_tags`、`i18n`；结果高亮用 `highlight_search_term` / `load_article_detail_with_highlight` |

### 3.7 错误页（404 / 500 / 403）
| 项目 | 值 |
|---|---|
| URL | 由 `handler404` / `handler500` / `handle403` 触发 |
| 视图 | `djangoblog.error_views`（`page_not_found_view` / `server_error_view` / `permission_denied_view`） |
| 模板 | `blog/error_page.html` |
| extends | `share_layout/base.html` |
| 使用 tag | `load blog_tags`、`cache`、`i18n` |

### 3.8 登录页
| 项目 | 值 |
|---|---|
| URL | `/login/` |
| 视图 | `accounts.views.LoginView`（继承 `LoginFormView`） |
| 模板 | `account/login.html` |
| extends | `share_layout/base_account.html` |
| 覆盖 block | `page_title`、`content` |
| 使用 tag | `load oauth_tags`；`{% load_oauth_applications request %}` → `oauth/oauth_applications.html` 渲染第三方登录入口 |

### 3.9 注册页
| 项目 | 值 |
|---|---|
| URL | `/register/` |
| 视图 | `accounts.views.RegisterView`（继承 `SecureFormView`） |
| 模板 | `account/registration_form.html` |
| extends | `share_layout/base_account.html` |
| 覆盖 block | `page_title`、`content` |

### 3.10 忘记密码页
| 项目 | 值 |
|---|---|
| URL | `/forget_password/`（+ `/forget_password_code/` 发验证码，返回纯文本） |
| 视图 | `accounts.views.ForgetPasswordView` / `ForgetPasswordEmailCode` |
| 模板 | `account/forget_password.html` |
| extends | `share_layout/base_account.html` |
| 覆盖 block | `page_title`、`content` |

### 3.11 结果页（注册/验证结果）
| 项目 | 值 |
|---|---|
| URL | `/account/result.html` |
| 视图 | `accounts.views.account_result`（函数视图，按 `type=register/validation` 返回标题+内容） |
| 模板 | `account/result.html` |
| extends | `share_layout/base.html` |
| 使用 tag | `load i18n` |

### 3.12 OAuth 相关页
| 页面 | URL | 视图 | 模板 | extends |
|---|---|---|---|---|
| 补填邮箱 | `/oauth/requireemail/<oauthid>.html` | `RequireEmailView` | `oauth/require_email.html` | `base_account.html` |
| 绑定成功 | `/oauth/bindsuccess/<oauthid>.html` | `bindsuccess` | `oauth/bindsuccess.html` | `base.html` |
| 第三方登录跳转 | `/oauth/oauthlogin` | `oauthlogin`（重定向） | — | — |
| 授权回调 | `/oauth/authorize` | `authorize`（重定向） | — | — |
| 邮箱确认 | `/oauth/emailconfirm/<id>/<sign>.html` | `emailconfirm`（重定向） | — | — |

> 第三方登录入口模板 `oauth/oauth_applications.html` 是 **inclusion tag 模板**（不 extends 任何基础布局），由 `oauth_tags.load_oauth_applications` 渲染，被 `account/login.html`、`article_detail.html` 等引用。

### 3.13 后台与其它非模板路由
| URL | 说明 | 是否渲染模板 |
|---|---|---|
| `/admin/` | Django 后台（`admin_site`） | Django 内置 admin 模板 |
| `/feed/` `/rss/` | RSS Feed | 非 HTML |
| `/sitemap.xml` | 站点地图 | 非 HTML |
| `/search` | 搜索 | `search/search.html` |
| `/robot` | 微信公众号（`servermanager`） | 非 HTML |
| `/upload` `/clean` | 图床上传 / 清缓存 | 返回纯文本 |
| `/health/` | 健康检查 | JSON |

---

## 4. Templatetags 目录

### 4.1 blog/templatetags/blog_tags.py（核心）
| 名称 | 类型 | 作用 |
|---|---|---|
| `head_meta` | simple_tag | 插件 SEO 头部元信息 |
| `timeformat` / `datetimeformat` | simple_tag | 时间格式化 |
| `custom_markdown` | filter | 文章 Markdown → HTML（应用内容插件） |
| `sidebar_markdown` | filter | 侧栏 Markdown → HTML |
| `render_article_content` | simple_tag | 渲染文章内容（摘要模式/插件/搜索高亮） |
| `get_markdown_toc` | simple_tag | 生成文章目录 TOC |
| `current_nav_item` | simple_tag | 高亮当前导航项 |
| `comment_markdown` | filter | 评论 Markdown → 净化 HTML |
| `to_json` | filter | 对象转 JSON（传给 JS） |
| `get_reactions_for_user` | filter | 评论 emoji 反应 |
| `truncatechars_content` / `truncate` | filter | 摘要截断 |
| `load_breadcrumb` | inclusion_tag | 面包屑 → `blog/tags/breadcrumb.html` |
| `load_articletags` | inclusion_tag | 文章标签 → `blog/tags/article_tag_list.html` |
| `load_sidebar` | inclusion_tag | 侧栏 → `blog/tags/sidebar.html` |
| `load_article_metas` | inclusion_tag | 文章 meta → `blog/tags/article_meta_info.html` |
| `load_pagination_info` | inclusion_tag | 分页 → `blog/tags/article_pagination.html` |
| `load_article_detail` | inclusion_tag | 文章卡片 → `blog/tags/article_info.html` |
| `load_article_detail_with_highlight` | inclusion_tag | 带高亮文章卡片 → `blog/tags/article_info_highlight.html` |
| `highlight_search_term` / `highlight_content` | filter | 搜索关键词高亮 |
| `gravatar_url` / `gravatar` | filter | 头像 URL / `<img>` |
| `query` | simple_tag | QuerySet 过滤 |
| `addstr` | filter | 字符串拼接 |
| `render_plugin_widgets` | simple_tag | 渲染某位置所有插件 widget |
| `plugin_critical_head_resources` / `plugin_head_resources` / `plugin_body_resources` | simple_tag | 插件 head/body 资源 |
| `plugin_compressed_css` / `plugin_compressed_js` | inclusion_tag | 插件 CSS/JS → `plugins/css_includes.html` / `js_includes.html` |
| `plugin_widget` | simple_tag | 渲染指定插件组件 |

### 4.2 comments/templatetags/comments_tags.py
| 名称 | 类型 | 作用 |
|---|---|---|
| `parse_commenttree` | simple_tag | 递归收集子评论列表 |
| `show_comment_item` | inclusion_tag | 渲染单条评论 → `comments/tags/comment_item.html` |

### 4.3 oauth/templatetags/oauth_tags.py
| 名称 | 类型 | 作用 |
|---|---|---|
| `load_oauth_applications` | inclusion_tag | 第三方登录入口 → `oauth/oauth_applications.html` |

### 4.4 blog/templatetags/vite_tags.py（Vite 资源）
| 名称 | 类型 | 作用 |
|---|---|---|
| `vite_asset` | simple_tag | 资源 URL |
| `vite_js` / `vite_css` | simple_tag | `<script>` / `<link>`（开发走 dev server + HMR，生产走 manifest） |
| `vite_preload` | simple_tag | 预加载资源 |
| `is_vite_dev_mode` | simple_tag | 是否开发模式 |
| `vite_dev_server_url` | simple_tag | Vite 开发服务器地址 |

---

## 5. 前端资源清单

- **构建**：Vite（`frontend/`，入口 `src/main.js`、样式 `src/styles/main.css`，manifest 位于 `blog/static/blog/dist/.vite/manifest.json`）
- **CSS 框架**：Tailwind CSS；**交互**：Alpine.js（`x-data`/`@click`）；**局部刷新**：HTMX（`hx-*`）
- **前端组件**（`frontend/src/components/`）：`backToTop`（回到顶部）、`codeCopy`（代码复制）、`commentSystem`（评论）、`imageLightbox`（图片灯箱）、`legacyComments`、`navigation`、`reactionPicker`（评论反应）、`darkMode`（深色模式）
- **其它静态**：Bootstrap（`blog/static/assets/css/bootstrap.min.css`）、Pygments（代码高亮）、Open Sans（字体）、MathJax（公式）、`blog/static/account/{css,js}`（账户页样式）

---

## 6. 真实修改示例：给文章详情页增加「作者」链接

**目标**：在文章详情页 meta 区（分类、日期、浏览量、评论数旁边）增加作者的链接，点击跳转到作者归档页。

**原理**：详情页 `article_detail.html` 的 meta 区直接使用视图上下文变量 `article` 与 Django 模板表达式，不依赖新 tag。修改后即可生效。

**修改文件**：`templates/blog/article_detail.html`（meta 区，约第 35–61 行）。

**修改前**（meta 区片段）：
```django
<div class="mb-6 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
    <a href="{{ article.category.get_absolute_url }}" ...>{{ article.category.name }}</a>
    <span ...>{{ article.pub_time|date:"Y-m-d" }}</span>
    <span ...>{{ article.views }}</span>
    {% if article.comment_status == "o" and open_site_comment %}
        <span ...>{{ article.comment_set.count }}</span>
    {% endif %}
</div>
```

**修改后**（在分类链接后插入作者链接）：
```django
<div class="mb-6 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
    <a href="{{ article.category.get_absolute_url }}" ...>{{ article.category.name }}</a>
    {# 新增：作者链接，跳转到作者归档页 #}
    <a href="{% url 'blog:author_detail' author_name=article.author.username %}"
       class="inline-flex items-center rounded-full bg-secondary/60 px-2.5 py-0.5 font-medium text-foreground/80 transition-colors hover:bg-secondary">
        {{ article.author.username }}
    </a>
    <span ...>{{ article.pub_time|date:"Y-m-d" }}</span>
    ...
</div>
```

**说明**：
- 这里用到了 `{% url 'blog:author_detail' author_name=... %}` 反向解析作者页路由（对应 `blog/urls.py` 中 `name='author_detail'`），是模板编写中「路由解耦」的标准做法。
- `article.author.username` 来自 `ArticleDetailView` 的上下文对象 `article`（`Article` 模型，`author` 是 `settings.AUTH_USER_MODEL` 外键）。`author_detail` 路由参数名 `author_name` 与 `AuthorDetailView` 的 `author__username` 过滤一致，因此该链接渲染为 `/author/<username>.html`（作者归档第一页）。
- 本示例已对照 `templates/blog/article_detail.html` 实际 meta 区核对：原片段使用 `{{ article.category.get_absolute_url }}`、`{{ article.pub_time|date:"Y-m-d" }}`、`{{ article.views }}`、`{{ article.comment_set.count }}` 等上下文变量，按上文在分类链接后插入作者链接即可复现。
- 若希望「列表页的文章卡片」也显示作者，同理修改 inclusion tag 模板 `blog/tags/article_info.html` 的 meta 区即可。

---

## 7. 结论
- 项目模板采用「**两层基础布局 + 逐页 extends + inclusion tag 局部复用**」的结构，页面间通过 `base.html` 的 `content` block 组织主体，通过 `blog_tags.load_sidebar` 等 inclusion tag 复用侧栏、文章卡片、分页、面包屑等片段。
- 前端由 Vite 统一打包，模板中通过 `vite_tags` 引入，交互层用 Alpine.js + HTMX，样式层用 Tailwind + Bootstrap。
- 修改模板时，遵循「路由用 `{% url %}` 反向解析、片段用 inclusion tag、资源走 Vite/compress」的既有约定即可保持一致性。
