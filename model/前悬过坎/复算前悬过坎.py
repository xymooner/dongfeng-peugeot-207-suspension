"""生成过坎交互页、SolidWorks 正视图和逐时刻数据。Python 3.8+，仅用标准库。"""

import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cad_view import write_cad_view
from dynamics import DEFAULTS, GRAVITY, simulate
from geometry import ANGLES, interpolate, load_geometry


HERE = Path(__file__).resolve().parent
HTML = "207_front_bump.html"
DXF = "207_front_bump.dxf"
CSV = "207_front_bump.csv"
TIME_FIELDS = ("time", "road", "body", "wheel", "travel", "accel", "load")
HEADINGS = (
    "设置", "时间_s", "路面位移_mm", "车身对地位移_mm", "轮心对地位移_mm",
    "轮心相对车身行程_mm", "车身加速度_m_s2", "单轮法向力_N", "单轮法向力_百分比静载",
    "左前车身外倾_deg", "左前单轮前束_deg", "右前车身外倾_deg", "右前单轮前束_deg",
)


def comparison_settings(base):
    return (
        ("基准", base),
        ("只加硬弹簧", dict(base, rate=base["rate"] * 5 / 3)),
        ("只加大阻尼", dict(base, damping=base["damping"] * 1.5)),
    )


def make_outputs(destination, base):
    geometry = load_geometry()
    page = (HERE / "viewer_template.html").read_text(encoding="utf-8")
    for marker, obj in (("__GEOMETRY_JSON__", geometry), ("__DEFAULTS_JSON__", base)):
        if page.count(marker) != 1:
            raise ValueError(f"交互页模板缺少唯一标记 {marker}")
        page = page.replace(marker, json.dumps(obj, allow_nan=False, separators=(",", ":")))
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as scratch:
        work = Path(scratch)
        (work / HTML).write_text(page, encoding="utf-8")
        with (work / CSV).open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(HEADINGS)
            static_load = (base["sprung"] + base["unsprung"]) * GRAVITY
            for index, (name, settings) in enumerate(comparison_settings(base)):
                samples = simulate(settings)
                if index == 0:
                    write_cad_view(work / DXF, samples, geometry)
                for sample in samples:
                    angles = interpolate(geometry, sample["travel"])
                    # 几何曲线以外的角度留空，动力学计算仍然有效。
                    writer.writerow([name, *(f"{sample[key]:.7f}" for key in TIME_FIELDS),
                                     f"{100 * sample['load'] / static_load:.7f}",
                                     *("" if angles[key] is None else f"{angles[key]:.8f}" for key in ANGLES)])
        for item in (HTML, DXF, CSV):
            (work / item).replace(destination / item)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "结果", help="目标文件夹，默认写入本专题的“结果”")
    options = (
        ("height", "凸起峰高，mm", 0, 50), ("duration", "越过凸起用时，s", 0.02, 0.5),
        ("rate", "基准轮心刚度，N/mm", 5, 120), ("damping", "基准轮心阻尼，N·s/m", 100, 6000),
    )
    for key, label, low, high in options:
        parser.add_argument("--" + key, type=float, default=DEFAULTS[key], help=f"{label}，范围 {low} 至 {high}")
    args = parser.parse_args()
    base = DEFAULTS.copy()
    for key, _, low, high in options:
        value = getattr(args, key)
        if not low <= value <= high:
            parser.error(f"--{key} 的有效范围是 {low} 至 {high}")
        base[key] = value
    make_outputs(args.output, base)
    print(args.output.resolve())


if __name__ == "__main__":
    main()
