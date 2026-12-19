"""Generate knot.svg with Python 3. No dependencies.

Sweep a sphere along a trefoil. Project the visible surface into a grid
of characters, with B for Borges at the bright end of the light ramp.
"""

from math import cos, sin, sqrt, tau
from pathlib import Path

COLS, ROWS = 111, 50
RAMP = ".:-/+*ox%#@B"


def hemisphere():
    """Sample a hemisphere facing the viewer, including its silhouette."""
    for angle in range(90):
        theta = angle * tau / 90
        for step in range(11):
            radius = step / 10
            yield radius * cos(theta), radius * sin(theta), sqrt(1 - radius**2)


def raster():
    depth = [[-float("inf")] * COLS for _ in range(ROWS)]
    grid = [[" "] * COLS for _ in range(ROWS)]
    normals = list(hemisphere())
    for i in range(720):
        t = i * tau / 720
        x = sin(t) + 2 * sin(2 * t)
        y = cos(t) - 2 * cos(2 * t)
        z = -sin(3 * t)

        for u, v, w in normals:
            # Scale each axis separately to account for the shape of a cell.
            col = round(55 + (x + .57 * u) * 15.6)
            row = round(28 + (y + .57 * v) * 7.2)
            front = z + .57 * w
            if front <= depth[row][col]:
                continue
            depth[row][col] = front
            # A light above the upper left edge plus a soft depth cue.
            light = .29 + .12 * z + .6 * (-.32 * u - .72 * v + .53 * w)
            index = round((len(RAMP) - 1) * max(0, min(1, light)))
            grid[row][col] = RAMP[index]
    return grid


def typeset(grid):
    lines = []
    for i, row in enumerate(grid):
        text = "".join(row)
        if text.strip():
            # Preserve empty cells when an SVG viewer collapses whitespace.
            cells = text.replace(" ", "&#160;")
            lines.append(f'    <text x="517" y="{12 + 6 * i}" textLength="588" '
                         f'lengthAdjust="spacingAndGlyphs">{cells}</text>')
    return "\n".join(lines)


def render():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1120 320" width="1120" height="320" role="img" aria-labelledby="title desc">
<title id="title">Pedro Borges · Full Stack Developer</title>
<desc id="desc">A knot of violet ASCII characters. The letter B marks its brightest points.</desc>
<style>
@keyframes drift {{from {{transform:rotate(-5deg)}} to {{transform:rotate(5deg)}}}}
@media (prefers-reduced-motion:no-preference) {{#knot {{animation:drift 6s ease-in-out infinite alternate;transform-origin:810px 160px}}}}
</style>
<defs>
<linearGradient id="light" gradientUnits="userSpaceOnUse" x1="585" y1="65" x2="1030" y2="250">
<stop stop-color="#a575ff"/><stop offset=".25" stop-color="#efd2ff"/><stop offset=".54" stop-color="#b866ff"/><stop offset=".89" stop-color="#ed96ff"/><stop offset="1" stop-color="#b680ff"/>
</linearGradient>
</defs>
<rect width="1120" height="320" fill="#0f0919"/>
<g fill="#c28aff" transform="translate(55 60) scale(4)" fill-rule="evenodd">
  <path d="M0 2h5v1h1v4H5v1H2v2H0ZM2 4v2h2V4ZM7 0h2v2h3v1h1v4h-1v1H7ZM9 4v2h2V4Z"/>
</g>
<text fill="#fbf4ff" x="49" textLength="468" lengthAdjust="spacingAndGlyphs" y="188" font-family="Arial, Helvetica, sans-serif" font-weight="700" font-size="79" letter-spacing="-4.3">Pedro Borges</text>
<text fill="#ca99ff" x="54" y="243" font-family="monospace" font-size="39" textLength="443" lengthAdjust="spacingAndGlyphs">Full Stack Developer</text>
<g id="knot" fill="url(#light)" font-family="monospace" font-weight="bold" font-size="7" xml:space="preserve">
{typeset(raster())}
</g>
</svg>
"""


if __name__ == "__main__":
    svg = render()
    # Some viewers ignore media queries inside an embedded SVG.
    still = svg[:svg.index("<style>")] + svg[svg.index("</style>") + 8:]
    Path(__file__).with_suffix(".svg").write_bytes(svg.encode("utf-8"))
    Path(__file__).with_name("knot-still.svg").write_bytes(still.encode("utf-8"))
