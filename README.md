# Roast & Rate — Coffee Rating Application

A full-stack Coffee Rating Application built with **Python**, **Flask**, **SQLite**, and **HTML5/CSS3/JavaScript**. Users can browse handcrafted coffee varieties, cast votes in real time, and view a live-updating leaderboard backed by persistent SQLite storage.

## Features

- **Dynamic Coffee Menu**: Loads all coffee items, descriptions, images, and live vote counts from the Flask REST API.
- **Instant Voting**: Cast votes without page reloads using the Fetch API.
- **Persistent SQLite Storage**: Votes are stored in `coffee.db` and preserved across application restarts.
- **Live Leaderboard**: Automatically re-ranks coffees from highest to lowest vote count after each vote.
- **Double-Click Protection & Error Handling**: Disables the active vote button while a request is in flight and surfaces clear loading/error states.
- **Responsive Coffee-Themed UI**: Warm espresso, caramel, cream, and white palette with hover animations and mobile support.

## Technology Stack

- **Backend**: Python, Flask
- **Database**: SQLite (`sqlite3`)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript (Fetch API, JSON)
- **Testing**: `pytest`

## Folder Structure

```text
coffee-rating-app/
├── app.py                  # Flask application, API routes, and SQLite initialization
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
├── static/
│   ├── style.css           # Coffee-themed responsive styles
│   └── script.js           # Frontend API integration and DOM updates
├── templates/
│   └── index.html          # Main application page
└── tests/
    └── test_app.py         # Automated pytest suite
```

## Installation Instructions

1. Navigate to the project directory:

```bash
cd coffee-rating-app
```

2. (Optional) Create and activate a virtual environment:

```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
# macOS / Linux
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Execution Commands

Start the Flask development server:

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## API Documentation

### `GET /`
Renders the main Coffee Rating Application page (`templates/index.html`).

### `GET /api/coffees`
Returns all coffee items ordered by `id`, along with `total_votes`.

**Response (`200 OK`)**:
```json
{
  "coffees": [
    {
      "id": 1,
      "name": "Cappuccino",
      "description": "Rich espresso topped with velvety steamed milk and a thick, creamy microfoam cap.",
      "image_url": "https://...",
      "votes": 0
    }
  ],
  "total_votes": 0
}
```

### `POST /api/coffees/<int:coffee_id>/vote`
Increments the selected coffee's vote count by `1`.

**Response (`200 OK`)**:
```json
{
  "message": "Vote recorded for Cappuccino.",
  "coffee": {
    "id": 1,
    "name": "Cappuccino",
    "description": "Rich espresso topped with velvety steamed milk and a thick, creamy microfoam cap.",
    "image_url": "https://...",
    "votes": 1
  }
}
```

**Error Responses**:
- `400 Bad Request`: Invalid coffee ID (`<= 0`).
- `404 Not Found`: Coffee ID does not exist.
- `500 Internal Server Error`: Database error.

### `GET /api/leaderboard`
Returns all coffee items sorted by highest `votes` (`ORDER BY votes DESC, id ASC`), along with `total_votes`.

**Response (`200 OK`)**:
```json
{
  "leaderboard": [
    {
      "id": 1,
      "name": "Cappuccino",
      "description": "...",
      "image_url": "https://...",
      "votes": 1
    }
  ],
  "total_votes": 1
}
```

## Database Schema

SQLite database file: `coffee.db` (created automatically on startup).

Table: `coffees`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique coffee identifier |
| `name` | `TEXT` | `NOT NULL UNIQUE` | Coffee name |
| `description` | `TEXT` | — | Short coffee description |
| `image_url` | `TEXT` | — | Image URL for the coffee card |
| `votes` | `INTEGER` | `DEFAULT 0` | Persistent vote count |

## Testing Instructions

Run the automated test suite with `pytest`:

```bash
pytest -v
```
