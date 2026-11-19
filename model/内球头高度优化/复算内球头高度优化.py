"""固定塔顶 U 高于静态轮心 415 mm，优化两侧转向拉杆内球头的共同竖直位移。

使用 NumPy 和同项目的三维前悬运动学求解器。输出高度扫描及代表工况 CSV。
本目录保存优化前的高度对比，offset_mm 的零点为两侧内球头高于静态轮心 12 mm。
目标为两前轮同向轮跳 ±25 mm 时，前轴总前束相对本工况静态值的最大绝对偏差。
每个高度按原静态轮轴姿态确定直拉杆有效长度，车身和转向机在轮跳时固定。
"""
import csv
import importlib.util
import math
from bisect import bisect_left
from functools import lru_cache
from pathlib import Path

import numpy as np


FOLDER = Path(__file__).resolve().parent
PROJECT = FOLDER.parent
TRAVELS = range(-25, 26)


def inputs():
    spec = importlib.util.spec_from_file_location(
        "bump_steer", PROJECT / "前束随轮跳" / "复算前束随轮跳.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with (PROJECT / "几何输入.tsv").open(encoding="utf-8-sig", newline="") as file:
        points = {r[1]: np.array(r[2:5], dtype=float)
                  for r in csv.reader(file, delimiter="\t") if r and r[0] == "P"}
    for side in ("LF", "RF"):
        points[side + "_I"][2] = points[side + "_C"][2] + 12
        points[side + "_U"][2] = points[side + "_C"][2] + 415
    return module.Corner, points


class ToeAtTravel:
    """沿通过静态姿态的单调分支，以轮心真实竖向行程反求摆臂转角。"""

    def __init__(self, corner):
        self.corner = corner
        angles = np.linspace(-0.14, 0.14, 33)
        knots = [(corner.pose(a)[0], a) for a in angles]
        if knots[-1][0] < knots[0][0]:
            knots.reverse()
        self.heights, self.angles = zip(*knots)
        if min(np.diff(self.heights)) <= 0 or self.heights[0] > -25 or self.heights[-1] < 25:
            raise ValueError("单调连续的解没有覆盖目标行程")

    def __call__(self, target):
        upper = bisect_left(self.heights, target)
        z0, z1 = self.heights[upper-1:upper+1]
        a0, a1 = self.angles[upper-1:upper+1]
        for _ in range(32):
            angle = a0 + (a1-a0)*(target-z0)/(z1-z0)
            height, toe, _ = self.corner.pose(angle)
            if abs(height-target) < 1e-8:
                return toe
            if height < target:
                z0, a0 = height, angle
            else:
                z1, a1 = height, angle
        raise ArithmeticError("轮心行程反解未收敛")


def minimize(func, lo, hi, tolerance):
    ratio = (math.sqrt(5)-1)/2
    x1, x2 = hi-ratio*(hi-lo), lo+ratio*(hi-lo)
    f1, f2 = func(x1), func(x2)
    while hi-lo > tolerance:
        if f1 < f2:
            hi, x2, f2 = x2, x1, f1
            x1 = hi-ratio*(hi-lo)
            f1 = func(x1)
        else:
            lo, x1, f1 = x1, x2, f2
            x2 = lo+ratio*(hi-lo)
            f2 = func(x2)
    return (lo+hi)/2


def travel_extrema(delta):
    # 整毫米寻找各局部极值的区间，再细化；端点和静态位置也参加比较。
    values = [delta(t) for t in TRAVELS]
    candidates = [min(values), max(values)]
    for t, (a, b, c) in zip(range(-24, 25), zip(values, values[1:], values[2:])):
        if b < min(a, c):
            candidates.append(delta(minimize(delta, t-1, t+1, 1e-4)))
        if b > max(a, c):
            candidates.append(delta(minimize(lambda x: -delta(x), t-1, t+1, 1e-4)))
    return min(candidates), max(candidates)


def write_results(name, fields, rows):
    with (FOLDER / name).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(fields.split())
        writer.writerows(rows)


def main():
    corner, points = inputs()
    above_hub = points["LF_I"][2]-points["LF_C"][2]
    if abs(above_hub-(points["RF_I"][2]-points["RF_C"][2])) > 1e-7:
        raise ValueError("本试算的左右初始内球头距轮心高度应相同")

    def curves(offset):
        return [ToeAtTravel(corner(points, side, offset)) for side in ("LF", "RF")]

    @lru_cache(maxsize=None)
    def metrics(offset):
        left, right = curves(offset)
        zero = left(0)+right(0)
        lo, hi = travel_extrema(lambda t: left(t)+right(t)-zero)
        return max(-lo, hi), hi-lo, lo, hi

    coarse = list(range(-80, 81, 4))
    best_grid = min(coarse, key=lambda x: metrics(x)[0])
    if best_grid in (coarse[0], coarse[-1]):
        raise ValueError("扫描最优点在边界，应扩展高度范围")
    optimum = minimize(lambda x: metrics(x)[0], best_grid-4, best_grid+4, 1e-5)
    rounded = min((math.floor(optimum), math.ceil(optimum)), key=lambda x: metrics(x)[0])
    cases = {"current": 0, "optimum": optimum, "rounded": rounded,
             "lower_neighbor": rounded-1, "upper_neighbor": rounded+1}
    offsets = sorted(set(coarse) | set(np.arange(rounded-5, rounded+5.01, 0.25)) |
                     set(cases.values()))
    scan = [[f"{d:.8f}", f"{d+above_hub:.8f}", *(f"{v:.10f}" for v in metrics(d))]
            for d in offsets]
    write_results("高度扫描.csv",
                  "offset_mm above_hub_mm max_abs_deg peak_to_peak_deg min_delta_deg max_delta_deg", scan)
    rows = []
    for case, offset in cases.items():
        left, right = curves(offset)
        zero = left(0)+right(0)
        for t in np.linspace(-25, 25, 201):
            lt, rt = left(t), right(t)
            rows.append([case, f"{offset:.8f}", f"{t:.2f}", *(f"{v:.10f}" for v in
                         (lt, rt, lt+rt, lt+rt-zero))])
    write_results("代表曲线.csv",
                  "case offset_mm travel_mm left_toe_deg right_toe_deg total_toe_deg delta_total_toe_deg",
                  rows)
    print(f"内球头位移 {optimum:+.5f} mm，距轮心 {above_hub+optimum:+.5f} mm；"
          f"最大总前束偏差 {metrics(optimum)[0]:.6f}°，峰峰值 {metrics(optimum)[1]:.6f}°")


if __name__ == "__main__":
    main()
