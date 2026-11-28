"""Create illustrative UI walkthrough GIFs from the adjacent SVG previews."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def render_gif(svg_frames, filename):
    with tempfile.TemporaryDirectory() as temp:
        frames = []
        for index, svg in enumerate(svg_frames):
            source = Path(temp) / f"frame-{index}.svg"
            png = Path(temp) / f"frame-{index}.png"
            source.write_text(svg)
            subprocess.run(["magick", "-background", "none", str(source), "-resize", "640x", str(png)], check=True)
            frames.append(str(png))
        subprocess.run(["magick", "-delay", "95", *frames, "-delay", "180", frames[0], "-loop", "0", str(OUT / filename)], check=True)


chooser = (ROOT / "docs/screens/mode-chooser.svg").read_text()
render_gif([
    chooser.replace('stroke="#547e52"', 'stroke="#f3c969"').replace('stroke="#416b7a"', 'stroke="#416b7a"'),
    chooser.replace('stroke="#547e52"', 'stroke="#547e52"').replace('stroke="#416b7a"', 'stroke="#f3c969"'),
], "choose-mode.gif")

flow = (ROOT / "docs/screens/flow.svg").read_text()
render_gif([
    flow.replace('stroke="#9bf08a" stroke-width="2"', 'stroke="#7ad7ff" stroke-width="3"', 1),
    flow.replace('stroke="#7ad7ff" stroke-width="2"', 'stroke="#7ad7ff" stroke-width="3"', 1),
], "reorder-flow.gif")
