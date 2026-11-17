"""Load a small, repeatable software-engineering blog data set."""

from datetime import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from blog.models import Article, Category, Tag
from djangoblog.utils import cache


THEME_CATEGORIES = (
    ("需求与设计", 30),
    ("协作与实现", 20),
    ("测试与交付", 10),
)

THEME_TAGS = (
    "用户故事",
    "需求评审",
    "数据建模",
    "Git协作",
    "代码评审",
    "自动化测试",
    "持续集成",
)

# Titles identify this demo's articles. Refuse to overwrite a title owned by
# another author when the command is run in a shared database.
THEME_ARTICLES = (
    {
        "title": "从用户故事写出可验收的需求",
        "category": "需求与设计",
        "tags": ("用户故事", "需求评审"),
        "body": """# 从用户故事写出可验收的需求

团队开始做博客功能时，先写清谁要用、要完成什么，以及为什么需要它。例如：作为读者，我希望按分类找到文章，以便快速阅读同一主题的内容。

一条可验收的需求还要说明边界：分类页只展示已发布文章；点击文章标题应进入详情页；空分类应给出明确提示。评审时让同伴按这些条件逐项检查，再进入实现阶段。
""",
    },
    {
        "title": "用领域概念梳理博客数据模型",
        "category": "需求与设计",
        "tags": ("数据建模", "需求评审"),
        "body": """# 用领域概念梳理博客数据模型

在动手建表前，先列出文章、分类、标签和作者四个概念。文章属于一个分类，可以关联多个标签，并由一个作者发布。这样的关系直接对应读者在首页、分类页和标签页的浏览方式。

模型评审时重点检查必填字段、唯一约束和删除行为。比如标题应避免重复，文章不能没有分类；迁移完成后，再用少量真实主题数据验证查询结果。
""",
    },
    {
        "title": "用小步提交管理团队协作",
        "category": "协作与实现",
        "tags": ("Git协作", "代码评审"),
        "body": """# 用小步提交管理团队协作

每次提交只解决一个清晰的问题，例如增加分类筛选或修正一个模板链接。提交前查看差异，确认没有密码、数据库文件和他人的未完成修改。

个人分支从最新 develop 更新，通过 Pull Request 讨论变更。评审者可以沿着小提交理解原因，作者也能根据反馈精确修改，减少多人同时编辑同一文件时的冲突。
""",
    },
    {
        "title": "代码评审先看行为再看样式",
        "category": "协作与实现",
        "tags": ("代码评审", "Git协作"),
        "body": """# 代码评审先看行为再看样式

评审一项博客功能时，先核对用户能否完成目标：文章是否真的发布，分类和标签链接是否到达正确列表，详情页是否显示对应内容。

随后检查数据变更是否可重复执行、错误路径是否清楚，最后再讨论排版与命名。把可复现的检查步骤写进 PR，能让同伴验证结论，而不只依赖截图。
""",
    },
    {
        "title": "为博客页面建立回归检查清单",
        "category": "测试与交付",
        "tags": ("自动化测试", "持续集成"),
        "body": """# 为博客页面建立回归检查清单

准备一组固定的已发布文章后，依次打开首页、分类页、标签页和文章详情页。检查状态码、标题、文章数量与跳转地址，避免只看到页面能打开就认为功能正确。

自动化检查适合验证稳定的规则，人工浏览适合发现布局与可读性问题。两种结果都应记录运行命令和环境，便于下一位组员重复验证。
""",
    },
    {
        "title": "上线前验证迁移与内容导入",
        "category": "测试与交付",
        "tags": ("持续集成", "自动化测试"),
        "body": """# 上线前验证迁移与内容导入

在空数据库中先运行已有迁移，再创建管理员并导入主题数据。重复执行导入命令，分类、标签和文章的数量应保持不变；这能发现不必要的重复记录。

最后核对已发布状态和每篇文章的分类、标签，再通过浏览器检查主要页面。数据库凭据只保存在本地环境变量中，不写入版本库。
""",
    },
)


class Command(BaseCommand):
    help = "导入可重复执行的软件工程实践主题分类、标签和已发布文章"

    def add_arguments(self, parser):
        parser.add_argument(
            "--author",
            required=True,
            help="现有用户的用户名；建议先用 createsuperuser 创建本地管理员",
        )

    def handle(self, *args, **options):
        user_model = get_user_model()
        try:
            author = user_model.objects.get(username=options["author"])
        except user_model.DoesNotExist as exc:
            raise CommandError("作者不存在；请先创建管理员或指定现有用户名") from exc

        created = {"categories": 0, "tags": 0, "articles": 0}
        with transaction.atomic():
            categories = {}
            for name, order in THEME_CATEGORIES:
                category, was_created = Category.objects.get_or_create(
                    name=name, defaults={"index": order, "parent_category": None}
                )
                categories[name] = category
                created["categories"] += was_created

            tags = {}
            for name in THEME_TAGS:
                tag, was_created = Tag.objects.get_or_create(name=name)
                tags[name] = tag
                created["tags"] += was_created

            for order, item in enumerate(THEME_ARTICLES, start=1):
                existing = Article.objects.filter(title=item["title"]).first()
                if existing is not None and existing.author_id != author.pk:
                    raise CommandError(
                        f"文章标题已被其他作者使用：{item['title']}；未覆盖该文章"
                    )
                article, was_created = Article.objects.update_or_create(
                    title=item["title"],
                    defaults={
                        "body": item["body"],
                        "category": categories[item["category"]],
                        "author": author,
                        "status": "p",
                        "type": "a",
                        "pub_time": datetime(2026, 9, order, 9, 0),
                        "article_order": 70 - order * 10,
                    },
                )
                article.tags.set(tags[name] for name in item["tags"])
                created["articles"] += was_created

        cache.clear()
        self.stdout.write(
            self.style.SUCCESS(
                "主题数据已同步：分类 3、标签 7、已发布文章 6；"
                f"本次新建 {created['categories']}/{created['tags']}/{created['articles']}。"
            )
        )
