"""读取同目录“高度扫描.csv”和“代表曲线.csv”绘制前轴总前束敏感性图。需要 Pillow。"""

import csv
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


BASE = Path(__file__).resolve().parent
PAPER, INK, MUTED = "#F5F7F3", "#17383C", "#4C666C"
GRID, ZERO = "#E1E9E5", "#A8BBB6"
CURRENT, OPT, ROUND = "#57707C", "#08776F", "#AE5126"


def read_rows(name):
    with (BASE / name).open(encoding="utf-8-sig", newline="") as stream:
        return [{key: (value if key == "case" else float(value)) for key, value in row.items()}
                for row in csv.DictReader(stream)]


@lru_cache(maxsize=None)
def font(size, bold):
    names = ("msyhbd.ttc", "NotoSansCJK-Bold.ttc", "PingFang.ttc") if bold else (
        "msyh.ttc", "NotoSansCJK-Regular.ttc", "PingFang.ttc")
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise OSError("绘图需要微软雅黑或思源黑体 CJK 字体")


def fmt(value, digits):
    if abs(value) < 0.5 * 10 ** -digits:
        value = 0
    return f"{value:.{digits}f}".replace("-", "−")


def axis_step(value):
    exponent = 10 ** math.floor(math.log10(max(value, 1e-8)))
    return next(x * exponent for x in (1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10)
                if x * exponent >= value - exponent * 1e-10)


def render():
    scan = read_rows("高度扫描.csv")
    records = read_rows("代表曲线.csv")
    curves = {}
    offsets = {}
    for row in records:
        case = row["case"]
        curves.setdefault(case, []).append((row["travel_mm"], row["delta_total_toe_deg"]))
        offsets[case] = row["offset_mm"]
    for values in curves.values():
        values.sort()
    for case in ("current", "optimum", "rounded"):
        if curves[case][0][0] != -25 or curves[case][-1][0] != 25:
            raise ValueError(f"{case} 缺少完整的 ±25 mm 行程")
    best, rounded = offsets["optimum"], offsets["rounded"]
    metrics = {key: max(abs(y) for _,y in vals) for key, vals in curves.items()}
    current_height = min(scan, key=lambda row: abs(row["offset_mm"]))
    hub_offset = current_height["above_hub_mm"] - current_height["offset_mm"]

    image = Image.new("RGB", (1620, 930), PAPER)
    draw = ImageDraw.Draw(image)

    def label(x, y, string, size=20, color=INK, bold=False, anchor="lm"):
        draw.text((x, y), string, font=font(size, bold), fill=color, anchor=anchor)

    def axes(bounds, x_range, y_range, x_ticks, y_ticks, decimals, show_x=True):
        l, top, r, bottom = bounds
        xmin, xmax = x_range
        ymin, ymax = y_range
        def xy(x, y):
            return l+(x-xmin)/(xmax-xmin)*(r-l), bottom-(y-ymin)/(ymax-ymin)*(bottom-top)
        for y in y_ticks:
            yy = xy(xmin, y)[1]
            draw.line((l, yy, r, yy), fill=ZERO if abs(y)<1e-8 else GRID, width=2)
            label(l-12, yy, fmt(y,decimals), 17, MUTED, anchor="rm")
        for x in x_ticks:
            xx = xy(x,ymin)[0]
            draw.line((xx, top, xx, bottom), fill=GRID, width=1)
            if show_x:
                label(xx,bottom+10,fmt(x,0),17,MUTED,anchor="ma")
        return xy

    def line(values, convert, color, width=4):
        draw.line([convert(x,y) for x,y in values], fill=color, width=width, joint="curve")

    def key(x, y, color, caption):
        draw.line((x,y,x+38,y),fill=color,width=5)
        label(x+48,y,caption,18)

    def marker(x, y, color, diamond, radius):
        if diamond:
            points=[(x,y-radius),(x+radius,y),(x,y+radius),(x-radius,y),(x,y-radius)]
            draw.line(points,fill=color,width=3)
        else:
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=color)

    label(54,43,"东风标致 207   /   前悬架",21,OPT,True)
    label(52,102,"拉杆内球头高度与前束变化",48,INK,True)
    direction = "降低" if best < 0 else "升高"
    label(55,165,
          f"两侧内球头同步{direction} {abs(best):.2f} mm 时，前轮上下各跳 25 mm，"
          f"前轴总前束偏离静态的最大值由 {metrics['current']:.3f}° 降至 {metrics['optimum']:.4f}°。",24)
    for x in (52,829):
        draw.rounded_rectangle((x,212,x+739,813),radius=14,fill="white",outline="#CCDAD5",width=2)

    label(81,256,"前束随轮跳的变化",29,bold=True)
    key(84,307,CURRENT,"优化前高度")
    key(267,307,OPT,"模型最优高度")
    label(84,352,"相对静态的前轴总前束变化（°）",18,MUTED)
    s = axis_step(max(metrics['current'], metrics['optimum']) / 2)
    x_ticks = (-25,-15,0,15,25)
    xy=axes((163,391,754,535),(-25,25),(-2*s,2*s),x_ticks,[i*s for i in range(-2,3)],2,False)
    line(curves["current"],xy,CURRENT)
    line(curves["optimum"],xy,OPT)
    label(84,576,"最优高度曲线放大",18,OPT,True)
    label(275,576,"同一角度差（°）",17,MUTED)
    s = axis_step(metrics["optimum"])
    xy=axes((163,608,754,718),(-25,25),(-s,s),x_ticks,(-s,0,s),3)
    line(curves["optimum"],xy,OPT)
    label(458,780,"轮心位移（mm）  负为下垂，正为压缩",18,anchor="mm")

    label(858,256,"最佳高度附近",29,bold=True)
    label(858,307,"在完整轮跳行程内，偏离静态的最大绝对值（°）",18,MUTED)
    xmin,xmax = int(math.floor(best))-3, int(math.ceil(best))+3
    # 用扫描数据自身覆盖的采样点，不外推坐标范围。
    scan_points = {r["offset_mm"]:r["max_abs_deg"] for r in scan
                   if xmin <= r["offset_mm"] <= xmax}
    for case,off in offsets.items():
        if xmin <= off <= xmax:
            scan_points.setdefault(off,metrics[case])
    local=sorted(scan_points.items())
    start,end=local[0][0],local[-1][0]
    ymin=0
    ymax=axis_step(max(y for _,y in local)/4)*4
    if end <= start or ymax <= 0:
        raise ValueError("最佳高度附近缺少可绘制的扫描数据")
    ticks=[x for x in range(math.ceil(start),math.floor(end)+1)]
    xy=axes((941,374,1526,625),(start,end),(ymin,ymax),ticks,[i*ymax/4 for i in range(5)],2)
    line(local,xy,"#538785")
    marker(*xy(rounded,metrics["rounded"]),ROUND,True,11)
    marker(*xy(best,metrics["optimum"]),OPT,False,5)
    label(1233,689,"相对优化前基准的高度变化（mm）",18,anchor="mm")
    for y,case,color,diamond in [(735,"optimum",OPT,False),(776,"rounded",ROUND,True)]:
        desc = "连续最优" if case == "optimum" else "整毫米取值"
        marker(887,y,color,diamond,8)
        label(912,y,desc,20,color,True)
        label(1060,y,f"{fmt(offsets[case],2 if case=='optimum' else 0)} mm",20)
        label(1234,y,f"最大偏差  {metrics[case]:.4f}°",20)

    label(54,860,f"模型条件    塔顶上支点比静态轮心高 415 mm，两侧同步轮跳，静态定位固定。优化前内球头比轮心高 {hub_offset:g} mm。",20)
    label(54,901,"前轴总前束是左右单轮前束之和。前束变化为正表示两轮前端更靠近，为负表示更张开。",18,MUTED)
    image.save(BASE / "内球头高度优化.png",optimize=True)


if __name__ == "__main__":
    render()
