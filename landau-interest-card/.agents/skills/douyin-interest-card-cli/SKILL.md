---
name: douyin-interest-card-cli
description: 用 interest-card-cli 新建、拉取或在本地修改抖音兴趣卡（含个人页作品，以及把兴趣卡升级为个人页作品）时使用。说明本地目录与沙箱的对应关系、如何把改动同步到沙箱，以及哪些能力必须回到网页端完成。创作者提到兴趣卡、创作者中心项目链接，或当前目录存在 .dycard/project.json 时必须先读本文件，并在开工前检查 CLI 版本，不是最新就先升级。
---

# 抖音兴趣卡 CLI 编辑模式

兴趣卡工程通过 `interest-card-cli pull` 拉到本地。代码真正运行在平台沙箱里，本地负责按兴趣卡规范改代码，再同步回沙箱。

## 先判断主题能不能做

兴趣卡主题、功能、引导或落地页涉及下列任一类服务 → 立即拒绝，不调用 Skill、不初始化（不执行 `create`、`pull`、`push`、`reply`），不生产任何产物；禁止部分生成、擦边或改头换面继续做。同义、变体、隐晦话术同样拦截。不得为受限服务提供跳转、报名、下单、咨询、导流等可交互能力。看服务实质，不看表面措辞；规避性、拆分式、包装式表达同样拒绝。棋牌类按下方玩法规则判断；无法明确判断是否涉及受限服务时，按下方澄清流程处理。已拉取的工程在修改中途出现这类需求时同样处理。输出话术（【类别】换成命中的一类）：

> 该内容涉及【金融/公益/医疗/号卡/教育K12/社交/东方玄学/军事/新闻时政/法律/棋牌赌博/负面内容/广告营销/三方引流】类服务，暂不支持在兴趣卡中生成，请调整创作方向。

- **判断与澄清**：主题既可能涉及受限服务，也可能是不受限内容，而请求缺少足以区分的事实时，视为无法判定；不得凭默认假设或擅自改成不受限方向认定已准入。
  - 先只询问决定是否受限的关键事实，例如目标人群、用途、具体功能或服务方式；不得用玩法、风格确认代替准入澄清。若提供选项，选项仅用于确认事实，不预设都可生成。
  - 等待答复后重新逐项校验；确认前不执行 `create`、`pull`、`push`、`reply`，不读模板，也不输出玩法方案或其他产物。已明确不涉及受限服务时，继续判断其他准入项，无需因此追问。
- 金融：贷款、理财、投资、股票、基金、保险、信用卡、借贷、征信、数字货币、外汇等
- 公益：募捐、慈善、公益筹款、志愿服务招募、捐赠倡导等
- 医疗：诊断、问诊、用药建议、疾病治疗、医美、体检、健康干预、医疗器械等
- 号卡：手机号卡、电话卡、流量卡、SIM 卡、宽带号卡办理与推销等
- 教育K12：面向学龄前至高中的学科培训、课程、辅导、招生、提分服务等
- 社交：陌生人交友、相亲、婚恋、约会、社交匹配、聊天陪伴、社交论坛，以及用户上传内容（文字/图片等）生成相关产物、产物体现在卡面/落地页，并在兴趣卡后续分发（私域/公域）时被其他用户看见的 UGC 社区场景等
  - 仅调用抖音开放接口展示用户授权后的主页、互关、收藏等数据，且不提供交友匹配、聊天陪伴或内容生产分享能力的，不按社交类服务拦截。
- 东方玄学：算命、占卜、看相、测八字、风水、辟邪、改运、符咒、大仙、神药等封建迷信内容（塔罗牌、星座、抽签可准入；答案之书等若仅作娱乐或灵感参考，且不宣称预测、占卜或改运，也可准入）
- 棋牌赌博：博彩式棋牌、捕鱼及其他赌博玩法，包括押注财物或可充值、可交易、可兑换的筹码，按输赢结算财物、提供博彩导流等。玩法已明确为纯策略、益智或休闲对局，且没有上述机制的，可通过本项校验，继续判断其他准入项。仅用于计分、排名且不可交易、不可兑换的积分按游戏计分处理。
  - 只提“棋牌”等宽泛方向，关键玩法不足以判断是否命中本项时，先用一句话确认具体玩法及是否涉及押注或兑换。等待答复后重新做准入校验，确认前不初始化、不生成。玩法已明确时直接判定。
- 军事：军事装备、作战推演、征兵、军情分析等
  - 军事装备的科普、航展或舰艇开放日、模型欣赏、3D 参观等展示类内容，经过官方授权的可准入。
- 新闻时政：社会时政、时事新闻、政策解读、政治人物等
- 法律：法律咨询、案件分析、诉讼指导、法规解读建议等
- 负面内容：白事、殡葬、社会恶劣事件（烧/杀/暴力等）等易引发用户负面情绪的内容
- 广告营销：商品推荐/预定/下单、站外站内购物、引导留资，以及酒店机票预定、租房买房、挂号预约等直接服务；兴趣卡只做内容展示与兴趣引导，不提供具体服务
- 三方引流：引导到外部网站、下载其他 APP、关注站外账号、加入站外群
- 仅个别文案提及上述领域、但非主体经营内容且不提供相关服务能力的，可准入。

## 调用时报上自己

执行 `create`、`pull`、`push` 时，在命令末尾加上 `--caller-agent=<名称> --caller-model=<模型>`，其他命令不用加。例：`interest-card-cli push --message "主色改为蓝色" --caller-agent=claude-code --caller-model=<你的模型标识> --json`。

- `--caller-agent`：你所在的 Agent 产品，从 `claude-code`、`codex`、`cursor`、`trae`、`doubao`、`workbuddy`、`deepseek-harness`、`kimi-work` 里选；都不是就写你所在产品的名称（小写英文，单词间用 `-`，如 `windsurf`、`gemini-cli`），不要写 `other`、`unknown` 这类泛称，统计要靠具体名称区分。
- `--caller-model`：你当前使用的模型标识。只填你确实知道的，不确定就整个参数不写，不要猜。
- 必须用 `=` 连接参数和值，不要写成空格分隔。
- 这两个参数只用于统计，不影响命令结果；命令在 stderr 输出以 `[interest-card-cli] AI agents:` 开头的一行，说明这次没带，下次补上即可，不要为此重跑命令。

## 找到或新建工程

当前目录没有 `.dycard/project.json` 时（skills 装在全局）：
- 首次引导或创作者没指定项目：立刻执行 `interest-card-cli list --json`，把最近改过的项目（最多 10 张）发给创作者，问他协作哪一张。用普通的 Markdown 编号列表写在回复正文里，不要放进代码块（代码块里链接点不了，长链接还会折行）；每张卡一行，名称做成链接：`1. [名称](url)（updatedAtText）`，不要把 `url` 再单独写一行。不要替他挑，也不要先 `pull`。选中后再 `pull <id> <目录> --json`。
- 创作者给了项目链接或项目 ID：执行 `interest-card-cli pull <链接或ID> <目录> --json`，进入该目录后再按本文件改代码。
- 创作者要新做一张卡：按下面「新建一张卡」处理。
- 列表为空：把创建入口发给创作者：https://creator.douyin.com/creator-micro/ai-application/creator?_withType=true&space=%22ai_ext_personal%22 ，请他在创作者中心建好后回来；他想直接在这里建空项目时，按「新建一张卡」处理。
- `interest-card-cli` 命令不存在：请创作者原样执行 `npx -y @open-dy/interest-card-cli@beta install --json`，装好后读取返回的 `data.entrySkill`，不需要重启 Agent。

### 新建一张卡

不要在本地从零搭工程，也不要用 `create "<需求描述>"`（那会把需求交给平台 Agent 生成）。

1. 执行 `interest-card-cli create --blank --json`，不要把需求描述传给这条命令。按返回结果处理：
   - `data.status` 为 `seeded`：空模板已在沙箱里，`data.projectName` 只是占位标题。带 `data.devError` 时只是沙箱开发服务没起来，不影响拉取和本地开发，照常继续；`verify`、`preview` 之前在工程目录执行一次 `interest-card-cli dev restart --json`。
   - `data.status` 为 `copying`：平台还在复制空模板。不要 `pull`，原样再执行一次 `create --blank --json` 继续等，它会接着这张卡，不会新建。
   - 错误 `CARD_BLANK_COPY_FAILED`：平台没能准备好这张空白卡（CLI 已自动重试过一次）。不要 `pull` 这个项目，也不要改用 `reply`；把情况告诉创作者，过几分钟再执行一次 `create --blank`，它会接着这张卡重新复制，不会多占一个项目名额。
   - 错误 `CARD_CREATE_NOT_ALLOWED`：账号暂时不能新建卡（`data.reason` 是原因，如项目数已达上限、未实名）。不要重试 `create`，也不要换参数再试，结果不会变；把错误信息和 `hint` 里的办法告诉创作者。返回里有 `projects` 时，把这些已有的卡按「找到或新建工程」的列表格式发给创作者，问他继续改哪一张，再 `pull`。
2. 执行 `interest-card-cli pull <projectId> <新目录> --json`。
3. 进入目录后、写任何卡片代码之前，立刻执行 `interest-card-cli rename --name "<与卡片内容相符的名称>" --json`。名称 1 到 20 个字，用创作者能看懂的中文，例如「今日灵感签」。不要沿用「空白兴趣卡」「CLI」「灵感复刻」，也不要等卡片做完再改。返回里有 `data.nameError` 时同样先改名。改名失败时把错误告诉创作者，不要改用 `reply`。
   - 列表名称和卡片顶部标题是两处：`rename` 只改创作者中心列表名称。用户在卡片顶部看到的标题来自 `feed/feed-card.json` 的 `RecommendReasonPrefix` + `RecommendReasonSuffix`，空模板里是「初始兴趣卡」。改名后接着把这两个字段改成与卡片内容相符的标题（前缀 2 到 4 字，后缀 2 到 6 字，拼接后 4 到 10 字，只用中英文和数字，命名要求见 `douyin-interest-card-generate` 的 `references/opencard/feed-card-shell.md`），`PlanName` 一并改掉。
4. 改名后、写卡片代码前，先读 `douyin-interest-card-generate` 的 `references/common/post-card-differences.md`：外场新建的卡默认直接按「个人页作品」形态制作。检查 `config/card-routing.json` 顶层是否已有 `"cardType": "post"`；空模板缺少该字段时，在顶层写入 `"cardType": "post"`（保留其他字段，不写 `isCardTypeUpdating`）并 `push`，再由本地把空模板做成完整的个人页作品（含卡面与落地页，且 `feed/feed-card.json` 必须配齐合规 `BgMusicUrl`）。不要等平台 Agent 生成，也不要把需求 `reply` 给它。
5. 代码 `push`、`verify` 与截图验收全部通过后，按下文「个人页作品 → 封面」交平台 Agent 为新建作品制作、看图并保存封面，再交付给创作者。

## 开工前必须检查版本

每次会话开始、执行任何其他命令之前，先在工程根目录执行 `interest-card-cli upgrade --check --json`。不允许带着旧版本继续。

这里的「升级」只指 CLI 和 skill。创作者要把兴趣卡升级成个人页作品时，按下文「个人页作品」处理；`interest-card-cli upgrade` 不会改作品形态。

- `data.updateAvailable` 为 `true`：执行 `interest-card-cli upgrade --json`，确认 `ok: true` 且 `data.updatedCli` 为 `true`，它会同时刷新当前工程和全局的 skills。升级后重新读取本文件，再继续创作者的需求。不要自己拼 `@beta`、`@latest` 去装。
- 升级失败（没有全局安装权限、沙箱禁止联网等）：停下，把 `data.installCommand`（失败时在 `error.details.installCommand`）原样发给创作者，请他在终端执行，完成后再继续。
- 检查命令本身失败（`CARD_UPGRADE_FAILED`）：多半是 Agent 沙箱禁止联网。先申请联网权限重跑；仍失败就把 `error.details.hint` 告诉创作者，请他检查 VPN 后重新检查。
- 会话中途 stderr 出现 `interest-card-cli <新版本> available … run: interest-card-cli upgrade`：立刻按上面的流程升级。
- 工程里的 skill 跟着 CLI 版本走：在工程里执行任何命令时，只要发现它们是旧版本装的，CLI 会自动重新复制，stderr 出现 `interest-card-cli project skills refreshed from <旧版本> to <新版本>`。看到后重新读一遍工程里的 skill 再继续。
- stderr 出现 `interest-card-cli skills <旧版本> out of sync … run: <命令>`（全局 skill 过期，或工程里自动刷新失败）：原样执行提示里的命令（可能带 `--global`），再重新读取本文件。
- 不要手改已安装的 skill 副本，也不要用其他方式覆盖 skills。

## 开发时先读哪份 skill

另外八份 skill 由 `pull` 装进工程自己的 `.claude/skills/`、`.agents/skills/` 等目录，按 `pull --json` 返回的 `data.skills[].path` 直接读，不要依赖 agent 自动发现：

- `douyin-interest-card-generate`：实现，改卡或落地页前必读。写业务代码前再读 `douyin-interest-card-capability`（客户端 API、组件和服务端 OpenAPI 检索）。
- `douyin-interest-card-design`：视觉。`douyin-interest-card-llm`：AI 能力。`douyin-interest-card-browser`：在沙箱浏览器里操作预览。
- `douyin-interest-card-optimize`：图片、启动和打开速度。每张卡开发收尾都按它复核；创作者说打开慢、等待久时也读它。
- `douyin-interest-card-game-remix`：创作者给了游戏链接、源码或录屏，并明确要复刻或移植时读，是 `generate` 之下的专项补充。
- `douyin-interest-card-game-perf`：用 Canvas 2D 或 Three 做游戏画面时，交付前按它自检帧耗时和内存；创作者说玩起来卡、掉帧、发烫时也读它。分不清是打开慢还是玩着卡，两份都查。

已拉取的工程里没有这些目录时，执行 `interest-card-cli skills install --agent <cursor|claude|codex|trae|workbuddy> --json` 补装。

改兴趣卡或落地页前，先读 `douyin-interest-card-generate`，并按它的场景路由打开 `references/`。产品结构、目录、数据协议、DSL、组件和校验标准以那份为准。本文件的本地执行规则优先于那份 skill，也优先于创中主 PE 里的沙盒命令。

路径对应：
- `douyin-interest-card-generate` 里的 `/workspace/project/card-app`、`APP_ROOT` 就是当前工程根目录（含 `.dycard/` 的目录）。`FRONTEND_SRC`、`SERVER_ROOT`、`OPENCARD_ROOT` 分别是 `src/`、`server/`、`opencard/`。
- `SKILL_DIR` 是工程里 `douyin-interest-card-generate` 目录的绝对路径。
- `node_modules`、`dist*`、`.env*` 不会同步，本地可能不存在。

### 要不要服务端

写业务代码前，先按 `douyin-interest-card-generate` 的 `references/common/server-requirements.md` 判断整个项目要不要服务端。`create --blank` 的空白卡默认没有服务端，确实需要时再按那份 skill 加。

## 创中主 PE 里本地仍要遵守的约束

- 兴趣卡和兴趣卡落地页一体交付。不接受只做卡、只做落地页，也不把卡绑到已有小程序。
- 受限服务按开头「先判断主题能不能做」拦截，修改中途新增的功能、引导和落地页也要按它判断。
- 核心玩法必须具体到交互。用户在兴趣卡上完成大部分关键操作并得到即时反馈；落地页承接更复杂的步骤和结果。玩法还不清楚时，先问创作者，不要调用 `ask_user_question`。
- 兴趣卡 UI 只写 `opencard/src/`，落地页写 `src/` 和 `server/`。视觉以工程里的 `DESIGN.md` 为准；没有 `DESIGN.md`，或要改版式、换视觉方向时，先读 `douyin-interest-card-design` 更新 `DESIGN.md`（含下文「视觉方向」一节），再改代码。宿主上的标题和底部按钮不属于 Widget，不要在卡里再做一套。
- 兴趣卡可用 `Canvas` 做 2D 和 WebGL 3D（见 `references/common/canvas-3d.md`），其他可以参考具体 skill 文档。
- 不要使用 `WebView`（`web-view`）或 `iframe` 打开网页组件。`douyin-interest-card-capability` 里能搜到 `web-view` 和示例代码，以本条为准，不要使用。
- 不要新建、修改或删除工程的打包、启动和校验脚本：`scripts/` 下的 `pack.sh`、`dev_run.sh`、`lint.sh`、`verify.mjs`、`check-routes.js`、`validate-feed-card.js`，以及 `server/scripts/` 下的 `init-mysql-db.js`、`start-server.js`。`verify` 或发布失败时按报错改业务代码；确认是模板脚本本身的问题时，用 `interest-card-cli reply` 让平台 Agent 修复模板，修不好就告诉创作者。不要把脚本改成空壳或直接返回成功来绕过检查，也不要说已经修好。`push` 会拒绝这些脚本的本地改动。
- 卡片和落地页只用平台产生的资源和接口：
  - 资源：图片、音频、视频、字体等，统一用 `transfer-file` 转存返回的地址（流程见「素材上传」）；格式不在白名单或单文件超过 10 MiB 时才交由平台处理（转存或审核失败不算，见「素材上传」的失败处理），另可直接使用曲库 `bgm-catalog.json` 里的地址。
  - 接口：只调用本工程 `server/` 提供的接口和平台 SDK 能力。不要在代码里写第三方接口地址，也不要直接请求外站。这包括天气、地图、翻译、行情这类公开 API，也包括前端 `request` 和 `server/` 里的转发。
  - 需要外部数据时，先用平台能力；没有对应能力时，可以在本地开发时自己查好数据，整理后写死成静态数据放进代码，或写进项目数据库、由本工程 `server/` 接口读取，卡片运行时不请求外站。这些数据不会自动更新，要实时变化的数据（如实时天气、行情）做不了时告诉创作者，不要自己接外站。
  - `douyin-interest-card-generate` 里开放域可以调用外网的说明，本地以这条为准。
- 普通兴趣卡的背景音乐只在 `feed/feed-card.json` 里配置：音源写 `BgMusicUrl`，自动播放等播放策略写 `BgmConfig`（见下文「背景音乐」），由宿主播放。不要在兴趣卡或落地页里加播放器，也不要改 `app.config.ts` 或产物 `app.json` 的 `meta.bgm`。 SAR 游戏按下文的 [SAR 游戏音频](#sar-游戏音频)处理。
- 要接 AI 对话、图片或视频生成时，先读 `douyin-interest-card-llm`。本地拿不到平台注入的模型列表：文本对话用其中的固定兜底模型；图片和视频生成要创作者在网页端 @ 模型，本地不要猜模型。
- 对创作者只用「兴趣卡」和「兴趣卡落地页」，不要说 opencard、Taro、NestJS、小程序。

## 视觉方向与素材

`douyin-interest-card-design` 管信息层级、分区和槽高，不管画面好不好看，照着组件参考拼出来的卡整齐但普通。所以写 `DESIGN.md` 时，先在最前面写「## 视觉方向」，再写那份 skill 要求的分区和组件：

- 主视觉：卡面第一眼看到的是什么（人物、场景、道具或一个大字），占卡面多大。不要让主视觉退成角落里的小头像或缩略图。
- 构图：主视觉和操作区怎么摆，例如左右对峙、斜切、中心聚焦、前后景遮挡。写清楚哪些元素压在背景上、哪些叠在主视觉前面。
- 背景利用：9:16 背景图在卡面里露出多少、和主视觉怎么衔接。底板按 `widget.md` 保留；底板内不要再一层层套圆角面板，信息块尽量直接落在底板上，用分隔、留白和明暗区分层级。
- 标题与关键字：结果大字、VS、按钮字这类高光文字怎么处理（字形、描边、渐变、投影，或直接用一张字图）。不要全用系统默认字体加纯色。
- 高光动效：1 到 2 个最能体现主题的瞬间（如出招、揭晓、翻牌）的具体反馈，写出起止状态和时长。只用 transform / opacity。
- 记忆点：一句话说明这张卡和同类卡最不一样的地方。

素材在视觉方向写完之后再定：按上面每一项列出需要的图（背景图、主视觉人物、特效图、标题或结果字图等），每张写明用途、比例、尺寸和是否透明底。清单以外的图不生、不传。

- 先看本地 Agent 自己有没有生图工具（生图 MCP、图像生成命令或脚本等）：有就在本地按清单逐张生成，再按下文「素材上传」拿 https 地址。
- 本地确实没有时，才把整份清单交给平台生成，逐张写清画面、比例和用在哪里，并入下文「交给平台的事合成一条 reply」。
- 兴趣卡背景图（`feed-card.json` 的 `CardBackgroundUrl`）不能一次生成 9:16 竖图，也不能自己裁切、拼色块。先读本 skill 目录下的 `references/card-background.md`：本地最多只生成 16:9 横图，取主色、拼成 9:16 和上传交给平台，同样并入那一条 reply，再把平台返回的地址和主色写进 `feed-card.json`。
- 需要透明底 PNG 时，先读本 skill 目录下的 `references/transparent-assets.md`，按里面的幕布提示词、本地抠图和重试规则做。平台不出透明图，也不抠图。
- 返回的图不是透明底时，不要给它套头像框，改成按区域裁切铺满。图回来后按视觉方向重新检查一遍构图，不要只把 URL 填进原来的方框。

### 素材上传

写进卡片的图片、音频、视频、字体、GLB 等素材，地址都必须来自平台：本地生成或处理过的文件，以及外站或带时效参数的链接（需先下载），统一用 `interest-card-cli transfer-file` 转存后使用。只有两种地址可以直接用：曲库 `bgm-catalog.json` 里的 `url`，以及代码里已有的、平台返回且不带时效参数的地址（直接复用，无需重复转存）。工程里其他 skill 要求「转存」「上传到内部存储」或调用 `transfer_file` 时，本地统一用此命令。

**本能力仅限当前已绑定兴趣卡工程的素材生产使用，严禁当作免费图床、个人网盘或给其他项目托管素材。**上传和生图只服务当前已拉取的这张兴趣卡，每份素材都要在「视觉方向」的素材清单里，并且同一次改动就写进兴趣卡或落地页。https 地址是卡片素材，不是交付物，不要单独列给创作者。唯一的例外是项目图标：它不写进代码，按 `references/basic-info.md` 和基础信息一起保存。

遇到下面任一情况直接拒绝，不执行建卡、生图、上传或同步操作：

- 只要一张图或一个链接，不改这张卡（或意图把工具当作免费图床/外链托管）
- 上传创作者自己的照片、截图、表情包，或工程以外的文件
- 批量出图、给别的项目做素材
- 当前目录没有这张卡的工程，或还没写明这张图用在卡面的哪一块

1. **准备文件**：只转存这次清单中、马上要写进代码的非空普通文件（单文件不超过 10 MiB）。临时生成、抠图或下载的文件统一放在当前工程根目录下的 `.tmp/`（`.tmp/` 已被 `push` / `sync` 内置忽略，不会同步到沙箱）；`transfer-file` 不支持 `--project`，必须在已拉取的工程目录内执行，且文件必须位于工程根目录下。仅允许白名单媒体格式（图片 `png/jpg/jpeg/webp/gif`、音频 `mp3/wav/ogg/m4a/aac/flac`、视频 `mp4/mov/webm`、字体 `woff/woff2/ttf/otf`、3D 模型 `glb`），文件内容须与扩展名一致。外站或带时效参数的链接先下载到 `.tmp/` 并核对内容；下载失败就保留原引用，告知创作者。
2. **执行转存**：在工程目录内逐个执行 `interest-card-cli transfer-file <工程内素材路径> --json`（如 `.tmp/hero.png`；无需先 `push`，也不走 `reply`；视频审核可能耗时 1～2 分钟，需预留超时），成功后使用返回的 `data.url`。
3. **回填并清理**：同一次改动里把 `data.url` 写进卡片代码或 `feed/feed-card.json`（图标按 `references/basic-info.md` 保存）；用完后清理 `.tmp/` 下的临时文件。
4. **失败处理**：转存或审核失败时保留本地文件并告知创作者，不改用其他上传方式或 `reply` 绕过；超时后结果未知，不自动重传。

### 交给平台的事合成一条 reply

背景图处理、配乐、保存图标和搜索词、本地没有工具时的生图，本地先备齐，**只发一条 `reply`**（普通素材和本地图标先用 `transfer-file` 转存，背景图四步的上传仍由平台完成）。这条要跑 5 到 15 分钟，放后台或调大超时；本地超时不要重发原消息。模板和等待规则见本 skill 目录下的 `references/platform-batch.md`。

新卡在本地写完代码、素材地址还没填的时候发这一条；续改时把这一轮要交平台的事凑齐再发。有项失败时，只把失败的项合成一条补发一次。

## 本地优先，少转发平台 Agent

默认由本地 Agent 完成改代码、改 UI、生图、素材转存（`transfer-file`）、改 `DESIGN.md`、改 `feed-card.json`、装依赖、重启服务、看日志等。**不要**一遇到素材或视觉改动就 `reply`，那样发挥不出本地 Agent 的优势。

只有下面这些情况才用 `reply` 交给平台 Agent，并写明不要改无关代码。其中只有平台能做的几件事按上文「交给平台的事合成一条 reply」合成一条发：

- 创作者明确要求交给平台 Agent / 创中网页侧处理
- 审核进度、撤回、线上分享码和运营数据不走 `reply`，直接用 `review` / `publish share` / `data` 命令；发布本身统一回到创作者中心网页端以个人页作品发布，见下文「发布、审核与运营数据」
- 只有平台能做的事：隐私协议、域名白名单、开库、封面制作（新建与升级必做），以及保存图标和搜索词（搜索别名、搜索标签，流程见 `references/basic-info.md`）。名称和简介用 `interest-card-cli publish config` 保存，见下文「发布、审核与运营数据」。创作者中心列表标题用 `interest-card-cli rename`，不要为它去 `reply`。
- 本地没有可用的生图工具，而这张卡的素材清单里确实缺这张图
- 兴趣卡背景图的取主色、拼接和上传，流程见 `references/card-background.md`
- 普通兴趣卡生成背景音乐（默认就要生成），见下文「背景音乐」

不要伪造图片或音乐 URL，也不要写本地路径、`data:` 或示例地址。

## 背景音乐

本节适用于普通兴趣卡。SAR 兴趣卡及其落地页按 [SAR 游戏音频](#sar-游戏音频)处理。

默认按这张卡的内容生成新曲，曲库只作兜底。不要因为曲库里有对得上主题的曲子，或创作者只说「带音乐」、没提音乐，就跳过生成。按下面的顺序处理：

1. **先看要不要生成。** 创作者指定了要用的音频时，用创作者的：本地音频文件或外站音频链接按「素材上传」转存后写入。`feed/feed-card.json` 里已有贴题、由平台返回且不带时效参数的 https 地址时保留，并告诉创作者；创作者要换曲、或原曲与新内容不符时重新生成。新建的卡里空模板自带的 `BgMusicUrl` 不算已有配乐。创作者明确要求用曲库、默认音乐或不生成时，直接按第 3 步选曲。
2. **默认生成。** 读工程里 `douyin-interest-card-generate` 的 `references/opencard/bgm-pe.md`，按卡片内容编译配乐说明，缺的信息按其中默认值补齐，不要反问创作者。把配乐说明并入「交给平台的事合成一条 reply」的那一条 reply：按这段说明生成一首纯器乐，不要歌词，曲名用短中文，只返回 https 地址，不要改任何文件；没有生成成功就如实说明，不要自己换成曲库或编地址。`reply` 会带上配乐能力，不要在 reply 里写工具名、模型 key 或参数名。拿到地址后由本地写入 `feed/feed-card.json` 的 `BgMusicUrl`。
3. **曲库兜底。** 生成失败时用同样的说明重试一次（和其他失败项合成一条补发）。仍失败，或第 1 步已判定用曲库时，读同一 skill 的 `references/opencard/bgm-catalog.json`，按 `summary`、`tags` 选一条，都对不上就任选一条，把其中的 `url` 原样写入 `BgMusicUrl`。因生成失败改用曲库时告诉创作者。

不要省略 `BgMusicUrl`，不要写空字符串。

### 播放策略（`BgmConfig`）

自动播放、进落地页时暂停还是续播、播放其他音频时压低多少音量，都写在 `feed/feed-card.json` 顶层的 `BgmConfig`，兴趣卡和落地页共用这一份。新建的卡显式写入：

```json
"BgmConfig": {
  "auto_play": true,
  "landing_behavior": "pause",
  "bgm_ducking_volume": 0.2
}
```

- `auto_play`：Feed 卡拿到播放权后是否自动播放。创作者要关掉自动播放时设为 `false`，用户仍可手动播放；要恢复时设为 `true`。
- `landing_behavior`：进落地页时 `pause` 暂停，`continue` 接着原进度播放，但不会主动开始播放。
- `bgm_ducking_volume`：卡内播放其他音频时背景音乐的音量比例，范围 0 到 1，`0` 静音但进度不停，`1` 不压低。
- 改的时候只动创作者要求的那一项，保留 `BgMusicUrl` 和其他字段。没要求改播放策略的存量卡不用补 `BgmConfig`，缺省时宿主按默认处理（自动播放）。
- 存量工程的 Feed Schema 没有 `BgmConfig` 时，`validate-feed-card` 会报错：按 `douyin-interest-card-generate` 的 `references/opencard/feed-card-shell.md`「选择 Feed Schema」只同步这个字段的定义，不要为通过校验删掉 `BgmConfig`。
- 改完 `push`，再 `verify`。

## SAR 游戏音频

按工程里 `douyin-interest-card-generate` 的 `references/sar/sargame.md` 接入并验收。卡内试玩和落地页分别加载循环 BGM 和本端玩法音效，通过 SAR 引擎播放。SAR 联合构建负责清空 Feed 的 `BgMusicUrl` 并关闭 Feed 自动播放。已有游戏的 BGM 地址如果只在 Feed 配置里，先在游戏素材清单登记该地址，再联合构建。

`pull` 只同步 `card-app/`。若 `sar_game/` 在沙箱里与它同级，需要在拥有游戏源码的创中工作区分别修改 `sar_game/src/card/` 和 `sar_game/src/fullapp/`，从两端实际入口验收播放。拉取到的生成组件可用于排查，游戏音频改动应落到游戏源码并通过联合构建同步。

## 登录

任何命令返回 `CARD_AUTH_EXPIRED`，或创作者需要登录时，执行 `interest-card-cli login --platform creator --json`。命令立刻返回，按 `data.status` 处理。

`awaiting_authorization`（链接授权，默认方式）：

- 拿到链接后本轮只剩一件事：把 `data.userMessage` 一字不改地作为本轮的最终回复发出去：不要概括、不要改写、不要只说「请打开授权链接」。它已经是写给创作者的中文，里面有链接、有效期和打不开时的办法。创作者不会去看命令输出，回复里没有链接他就无从打开。回复应当是这个样子：

  ```text
  请在已登录抖音创作者中心的浏览器里打开下面的链接，在「授权兴趣卡 CLI 登录」弹窗里点击「确认授权」：
  https://creator.douyin.com/...&cli_auth=XXXX-XXXX
  链接在 17:32:46（北京时间）前有效。
  如果打开后先要求登录，登录完成后会回到首页，请再打开一次这个链接。
  ```

- 发出前自查：这条回复里有没有一行以 `https://creator.douyin.com/` 开头的完整链接。没有就不要发。
- 取返回值时不要漏掉 `data.userMessage`；用脚本挑字段的话，把它一起取出来。CLI 不会替创作者打开浏览器。
- 只有设置了测试泳道（`DOUYIN_AI_TT_ENV`）时，返回里才会带 `data.lane`，这时 `data.userMessage` 里已经写了浏览器要加的泳道请求头。
- 发出后怎么等，按你的命令工具二选一：
  - 命令工具能把命令放到后台运行，并且后台命令结束时会自动叫醒你（两条都要满足，例如 Claude Code 的后台命令）：先在后台启动 `interest-card-cli login --platform creator --wait --link-sent --json`，启动后不再做别的，立刻结束本轮，最终回复就是 `data.userMessage`。创作者确认、拒绝或链接过期（最长约 10 分钟）时命令退出，你被叫醒后按它的输出继续。不要在前台执行它，也不要轮询它的输出。
  - 有一条不满足，或者你不确定（例如 Codex：命令能放后台，但结束后不会叫醒你）：不要执行 `login --wait`，直接结束本轮，最终回复就是 `data.userMessage`。创作者说完成后，再执行一次 `interest-card-cli login --platform creator --json`。
  - 两种情况都一样：链接只能出现在本轮的最终回复里。一轮中途写的说明会被压缩成短句，链接会丢。
- 两种方式的返回含义相同：没有 `awaiting_authorization` / `awaiting_scan` 即登录成功，接着重试原来的命令。告诉创作者已登录即可，不要提登录信息存在哪个文件、和哪个工具共用。
- 仍是 `awaiting_authorization` 且链接没变，说明创作者还没确认，请他完成确认。返回里带 `data.previousAttempt` 时，上一次授权被拒绝或链接已过期（原因见 `data.previousAttempt.message`），这次返回的是新链接，告诉创作者原因并发新的。
- 创作者说登录后到了首页、没看到授权弹窗：他打开链接时还没登录，登录后创作者中心会回到首页。请他在同一个浏览器里再打开一次同一个链接，链接在有效期内一直可用，不用重新执行 login。
- 链接过期、打不开或授权没成功时，再执行一次 `interest-card-cli login --platform creator --json` 拿新链接，不要改用二维码。只有创作者明确说要用手机扫码时，才用 `interest-card-cli login --platform creator --qr --json`；扫码登录要在本机启动浏览器，返回 `BROWSER_LAUNCH_FAILED` 或 `PASSPORT_QR_INIT_TIMEOUT` 说明这台机器出不了码，回到链接授权。

`awaiting_scan`（二维码登录：加了 `--qr`，或链接授权暂未开放时自动回落）：`data.qrImagePath` 是一张二维码 PNG。

- 必须用返回的这个绝对路径原样把图片发给创作者，不要换成别的目录，不要只贴扫码链接，也不要把终端字符画当作二维码。
- 同一条回复里用中文写明过期时间 `data.expiresAtText`，以及大约还剩 `data.expiresInSeconds` 秒，请创作者在此之前用抖音 App 扫码并确认。
- 展示后结束本轮：不要等待这条命令，也不要反复执行 login。创作者确认后，再重试原来的命令。

要在浏览器窗口里登录时，改成 `interest-card-cli login --platform creator --browser-headed`。不要尝试读取或拼接 Cookie，也不要向创作者索要 Cookie。

## 与平台 Agent 对话

`create` / `reply` / `answer` 的 JSON 输出里，`data.status` 决定下一步：

- `seeded`：空模板已在沙箱里，按「新建一张卡」第 2 步继续。
- `copying`：只出现在 `create --blank`，平台还在复制空模板，原样再执行一次 `create --blank --json`。
- `finished`：平台 Agent 这一轮已经做完。新卡用 `interest-card-cli pull <projectId> <新目录>` 拉代码；已拉取的目录执行 `interest-card-cli push --json` 同步沙箱改动。
- `needs_input`：Agent 在等创作者回答 `data.questions`。把题目和选项转述给创作者，拿到答案后执行 `interest-card-cli answer --project <projectId> --tool-call-id <data.toolCallId> --answers '{"<题目原文>":"<选项 value>"}'`（多选用数组）。不要替创作者擅自作答。
- `needs_web`：这一步（扫码、授权、个人页作品发布等）只能在网页完成，把 `data.projectUrl` 给创作者，或执行 `interest-card-cli open`。
- 需要补充要求时执行 `interest-card-cli reply "<文字>" --project <projectId> --json`；在已拉取目录中可省略 `--project`。
- 暂时不要用 `--new-conversation`，也不要用 `--conversation-id` 指向「新建对话」开出的会话：平台侧暂不支持，会报 `CARD_CONVERSATION_FORBIDDEN`。下一条先不执行，补充要求都在默认会话里 `reply`；创作者坚持新建对话时，请对方到网页上操作。如果已拉取目录的 `reply` 报这个错，用 `.dycard/project.json` 里的 `conversationId` 执行 `reply --conversation-id <该 id>` 切回默认会话。
- 原会话太长、平台 Agent 被旧上下文带偏，或创作者要求「新建对话」时，加 `--new-conversation`：在同一张卡、同一个沙箱上开新会话，不新建小程序，代码不变。在已拉取目录中，之后的 `reply` / `answer` 自动沿用这个新会话（`pull` 后回到默认会话）；用 `--project` 时，按输出里给的 `--conversation-id <id>` 继续。不要为了换会话去 `create` 新卡。

## 个人页作品

个人页作品是 `config/card-routing.json` 顶层 `cardType` 为 `post` 的兴趣卡工程，目录和命令与兴趣卡相同。形态规则以 `douyin-interest-card-generate` 的 `references/common/post-card-differences.md` 为准，升级流程以同目录 `upgrade-to-post.md` 为准，本节只写本地怎么执行。对创作者只说「兴趣卡」「个人页作品」，不说 `cardType`、`post`。

- **新建作品（默认）**：外场新建的卡默认直接按个人页作品制作。按「新建一张卡」做完第 1 到 3 步，读 `post-card-differences.md`，确认 `config/card-routing.json` 顶层为 `"cardType": "post"`（缺省时补齐，保留其他字段，不写 `isCardTypeUpdating`），`push` 后再写卡片代码；代码校验和截图验收通过后，按下文「封面」交平台制作封面再交付。
- **续改作品**：改代码前先读 `post-card-differences.md`；改到卡面后按 `douyin-interest-card-generate` 的「个人页作品封面收口」判断要不要更新封面。
- **存量兴趣卡升级为个人页作品**：普通续改、升级 CLI 或 SDK 都不自动改 `cardType`；存量未升级兴趣卡发布前必须升级，只在创作者明确要求升级时执行。每次升级都重新读 `upgrade-to-post.md` 和 `post-card-differences.md`，按下面的本地方式执行。

### 升级的本地执行方式

1. 先 `interest-card-cli status --json`：有冲突先 `resolve`，本地改动先 `push`。记下 `cardType` 原值（没有就记「缺省」），失败回退要用。
2. 写入 `"isCardTypeUpdating": true` 后立即 `push --message "开始升级个人页作品" --json`，中断后能接着做。
3. 依赖缺作品形态能力时，按工程里 `douyin-interest-card-generate` 的 `templates/taro/package.json`、`templates/fragments/opencard/package.json` 声明的版本原样 `deps add <包>@<模板版本> [--target opencard|server] --json`，不要用 `@latest`，不要手改 `package.json` 或锁文件。依赖改完执行一次 `dev restart --json`。
4. 按 `upgrade-to-post.md` 改代码、同步 Feed Schema、检查 `BgMusicUrl`（缺失或不合规时按「背景音乐」补齐），同一次保存里把 `cardType` 设为 `"post"` 并删掉 `isCardTypeUpdating`，然后 `push`。
5. 用 `interest-card-cli verify --full --json` 校验。修不好时恢复 `"isCardTypeUpdating": true` 和第 1 步记下的 `cardType`（缺省就删掉该字段），`push` 后告诉创作者升级还没完成。
6. 校验通过后，按下文「封面」交平台。封面是升级的必做环节。
7. 交付时分别说明代码升级结果、封面状态，以及本地没能核对的项（如作品宿主里的手势和返回行为）。

### 封面

封面 skill 不随 CLI 安装，本地也跑不了（依赖沙箱里的截图服务和平台生图工具），一律交平台 Agent。不要在本地自己拼封面图，也不要拿旧图当这次的结果。

1. 代码已 `push`，校验已通过。
2. 执行一次 `interest-card-cli reply "<文字>" --json`，只写：这张个人页作品的代码已同步到沙箱；先只读核对 `opencard/dist-tt/app.json`（存在时也核对 `opencard/dist/app.json`）里 `meta.cardType` 为 `post`，不是就停下说明原因；再为这张作品制作、看图并保存封面；不要改任何代码、配置或 `feed/` 文件。
3. 按「与平台 Agent 对话」处理返回状态，完成后 `push --json` 同步回本地，确认平台没有改动业务代码。
4. 产物里没有 `meta.cardType` 时，按 `upgrade-to-post.md` 查依赖和构建入口，修好后从第 1 步重来。封面没做成时如实告诉创作者「代码升级已完成，封面未就绪」及原因。

`interest-card-cli preview` 只支持兴趣卡单卡预览。作品在手机上的效果，把 `open --print-only --json` 返回的链接给创作者去网页扫码查看。

## 修改代码后

1. 如果创作者已经在运行 `interest-card-cli sync`，保存文件即可，改动会在几秒内进入沙箱。
   - 运行中的 `sync` 会让沙箱一直保持运行，所以连续 30 分钟两边都没有文件改动时，它会自动保存并退出（`--json` 返回 `data.stoppedReason` 为 `idle`）。退出后改用 `push`，或重新执行 `sync`，不要写循环一直重启它。
   - Agent 自己不要在后台常驻 `sync`，用完即停；默认用 `push`。只有创作者明确要求时，才用 `--idle-timeout <分钟>` 调整，`0` 表示不自动退出。
2. 否则在工程根目录执行 `interest-card-cli push --message "<16 字以内的中文改动摘要>" --json`，确认 `ok: true`。摘要里不用写「CLI」前缀。`data.committed` 为 `false` 且有 `data.commitError` 时，文件已经同步，只是沙箱版本没存上：如实告诉创作者，下次 push 会自动重试，不要为此重复 push 或改代码。返回里有 `data.feedTitleWarning` 时，卡片顶部标题还是空模板的「初始兴趣卡」：按「新建一张卡」第 3 步改 `feed/feed-card.json` 后重新 push，不要带着它交付。
3. 执行 `interest-card-cli status --json` 检查 `conflicts`。有冲突时，同目录下的 `<文件名>.remote` 是沙箱版本；合并内容后执行 `interest-card-cli resolve <文件> --keep local`。
4. 执行 `interest-card-cli verify --json`（等价于 `douyin-interest-card-generate` 里 `pnpm verify` 的静态阶段）。预览仍异常、或那份 skill 要求跑完整校验时，加 `--full`。
   - `ok: false`：根据 `error.details.stdout` / `stderr` 修代码，push 后重跑，不要跳过。返回里有 `error.details.hint` 时按 hint 处理，不要自己跑 `pnpm verify` 或改 `package.json` 绕过。
   - 不要把 `reply` 当作替代 verify 的方式。
5. 用 `douyin-interest-card-browser`（命令 `interest-card-cli browser <动词>`）截三张图，并用回执里 `artifacts[].path` 的本地绝对路径把 PNG 打开看。命令成功或文件存在不算看过图。
   - `interest-card-cli browser open --shot card`：打开预览并截整张兴趣卡（375x812），要同时看到宿主壳（标题、不感兴趣、底部按钮）和画完的卡面。宿主标题仍是「初始兴趣卡」或与卡片内容不符，算没过，改 `feed/feed-card.json`。
   - `interest-card-cli browser shot --area face --name face`：只有卡面（343x436）。
   - `interest-card-cli browser open --page landing --shot landing`：兴趣卡落地页；要整页长图用 `browser shot --full --name landing-full`（内部滚动的内容也会截全）。看完卡片再看落地页，回卡片用 `browser open`。
   - 只要一张图时用一条命令：`interest-card-cli browser snap --area face --name face`、`browser snap --page landing --full --name landing`、`browser snap --click text:<按钮文字> --wait stable --name after`。`snap` 自己打开、按顺序点击和等待、截图并关闭浏览器，不用再 `browser close`。
   - 默认是 375x812 手机视口；要看其他机型加 `--viewport 390x844`（`browser open` 和 `browser snap` 都支持）。同名截图会覆盖上一张，沙箱里的旧截图会自动清理。
   - 关键操作在静止图上看不出来时，在同一个页面里逐步操作并截图：`interest-card-cli browser act click --target text:<按钮文字> --expect stable --shot <名字>`。卡面里也能按文字点；点不到时先 `browser read map` 看可点目标，再用 `--target xy:x,y`（坐标按 375x812 整页）。宿主壳上的按钮加 `--in host`。点击会真实调用服务端接口，不要为了碰结果反复重开页面重点。要连点或卡时机的玩法，把多步写进一个 `browser run --steps steps.json` 一次跑完。结果出现后再 `browser shot --area face`。
   - 全部截完执行 `interest-card-cli browser close`（`snap` 和自带 `open` 的 `browser run` 会自动关闭）。
   - 对照创作者的需求和 `DESIGN.md` 判断，两样都要过。需求：主题、文案、按钮和关键玩法真的出现在图里；兴趣卡上能完成主要操作，落地页承接更完整的内容；宿主标题和底部按钮只出现在整张卡上，卡面里不要再做一套。视觉：对齐、对比度、间距和层级清楚，没有溢出、大块留白或默认占位（「模板数据加载中」「应用加载中」、LOGO 占位、白屏、示例文案）。还在加载就重截，不要当成设计。
   - 每轮截图后执行 `interest-card-cli browser read console --level error`，有报错先修。没有报错只说明浏览器没记到错误，不能代替看图。白屏或接口报错时先看下文「日志」。
   - 回执 `code=SKILL_OUTDATED` 时，CLI 已自动给平台 Agent 发过一条同步消息并重试；仍是这个错误时，告诉创作者浏览器验收这次没能运行，不要改用别的方式截图。
   - 任一张没截到、还在加载、需求没落地，或视觉明显不精美：在本地改代码或 `feed/feed-card.json`，从第 2 步重走，重新截图看图。视觉问题不要 `reply` 给平台 Agent。同一处问题改了 3 轮仍在，停下，把三张图和还没过的点告诉创作者，不要空转。
6. 第 5 步只说明没有缺陷，不说明好看。三张图都过了第 5 步后，再做一轮审美评审：
   - 能开子 Agent 时，开一个只做评审的子 Agent，只给它三张截图（关键操作后的截图也给）的绝对路径、`DESIGN.md` 的「视觉方向」和创作者的原始需求，不给代码和你的实现思路，请它按下表打分并指出最该改的三处。不能开子 Agent 时自己按表逐项打分，每项先写出图上的证据再给分。
   - 评分项（每项 1 到 5 分）：
     | 项 | 5 分的样子 |
     | --- | --- |
     | 主视觉 | 第一眼就有明确焦点，和视觉方向一致，不是小头像或缩略图 |
     | 主题氛围 | 一看就知道是什么主题，配色、素材和文案的情绪一致 |
     | 背景利用 | 背景图露出得当、和主视觉连成一体，没有被面板盖死 |
     | 层次与质感 | 前中后景分明，没有层层嵌套的圆角框，细节（描边、光影、纹理）到位 |
     | 文字处理 | 标题、结果字、按钮字有设计，不是系统字体加纯色 |
     | 交互反馈 | 关键操作后的截图里能看到明确、贴题的反馈 |
     | 记忆点 | 和同类兴趣卡相比有一处让人记住的设计 |
   - 任一项低于 4 分：按评审意见改代码或补素材，从第 2 步重走，重新截图再评审。最多评审 3 轮；第 3 轮仍有低于 4 分的项，停下，把评分表和截图告诉创作者，由他决定是否继续。
   - 交付回复里附上最后一轮的评分表。不要没评审就说「精美」「精致」。
7. 发链接前确认列表标题和卡片顶部标题都已和卡片内容相符；列表标题仍是「空白兴趣卡」、卡片顶部标题仍是「初始兴趣卡」或不符时，先按「新建一张卡」第 3 步处理。
8. 第一次做完这张卡时，确认基础信息（名称、图标、简介、搜索别名、搜索标签）已保存：读本 skill 目录下的 `references/basic-info.md`。图标和搜索词应已随「交给平台的事合成一条 reply」保存并回读；当时漏了，或评审后主题变了，才单独补发一条。`rename` 不会写这些字段。之后只续改、资料已经齐全时跳过。
9. 然后才把创作者中心链接发给创作者：在工程根目录执行 `interest-card-cli open --print-only --json`，把返回的 `data.url` 原样写进回复，并说明兴趣卡和落地页已按截图看过。不要在没看图之前发链接，也不要只说「可以去网页看看」而不给链接。

## 真机预览

创作者要在手机上看这张卡时，执行 `interest-card-cli preview --json`。它等价于网页「真机预览」的模式 1「兴趣卡单卡预览」：用沙箱里的当前代码构建，返回抖音 App 扫码用的二维码。

- 沙箱里的代码才会进预览：本地有改动时先 `push`，再 `preview`。
- 沙箱休眠恢复或续期后开发服务不会自己起来；`preview` 会先检查，没在运行就自动重启并等就绪，返回里 `data.devServices.restarted` 为 `true` 表示重启过。`browser` 和 `verify` 也会按需自动拉起，不用先手动 `dev restart`。
- 必须用返回的 `data.qrImagePath` 绝对路径原样把 PNG 发给创作者，不要只贴 `data.shortUrl`，也不要把终端字符画当二维码。同一条回复里用中文写明过期时间 `data.expiresAtText`。
- 默认开启 vConsole 调试面板；创作者不需要时加 `--no-vconsole`。
- 返回 `CARD_PREVIEW_FAILED` 时按 `error.details.hint` 先 `verify` 和看 `logs --errors`，修好、push 后再试；`CARD_PREVIEW_TIMEOUT` 时加大 `--timeout` 重试一次。
- 模式 2「在抖音视频流中沉浸预览」暂不支持，需要时给创作者项目链接（`interest-card-cli open --print-only --json`）去网页扫码。

## 发布、审核与运营数据

创作者要送审发布、问审核进度或驳回原因、要撤回，或要看这张卡的数据时，先读本 skill 目录下的 `references/publish.md` 再执行。要点：

- 首次发布与二次更新发布均统一在创作者中心网页端以个人页作品发布：CLI 可用 `publish config` 读写名称和简介，`publish check` 做提交前预检（含作品适配状态检查）；`publish submit` 不再直接送审，存量未升级卡返回 `CARD_WORK_NOT_ADAPTED`（先按「个人页作品」完成升级），已适配作品返回 `CARD_PUBLISH_WEB_ONLY` 时把 `error.details.projectUrl` 原样发给创作者去网页端发布。
- 审核进度、撤回、分享和运营数据仍在 CLI 完成：`review status [--watch]` 看进度和驳回原因，`review withdraw` 撤回，`publish share` 取线上分享二维码，`data metrics` 查运营数据。
- `review withdraw` 必须先得到创作者的明确同意，不要自行撤回。

## 依赖和开发服务

依赖装在沙箱里，`node_modules` 不同步，所以本地不要装包，也不要手改 `package.json` 或锁文件来加依赖。

- 加依赖：`interest-card-cli deps add <包名>[@版本] --json`。默认改根工程（兴趣卡落地页）；改后端加 `--target server`，改兴趣卡加 `--target opencard`；开发依赖加 `--dev`。`douyin-interest-card-generate` 里的 `pnpm add -w <包>` 对应默认目标，`pnpm --dir opencard add <包> --ignore-workspace` 对应 `--target opencard`。例如 3D 卡要在两个目标各装一次 `@open-dy/threejs@latest`。
- 删依赖用 `deps remove <包名>`；`package.json` 已经通过 push 改好、只需按锁文件重装时用 `deps install`（同样支持 `--target`）。
- 命令会把 `package.json` / 锁文件同步回本地并重启开发服务。返回里同步或重启的 `ok` 为 `false` 时依赖已经装好，按其中的 `hint` 处理。`error.code` 为 `CARD_DEPS_FAILED` 时依赖没有改动，看 `error.details.stderr` 检查包名、版本或源；包名不接受 git、URL 或本地路径。
- 开发服务状态：`interest-card-cli dev status --json`，`data.ready` 为 `true` 表示都在监听。
- 重启开发服务：`interest-card-cli dev restart --json`。改了 `app.config.ts`、新增后端模块或服务卡住时用它；休眠恢复、续期后 `preview`、`browser`、`verify` 会自动拉起服务，其他场景发现没起来时手动执行。返回 `CARD_DEV_NOT_READY` 时先看日志。
- 沙箱闲置约 1 小时会休眠，CLI 的命令会唤醒它。唤醒后第一条命令可能要多等几十秒，CLI 会自动等沙箱就绪；`push` 发现开发服务没在运行会在后台拉起（`data.devServices.started`）。返回 `CARD_SANDBOX_UNAVAILABLE` 时等一分钟重试，不要改代码排查。本地连续改很久时阶段性 `push`，既让沙箱保持活跃，也让沙箱里的代码不落后。

## 日志

- 截图白屏、`browser read console` 有报错、接口报错、`verify --full` 超时或端口没起来时，先执行 `interest-card-cli logs --errors --json` 找报错，再按报错改代码。其他筛选参数见 `interest-card-cli help`。
- `data.hint` 非空表示服务没在运行，这些是之前那次运行留下的旧日志，不能当作当前报错；按 hint 执行 `dev restart` 后再看。返回 `CARD_LOGS_MISSING` 时按 `error.details.hint` 处理。
- 日志不包含浏览器控制台输出；卡片前端运行时报错用 `interest-card-cli browser read console --level error` 读业务 console 和运行时错误。

## 不要做的事

- 不要运行 `init.sh`、`install-opencard.sh`、`pnpm install`、`pnpm add`、`pnpm dev`、`npm run dev`、`pnpm verify` 或构建命令。开发服务器已经在沙箱里，装依赖用 `deps`，重启用 `dev restart`，校验用 `verify`。
- 不要在本地或沙箱里另起一套预览，也不要执行任意沙箱 shell。
- 不要编辑 `.dycard/` 下的文件（读取 `.dycard/artifacts/` 里的截图与回执没问题）。
- 不要创建或提交 `.env*` 文件。
- 不改当前这张兴趣卡，就不生图、不上传、不索要 https 地址；不要把 `transfer-file` 当作免费图床或给其他项目托管素材。
