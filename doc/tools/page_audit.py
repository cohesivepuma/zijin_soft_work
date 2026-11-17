"""Run task ② against real Django routes/templates and task ①'s pinned data.

Run from the repository root. PAGE_AUDIT_WORK_DIR must be outside the repository.
This helper does not change application source or copy task ① into the PR.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
APP = REPO / 'src' / 'DjangoBlog'
OUT = REPO / 'doc' / 'page-navigation'
DATA_COMMIT = 'd886ca5da0ceb442da8ad3e3d0608156d2072225'
DATA_PATH = 'src/DjangoBlog/blog/management/commands/load_theme_data.py'


def initialize():
    work = Path(os.environ['PAGE_AUDIT_WORK_DIR']).resolve()
    if work == REPO or REPO in work.parents:
        raise SystemExit('PAGE_AUDIT_WORK_DIR must be outside the Git checkout')
    work.mkdir(parents=True, exist_ok=True)
    sys.path[:0] = [str(APP), str(Path(__file__).parent)]
    os.environ['DJANGO_SETTINGS_MODULE'] = 'page_audit_settings'
    import django
    django.setup()
    return work


def seed(work):
    from django.core.management import call_command
    from django.contrib.auth import get_user_model
    from django.contrib.sites.models import Site
    from blog.models import Article, BlogSettings

    call_command('migrate', interactive=False, verbosity=0)
    Site.objects.update_or_create(pk=1, defaults={
        'domain': '127.0.0.1:8765', 'name': '软件工程团队实践'})
    author, _ = get_user_model().objects.get_or_create(
        username='page_audit', defaults={'email': 'page-audit@example.invalid',
                                         'is_active': True})
    author.set_unusable_password()
    author.save()
    # Read the other member's pinned input without cherry-picking their work.
    data = subprocess.check_output(['git', 'show', f'{DATA_COMMIT}:{DATA_PATH}'], cwd=REPO)
    module_path = work / 'load_theme_data.py'
    module_path.write_bytes(data)
    spec = importlib.util.spec_from_file_location('page_audit_theme', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.Command().handle(author=author.username)
    module.Command().handle(author=author.username)
    BlogSettings.objects.update_or_create(pk=1, defaults={
        'site_name': '软件工程团队实践',
        'site_description': '需求 · 协作 · 测试 · 交付',
        'site_seo_description': '软件工程课程博客界面验证',
        'site_keywords': '软件工程,团队协作', 'show_google_adsense': False,
        'color_scheme': 'blue'})
    call_command('update_index', verbosity=0)
    article = Article.objects.get(title='从用户故事写出可验收的需求')
    pages = [
        ('home', '首页', '/'),
        ('category', '分类', article.category.get_absolute_url()),
        ('tag', '标签', article.tags.get(name='用户故事').get_absolute_url()),
        ('article', '文章详情', article.get_absolute_url()),
        ('author', '作者', author.get_absolute_url()),
        ('archives', '归档', '/archives.html'),
        ('links', '友情链接', '/links.html'),
        ('search', '搜索', '/search?q=需求'),
        ('login', '登录', '/login/'),
        ('register', '注册', '/register/'),
        ('forget', '找回密码', '/forget_password/'),
    ]
    (work / 'pages.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
    (work / 'data-provenance.json').write_text(json.dumps({
        'task': '①', 'pull_request': 12, 'commit': DATA_COMMIT,
        'path': DATA_PATH, 'sha256': hashlib.sha256(data).hexdigest(),
        'articles': Article.objects.filter(status='p', type='a').count(),
        'extra_articles': 0,
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Seed ready; pages:', json.dumps(pages, ensure_ascii=False))


def inspect(work):
    import django
    from django.test import Client
    from django.test.utils import setup_test_environment
    from django.urls import resolve
    from bs4 import BeautifulSoup

    setup_test_environment()
    client = Client()
    results = []
    for key, label, path in json.loads((work / 'pages.json').read_text(encoding='utf-8')):
        response = client.get(path)
        match = resolve(urlsplit(path).path)
        func = match.func
        cls = getattr(func, 'view_class', None)
        view = f'{cls.__module__}.{cls.__name__}' if cls else f'{func.__module__}.{func.__name__}'
        templates = list(dict.fromkeys(t.name for t in response.templates if t.name))
        soup = BeautifulSoup(response.content, 'html.parser')
        results.append({'id': key, 'page': label, 'path': path,
                        'status': response.status_code, 'route_name': match.view_name,
                        'view': view, 'templates': templates,
                        'title': soup.title.get_text(strip=True) if soup.title else '',
                        'links': [{'text': a.get_text(' ', strip=True), 'href': a.get('href')}
                                  for a in soup.select('a[href]')],
                        'forms': [{'action': f.get('action', ''), 'method': f.get('method', 'get')}
                                  for f in soup.select('form')]})
        assert response.status_code == 200, (path, response.status_code)
    OUT.mkdir(parents=True, exist_ok=True)
    evidence = {'source_commit': subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
        'python': platform.python_version(), 'django': django.get_version(),
        'platform': platform.system(), 'database': 'isolated SQLite',
        'data': json.loads((work / 'data-provenance.json').read_text(encoding='utf-8')),
        'pages': results}
    (OUT / 'route-evidence.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Verified', len(results), 'Django routes and captured rendered template names.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['seed', 'inspect', 'serve'])
    args = parser.parse_args()
    work = initialize()
    if args.command == 'seed':
        seed(work)
    elif args.command == 'inspect':
        inspect(work)
    else:
        from django.core.management import call_command
        call_command('runserver', '127.0.0.1:8765', use_reloader=False)
