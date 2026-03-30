"""Core mold generation logic using build123d."""

from pathlib import Path
from typing import List
import math

from build123d import (
    BuildPart, BuildSketch, Plane, Text,
    extrude, chamfer, export_stl,
    Rectangle, Part, Align, Location,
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
        
        positive_path = output_path if mode == Mode.POSITIVE else _insert_suffix(output_path, "_positive")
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
        
        negative_path = output_path if mode == Mode.NEGATIVE else _insert_suffix(output_path, "_negative")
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
    """
    Create positive shape with opposing draft angles using chamfer.
    
    Both outer and inner edges use POSITIVE chamfer:
    - Outer edge: +chamfer adds material outward (wider at top)
    - Inner edge: +chamfer adds material inward (hole gets smaller at top)
    """
    font_path = str(font) if Path(font).exists() else None
    font_name = font if not Path(font).exists() else None
    
    with BuildPart() as part:
        with BuildSketch(Plane.XY):
            Text(
                txt=letter,
                font_size=base_width,
                font_path=font_path,
                font=font_name,
                align=(Align.CENTER, Align.CENTER),
            )
        extrude(amount=height)
    
    solid = part.part
    
    if draft_angle <= 0.01:
        return solid
    
    # Calculate draft offset (limited for geometry safety)
    draft_offset = height * math.tan(math.radians(draft_angle))
    max_chamfer = min(base_width * 0.03, 3.0)  # Max 3% of width or 3mm
    chamfer_length = min(draft_offset, max_chamfer)
    
    print(f"  Draft: {draft_angle}° → {chamfer_length:.2f}mm chamfer")
    
    # Classify edges
    outer_edges = []
    inner_edges = []
    
    for edge in solid.edges():
        if _is_vertical_edge(edge, height):
            if _is_outer_edge(edge, solid):
                outer_edges.append(edge)
            else:
                inner_edges.append(edge)
    
    # Apply outer chamfer (wider at top)
    if outer_edges and chamfer_length > 0.01:
        try:
            solid = chamfer(outer_edges, length=chamfer_length)
        except Exception:
            pass
    
    # Apply inner chamfer (narrower hole at top)
    if inner_edges and chamfer_length > 0.01:
        try:
            # Re-find inner edges after outer chamfer
            inner_edges = [e for e in solid.edges() 
                         if _is_vertical_edge(e, height) and not _is_outer_edge(e, solid)]
            if inner_edges:
                inner_chamfer = _calculate_inner_chamfer(inner_edges, chamfer_length)
                if inner_chamfer > 0.1:
                    solid = chamfer(inner_edges, length=inner_chamfer)
        except Exception:
            pass
    
    return solid


def _calculate_inner_chamfer(inner_edges, base_chamfer: float) -> float:
    """Calculate appropriate chamfer for inner edges."""
    if not inner_edges:
        return 0
    avg_length = sum(e.length for e in inner_edges) / len(inner_edges)
    max_by_length = avg_length * 0.05
    result = min(base_chamfer * 0.5, max_by_length, 1.5)
    return max(result, 0)


def _is_vertical_edge(edge, height: float) -> bool:
    """Check if edge is vertical."""
    try:
        start = edge.start_point()
        end = edge.end_point()
        z_span = abs(end.Z - start.Z)
        xy_movement = abs(end.X - start.X) + abs(end.Y - start.Y)
        return z_span > height * 0.5 and xy_movement < 0.01
    except Exception:
        return False


def _is_outer_edge(edge, solid) -> bool:
    """Determine if edge is on outer boundary."""
    try:
        mid = edge.position_at(0.5)
        bbox = solid.bounding_box()
        x_range = bbox.max.X - bbox.min.X
        y_range = bbox.max.Y - bbox.min.Y
        tolerance = max(x_range, y_range) * 0.08
        
        return (
            abs(mid.X - bbox.min.X) < tolerance or
            abs(mid.X - bbox.max.X) < tolerance or
            abs(mid.Y - bbox.min.Y) < tolerance or
            abs(mid.Y - bbox.max.Y) < tolerance
        )
    except Exception:
        return True


def _create_negative_shape(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    wall_thickness: float,
    draft_angle: float,
) -> Part:
    """Create the negative mold shape."""
    cavity = _create_positive_with_draft(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
    )
    
    draft_offset = height * math.tan(math.radians(draft_angle))
    max_draft = min(base_width * 0.03, 3.0)
    actual_draft = min(draft_offset, max_draft)
    top_size = base_width + 2 * actual_draft
    
    box_width = top_size + 2 * wall_thickness + 2 * actual_draft
    box_depth = top_size + 2 * wall_thickness + 2 * actual_draft
    box_height = height + wall_thickness
    
    with BuildPart() as mold:
        with BuildSketch(Plane.XY):
            Rectangle(box_width, box_depth)
        extrude(amount=box_height)
    
    cavity_moved = cavity.move(Location((0, 0, wall_thickness)))
    result = mold.part - cavity_moved
        
    return result


def _insert_suffix(path: Path, suffix: str) -> Path:
    """Insert a suffix before the file extension."""
    if path.suffix:
        return path.with_suffix("").with_name(f"{path.stem}{suffix}").with_suffix(path.suffix)
    else:
        return path.with_name(f"{path.name}{suffix}")
