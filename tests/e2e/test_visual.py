"""Visual regression tests: screenshot each page and compare it with the approved baseline image."""
import os
import shutil
from pathlib import Path

import pytest

from conftest import REPORTS_DIR
from visual_compare import compare_images, record_result

BASELINE_DIR = Path(__file__).parent / "baselines"
VISUAL_DIR = REPORTS_DIR / "visual"
# Share of pixels allowed to differ before the test fails (0.001 = 0.1%).
MAX_DIFF_RATIO = float(os.environ.get("MAX_DIFF_RATIO", "0.001"))
UPDATE_BASELINES = os.environ.get("UPDATE_BASELINES") == "1"

PAGES = {
    "home": "/",
    "search-lake": "/?q=lake",
    "trail-detail": "/trails/hidden-falls",
    "feedback": "/feedback",
}

# Hide things that change on every deploy (version, colour) and stop animations/blinking cursor.
STABILIZE_JS = """
document.querySelectorAll('[data-visual-ignore]').forEach(e => e.style.visibility = 'hidden');
const s = document.createElement('style');
s.textContent = '*{transition:none!important;animation:none!important;caret-color:transparent!important}';
document.head.appendChild(s);
"""


@pytest.mark.parametrize("page", list(PAGES))
def test_page_looks_the_same(sized_driver, base_url, page):
    name = f"{page}-{sized_driver.viewport_name}"
    sized_driver.get(base_url + PAGES[page])
    sized_driver.execute_script(STABILIZE_JS)
    sized_driver.execute_async_script("document.fonts.ready.then(arguments[arguments.length - 1])")

    current = VISUAL_DIR / "current" / f"{name}.png"
    current.parent.mkdir(parents=True, exist_ok=True)
    sized_driver.save_screenshot(str(current))

    baseline = BASELINE_DIR / f"{name}.png"
    if UPDATE_BASELINES:
        record_result(name, None, current, None, None, "baseline updated")
        return
    if not baseline.exists():
        record_result(name, None, current, None, None, "no baseline yet")
        pytest.skip(f"No baseline for {name}. Run scripts/update-baselines.sh and commit the images.")

    # Copy the baseline next to the report so the HTML report can show it.
    report_baseline = VISUAL_DIR / "baseline" / baseline.name
    report_baseline.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(baseline, report_baseline)

    diff = VISUAL_DIR / "diff" / f"{name}.png"
    ratio = compare_images(baseline, current, diff)
    passed = ratio <= MAX_DIFF_RATIO
    record_result(name, report_baseline, current, diff, ratio, "pass" if passed else "FAIL")

    assert passed, (
        f"{name}: {ratio:.2%} of pixels changed (limit {MAX_DIFF_RATIO:.2%}). "
        f"See {diff}. If the change is on purpose, update the baselines."
    )
