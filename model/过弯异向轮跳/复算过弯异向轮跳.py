"""按项目当前硬点模拟一侧前轮压缩、另一侧等量回弹，导出单轮外倾和前束。

需要 NumPy。转向齿条锁在静态位置，0 至 25 mm 行程为轮心相对车身的垂向位移。
另给出平路、左右前轮有效滚动半径相同时两轮心等高的几何解，仅含车身绕 X 轴侧倾。
"""
import csv
import importlib.util
import math
from pathlib import Path

import numpy as np


FOLDER = Path(__file__).resolve().parent
PROJECT = FOLDER.parent


def wheel_angles(normal, side):
    sign = 1 if side == "LF" else -1
    camber = -math.degrees(math.asin(np.clip(normal[2], -1, 1)))
    toe = math.degrees(math.atan2(normal[0], sign * normal[1]))
    return camber, toe


def roll_about_x(vector, angle):
    x, y, z = vector
    c, s = math.cos(angle), math.sin(angle)
    return np.array([x, c*y-s*z, s*y+c*z])


def main():
    spec = importlib.util.spec_from_file_location(
        "peugeot207_front", PROJECT / "前束随轮跳" / "复算前束随轮跳.py")
    solver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(solver)
    with (PROJECT / "几何输入.tsv").open(encoding="utf-8-sig", newline="") as source:
        points = {r[1]: np.array(r[2:5], dtype=float)
                  for r in csv.reader(source, delimiter="\t") if r and r[0] == "P"}

    travels = range(-25, 26)
    frames, static = {}, {}
    for side in ("LF", "RF"):
        corner = solver.Corner(points, side, rack_dz=0)
        frames[side] = dict(zip(travels, corner.sweep(travels, return_frames=True)))
        static[side] = wheel_angles(frames[side][0][1], side)
        if not np.allclose(frames[side][0][0], corner.c, rtol=0, atol=1e-6):
            raise ArithmeticError("零行程轮心与输入硬点不一致")
        if not np.allclose(frames[side][0][1], corner.normal, rtol=0, atol=1e-8):
            raise ArithmeticError("零行程定位角与输入轮轴不一致")

    rows = []
    for turn, outer in (("左弯", "RF"), ("右弯", "LF")):
        for amplitude in range(26):
            travel = {s: amplitude if s == outer else -amplitude for s in frames}
            left_center = frames["LF"][travel["LF"]][0]
            right_center = frames["RF"][travel["RF"]][0]
            separation = left_center - right_center
            roll = math.atan2(-separation[2], separation[1])
            if abs(roll_about_x(separation, roll)[2]) > 1e-7:
                raise ArithmeticError("平路折算后的左右轮心高度不一致")
            body = {s: wheel_angles(frames[s][travel[s]][1], s) for s in frames}
            total = body["LF"][1] + body["RF"][1]
            for side, label in (("LF", "左前"), ("RF", "右前")):
                center, normal = frames[side][travel[side]]
                camber, toe = body[side]
                road_camber, road_toe = wheel_angles(roll_about_x(normal, roll), side)
                values = (camber, camber-static[side][0], toe, toe-static[side][1],
                          total, total-static["LF"][1]-static["RF"][1],
                          math.degrees(roll), road_camber, road_toe)
                rows.append([turn, label, "外侧" if side == outer else "内侧",
                             travel[side], *(f"{v:.8f}" for v in values)])
    output = FOLDER / "过弯异向轮跳.csv"
    with output.open("w", encoding="utf-8-sig", newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(["弯向", "车轮", "位置", "轮心行程_mm", "车身外倾_deg", "外倾变化_deg",
                         "车身单轮前束_deg", "单轮前束变化_deg", "车身前轴总前束_deg",
                         "前轴总前束变化_deg", "平路等半径侧倾_左高为正_deg",
                         "平路等半径对路外倾_deg", "平路等半径对路单轮前束_deg"])
        writer.writerows(rows)
    for s in ("LF", "RF"):
        z = points[s + "_C"][2]
        print(s, "U−C", points[s + "_U"][2]-z, "I−C", points[s + "_I"][2]-z)
    print(f"写入 {len(rows)} 条单轮记录：{output}")


if __name__ == "__main__":
    main()
