from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import cv2

src = "../data/关键场景/场景图/S1_903年夜饭圆桌参考.png"
dst = "../data/关键场景/场景图/S2_903年夜饭只剩两人参考.png"
bg_debug = "../data/关键场景/场景图/S2_903年夜饭透明背景估算参考.png"
mask_debug = "../data/关键场景/场景图/S2_903年夜饭三人透明mask参考.png"

img = Image.open(src).convert("RGB")
arr = np.array(img, dtype=np.float32)
h, w = arr.shape[:2]

# 手工贴合三个人的轮廓。这里的 mask 只用于合成，不会在画面上出现白雾。
# 相比 AI 重绘或大面积 inpaint，这种方式能最大限度保持桌子、电视、窗户、菜品不变。
person_polygons = [
    # 孙女：头发、粉色棉服、手和碗周围
    [(270, 410), (335, 365), (435, 390), (465, 475), (430, 590), (300, 620), (225, 550), (225, 455)],
    # 儿媳：头发、浅色毛衣、左手夹菜、右手端碗
    [(570, 330), (650, 330), (735, 405), (755, 545), (690, 645), (555, 625), (500, 540), (510, 420)],
    # 儿子：头、黑色棉服、双手和碗
    [(700, 420), (835, 435), (910, 535), (905, 700), (820, 770), (690, 730), (635, 625), (650, 495)],
]

hard_mask = Image.new("L", (w, h), 0)
draw = ImageDraw.Draw(hard_mask)
for polygon in person_polygons:
    draw.polygon(polygon, fill=255)

combined = np.array(hard_mask, dtype=np.uint8)
Image.fromarray(combined).save(mask_debug)

# 背景估算：
# 1. 先用每个人周围一圈的环境色填掉人物区域，避免人物自身颜色参与模糊。
# 2. 再做强模糊，得到“透过人物后看到的周围环境色”。
filled = arr.copy()
mask_np = np.array(hard_mask, dtype=np.uint8)
kernel_ring_outer = np.ones((81, 81), np.uint8)
kernel_ring_inner = np.ones((17, 17), np.uint8)

for polygon in person_polygons:
    single = Image.new("L", (w, h), 0)
    single_draw = ImageDraw.Draw(single)
    single_draw.polygon(polygon, fill=255)
    single_np = np.array(single, dtype=np.uint8)

    outer = cv2.dilate(single_np, kernel_ring_outer, iterations=1)
    inner = cv2.dilate(single_np, kernel_ring_inner, iterations=1)
    ring = ((outer > 0) & (inner == 0) & (mask_np == 0))

    # 用中位数更抗干扰；若某个环太小，则退回全局暖墙色。
    if ring.sum() > 100:
        color = np.median(arr[ring], axis=0)
    else:
        color = np.array([210.0, 190.0, 160.0])
    filled[single_np > 0] = color

background = cv2.GaussianBlur(np.clip(filled, 0, 255).astype(np.uint8), (101, 101), 0).astype(np.float32)
Image.fromarray(np.clip(background, 0, 255).astype(np.uint8)).save(bg_debug)

# 透明合成：最终像素 = 背景估算 * 88% + 原彩色人物 * 12%。
# feather 只柔化边缘；人物内部保留原始彩色信息，不做黑白灰。
feather_mask = hard_mask.filter(ImageFilter.GaussianBlur(radius=12))
m = np.array(feather_mask, dtype=np.float32) / 255.0
alpha = 0.12
translucent_people = background * (1.0 - alpha) + arr * alpha
result = arr * (1.0 - m[..., None]) + translucent_people * m[..., None]

# 轻微降温只作用在三个人区域，表现“记忆退下去”，避免改动整体场景。
cool_strength = m * 0.14
result[:, :, 0] = result[:, :, 0] * (1.0 - cool_strength * 0.16)
result[:, :, 2] = np.clip(result[:, :, 2] * (1.0 + cool_strength * 0.12), 0, 255)

result = np.clip(result, 0, 255).astype(np.uint8)
Image.fromarray(result).save(dst)
print(f"✓ 已保存: {dst}")
print(f"✓ 已保存补背景中间图: {bg_debug}")
print(f"✓ 已保存人物mask参考图: {mask_debug}")

checks = [
    (365, 440, "孙女"),
    (650, 450, "儿媳"),
    (725, 530, "儿子"),
    (170, 540, "老奶奶(不变)"),
    (470, 860, "老爷爷(不变)"),
]
for (px, py, label) in checks:
    orig = arr[py, px].astype(int)
    new  = result[py, px].astype(int)
    diff = abs(int(new[0]) - int(orig[0]))
    flag = "★" if diff > 15 else "  "
    print(f"  {flag} {label} ({px},{py}): {orig} → {new}  Δ={diff}")
