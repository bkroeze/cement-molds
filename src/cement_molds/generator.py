"""Core mold generation logic using build123d."""

from pathlib import Path
from typing import List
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
    """Create positive shape with outer and inner loops drafted in opposite directions."""
    return _create_text_with_lofted_draft(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
        outer_scale=1.0
        + 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
        inner_scale=1.0
        - 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
    )


def _create_inward_tapered_cavity(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
) -> Part:
    """Create cavity draft where outer and inner loops move in opposite directions."""
    return _create_text_with_lofted_draft(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
        outer_scale=1.0
        + 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
        inner_scale=1.0
        - 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
    )


def _create_text_with_lofted_draft(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
    outer_scale: float,
    inner_scale: float,
) -> Part:
    """Create a text profile using lofted loops with opposite loop scaling."""
    font_path = str(font) if Path(font).exists() else None
    font_name = font if not Path(font).exists() else None

    if outer_scale <= 0.0 or inner_scale <= 0.0:
        raise ValueError(
            "Draft too steep for current base size/height. Reduce --angle or increase --base."
        )

    with BuildSketch(Plane.XY) as base_profile:
        Text(
            txt=letter,
            font_size=base_width,
            font_path=font_path,
            font=font_name,
            align=(Align.CENTER, Align.CENTER),
        )

    base_face = list(base_profile.sketch.faces())[0]

    # Preserve behavior for tiny angles by still running through loft path.
    top_outer_wire = base_face.outer_wire().scale(outer_scale)
    top_inner_wires = [wire.scale(inner_scale) for wire in base_face.inner_wires()]
    top_face = Face(top_outer_wire, top_inner_wires).move(Location((0, 0, height)))

    # Informative safety check for extremely aggressive angles.
    if draft_angle > 0.0 and (
        abs(outer_scale - 1.0) > 0.001 or abs(inner_scale - 1.0) > 0.001
    ):
        print(
            f"  Draft: {draft_angle}° → outer scale {outer_scale:.3f}, inner scale {inner_scale:.3f}"
        )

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
