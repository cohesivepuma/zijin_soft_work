"""Local-only settings for task ②; never point this module at shared data."""
import os
from pathlib import Path

from djangoblog.settings import *  # noqa: F403

AUDIT_ROOT = Path(os.environ['PAGE_AUDIT_WORK_DIR']).resolve()
AUDIT_ROOT.mkdir(parents=True, exist_ok=True)
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3',
                         'NAME': str(AUDIT_ROOT / 'pages.sqlite3')}}
DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost', 'testserver']
# Existing upstream guard suppresses search-engine submission during fixture saves.
TESTING = True
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
HAYSTACK_CONNECTIONS = {'default': {
    'ENGINE': 'djangoblog.whoosh_cn_backend.WhooshEngine',
    'PATH': str(AUDIT_ROOT / 'whoosh_index'),
}}
MEDIA_ROOT = str(AUDIT_ROOT / 'uploads')
LOGGING = {'version': 1, 'disable_existing_loggers': False,
           'handlers': {'console': {'class': 'logging.StreamHandler'}},
           'root': {'handlers': ['console'], 'level': 'WARNING'}}
