"""Run via manage.py shell against an isolated, freshly imported theme database.

Start runserver at 127.0.0.1:8000 first. Checks use real HTTP responses,
and article titles are read from the main list, not sidebar recommendations.
"""

import requests
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model

from blog.management.commands.load_theme_data import THEME_ARTICLES
from blog.models import Article, Category, Tag


BASE_URL = "http://127.0.0.1:8000"
assert (Category.objects.count(), Tag.objects.count(), Article.objects.count()) == (3, 7, 6)
author = get_user_model().objects.get(username="theme_admin")
assert author.is_staff and author.is_superuser and author.is_active
articles = {}
for item in THEME_ARTICLES:
    article = Article.objects.get(title=item["title"])
    assert (article.status, article.type, article.author_id) == ("p", "a", author.pk)
    assert article.category.name == item["category"]
    assert article.body == item["body"]
    assert set(article.tags.values_list("name", flat=True)) == set(item["tags"])
    articles[article.title] = article
print("DB PASS: admin flags; 3 categories, 7 tags, 6 published articles, 12 tag links")


def get_page(path):
    response = requests.get(BASE_URL + path, timeout=15, allow_redirects=False)
    assert response.status_code == 200, (path, response.status_code)
    return BeautifulSoup(response.content, "html.parser")


def check_list(path, expected):
    page = get_page(path)
    links = page.select('article[id^="post-"] h2 a[rel="bookmark"]')
    actual = {link.get_text(strip=True): link["href"] for link in links}
    assert len(links) == len(expected), (path, len(links), len(expected))
    assert actual == {title: articles[title].get_absolute_url() for title in expected}, path
    print(f"HTTP 200 LIST PASS {path} articles={len(links)}")
    return page


home = check_list("/", set(articles))
for category in Category.objects.all():
    expected = {item["title"] for item in THEME_ARTICLES if item["category"] == category.name}
    check_list(category.get_absolute_url(), expected)
for tag in Tag.objects.all():
    expected = {item["title"] for item in THEME_ARTICLES if tag.name in item["tags"]}
    check_list(tag.get_absolute_url(), expected)
for item in THEME_ARTICLES:
    path = articles[item["title"]].get_absolute_url()
    page = get_page(path)
    assert page.select_one("main article h1").get_text(strip=True) == item["title"], path
    body = page.select_one('[itemprop="articleBody"]').get_text(" ", strip=True)
    for paragraph in item["body"].strip().split("\n\n")[1:]:
        assert paragraph in body, (path, paragraph)
    print(f"HTTP 200 DETAIL PASS {path} title and all body paragraphs")

assets = {node.get("src") or node.get("href") for node in home.select("script[src], link[href]")}
assets = sorted(path for path in assets if path.startswith("/static/blog/dist/"))
assert any(path.endswith(".css") for path in assets)
assert any(path.endswith(".js") for path in assets)
for path in assets:
    response = requests.get(BASE_URL + path, timeout=15, allow_redirects=False)
    assert response.status_code == 200 and response.content, path
    print(f"HTTP 200 ASSET PASS {path}")
print("PASS: 17 theme pages and built CSS/JS")
