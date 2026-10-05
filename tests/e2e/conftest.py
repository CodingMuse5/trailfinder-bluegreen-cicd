import os
from pathlib import Path

import pytest
from selenium import webdriver

from visual_compare import write_report

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000").rstrip("/")
# Empty SELENIUM_URL = use Chrome installed on this machine (handy for local debugging).
SELENIUM_URL = os.environ.get("SELENIUM_URL", "")
REPORTS_DIR = Path(os.environ.get("REPORTS_DIR", "reports"))

VIEWPORTS = {"desktop": (1280, 800), "mobile": (390, 844)}


def make_driver(width, height):
    options = webdriver.ChromeOptions()
    #options.add_argument("--headless=new")
    options.add_argument(f"--window-size={width},{height}")
    options.add_argument("--hide-scrollbars")
    options.add_argument("--force-device-scale-factor=1")
    if SELENIUM_URL:
        driver = webdriver.Remote(command_executor=SELENIUM_URL, options=options)
    else:
        driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(3)
    return driver


@pytest.fixture
def base_url():
    return BASE_URL


@pytest.fixture
def driver():
    driver = make_driver(*VIEWPORTS["desktop"])
    yield driver
    driver.quit()


@pytest.fixture(params=list(VIEWPORTS), ids=list(VIEWPORTS))
def sized_driver(request):
    """Runs the test once per viewport (desktop + mobile)."""
    driver = make_driver(*VIEWPORTS[request.param])
    driver.viewport_name = request.param
    yield driver
    driver.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """When a test fails, save a screenshot so you can see what the browser saw."""
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    drv = item.funcargs.get("driver") or item.funcargs.get("sized_driver")
    if drv is not None:
        folder = REPORTS_DIR / "failures"
        folder.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c if c.isalnum() else "_" for c in item.nodeid.split("::")[-1])
        drv.save_screenshot(str(folder / f"{safe_name}.png"))


def pytest_sessionfinish(session, exitstatus):
    write_report(REPORTS_DIR / "visual")
