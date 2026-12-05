import sqlite3
from pathlib import Path

import pytest

from app import create_app, init_db


@pytest.fixture()
def db_path(tmp_path: Path) -> str:
    """Provide an isolated temporary SQLite database path per test."""
    return str(tmp_path / "test_coffee.db")


@pytest.fixture()
def client(db_path: str):
    """Create a Flask test client backed by a fresh SQLite database."""
    app = create_app({"TESTING": True, "DATABASE": db_path})
    return app.test_client()


def test_homepage_loads_successfully(client):
    """1. Homepage loads successfully."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Roast &amp; Rate" in response.data
    assert b"Live Coffee Leaderboard" in response.data


def test_coffee_list_api_works(client):
    """2. Coffee list API works and returns all 6 seeded coffees."""
    response = client.get("/api/coffees")
    assert response.status_code == 200
    data = response.get_json()
    assert "coffees" in data
    assert "total_votes" in data
    assert data["total_votes"] == 0
    names = [item["name"] for item in data["coffees"]]
    assert names == ["Cappuccino", "Espresso", "Latte", "Americano", "Mocha", "Cold Coffee"]
    for item in data["coffees"]:
        assert {"id", "name", "description", "image_url", "votes"} <= item.keys()


def test_voting_increases_count_by_one(client):
    """3. Voting increases the selected coffee's vote count by one."""
    list_res = client.get("/api/coffees")
    espresso = next(c for c in list_res.get_json()["coffees"] if c["name"] == "Espresso")
    initial_votes = espresso["votes"]

    vote_res = client.post(f"/api/coffees/{espresso['id']}/vote")
    assert vote_res.status_code == 200
    vote_data = vote_res.get_json()
    assert vote_data["coffee"]["votes"] == initial_votes + 1

    updated_list = client.get("/api/coffees").get_json()
    updated_espresso = next(c for c in updated_list["coffees"] if c["id"] == espresso["id"])
    assert updated_espresso["votes"] == initial_votes + 1
    assert updated_list["total_votes"] == 1


def test_invalid_coffee_id_returns_404(client):
    """4. Invalid coffee ID returns 404."""
    response = client.post("/api/coffees/99999/vote")
    assert response.status_code == 404
    data = response.get_json()
    assert "error" in data


def test_leaderboard_sorts_by_votes(client):
    """5. Leaderboard sorts coffee items by highest vote count."""
    coffees = client.get("/api/coffees").get_json()["coffees"]
    by_name = {c["name"]: c["id"] for c in coffees}

    # Give Mocha 3 votes and Latte 1 vote
    for _ in range(3):
        assert client.post(f"/api/coffees/{by_name['Mocha']}/vote").status_code == 200
    assert client.post(f"/api/coffees/{by_name['Latte']}/vote").status_code == 200

    res = client.get("/api/leaderboard")
    assert res.status_code == 200
    data = res.get_json()
    leaderboard = data["leaderboard"]
    assert data["total_votes"] == 4
    assert leaderboard[0]["name"] == "Mocha"
    assert leaderboard[0]["votes"] == 3
    assert leaderboard[1]["name"] == "Latte"
    assert leaderboard[1]["votes"] == 1


def test_vote_counts_persist_after_database_reconnection(db_path: str):
    """6. Vote counts persist after closing and reconnecting to SQLite."""
    app_one = create_app({"TESTING": True, "DATABASE": db_path})
    client_one = app_one.test_client()

    coffees = client_one.get("/api/coffees").get_json()["coffees"]
    cappuccino_id = coffees[0]["id"]
    assert client_one.post(f"/api/coffees/{cappuccino_id}/vote").status_code == 200
    assert client_one.post(f"/api/coffees/{cappuccino_id}/vote").status_code == 200

    # Create a brand new app instance & SQLite connection to the same DB file
    app_two = create_app({"TESTING": True, "DATABASE": db_path})
    client_two = app_two.test_client()
    reloaded = client_two.get("/api/coffees").get_json()["coffees"]
    cappuccino = next(c for c in reloaded if c["id"] == cappuccino_id)
    assert cappuccino["votes"] == 2


def test_database_initialization_does_not_reset_existing_votes(db_path: str):
    """7. Re-running init_db does not reset existing votes."""
    app = create_app({"TESTING": True, "DATABASE": db_path})
    client = app.test_client()

    coffees = client.get("/api/coffees").get_json()["coffees"]
    cold_coffee_id = next(c["id"] for c in coffees if c["name"] == "Cold Coffee")
    assert client.post(f"/api/coffees/{cold_coffee_id}/vote").status_code == 200

    # Re-run initialization (simulating application restart)
    init_db(db_path)

    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT votes FROM coffees WHERE id = ?",
            (cold_coffee_id,),
        ).fetchone()
    finally:
        conn.close()

    assert row is not None
    assert row[0] == 1
