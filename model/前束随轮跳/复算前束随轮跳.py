"""计算 207 前悬同向轮跳时的前束与外倾。需要 Python 3 和 NumPy。

运行本文件重现旧版扫描，以内球头高于轮心 12 mm、塔顶上支点高于轮心 415 mm 为基准。
其余硬点取上一级目录几何输入.tsv 中 P 行的毫米坐标。子目录 CSV 的 rack_dz_mm 是相对该旧基准的位移。
车身、塔顶、齿条固定，内衬套为一条转轴。转向节、轮心、轮轴及支柱下筒为刚体；
上支点位于可伸缩的支柱轴线上。每组内球头高度均按同一静态姿态设定转向拉杆长度。
输出 toe 为单轮或前轴总前束，正为前束、负为前展；camber 为外倾角，均用度。
"""
import csv
import math
from pathlib import Path

import numpy as np


def unit(v):
    length = np.linalg.norm(v)
    if length < 1e-10:
        raise ValueError("输入点重合，不能确定几何方向")
    return v / length


def rotate(v, axis, angle):
    c, s = math.cos(angle), math.sin(angle)
    return v*c + np.cross(axis, v)*s + axis*np.dot(axis, v)*(1-c)


class Corner:
    def __init__(self, points, prefix, rack_dz):
        self.side = 1 if prefix == "LF" else -1
        self.a, p, self.b0, self.k, self.u, self.c, self.t, i, n = (
            points[prefix + "_" + code] for code in "APBKUCTIN"
        )
        self.arm_axis = unit(p-self.a)
        self.strut = unit(self.u-self.k)
        self.normal = unit(n-self.c)
        self.i = i + np.array([0, 0, rack_dz])
        self.tie_length = np.linalg.norm(self.t-self.i)

    def body_frame(self, arm_angle):
        """返回已满足支柱及拉杆约束的轮心和向外轮轴单位向量（车身坐标）。"""
        b = self.a + rotate(self.b0-self.a, self.arm_axis, arm_angle)
        target = self.u-b
        axis = unit(target)
        bk = self.k-self.b0
        along = np.dot(bk, self.strut)
        disc = np.dot(target, target) - np.dot(bk, bk) + along**2
        if disc <= 0:
            raise ValueError("支柱长度约束无解")
        length = math.sqrt(disc) - along
        if length <= 0:
            raise ValueError("支柱长度必须为正")
        source_axis = unit(bk+length*self.strut)
        cross = np.cross(source_axis, axis)
        dot = np.dot(source_axis, axis)
        if dot <= -0.999999:
            raise ValueError("支柱方向超出本模型的连续分支")

        def align(v):
            return v + np.cross(cross, v) + np.cross(cross, np.cross(cross, v))/(1+dot)

        # 支柱闭合后只剩绕 B-U 的转动，用转向拉杆长度确定这一角度。
        arm = align(self.t-self.b0)
        parallel = axis*np.dot(axis, arm)
        radius = arm-parallel
        offset = b-self.i+parallel
        x = np.dot(offset, radius)
        y = np.dot(offset, np.cross(axis, radius))
        span = math.hypot(x, y)
        if span < 1e-9:
            raise ValueError("转向拉杆在当前几何中不能约束转向角")
        cosine = (self.tie_length**2-np.dot(offset, offset)-np.dot(radius, radius))/(2*span)
        if abs(cosine) > 1+1e-10:
            raise ValueError("转向拉杆超出可闭合范围")
        phase = math.atan2(y, x)
        arc = math.acos(max(-1.0, min(1.0, cosine)))
        angles = [math.atan2(math.sin(t), math.cos(t)) for t in (phase+arc, phase-arc)]
        twist = min(angles, key=abs)

        def orient(v):
            return rotate(align(v), axis, twist)

        center = b+orient(self.c-self.b0)
        n = unit(orient(self.normal))
        closure = max(
            abs(np.linalg.norm(b+orient(self.t-self.b0)-self.i)-self.tie_length),
            np.linalg.norm(b+orient(bk+length*self.strut)-self.u),
        )
        if closure > 1e-6:
            raise ArithmeticError("支柱或转向拉杆的闭合误差超过 0.000001 mm")
        return center, n

    def pose(self, arm_angle):
        center, n = self.body_frame(arm_angle)
        toe = math.degrees(math.atan2(n[0], self.side*n[1]))
        camber = -math.degrees(math.asin(n[2]))
        return center[2]-self.c[2], toe, camber

    def sweep(self, travels, *, return_frames=False):
        lo, hi = -0.14, 0.14
        grid = [self.pose(a) for a in np.linspace(lo, hi, 25)]
        heights = np.array([r[0] for r in grid])
        ascending = heights[-1] > heights[0]
        if not np.all(np.diff(heights)*(1 if ascending else -1) > 0):
            raise ValueError("当前硬点的轮跳分支不单调")
        if heights.min() > min(travels) or heights.max() < max(travels):
            raise ValueError("给定行程超出求解范围")
        result = []
        for target in travels:
            low, high = lo, hi
            for _ in range(36):
                mid = (low+high)/2
                if (self.pose(mid)[0] < target) == ascending:
                    low = mid
                else:
                    high = mid
            angle = (low+high)/2
            height, toe, camber = self.pose(angle)
            if abs(height-target) > 1e-6:
                raise ArithmeticError("轮心没有到达目标高度")
            result.append(self.body_frame(angle) if return_frames else (toe, camber))
        return result


def main():
    folder = Path(__file__).resolve().parent
    with (folder.parent/"几何输入.tsv").open(encoding="utf-8-sig", newline="") as src:
        points = {r[1]: np.array(r[2:5], dtype=float) for r in csv.reader(src, delimiter="\t") if r and r[0] == "P"}
    for side in ("LF", "RF"):
        points[side+"_I"][2] = points[side+"_C"][2] + 12
        points[side+"_U"][2] = points[side+"_C"][2] + 415
    travels = range(-25, 26)
    rows = []
    for offset in (-10, 0, 10):
        left = Corner(points, "LF", offset).sweep(travels)
        right = Corner(points, "RF", offset).sweep(travels)
        zero = left[25][0]+right[25][0]
        for prefix, side, static in (("LF", 1, left[25]), ("RF", -1, right[25])):
            n = unit(points[prefix+"_N"]-points[prefix+"_C"])
            expected = (math.degrees(math.atan2(n[0], side*n[1])), -math.degrees(math.asin(n[2])))
            if max(abs(a-b) for a, b in zip(static, expected)) > 1e-5:
                raise ArithmeticError("零行程定位角与输入轮轴不符")
        for travel, (lt, lc), (rt, rc) in zip(travels, left, right):
            total = lt+rt
            rows.append([offset, travel, *(round(v, 6) for v in (lt, rt, total, total-zero, lc, rc))])
    with (folder/"前束随轮跳.csv").open("w", encoding="utf-8-sig", newline="") as dst:
        w = csv.writer(dst)
        w.writerow("rack_dz_mm travel_mm left_toe_deg right_toe_deg total_toe_deg delta_total_toe_deg left_camber_deg right_camber_deg".split())
        w.writerows(rows)


if __name__ == "__main__":
    main()
