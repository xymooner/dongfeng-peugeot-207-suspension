"""国产 207 左前麦弗逊轮跳估算，长度单位 mm，角度单位 °。需要 Python 3.8 或更高版本。

在本文件夹运行 python 复算左前轮跳.py，重算 CSV。
例如 python 复算左前轮跳.py --inboard 5，比较基准与塔顶向车内移动 5 mm。
输入为 TSV 中 LF_A、P、B、K、U、C 的 P 行数值坐标和 G 行「左前外倾」。
改了 CAD 中的硬点后，须把重建后的数值坐标同步到 TSV 的 P 行。
"""
import argparse
import csv
import math
from pathlib import Path


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(vector):
    length = math.sqrt(dot(vector, vector))
    if length < 1e-9:
        raise ValueError("内衬套轴或支柱轴长度为零，请检查输入坐标。")
    return tuple(x / length for x in vector)


def camber_curve(filename, inboard):
    """球头沿空间摆臂轴转动，羊角、轮心与伸缩支柱在 Y-Z 平面内联立。"""
    points = {}
    static_camber = None
    with filename.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.reader(file, delimiter="\t"):
            if row[:2] == ["G", "左前外倾"]:
                static_camber = float(row[2])
            if row[:1] == ["P"] and row[1].startswith("LF_"):
                points[row[1]] = tuple(map(float, row[2:5]))
    if static_camber is None:
        raise ValueError("缺少 G 行「左前外倾」。")
    front, rear, ball0, clamp, top, center = (points["LF_" + key] for key in "APBKUC")
    axis = unit(subtract(rear, front))
    arm = subtract(ball0, front)
    ax, ay, az = axis
    x, y, z = arm
    cross = (ay*z-az*y, az*x-ax*z, ax*y-ay*x)
    axial = dot(axis, arm)
    strut = unit(subtract(top[1:], clamp[1:]))
    ball_to_clamp = subtract(clamp[1:], ball0[1:])
    ball_to_center = subtract(center[1:], ball0[1:])

    def pose(angle):
        ca, sa = math.cos(angle), math.sin(angle)
        # 绕 A-P 轴作 Rodrigues 旋转。
        ball = tuple(o + r*ca + c*sa + a*axial*(1-ca)
                     for o, r, c, a in zip(front, arm, cross, axis))
        target = (top[1] - inboard - ball[1], top[2] - ball[2])
        # 支柱伸缩后，未旋转羊角上的「球头→新塔顶」向量与 target 等长。
        projection = dot(ball_to_clamp, strut)
        discriminant = dot(target, target) - dot(ball_to_clamp, ball_to_clamp) + projection**2
        if discriminant <= 0:
            raise ValueError("该行程下支柱无法闭合。")
        length = math.sqrt(discriminant) - projection
        if length <= 0:
            raise ValueError("计算到负的支柱长度，请查看硬点。")
        vy, vz = (a + length*b for a, b in zip(ball_to_clamp, strut))
        rotation = math.atan2(vy*target[1] - vz*target[0], vy*target[0] + vz*target[1])
        cr, sr = math.cos(rotation), math.sin(rotation)
        if math.hypot(cr*vy - sr*vz - target[0], sr*vy + cr*vz - target[1]) > 1e-7:
            raise ValueError("支柱未闭合。")
        height = ball[2] + sr*ball_to_center[0] + cr*ball_to_center[1]
        return height - center[2], static_camber - math.degrees(rotation)

    # 在包含静态姿态的单调分支上，用轮心高度反求摆臂转角。
    lo, hi = -0.25, 0.25
    heights = [pose(lo + (hi-lo)*i/100)[0] for i in range(101)]
    increasing = heights[-1] > heights[0]
    if not all((b > a if increasing else b < a) for a, b in zip(heights, heights[1:])):
        raise ValueError("轮跳在当前转角区间不单调，请检查硬点或缩小摆臂转角范围。")
    if min(heights) > -25 or max(heights) < 25:
        raise ValueError("当前硬点的求解区间未覆盖全部 ±25 mm 行程。")
    result = []
    for travel in range(-25, 26):
        low, high = lo, hi
        for _ in range(50):
            middle = (low + high) / 2
            if (pose(middle)[0] < travel) == increasing:
                low = middle
            else:
                high = middle
        actual, camber = pose((low + high) / 2)
        if abs(actual-travel) > 1e-7:
            raise ValueError("轮心高度求解未收敛。")
        result.append(camber)
    if inboard == 0 and abs(result[25]-static_camber) > 1e-7:
        raise ValueError("基准零行程与输入外倾不一致。")
    return result


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, default=root / "几何输入.tsv", help="几何输入 TSV")
    parser.add_argument("--inboard", type=float, default=10, help="塔顶向内位移 mm，负值表示向外")
    parser.add_argument("--output", type=Path, help="输出 CSV 路径")
    args = parser.parse_args()
    if not math.isfinite(args.inboard):
        parser.error("塔顶位移须为有限数值。")
    suffix = "" if args.inboard == 10 else f"_塔顶内移{args.inboard:g}mm"
    output = args.output or root / f"207_左前轮跳曲线{suffix}.csv"
    baseline = camber_curve(args.input, 0)
    shifted = camber_curve(args.input, args.inboard)
    with output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["左前轮心垂向位移_mm", "基准外倾_deg", f"塔顶内移{args.inboard:g}mm外倾_deg"])
        for travel, original, moved in zip(range(-25, 26), baseline, shifted):
            writer.writerow([travel, f"{original:.5f}", f"{moved:.5f}"])
    print("已生成", output)


if __name__ == "__main__":
    main()
