# L5-01｜两座探测站

15 秒原创建模动画，1280×720，24 fps，无音轨。浏览器仅在点开课程短片并主动播放时加载影片；可选中文字幕附在播放器内，旁边也有文字说明。

- 发射：成片 2 秒，模型 0 秒。
- A（1 光秒）：成片 6 秒，模型 1 秒。
- B（2 光秒）：成片 10 秒，模型 2 秒。
- 成片的倍速、构图与真实物理时间分开。短片只讲真空中的单程传播；可操作实验另含理想回波。

本地重建：安装 Python 的 Pillow、NumPy，以及 FFmpeg、Noto CJK 字体，再从仓库根运行：

```sh
python3 v5/spacetime/media/render-retarded-light.py --out v5/spacetime/media
python3 - <<'PY'
from PIL import Image
name = 'v5/spacetime/media/retarded-light-poster'
with Image.open(name + '.png') as frame:
    frame.thumbnail((960, 540))
    frame.save(name + '.webp', quality=87, method=6)
PY
```

封面源 PNG 是重建副产物，不需要随站点部署。纸本、角度、颜色和时间读数改动都应重验两次到达帧。
