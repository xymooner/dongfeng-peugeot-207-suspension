"""从几何输入 TSV 的构造方程重新生成 OpenSCAD 模型。仅需 Python 3.8+ 标准库。"""
# SPDX-License-Identifier: MIT
import argparse
import csv
import re
from pathlib import Path


PARAMETERS = {
    "轴距": "wheelbase",
    "前轮距": "front_track",
    "后轮距": "rear_track",
    "前胎宽": "front_tyre_width",
    "后胎宽估值": "rear_tyre_width",
    "前轮圈直径": "front_rim_diameter",
    "后轮圈直径估值": "rear_rim_diameter",
    "前胎扁平比": "front_aspect_ratio",
    "后胎扁平比估值": "rear_aspect_ratio",
    "前名义压缩量": "front_static_deflection",
    "后名义压缩量": "rear_static_deflection",
    "左前外倾": "lf_camber",
    "右前外倾": "rf_camber",
    "左前前束": "lf_toe",
    "右前前束": "rf_toe",
    "后桥照片工况": "rear_photo_case",
    "后外倾参考": "rear_reference_camber",
    "后单轮前束参考": "rear_reference_toe",
    "照片左后外倾": "lr_photo_camber",
    "照片右后外倾": "rr_photo_camber",
    "照片左后前束": "lr_photo_toe",
    "照片右后前束": "rr_photo_toe",
    "塔顶中心跨距参考": "tower_span",
    "塔顶相对轮心高度": "strut_top_above_hub",
    "前拉杆内球头相对轮心高度": "inner_tie_rod_above_hub",
    "左S相对轮心高度": "lf_measured_top_above_hub",
    "右S相对轮心高度": "rf_measured_top_above_hub",
    "塔顶纵向偏置": "strut_top_x",
    "球心内缩": "ball_joint_inset",
    "球心低于轮心": "ball_joint_below_hub",
    "球心纵向偏置": "ball_joint_x",
    "支柱夹口内缩": "strut_clamp_inset",
    "夹口高于轮心": "strut_clamp_above_hub",
    "夹口纵向偏置": "strut_clamp_x",
    "内衬套纵向投影参考": "bushing_longitudinal_span",
    "球销至内衬套横向投影参考": "ball_to_bushing_lateral_span",
    "前内铰点纵向": "front_bushing_x",
    "前内铰点横向补偿": "front_bushing_y_correction",
    "前内铰点低于轮心": "front_bushing_below_hub",
    "后内铰点低于轮心": "rear_bushing_below_hub",
    "后摆臂枢轴前移": "rear_pivot_forward",
    "后枢轴内缩": "rear_pivot_inset",
    "后枢轴高于轮心": "rear_pivot_above_hub",
    "后轮端内缩": "rear_hub_inset",
    "轴线标尺": "wheel_axis_marker_length",
}

COLOURS = {
    "arm": "#246D82", "subframe": "#246D82", "upright": "#687B87",
    "strut": "#D37543", "damper": "#D37543", "steering": "#2E927F",
    "reararm": "#90729B", "axle": "#90729B", "torsion": "#725483",
}

HEADER = """// 东风标致 207 两厢 1.4 • 悬架几何 v0.1
// Copyright 2026 xymooner • SPDX-License-Identifier: CC-BY-4.0
// https://github.com/xymooner/dongfeng-peugeot-207-suspension
// https://creativecommons.org/licenses/by/4.0/
// 修改下列参数，按 F5 预览。坐标 X 朝前，Y 朝左，Z 朝上，单位 mm / °。
// LF/RF/LR/RR 表示左前、右前、左后、右后。S 为塔顶手量点，U 为支柱运动学上支点。
// 轮胎为名义圆环包络。杆件直径只用于识别构件，几何与适配结论均限于本车参考。
// 由同目录的几何输入.tsv 生成，编辑本文件不会回写到测量数据或 Python 仿真。

/* [车辆与硬点参数] */"""

MODULES = """
/* [Hidden] */
$fn = 72;

// Align a cylinder's local Z axis with a direction in vehicle coordinates.
module along_axis(origin, direction) {
    length = norm(direction);
    assert(length > 0, "Zero-length axis");
    translate(origin)
        rotate([0, atan2(norm([direction.x, direction.y]), direction.z),
                atan2(direction.y, direction.x)])
            children();
}

module rod(start, end, diameter, shade) {
    color(shade)
        along_axis(start, end - start)
            cylinder(h = norm(end - start), d = diameter);
}

module tyre(centre, axis_marker, outer_diameter, inner_diameter, width) {
    assert(width > 0 && outer_diameter > inner_diameter && inner_diameter > 0);
    color("#475D69")
        along_axis(centre, axis_marker - centre)
            difference() {
                cylinder(h = width, d = outer_diameter, center = true);
                cylinder(h = width + 2, d = inner_diameter, center = true);
            }
}"""


def expression(value):
    """TSV 与 OpenSCAD 三角函数均以角度作为输入。"""
    named = re.sub(r'"([^"]+)"', lambda match: PARAMETERS[match[1]], value)
    return re.sub(r"(?<=\d)mm\b", "", named)


def export(input_file, output_file):
    with input_file.open(encoding="utf-8-sig", newline="") as source:
        rows = [row for row in csv.reader(source, delimiter="\t", quoting=csv.QUOTE_NONE) if row]
    lines = [HEADER]
    for row in rows:
        if row[0] == "G":
            unit = {"mm": " (mm)", "deg": " (°)", "1": ""}[row[3]]
            lines.extend(["// " + row[1] + unit, f"{PARAMETERS[row[1]]} = {row[2]};"])
    lines.extend([MODULES, "", "// 硬点构造方程［X, Y, Z］"])
    for row in rows:
        if row[0] == "P":
            xyz = ",\n    ".join(expression(value) for value in row[5:8])
            lines.append(f"{row[1]} = [\n    {xyz}\n];")
    lines.extend(["", "// 悬架杆件及四轮包络"])
    for row in rows:
        if row[0] == "R":
            lines.append(f'rod({row[1]}, {row[2]}, {row[3]}, "{COLOURS[row[4]]}"); // {row[5]}')
        elif row[0] == "W":
            rim = "front_rim_diameter" if row[1][1] == "F" else "rear_rim_diameter"
            lines.append(f"tyre({row[1]}, {row[2]}, {expression(row[6])}, {rim}, "
                         f"{expression(row[7])}); // {row[5]}")
    output_file.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=folder / "几何输入.tsv")
    parser.add_argument("--output", type=Path, default=folder / "207底盘_静态几何.scad")
    args = parser.parse_args()
    export(args.input, args.output)
