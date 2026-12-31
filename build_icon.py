"""Generate multi-resolution Windows ICO icon for VeilBox.exe."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw


def generate_icon(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded dark obsidian tile
    pad = 24
    radius = 104
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(14, 19, 28, 255),
        outline=(38, 52, 74, 255),
        width=12,
    )

    # Shield contour (emerald green)
    cx = size // 2
    shield = [
        (cx, 88),
        (392, 138),
        (392, 266),
        (352, 344),
        (cx, 424),
        (160, 344),
        (120, 266),
        (120, 138),
    ]
    draw.polygon(shield, fill=(16, 185, 129, 34), outline=(16, 185, 129, 255))
    # Thicker outer stroke by drawing polyline
    draw.line(shield + [shield[0]], fill=(16, 185, 129, 255), width=20, joint="curve")

    # Inner isometric privacy box ("V" / sealed cube motif)
    top_hex = [(cx, 166), (324, 206), (cx, 246), (188, 206)]
    left_face = [(188, 206), (cx, 246), (cx, 336), (188, 294)]
    right_face = [(324, 206), (cx, 246), (cx, 336), (324, 294)]

    draw.polygon(top_hex, fill=(52, 211, 153, 255))
    draw.polygon(left_face, fill=(16, 185, 129, 220))
    draw.polygon(right_face, fill=(6, 120, 86, 255))

    # Crisp edge highlights on the cube
    draw.line([(cx, 246), (cx, 336)], fill=(11, 14, 19, 220), width=6)
    draw.line([(188, 206), (cx, 246), (324, 206)], fill=(11, 14, 19, 200), width=6)

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(output_path, format="ICO", sizes=ico_sizes)
    png_path = output_path.with_suffix(".png")
    img.resize((256, 256), Image.Resampling.LANCZOS).save(png_path, format="PNG")
    print(f"Generated icon: {output_path} and {png_path}")


if __name__ == "__main__":
    generate_icon(Path(__file__).resolve().parent / "assets" / "veilbox.ico")
