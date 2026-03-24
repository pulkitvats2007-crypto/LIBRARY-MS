"""
data_manager.py - CSV data persistence layer for the Library Management System.

Handles reading and writing of Books, Users, and Transactions to CSV files.
Auto-creates files with appropriate headers when they don't exist.
"""

import csv
import os
from models import Book, User, Transaction


class DataManager:
    """Manages CSV file I/O for all library entities."""

    # Map entity types to their CSV filenames and header fields.
    _REGISTRY = {
        Book: {
            "filename": "books.csv",
            "fields": ["book_id", "title", "author", "isbn",
                       "total_copies", "available_copies"],
        },
        User: {
            "filename": "users.csv",
            "fields": ["user_id", "name", "email", "phone"],
        },
        Transaction: {
            "filename": "transactions.csv",
            "fields": ["transaction_id", "book_id", "user_id",
                       "borrow_date", "due_date", "return_date", "status"],
        },
    }

    def __init__(self, data_dir: str = "data"):
        """
        Args:
            data_dir: Directory where CSV files will be stored.
        """
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)

    # ── Helpers ───────────────────────────────────────────────────────

    def _filepath(self, entity_cls: type) -> str:
        """Return the full file path for a given entity class."""
        return os.path.join(self.data_dir, self._REGISTRY[entity_cls]["filename"])

    def _ensure_file(self, entity_cls: type) -> None:
        """Create the CSV file with headers if it doesn't exist."""
        path = self._filepath(entity_cls)
        if not os.path.exists(path):
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self._REGISTRY[entity_cls]["fields"])
                writer.writeheader()

    # ── Public API ────────────────────────────────────────────────────

    def load(self, entity_cls: type) -> list:
        """
        Load all records from the CSV for the given entity class.

        Returns:
            A list of entity instances (Book, User, or Transaction).
        """
        self._ensure_file(entity_cls)
        path = self._filepath(entity_cls)
        entities = []
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                entities.append(entity_cls.from_dict(row))
        return entities

    def save(self, entity_cls: type, entities: list) -> None:
        """
        Overwrite the CSV for the given entity class with the provided list.

        Args:
            entity_cls: The model class (Book, User, or Transaction).
            entities:   List of instances to persist.
        """
        self._ensure_file(entity_cls)
        path = self._filepath(entity_cls)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self._REGISTRY[entity_cls]["fields"])
            writer.writeheader()
            for entity in entities:
                writer.writerow(entity.to_dict())

    def append(self, entity_cls: type, entity) -> None:
        """Append a single entity row to the CSV (avoids full rewrite)."""
        self._ensure_file(entity_cls)
        path = self._filepath(entity_cls)
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self._REGISTRY[entity_cls]["fields"])
            writer.writerow(entity.to_dict())
