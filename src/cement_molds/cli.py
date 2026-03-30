"""CLI for cement-molds using Typer."""

from typing import Annotated
from pathlib import Path

import typer

from .generator import generate_mold
from .types import Mode

app = typer.Typer(
    name="letter-mold",
    help="Generate 3D printable letter molds for cement/epoxy casting",
    add_completion=False,
)


@app.command()
def generate(
    letter: Annotated[
        str,
        typer.Option(
            "--letter",
            "-l",
            help="Single letter to generate (A-Z, 0-9, etc.)",
        ),
    ],
    font: Annotated[
        str,
        typer.Option(
            "--font",
            "-f",
            help="System font name or path to font file",
        ),
    ] = "Arial",
    base: Annotated[
        float,
        typer.Option(
            "--base",
            "-b",
            help="Base width in mm",
            min=1.0,
        ),
    ] = 150.0,
    height: Annotated[
        float,
        typer.Option(
            "--height",
            "-h",
            help="Total height in mm",
            min=1.0,
        ),
    ] = 50.0,
    walls: Annotated[
        float,
        typer.Option(
            "--walls",
            "-w",
            help="Wall thickness at base in mm",
            min=0.1,
        ),
    ] = 3.0,
    angle: Annotated[
        float,
        typer.Option(
            "--angle",
            "-a",
            help="Draft angle in degrees (outer walls slope out, inner walls slope in)",
            min=0.0,
            max=89.0,
        ),
    ] = 3.0,
    mode: Annotated[
        Mode,
        typer.Option(
            "--mode",
            "-m",
            help="Generation mode: positive (letter shape), negative (mold cavity), or both",
        ),
    ] = Mode.BOTH,
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Output STL file path (without extension for 'both' mode)",
        ),
    ] = Path("output.stl"),
) -> None:
    """Generate a letter mold for cement/epoxy casting."""
    # Validate single letter
    if len(letter) != 1:
        typer.echo(f"Error: --letter must be a single character, got '{letter}'", err=True)
        raise typer.Exit(1)
    
    typer.echo(f"Generating '{letter}' with font '{font}'...")
    typer.echo(f"  Dimensions: base={base}mm, height={height}mm, walls={walls}mm, angle={angle}°")
    typer.echo(f"  Mode: {mode.value}")
    
    try:
        files_generated = generate_mold(
            letter=letter,
            font=font,
            base_width=base,
            height=height,
            wall_thickness=walls,
            draft_angle=angle,
            mode=mode,
            output_path=output,
        )
        
        for f in files_generated:
            typer.echo(f"  Generated: {f}")
            
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)


def main() -> None:
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
