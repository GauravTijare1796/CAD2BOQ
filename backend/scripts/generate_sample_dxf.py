import os
import ezdxf
from app.config import settings

def generate():
    os.makedirs(settings.SAMPLE_DXF_DIR, exist_ok=True)
    filepath = os.path.join(settings.SAMPLE_DXF_DIR, "sample_floor_plan.dxf")
    
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4  # mm
    
    doc.layers.new("WALL", dxfattribs={"color": 1})
    doc.layers.new("DOOR", dxfattribs={"color": 2})
    doc.layers.new("WINDOW", dxfattribs={"color": 3})
    doc.layers.new("ROOM", dxfattribs={"color": 4})
    doc.layers.new("DIMENSIONS", dxfattribs={"color": 5})
    
    msp = doc.modelspace()
    
    # Walls (in mm)
    walls = [
        # Outer walls
        ((0, 0), (9000, 0)),
        ((9000, 0), (9000, 4000)),
        ((9000, 4000), (0, 4000)),
        ((0, 4000), (0, 0)),
        # Inner partition
        ((5000, 0), (5000, 4000)),
    ]
    for start, end in walls:
        msp.add_line(start, end, dxfattribs={"layer": "WALL"})
        
    # Rooms
    living_room = [(0, 0), (5000, 0), (5000, 4000), (0, 4000)]
    bedroom = [(5000, 0), (9000, 0), (9000, 4000), (5000, 4000)]
    
    msp.add_lwpolyline(living_room, close=True, dxfattribs={"layer": "ROOM"})
    msp.add_lwpolyline(bedroom, close=True, dxfattribs={"layer": "ROOM"})
    
    # Doors
    msp.add_line((4500, 0), (5500, 0), dxfattribs={"layer": "DOOR"})
    msp.add_line((7000, 0), (8000, 0), dxfattribs={"layer": "DOOR"})
    
    # Windows
    msp.add_line((0, 1000), (0, 2000), dxfattribs={"layer": "WINDOW"})
    msp.add_line((9000, 1000), (9000, 2000), dxfattribs={"layer": "WINDOW"})
    
    # Dimensions
    msp.add_text("5000", dxfattribs={"layer": "DIMENSIONS", "insert": (2500, -500), "height": 200})
    msp.add_text("4000", dxfattribs={"layer": "DIMENSIONS", "insert": (7000, -500), "height": 200})
    
    doc.saveas(filepath)

if __name__ == "__main__":
    generate()
