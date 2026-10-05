"""Functional UI tests: Selenium clicks through the site the way a real user would."""
import json
import os
import urllib.request

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select


def by_testid(testid):
    return (By.CSS_SELECTOR, f'[data-testid="{testid}"]')


def test_health_endpoint_is_the_expected_color(base_url):
    """Make sure we are testing the NEW copy (blue/green), not the live one."""
    with urllib.request.urlopen(f"{base_url}/health", timeout=5) as response:
        body = json.load(response)
    assert body["status"] == "ok"
    expected = os.environ.get("EXPECTED_COLOR")
    if expected:
        assert body["color"] == expected


def test_home_page_lists_trails(driver, base_url):
    driver.get(base_url)
    assert "TrailFinder" in driver.title
    cards = driver.find_elements(*by_testid("trail-card"))
    assert len(cards) == 8
    assert driver.find_element(*by_testid("result-count")).text == "8 trails found"


def test_search_by_keyword(driver, base_url):
    driver.get(base_url)
    box = driver.find_element(*by_testid("search-input"))
    box.send_keys("lake")
    driver.find_element(*by_testid("search-button")).click()

    names = [e.text for e in driver.find_elements(*by_testid("trail-name"))]
    assert names == ["Mirror Lake Loop", "Meadow Lake Walk"]
    # The search word stays in the box after searching.
    assert driver.find_element(*by_testid("search-input")).get_attribute("value") == "lake"


def test_search_with_no_results_shows_message(driver, base_url):
    driver.get(base_url)
    driver.find_element(*by_testid("search-input")).send_keys("volcano")
    driver.find_element(*by_testid("search-button")).click()
    assert "No trails match" in driver.find_element(*by_testid("no-results")).text


def test_filter_by_difficulty(driver, base_url):
    driver.get(base_url)
    Select(driver.find_element(*by_testid("difficulty-select"))).select_by_value("hard")
    driver.find_element(*by_testid("search-button")).click()

    badges = [e.text.lower() for e in driver.find_elements(*by_testid("trail-difficulty"))]
    assert badges, "expected at least one hard trail"
    assert set(badges) == {"hard"}


def test_open_trail_details_and_go_back(driver, base_url):
    driver.get(base_url)
    first_card = driver.find_elements(*by_testid("trail-card"))[0]
    name = first_card.find_element(*by_testid("trail-name")).text
    first_card.find_element(*by_testid("trail-link")).click()

    assert driver.find_element(*by_testid("trail-title")).text == name
    assert "km" in driver.find_element(*by_testid("trail-distance")).text

    driver.find_element(*by_testid("back-link")).click()
    assert len(driver.find_elements(*by_testid("trail-card"))) == 8


def test_feedback_form_shows_errors_for_empty_form(driver, base_url):
    driver.get(f"{base_url}/feedback")
    driver.find_element(*by_testid("feedback-submit")).click()

    for field in ("name", "email", "message"):
        assert driver.find_element(*by_testid(f"error-{field}")).is_displayed()


def test_feedback_form_success(driver, base_url):
    driver.get(base_url)
    driver.find_element(*by_testid("nav-feedback")).click()

    driver.find_element(*by_testid("feedback-name")).send_keys("Asha")
    driver.find_element(*by_testid("feedback-email")).send_keys("asha@example.com")
    driver.find_element(*by_testid("feedback-message")).send_keys("The bridge on Fern Creek is broken.")
    driver.find_element(*by_testid("feedback-submit")).click()

    assert "Thanks Asha" in driver.find_element(*by_testid("feedback-success")).text
