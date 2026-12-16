# Database ER Diagram

This diagram matches the existing `schema.sql` schema for the Kalvi Reading Room database.

```mermaid
erDiagram
    BOOKS ||--o{ LOANS : "has"
    MEMBERS ||--o{ LOANS : "borrows"

    BOOKS {
        INTEGER id PK "PRIMARY KEY AUTOINCREMENT"
        TEXT title "NOT NULL"
        TEXT author "NOT NULL"
        TEXT category "NOT NULL"
        INTEGER copies "NOT NULL CHECK (copies >= 0)"
    }

    MEMBERS {
        INTEGER id PK "PRIMARY KEY AUTOINCREMENT"
        TEXT name "NOT NULL"
        TEXT phone UK "NOT NULL UNIQUE"
        TEXT joined_on "NOT NULL"
    }

    LOANS {
        INTEGER id PK "PRIMARY KEY AUTOINCREMENT"
        INTEGER book_id FK "NOT NULL REFERENCES books(id)"
        INTEGER member_id FK "NOT NULL REFERENCES members(id)"
        TEXT borrowed_on "NOT NULL"
        TEXT due_on "NOT NULL"
        TEXT returned_on "NULL"
        INTEGER fine "NOT NULL DEFAULT 0"
    }
```

## Notes
- `BOOKS` to `LOANS`: one-to-many (one book can appear in many loans).
- `MEMBERS` to `LOANS`: one-to-many (one member can have many loans).
- Foreign keys: `loans.book_id -> books.id`, `loans.member_id -> members.id`.
- Unique key: `members.phone`.
