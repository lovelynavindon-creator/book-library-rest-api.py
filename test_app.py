"""
Pytest test suite for the Book Library REST API (Flask + SQLite).
Run with: pytest -v
"""

import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    """Create a Flask test client backed by a fresh temporary SQLite database."""
    db_file = tmp_path / "test_library.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_get_books_empty(client):
    """GET /books returns an empty list when the database is empty."""
    res = client.get("/books")
    assert res.status_code == 200
    assert res.get_json() == []


def test_create_and_get_book(client):
    """POST /books creates a book and GET /books/<id> retrieves it."""
    payload = {"title": "Clean Code", "author": "Robert C. Martin", "year": 2008}
    post_res = client.post("/books", json=payload)
    assert post_res.status_code == 201
    created = post_res.get_json()
    assert created["id"] == 1
    assert created["title"] == "Clean Code"
    assert created["author"] == "Robert C. Martin"
    assert created["year"] == 2008

    get_res = client.get(f"/books/{created['id']}")
    assert get_res.status_code == 200
    assert get_res.get_json() == created

    list_res = client.get("/books")
    assert list_res.status_code == 200
    assert len(list_res.get_json()) == 1


def test_create_book_invalid_input(client):
    """POST /books returns 400 when required fields are missing or year is not a number."""
    # Missing title
    res1 = client.post("/books", json={"author": "Author Name", "year": 2020})
    assert res1.status_code == 400
    assert "error" in res1.get_json()

    # Missing author
    res2 = client.post("/books", json={"title": "Some Book", "year": 2020})
    assert res2.status_code == 400
    assert "error" in res2.get_json()

    # Non-numeric year
    res3 = client.post("/books", json={"title": "Some Book", "author": "Author", "year": "abc"})
    assert res3.status_code == 400
    assert "error" in res3.get_json()

    # Boolean year (should be rejected)
    res4 = client.post("/books", json={"title": "Some Book", "author": "Author", "year": True})
    assert res4.status_code == 400
    assert "error" in res4.get_json()


def test_update_book(client):
    """PUT /books/<id> updates an existing book and returns 400 on bad input."""
    created = client.post(
        "/books",
        json={"title": "The Pragmatic Programmer", "author": "Hunt & Thomas", "year": 1999},
    ).get_json()

    update_payload = {
        "title": "The Pragmatic Programmer (20th Anniversary)",
        "author": "David Thomas & Andrew Hunt",
        "year": 2019,
    }
    put_res = client.put(f"/books/{created['id']}", json=update_payload)
    assert put_res.status_code == 200
    updated = put_res.get_json()
    assert updated["title"] == update_payload["title"]
    assert updated["year"] == 2019

    # Invalid update
    bad_put = client.put(f"/books/{created['id']}", json={"title": "", "author": "X", "year": 2020})
    assert bad_put.status_code == 400


def test_delete_book(client):
    """DELETE /books/<id> removes the book and subsequent GET returns 404."""
    created = client.post(
        "/books",
        json={"title": "Atomic Habits", "author": "James Clear", "year": 2018},
    ).get_json()

    del_res = client.delete(f"/books/{created['id']}")
    assert del_res.status_code == 200

    get_res = client.get(f"/books/{created['id']}")
    assert get_res.status_code == 404


def test_not_found_endpoints(client):
    """GET, PUT, and DELETE return 404 for a non-existent book ID."""
    assert client.get("/books/999").status_code == 404
    assert client.put("/books/999", json={"title": "X", "author": "Y", "year": 2022}).status_code == 404
    assert client.delete("/books/999").status_code == 404
