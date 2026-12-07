#!/usr/bin/env python3
"""按三视图生成有体积的人物网格。

宽度取正面图，前后厚度取侧面图（侧面图人脸朝左，左边缘是身体前面）。
每一层横截面做成圆润的闭合形状；手臂、腿这类分开的部分单独做成圆柱。
正面贴 front.png，背面贴 back.png。
输出 blender/character.obj 和 character.mtl。
"""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
REFS = ROOT / "refs"
OUT_OBJ = ROOT / "character.obj"
OUT_MTL = ROOT / "character.mtl"
HEIGHT = 1.68
STEP = 2
ROUNDNESS = 2.6


def load_mask(path: Path) -> np.ndarray:
    image = np.asarray(Image.open(path).convert("RGB"))
    mask = np.any(image < 250, axis=2)
    for row in mask:
        cols = np.flatnonzero(row)
        for left, right in zip(cols, cols[1:]):
            if right - left <= 4:
                row[left : right + 1] = True
    return mask


def smooth(values: np.ndarray, window: int) -> np.ndarray:
    kernel = np.ones(window) / window
    padded = np.pad(values, window // 2, mode="edge")
    return np.convolve(padded, kernel, mode="valid")[: len(values)]


def side_profile(mask: np.ndarray):
    count = mask.shape[0]
    front = np.full(count, np.nan)
    back = np.full(count, np.nan)
    for index, row in enumerate(mask):
        cols = np.flatnonzero(row)
        if len(cols):
            front[index] = cols[0]
            back[index] = cols[-1]
    known = np.flatnonzero(~np.isnan(front))
    axis = np.arange(count)
    front = np.interp(axis, known, front[known])
    back = np.interp(axis, known, back[known])
    return smooth(front, 15), smooth(back, 15)


def runs(row: np.ndarray):
    cols = np.flatnonzero(row)
    if len(cols) == 0:
        return []
    breaks = np.flatnonzero(np.diff(cols) > 1)
    starts = np.concatenate(([cols[0]], cols[breaks + 1]))
    ends = np.concatenate((cols[breaks], [cols[-1]]))
    return list(zip(starts.tolist(), ends.tolist()))


def fullness(t: float) -> float:
    return (1.0 - min(abs(t), 1.0) ** ROUNDNESS) ** (1.0 / ROUNDNESS)


def main():
    front_mask = load_mask(REFS / "front.png")
    side_mask = load_mask(REFS / "side.png")
    back_mask = load_mask(REFS / "back.png")
    height, width = front_mask.shape
    back_height, back_width = back_mask.shape
    rows = np.flatnonzero(front_mask.any(axis=1))
    top, bottom = int(rows[0]), int(rows[-1])
    scale = HEIGHT / (bottom - top + 1)

    side_front, side_back = side_profile(side_mask)
    body_rows = slice(top, bottom + 1)
    side_mid = float(np.median((side_front[body_rows] + side_back[body_rows]) / 2))
    centre_x = float(np.median([(r[0][0] + r[-1][1]) / 2 for r in map(runs, front_mask[rows]) if r]))

    side_width = side_mask.shape[1]
    side_height = side_mask.shape[0]
    vertices = []
    uvs = []
    side_uvs = []
    front_faces = []
    back_faces = []
    side_faces = []
    grid = {}

    def add_vertex(x, y, z, u, v):
        vertices.append((x, y, z))
        uvs.append((u, v))
        side_u = (side_mid + y / scale) / (side_width - 1)
        side_v = 1.0 - (bottom - z / scale) / (side_height - 1)
        side_uvs.append((side_u, side_v))
        return len(vertices)

    def faces_sideways(quad):
        p = [np.array(vertices[i - 1]) for i in quad]
        normal = np.cross(p[2] - p[0], p[3] - p[1])
        length = np.linalg.norm(normal)
        return length > 0 and abs(normal[0]) / length > 0.6

    for py in range(top, bottom + 1, STEP):
        row_runs = runs(front_mask[py])
        if not row_runs:
            continue
        main_run = max(row_runs, key=lambda r: r[1] - r[0])
        y_front = (side_front[py] - side_mid) * scale
        y_back = (side_back[py] - side_mid) * scale
        y_mid = (y_front + y_back) / 2
        z = (bottom - py) * scale
        back_cols = np.flatnonzero(back_mask[min(py, back_height - 1)])
        full_left, full_right = row_runs[0][0], row_runs[-1][1]
        row = {}
        for run_id, (left, right) in enumerate(row_runs):
            if right - left < 2:
                continue
            mid = (left + right) / 2
            half = max((right - left) / 2, 1)
            is_main = (left, right) == main_run
            if is_main:
                reach_front = y_mid - y_front
                reach_back = y_back - y_mid
            else:
                radius = half * scale
                reach_front = reach_back = radius
            start = (left // STEP) * STEP
            for px in range(start, right + 1, STEP):
                if px < left:
                    continue
                t = (px - mid) / half
                s = fullness(t)
                x = (px - centre_x) * scale
                u = px / (width - 1)
                v = 1.0 - py / (height - 1)
                if len(back_cols):
                    along = (px - full_left) / max(full_right - full_left, 1)
                    back_x = back_cols[-1] - along * (back_cols[-1] - back_cols[0])
                    back_u = float(back_x) / (back_width - 1)
                    back_v = 1.0 - py / (back_height - 1)
                else:
                    back_u, back_v = u, v
                row[px] = (
                    run_id,
                    add_vertex(x, y_mid - reach_front * s, z, u, v),
                    add_vertex(x, y_mid + reach_back * s, z, back_u, back_v),
                )
        grid[py] = row

    ys = sorted(grid)
    for y0, y1 in zip(ys, ys[1:]):
        if y1 != y0 + STEP:
            continue
        for x0 in sorted(grid[y0]):
            x1 = x0 + STEP
            if x1 not in grid[y0] or x0 not in grid[y1] or x1 not in grid[y1]:
                continue
            a, b = grid[y0][x0], grid[y0][x1]
            d, c = grid[y1][x0], grid[y1][x1]
            if a[0] != b[0] or d[0] != c[0]:
                continue
            for quad, target in (
                ((a[1], d[1], c[1], b[1]), front_faces),
                ((a[2], b[2], c[2], d[2]), back_faces),
            ):
                (side_faces if faces_sideways(quad) else target).append(quad)

    OUT_MTL.write_text(
        "newmtl front\n"
        "Ka 1 1 1\nKd 1 1 1\nKs 0 0 0\nNs 1\n"
        "map_Kd refs/front.png\n"
        "newmtl back\n"
        "Ka 1 1 1\nKd 1 1 1\nKs 0 0 0\nNs 1\n"
        "map_Kd refs/back.png\n"
        "newmtl side\n"
        "Ka 1 1 1\nKd 1 1 1\nKs 0 0 0\nNs 1\n"
        "map_Kd refs/side.png\n",
        encoding="utf-8",
    )
    count = len(vertices)
    with OUT_OBJ.open("w", encoding="utf-8") as handle:
        handle.write("mtllib character.mtl\n")
        for x, y, z in vertices:
            handle.write(f"v {x:.5f} {y:.5f} {z:.5f}\n")
        for u, v in uvs + side_uvs:
            handle.write(f"vt {u:.5f} {v:.5f}\n")

        def write_faces(material, quads, uv_offset=0):
            handle.write(f"usemtl {material}\n")
            for quad in quads:
                handle.write(
                    "f " + " ".join(f"{i}/{i + uv_offset}" for i in quad) + "\n"
                )

        write_faces("front", front_faces)
        write_faces("back", back_faces)
        write_faces("side", side_faces, count)
    total = len(front_faces) + len(back_faces) + len(side_faces)
    print(f"vertices {count} faces {total} side {len(side_faces)}")
    print(f"wrote {OUT_OBJ}")


if __name__ == "__main__":
    main()
