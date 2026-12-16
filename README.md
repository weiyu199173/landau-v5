# Landau V5 · 数理炼气篇

V5 是商业化前最后一个免费开源大版本：每节课教完整，首页就能体验到最好的一段。当前状态：**已立项，尚未实施 V5 功能或发布 V5 网站**。

| 文件 | 用途 |
|---|---|
| [V5 更新需求文档](docs/v5/REQUIREMENTS.md) | 产品范围、完整课堂与影视级体验标准、样板与放行 |
| [V5 开发要求与验收规范](docs/v5/DEVELOPMENT.md) | 工程边界、数据契约、遗留修复清单、测试、回退与交接 |

## 开发与协作

所有 V5 操作只在 `weiyu199173/landau-v5` 进行。先核对 V5 当前分支和任务，再按规范提交。独立阅读、缓存、教材勘误、学习数据恢复是关键项；先做好一个可操作首页和三节完整样板，再按卷扩展。不要运行继承的 `tools/publish.sh`，它不是 V5 发布入口。

V5 从 V4 的 [`ff8c663`](https://github.com/weiyu199173/landau-v4/commit/ff8c663e5aa3c8876c614685c74eafd5b7bebd54) 复制，源 Git 树为 `89a423b0152da183e4d1c1e473710aa6480ee85f`。V4 的 [原协作入口](https://github.com/weiyu199173/landau-v4/blob/ff8c663e5aa3c8876c614685c74eafd5b7bebd54/README.md)、`docs/PLAN.md` 与历史任务用于查证，不是 V5 的实时计划。原教材及互动代码当前是继承基线；V5 版本的许可范围须经权利人确认，不因仓库公开自动生效。
