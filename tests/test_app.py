import copy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "activities", copy.deepcopy(app_module.activities))
    return TestClient(app_module.app)


def test_root_redirects_to_static_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    activities = response.json()
    assert "Chess Club" in activities
    assert activities["Chess Club"]["description"] == (
        "Learn strategies and compete in chess tournaments"
    )
    assert activities["Chess Club"]["participants"] == [
        "michael@mergington.edu",
        "daniel@mergington.edu",
    ]


def test_signup_adds_student_to_activity(client):
    response = client.post(
        "/activities/Basketball Team/signup",
        params={"email": "student@mergington.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Signed up student@mergington.edu for Basketball Team"
    }
    activity_response = client.get("/activities")
    assert "student@mergington.edu" in activity_response.json()["Basketball Team"][
        "participants"
    ]


@pytest.mark.parametrize(
    ("method", "path", "params", "detail"),
    [
        (
            "post",
            "/activities/Unknown Club/signup",
            {"email": "student@mergington.edu"},
            "Activity not found",
        ),
        (
            "delete",
            "/activities/Unknown Club/signup",
            {"email": "student@mergington.edu"},
            "Activity not found",
        ),
    ],
)
def test_routes_return_404_for_unknown_activity(
    client, method, path, params, detail
):
    response = getattr(client, method)(path, params=params)

    assert response.status_code == 404
    assert response.json() == {"detail": detail}


def test_signup_rejects_duplicate_student(client):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Student already signed up for this activity"
    }


def test_unregister_removes_student_from_activity(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered michael@mergington.edu from Chess Club"
    }
    activity_response = client.get("/activities")
    assert "michael@mergington.edu" not in activity_response.json()["Chess Club"][
        "participants"
    ]


def test_unregister_returns_404_for_student_not_signed_up(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "student@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Student is not signed up for this activity"
    }
