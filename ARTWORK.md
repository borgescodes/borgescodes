# Drawing the spiral

The profile image is a loop of 250 transparent frames, printed on a grid of 180 columns and 54 rows. The seed is `0x42`, the ASCII value of **B**. Each visible mark comes from a small bitmap alphabet drawn in [cosmos.py](./cosmos.py).

## Two kinds of rotation

A pair of spiral arms follows a logarithmic density wave. Each character samples a camera ray through seven layers of the disk. Emission and dust absorption accumulate from the far side toward the camera.

A second population of 4,400 stars crosses the wave. Inner stars make more revolutions than outer stars. Integer winding counts let those trajectories return to their starting positions after ten seconds. The two arms exchange places over the same interval. Moving the viewing angle slightly brings foreground stars into parallax.

For each frame, three time samples approximate a shutter exposure. Brightness selects a glyph and a palette index. Both palettes use the same coverage mask, including the empty space between strokes. GitHub picks a transparent WebP or a still PNG through the README's `picture` sources.

## Rebuild

Use Python 3.14 with a WebP-enabled Pillow build. In a virtual environment, run

```sh
python -m pip install -r requirements.txt
python cosmos.py
```

The script writes both palettes and the still frames to [art](./art). It runs locally without an API key, a graphics card or an external rendering service.

## References

The [density wave visualization by Ingo Berg](https://beltoforion.de/en/spiral_galaxy_renderer/) informed the distinction between a pattern and the particles passing through it. [ASCII Playground](https://github.com/ertdfgcvb/play.core) is a useful introduction to thinking in character cells. This is a stylized simulation.

The six SAP badge images belong to their issuer. Each badge links to its individual Credly record.
