# HOME-01 · 事件视界封面与八幕实验

Codex 于 2026-12-17 15:08 UTC 完成首页实现和本地回归，待项目负责人审看。分支 `v5/home-01-event-horizon`，起点与回退点 `3c213182fa0bc28fd0c5d6ad588428f574696792`，可恢复的实现提交 `e73d6a9448007350478c85ef6e5f2a3635e2d90f`，静态资源指纹 `d00659b3c84f`。本记录单独提交，不改变运行资源。最新分支提交与 PR 见[分支记录](https://github.com/weiyu199173/landau-v5/commits/v5/home-01-event-horizon)。

## 设计与范围

- 首屏以宇航员与吸积盘的尺度对照引出书名。手机竖屏给山脊与标题各留一段高度，短横屏恢复左右构图。配乐默认关闭，静态模式保留所有学习入口。[素材档案](../../v5/finale/README.md)记录了影像、字体、音乐和署名。
- 开始第一幕直接定位叠加实验。八幕实验按问题选择，八卷目录按教材顺序阅读。右侧节点支持键盘聚焦和跨幕跳转，封面右下的事件视界文字直达 L6-16。
- 更新八个实验的引导语、实验台、原文及课堂链接，保留计算模型、读数、分享状态与返回位置。学习记录结构、教材、卷内排版与判题保持原样。八卷入口及工具页随发布脚本更新指纹。

## 验证记录

命令均从仓库根目录运行。浏览器自动化使用 Playwright 的 Chromium 与 WebKit，项目子路径为 `/landau-v5/`。

| 验证 | 结果 |
| --- | --- |
| `.github/workflows/v5-ci.yml` 中 data 作业的生成检查、链接和术语检查 | 通过。199 页、5,719 个本地引用，178 节课、1,330 个教材小节 |
| `node --test tests/*.test.cjs tests/v5/*.test.cjs` | 308 项通过 |
| `python3 tests/v5/finale-smoke.py` | 选幕、键盘关闭与回焦、静音启动、按需加载、低动态、横屏及无脚本入口通过 |
| `python3 tests/v5/nine-home-smoke.py` | 320、390、768、1024、1440 宽八个实验和课节返回通过，收尾复跑 390 与 1440 |
| `python3 tests/v5/celestial-recut-smoke.py`，`python3 tests/v5/home-journey-seams.py --width 390 --width 1440` | 九幕状态、键盘暂停、前后滚动八处接缝和静态降级通过 |
| `python3 tests/v5/integration-smoke.py` | 首页相消与减半、共享参数、断索引、178 个课堂路由和原文练习链接通过 |
| `python3 scripts/v5-browser.py chromium webkit`，`python3 tests/v5/aperture-interior-smoke.py` 分别传入 chromium 和 webkit | 两引擎均通过，检查进入学堂、原文、卷目录、片段恢复及工具栏 |
| `node scripts/v5-release.cjs --check`，`python3 deploy/package.py --output dist/site` | 通过。实现提交生成 930 个静态文件，新增本交接文档后再打包多一个 Markdown 文件 |

在本地静态包上使用 Chromium 156、无网络或 CPU 限速、独立冷缓存，各取一次。1440×900 的 LCP 为 1.04 秒，390×844 为 0.40 秒，CLS 均为 0。首屏至空闲的资源按 HTML、CSS、JS 和 SVG 做 gzip 6 级估算，其他文件按原长计算，分别约 1.02 和 0.80 MB，桌面含流光视频。此为本地实验室样本，线上网络、真实用户 p75 和 INP 待测。

## 交接

没有本地阻塞。下一步用真机 Safari 和 Android 浏览器检查字体、配乐、低动态、滚动和触控，再由负责人决定是否合并与发布。尚未进行读屏实测、真人试学或新一轮学科签审。未改 GitHub Pages 设置。回退时从起点提交重新生成配套静态包，保留本地学习数据。
