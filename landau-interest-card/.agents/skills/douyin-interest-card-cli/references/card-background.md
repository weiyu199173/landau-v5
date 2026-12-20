# 兴趣卡背景图

`feed/feed-card.json` 的 `CardBackgroundUrl` 是 Feed 卡整张 9:16 底图，卡片下方的按钮区也压在它上面，所以它的下半部分必须是和上方画面平滑衔接的主色。这张图只能由 `douyin-interest-card-design` 的 `widget.md`「背景图四步」产出：16:9 横图、取主色、拼成 9:16、上传。

本地只做第一步的横图。取主色、拼接、上传用的是平台沙箱里的工具，交给平台 Agent，本地不要自己装依赖取色或跑拼接脚本。交给平台时不单独发 reply，并入 SKILL.md「交给平台的事合成一条 reply」的那一条（模板见 `references/platform-batch.md` 第 1 项）。

不要这样做，校验通过了也不行：

- 直接生成一张 9:16 竖图当背景
- 自己裁切、上移、拼纯色块或叠渐变来凑出下半部分
- 校验报「bottom 30% is not a low-texture PrimaryColor continuation」时改图去凑指标。这条报错的意思是没走四步，从第 1 步重做
- 把平台返回的图转格式、缩放后再传一遍，或手写 `PrimaryColor`

## 第 1 步 准备 16:9 横图

本地有生图工具：出一张 16:9 横图，2560×1440 或工具能给的最接近的横图尺寸，不带水印。画面铺满、四角直角，不要文字、Logo、界面元素、设备外框和留白，提示词里不要写上下分区。提示词骨架：

```text
16:9 horizontal landscape image. Cinematic commercial poster.
[主题] scene. [主体]. [主色] palette, atmospheric lighting, particles, depth of field.
NO text, NO logos, NO watermarks, NO UI elements.
Style: film grain, high quality, vivid composition across full frame.
```

存成 `upload-assets/<语义>-hero-16x9.jpg`，`<语义>` 用小写英文加连字符，如 `world-cup-stadium`，不要叫 `background`。存成 JPG 即可，不用为了上传特意缩小或压缩，也不要裁切。

然后 `push`，确认返回 `ok: true` 且 `pushed` 里有这张图。`push` 失败（如 `CARD_WS_CLOSED`）时先原样重推一次；连续失败再把图等比缩到 1600 宽后重推。没推成功前不要发那条合并的 `reply`：平台找不到文件，会白跑一轮。

本地没有生图工具：跳过这一步，第 2 步用「没有横图」的那段话，让平台连横图一起生成。

## 第 2 步 交给平台做完剩下三步

写进合并 reply 的背景图那一项。本地已有横图时：

```text
兴趣卡背景图：按 design skill 的 widget.md「背景图四步」执行，第①步不要重新生图，直接用 /workspace/project/card-app/upload-assets/<语义>-hero-16x9.jpg 作为 16:9 横图，从第②步取色开始做到第④步上传。每一步只做一次。返回最终 9:16 背景图的 https 地址，和拼接脚本输出的 baseColor.hex。
```

本地没有横图时，把这一项换成：

```text
按 design skill 的 widget.md「背景图四步」完整执行，第①步按下面的画面描述生成 16:9 横图，只生成一次。画面描述：……
```

画面描述按第 1 步的提示词骨架写。

## 第 3 步 写入配置

1. 同一次改动里写进 `feed/feed-card.json`：`CardBackgroundUrl` 写平台返回的背景图地址，`PrimaryColor` 写平台返回的 `baseColor.hex`。两个值都原样使用。
2. 删掉 `upload-assets/`，`push`，再 `verify`。
3. 打开背景图地址看一眼：上方是完整横图，往下平滑过渡到主色，没有硬切线。过渡处颜色发脏或太跳，就回第 1 步换一张下缘更干净的横图重做，不要在本地修图。

平台没有返回 `baseColor.hex`，或只返回了横图地址：和其他失败项合成一条再要一次这两项，不要自己估一个色值。
