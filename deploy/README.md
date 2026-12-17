# Landau V5 部署手册

- 正式源代码从 **main** 维护，不直接修改产物。Pages 现有地址为 [在线版](https://weiyu199173.github.io/landau-v5/)。
- 首页为 index.html；八卷目录和原文在 sample/、vol2/ 至 vol8/。网站资源在 assets/、v4/（V5 仍复用的公共组件）、v5/、data/、formulas/、glossary/、notes/。保留现有相对路径与锚点；v4/ 目录不是 V4 仓库。
- 开发工具在 scripts/、tools/，回归在 tests/。本目录只放部署清单和打包入口。历史 tools/publish.sh 指向旧仓库，**不要用于 V5**。

## 生成可部署的静态目录

需要 Python 3.10+ 与 Node.js。内容更新先按开发规范重建课程包和指纹：

    node scripts/v5-release.cjs --check
    python3 deploy/package.py --output dist/site
    python3 -m http.server 8080 --directory dist

打开 http://localhost:8080/site/，检查首页、课堂 #L4-15、对应原文、搜索和浅色阅读。上传 **dist/site 的内容** 到静态主机项目目录，无需 Node 服务器或数据库。不要将 dist 整层当站点根。打包拒绝覆盖旧目录，并校对链接、178 路教材、24 个课堂包和资源校验值。

## GitHub Actions

main 的完整 CI 成功后，**Landau V5 deployable package** 工作流会生成 **landau-v5-static** 下载包。如要直接用工作流发布 Pages，管理员先在 [Settings → Pages](https://github.com/weiyu199173/landau-v5/settings/pages) 把 Source 切到 **GitHub Actions**，再从 main 手动运行同名工作流并勾选 **Publish to GitHub Pages**。

若仍保持 **Deploy from a branch**，继续用已有来源分支部署；生成产物不会自动改变当前线上。切换前保留最后成功的 Pages 提交，不要先删已有来源分支。

发布后以部署成功、主页 landau-release 与 v5/release.json 一致，以及 /landau-v5/ 子路径正常为准。回退时从上一次验证的标签生成完整静态包，或撤销有问题的变更再发布；不要混着替换 HTML 和课程包。学习记录在浏览器内；迁移到不同域名时提示用户用站内导出与导入。
