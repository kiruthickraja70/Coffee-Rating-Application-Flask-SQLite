import os
import sqlite3
from contextlib import closing
from typing import Any

from flask import Flask, jsonify, render_template

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "coffee.db")

DEFAULT_COFFEES = [
    (
        "Cappuccino",
        "Rich espresso topped with velvety steamed milk and a thick, creamy microfoam cap.",
        "https://images.unsplash.com/photo-1572442388796-11668a67e53d?auto=format&fit=crop&w=800&q=80",
    ),
    (
        "Espresso",
        "Bold, concentrated single-origin shot with a rich caramelized crema and intense aroma.",
        "https://images.unsplash.com/photo-1510591509098-f4fdc6d0ff04?auto=format&fit=crop&w=800&q=80",
    ),
    (
        "Latte",
        "Smooth double espresso blended with silky steamed milk and delicate latte art.",
        "https://images.unsplash.com/photo-1561882468-9110e03e0f78?auto=format&fit=crop&w=800&q=80",
    ),
    (
        "Americano",
        "Crisp espresso diluted with hot filtered water for a clean, balanced, full-bodied cup.",
        "https://images.unsplash.com/photo-1551030173-122aabc4489c?auto=format&fit=crop&w=800&q=80",
    ),
    (
        "Mocha",
        "Indulgent fusion of espresso, dark cocoa, and steamed milk finished with chocolate notes.",
        "https://images.unsplash.com/photo-1578314675249-a6910f80cc4e?auto=format&fit=crop&w=800&q=80",
    ),
    (
        "Cold Coffee",
        "Chilled brewed coffee shaken over ice with creamy milk for a refreshing pick-me-up.",
        "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=800&q=80",
    ),
]


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Create and return an SQLite connection with Row factory enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    """Create the coffees table if needed and seed default items without resetting votes."""
    with closing(get_db_connection(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS coffees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                image_url TEXT,
                votes INTEGER DEFAULT 0
            )
            """
        )
        cursor.executemany(
            """
            INSERT OR IGNORE INTO coffees (name, description, image_url, votes)
            VALUES (?, ?, ?, 0)
            """,
            DEFAULT_COFFEES,
        )
        conn.commit()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convert an SQLite coffee row into a JSON-serializable dictionary."""
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "image_url": row["image_url"],
        "votes": row["votes"],
    }


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Application factory that configures Flask, initializes SQLite, and registers routes."""
    app = Flask(__name__)
    app.config["DATABASE"] = os.environ.get("COFFEE_DB_PATH", DEFAULT_DB_PATH)

    if test_config:
        app.config.update(test_config)

    init_db(app.config["DATABASE"])

    @app.get("/")
    def index():
        """Render the Coffee Rating Application homepage."""
        return render_template("index.html")

    @app.get("/api/coffees")
    def get_coffees():
        """Return all coffee items with their current vote counts."""
        try:
            with closing(get_db_connection(app.config["DATABASE"])) as conn:
                rows = conn.execute(
                    "SELECT id, name, description, image_url, votes FROM coffees ORDER BY id ASC"
                ).fetchall()
            coffees = [_row_to_dict(row) for row in rows]
            total_votes = sum(item["votes"] for item in coffees)
            return jsonify({"coffees": coffees, "total_votes": total_votes}), 200
        except sqlite3.Error as exc:
            return jsonify({"error": "Database error while fetching coffees.", "details": str(exc)}), 500

    @app.post("/api/coffees/<int:coffee_id>/vote")
    def vote_coffee(coffee_id: int):
        """Increment the vote count for the specified coffee by one."""
        if coffee_id <= 0:
            return jsonify({"error": "Invalid coffee ID."}), 400

        try:
            with closing(get_db_connection(app.config["DATABASE"])) as conn:
                cursor = conn.cursor()
                existing = cursor.execute(
                    "SELECT id FROM coffees WHERE id = ?",
                    (coffee_id,),
                ).fetchone()
                if existing is None:
                    return jsonify({"error": f"Coffee with ID {coffee_id} not found."}), 404

                cursor.execute(
                    "UPDATE coffees SET votes = votes + 1 WHERE id = ?",
                    (coffee_id,),
                )
                conn.commit()

                updated = cursor.execute(
                    "SELECT id, name, description, image_url, votes FROM coffees WHERE id = ?",
                    (coffee_id,),
                ).fetchone()

            return jsonify(
                {
                    "message": f"Vote recorded for {updated['name']}.",
                    "coffee": _row_to_dict(updated),
                }
            ), 200
        except sqlite3.Error as exc:
            return jsonify({"error": "Database error while recording vote.", "details": str(exc)}), 500

    @app.get("/api/leaderboard")
    def get_leaderboard():
        """Return coffee items sorted by highest vote count."""
        try:
            with closing(get_db_connection(app.config["DATABASE"])) as conn:
                rows = conn.execute(
                    """
                    SELECT id, name, description, image_url, votes
                    FROM coffees
                    ORDER BY votes DESC, id ASC
                    """
                ).fetchall()
            leaderboard = [_row_to_dict(row) for row in rows]
            total_votes = sum(item["votes"] for item in leaderboard)
            return jsonify({"leaderboard": leaderboard, "total_votes": total_votes}), 200
        except sqlite3.Error as exc:
            return jsonify({"error": "Database error while fetching leaderboard.", "details": str(exc)}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
