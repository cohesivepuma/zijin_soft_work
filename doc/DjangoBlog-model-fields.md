# DjangoBlog 完整字段清单

源码版本：`0b253735ff1a86f3940e55286052e31d35d7d680`。

本清单由安全 AST 解析生成；不执行上游 Python 文件。包含继承字段及隐式主键；M2M 是关系字段，不是主表中的单列。
字段集合、类型、可空、唯一、主键、长度、关联目标和删除策略已与20份迁移静态终态核对。BlogUser 的13个框架继承字段取自项目迁移，未独立运行 Django 框架反射；其余110个有效字段从当前源码及主键配置解析。默认值/choices 保留源码表达式，未宣称执行了数据库迁移。

## BlogUser · `accounts_bloguser`

源码：[第11行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/accounts/models.py#L11)；父类：`AbstractUser`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `accounts/migrations/0001_initial.py:21` |
| `password` | `CharField(128)` | NOT NULL | `"未设置"` | `accounts/migrations/0001_initial.py:22` |
| `last_login` | `DateTimeField` | NULL; blank=True | `"未设置"` | `accounts/migrations/0001_initial.py:23` |
| `is_superuser` | `BooleanField` | NOT NULL | `false` | `accounts/migrations/0001_initial.py:24` |
| `username` | `CharField(150)` | NOT NULL; UNIQUE | `"未设置"` | `accounts/migrations/0001_initial.py:25` |
| `first_name` | `CharField(150)` | NOT NULL; blank=True | `"未设置"` | `accounts/migrations/0001_initial.py:26` |
| `last_name` | `CharField(150)` | NOT NULL; blank=True | `"未设置"` | `accounts/migrations/0001_initial.py:27` |
| `email` | `EmailField(254)` | NOT NULL; blank=True | `"未设置"` | `accounts/migrations/0001_initial.py:28` |
| `is_staff` | `BooleanField` | NOT NULL | `false` | `accounts/migrations/0001_initial.py:29` |
| `is_active` | `BooleanField` | NOT NULL | `true` | `accounts/migrations/0001_initial.py:30` |
| `date_joined` | `DateTimeField` | NOT NULL | `"django.utils.timezone.now"` | `accounts/migrations/0001_initial.py:31` |
| `groups` | `ManyToManyField` | blank=True; → auth.group | `"未设置"` | `accounts/migrations/0001_initial.py:36` |
| `user_permissions` | `ManyToManyField` | blank=True; → auth.permission | `"未设置"` | `accounts/migrations/0001_initial.py:37` |
| `nickname` | `CharField(100)` | NOT NULL; blank=True | `"未设置"` | `accounts/models.py:12` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `accounts/models.py:13` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `accounts/models.py:14` |
| `source` | `CharField(100)` | NOT NULL; blank=True | `"未设置"` | `accounts/models.py:15` |

## Article · `blog_article`

源码：[第62行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/blog/models.py#L62)；父类：`BaseModel`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `AutoField` | NOT NULL; PK | `"未设置"` | `blog/models.py:30` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:31` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:32` |
| `title` | `CharField(200)` | NOT NULL; UNIQUE | `"未设置"` | `blog/models.py:76` |
| `body` | `MDTextField` | NOT NULL | `"未设置"` | `blog/models.py:77` |
| `pub_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:78` |
| `status` | `CharField(1)` | NOT NULL | `"p"` | `blog/models.py:80` |
| `comment_status` | `CharField(1)` | NOT NULL | `"o"` | `blog/models.py:85` |
| `type` | `CharField(1)` | NOT NULL | `"a"` | `blog/models.py:90` |
| `views` | `PositiveIntegerField` | NOT NULL | `0` | `blog/models.py:91` |
| `author` | `ForeignKey` | NOT NULL; → accounts.bloguser; CASCADE | `"未设置"` | `blog/models.py:92` |
| `article_order` | `IntegerField` | NOT NULL | `0` | `blog/models.py:98` |
| `show_toc` | `BooleanField` | NOT NULL | `false` | `blog/models.py:100` |
| `category` | `ForeignKey` | NOT NULL; → blog.category; CASCADE | `"未设置"` | `blog/models.py:101` |
| `tags` | `ManyToManyField` | blank=True; → blog.tag | `"未设置"` | `blog/models.py:107` |

## Category · `blog_category`

源码：[第191行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/blog/models.py#L191)；父类：`BaseModel`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `AutoField` | NOT NULL; PK | `"未设置"` | `blog/models.py:30` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:31` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:32` |
| `name` | `CharField(30)` | NOT NULL; UNIQUE | `"未设置"` | `blog/models.py:193` |
| `parent_category` | `ForeignKey` | NULL; blank=True; → blog.category; CASCADE | `"未设置"` | `blog/models.py:194` |
| `slug` | `SlugField(60)` | NOT NULL; blank=True | `"no-slug"` | `blog/models.py:200` |
| `index` | `IntegerField` | NOT NULL | `0` | `blog/models.py:201` |

## Tag · `blog_tag`

源码：[第254行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/blog/models.py#L254)；父类：`BaseModel`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `AutoField` | NOT NULL; PK | `"未设置"` | `blog/models.py:30` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:31` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:32` |
| `name` | `CharField(30)` | NOT NULL; UNIQUE | `"未设置"` | `blog/models.py:256` |
| `slug` | `SlugField(60)` | NOT NULL; blank=True | `"no-slug"` | `blog/models.py:257` |

## Links · `blog_links`

源码：[第275行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/blog/models.py#L275)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `name` | `CharField(30)` | NOT NULL; UNIQUE | `"未设置"` | `blog/models.py:278` |
| `link` | `URLField` | NOT NULL | `"未设置"` | `blog/models.py:279` |
| `sequence` | `IntegerField` | NOT NULL; UNIQUE | `"未设置"` | `blog/models.py:280` |
| `is_enable` | `BooleanField` | NOT NULL | `true` | `blog/models.py:281` |
| `show_type` | `CharField(1)` | NOT NULL | `"LinkShowType.I"` | `blog/models.py:283` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:288` |
| `last_mod_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:289` |

## SideBar · `blog_sidebar`

源码：[第300行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/blog/models.py#L300)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `name` | `CharField(100)` | NOT NULL | `"未设置"` | `blog/models.py:302` |
| `content` | `TextField` | NOT NULL | `"未设置"` | `blog/models.py:303` |
| `sequence` | `IntegerField` | NOT NULL; UNIQUE | `"未设置"` | `blog/models.py:304` |
| `is_enable` | `BooleanField` | NOT NULL | `true` | `blog/models.py:305` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:306` |
| `last_mod_time` | `DateTimeField` | NOT NULL | `"now"` | `blog/models.py:307` |

## BlogSettings · `blog_blogsettings`

源码：[第318行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/blog/models.py#L318)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `site_name` | `CharField(200)` | NOT NULL | `""` | `blog/models.py:332` |
| `site_description` | `TextField(1000)` | NOT NULL | `""` | `blog/models.py:338` |
| `site_seo_description` | `TextField(1000)` | NOT NULL | `""` | `blog/models.py:344` |
| `site_keywords` | `TextField(1000)` | NOT NULL | `""` | `blog/models.py:346` |
| `article_sub_length` | `IntegerField` | NOT NULL | `300` | `blog/models.py:352` |
| `sidebar_article_count` | `IntegerField` | NOT NULL | `10` | `blog/models.py:353` |
| `sidebar_comment_count` | `IntegerField` | NOT NULL | `5` | `blog/models.py:354` |
| `article_comment_count` | `IntegerField` | NOT NULL | `5` | `blog/models.py:355` |
| `show_google_adsense` | `BooleanField` | NOT NULL | `false` | `blog/models.py:356` |
| `google_adsense_codes` | `TextField(2000)` | NULL; blank=True | `""` | `blog/models.py:357` |
| `open_site_comment` | `BooleanField` | NOT NULL | `true` | `blog/models.py:359` |
| `color_scheme` | `CharField(20)` | NOT NULL | `"purple"` | `blog/models.py:360` |
| `global_header` | `TextField` | NULL; blank=True | `""` | `blog/models.py:366` |
| `global_footer` | `TextField` | NULL; blank=True | `""` | `blog/models.py:367` |
| `beian_code` | `CharField(2000)` | NULL; blank=True | `""` | `blog/models.py:368` |
| `analytics_code` | `TextField(1000)` | NOT NULL | `""` | `blog/models.py:374` |
| `show_gongan_code` | `BooleanField` | NOT NULL | `false` | `blog/models.py:380` |
| `gongan_beiancode` | `TextField(2000)` | NULL; blank=True | `""` | `blog/models.py:382` |
| `comment_need_review` | `BooleanField` | NOT NULL | `false` | `blog/models.py:388` |

## Comment · `comments_comment`

源码：[第11行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/comments/models.py#L11)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `body` | `TextField(300)` | NOT NULL | `"未设置"` | `comments/models.py:12` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `comments/models.py:13` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `comments/models.py:14` |
| `author` | `ForeignKey` | NOT NULL; → accounts.bloguser; CASCADE | `"未设置"` | `comments/models.py:15` |
| `article` | `ForeignKey` | NOT NULL; → blog.article; CASCADE | `"未设置"` | `comments/models.py:19` |
| `parent_comment` | `ForeignKey` | NULL; blank=True; → comments.comment; CASCADE | `"未设置"` | `comments/models.py:23` |
| `is_enable` | `BooleanField` | NOT NULL | `false` | `comments/models.py:29` |

## CommentReaction · `comments_commentreaction`

源码：[第94行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/comments/models.py#L94)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `comment` | `ForeignKey` | NOT NULL; → comments.comment; CASCADE | `"未设置"` | `comments/models.py:109` |
| `user` | `ForeignKey` | NOT NULL; → accounts.bloguser; CASCADE | `"未设置"` | `comments/models.py:115` |
| `reaction_type` | `CharField(10)` | NOT NULL | `"未设置"` | `comments/models.py:120` |
| `created_at` | `DateTimeField` | NOT NULL | `"未设置"` | `comments/models.py:125` |

## OAuthUser · `oauth_oauthuser`

源码：[第9行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/oauth/models.py#L9)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `author` | `ForeignKey` | NULL; blank=True; → accounts.bloguser; CASCADE | `"未设置"` | `oauth/models.py:10` |
| `openid` | `CharField(50)` | NOT NULL | `"未设置"` | `oauth/models.py:16` |
| `nickname` | `CharField(50)` | NOT NULL | `"未设置"` | `oauth/models.py:17` |
| `token` | `CharField(150)` | NULL; blank=True | `"未设置"` | `oauth/models.py:18` |
| `picture` | `CharField(350)` | NULL; blank=True | `"未设置"` | `oauth/models.py:19` |
| `type` | `CharField(50)` | NOT NULL | `"未设置"` | `oauth/models.py:20` |
| `email` | `CharField(50)` | NULL; blank=True | `"未设置"` | `oauth/models.py:21` |
| `metadata` | `TextField` | NULL; blank=True | `"未设置"` | `oauth/models.py:22` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `oauth/models.py:23` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `oauth/models.py:24` |

## OAuthConfig · `oauth_oauthconfig`

源码：[第35行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/oauth/models.py#L35)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `type` | `CharField(10)` | NOT NULL | `"a"` | `oauth/models.py:43` |
| `appkey` | `CharField(200)` | NOT NULL | `"未设置"` | `oauth/models.py:44` |
| `appsecret` | `CharField(200)` | NOT NULL | `"未设置"` | `oauth/models.py:45` |
| `callback_url` | `CharField(200)` | NOT NULL | `""` | `oauth/models.py:46` |
| `is_enable` | `BooleanField` | NOT NULL | `true` | `oauth/models.py:51` |
| `creation_time` | `DateTimeField` | NOT NULL | `"now"` | `oauth/models.py:53` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"now"` | `oauth/models.py:54` |

## commands · `servermanager_commands`

源码：[第5行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/servermanager/models.py#L5)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `title` | `CharField(300)` | NOT NULL | `"未设置"` | `servermanager/models.py:6` |
| `command` | `CharField(2000)` | NOT NULL | `"未设置"` | `servermanager/models.py:7` |
| `describe` | `CharField(300)` | NOT NULL | `"未设置"` | `servermanager/models.py:8` |
| `creation_time` | `DateTimeField` | NOT NULL | `"未设置"` | `servermanager/models.py:9` |
| `last_modify_time` | `DateTimeField` | NOT NULL | `"未设置"` | `servermanager/models.py:10` |

## EmailSendLog · `servermanager_emailsendlog`

源码：[第20行](https://github.com/liangliangyy/DjangoBlog/blob/0b253735ff1a86f3940e55286052e31d35d7d680/servermanager/models.py#L20)；父类：`models.Model`。

| 字段 | Django 类型 | 约束 | 默认值（源码表达式） | 来源 |
| --- | --- | --- | --- | --- |
| `id` | `BigAutoField` | NOT NULL; PK | `"未设置"` | `djangoblog/settings.py:448` |
| `emailto` | `CharField(300)` | NOT NULL | `"未设置"` | `servermanager/models.py:21` |
| `title` | `CharField(2000)` | NOT NULL | `"未设置"` | `servermanager/models.py:22` |
| `content` | `TextField` | NOT NULL | `"未设置"` | `servermanager/models.py:23` |
| `send_result` | `BooleanField` | NOT NULL | `false` | `servermanager/models.py:24` |
| `creation_time` | `DateTimeField` | NOT NULL | `"未设置"` | `servermanager/models.py:25` |
