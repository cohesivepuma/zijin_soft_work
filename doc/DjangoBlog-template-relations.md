# DjangoBlog 模板与 Template Tag 关系清单

分析基线：课程仓库 `origin/develop` `d18916fe6141`；上游 DjangoBlog 固定提交 `0b253735ff1a86f3940e55286052e31d35d7d680`。
本清单由 `doc/tools/build_template_package_artifacts.py` 扫描 `src/DjangoBlog/templates/` 和四个 tag 库生成。
[可编辑 UML 包图](DjangoBlog-template-packages.drawio) · [导出图片](DjangoBlog-template-packages.png)

## 包与职责

| 包 | 职责 |
|---|---|
| `share_layout/` | 主站和账户基布局、导航和页脚；`nav_node.html` 是递归子导航片段。 |
| `blog/` | 文章列表、详情、归档、链接、错误页；`blog/tags/` 是页面局部片段。 |
| `comments/` | 评论列表、评论项和表单；现代版由文章详情页直接包含，旧版片段仍存在。 |
| `account/` | 登录、注册、找回密码、操作结果。 |
| `oauth/` | 邮箱确认、绑定成功、第三方登录图标片段。 |
| `plugins/` | 插件 CSS/JS 片段和文章推荐组件；部分由 Python 插件动态渲染。 |
| `search/` | 搜索页；搜索索引文本模板不参与 HTML 页面继承。 |
| `*/templatetags/` | `blog_tags.py`、`vite_tags.py`、`comments_tags.py`、`oauth_tags.py` 注册标签/过滤器；`accounts/templatetags/` 仅有 `__init__.py`。`load` 是导入依赖，`inclusion_tag` 才会渲染指定片段。 |

## 关系语义

- **`«extends»`**：子模板继承基布局。箭头从子模板指向父模板。
- **`«include»`**：模板执行 `{% include %}`，包含另一个片段。箭头从调用方指向被包含片段。
- **`«load»`**：模板加载 tag 库，只建立依赖，不代表渲染片段，也不是继承。
- **`«render»`**：`inclusion_tag` 或插件代码在运行时渲染模板；列出函数与目标片段。
- 条件分支可能使某个 `include`/tag 在特定请求中不执行；下表记录的是源码可达关系。

## 逐条 `extends`（12 处）

| 子模板 / 证据 | 父模板 |
|---|---|
| [`templates/account/forget_password.html:1`](../src/DjangoBlog/templates/account/forget_password.html#L1) | `share_layout/base_account.html` |
| [`templates/account/login.html:1`](../src/DjangoBlog/templates/account/login.html#L1) | `share_layout/base_account.html` |
| [`templates/account/registration_form.html:1`](../src/DjangoBlog/templates/account/registration_form.html#L1) | `share_layout/base_account.html` |
| [`templates/account/result.html:1`](../src/DjangoBlog/templates/account/result.html#L1) | `share_layout/base.html` |
| [`templates/blog/article_archives.html:1`](../src/DjangoBlog/templates/blog/article_archives.html#L1) | `share_layout/base.html` |
| [`templates/blog/article_detail.html:1`](../src/DjangoBlog/templates/blog/article_detail.html#L1) | `share_layout/base.html` |
| [`templates/blog/article_index.html:1`](../src/DjangoBlog/templates/blog/article_index.html#L1) | `share_layout/base.html` |
| [`templates/blog/error_page.html:1`](../src/DjangoBlog/templates/blog/error_page.html#L1) | `share_layout/base.html` |
| [`templates/blog/links_list.html:1`](../src/DjangoBlog/templates/blog/links_list.html#L1) | `share_layout/base.html` |
| [`templates/oauth/bindsuccess.html:1`](../src/DjangoBlog/templates/oauth/bindsuccess.html#L1) | `share_layout/base.html` |
| [`templates/oauth/require_email.html:1`](../src/DjangoBlog/templates/oauth/require_email.html#L1) | `share_layout/base_account.html` |
| [`templates/search/search.html:1`](../src/DjangoBlog/templates/search/search.html#L1) | `share_layout/base.html` |

## 逐条 `include`（10 处）

| 调用方 / 证据 | 目标 |
|---|---|
| [`templates/blog/article_detail.html:145`](../src/DjangoBlog/templates/blog/article_detail.html#L145) | `comments/tags/comment_list_modern.html` |
| [`templates/blog/article_detail.html:148`](../src/DjangoBlog/templates/blog/article_detail.html#L148) | `comments/tags/post_comment_modern.html` |
| [`templates/comments/tags/comment_item_modern.html:239`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L239) | `comments/tags/comment_item_modern.html` |
| [`templates/comments/tags/comment_item_tree.html:49`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L49) | comments/tags/comment_item_tree.html（第 47 行 `with` 赋值，自递归） |
| [`templates/comments/tags/comment_item_tree.html:52`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L52) | comments/tags/comment_item_tree.html（第 47 行 `with` 赋值，自递归） |
| [`templates/comments/tags/comment_list.html:19`](../src/DjangoBlog/templates/comments/tags/comment_list.html#L19) | `comments/tags/comment_item_tree.html` |
| [`templates/comments/tags/comment_list_modern.html:29`](../src/DjangoBlog/templates/comments/tags/comment_list_modern.html#L29) | `comments/tags/comment_item_modern.html` |
| [`templates/share_layout/base.html:178`](../src/DjangoBlog/templates/share_layout/base.html#L178) | `share_layout/nav.html` |
| [`templates/share_layout/base.html:190`](../src/DjangoBlog/templates/share_layout/base.html#L190) | `share_layout/footer.html` |
| [`templates/share_layout/nav_node.html:11`](../src/DjangoBlog/templates/share_layout/nav_node.html#L11) | share_layout/nav_node.html（第 10 行 `with` 赋值，自递归） |

## 逐条 `load`（67 处）

内置库 `static`、`cache`、`i18n`、第三方库 `compress` 与项目库均列入；同一模板里的重复加载也保留。

| Tag 库 | 模板 / 证据 |
|---|---|
| `blog_tags` | [`templates/blog/article_archives.html:2`](../src/DjangoBlog/templates/blog/article_archives.html#L2)，[`templates/blog/article_detail.html:2`](../src/DjangoBlog/templates/blog/article_detail.html#L2)，[`templates/blog/article_index.html:2`](../src/DjangoBlog/templates/blog/article_index.html#L2)，[`templates/blog/error_page.html:2`](../src/DjangoBlog/templates/blog/error_page.html#L2)，[`templates/blog/links_list.html:2`](../src/DjangoBlog/templates/blog/links_list.html#L2)，[`templates/blog/tags/article_info.html:1`](../src/DjangoBlog/templates/blog/tags/article_info.html#L1)，[`templates/blog/tags/article_info_highlight.html:1`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L1)，[`templates/blog/tags/article_meta_info.html:2`](../src/DjangoBlog/templates/blog/tags/article_meta_info.html#L2)，[`templates/blog/tags/sidebar.html:1`](../src/DjangoBlog/templates/blog/tags/sidebar.html#L1)，[`templates/comments/tags/comment_item.html:1`](../src/DjangoBlog/templates/comments/tags/comment_item.html#L1)，[`templates/comments/tags/comment_item_modern.html:1`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L1)，[`templates/comments/tags/comment_item_tree.html:1`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L1)，[`templates/comments/tags/comment_list.html:3`](../src/DjangoBlog/templates/comments/tags/comment_list.html#L3)，[`templates/comments/tags/comment_list_modern.html:1`](../src/DjangoBlog/templates/comments/tags/comment_list_modern.html#L1)，[`templates/search/search.html:2`](../src/DjangoBlog/templates/search/search.html#L2)，[`templates/share_layout/base.html:9`](../src/DjangoBlog/templates/share_layout/base.html#L9)，[`templates/share_layout/footer.html:2`](../src/DjangoBlog/templates/share_layout/footer.html#L2)，[`templates/share_layout/nav.html:1`](../src/DjangoBlog/templates/share_layout/nav.html#L1)，[`templates/share_layout/nav_node.html:4`](../src/DjangoBlog/templates/share_layout/nav_node.html#L4)，[`templates/share_layout/nav_node_mobile.html:1`](../src/DjangoBlog/templates/share_layout/nav_node_mobile.html#L1) |
| `cache` | [`templates/blog/article_archives.html:3`](../src/DjangoBlog/templates/blog/article_archives.html#L3)，[`templates/blog/article_detail.html:3`](../src/DjangoBlog/templates/blog/article_detail.html#L3)，[`templates/blog/error_page.html:3`](../src/DjangoBlog/templates/blog/error_page.html#L3)，[`templates/blog/links_list.html:3`](../src/DjangoBlog/templates/blog/links_list.html#L3)，[`templates/blog/tags/article_info.html:2`](../src/DjangoBlog/templates/blog/tags/article_info.html#L2)，[`templates/blog/tags/article_info_highlight.html:2`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L2)，[`templates/comments/tags/comment_list.html:5`](../src/DjangoBlog/templates/comments/tags/comment_list.html#L5)，[`templates/comments/tags/comment_list_modern.html:3`](../src/DjangoBlog/templates/comments/tags/comment_list_modern.html#L3)，[`templates/share_layout/base.html:2`](../src/DjangoBlog/templates/share_layout/base.html#L2) |
| `comments_tags` | [`templates/comments/tags/comment_list.html:4`](../src/DjangoBlog/templates/comments/tags/comment_list.html#L4)，[`templates/comments/tags/comment_list_modern.html:2`](../src/DjangoBlog/templates/comments/tags/comment_list_modern.html#L2) |
| `compress` | [`templates/share_layout/base.html:4`](../src/DjangoBlog/templates/share_layout/base.html#L4)，[`templates/share_layout/base_account.html:3`](../src/DjangoBlog/templates/share_layout/base_account.html#L3) |
| `i18n` | [`templates/account/forget_password.html:2`](../src/DjangoBlog/templates/account/forget_password.html#L2)，[`templates/account/login.html:3`](../src/DjangoBlog/templates/account/login.html#L3)，[`templates/account/registration_form.html:3`](../src/DjangoBlog/templates/account/registration_form.html#L3)，[`templates/account/result.html:2`](../src/DjangoBlog/templates/account/result.html#L2)，[`templates/blog/article_archives.html:4`](../src/DjangoBlog/templates/blog/article_archives.html#L4)，[`templates/blog/article_detail.html:4`](../src/DjangoBlog/templates/blog/article_detail.html#L4)，[`templates/blog/article_index.html:3`](../src/DjangoBlog/templates/blog/article_index.html#L3)，[`templates/blog/error_page.html:4`](../src/DjangoBlog/templates/blog/error_page.html#L4)，[`templates/blog/links_list.html:4`](../src/DjangoBlog/templates/blog/links_list.html#L4)，[`templates/blog/tags/article_info.html:3`](../src/DjangoBlog/templates/blog/tags/article_info.html#L3)，[`templates/blog/tags/article_info_highlight.html:3`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L3)，[`templates/blog/tags/article_meta_info.html:1`](../src/DjangoBlog/templates/blog/tags/article_meta_info.html#L1)，[`templates/blog/tags/article_tag_list.html:1`](../src/DjangoBlog/templates/blog/tags/article_tag_list.html#L1)，[`templates/blog/tags/sidebar.html:2`](../src/DjangoBlog/templates/blog/tags/sidebar.html#L2)，[`templates/oauth/oauth_applications.html:1`](../src/DjangoBlog/templates/oauth/oauth_applications.html#L1)，[`templates/plugins/article_recommendation/bottom_widget.html:1`](../src/DjangoBlog/templates/plugins/article_recommendation/bottom_widget.html#L1)，[`templates/plugins/article_recommendation/sidebar_widget.html:1`](../src/DjangoBlog/templates/plugins/article_recommendation/sidebar_widget.html#L1)，[`templates/search/search.html:3`](../src/DjangoBlog/templates/search/search.html#L3)，[`templates/share_layout/base.html:3`](../src/DjangoBlog/templates/share_layout/base.html#L3)，[`templates/share_layout/base.html:177`](../src/DjangoBlog/templates/share_layout/base.html#L177)，[`templates/share_layout/base_account.html:2`](../src/DjangoBlog/templates/share_layout/base_account.html#L2)，[`templates/share_layout/footer.html:1`](../src/DjangoBlog/templates/share_layout/footer.html#L1)，[`templates/share_layout/nav.html:2`](../src/DjangoBlog/templates/share_layout/nav.html#L2) |
| `oauth_tags` | [`templates/account/login.html:133`](../src/DjangoBlog/templates/account/login.html#L133)，[`templates/blog/article_detail.html:165`](../src/DjangoBlog/templates/blog/article_detail.html#L165) |
| `static` | [`templates/account/forget_password.html:3`](../src/DjangoBlog/templates/account/forget_password.html#L3)，[`templates/account/login.html:2`](../src/DjangoBlog/templates/account/login.html#L2)，[`templates/account/registration_form.html:2`](../src/DjangoBlog/templates/account/registration_form.html#L2)，[`templates/oauth/oauth_applications.html:2`](../src/DjangoBlog/templates/oauth/oauth_applications.html#L2)，[`templates/oauth/require_email.html:3`](../src/DjangoBlog/templates/oauth/require_email.html#L3)，[`templates/share_layout/base.html:1`](../src/DjangoBlog/templates/share_layout/base.html#L1)，[`templates/share_layout/base_account.html:1`](../src/DjangoBlog/templates/share_layout/base_account.html#L1) |
| `vite_tags` | [`templates/share_layout/base.html:5`](../src/DjangoBlog/templates/share_layout/base.html#L5)，[`templates/share_layout/base_account.html:4`](../src/DjangoBlog/templates/share_layout/base_account.html#L4) |

## `inclusion_tag` 渲染关系

| 注册函数 / 证据 | 渲染片段 | 模板调用 / 证据 |
|---|---|---|
| `load_breadcrumb` [`blog/templatetags/blog_tags.py:210`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L210) | `blog/tags/breadcrumb.html` | [`templates/blog/article_detail.html:25`](../src/DjangoBlog/templates/blog/article_detail.html#L25)，[`templates/blog/tags/article_info_highlight.html:57`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L57) |
| `load_articletags` [`blog/templatetags/blog_tags.py:231`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L231) | `blog/tags/article_tag_list.html` | 当前 HTML 模板未调用（保留的注册能力） |
| `load_sidebar` [`blog/templatetags/blog_tags.py:251`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L251) | `blog/tags/sidebar.html` | [`templates/blog/article_archives.html:83`](../src/DjangoBlog/templates/blog/article_archives.html#L83)，[`templates/blog/article_detail.html:178`](../src/DjangoBlog/templates/blog/article_detail.html#L178)，[`templates/blog/article_detail.html:193`](../src/DjangoBlog/templates/blog/article_detail.html#L193)，[`templates/blog/article_index.html:61`](../src/DjangoBlog/templates/blog/article_index.html#L61)，[`templates/blog/article_index.html:76`](../src/DjangoBlog/templates/blog/article_index.html#L76)，[`templates/blog/error_page.html:63`](../src/DjangoBlog/templates/blog/error_page.html#L63)，[`templates/blog/links_list.html:49`](../src/DjangoBlog/templates/blog/links_list.html#L49)，[`templates/search/search.html:94`](../src/DjangoBlog/templates/search/search.html#L94) |
| `load_article_metas` [`blog/templatetags/blog_tags.py:326`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L326) | `blog/tags/article_meta_info.html` | [`templates/blog/tags/article_info_highlight.html:92`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L92) |
| `load_pagination_info` [`blog/templatetags/blog_tags.py:339`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L339) | `blog/tags/article_pagination.html` | [`templates/blog/article_index.html:54`](../src/DjangoBlog/templates/blog/article_index.html#L54) |
| `load_article_detail` [`blog/templatetags/blog_tags.py:409`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L409) | `blog/tags/article_info.html` | [`templates/blog/article_index.html:48`](../src/DjangoBlog/templates/blog/article_index.html#L48)，[`templates/search/search.html:44`](../src/DjangoBlog/templates/search/search.html#L44) |
| `load_article_detail_with_highlight` [`blog/templatetags/blog_tags.py:430`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L430) | `blog/tags/article_info_highlight.html` | 当前 HTML 模板未调用（保留的注册能力） |
| `plugin_compressed_css` [`blog/templatetags/blog_tags.py:684`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L684) | `plugins/css_includes.html` | [`templates/share_layout/base.html:160`](../src/DjangoBlog/templates/share_layout/base.html#L160) |
| `plugin_compressed_js` [`blog/templatetags/blog_tags.py:698`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L698) | `plugins/js_includes.html` | [`templates/share_layout/base.html:199`](../src/DjangoBlog/templates/share_layout/base.html#L199) |
| `show_comment_item` [`comments/templatetags/comments_tags.py:23`](../src/DjangoBlog/comments/templatetags/comments_tags.py#L23) | `comments/tags/comment_item.html` | 当前 HTML 模板未调用（保留的注册能力） |
| `load_oauth_applications` [`oauth/templatetags/oauth_tags.py:9`](../src/DjangoBlog/oauth/templatetags/oauth_tags.py#L9) | `oauth/oauth_applications.html` | [`templates/account/login.html:147`](../src/DjangoBlog/templates/account/login.html#L147)，[`templates/blog/article_detail.html:167`](../src/DjangoBlog/templates/blog/article_detail.html#L167) |

## 其他项目自定义 tag / filter 调用

下表只列出当前 HTML 模板真正调用的项目自定义函数。注册但未使用的函数可在源码中找到，不能据此推断当前页面渲染关系。

| Tag 库与函数 / 注册证据 | 类型 | 模板调用 / 证据 |
|---|---|---|
| `blog_tags.head_meta` [`blog/templatetags/blog_tags.py:29`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L29) | `simple_tag` | [`templates/share_layout/base.html:17`](../src/DjangoBlog/templates/share_layout/base.html#L17) |
| `blog_tags.datetimeformat` [`blog/templatetags/blog_tags.py:43`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L43) | `simple_tag` | [`templates/blog/tags/article_meta_info.html:19`](../src/DjangoBlog/templates/blog/tags/article_meta_info.html#L19)，[`templates/blog/tags/article_meta_info.html:20`](../src/DjangoBlog/templates/blog/tags/article_meta_info.html#L20)，[`templates/blog/tags/article_meta_info.html:24`](../src/DjangoBlog/templates/blog/tags/article_meta_info.html#L24) |
| `blog_tags.sidebar_markdown` [`blog/templatetags/blog_tags.py:69`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L69) | `filter` | [`templates/blog/tags/sidebar.html:16`](../src/DjangoBlog/templates/blog/tags/sidebar.html#L16) |
| `blog_tags.render_article_content` [`blog/templatetags/blog_tags.py:76`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L76) | `simple_tag` | [`templates/blog/article_detail.html:85`](../src/DjangoBlog/templates/blog/article_detail.html#L85)，[`templates/blog/tags/article_info.html:53`](../src/DjangoBlog/templates/blog/tags/article_info.html#L53)，[`templates/blog/tags/article_info_highlight.html:73`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L73)，[`templates/blog/tags/article_info_highlight.html:87`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L87) |
| `blog_tags.get_markdown_toc` [`blog/templatetags/blog_tags.py:130`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L130) | `simple_tag` | [`templates/blog/article_detail.html:68`](../src/DjangoBlog/templates/blog/article_detail.html#L68)，[`templates/blog/tags/article_info_highlight.html:81`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L81) |
| `blog_tags.current_nav_item` [`blog/templatetags/blog_tags.py:137`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L137) | `simple_tag` | [`templates/share_layout/nav.html:33`](../src/DjangoBlog/templates/share_layout/nav.html#L33) |
| `blog_tags.comment_markdown` [`blog/templatetags/blog_tags.py:154`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L154) | `filter` | [`templates/comments/tags/comment_item.html:29`](../src/DjangoBlog/templates/comments/tags/comment_item.html#L29)，[`templates/comments/tags/comment_item_modern.html:68`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L68)，[`templates/comments/tags/comment_item_tree.html:37`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L37) |
| `blog_tags.to_json` [`blog/templatetags/blog_tags.py:161`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L161) | `filter` | [`templates/comments/tags/comment_item_modern.html:76`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L76) |
| `blog_tags.get_reactions_for_user` [`blog/templatetags/blog_tags.py:173`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L173) | `filter` | [`templates/comments/tags/comment_item_modern.html:76`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L76) |
| `blog_tags.highlight_search_term` [`blog/templatetags/blog_tags.py:452`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L452) | `filter` | [`templates/blog/tags/article_info.html:35`](../src/DjangoBlog/templates/blog/tags/article_info.html#L35)，[`templates/blog/tags/article_info.html:42`](../src/DjangoBlog/templates/blog/tags/article_info.html#L42) |
| `blog_tags.gravatar_url` [`blog/templatetags/blog_tags.py:520`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L520) | `filter` | [`templates/blog/tags/sidebar.html:65`](../src/DjangoBlog/templates/blog/tags/sidebar.html#L65)，[`templates/comments/tags/comment_item.html:6`](../src/DjangoBlog/templates/comments/tags/comment_item.html#L6)，[`templates/comments/tags/comment_item.html:7`](../src/DjangoBlog/templates/comments/tags/comment_item.html#L7)，[`templates/comments/tags/comment_item_modern.html:15`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L15)，[`templates/comments/tags/comment_item_modern.html:16`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L16)，[`templates/comments/tags/comment_item_tree.html:7`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L7)，[`templates/comments/tags/comment_item_tree.html:8`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L8) |
| `blog_tags.query` [`blog/templatetags/blog_tags.py:564`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L564) | `simple_tag` | [`templates/comments/tags/comment_item_modern.html:233`](../src/DjangoBlog/templates/comments/tags/comment_item_modern.html#L233)，[`templates/comments/tags/comment_item_tree.html:45`](../src/DjangoBlog/templates/comments/tags/comment_item_tree.html#L45)，[`templates/share_layout/nav.html:42`](../src/DjangoBlog/templates/share_layout/nav.html#L42)，[`templates/share_layout/nav.html:44`](../src/DjangoBlog/templates/share_layout/nav.html#L44)，[`templates/share_layout/nav.html:207`](../src/DjangoBlog/templates/share_layout/nav.html#L207)，[`templates/share_layout/nav.html:209`](../src/DjangoBlog/templates/share_layout/nav.html#L209)，[`templates/share_layout/nav_node.html:5`](../src/DjangoBlog/templates/share_layout/nav_node.html#L5)，[`templates/share_layout/nav_node_mobile.html:2`](../src/DjangoBlog/templates/share_layout/nav_node_mobile.html#L2) |
| `blog_tags.render_plugin_widgets` [`blog/templatetags/blog_tags.py:583`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L583) | `simple_tag` | [`templates/blog/article_detail.html:141`](../src/DjangoBlog/templates/blog/article_detail.html#L141)，[`templates/blog/tags/article_info_highlight.html:97`](../src/DjangoBlog/templates/blog/tags/article_info_highlight.html#L97) |
| `vite_tags.vite_js` [`blog/templatetags/vite_tags.py:87`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L87) | `simple_tag` | [`templates/share_layout/base.html:154`](../src/DjangoBlog/templates/share_layout/base.html#L154)，[`templates/share_layout/base_account.html:47`](../src/DjangoBlog/templates/share_layout/base_account.html#L47) |

### 已注册但当前 HTML 未调用

这些函数不应画成当前页面的渲染边。

| 库 / 函数 / 注册证据 | 类型 |
|---|---|
| `blog_tags.timeformat` [`blog/templatetags/blog_tags.py:34`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L34) | `simple_tag` |
| `blog_tags.custom_markdown` [`blog/templatetags/blog_tags.py:52`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L52) | `filter` |
| `blog_tags.truncatechars_content` [`blog/templatetags/blog_tags.py:188`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L188) | `filter` |
| `blog_tags.truncate` [`blog/templatetags/blog_tags.py:202`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L202) | `filter` |
| `blog_tags.highlight_content` [`blog/templatetags/blog_tags.py:477`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L477) | `filter` |
| `blog_tags.gravatar` [`blog/templatetags/blog_tags.py:555`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L555) | `filter` |
| `blog_tags.addstr` [`blog/templatetags/blog_tags.py:575`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L575) | `filter` |
| `blog_tags.plugin_critical_head_resources` [`blog/templatetags/blog_tags.py:620`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L620) | `simple_tag` |
| `blog_tags.plugin_head_resources` [`blog/templatetags/blog_tags.py:644`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L644) | `simple_tag` |
| `blog_tags.plugin_body_resources` [`blog/templatetags/blog_tags.py:664`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L664) | `simple_tag` |
| `blog_tags.plugin_widget` [`blog/templatetags/blog_tags.py:714`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L714) | `simple_tag` |
| `vite_tags.vite_asset` [`blog/templatetags/vite_tags.py:62`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L62) | `simple_tag` |
| `vite_tags.vite_css` [`blog/templatetags/vite_tags.py:137`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L137) | `simple_tag` |
| `vite_tags.vite_preload` [`blog/templatetags/vite_tags.py:169`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L169) | `simple_tag` |
| `vite_tags.is_vite_dev_mode` [`blog/templatetags/vite_tags.py:202`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L202) | `simple_tag` |
| `vite_tags.vite_dev_server_url` [`blog/templatetags/vite_tags.py:220`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L220) | `simple_tag` |
| `comments_tags.parse_commenttree` [`comments/templatetags/comments_tags.py:6`](../src/DjangoBlog/comments/templatetags/comments_tags.py#L6) | `simple_tag` |

## 其他实际渲染路径与边界

- [`templates/blog/article_detail.html:141`](../src/DjangoBlog/templates/blog/article_detail.html#L141) 调用 `render_plugin_widgets 'article_bottom'`；[`blog/templatetags/blog_tags.py:583`](../src/DjangoBlog/blog/templatetags/blog_tags.py#L583) 遍历已加载插件，调用 `render_position_widget`。文章推荐插件在 [`plugins/article_recommendation/plugin.py:53`](../src/DjangoBlog/plugins/article_recommendation/plugin.py#L53) 中调用 `render_template('bottom_widget.html', ...)`，最终经 [`djangoblog/plugin_manage/base_plugin.py:150`](../src/DjangoBlog/djangoblog/plugin_manage/base_plugin.py#L150) 拼成 `plugins/article_recommendation/bottom_widget.html` 并由第 153 行 `render_to_string` 渲染。这是运行时插件调用链，不是 `include` 或继承。
- [`plugins/article_recommendation/plugin.py:83`](../src/DjangoBlog/plugins/article_recommendation/plugin.py#L83) 同样可渲染 `sidebar_widget.html`；当前 `blog/tags/sidebar.html` 没有调用 `render_plugin_widgets 'sidebar'`，因此图中将其标为可用组件而非当前页面的直接依赖。
- [`templates/share_layout/base.html:154`](../src/DjangoBlog/templates/share_layout/base.html#L154) 与 [`templates/share_layout/base_account.html:47`](../src/DjangoBlog/templates/share_layout/base_account.html#L47) 调用 `vite_js`；实现见 [`blog/templatetags/vite_tags.py:87`](../src/DjangoBlog/blog/templatetags/vite_tags.py#L87)，读取 manifest 或开发服务器 URL 并生成资源标签，不渲染 Django HTML 片段。
- [`templates/blog/article_detail.html:167`](../src/DjangoBlog/templates/blog/article_detail.html#L167) 和 [`templates/account/login.html:147`](../src/DjangoBlog/templates/account/login.html#L147) 调用 `load_oauth_applications`，其 `inclusion_tag` 指向 `oauth/oauth_applications.html`；仅 `{% load oauth_tags %}` 本身不会显示登录入口。
- `comments_tags.show_comment_item` 注册于 [`comments/templatetags/comments_tags.py:23`](../src/DjangoBlog/comments/templatetags/comments_tags.py#L23)，但当前模板未调用；现代评论页直接 `include` 评论项。虽然两个评论列表都 `load comments_tags`，它们并未调用该库的函数。`nav_node.html` 自递归片段在本基线没有从 `nav.html` 被包含，不能画成导航页的实际调用。

## 核对方法

在仓库根目录运行 `python3 doc/tools/build_template_package_artifacts.py` 会重新扫描并生成本清单、`.drawio`、`.svg` 与 `.png`。脚本校验所有静态目标存在，固定计数为 12 个 `extends`、10 个 `include` 和 67 个 `load`；数量变化时应重新审查图中的包级摘要关系。PNG 导出需要 Pillow；SVG 和 draw.io 文件只用 Python 标准库生成。
