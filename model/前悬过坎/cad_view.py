"""Export three front-left wheel poses as a 1:1 ASCII DXF for a 2D CAD sketch."""

import csv
import math
from pathlib import Path

from geometry import interpolate


LAYERS = {
    "0": 7, "DATUM": 8, "ANNOTATION": 7,
    "STATIC": 7, "COMPRESSION": 3, "REBOUND": 5,
}


def wheel_dimensions():
    folder = Path(__file__).resolve().parent
    table = folder.parent / "几何输入.tsv"
    if not table.is_file():
        table = folder / "几何输入.tsv"
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream, delimiter="\t"))
    params = {row[1]: float(row[2]) for row in rows if row[0] == "G"}
    center = next(row for row in rows if row[:2] == ["P", "LF_C"])
    width = params["前胎宽"]
    diameter = params["前轮圈直径"] + 2 * width * params["前胎扁平比"]
    return width, diameter, float(center[4])


def write_cad_view(output_path, samples, geometry_rows):
    """Place each pose on a separate panel with a common, body-fixed Z datum.

    One CAD unit equals one mm. Panel spacing is purely for display. Camber is
    absolute relative to the body. The lateral and longitudinal shifts and toe
    are deliberately omitted in this frontal, nominal tire envelope.
    """
    if not samples:
        raise ValueError("Cannot draw wheel poses without motion samples")
    width, diameter, static_z = wheel_dimensions()
    min_travel = geometry_rows[0]["travel"]
    max_travel = geometry_rows[-1]["travel"]
    dxf = []

    def tags(*values):
        for value in values:
            dxf.append(f"{value:.6f}" if isinstance(value, float) else str(value))

    def line(layer, p, q):
        tags(0, "LINE", 8, layer, 10, p[0], 20, p[1], 30, 0,
             11, q[0], 21, q[1], 31, 0)

    def label(x, z, height, value):
        tags(0, "TEXT", 8, "ANNOTATION", 10, x, 20, z, 30, 0,
             40, height, 1, value)

    tags(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009",
         9, "$LUNITS", 70, 2, 9, "$LUPREC", 70, 3, 0, "ENDSEC")
    tags(0, "SECTION", 2, "TABLES", 0, "TABLE", 2, "LTYPE", 70, 1,
         0, "LTYPE", 2, "CONTINUOUS", 70, 0, 3, "Solid line", 72, 65,
         73, 0, 40, 0, 0, "ENDTAB", 0, "TABLE", 2, "LAYER", 70, len(LAYERS))
    for name, color in LAYERS.items():
        tags(0, "LAYER", 2, name, 70, 0, 62, color, 6, "CONTINUOUS")
    tags(0, "ENDTAB", 0, "ENDSEC", 0, "SECTION", 2, "BLOCKS", 0, "ENDSEC",
         0, "SECTION", 2, "ENTITIES")

    top = static_z + diameter / 2 + max_travel
    bottom = static_z - diameter / 2 + min_travel
    panel_width = max(410, width + 180)
    label(0, top + 100, 19, "PEUGEOT 207   /   FRONT-LEFT WHEEL TRAVEL")
    label(0, top + 71, 11, "Body-fixed front view   |   1 CAD unit = 1 mm   |   +Z up, +Y outboard (right)")
    states = [
        ("STATIC", {"time": 0.0, "travel": 0.0}),
        ("COMPRESSION", max(samples, key=lambda s: s["travel"])),
        ("REBOUND", min(samples, key=lambda s: s["travel"])),
    ]
    for i, (layer, sample) in enumerate(states):
        start = i * panel_width
        cx = start + panel_width / 2
        travel = sample["travel"]
        cz = static_z + travel
        pose = interpolate(geometry_rows, travel)
        label(start, top + 29, 14, layer if i == 0 else "PEAK " + layer)
        line("DATUM", (start, top + 19), (start + panel_width - 20, top + 19))
        line("DATUM", (cx, bottom), (cx, top))
        line("DATUM", (start + 10, static_z), (start + panel_width - 20, static_z))
        label(start, bottom - 29, 11, f"Time {sample['time']:.4f} s   /   travel {travel:+.2f} mm")
        if pose["camber_left"] is None:
            label(start, bottom - 53, 10, "Pose outside geometry table; omitted")
            continue
        camber = math.radians(pose["camber_left"])
        cosine, sine = math.cos(camber), math.sin(camber)

        def to_sheet(across, above):
            return cx + across*cosine + above*sine, cz - across*sine + above*cosine

        hw, radius = width / 2, diameter / 2
        corners = [to_sheet(-hw, -radius), to_sheet(hw, -radius),
                   to_sheet(hw, radius), to_sheet(-hw, radius)]
        for j in range(4):
            line(layer, corners[j], corners[(j + 1) % 4])
        line(layer, to_sheet(0, -radius), to_sheet(0, radius))
        line(layer, to_sheet(-hw, 0), to_sheet(hw, 0))
        tags(0, "CIRCLE", 8, layer, 10, cx, 20, cz, 30, 0, 40, 4)
        label(start, bottom - 53, 11, f"Hub Z {cz:.2f} mm   /   camber {pose['camber_left']:+.3f} deg")

    line("DATUM", (0, bottom - 76), (3 * panel_width - 20, bottom - 76))
    label(0, bottom - 101, 11,
          f"Nominal tire envelope {width:g} x {diameter:g} mm. Horizontal datum = static hub Z {static_z:g} mm.")
    label(0, bottom - 124, 11, "Panels share vertical datum. Lateral hub shift, toe and tire deflection omitted.")
    label(0, bottom - 147, 11, f"Camber interpolated over {min_travel:+g} to {max_travel:+g} mm. Positive travel = compression.")
    tags(0, "ENDSEC", 0, "EOF")
    with Path(output_path).open("w", encoding="ascii", newline="") as stream:
        stream.write("\r\n".join(dxf) + "\r\n")
