"""Core mold generation logic using build123d."""

from pathlib import Path
from typing import List, Tuple
import math

from build123d import (
    BuildPart,
    BuildSketch,
    Plane,
    Text,
    extrude,
    export_stl,
    Rectangle,
    Part,
    Align,
    Location,
    loft,
    Face,
    Compound,
    Shell,
    Wire,
    Vector,
    offset,
)
from .types import Mode


def generate_mold(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    wall_thickness: float,
    draft_angle: float,
    mode: Mode,
    output_path: Path,
) -> List[Path]:
    """
    Generate letter mold(s) based on the specified mode.

    Returns list of generated file paths.
    """
    files_generated: List[Path] = []

    if mode in (Mode.POSITIVE, Mode.BOTH):
        positive_shape = _create_positive_with_draft(
            letter=letter,
            font=font,
            base_width=base_width,
            height=height,
            draft_angle=draft_angle,
        )

        positive_path = (
            output_path
            if mode == Mode.POSITIVE
            else _insert_suffix(output_path, "_positive")
        )
        if not positive_path.suffix:
            positive_path = positive_path.with_suffix(".stl")

        export_stl(positive_shape, str(positive_path))
        files_generated.append(positive_path)

    if mode in (Mode.NEGATIVE, Mode.BOTH):
        negative_shape = _create_negative_shape(
            letter=letter,
            font=font,
            base_width=base_width,
            height=height,
            wall_thickness=wall_thickness,
            draft_angle=draft_angle,
        )

        negative_path = (
            output_path
            if mode == Mode.NEGATIVE
            else _insert_suffix(output_path, "_negative")
        )
        if not negative_path.suffix:
            negative_path = negative_path.with_suffix(".stl")

        export_stl(negative_shape, str(negative_path))
        files_generated.append(negative_path)

    return files_generated


def _create_positive_with_draft(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
) -> Part:
    """Create positive shape with proper wall classification."""
    return _create_text_with_classified_draft(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
    )


def _create_text_with_classified_draft(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
) -> Part:
    """
    Create a text profile using morphological offset classification.

    This approach classifies each boundary segment as either exterior-facing
    (walls should slope outward) or interior-facing (walls should slope inward).

    Algorithm:
    1. For letters with inner holes: use inner wire for interior classification
    2. For letters without holes: create eroded shape via scaling for classification
    3. For each vertex, determine if it's closer to interior or exterior
    4. Construct the top face using the classified offsets
    5. Loft from base to top
    """
    font_path = str(font) if Path(font).exists() else None
    font_name = font if not Path(font).exists() else None

    offset_amount = height * math.tan(math.radians(draft_angle))

    if draft_angle > 0.0:
        print(f"  Draft: {draft_angle}° → offset amount {offset_amount:.3f}mm")

    with BuildSketch(Plane.XY) as base_sketch:
        Text(
            txt=letter,
            font_size=base_width,
            font_path=font_path,
            font=font_name,
            align=(Align.CENTER, Align.CENTER),
        )

    base_face = list(base_sketch.sketch.faces())[0]
    base_wire = base_face.outer_wire()
    inner_wires = list(base_face.inner_wires())

    has_holes = len(inner_wires) > 0

    if has_holes:
        print(
            f"  Using inner wire classification (letter has {len(inner_wires)} hole(s))"
        )
        return _create_with_inner_classification(
            base_face=base_face,
            base_wire=base_wire,
            inner_wires=inner_wires,
            height=height,
            offset_amount=offset_amount,
        )
    else:
        print(f"  Using scale-based classification (letter has no holes)")
        return _create_with_scale_classification(
            base_face=base_face,
            base_wire=base_wire,
            height=height,
            offset_amount=offset_amount,
            base_width=base_width,
        )


def _create_with_inner_classification(
    base_face: Face,
    base_wire: Wire,
    inner_wires: List[Wire],
    height: float,
    offset_amount: float,
) -> Part:
    """Use inner wire for interior wall classification."""
    from build123d import Line, BuildLine

    try:
        expanded_sketch = offset(base_face, amount=offset_amount)
        expanded_face = list(expanded_sketch.faces())[0]
        expanded_wire = expanded_face.outer_wire()
    except Exception as e:
        print(f"  Warning: Expanded shape failed ({e}), using uniform scaling")
        return _create_text_with_uniform_draft_latest(base_face, height, offset_amount)

    base_vertices = list(base_wire.vertices())

    classified_points: List[Vector] = []

    for vertex in base_vertices:
        point = Vector(vertex.X, vertex.Y, vertex.Z)

        is_interior = False
        for inner_wire in inner_wires:
            closest_inner = _find_closest_point_on_wire(point, inner_wire)
            dist = (point - closest_inner).length
            if dist < 1.0:
                is_interior = True
                break

        if is_interior:
            for inner_wire in inner_wires:
                closest_inner = _find_closest_point_on_wire(point, inner_wire)
                classified_points.append(closest_inner)
                break
        else:
            closest_expanded = _find_closest_point_on_wire(point, expanded_wire)
            classified_points.append(closest_expanded)

    if len(classified_points) < 3:
        raise ValueError("Insufficient points to construct top face")

    top_points = [Vector(p.X, p.Y, height) for p in classified_points]

    with BuildLine() as top_line:
        for i in range(len(top_points)):
            start = top_points[i]
            end = top_points[(i + 1) % len(top_points)]
            Line(start, end)

    top_wire_obj = top_line.wire()

    inner_wires_top: List[Wire] = []
    for inner_wire_base in inner_wires:
        inner_vertices = list(inner_wire_base.vertices())
        inner_top_points: List[Vector] = []

        for vertex in inner_vertices:
            point = Vector(vertex.X, vertex.Y, vertex.Z)
            closest_inner = _find_closest_point_on_wire(point, inner_wire_base)
            inner_top_points.append(Vector(closest_inner.X, closest_inner.Y, height))

        with BuildLine() as hole_line:
            for i in range(len(inner_top_points)):
                start = inner_top_points[i]
                end = inner_top_points[(i + 1) % len(inner_top_points)]
                Line(start, end)

        inner_wires_top.append(hole_line.wire())

    top_face = Face(top_wire_obj, inner_wires_top)

    with BuildPart() as part:
        loft((base_face, top_face))

    return part.part


def _create_with_scale_classification(
    base_face: Face,
    base_wire: Wire,
    height: float,
    offset_amount: float,
    base_width: float,
) -> Part:
    """Use scaling for classification when no inner holes exist."""
    from build123d import Line, BuildLine

    contraction_factor = max(0.1, 1.0 - (offset_amount / base_width) * 2)
    expansion_factor = 1.0 + (offset_amount / base_width) * 2

    try:
        expanded_wire = base_wire.scale(expansion_factor)
        eroded_wire = base_wire.scale(contraction_factor)
    except Exception as e:
        print(f"  Warning: Scale classification failed ({e}), using uniform scaling")
        return _create_text_with_uniform_draft_latest(base_face, height, offset_amount)

    base_vertices = list(base_wire.vertices())

    classified_points: List[Vector] = []

    for vertex in base_vertices:
        point = Vector(vertex.X, vertex.Y, vertex.Z)

        closest_eroded = _find_closest_point_on_wire(point, eroded_wire)
        dist_to_eroded = (point - closest_eroded).length

        if dist_to_eroded < offset_amount * 0.5:
            classified_points.append(closest_eroded)
        else:
            closest_expanded = _find_closest_point_on_wire(point, expanded_wire)
            classified_points.append(closest_expanded)

    if len(classified_points) < 3:
        raise ValueError("Insufficient points to construct top face")

    top_points = [Vector(p.X, p.Y, height) for p in classified_points]

    with BuildLine() as top_line:
        for i in range(len(top_points)):
            start = top_points[i]
            end = top_points[(i + 1) % len(top_points)]
            Line(start, end)

    top_wire_obj = top_line.wire()

    top_face = Face(top_wire_obj)

    with BuildPart() as part:
        loft((base_face, top_face))

    return part.part


def _create_text_with_uniform_draft_latest(
    base_face: Face,
    height: float,
    offset_amount: float,
) -> Part:
    """Fallback: Create a text profile using uniform wire scaling."""
    top_outer_wire = base_face.outer_wire().scale(1.0 + offset_amount / 30)
    top_inner_wires = [
        wire.scale(1.0 - offset_amount / 30) for wire in base_face.inner_wires()
    ]
    top_face = Face(top_outer_wire, top_inner_wires).move(Location((0, 0, height)))

    with BuildPart() as part:
        loft((base_face, top_face))

    return part.part


def _construct_classified_top_face(
    base_face: Face,
    outer_wire: Wire,
    inner_wire: Wire,
    height: float,
) -> Face:
    """
    Construct the top face by classifying each vertex and using appropriate offset.

    For each vertex on the base wire:
    - Calculate distance to outer_wire (exterior profile)
    - Calculate distance to inner_wire (interior profile)
    - Use the closer profile's corresponding point

    NOTE: Currently picks dominant classification. If transition zones cause
    artifacts, consider implementing blending for vertices equidistant to both.
    """
    base_wire = base_face.outer_wire()

    # Get vertices from base wire
    base_vertices = list(base_wire.vertices())

    # Find corresponding points on outer and inner wires
    # We'll use closest point projection
    classified_points: List[Vector] = []

    for vertex in base_vertices:
        point = Vector(vertex.X, vertex.Y, vertex.Z)

        # Find closest points on offset wires
        closest_outer = _find_closest_point_on_wire(point, outer_wire)
        closest_inner = _find_closest_point_on_wire(point, inner_wire)

        # Calculate distances
        dist_outer = (point - closest_outer).length
        dist_inner = (point - closest_inner).length

        # Pick dominant classification
        # Closer to outer_wire = exterior wall (slope outward)
        # Closer to inner_wire = interior wall (slope inward)
        if dist_outer <= dist_inner:
            # Exterior wall - use outer profile point
            classified_points.append(closest_outer)
        else:
            # Interior wall - use inner profile point
            classified_points.append(closest_inner)

    # Build the top wire from classified points
    if len(classified_points) < 3:
        raise ValueError("Insufficient points to construct top face")

    # Move points to Z=height
    top_points = [Vector(p.X, p.Y, height) for p in classified_points]

    # Create wire from points
    from build123d import Line, BuildLine

    with BuildLine() as top_line:
        for i in range(len(top_points)):
            start = top_points[i]
            end = top_points[(i + 1) % len(top_points)]
            Line(start, end)

    top_wire_obj = top_line.wire()

    # Handle inner holes - they should always slope inward
    inner_wires_base = list(base_face.inner_wires())
    inner_wires_top: List[Wire] = []

    for inner_wire_base in inner_wires_base:
        # For holes, always use the inner (contracted) profile
        inner_vertices = list(inner_wire_base.vertices())
        inner_top_points: List[Vector] = []

        for vertex in inner_vertices:
            point = Vector(vertex.X, vertex.Y, vertex.Z)
            closest_inner = _find_closest_point_on_wire(point, inner_wire)
            inner_top_points.append(Vector(closest_inner.X, closest_inner.Y, height))

        # Create wire for hole
        with BuildLine() as hole_line:
            for i in range(len(inner_top_points)):
                start = inner_top_points[i]
                end = inner_top_points[(i + 1) % len(inner_top_points)]
                Line(start, end)

        inner_wires_top.append(hole_line.wire())

    # Create the top face
    top_face = Face(top_wire_obj, inner_wires_top)

    return top_face


def _find_closest_point_on_wire(point: Vector, wire: Wire) -> Vector:
    """Find the closest point on a wire to a given point."""
    min_dist = float("inf")
    closest_point = point

    for edge in wire.edges():
        # Sample points along the edge
        # For line segments, we can compute projection
        start = Vector(edge.start_point().X, edge.start_point().Y, edge.start_point().Z)
        end = Vector(edge.end_point().X, edge.end_point().Y, edge.end_point().Z)

        # Project point onto line segment
        line_vec = end - start
        point_vec = point - start

        line_len_sq = line_vec.length**2
        if line_len_sq < 1e-10:
            # Degenerate edge
            dist = (point - start).length
            if dist < min_dist:
                min_dist = dist
                closest_point = start
            continue

        # Calculate projection parameter t
        t = max(0.0, min(1.0, (point_vec.dot(line_vec)) / line_len_sq))
        projection = start + line_vec * t

        dist = (point - projection).length
        if dist < min_dist:
            min_dist = dist
            closest_point = projection

    return closest_point


def _construct_classified_top_face_v2(
    base_wire: Wire,
    expanded_wire: Wire,
    eroded_wire: Wire,
    height: float,
) -> Face:
    """
    Construct the top face by checking if each vertex is inside the eroded shape.

    Algorithm:
    1. For each vertex on the base wire, project it to the eroded wire
    2. If the vertex is inside the eroded region = interior wall (slope inward)
    3. Otherwise = exterior wall (slope outward)

    NOTE: Currently picks dominant classification. If transition zones cause
    artifacts, consider implementing blending for vertices near the boundary.
    """
    from build123d import Line, BuildLine

    base_vertices = list(base_wire.vertices())

    classified_points: List[Vector] = []

    for vertex in base_vertices:
        point = Vector(vertex.X, vertex.Y, vertex.Z)

        closest_eroded = _find_closest_point_on_wire(point, eroded_wire)

        dist_to_eroded = (point - closest_eroded).length

        if dist_to_eroded < 0.1:
            classified_points.append(closest_eroded)
        else:
            closest_expanded = _find_closest_point_on_wire(point, expanded_wire)
            classified_points.append(closest_expanded)

    if len(classified_points) < 3:
        raise ValueError("Insufficient points to construct top face")

    top_points = [Vector(p.X, p.Y, height) for p in classified_points]

    with BuildLine() as top_line:
        for i in range(len(top_points)):
            start = top_points[i]
            end = top_points[(i + 1) % len(top_points)]
            Line(start, end)

    top_wire_obj = top_line.wire()

    top_face = Face(top_wire_obj)

    return top_face


def _create_text_with_uniform_draft_latest(
    base_face: Face,
    height: float,
    offset_amount: float,
) -> Part:
    """Fallback: Create a text profile using uniform wire scaling."""
    top_outer_wire = base_face.outer_wire().scale(1.0 + offset_amount / 30)
    top_inner_wires = [
        wire.scale(1.0 - offset_amount / 30) for wire in base_face.inner_wires()
    ]
    top_face = Face(top_outer_wire, top_inner_wires).move(Location((0, 0, height)))

    with BuildPart() as part:
        loft((base_face, top_face))

    return part.part


def _create_negative_shape(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    wall_thickness: float,
    draft_angle: float,
) -> Part:
    """Create an open-topped mold skin with walls built from wire boundaries.

    This approach creates separate walls for outer and inner boundaries,
    ensuring interior walls (like in 'D', 'O', etc.) are properly rendered.
    The mold is open at the top for pouring.
    """
    font_path = str(font) if Path(font).exists() else None
    font_name = font if not Path(font).exists() else None

    # Calculate draft scales
    outer_scale = 1.0 + 2.0 * math.tan(math.radians(draft_angle)) * height / base_width
    inner_scale = 1.0 - 2.0 * math.tan(math.radians(draft_angle)) * height / base_width

    if outer_scale <= 0.0 or inner_scale <= 0.0:
        raise ValueError(
            "Draft too steep for current base size/height. Reduce --angle or increase --base."
        )

    if draft_angle > 0.0:
        print(
            f"  Draft: {draft_angle}° → outer scale {outer_scale:.3f}, inner scale {inner_scale:.3f}"
        )

    # Get base letter profile
    with BuildSketch(Plane.XY) as base_sketch:
        Text(
            txt=letter,
            font_size=base_width,
            font_path=font_path,
            font=font_name,
            align=(Align.CENTER, Align.CENTER),
        )

    base_face = list(base_sketch.sketch.faces())[0]
    outer_wire = base_face.outer_wire()
    inner_wires = list(base_face.inner_wires())

    # Create top profile wires with draft scaling
    outer_wire_top = outer_wire.scale(outer_scale).move(Location((0, 0, height)))
    inner_wires_top = [
        wire.scale(inner_scale).move(Location((0, 0, height))) for wire in inner_wires
    ]

    # Build outer wall by lofting outer wire to scaled outer wire at height
    outer_base = Face(outer_wire)
    outer_top = Face(outer_wire_top)

    with BuildPart() as outer_wall:
        loft((outer_base, outer_top))

    # Remove top face to make it open-topped
    outer_shell = outer_wall.part.shells()[0]
    outer_faces = list(outer_shell.faces())
    outer_top_face = [
        f
        for f in outer_faces
        if f.normal_at(0.5, 0.5).Z > 0.99 and abs(f.center().Z - height) < 1
    ][0]
    outer_open = outer_shell.cut(Face(outer_top_face.wrapped))

    # Build inner walls (one for each inner wire/hole), open at top
    inner_open_shells: List[Shell] = []
    for i, inner_wire in enumerate(inner_wires):
        inner_base = Face(inner_wire)
        inner_top = Face(inner_wires_top[i])

        with BuildPart() as inner_wall:
            loft((inner_base, inner_top))

        inner_shell = inner_wall.part.shells()[0]
        inner_faces = list(inner_shell.faces())
        inner_top_face = [
            f
            for f in inner_faces
            if f.normal_at(0.5, 0.5).Z > 0.99 and abs(f.center().Z - height) < 1
        ][0]
        inner_open_shells.append(inner_shell.cut(Face(inner_top_face.wrapped)))

    # Build floor (solid base with thickness = wall_thickness)
    with BuildPart() as floor:
        with BuildSketch(Plane.XY):
            Text(
                txt=letter,
                font_size=base_width + 2 * wall_thickness,
                font_path=font_path,
                font=font_name,
                align=(Align.CENTER, Align.CENTER),
            )
        extrude(amount=wall_thickness)

    # Combine: open shell + floor + inner open shells
    result = Compound([outer_open, floor.part] + inner_open_shells)

    return result


def _insert_suffix(path: Path, suffix: str) -> Path:
    """Insert a suffix before the file extension."""
    if path.suffix:
        return (
            path.with_suffix("")
            .with_name(f"{path.stem}{suffix}")
            .with_suffix(path.suffix)
        )
    else:
        return path.with_name(f"{path.name}{suffix}")
