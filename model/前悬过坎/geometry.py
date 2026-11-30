"""207 前悬车身坐标系外倾和单轮前束，角度为度，轮心相对车身压缩为正，单位 mm。

geometry.csv 取自 ../过弯异向轮跳/过弯异向轮跳.csv 的两列车身角度。
项目以固定齿条分别求两轮的空间姿态，所以每侧的车身角度只取决于该侧轮跳。
这里把两侧置于相同轮跳，等效于同时通过横向凸起。输入表对应支柱 U 高于轮心
415 mm、拉杆内球头 I 低于轮心 7 mm。以上均为当前模型工况。
重新运行项目的过弯轮跳求解器后，可运行本文件刷新查表；日常插值只用标准库。
"""

import csv
import math
from pathlib import Path


FOLDER = Path(__file__).resolve().parent
TABLE = FOLDER / "geometry.csv"
TRAVELS = range(-25, 26)
ANGLES = ("camber_left", "toe_left", "camber_right", "toe_right")
FIELDS = ("travel", *ANGLES)


def load_geometry():
    """读取每 1 mm 的已解定位角。外倾为负表示轮顶向内，前束为正表示轮前端向内。"""
    with TABLE.open(encoding="utf-8-sig", newline="") as stream:
        rows = [{key: float(row[key]) for key in FIELDS} for row in csv.DictReader(stream)]
    if [row["travel"] for row in rows] != list(TRAVELS):
        raise ValueError("geometry.csv 的轮跳应从 -25 到 +25 mm，间隔为 1 mm")
    if not all(math.isfinite(row[key]) for row in rows for key in ANGLES):
        raise ValueError("geometry.csv 包含无效角度")
    return rows


def interpolate(rows, travel):
    """逐侧线性插值；超出几何解范围时，返回四个空值。"""
    if not rows[0]["travel"] <= travel <= rows[-1]["travel"]:
        return dict.fromkeys(ANGLES)
    index = math.floor(travel - rows[0]["travel"])
    low = rows[index]
    fraction = travel - low["travel"]
    if fraction == 0 or index == len(rows) - 1:
        return {key: low[key] for key in ANGLES}
    high = rows[index + 1]
    return {key: low[key] + fraction * (high[key] - low[key]) for key in ANGLES}


def rebuild():
    """按车轮和轮跳对齐原始逐轮数据，舍去过弯侧倾折算和相反轮跳下的总前束。"""
    source = FOLDER.parent / "过弯异向轮跳" / "过弯异向轮跳.csv"
    corners = {"左前": {}, "右前": {}}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            corner = corners[row["车轮"]]
            travel = int(row["轮心行程_mm"])
            angles = (row["车身外倾_deg"], row["车身单轮前束_deg"])
            if travel in corner and corner[travel] != angles:
                raise ValueError(f"轮跳 {travel} mm 时 {row['车轮']} 的重复数据不一致")
            corner[travel] = angles
    if any(set(corner) != set(TRAVELS) for corner in corners.values()):
        raise ValueError("源文件缺少一侧轮跳数据或超出既定范围")
    with TABLE.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows((t, *corners["左前"][t], *corners["右前"][t]) for t in TRAVELS)


if __name__ == "__main__":
    rebuild()
