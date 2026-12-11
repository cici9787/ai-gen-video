# 原创小说预告片样片

成品在 `deliverables/`，两个项目各含一张 JPG 封面和一条 MP4 预告。重建需要 Python 3、Pillow、FFmpeg 和中文字体；可用 `TRAILER_FONT` 指定字体。

```bash
python3 tune_pic/trailer_launch/render.py       # 两套
python3 tune_pic/trailer_launch/render.py moon  # 只渲染东方奇幻
python3 tune_pic/trailer_launch/render.py doll  # 只渲染人偶悬疑
```

文字、分镜时长和音轨的生成逻辑都在 `render.py`。音轨用本地振荡器合成，不含外部曲目；字幕及片尾直接渲染在画面上。裁切、推镜和定格由 FFmpeg 完成，不新增平台生成任务。

## 资产与可复用提示词

- `artwork/moon.jpg`：竖屏东方奇幻。淡粉珠光衣袖的成年仙女伸手接住水上的暖金纸灯，白玉渡船将离岸；远处珠母贝壳穹顶的巨大月宫倾入厚云，瀑布随之倾斜。银白月光、少量暖金、低饱和、白玉雕刻、底部留字幕空间。参考现有 `../output/三仙女飞舞.png`；灯上的名字由字幕交代，避免生成错字。
- `artwork/doll.jpg`：竖屏洛可可悬疑。对称候诊厅，两个成年瓷制球关节人偶分坐走道两边，相同的脸、金色卷发与珍珠项链；左侧衣裙有一处补丁，右侧是崭新的同款裙。暖琥珀灯、粉金与旧黄铜；两人确实在同一个房间，不是镜面反射。参考现有 `../output/怪诞人偶.png`。
- `artwork/doll_counter.jpg`：上图左侧同一成年主角，独自在玫瑰木柜台递出破旧怀表。略俯拍，眼睛与怀表清楚，柔和琥珀光，无工作人员、文字或水印。参考 `artwork/doll.jpg`。
- 存量镜头：`../output/云阙月殿.png`、`../output/三仙女飞舞.mp4`、`../output/怪诞人偶.png`。重建时在原目录保留这三项；Vidu 存量视频仅取画面，丢弃原音轨。

接单短文、试单范围和首月决策见 [接单与复盘](接单与复盘.md)；实际数据记入 [触达记录](触达记录.csv)。
