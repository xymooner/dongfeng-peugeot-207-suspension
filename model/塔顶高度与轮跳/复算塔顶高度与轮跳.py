"""按相同静态定位重建不同高度的麦弗逊支柱，计算左右单轮定位角。需要 NumPy。

直接运行本文件重现旧版塔顶高度扫描。两侧拉杆内球头距各自轮心固定为 +12 mm，
其余硬点从上一级项目读取。输出写入同目录的“塔顶高度与轮跳.csv”。
高度为运动学支点 U 相对本侧静态轮心的高度；轮跳向上为正。所有长度单位为 mm。
前束为正表示车轮前端向车内，外倾为负表示车轮上端向车内。角度单位为度。
"""
import csv
import importlib.util
import math
from pathlib import Path

import numpy as np


FOLDER = Path(__file__).resolve().parent
PROJECT = FOLDER.parent
HEIGHTS = range(375, 496, 5)
TRAVELS = range(-25, 26)
FIELDS = ("height_mm", "travel_mm", "left_camber_deg", "right_camber_deg",
          "left_toe_deg", "right_toe_deg")


def load_corner_solver():
    path = PROJECT / "前束随轮跳" / "复算前束随轮跳.py"
    spec = importlib.util.spec_from_file_location("peugeot207_bump_steer", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Corner


def read_points():
    with (PROJECT / "几何输入.tsv").open(encoding="utf-8-sig", newline="") as source:
        points = {row[1]: np.array(row[2:5], dtype=float)
                  for row in csv.reader(source, delimiter="\t") if row and row[0] == "P"}
    for side in ("LF", "RF"):
        points[side + "_I"][2] = points[side + "_C"][2] + 12
    return points


def solve_height(corner_type, points, prefix, height):
    # 只替换本侧 U 的 Z，保留轮轴、下夹口及转向拉杆两端的静态坐标。
    top = points[prefix + "_U"].copy()
    top[2] = points[prefix + "_C"][2] + height
    adjusted = dict(points)
    adjusted[prefix + "_U"] = top
    corner = corner_type(adjusted, prefix, rack_dz=0)
    values = corner.sweep(TRAVELS)
    static_toe, static_camber = values[TRAVELS.index(0)]
    wheel_axis = points[prefix + "_N"] - points[prefix + "_C"]
    side = 1 if prefix == "LF" else -1
    input_toe = math.degrees(math.atan2(wheel_axis[0], side * wheel_axis[1]))
    input_camber = -math.degrees(math.asin(wheel_axis[2] / np.linalg.norm(wheel_axis)))
    if abs(static_toe - input_toe) > 1e-6 or abs(static_camber - input_camber) > 1e-6:
        raise ValueError(f"{prefix} 上支点高度 {height} mm 的零行程解未回到输入定位角")
    return values


def main():
    points = read_points()
    corner_type = load_corner_solver()
    rows = []
    for height in HEIGHTS:
        left = solve_height(corner_type, points, "LF", height)
        right = solve_height(corner_type, points, "RF", height)
        for travel, (lt, lc), (rt, rc) in zip(TRAVELS, left, right):
            rows.append([height, travel, *(f"{x:.9f}" for x in (lc, rc, lt, rt))])
    output = FOLDER / "塔顶高度与轮跳.csv"
    with output.open("w", encoding="utf-8-sig", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"已计算 {len(HEIGHTS)} 个高度，每侧 {len(TRAVELS)} 个轮跳位置：{output}")


if __name__ == "__main__":
    main()
