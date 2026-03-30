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

    # Offset inward to create a wall thickness offset in the inner profile.
    if inset > 0:
        offset(amount=-inset)


# --- Parameters ---
letter = "D"
base_size = 150
mold_height = 50
wall_thickness = 3
draft_angle = -15.0  # Degrees. Negative expands the shape outwards as it goes up

# Calculate scale factor for the flare
scale_factor = 1 + (
    math.tan(math.radians(abs(draft_angle))) * mold_height / (base_size / 2)
)

# Create the OUTER shell first
with BuildPart() as outer:
    with BuildSketch() as _:
        _text_profile(base_size)

    with BuildSketch(Plane.XY.offset(mold_height)) as _:
        _text_profile(base_size * scale_factor)

    loft()

# Create an inner cavity inset by wall_thickness, starting above the floor
# so the cavity leaves a solid floor of that thickness.
with BuildPart() as inner:
    with BuildSketch(Plane.XY.offset(wall_thickness)) as _:
        _text_profile(base_size, inset=wall_thickness)

    with BuildSketch(Plane.XY.offset(mold_height)) as _:
        _text_profile(base_size * scale_factor, inset=wall_thickness)

    loft()

mold = outer.part - inner.part

# Export the final result to STL
if __name__ == "__main__":
    export_stl(mold, "flared_D_mold.stl")
    print("Flared mold perfectly generated and exported!")
    print(f"Scale factor: {scale_factor:.3f}")
    print(f"Outer size: {outer.part.bounding_box().size}")
    print(f"Mold bounding box: {mold.bounding_box().size}")
    print(
        f"Outer manifold: {outer.part.is_manifold}, mold manifold: {mold.is_manifold}"
    )
    print(f"Outer valid: {outer.part.is_valid}, mold valid: {mold.is_valid}")
