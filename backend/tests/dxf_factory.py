"""Builds small DXF drawings with hand-calculated expected quantities.

The reference plan is 9 m x 4 m with one partition (independent of the app's code):
  walls: 9 + 4 + 9 + 4 + 4 = 30 m  -> volume 30 * 3.0 * 0.23 = 20.7 m3 (default height/thickness)
  rooms: 5 x 4 + 4 x 4 = 36 m2
  doors: 2, windows: 2
"""
import io
import ezdxf

EXPECTED_WALL_LENGTH_M = 30.0
EXPECTED_WALL_VOLUME_M3 = 30.0 * 3.0 * 0.23   # 20.7
EXPECTED_ROOM_AREA_M2 = 36.0

INSUNITS = {"mm": 4, "cm": 5, "m": 6, "unitless": 0, "ft": 2}


def _to_bytes(doc) -> bytes:
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


def build_plan(units="mm", room_layer=True, door_style="line", walls=True) -> bytes:
    """units: 'mm' | 'm' | 'unitless'. Coordinates are in the declared unit
    ('unitless' drawings are drawn in metres but carry no unit header)."""
    s = {"mm": 1000.0, "cm": 100.0, "ft": 1 / 0.3048}.get(units, 1.0)
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = INSUNITS[units]
    for name in ("WALL", "DOOR", "WINDOW", "ROOM"):
        doc.layers.add(name)
    msp = doc.modelspace()

    if walls:
        for (x1, y1, x2, y2) in [(0, 0, 9, 0), (9, 0, 9, 4), (9, 4, 0, 4), (0, 4, 0, 0), (5, 0, 5, 4)]:
            msp.add_line((x1 * s, y1 * s), (x2 * s, y2 * s), dxfattribs={"layer": "WALL"})

    if room_layer:
        msp.add_lwpolyline([(0, 0), (5 * s, 0), (5 * s, 4 * s), (0, 4 * s)], close=True, dxfattribs={"layer": "ROOM"})
        msp.add_lwpolyline([(5 * s, 0), (9 * s, 0), (9 * s, 4 * s), (5 * s, 4 * s)], close=True, dxfattribs={"layer": "ROOM"})

    door_positions = [(1.0, 0.0), (5.0, 1.5)]
    if door_style == "insert":
        blk = doc.blocks.new("DOOR_BLK")
        blk.add_line((0, 0), (0.9 * s, 0))
        for (x, y) in door_positions:
            msp.add_blockref("DOOR_BLK", (x * s, y * s), dxfattribs={"layer": "DOOR"})
    else:
        for (x, y) in door_positions:
            msp.add_line((x * s, y * s), ((x + 0.9) * s, y * s), dxfattribs={"layer": "DOOR"})
            if door_style == "line_arc":   # one physical door drawn as leaf + swing arc
                msp.add_arc(((x) * s, y * s), 0.9 * s, 0, 90, dxfattribs={"layer": "DOOR"})

    for (x, y) in [(2.0, 4.0), (7.0, 4.0)]:
        msp.add_line((x * s, y * s), ((x + 1.2) * s, y * s), dxfattribs={"layer": "WINDOW"})
    return _to_bytes(doc)


def build_empty() -> bytes:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = INSUNITS["m"]
    return _to_bytes(doc)


CORRUPT_DXF = b"0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n0\nLINE\n"
