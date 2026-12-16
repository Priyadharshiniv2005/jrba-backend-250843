# AI-assisted: API tests drafted with AI guidance, using Flask test client + pytest.
import os
import sqlite3

import pytest

import app as appmod


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
SEED_PATH = os.path.join(BASE_DIR, "seed.sql")
API_KEY = "test-key"


# AI-assisted: fresh seeded test database per test to avoid touching library.db.
@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_library.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(open(SCHEMA_PATH, "r", encoding="utf-8").read())
    conn.executescript(open(SEED_PATH, "r", encoding="utf-8").read())
    conn.commit()
    conn.close()

    # Point the app at the isolated temp DB and test API key (no app code changes).
    monkeypatch.setattr(appmod, "DB_PATH", str(db_path))
    monkeypatch.setenv("LIBRARY_API_KEY", API_KEY)
    appmod.app.config["TESTING"] = True
    with appmod.app.test_client() as test_client:
        yield test_client


def auth():
    return {"X-API-Key": API_KEY}


def test_health_returns_200(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_get_books_returns_10_books(client):
    resp = client.get("/books")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 10
    assert len(data["books"]) == 10


def test_get_books_with_category_filter(client):
    resp = client.get("/books?category=Tamil")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 3
    assert all(book["category"] == "Tamil" for book in data["books"])


def test_get_book_999_returns_404(client):
    resp = client.get("/books/999")
    assert resp.status_code == 404
    assert resp.get_json() == {"error": "Book not found"}


def test_post_books_without_api_key_returns_401(client):
    resp = client.post(
        "/books",
        json={"title": "New Book", "author": "Author", "category": "Fiction", "copies": 1},
    )
    assert resp.status_code == 401
    assert resp.get_json() == {"error": "Invalid or missing API key"}


def test_invalid_book_data_returns_400(client):
    resp = client.post(
        "/books",
        json={"title": "", "author": "Author", "category": "Unknown", "copies": -1},
        headers=auth(),
    )
    assert resp.status_code == 400
    body = resp.get_json()
    assert body["error"] == "Validation failed"
    assert "title" in body["details"]
    assert "category" in body["details"]
    assert "copies" in body["details"]


# AI-assisted: regression test for category validation with unhashable/invalid types.
def test_invalid_category_types_return_400_not_500(client):
    base = {"title": "T", "author": "A", "copies": 1}
    for bad_category in [["Fiction"], {"name": "Fiction"}, 123, None, True]:
        resp = client.post(
            "/books",
            json={**base, "category": bad_category},
            headers=auth(),
        )
        assert resp.status_code == 400
        body = resp.get_json()
        assert body["error"] == "Validation failed"
        assert "category" in body["details"]


# AI-assisted: regression test for malformed JSON handling on write endpoints.
def test_malformed_json_returns_400_on_write_endpoints(client):
    headers = {**auth(), "Content-Type": "application/json"}
    cases = [
        ("post", "/books"),
        ("put", "/books/1"),
        ("post", "/loans"),
        ("post", "/loans/1/return"),
    ]
    for method, path in cases:
        resp = getattr(client, method)(path, data="{bad", headers=headers)
        assert resp.status_code == 400
        assert resp.get_json() == {"error": "Request body must be JSON"}


def test_successful_book_creation_returns_201(client):
    payload = {"title": "New Book", "author": "Someone", "category": "Science", "copies": 2}
    resp = client.post("/books", json=payload, headers=auth())
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["id"] == 11
    assert body["title"] == "New Book"
    assert body["author"] == "Someone"
    assert body["category"] == "Science"
    assert body["copies"] == 2
    assert body["available"] == 2


def test_successful_book_borrowing_returns_201(client):
    resp = client.post(
        "/loans",
        json={"book_id": 2, "member_id": 3, "borrowed_on": "2026-12-16"},
        headers=auth(),
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["book_id"] == 2
    assert body["member_id"] == 3
    assert body["borrowed_on"] == "2026-12-16"
    assert body["due_on"] == "2026-12-30"  # 14-day loan period from loans.py
    assert body["returned_on"] is None
    assert body["fine"] == 0
    assert isinstance(body["id"], int)


def test_borrowing_unavailable_book_returns_409(client):
    # Book 7 (The Guide) has 1 copy and an active loan (loan 5) in seed data.
    resp = client.post(
        "/loans",
        json={"book_id": 7, "member_id": 4, "borrowed_on": "2026-12-16"},
        headers=auth(),
    )
    assert resp.status_code == 409
    assert resp.get_json() == {"error": "No copies available"}


def test_successful_book_return_with_correct_fine(client):
    # Loan 3 is active? No, loan 3 is returned in seed. Loan 5 is active (book 7, member 3, due 2026-11-19).
    resp = client.post(
        "/loans/5/return",
        json={"returned_on": "2026-11-24"},
        headers=auth(),
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["id"] == 5
    assert body["returned_on"] == "2026-11-24"
    assert body["fine"] == 10  # 5 days late * 2 rupees/day


def test_duplicate_book_return_returns_409(client):
    # Loan 1 is already returned in seed data.
    resp = client.post(
        "/loans/1/return",
        json={"returned_on": "2026-10-20"},
        headers=auth(),
    )
    assert resp.status_code == 409
    assert resp.get_json() == {"error": "Loan already returned"}


def test_member_summary_returns_correct_values(client):
    # Member 1 (Arun Kumar): loan 1 returned, loan 2 active due 2026-11-15 (overdue by 2026-12-16), no fine recorded.
    resp = client.get("/members/1/summary?today=2026-12-16")
    assert resp.status_code == 200
    assert resp.get_json() == {
        "member_id": 1,
        "name": "Arun Kumar",
        "active_loans": 1,
        "overdue_loans": 1,
        "total_fine": 0,
    }


def test_missing_member_returns_404(client):
    resp = client.get("/members/999/summary")
    assert resp.status_code == 404
    assert resp.get_json() == {"error": "Member not found"}


def test_maximum_borrowing_limit_returns_409(client):
    # Member 1 already has 1 active loan (loan 2). Add 2 more, then a 4th should fail.
    r1 = client.post("/loans", json={"book_id": 2, "member_id": 1, "borrowed_on": "2026-12-16"}, headers=auth())
    assert r1.status_code == 201
    r2 = client.post("/loans", json={"book_id": 3, "member_id": 1, "borrowed_on": "2026-12-16"}, headers=auth())
    assert r2.status_code == 201
    resp = client.post("/loans", json={"book_id": 6, "member_id": 1, "borrowed_on": "2026-12-16"}, headers=auth())
    assert resp.status_code == 409
    assert resp.get_json() == {"error": "Member already has 3 books on loan"}
