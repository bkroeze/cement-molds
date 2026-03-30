This is a Python CLI app to generate letters in positive shapes (for reference) as well as a negative shape suitable for pouring a cement or epoxy mold.

usage: `uv run letter_mold --font="somefont" --base=150 --height=50 --walls=3 --angle=3 --letter=D --output=D.stl`

This would generate a solid letter "D" in the given font, with the base 150mm wide, a base wall of 3mm, rising at an angle of 3 degrees to a height of 50mm.
The slope angle of the *outer* wall goes *out* from the base, while the slope angle is reversed for any fully enclosed inner wall, such as that on the "D".
These opposing angles are critical, and allow the demolding process to work.  The file would be written as an STL file, "D.stl"
