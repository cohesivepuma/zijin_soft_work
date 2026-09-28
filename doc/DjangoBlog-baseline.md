# DjangoBlog 源码基线

- 上游仓库：<https://github.com/liangliangyy/DjangoBlog>
- 固定提交：[`0b253735ff1a86f3940e55286052e31d35d7d680`](https://github.com/liangliangyy/DjangoBlog/commit/0b253735ff1a86f3940e55286052e31d35d7d680)
- 课程仓库目录：`src/DjangoBlog/`
- 上游许可证：MIT，原始 `LICENSE` 保留在源码目录中。

本次导入的是上游提交的完整工作树，不包含上游 `.git`。已有的 `doc/数据模型分析.md` 使用同一提交，后续截图、模板关系图和文档也应标注这一版本，避免不同版本的代码与图混用。基线导入不代表已完成数据库初始化、页面截图或运行测试。

## 运行入口

在 `src/DjangoBlog/` 目录运行项目。上游 `README.md` 给出完整安装说明；主要入口为 `manage.py`、`djangoblog/settings.py` 和 `djangoblog/urls.py`。项目要求 Python 3.10+，默认使用 MySQL；数据库名称、账号、密码、地址和端口可通过 `DJANGO_MYSQL_*` 环境变量配置，不要将真实凭据提交到仓库。

已有迁移文件，初始化现有模型时先执行 `python manage.py migrate`，再执行 `python manage.py createsuperuser`。前端依赖和资源由 `frontend/package-lock.json` 与 `frontend/package.json` 管理，可在项目目录执行 `npm ci --prefix frontend` 和 `npm run build --prefix frontend`。安装 Python 依赖和准备好数据库后，用 `python manage.py runserver` 启动本地服务。

`python manage.py create_testdata` 会生成通用的测试用户、分类、标签和 `nice title` 文章，仅适合快速检查页面。小组①需要根据选定的博客内容主题制作自己的测试数据，并记录初始化与核验步骤。

## 协作约定

个人分支从最新 `develop` 开始；成员各自推送并向 `develop` 发 Pull Request，组长审核合并。所有任务完成后再将 `develop` 合并到 `master`。当前 GitHub 默认分支是 `master`，克隆后不要直接在默认分支开展这些任务。
