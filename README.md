# Chess Datable

Felix Academy is a Flask web application for browsing and updating the chess database in `chessbase.db`.

## Repository

GitHub: https://github.com/lop0002-lab/chessdatable

## Features

- Flask web interface for the existing chess database queries
- Form-based data entry for the supported tables
- Felix Academy branding with the provided logo/favicon

## Run locally

1. Install dependencies:

   `py -3 -m pip install -r requirements.txt`

2. Start the app:

   `py -3 app.py`

3. Open the local address Flask prints, usually `http://127.0.0.1:5000/`.

## Project files

- `app.py`: Flask entry point
- `chessbase.py`: database queries, insert helpers, and CLI fallback
- `templates/`: HTML templates
- `static/`: CSS and other static files
- `felixacademy.png`: Felix Academy logo and favicon
- `chessbase.db`: SQLite database