"""
Book Library REST API built with Flask and SQLite (sqlite3).

Endpoints:
    GET    /books       - List all books
    GET    /books/<id>  - Get a single book by ID
    POST   /books       - Create a new book
    PUT    /books/<id>  - Update an existing book
    DELETE /books/<id>  - Delete a book by ID
"""

import os
import sqlite3
from typing import Any, Dict, Optional, Tuple

from flask import Flask, jsonify, request

DEFAULT_DB_PATH = os.environ.get("LIBRARY_DB_PATH", "library.db")


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection configured to return dictionary-like rows."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    """Create the books table if it does not already exist."""
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL
            )
            """
        )
        conn.commit()


def validate_book_payload(data: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """
    Validate JSON payload for creating or updating a book.

    Requirements:
        - Payload must be a JSON object
        - 'title' and 'author' are required non-empty strings
        - 'year' is required and must be a valid integer (booleans rejected)

    Returns:
        (cleaned_data, None) on success, or (None, error_message) on failure.
    """
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object."

    title = data.get("title")
    author = data.get("author")
    year = data.get("year")

    if not isinstance(title, str) or not title.strip():
        return None, "Field 'title' is required and must be a non-empty string."

    if not isinstance(author, str) or not author.strip():
        return None, "Field 'author' is required and must be a non-empty string."

    # Reject bool because isinstance(True, int) is True in Python
    if isinstance(year, bool) or not isinstance(year, int):
        return None, "Field 'year' is required and must be a number (integer)."

    return {
        "title": title.strip(),
        "author": author.strip(),
        "year": year,
    }, None


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert a sqlite3.Row object into a JSON-serializable dictionary."""
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "year": row["year"],
    }


def create_app(db_path: str = DEFAULT_DB_PATH) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    init_db(db_path)

    @app.route("/books", methods=["GET"])
    def get_books():
        """Return all books ordered by ID."""
        with get_db_connection(app.config["DB_PATH"]) as conn:
            rows = conn.execute("SELECT id, title, author, year FROM books ORDER BY id").fetchall()
        return jsonify([row_to_dict(row) for row in rows]), 200

    @app.route("/books/<int:book_id>", methods=["GET"])
    def get_book(book_id: int):
        """Return a single book by ID, or 404 if not found."""
        with get_db_connection(app.config["DB_PATH"]) as conn:
            row = conn.execute(
                "SELECT id, title, author, year FROM books WHERE id = ?",
                (book_id,),
            ).fetchone()
        if row is None:
            return jsonify({"error": f"Book with id {book_id} not found."}), 404
        return jsonify(row_to_dict(row)), 200

    @app.route("/books", methods=["POST"])
    def create_book():
        """Create a new book after validating the JSON payload."""
        data = request.get_json(silent=True)
        cleaned, error = validate_book_payload(data)
        if error:
            return jsonify({"error": error}), 400

        with get_db_connection(app.config["DB_PATH"]) as conn:
            cursor = conn.execute(
                "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
                (cleaned["title"], cleaned["author"], cleaned["year"]),
            )
            conn.commit()
            new_id = cursor.lastrowid
            row = conn.execute(
                "SELECT id, title, author, year FROM books WHERE id = ?",
                (new_id,),
            ).fetchone()

        return jsonify(row_to_dict(row)), 201

    @app.route("/books/<int:book_id>", methods=["PUT"])
    def update_book(book_id: int):
        """Update an existing book by ID."""
        data = request.get_json(silent=True)
        cleaned, error = validate_book_payload(data)
        if error:
            return jsonify({"error": error}), 400

        with get_db_connection(app.config["DB_PATH"]) as conn:
            existing = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                return jsonify({"error": f"Book with id {book_id} not found."}), 404

            conn.execute(
                "UPDATE books SET title = ?, author = ?, year = ? WHERE id = ?",
                (cleaned["title"], cleaned["author"], cleaned["year"], book_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT id, title, author, year FROM books WHERE id = ?",
                (book_id,),
            ).fetchone()

        return jsonify(row_to_dict(row)), 200

    @app.route("/books/<int:book_id>", methods=["DELETE"])
    def delete_book(book_id: int):
        """Delete a book by ID, or return 404 if not found."""
        with get_db_connection(app.config["DB_PATH"]) as conn:
            existing = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
            if existing is None:
                return jsonify({"error": f"Book with id {book_id} not found."}), 404

            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()

        return jsonify({"message": f"Book with id {book_id} deleted successfully."}), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
