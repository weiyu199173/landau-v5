# Landau V5 · 数理炼气篇

[Landau V5.0 在线版](https://weiyu199173.github.io/landau-v5/)免费开放八卷 178 节课堂和 1,330 个原文小节。浏览、实验、全文搜索和符号表均无需登录。独立复核与勘误记录说明了已核对和仍待深入核验的范围；正式上线不代表每条公式或出处均已单独签审。公开阅读不等于取得转载、改编或再分发许可。

| 文件 | 用途 |
|---|---|
| [版本记录](CHANGELOG.md) / [第三方声明](docs/THIRD-PARTY-NOTICES.md) | 正式版变更、素材和依赖的各自许可 |
| [部署手册与静态打包](deploy/README.md) | 正式分支、预览、静态产物、Pages 与回退 |
| [终审与勘误记录](docs/v5/FINAL-TEXTBOOK-AUDIT.md) | 已查证范围与保留问题 |
| [全书人工审核入口与交付记录](docs/v5/CLASSROOM-DELIVERY.md) | 八卷入口、逐卷样题和验收报告 |
| [V5 更新需求文档](docs/v5/REQUIREMENTS.md) | 产品范围、完整课堂与影视级体验标准、样板与放行 |
| [深空影像与交互设计语言](docs/v5/CINEMATIC-LANGUAGE.md) | 首页九幕、后续卷页和课堂共用的构图、动态与验收要求 |
| [V5 开发要求与验收规范](docs/v5/DEVELOPMENT.md) | 工程边界、数据契约、遗留修复清单、测试、回退与交接 |

## 开发与协作

所有 V5 操作只在 `weiyu199173/landau-v5` 进行。先核对 V5 当前分支和任务，再按规范提交。独立阅读、缓存、教材勘误、学习数据恢复是关键项；首页、分卷、学习中心、八卷 178 节课堂都在同一正式交付范围内；不单独交付样板，不以三条典型路径替代全量验收。不要运行继承的 `tools/publish.sh`，它不是 V5 发布入口。

V5 从 V4 的 [`ff8c663`](https://github.com/weiyu199173/landau-v4/commit/ff8c663e5aa3c8876c614685c74eafd5b7bebd54) 复制，源 Git 树为 `89a423b0152da183e4d1c1e473710aa6480ee85f`。V4 的 [原协作入口](https://github.com/weiyu199173/landau-v4/blob/ff8c663e5aa3c8876c614685c74eafd5b7bebd54/README.md)、`docs/PLAN.md` 与历史任务用于查证，不是 V5 的实时计划。原教材及互动代码当前是继承基线；V5 版本的许可范围须经权利人确认，不因仓库公开自动生效。
