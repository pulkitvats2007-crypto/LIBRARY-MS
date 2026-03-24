"""
library.py - Business logic layer for the Library Management System.

The Library class orchestrates all operations: managing books, users,
and borrow/return transactions, with automatic CSV persistence.
"""

from models import Book, User, Transaction, TransactionStatus
from data_manager import DataManager


class Library:
    """Central controller tying models and persistence together."""

    def __init__(self, data_dir: str = "data"):
        self.dm = DataManager(data_dir)
        self.books: list[Book] = self.dm.load(Book)
        self.users: list[User] = self.dm.load(User)
        self.transactions: list[Transaction] = self.dm.load(Transaction)
        # Refresh overdue statuses on startup
        self._refresh_overdue()

    # ── Persistence helpers ──────────────────────────────────────────

    def _save_books(self) -> None:
        self.dm.save(Book, self.books)

    def _save_users(self) -> None:
        self.dm.save(User, self.users)

    def _save_transactions(self) -> None:
        self.dm.save(Transaction, self.transactions)

    def _refresh_overdue(self) -> None:
        """Check all active transactions and mark overdue ones."""
        changed = False
        for t in self.transactions:
            if t.status == TransactionStatus.BORROWED.value and t.is_overdue():
                t.refresh_status()
                changed = True
        if changed:
            self._save_transactions()

    # ── Book Operations ──────────────────────────────────────────────

    def add_book(self, title: str, author: str, isbn: str, copies: int = 1) -> Book:
        """Add a new book to the catalogue."""
        book = Book(title=title, author=author, isbn=isbn, total_copies=copies)
        self.books.append(book)
        self._save_books()
        return book

    def remove_book(self, book_id: int) -> bool:
        """Remove a book by ID. Returns False if the book has active borrows."""
        book = self._find_book(book_id)
        if not book:
            return False
        # Prevent removal if any copies are currently borrowed
        if book.available_copies < book.total_copies:
            return False
        self.books = [b for b in self.books if b.book_id != book_id]
        self._save_books()
        return True

    def search_books(self, query: str) -> list[Book]:
        """Search books by title or author (case-insensitive)."""
        q = query.lower()
        return [b for b in self.books
                if q in b.title.lower() or q in b.author.lower()]

    def list_books(self) -> list[Book]:
        return list(self.books)

    def _find_book(self, book_id: int) -> Book | None:
        return next((b for b in self.books if b.book_id == book_id), None)

    # ── User Operations ──────────────────────────────────────────────

    def register_user(self, name: str, email: str, phone: str = "") -> User:
        """Register a new library user."""
        user = User(name=name, email=email, phone=phone)
        self.users.append(user)
        self._save_users()
        return user

    def list_users(self) -> list[User]:
        return list(self.users)

    def _find_user(self, user_id: int) -> User | None:
        return next((u for u in self.users if u.user_id == user_id), None)

    # ── Borrow / Return ─────────────────────────────────────────────

    def borrow_book(self, book_id: int, user_id: int) -> Transaction | str:
        """
        Borrow a book for a user.

        Returns:
            Transaction on success, or an error message string.
        """
        book = self._find_book(book_id)
        if not book:
            return "Book not found."

        user = self._find_user(user_id)
        if not user:
            return "User not found."

        if book.available_copies <= 0:
            return "No copies available for borrowing."

        # Check if user already has this book borrowed
        for t in self.transactions:
            if (t.book_id == book_id and t.user_id == user_id
                    and t.status in (TransactionStatus.BORROWED.value,
                                     TransactionStatus.OVERDUE.value)):
                return "User already has this book borrowed."

        book.available_copies -= 1
        txn = Transaction(book_id=book_id, user_id=user_id)
        self.transactions.append(txn)

        self._save_books()
        self._save_transactions()
        return txn

    def return_book(self, transaction_id: int) -> bool | str:
        """
        Return a borrowed book by transaction ID.

        Returns:
            True on success, or an error message string.
        """
        txn = next((t for t in self.transactions
                    if t.transaction_id == transaction_id), None)
        if not txn:
            return "Transaction not found."

        if txn.status == TransactionStatus.RETURNED.value:
            return "This book has already been returned."

        txn.mark_returned()
        book = self._find_book(txn.book_id)
        if book:
            book.available_copies += 1

        self._save_books()
        self._save_transactions()
        return True

    # ── Queries ──────────────────────────────────────────────────────

    def get_overdue_transactions(self) -> list[dict]:
        """Return a list of overdue transactions with book & user details."""
        self._refresh_overdue()
        results = []
        for t in self.transactions:
            if t.status == TransactionStatus.OVERDUE.value:
                book = self._find_book(t.book_id)
                user = self._find_user(t.user_id)
                results.append({
                    "transaction": t,
                    "book_title": book.title if book else "Unknown",
                    "user_name": user.name if user else "Unknown",
                })
        return results

    def get_user_borrows(self, user_id: int) -> list[dict]:
        """Return all active borrows for a given user."""
        user = self._find_user(user_id)
        if not user:
            return []
        results = []
        for t in self.transactions:
            if t.user_id == user_id and t.status in (
                    TransactionStatus.BORROWED.value,
                    TransactionStatus.OVERDUE.value):
                book = self._find_book(t.book_id)
                results.append({
                    "transaction": t,
                    "book_title": book.title if book else "Unknown",
                })
        return results
