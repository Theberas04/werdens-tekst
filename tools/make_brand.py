#!/usr/bin/env python3
"""Generate the Werdens Tekst app icon and wordmark.

The mark is traced from Tom's own Werdens Media logo (a JPEG), so the fork
carries his brand and none of the upstream Werdens Tekst/Werdens Media artwork.
Everything is written into the fork's asset directories, ready for the build
to embed (and for `packaging/icons.sh`, which renders from `werdenstekst.svg`).

Run in the brand venv (system python3 has no PIL):
    /home/hermes/.venv-brand/bin/python tools/make_brand.py
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
LOGO = Path("/home/hermes/werdens-media-encoder/ui/images/werdens-media-logo.jpg")
FONT = Path("/home/hermes/werdens-media-encoder/ui/fonts/ibm-plex-sans-bold.ttf")
ICON_DIR = ROOT / "assets" / "app-icon"
BRAND_DIR = ROOT / "assets" / "brand"
APP_ID = "nl.werdensmedia.werdenstekst"
STEM = "werdenstekst"
APP_NAME = "Werdens Tekst"
GRADIENT = ("#41DBE9", "#2E6BFF", "#3B3BF5")
TILE = 512
RADIUS = 112


def load_mask() -> np.ndarray:
    image = Image.open(LOGO).convert("RGB")
    gray = np.asarray(image.convert("L")).astype(np.int16)
    return gray < 235


def label_components(mask: np.ndarray) -> list[list[tuple[int, int]]]:
    """Anti-aliased edges break a stroke into slivers, so dilate before labelling."""
    grown = mask.copy()
    for _ in range(2):
        padded = np.pad(grown, 1, constant_values=False)
        grown = (
            padded[:-2, 1:-1] | padded[2:, 1:-1] | padded[1:-1, :-2] | padded[1:-1, 2:]
            | padded[:-2, :-2] | padded[:-2, 2:] | padded[2:, :-2] | padded[2:, 2:] | padded[1:-1, 1:-1]
        )
    height, width = grown.shape
    seen = np.zeros_like(grown, dtype=bool)
    components: list[list[tuple[int, int]]] = []
    for y in range(height):
        for x in range(width):
            if not grown[y, x] or seen[y, x]:
                continue
            stack = [(y, x)]
            seen[y, x] = True
            pixels: list[tuple[int, int]] = []
            while stack:
                cy, cx = stack.pop()
                pixels.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < height and 0 <= nx < width and grown[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(pixels) > 400:
                components.append(pixels)
    return components


def convex_hull(points: list[tuple[int, int]]) -> list[tuple[int, int]]:
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[int, int]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[int, int]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def rdp(points, epsilon: float):
    if len(points) < 3:
        return points
    start, end = np.array(points[0]), np.array(points[-1])
    line = end - start
    norm = np.hypot(*line)
    if norm == 0:
        distances = [np.hypot(*(np.array(p) - start)) for p in points]
    else:
        distances = [
            abs(float(line[0]) * (p[1] - start[1]) - float(line[1]) * (p[0] - start[0])) / norm
            for p in points
        ]
    index = int(np.argmax(distances))
    if distances[index] > epsilon:
        left = rdp(points[: index + 1], epsilon)
        right = rdp(points[index:], epsilon)
        return left[:-1] + right
    return [points[0], points[-1]]


def mark_polygons() -> list[list[tuple[float, float]]]:
    mask = load_mask()
    polys = []
    for pixels in label_components(mask):
        hull = convex_hull(pixels)
        if len(hull) < 3:
            continue
        hull.append(hull[0])
        simplified = rdp(hull, 1.5)[:-1]
        polys.append([(float(x), float(y)) for y, x in simplified])
    return polys


def normalise(polys, tile: int, coverage: float):
    xs = [x for poly in polys for x, _ in poly]
    ys = [y for poly in polys for _, y in poly]
    width, height = max(xs) - min(xs), max(ys) - min(ys)
    scale = (tile * coverage) / max(width, height)
    offset_x = (tile - width * scale) / 2 - min(xs) * scale
    offset_y = (tile - height * scale) / 2 - min(ys) * scale
    return [[(x * scale + offset_x, y * scale + offset_y) for x, y in poly] for poly in polys]


def svg_document(polys, size: int = TILE) -> str:
    paths = "\n".join(
        "  <polygon points=\"" + " ".join(f"{x:.1f},{y:.1f}" for x, y in poly) + "\"/>"
        for poly in polys
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <defs>
    <linearGradient id="tile" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{GRADIENT[0]}"/>
      <stop offset="0.55" stop-color="{GRADIENT[1]}"/>
      <stop offset="1" stop-color="{GRADIENT[2]}"/>
    </linearGradient>
    <clipPath id="body">
      <rect x="0" y="0" width="{size}" height="{size}" rx="{RADIUS * size / TILE:.1f}"/>
    </clipPath>
  </defs>
  <g clip-path="url(#body)">
    <rect x="0" y="0" width="{size}" height="{size}" fill="url(#tile)"/>
    <g fill="#ffffff">
{paths}
    </g>
  </g>
</svg>
"""


def diagonal_gradient(canvas: int) -> Image.Image:
    stops = np.array([0.0, 0.55, 1.0])
    colours = np.array([[int(colour[i:i + 2], 16) for i in (1, 3, 5)] for colour in GRADIENT], dtype=float)
    axis = np.linspace(0.0, 1.0, canvas)
    t = (axis[:, None] + axis[None, :]) / 2.0
    pixels = np.stack([np.interp(t, stops, colours[:, channel]) for channel in range(3)], axis=-1)
    alpha = np.full((canvas, canvas, 1), 255.0)
    return Image.fromarray(np.concatenate([pixels, alpha], axis=-1).astype(np.uint8), mode="RGBA")


def render_icon(polys, size: int, margin_ratio: float = 0.0) -> Image.Image:
    scale_up = 4
    canvas = size * scale_up
    body = canvas * (1.0 - 2 * margin_ratio)
    offset = (canvas - body) / 2
    radius = RADIUS * body / TILE
    image = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    gradient = diagonal_gradient(canvas)
    mask = Image.new("L", (canvas, canvas), 0)
    ImageDraw.Draw(mask).rounded_rectangle([offset, offset, offset + body - 1, offset + body - 1], radius=radius, fill=255)
    image.paste(gradient, (0, 0), mask)
    mark = Image.new("L", (canvas, canvas), 0)
    mark_draw = ImageDraw.Draw(mark)
    for poly in polys:
        scaled = [(offset + x * body / TILE, offset + y * body / TILE) for x, y in poly]
        mark_draw.polygon(scaled, fill=255)
    image.paste(Image.new("RGBA", (canvas, canvas), (255, 255, 255, 255)), (0, 0), mark)
    return image.resize((size, size), Image.LANCZOS)


def write_ico(path: Path, images: list[Image.Image]) -> None:
    entries, blobs = [], []
    for image in images:
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        blobs.append(buffer.getvalue())
        entries.append(image.width)
    header = struct.pack("<HHH", 0, 1, len(blobs))
    offset = 6 + 16 * len(blobs)
    directory = b""
    for size, blob in zip(entries, blobs):
        dim = 0 if size >= 256 else size
        directory += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    path.write_bytes(header + directory + b"".join(blobs))


def wordmark(text: str, ink: str, height: int = 220) -> Image.Image:
    font = ImageFont.truetype(str(FONT), height)
    pad = height // 8
    left, top, right, bottom = font.getbbox(text)
    image = Image.new("RGBA", (right - left + 2 * pad, bottom - top + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(image).text((pad - left, pad - top), text, font=font, fill=ink)
    return image


def main() -> None:
    polys = normalise(mark_polygons(), TILE, coverage=0.58)
    print(f"traced {len(polys)} polygons from the Werdens Media logo")
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    full = svg_document(polys)

    # `packaging/icons.sh` renders every size from `<stem>.svg`; the build embeds
    # the hicolor PNGs and the macOS 512 px master by path.
    (ICON_DIR / f"{STEM}.svg").write_text(full, encoding="utf-8")
    (ICON_DIR / f"{STEM}-mark.svg").write_text(full, encoding="utf-8")
    render_icon(polys, 1024).save(ICON_DIR / f"{STEM}-1024.png")
    render_icon(polys, 512, margin_ratio=0.0977).save(ICON_DIR / f"{STEM}-macos-512.png")
    for size in (16, 24, 32, 48, 64, 128, 256, 512):
        target = ICON_DIR / "hicolor" / f"{size}x{size}" / "apps"
        target.mkdir(parents=True, exist_ok=True)
        render_icon(polys, size).save(target / f"{APP_ID}.png")
    scalable = ICON_DIR / "hicolor" / "scalable" / "apps"
    scalable.mkdir(parents=True, exist_ok=True)
    (scalable / f"{APP_ID}.svg").write_text(full, encoding="utf-8")

    # Nightly: same mark, its own files (the nightly channel ships its own icons).
    render_icon(polys, 1024).save(ICON_DIR / f"{STEM}-nightly-1024.png")
    render_icon(polys, 256).save(ICON_DIR / f"{STEM}-nightly.png")
    write_ico(ICON_DIR / f"{STEM}-nightly.ico", [render_icon(polys, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
    write_ico(ICON_DIR / f"{STEM}.ico", [render_icon(polys, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])

    for name, ink in ((f"{STEM}-logo.png", "#0d1117"), (f"{STEM}-logo-white.png", "#ffffff")):
        wordmark(APP_NAME, ink).save(BRAND_DIR / name)
    (BRAND_DIR / "README.md").write_text(
        "# Werdens Media brand\n\n"
        f"App icon and wordmark for {APP_NAME}: the mark is traced from the Werdens Media\n"
        "logo, the wordmark is set in IBM Plex Sans Bold (OFL-1.1). Own artwork, no\n"
        "third-party brand assets.\n",
        encoding="utf-8",
    )
    print("icons:", sorted(p.name for p in ICON_DIR.iterdir()))


if __name__ == "__main__":
    main()
