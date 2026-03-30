from build123d import *
import math


def _text_profile(size_target: float, inset: float = 0.0) -> None:
    """Create a letter sketch scaled to a target max dimension."""

    profile = Text(
        letter,
        font_size=base_size,
        font="URW Gothic",
        font_style=FontStyle.BOLD,
    )

    # Normalize the text's largest dimension (x or y) to exactly size_target.
    max_dim = max(profile.bounding_box().size.X, profile.bounding_box().size.Y)
    scale(by=size_target / max_dim)

    # Inset the profile for wall thickness by offsetting inward.
    if inset > 0:
        offset(amount=-inset)


# --- Parameters ---
letter = "D"
base_size = 150
mold_height = 50
wall_thickness = 3
draft_angle = 5.0  # Outer mold expansion (degrees up-axis): positive widens upward.

# The inner cavity uses the reverse taper so the removable cavity wall converges upward.
inner_draft_angle = -draft_angle

# Calculate scale factor for the flare
scale_factor = 1 + (math.tan(math.radians(draft_angle)) * mold_height / (base_size / 2))
inner_scale_factor = 1 + (
    math.tan(math.radians(inner_draft_angle)) * mold_height / (base_size / 2)
)

if scale_factor <= 0:
    raise ValueError(
        "draft_angle closes off the top cross-section; choose a smaller magnitude"
    )
if inner_scale_factor <= 0:
    raise ValueError(
        "inner_draft_angle closes off the top cross-section; choose a smaller magnitude"
    )

# Create the OUTER shell first
with BuildPart() as outer:
    with BuildSketch() as _:
        _text_profile(base_size)

    with BuildSketch(Plane.XY.offset(mold_height)) as _:
        _text_profile(base_size * scale_factor)

    loft()

# Build the inner cavity full-height first, then add back a bottom floor.
with BuildPart() as inner:
    with BuildSketch() as _:
        _text_profile(base_size, inset=wall_thickness)

    with BuildSketch(Plane.XY.offset(mold_height)) as _:
        _text_profile(base_size * inner_scale_factor, inset=wall_thickness)

    loft()

# Subtract the inner cavity from the outer shell.
mold = outer.part - inner.part

# Restore a solid floor so the cavity remains closed on the bottom side.
with BuildPart() as floor:
    with BuildSketch() as _:
        _text_profile(base_size)

    extrude(amount=wall_thickness)

mold = mold + floor.part

# Export the final result to STL
if __name__ == "__main__":
    export_stl(mold, "flared_D_mold.stl")
    print("Flared mold perfectly generated and exported!")
    print(f"Scale factor: {scale_factor:.3f}")
    print(f"Inner scale factor: {inner_scale_factor:.3f}")
    print(f"Outer size: {outer.part.bounding_box().size}")
    print(f"Mold bounding box: {mold.bounding_box().size}")
    print(
        f"Outer manifold: {outer.part.is_manifold}, mold manifold: {mold.is_manifold}"
    )
    print(f"Outer valid: {outer.part.is_valid}, mold valid: {mold.is_valid}")
