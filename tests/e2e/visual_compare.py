"""Pixel comparison + a small HTML report showing baseline / current / diff side by side."""
import html
import os
from pathlib import Path

from PIL import Image, ImageChops

# A pixel counts as "changed" only if some colour channel moved more than this (0-255).
# This ignores tiny anti-aliasing noise.
PIXEL_TOLERANCE = 32

_results = []


def compare_images(baseline_path, current_path, diff_path):
    """Return the share of changed pixels (0.0 - 1.0) and save a diff image with changes in red."""
    baseline = Image.open(baseline_path).convert("RGB")
    current = Image.open(current_path).convert("RGB")
    Path(diff_path).parent.mkdir(parents=True, exist_ok=True)

    if baseline.size != current.size:
        current.save(diff_path)
        return 1.0

    r, g, b = ImageChops.difference(baseline, current).split()
    biggest_change = ImageChops.lighter(ImageChops.lighter(r, g), b)
    mask = biggest_change.point(lambda v: 255 if v > PIXEL_TOLERANCE else 0)

    changed = mask.histogram()[255]
    total = baseline.width * baseline.height

    faded = Image.blend(current, Image.new("RGB", current.size, "white"), 0.7)
    red = Image.new("RGB", current.size, (230, 0, 0))
    Image.composite(red, faded, mask).save(diff_path)

    return changed / total


def record_result(name, baseline, current, diff, ratio, status):
    _results.append(
        {"name": name, "baseline": baseline, "current": current, "diff": diff, "ratio": ratio, "status": status}
    )


def write_report(folder):
    if not _results:
        return
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    def img(path):
        if not path:
            return "<td>-</td>"
        rel = os.path.relpath(path, folder).replace(os.sep, "/")
        return f'<td><a href="{rel}"><img src="{rel}" width="300"></a></td>'

    rows = []
    for r in sorted(_results, key=lambda r: (r["status"] != "FAIL", r["name"])):
        ratio = "-" if r["ratio"] is None else f'{r["ratio"]:.3%}'
        rows.append(
            f'<tr><td><b>{html.escape(r["name"])}</b><br>{html.escape(r["status"])}<br>{ratio}</td>'
            f'{img(r["baseline"])}{img(r["current"])}{img(r["diff"])}</tr>'
        )

    (folder / "index.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Visual test report</title>"
        "<h1>Visual regression report</h1>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Page</th><th>Baseline (approved)</th><th>Current (new build)</th><th>Diff (red = changed)</th></tr>"
        + "".join(rows)
        + "</table>",
        encoding="utf-8",
    )
