#!/usr/bin/env python3
"""
main.py - Interactive CLI for the Library Management System.

Provides a colourful, menu-driven interface for managing books, users,
and borrow/return transactions.
"""

import sys
from library import Library
from models import Transaction


# ── ANSI colour helpers ──────────────────────────────────────────────

class Style:
    HEADER  = "\033[95m"
    BLUE    = "\033[94m"
    CYAN    = "\033[96m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    RED     = "\033[91m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RESET   = "\033[0m"


def coloured(text: str, style: str) -> str:
    return f"{style}{text}{Style.RESET}"


# ── Display helpers ──────────────────────────────────────────────────

DIVIDER = coloured("─" * 60, Style.DIM)

def print_header(title: str) -> None:
    print()
    print(coloured(f"  ╔{'═' * 56}╗", Style.CYAN))
    print(coloured(f"  ║  {title:^52}  ║", Style.CYAN))
    print(coloured(f"  ╚{'═' * 56}╝", Style.CYAN))
    print()


def print_success(msg: str) -> None:
    print(coloured(f"  ✓ {msg}", Style.GREEN))


def print_error(msg: str) -> None:
    print(coloured(f"  ✗ {msg}", Style.RED))


def print_info(msg: str) -> None:
    print(coloured(f"  ℹ {msg}", Style.YELLOW))


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Print a formatted ASCII table."""
    if not rows:
        print_info("No records found.")
        return

    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))

    # Header line
    header_line = "  │ " + " │ ".join(
        coloured(h.ljust(col_widths[i]), Style.BOLD + Style.CYAN)
        for i, h in enumerate(headers)
    ) + " │"
    separator = "  ├─" + "─┼─".join("─" * w for w in col_widths) + "─┤"
    top_border = "  ┌─" + "─┬─".join("─" * w for w in col_widths) + "─┐"
    bottom_border = "  └─" + "─┴─".join("─" * w for w in col_widths) + "─┘"

    print(top_border)
    print(header_line)
    print(separator)
    for row in rows:
        line = "  │ " + " │ ".join(
            str(cell).ljust(col_widths[i]) for i, cell in enumerate(row)
        ) + " │"
        print(line)
    print(bottom_border)


def get_input(prompt: str) -> str:
    """Read user input with a styled prompt."""
    return input(coloured(f"  → {prompt}: ", Style.BLUE)).strip()


# ── Menu actions ─────────────────────────────────────────────────────

def add_book(lib: Library) -> None:
    print_header("Add a New Book")
    title = get_input("Title")
    author = get_input("Author")
    isbn = get_input("ISBN")
    copies_str = get_input("Number of copies (default 1)")
    copies = int(copies_str) if copies_str.isdigit() and int(copies_str) > 0 else 1

    book = lib.add_book(title, author, isbn, copies)
    print_success(f"Added: {book.title} (ID: {book.book_id}, Copies: {book.total_copies})")


def list_books(lib: Library) -> None:
    print_header("All Books")
    books = lib.list_books()
    headers = ["ID", "Title", "Author", "ISBN", "Available", "Total"]
    rows = [[b.book_id, b.title, b.author, b.isbn,
             b.available_copies, b.total_copies] for b in books]
    print_table(headers, rows)


def search_books(lib: Library) -> None:
    print_header("Search Books")
    query = get_input("Search by title or author")
    results = lib.search_books(query)
    if not results:
        print_info("No books matched your search.")
        return
    headers = ["ID", "Title", "Author", "ISBN", "Available", "Total"]
    rows = [[b.book_id, b.title, b.author, b.isbn,
             b.available_copies, b.total_copies] for b in results]
    print_table(headers, rows)


def register_user(lib: Library) -> None:
    print_header("Register New User")
    name = get_input("Full name")
    email = get_input("Email")
    phone = get_input("Phone (optional)")

    user = lib.register_user(name, email, phone)
    print_success(f"Registered: {user.name} (ID: {user.user_id})")


def list_users(lib: Library) -> None:
    print_header("All Users")
    users = lib.list_users()
    headers = ["ID", "Name", "Email", "Phone"]
    rows = [[u.user_id, u.name, u.email, u.phone] for u in users]
    print_table(headers, rows)


def borrow_book(lib: Library) -> None:
    print_header("Borrow a Book")
    # Show available books first
    books = [b for b in lib.list_books() if b.available_copies > 0]
    if not books:
        print_info("No books are currently available for borrowing.")
        return

    headers = ["ID", "Title", "Author", "Available"]
    rows = [[b.book_id, b.title, b.author, b.available_copies] for b in books]
    print_table(headers, rows)
    print()

    book_id_str = get_input("Book ID to borrow")
    user_id_str = get_input("User ID")

    if not book_id_str.isdigit() or not user_id_str.isdigit():
        print_error("IDs must be numbers.")
        return

    result = lib.borrow_book(int(book_id_str), int(user_id_str))
    if isinstance(result, Transaction):
        print_success(f"Book borrowed! Transaction #{result.transaction_id}")
        print_info(f"Due date: {result.due_date}")
    else:
        print_error(result)


def return_book(lib: Library) -> None:
    print_header("Return a Book")
    txn_id_str = get_input("Transaction ID")
    if not txn_id_str.isdigit():
        print_error("Transaction ID must be a number.")
        return

    result = lib.return_book(int(txn_id_str))
    if result is True:
        print_success("Book returned successfully!")
    else:
        print_error(result)


def view_overdue(lib: Library) -> None:
    print_header("Overdue Books")
    overdue = lib.get_overdue_transactions()
    if not overdue:
        print_success("No overdue books. 🎉")
        return
    headers = ["Txn ID", "Book", "User", "Due Date", "Status"]
    rows = [[o["transaction"].transaction_id,
             o["book_title"],
             o["user_name"],
             o["transaction"].due_date,
             coloured("OVERDUE", Style.RED)]
            for o in overdue]
    print_table(headers, rows)


def view_user_borrows(lib: Library) -> None:
    print_header("User's Borrowed Books")
    user_id_str = get_input("User ID")
    if not user_id_str.isdigit():
        print_error("User ID must be a number.")
        return

    borrows = lib.get_user_borrows(int(user_id_str))
    if not borrows:
        print_info("This user has no active borrows.")
        return
    headers = ["Txn ID", "Book", "Borrow Date", "Due Date", "Status"]
    rows = [[b["transaction"].transaction_id,
             b["book_title"],
             b["transaction"].borrow_date,
             b["transaction"].due_date,
             b["transaction"].status]
            for b in borrows]
    print_table(headers, rows)


# ── Main Menu ────────────────────────────────────────────────────────

MENU = f"""
{coloured('  ╔════════════════════════════════════════════════════════╗', Style.CYAN)}
{coloured('  ║', Style.CYAN)}  {coloured('📚  LIBRARY MANAGEMENT SYSTEM', Style.BOLD + Style.HEADER)}                   {coloured('║', Style.CYAN)}
{coloured('  ╠════════════════════════════════════════════════════════╣', Style.CYAN)}
{coloured('  ║', Style.CYAN)}                                                        {coloured('║', Style.CYAN)}
{coloured('  ║', Style.CYAN)}   {coloured(' 1.', Style.YELLOW)} Add Book           {coloured(' 6.', Style.YELLOW)} Borrow Book          {coloured('║', Style.CYAN)}
{coloured('  ║', Style.CYAN)}   {coloured(' 2.', Style.YELLOW)} List Books          {coloured(' 7.', Style.YELLOW)} Return Book          {coloured('║', Style.CYAN)}
{coloured('  ║', Style.CYAN)}   {coloured(' 3.', Style.YELLOW)} Search Books        {coloured(' 8.', Style.YELLOW)} View Overdue Books   {coloured('║', Style.CYAN)}
{coloured('  ║', Style.CYAN)}   {coloured(' 4.', Style.YELLOW)} Register User       {coloured(' 9.', Style.YELLOW)} User's Borrows       {coloured('║', Style.CYAN)}
{coloured('  ║', Style.CYAN)}   {coloured(' 5.', Style.YELLOW)} List Users          {coloured(' 0.', Style.YELLOW)} Exit                 {coloured('║', Style.CYAN)}
{coloured('  ║', Style.CYAN)}                                                        {coloured('║', Style.CYAN)}
{coloured('  ╚════════════════════════════════════════════════════════╝', Style.CYAN)}
"""

ACTIONS = {
    "1": add_book,
    "2": list_books,
    "3": search_books,
    "4": register_user,
    "5": list_users,
    "6": borrow_book,
    "7": return_book,
    "8": view_overdue,
    "9": view_user_borrows,
}


def main() -> None:
    lib = Library()

    while True:
        print(MENU)
        choice = get_input("Choose an option").strip()

        if choice == "0":
            print()
            print_success("Goodbye! All data has been saved. 👋")
            print()
            sys.exit(0)

        action = ACTIONS.get(choice)
        if action:
            try:
                action(lib)
            except (ValueError, KeyboardInterrupt):
                print()
                print_error("Invalid input. Please try again.")
        else:
            print_error("Invalid option. Please enter 0-9.")

        print()
        input(coloured("  Press Enter to continue...", Style.DIM))


if __name__ == "__main__":
    main()
