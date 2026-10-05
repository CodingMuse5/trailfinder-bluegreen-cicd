import pytest

from app import create_app, search_trails, validate_feedback
from trails import TRAILS


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_health_reports_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    assert "X-App-Color" in response.headers


def test_home_lists_all_trails(client):
    html = client.get("/").get_data(as_text=True)
    assert html.count('data-testid="trail-card"') == len(TRAILS)


def test_search_is_case_insensitive():
    names = [t["name"] for t in search_trails("LAKE")]
    assert names == ["Mirror Lake Loop", "Meadow Lake Walk"]


def test_search_matches_region():
    assert {t["region"] for t in search_trails("coastline")} == {"Coastline"}


def test_difficulty_filter():
    results = search_trails(difficulty="hard")
    assert results and all(t["difficulty"] == "hard" for t in results)


def test_unknown_difficulty_is_ignored(client):
    html = client.get("/?difficulty=extreme").get_data(as_text=True)
    assert html.count('data-testid="trail-card"') == len(TRAILS)


def test_no_results_message(client):
    html = client.get("/?q=volcano").get_data(as_text=True)
    assert 'data-testid="no-results"' in html


def test_trail_detail_page(client):
    response = client.get("/trails/hidden-falls")
    assert response.status_code == 200
    assert "Hidden Falls" in response.get_data(as_text=True)


def test_unknown_trail_returns_404(client):
    assert client.get("/trails/does-not-exist").status_code == 404


@pytest.mark.parametrize(
    "form, bad_field",
    [
        ({"name": "", "email": "a@b.com", "message": "long enough text"}, "name"),
        ({"name": "Asha", "email": "not-an-email", "message": "long enough text"}, "email"),
        ({"name": "Asha", "email": "a@b.com", "message": "short"}, "message"),
    ],
)
def test_feedback_validation(form, bad_field):
    assert bad_field in validate_feedback(form)


def test_feedback_rejects_invalid_form(client):
    response = client.post("/feedback", data={"name": "", "email": "x", "message": ""})
    assert response.status_code == 400


def test_feedback_success_redirects_and_thanks(client):
    response = client.post(
        "/feedback",
        data={"name": "Asha", "email": "asha@example.com", "message": "The bridge is broken."},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Thanks Asha" in response.get_data(as_text=True)
