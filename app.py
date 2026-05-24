from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, send_file, url_for

from chessbase import (
    DATABASE,
    get_query1,
    get_query2,
    get_query3,
    get_query4,
    get_query5,
    insert_row,
)


# File locations used by the web app.
BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "felixacademy.png"

# Flask application instance for the Felix Academy site.
app = Flask(__name__)
app.secret_key = "felix-academy"


# Query metadata used to drive the dashboard tiles and result tables.
QUERY_DEFINITIONS = {
    1: {
        "title": "Players with strong rapid progress",
        "description": "Non-titled players whose rapid rating exceeds blitz and who gained rating in rapid or classical play.",
        "columns": [
            "Player ID",
            "Player Name",
            "Rapid Rating",
            "Blitz Rating",
            "Classical Rating",
            "Rapid Change",
            "Classical Change",
        ],
        "loader": get_query1,
    },
    2: {
        "title": "Elite decisive games",
        "description": "IM and GM games that ended decisively with low centipawn loss for both players.",
        "columns": [
            "Game ID",
            "White Player",
            "Black Player",
            "Result",
            "White CPL",
            "Black CPL",
            "White Title",
            "Black Title",
        ],
        "loader": get_query2,
    },
    3: {
        "title": "Upsets won by White",
        "description": "Games where White won despite being rated lower.",
        "columns": ["Game ID", "White Player", "Black Player", "Result", "White Rating", "Black Rating", "Rating Difference"],
        "loader": get_query3,
    },
    4: {
        "title": "Sub-2100 winners",
        "description": "Winning players with classical ratings below 2100.",
        "columns": ["Game ID", "Winner", "Loser", "Result", "Date", "Event", "Winner Classical"],
        "loader": get_query4,
    },
    5: {
        "title": "Titled European players",
        "description": "Titled players from the selected European federations.",
        "columns": ["Player Name", "Title", "Federation"],
        "loader": get_query5,
    },
}


# Form metadata used to generate insert pages from a shared definition.
INSERT_FORMS = {
    "players": {
        "title": "Players",
        "table": "Players",
        "success": "Player record inserted.",
        "fields": [
            {"name": "PlayerID (PK)", "label": "Player ID", "type": "int", "required": True},
            {"name": "Player Name", "label": "Player name", "type": "text", "required": True},
            {"name": "FIDE ID (PK)", "label": "FIDE ID", "type": "int", "required": True},
            {"name": "FedCode (FK)", "label": "Federation code", "type": "text", "required": True},
        ],
    },
    "fide": {
        "title": "FIDE",
        "table": "FIDE",
        "success": "FIDE record inserted.",
        "fields": [
            {"name": "FIDE ID (PK)", "label": "FIDE ID", "type": "int", "required": True},
            {"name": "DOB", "label": "Date of birth", "type": "text", "required": False},
            {"name": "Classical Rating", "label": "Classical rating", "type": "int", "required": False},
            {"name": "Rapid Rating", "label": "Rapid rating", "type": "int", "required": False},
            {"name": "Blitz Rating", "label": "Blitz rating", "type": "int", "required": False},
            {"name": "Title", "label": "Title", "type": "text", "required": False},
        ],
    },
    "chess-games": {
        "title": "Chess Games",
        "table": "ChessGames",
        "success": "Chess game record inserted.",
        "fields": [
            {"name": "Game_PGN (Blob)", "label": "Game PGN", "type": "text", "required": False},
            {"name": "White Player", "label": "White player", "type": "text", "required": True},
            {"name": "Black Player", "label": "Black player", "type": "text", "required": True},
            {"name": "Result", "label": "Result", "type": "text", "required": True},
            {"name": "Move Count", "label": "Move count", "type": "int", "required": False},
            {"name": "EvaluationID (PK)", "label": "Evaluation ID", "type": "int", "required": True},
        ],
    },
    "evaluation": {
        "title": "Evaluation",
        "table": "Evaluation",
        "success": "Evaluation record inserted.",
        "fields": [
            {"name": "Game_PGN (FK)", "label": "Game PGN", "type": "text", "required": False},
            {"name": "EvaluationID (PK)", "label": "Evaluation ID", "type": "int", "required": True},
            {"name": "StockfishReview", "label": "Stockfish review", "type": "text", "required": False},
            {"name": "CentipawnLossWhite", "label": "Centipawn loss white", "type": "int", "required": False},
            {"name": "CentipawnLossBlack", "label": "Centipawn loss black", "type": "int", "required": False},
            {"name": "MoveClass", "label": "Move class", "type": "text", "required": True},
        ],
    },
    "player-game": {
        "title": "Player Game",
        "table": "PlayerGame",
        "success": "Player game record inserted.",
        "fields": [
            {"name": "PlayerID (FK)", "label": "Player ID", "type": "int", "required": True},
            {"name": "Colours", "label": "Colours", "type": "text", "required": False},
            {"name": "Result (PK)", "label": "Result key", "type": "text", "required": False},
            {"name": "WinRate", "label": "Win rate", "type": "int", "required": False},
            {"name": "Date", "label": "Date", "type": "text", "required": True},
            {"name": "Event", "label": "Event", "type": "text", "required": True},
        ],
    },
    "federation": {
        "title": "Federation",
        "table": "Federation",
        "success": "Federation record inserted.",
        "fields": [
            {"name": "FedCode (PK)", "label": "Fed code", "type": "text", "required": True},
            {"name": "Fed Quick Rating", "label": "Fed quick rating", "type": "int", "required": False},
            {"name": "Fed Standard Rating", "label": "Fed standard rating", "type": "int", "required": False},
            {"name": "Fed Quick Res", "label": "Fed quick res", "type": "text", "required": False},
            {"name": "Fed Standard Res", "label": "Fed standard res", "type": "text", "required": False},
        ],
    },
    "fide-rating-upd": {
        "title": "FIDE Rating Update",
        "table": "FIDERatingUpd",
        "success": "FIDE rating update inserted.",
        "fields": [
            {"name": "OpponentID", "label": "Opponent ID", "type": "int", "required": False},
            {"name": "PlayerID (FK)", "label": "Player ID", "type": "int", "required": True},
            {"name": "EloChangeStandard", "label": "Elo change standard", "type": "int", "required": False},
            {"name": "EloChangeQuick", "label": "Elo change quick", "type": "int", "required": False},
            {"name": "GamesPlayed", "label": "Games played", "type": "int", "required": False},
        ],
    },
    "fed-rating-upd": {
        "title": "Federation Rating Update",
        "table": "FedRatingUpd",
        "success": "Federation rating update inserted.",
        "fields": [
            {"name": "OpponentID", "label": "Opponent ID", "type": "int", "required": False},
            {"name": "PlayerID (FK)", "label": "Player ID", "type": "int", "required": True},
            {"name": "EloChangeStandardN", "label": "Elo change standard N", "type": "int", "required": False},
            {"name": "EloChangeQuickN", "label": "Elo change quick N", "type": "int", "required": False},
            {"name": "GamesPlayedN", "label": "Games played N", "type": "int", "required": False},
        ],
    },
}


# Coerce form values into the types expected by SQLite.
def clean_value(field, raw_value):
    value = raw_value.strip()
    if not value:
        if field["required"]:
            raise ValueError(f"{field['label']} is required.")
        return None

    if field["type"] == "int":
        return int(value)

    return value


@app.route("/")
def home():
    # Render the landing page with the available query and insert options.
    return render_template(
        "index.html",
        queries=QUERY_DEFINITIONS,
        inserts=INSERT_FORMS,
    )


@app.route("/query/<int:query_id>")
def query_page(query_id):
    # Resolve the selected query and run it against the database.
    definition = QUERY_DEFINITIONS.get(query_id)
    if not definition:
        abort(404)

    rows = definition["loader"]()
    return render_template(
        "query.html",
        query_id=query_id,
        definition=definition,
        rows=rows,
    )


@app.route("/insert/<form_key>", methods=["GET", "POST"])
def insert_page(form_key):
    # Build the insert form from metadata and handle submissions.
    definition = INSERT_FORMS.get(form_key)
    if not definition:
        abort(404)

    if request.method == "POST":
        values = []
        errors = []

        for field in definition["fields"]:
            try:
                values.append(clean_value(field, request.form.get(field["name"], "")))
            except ValueError as exc:
                errors.append(str(exc))

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            ok, error = insert_row(definition["table"], [field["name"] for field in definition["fields"]], values)
            if ok:
                flash(definition["success"], "success")
                return redirect(url_for("insert_page", form_key=form_key))
            flash(f"Insert failed: {error}", "error")

    return render_template(
        "insert.html",
        definition=definition,
    )


@app.route("/favicon.png")
def favicon():
    # Serve the Felix Academy logo as the site icon.
    if not LOGO_PATH.exists():
        abort(404)
    return send_file(LOGO_PATH, mimetype="image/png")


if __name__ == "__main__":
    app.run(debug=True)