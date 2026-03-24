"""
models.py - Core OOP data models for the Library Management System.

Classes:
    Book       — Represents a book in the library.
    User       — Represents a registered library user.
    Transaction — Represents a borrow/return transaction.
"""

from datetime import datetime, timedelta
from enum import Enum


class TransactionStatus(Enum):
    """Enum representing the status of a book transaction."""
    BORROWED = "BORROWED"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"


class Book:
    """Represents a book in the library catalogue."""

    _id_counter = 0  # auto-increment ID

    def __init__(self, title: str, author: str, isbn: str,
                 total_copies: int = 1, available_copies: int | None = None,
                 book_id: int | None = None):
        if book_id is not None:
            self.book_id = book_id
            Book._id_counter = max(Book._id_counter, book_id)
        else:
            Book._id_counter += 1
            self.book_id = Book._id_counter

        self.title = title
        self.author = author
        self.isbn = isbn
        self.total_copies = total_copies
        self.available_copies = available_copies if available_copies is not None else total_copies

    # ── Serialisation ────────────────────────────────────────────────
    def to_dict(self) -> dict:
        """Convert the book to a dictionary for CSV storage."""
        return {
            "book_id": self.book_id,
            "title": self.title,
            "author": self.author,
            "isbn": self.isbn,
            "total_copies": self.total_copies,
            "available_copies": self.available_copies,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Book":
        """Create a Book instance from a dictionary (CSV row)."""
        return cls(
            title=data["title"],
            author=data["author"],
            isbn=data["isbn"],
            total_copies=int(data["total_copies"]),
            available_copies=int(data["available_copies"]),
            book_id=int(data["book_id"]),
        )

    def __repr__(self) -> str:
        return (f"Book(id={self.book_id}, title='{self.title}', "
                f"author='{self.author}', available={self.available_copies}/{self.total_copies})")


class User:
    """Represents a registered library user."""

    _id_counter = 0

    def __init__(self, name: str, email: str, phone: str = "",
                 user_id: int | None = None):
        if user_id is not None:
            self.user_id = user_id
            User._id_counter = max(User._id_counter, user_id)
        else:
            User._id_counter += 1
            self.user_id = User._id_counter

        self.name = name
        self.email = email
        self.phone = phone

    # ── Serialisation ────────────────────────────────────────────────
    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            name=data["name"],
            email=data["email"],
            phone=data.get("phone", ""),
            user_id=int(data["user_id"]),
        )

    def __repr__(self) -> str:
        return f"User(id={self.user_id}, name='{self.name}', email='{self.email}')"


class Transaction:
    """Represents a borrow / return transaction."""

    _id_counter = 0
    DEFAULT_LOAN_DAYS = 14

    def __init__(self, book_id: int, user_id: int,
                 borrow_date: str | None = None,
                 due_date: str | None = None,
                 return_date: str = "",
                 status: str = TransactionStatus.BORROWED.value,
                 transaction_id: int | None = None):
        if transaction_id is not None:
            self.transaction_id = transaction_id
            Transaction._id_counter = max(Transaction._id_counter, transaction_id)
        else:
            Transaction._id_counter += 1
            self.transaction_id = Transaction._id_counter

        self.book_id = book_id
        self.user_id = user_id

        now = datetime.now()
        self.borrow_date = borrow_date or now.strftime("%Y-%m-%d")
        self.due_date = due_date or (now + timedelta(days=self.DEFAULT_LOAN_DAYS)).strftime("%Y-%m-%d")
        self.return_date = return_date
        self.status = status

    # ── Helpers ───────────────────────────────────────────────────────
    def mark_returned(self) -> None:
        """Mark the transaction as returned."""
        self.return_date = datetime.now().strftime("%Y-%m-%d")
        self.status = TransactionStatus.RETURNED.value

    def is_overdue(self) -> bool:
        """Check if the book is overdue."""
        if self.status == TransactionStatus.RETURNED.value:
            return False
        return datetime.strptime(self.due_date, "%Y-%m-%d").date() < datetime.now().date()

    def refresh_status(self) -> None:
        """Update status to OVERDUE if applicable."""
        if self.status == TransactionStatus.BORROWED.value and self.is_overdue():
            self.status = TransactionStatus.OVERDUE.value

    # ── Serialisation ────────────────────────────────────────────────
    def to_dict(self) -> dict:
        return {
            "transaction_id": self.transaction_id,
            "book_id": self.book_id,
            "user_id": self.user_id,
            "borrow_date": self.borrow_date,
            "due_date": self.due_date,
            "return_date": self.return_date,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        return cls(
            book_id=int(data["book_id"]),
            user_id=int(data["user_id"]),
            borrow_date=data["borrow_date"],
            due_date=data["due_date"],
            return_date=data.get("return_date", ""),
            status=data.get("status", TransactionStatus.BORROWED.value),
            transaction_id=int(data["transaction_id"]),
        )

    def __repr__(self) -> str:
        return (f"Transaction(id={self.transaction_id}, book={self.book_id}, "
                f"user={self.user_id}, status={self.status})")
