"""Safety checks for the repeatable theme import and local notification switch."""

from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from blog.management.commands.load_theme_data import THEME_ARTICLES
from blog.models import Article, Category, Tag


class ThemeDataCommandTests(TestCase):
    def setUp(self):
        self.author = get_user_model().objects.create_user(username="theme_author")

    def run_import(self):
        output = StringIO()
        call_command("load_theme_data", author=self.author.username, stdout=output)
        return output.getvalue()

    def test_import_creates_published_content_once(self):
        self.assertIn("本次新建 3/7/6", self.run_import())
        self.assertEqual(Category.objects.count(), 3)
        self.assertEqual(Tag.objects.count(), 7)
        self.assertEqual(Article.objects.count(), 6)

        original_ids = {}
        for item in THEME_ARTICLES:
            article = Article.objects.get(title=item["title"])
            original_ids[item["title"]] = article.pk
            self.assertEqual((article.status, article.type), ("p", "a"))
            self.assertEqual(article.author_id, self.author.pk)
            self.assertEqual(set(article.tags.values_list("name", flat=True)), set(item["tags"]))

        self.assertIn("本次新建 0/0/0", self.run_import())
        self.assertEqual(Category.objects.count(), 3)
        self.assertEqual(Tag.objects.count(), 7)
        self.assertEqual(Article.objects.count(), 6)
        self.assertEqual(
            dict(Article.objects.values_list("title", "id")), original_ids
        )

    def test_missing_author_leaves_database_unchanged(self):
        with self.assertRaisesMessage(CommandError, "作者不存在"):
            call_command("load_theme_data", author="unknown_author")
        self.assertFalse(Category.objects.exists())
        self.assertFalse(Tag.objects.exists())
        self.assertFalse(Article.objects.exists())

    def test_conflicting_author_rolls_back_the_whole_import(self):
        other = get_user_model().objects.create_user(username="other_author")
        foreign_category = Category.objects.create(name="其他成员分类")
        foreign_article = Article.objects.create(
            title=THEME_ARTICLES[1]["title"],
            body="其他成员原有正文",
            category=foreign_category,
            author=other,
            status="p",
        )

        with self.assertRaisesMessage(CommandError, "文章标题已被其他作者使用"):
            self.run_import()

        foreign_article.refresh_from_db()
        self.assertEqual(foreign_article.body, "其他成员原有正文")
        self.assertEqual(foreign_article.author_id, other.pk)
        self.assertEqual(foreign_article.category_id, foreign_category.pk)
        self.assertEqual(Article.objects.count(), 1)
        self.assertEqual(Category.objects.count(), 1)
        self.assertFalse(Tag.objects.exists())


class SpiderNotifySettingTests(TestCase):
    def test_local_opt_out_suppresses_notification_only(self):
        with patch("djangoblog.blog_signals.SpiderNotify.baidu_notify") as notify:
            with override_settings(TESTING=False, DISABLE_SPIDER_NOTIFY=True):
                Category.objects.create(name="不通知的分类")
            notify.assert_not_called()
            self.assertTrue(Category.objects.filter(name="不通知的分类").exists())

            with override_settings(TESTING=False, DISABLE_SPIDER_NOTIFY=False):
                Category.objects.create(name="正常通知的分类")
            notify.assert_called_once()
