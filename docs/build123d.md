# Build123d

Build123d is a Python-based, parametric boundary representation (BREP) modeling framework for 2D and 3D CAD. Built on the Open Cascade geometric kernel, it provides a clean, fully Pythonic interface for creating precise models suitable for 3D printing, CNC machining, laser cutting, and other manufacturing processes. The library is designed for modern, maintainable CAD-as-code with explicit geometry classes, minimal internal state, and deep Python integration.

The framework offers operator-driven modeling with algebraic composition, context-managed builders for fluent API design, and standards-compliant code with rich type hints. It supports complex geometric operations like extrusion, revolving, lofting, filleting, and boolean operations, along with comprehensive import/export capabilities for popular CAD formats including STEP, STL, DXF, SVG, and glTF. Build123d emphasizes extensibility through subclassing and functional composition while maintaining full access to OpenCascade's powerful geometry engine underneath.

## BuildPart - 3D Part Construction

Create 3D parts using context managers with automatic combination modes.

```python
from build123d import *

# Create a simple box with filleted edges
with BuildPart() as part:
    Box(50, 50, 50)
    fillet(part.edges(), radius=5)

# Export to STEP format
export_step(part.part, "box.step")

# Access properties
print(f"Volume: {part.part.volume}")
print(f"Surface area: {part.part.area}")
```

## Box - Rectangular Solid Primitive

Create a box solid with specified dimensions and alignment.

```python
from build123d import *

# Create centered box
with BuildPart() as centered_box:
    Box(30, 20, 10, align=(Align.CENTER, Align.CENTER, Align.CENTER))

# Create box aligned to minimum corner
with BuildPart() as corner_box:
    Box(30, 20, 10, align=(Align.MIN, Align.MIN, Align.MIN))

# Create rotated box
with BuildPart() as rotated_box:
    Box(30, 20, 10, rotation=(45, 0, 0))

print(f"Box volume: {centered_box.part.volume}")
```

## Cylinder - Cylindrical Solid Primitive

Create a cylinder with specified radius and height.

```python
from build123d import *

# Create basic cylinder
with BuildPart() as cyl:
    Cylinder(radius=25, height=50)

# Create cylinder with Mode.SUBTRACT for holes
with BuildPart() as part_with_hole:
    Box(100, 100, 50)
    with Locations((0, 0, 25)):
        Cylinder(radius=10, height=50, mode=Mode.SUBTRACT)

print(f"Remaining volume: {part_with_hole.part.volume}")
```

## Sphere - Spherical Solid Primitive

Create a sphere with specified radius.

```python
from build123d import *

# Create sphere
with BuildPart() as sphere_part:
    Sphere(radius=30)

# Create hemisphere by sectioning
with BuildPart() as hemisphere:
    Sphere(radius=30)
    Box(100, 100, 50, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

print(f"Sphere volume: {sphere_part.part.volume}")
print(f"Hemisphere volume: {hemisphere.part.volume}")
```

## BuildSketch - 2D Sketch Creation

Create 2D sketches on workplanes for extrusion or other operations.

```python
from build123d import *

# Create a sketch with a circle and rectangle
with BuildSketch() as sketch:
    Circle(radius=20)
    with Locations((30, 0)):
        Rectangle(20, 40, mode=Mode.ADD)

# Use sketch in a part
with BuildPart() as part:
    with BuildSketch() as profile:
        Circle(radius=15)
        Rectangle(10, 30, mode=Mode.SUBTRACT)
    extrude(amount=25)

print(f"Sketch area: {sketch.sketch.area}")
```

## Circle - 2D Circle Sketch Object

Create a circular face in a sketch context.

```python
from build123d import *

# Create circle
with BuildSketch() as circle_sketch:
    Circle(radius=25)

# Create concentric circles
with BuildSketch() as concentric:
    Circle(radius=30)
    Circle(radius=20, mode=Mode.SUBTRACT)

# Use in extrusion
with BuildPart() as cylinder_from_sketch:
    with BuildSketch() as base:
        Circle(radius=15)
    extrude(amount=40)

print(f"Circle area: {circle_sketch.sketch.area}")
```

## Rectangle - 2D Rectangle Sketch Object

Create a rectangular face with specified width and height.

```python
from build123d import *

# Create centered rectangle
with BuildSketch() as rect:
    Rectangle(50, 30, align=(Align.CENTER, Align.CENTER))

# Create rectangle at minimum corner
with BuildSketch() as rect_corner:
    Rectangle(50, 30, align=(Align.MIN, Align.MIN))

# Create rotated rectangle
with BuildSketch() as rect_rotated:
    Rectangle(50, 30, rotation=45)

print(f"Rectangle area: {rect.sketch.area}")
```

## Polygon - 2D Polygon Sketch Object

Create a polygon from a radius and number of sides.

```python
from build123d import *

# Create hexagon
with BuildSketch() as hex_sketch:
    RegularPolygon(radius=20, side_count=6)

# Create octagon and extrude
with BuildPart() as octagonal_prism:
    with BuildSketch() as base:
        RegularPolygon(radius=25, side_count=8)
    extrude(amount=50)

print(f"Hexagon area: {hex_sketch.sketch.area}")
```

## extrude - Extrude Operation

Extrude a sketch or face to create a 3D solid.

```python
from build123d import *

# Basic extrusion
with BuildPart() as simple_extrude:
    with BuildSketch() as profile:
        Circle(radius=20)
    extrude(amount=50)

# Extrusion with taper
with BuildPart() as tapered:
    with BuildSketch() as base:
        Rectangle(40, 40)
    extrude(amount=60, taper=10)

# Bidirectional extrusion
with BuildPart() as both_directions:
    with BuildSketch() as center:
        Circle(radius=15)
    extrude(amount=30, both=True)

print(f"Extruded volume: {simple_extrude.part.volume}")
```

## fillet - Fillet Edges

Add rounded fillets to edges with specified radius.

```python
from build123d import *

# Fillet all edges of a box
with BuildPart() as filleted_box:
    Box(50, 50, 50)
    fillet(filleted_box.edges(), radius=5)

# Fillet specific edges
with BuildPart() as selective_fillet:
    Box(60, 40, 30)
    top_edges = selective_fillet.edges().filter_by(Axis.Z)
    fillet(top_edges, radius=8)

print(f"Filleted volume: {filleted_box.part.volume}")
```

## chamfer - Chamfer Edges

Add beveled chamfers to edges with specified length.

```python
from build123d import *

# Chamfer all edges
with BuildPart() as chamfered_box:
    Box(50, 50, 50)
    chamfer(chamfered_box.edges(), length=3)

# Chamfer top edges only
with BuildPart() as selective_chamfer:
    Cylinder(radius=25, height=50)
    top_edges = selective_chamfer.edges().filter_by(Axis.Z)
    chamfer(top_edges, length=2)

print(f"Chamfered volume: {chamfered_box.part.volume}")
```

## revolve - Revolve Operation

Revolve a sketch around an axis to create a solid of revolution.

```python
from build123d import *

# Create a vase by revolving a profile
with BuildPart() as vase:
    with BuildSketch(Plane.XZ) as profile:
        with BuildLine() as outline:
            l1 = Line((20, 0), (20, 10))
            l2 = Line(l1 @ 1, (30, 30))
            l3 = Line(l2 @ 1, (25, 50))
            l4 = Line(l3 @ 1, (25, 0))
            l5 = Line(l4 @ 1, l1 @ 0)
        make_face()
    revolve(axis=Axis.Z)

# Partial revolution (270 degrees)
with BuildPart() as partial_revolve:
    with BuildSketch(Plane.XZ) as semi_circle:
        Circle(radius=15)
    revolve(axis=Axis.Z, revolution_arc=270)

print(f"Vase volume: {vase.part.volume}")
```

## loft - Loft Between Profiles

Create a solid by lofting between multiple cross-sectional profiles.

```python
from build123d import *

# Loft between circle and square
with BuildPart() as lofted_shape:
    with BuildSketch() as bottom:
        Circle(radius=30)
    with BuildSketch(Plane.XY.offset(50)) as top:
        Rectangle(40, 40)
    loft()

# Loft with intermediate profiles
with BuildPart() as complex_loft:
    with BuildSketch(Plane.XY.offset(0)) as base:
        Circle(radius=25)
    with BuildSketch(Plane.XY.offset(25)) as middle:
        RegularPolygon(radius=30, side_count=6)
    with BuildSketch(Plane.XY.offset(50)) as top:
        Rectangle(20, 20)
    loft()

print(f"Lofted volume: {lofted_shape.part.volume}")
```

## sweep - Sweep Along Path

Sweep a profile along a path to create a solid.

```python
from build123d import *

# Sweep circle along helix
with BuildPart() as swept_helix:
    with BuildLine() as path:
        Helix(pitch=10, height=50, radius=20)
    with BuildSketch(Plane.XZ) as profile:
        Circle(radius=3)
    sweep()

# Sweep along polyline
with BuildPart() as swept_path:
    with BuildLine() as guide:
        Polyline((0, 0, 0), (50, 0, 0), (50, 50, 0), (50, 50, 50))
    with BuildSketch(Plane.XZ) as section:
        Rectangle(5, 5)
    sweep()

print(f"Swept volume: {swept_helix.part.volume}")
```

## mirror - Mirror Operation

Mirror geometry across a plane.

```python
from build123d import *

# Mirror part across YZ plane
with BuildPart() as mirrored_part:
    Box(30, 20, 10, align=(Align.MIN, Align.CENTER, Align.CENTER))
    mirror(mirrored_part.part, about=Plane.YZ)

# Mirror sketch elements
with BuildSketch() as mirrored_sketch:
    with BuildLine() as half_shape:
        l1 = Line((0, 0), (20, 0))
        l2 = Line(l1 @ 1, (20, 30))
        l3 = Line(l2 @ 1, (0, 40))
    mirror(half_shape.edges(), about=Plane.YZ)
    make_face()

print(f"Mirrored part volume: {mirrored_part.part.volume}")
```

## offset - Offset Faces or Edges

Offset faces outward or edges to create new geometry.

```python
from build123d import *

# Offset faces to create a shell
with BuildPart() as offset_shell:
    Box(50, 50, 50)
    offset(amount=-5)

# Offset sketch
with BuildSketch() as offset_sketch:
    Rectangle(40, 30)
    offset(amount=5, mode=Mode.REPLACE)

print(f"Shell thickness: 5mm")
```

## split - Split Operation

Split a part with a plane or face.

```python
from build123d import *

# Split box and keep upper half
with BuildPart() as split_part:
    Box(50, 50, 50)
    split(bisect_by=Plane.XY.offset(10), keep=Keep.TOP)

# Split with custom plane
with BuildPart() as angled_split:
    Sphere(radius=30)
    split(bisect_by=Plane.XZ.rotated((0, 30, 0)), keep=Keep.TOP)

print(f"Split part volume: {split_part.part.volume}")
```

## Hole - Create Holes

Create simple, counterbore, or countersink holes.

```python
from build123d import *

# Simple through hole
with BuildPart() as simple_hole:
    Box(50, 50, 20)
    with Locations((0, 0, 10)):
        Hole(radius=5)

# Counterbore hole
with BuildPart() as cbore_hole:
    Box(60, 60, 25)
    with Locations((0, 0, 25)):
        CounterBoreHole(radius=4, counter_bore_radius=8, counter_bore_depth=5, depth=25)

# Countersink hole
with BuildPart() as csink_hole:
    Cylinder(radius=30, height=20)
    with Locations((0, 0, 20)):
        CounterSinkHole(radius=3, counter_sink_radius=6, depth=20)

print(f"Part with hole volume: {simple_hole.part.volume}")
```

## Locations - Position Multiple Objects

Place multiple objects at specified locations.

```python
from build123d import *

# Array of holes
with BuildPart() as hole_pattern:
    Box(100, 100, 10)
    with Locations((20, 20), (-20, 20), (20, -20), (-20, -20)):
        Hole(radius=5, depth=10)

# Polar array
with BuildPart() as polar_array:
    Cylinder(radius=50, height=10)
    with PolarLocations(radius=35, count=8):
        Hole(radius=4, depth=10)

print(f"Number of holes: 4 (cartesian), 8 (polar)")
```

## GridLocations - Rectangular Grid Pattern

Create a grid of locations for array patterns.

```python
from build123d import *

# Grid of cylinders
with BuildPart() as grid_pattern:
    Box(100, 80, 5)
    with GridLocations(x_spacing=20, y_spacing=20, x_count=4, y_count=3):
        Cylinder(radius=3, height=5, mode=Mode.SUBTRACT)

# Grid with offset origin
with BuildPart() as offset_grid:
    Box(120, 100, 8)
    with GridLocations(x_spacing=25, y_spacing=25, x_count=3, y_count=2):
        Hole(radius=4, depth=8)

print(f"Grid holes: 12 (4x3)")
```

## PolarLocations - Circular Pattern

Create locations arranged in a circular pattern.

```python
from build123d import *

# Bolt circle pattern
with BuildPart() as bolt_circle:
    Cylinder(radius=60, height=15)
    with PolarLocations(radius=45, count=6):
        Hole(radius=5, depth=15)

# Partial circular pattern
with BuildPart() as partial_circle:
    Box(100, 100, 10)
    with PolarLocations(radius=40, count=5, start_angle=0, angular_range=180):
        Cylinder(radius=4, height=10, mode=Mode.SUBTRACT)

print(f"Bolt circle: 6 holes at 45mm radius")
```

## export_step - Export STEP Files

Export parts to STEP format for CAD interoperability.

```python
from build123d import *

# Create and export a part
with BuildPart() as assembly:
    Box(50, 50, 50)
    fillet(assembly.edges(), radius=5)

# Export to STEP (AP203 or AP214 protocol)
export_step(assembly.part, "output.step")

# Export with specific units
export_step(assembly.part, "output_inches.step", unit=Unit.IN)

print("STEP file exported successfully")
```

## export_stl - Export STL Files

Export parts to STL format for 3D printing.

```python
from build123d import *

# Create part for 3D printing
with BuildPart() as print_part:
    with BuildSketch() as base:
        Circle(radius=25)
    extrude(amount=50)
    fillet(print_part.edges().filter_by(Axis.Z), radius=3)

# Export binary STL
export_stl(print_part.part, "model.stl", tolerance=0.01, angular_tolerance=0.1)

# Lower tolerance for finer mesh
export_stl(print_part.part, "model_fine.stl", tolerance=0.001)

print("STL file ready for 3D printing")
```

## import_step - Import STEP Files

Import STEP files into build123d objects.

```python
from build123d import *

# Import a STEP file
imported_part = import_step("input.step")

# Use imported geometry in new design
with BuildPart() as modified:
    add(imported_part)
    # Add features to imported part
    with Locations((0, 0, imported_part.bounding_box().max.Z)):
        Cylinder(radius=10, height=20)

print(f"Imported part volume: {imported_part.volume}")
```

## import_stl - Import STL Files

Import STL mesh files as solid objects.

```python
from build123d import *

# Import STL mesh
stl_solid = import_stl("mesh.stl")

# Combine with parametric geometry
with BuildPart() as hybrid:
    add(stl_solid)
    Box(50, 50, 10, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.ADD)

print(f"STL imported as solid, volume: {stl_solid.volume}")
```

## Text - 2D Text Sketch Object

Create text as a 2D face for engraving or embossing.

```python
from build123d import *

# Create text sketch
with BuildSketch() as text_sketch:
    Text("Build123d", font_size=12, font="Arial")

# Extrude text for 3D lettering
with BuildPart() as embossed_text:
    Box(100, 30, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildSketch(Plane.XY.offset(5)) as label:
        Text("LABEL", font_size=8, align=(Align.CENTER, Align.CENTER))
    extrude(amount=2)

print(f"Text area: {text_sketch.sketch.area}")
```

## BuildLine - 1D Curve Construction

Create 1D curves and paths for sweeping or edge operations.

```python
from build123d import *

# Create a complex path
with BuildLine() as path:
    l1 = Line((0, 0), (50, 0))
    l2 = TangentArc(l1 @ 1, (75, 25), tangent=l1 % 1)
    l3 = Line(l2 @ 1, (100, 50))

# Use path for sweep
with BuildPart() as swept:
    with BuildLine() as guide:
        Helix(pitch=5, height=30, radius=15)
    with BuildSketch(Plane.XZ) as profile:
        Circle(radius=2)
    sweep()

print(f"Path length: {path.line.length}")
```

## Line - Straight Line Segment

Create a straight line between two points.

```python
from build123d import *

# Create lines
with BuildLine() as lines:
    l1 = Line((0, 0), (30, 0))
    l2 = Line(l1 @ 1, (30, 40))
    l3 = Line(l2 @ 1, (0, 40))
    l4 = Line(l3 @ 1, l1 @ 0)

# Use lines to create face
with BuildSketch() as rectangle_from_lines:
    with BuildLine() as outline:
        Line((0, 0), (50, 0))
        Line((50, 0), (50, 30))
        Line((50, 30), (0, 30))
        Line((0, 30), (0, 0))
    make_face()

print(f"Rectangle area: {rectangle_from_lines.sketch.area}")
```

## make_face - Create Face from Edges

Convert a closed set of edges or wires into a face.

```python
from build123d import *

# Create face from line loop
with BuildSketch() as custom_face:
    with BuildLine() as boundary:
        l1 = Line((0, 0), (40, 0))
        l2 = TangentArc(l1 @ 1, (60, 20), tangent=l1 % 1)
        l3 = Line(l2 @ 1, (40, 40))
        l4 = Line(l3 @ 1, (0, 40))
        l5 = Line(l4 @ 1, l1 @ 0)
    make_face()

# Extrude the custom face
with BuildPart() as extruded_custom:
    add(custom_face.sketch)
    extrude(amount=25)

print(f"Custom face area: {custom_face.sketch.area}")
```

## Build123d Use Cases and Integration

Build123d excels in programmatic CAD workflows where designs need to be parametric, version-controlled, and automated. Common applications include mechanical part design with precise dimensional control, fixture and jig creation for manufacturing, custom enclosures and housings with mounting features, and generative design where algorithms drive geometric creation. The library is particularly powerful for creating families of related parts where parameters can be adjusted programmatically, enabling mass customization and design optimization through Python scripts.

Integration patterns leverage Python's ecosystem for enhanced workflows. Build123d models can be integrated with numpy for mathematical operations on geometry, combined with optimization libraries like scipy for design parameter optimization, and connected to web frameworks for online CAD services. The comprehensive export capabilities (STEP, STL, glTF, DXF, SVG) ensure compatibility with downstream manufacturing tools, FEM analysis software, and rendering engines. Context managers enable clean, readable code while the operator-based algebra mode provides concise syntax for complex assemblies, making build123d adaptable to both script-based batch processing and interactive development environments like Jupyter notebooks.

