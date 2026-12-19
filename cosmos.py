"""Draw an ASCII galaxy from scratch. Run python cosmos.py to build both themes.

The same letter masks and projected stars drive both palettes. Each cycle
is ten seconds at 25 frames per second. Seed 0x42 is the ASCII code of B.
"""

from pathlib import Path

import numpy as np
from numpy import arctan2, clip, cos, exp, hypot, pi, sin
from PIL import Image

TAU = 2 * pi
SEED = 0x42
COLS, ROWS = 180, 54
CW, CH = 6, 8
W, H = COLS * CW, ROWS * CH
Y, X = np.mgrid[:ROWS, :COLS].astype(float)
X = (X + 0.5 - COLS / 2) * CW / (H / 2)
Y = (Y + 0.5 - ROWS / 2) * CH / (H / 2)

# Optical 5 by 7 printing type, drawn here as masks. Bits left to right.
FONT = {
    " ": [0] * 7,
    ".": [0, 0, 0, 0, 0, 4, 0],
    ":": [0, 4, 0, 0, 4, 0, 0],
    "'": [0, 4, 4, 0, 0, 0, 0],
    ",": [0, 0, 0, 0, 0, 4, 8],
    "-": [0, 0, 0, 14, 0, 0, 0],
    "+": [0, 4, 4, 31, 4, 4, 0],
    "=": [0, 0, 14, 0, 14, 0, 0],
    "*": [0, 21, 14, 31, 14, 21, 0],
    "x": [0, 0, 17, 10, 4, 10, 17],
    "~": [0, 0, 0, 9, 22, 0, 0],
    "o": [0, 0, 14, 17, 17, 17, 14],
    "/": [0, 1, 2, 4, 8, 16, 0],
    ">": [0, 8, 4, 2, 4, 8, 0],
    "0": [14, 17, 19, 21, 25, 17, 14],
    "#": [10, 10, 31, 10, 31, 10, 10],
    "%": [25, 25, 2, 4, 8, 19, 19],
    "@": [14, 17, 23, 21, 23, 16, 14],
    "B": [30, 17, 17, 30, 17, 17, 30],
    "8": [14, 17, 17, 14, 17, 17, 14],
    "M": [17, 27, 21, 21, 17, 17, 17],
    "$": [4, 15, 20, 14, 5, 30, 4],
    "4": [2, 6, 10, 18, 31, 2, 2],
    "2": [14, 17, 1, 2, 4, 8, 31],
}
RAMP = " ..:,-~=+xo*0%#8@B"
MASK = np.zeros((len(FONT), CH, CW), dtype=np.uint8)
for index, rows in enumerate(FONT.values()):
    MASK[index, :7, :5] = (np.array(rows)[:, None] >> np.arange(4, -1, -1)) & 1
CHAR = np.array([list(FONT).index(ch) for ch in RAMP])
INK = {}
for theme, anchors in {
    "dark": ["6c46b9", "8253df", "a168ff", "b976ff", "d49bff", "fff5ff"],
    "light": ["9d74d0", "864dce", "7636c7", "6524b9", "501397", "241151"],
}.items():
    colors = np.array([list(bytes.fromhex(x)) for x in anchors])
    palette = np.zeros((32, 4), dtype=np.uint8)
    for i in range(3):
        palette[:, i] = np.interp(np.linspace(0, 5, 32), np.arange(6), colors[:, i])
    palette[:, 3] = np.clip(np.arange(32) * 21 + 49, 0, 255)
    palette[0] = 0
    INK[theme] = palette


def rand(n):
    return np.random.default_rng(SEED + n)


def hashfield(index):
    """A continuous random field evaluated in polar coordinates below."""
    rng = rand(index)
    return rng.random((ROWS, COLS))


GRAIN = hashfield(1)
STARS = rand(11)
SX, SY, SZ, SP = STARS.uniform(-1, 1, (4, 460))


def deposit(x, y, energy):
    """Bilinear splat. Fractional positions conserve flux across adjacent cells."""
    x = x * (H / 2) / CW + COLS / 2 - 0.5
    y = y * ROWS / 2 + ROWS / 2 - 0.5
    u, v = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = x - u, y - v
    field = np.zeros(COLS * ROWS)
    for dx, dy, weight in (
        (0, 0, (1 - a) * (1 - b)),
        (1, 0, a * (1 - b)),
        (0, 1, (1 - a) * b),
        (1, 1, a * b),
    ):
        i, j = u + dx, v + dy
        use = (i >= 0) & (j >= 0) & (i < COLS) & (j < ROWS)
        field += np.bincount(
            (j[use] * COLS + i[use]), (weight * energy)[use], minlength=field.size
        )
    return field.reshape(ROWS, COLS)


def sky(t):
    shift = 0.033 * (SZ + 1)
    mag = (0.20 + 0.46 * (SP + 1) ** 2) * (0.82 + 0.18 * sin(2 * t + 12 * SP))
    return deposit(2.54 * SX + shift * cos(t), 1.04 * SY + shift * sin(t), mag)


def project(x, y, z, tilt, roll):
    """A pinhole camera, with the optical axis passing through the origin."""
    py = y * cos(tilt) - z * sin(tilt)
    pz = z * cos(tilt) + y * sin(tilt)
    scale = 6.2 / (6.2 - pz)
    return (
        (x * cos(roll) - py * sin(roll)) * scale,
        (x * sin(roll) + py * cos(roll)) * scale,
        pz,
    )


def inverse_disk(tilt, roll, z):
    """Intersect a ray through every character with a plane in the disk."""
    a, b = X * cos(roll) + Y * sin(roll), Y * cos(roll) - X * sin(roll)
    y = (b * (1 - z * cos(tilt) / 6.2) + z * sin(tilt)) / (cos(tilt) + b * sin(tilt) / 6.2)
    x = a * (1 - (y * sin(tilt) + z * cos(tilt)) / 6.2)
    return hypot(x, y), arctan2(y, x)


def cloud(r, q):
    return (
        0.55
        + 0.20 * cos(13 * q + 7 * r + sin(5 * q))
        + 0.15 * sin(23 * q - 16 * r + 1.4 * cos(9 * q))
        + 0.11 * cos(44 * q + 63 * r + sin(9 * q - 13 * r))
        + 0.07 * sin(77 * q - 58 * r)
    )


def spiral(t):
    tilt, roll = 1.078 + 0.047 * sin(t), -0.166 + 0.055 * cos(t)
    # Dust absorbs the stars and the older populations behind each slice.
    field = sky(t) * 0.55
    for z in (-0.102, -0.055, -0.027, 0, 0.027, 0.055, 0.102):
        r, a = inverse_disk(tilt, roll, z)
        density = 2 * a - 6.95 * np.log(0.32 + r) - t + 0.29 * sin(3 * r + 2 * t) - 0.54
        winding = a - t
        dust = cloud(r, winding)
        fast = cloud(r, a - 2 * t)
        lump = dust + (fast - dust) * exp(-1.5 * r * r)
        bulge = exp(-12 * r * r - 94 * z * z)
        arms = (0.5 + 0.5 * cos(density + 0.32 * lump)) ** 7
        spur = (0.5 + 0.5 * cos(2 * density + 0.84 + 1.4 * sin(7 * r - t))) ** 8
        cloudbank = (0.106 + 1.22 * arms + 0.26 * spur) * (0.49 + 0.95 * lump**2)
        scale = exp(-((0.548 * r) ** 3) - (z / 0.058) ** 2)
        absorb = (0.5 + 0.5 * cos(density - 1.45 + 0.47 * lump)) ** 8
        field *= exp(-1.38 * absorb * (0.55 + lump) * scale)
        field += 0.76 * bulge + 0.455 * cloudbank * scale
    # Orbital tracers circulate independently of the pattern speed.
    rng = rand(3)
    n = 4400
    r = rng.uniform(0.12, 2.32, n)
    phase = rng.uniform(0, TAU, n)
    speed = np.rint(1 + 3 * exp(-2.6 * r))
    a = phase + speed * t + 0.09 * sin(phase * 3 + t)
    z = rng.normal(0, 0.054, n)
    u, v, w = project(r * cos(a), r * sin(a), z, tilt, roll)
    energy = rng.exponential(0.29, n) * (
        0.26 + 0.74 * cos(a - 3.475 * np.log(0.32 + r) - 0.5 * t - 0.27) ** 4
    )
    energy *= (0.79 + 0.17 * w) * exp(-0.09 * r**3)
    field += deposit(u, v, energy)
    # A narrow lane of ionized material catches more light than the diffuse arm.
    r, a = inverse_disk(tilt, roll, 0)
    wave = 2 * a - 6.95 * np.log(0.32 + r) - t + 0.29 * sin(3 * r + 2 * t) - 0.54
    field += 0.70 * exp(10 * (cos(wave + 0.93) - 1) - 0.2 * r**3)
    return field


def glyphs(phase, shutter=0):
    t = (phase + 0.105) * TAU
    lum = spiral(t)
    if shutter:
        lum = (spiral(t - 0.33 * shutter) + 2 * lum + spiral(t + 0.33 * shutter)) / 4
    # Fade individual outer specks, leaving the surrounding page fully clear.
    edge = clip((2.5 - abs(X)) * 2, 0, 1) * clip((1 - abs(Y)) * 5, 0, 1)
    light = (1 - exp(-1.17 * lum)) * edge
    # Dissolve at the fringe, eliminating the rectangular outline of the grid.
    light *= 0.87 + 0.13 * GRAIN
    steps = clip(np.floor(light * 17.8 + 0.93 * GRAIN), 0, len(RAMP) - 1).astype(int)
    steps[(steps <= 2) & (GRAIN > 0.58)] = 0
    ink = np.where(steps > 0, clip(np.rint(light**1.22 * 33), 1, 31), 0).astype(np.uint8)
    mask = MASK[CHAR[steps]]
    image = (mask * ink[:, :, None, None]).transpose(0, 2, 1, 3).reshape(H, W)
    return image, steps


def save_frame(buf, path, theme):
    Image.fromarray(INK[theme][buf]).save(path)


def draw(out, frames):
    out.mkdir(exist_ok=True, parents=True)
    # Shutter integration suppresses temporal aliasing in the fastest channels.
    seq = np.stack([glyphs(i / frames, TAU / frames)[0] for i in range(frames)])
    for theme, palette in INK.items():
        path = out / f"spiral-{theme}"
        save_frame(seq[0], path.with_suffix(".png"), theme)

        stream = (Image.fromarray(palette[frame]) for frame in seq)
        next(stream).save(
            path.with_suffix(".webp"),
            save_all=True,
            append_images=stream,
            lossless=True,
            method=1,
            duration=40,
            loop=0,
            background=(0, 0, 0, 0),
        )
        print(path, path.with_suffix(".webp").stat().st_size, flush=True)


if __name__ == "__main__":
    draw(Path(__file__).resolve().parent / "art", 250)
