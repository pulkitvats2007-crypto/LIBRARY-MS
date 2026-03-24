"""
app.py - Flask REST API for the Library Management System.

Serves the interactive frontend and exposes JSON endpoints
that delegate to the existing Library business-logic layer.
"""

from flask import Flask, jsonify, request, send_from_directory
from library import Library

app = Flask(__name__, static_folder="static", static_url_path="")
lib = Library()


# ── Static frontend ─────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("static", "index.html")


# ── Books API ────────────────────────────────────────────────────────

@app.route("/api/books", methods=["GET"])
def get_books():
    query = request.args.get("q", "").strip()
    books = lib.search_books(query) if query else lib.list_books()
    return jsonify([b.to_dict() for b in books])


@app.route("/api/books", methods=["POST"])
def add_book():
    data = request.get_json(force=True)
    title = data.get("title", "").strip()
    author = data.get("author", "").strip()
    isbn = data.get("isbn", "").strip()
    copies = int(data.get("copies", 1))

    if not title or not author:
        return jsonify({"error": "Title and author are required."}), 400

    book = lib.add_book(title, author, isbn, copies)
    return jsonify(book.to_dict()), 201


@app.route("/api/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    result = lib.remove_book(book_id)
    if result:
        return jsonify({"message": "Book removed."})
    return jsonify({"error": "Cannot remove book. It may have active borrows or does not exist."}), 400


# ── Users API ────────────────────────────────────────────────────────

@app.route("/api/users", methods=["GET"])
def get_users():
    return jsonify([u.to_dict() for u in lib.list_users()])


@app.route("/api/users", methods=["POST"])
def add_user():
    data = request.get_json(force=True)
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    phone = data.get("phone", "").strip()

    if not name or not email:
        return jsonify({"error": "Name and email are required."}), 400

    user = lib.register_user(name, email, phone)
    return jsonify(user.to_dict()), 201


# ── Borrow / Return API ─────────────────────────────────────────────

@app.route("/api/borrow", methods=["POST"])
def borrow_book():
    data = request.get_json(force=True)
    book_id = int(data.get("book_id", 0))
    user_id = int(data.get("user_id", 0))

    result = lib.borrow_book(book_id, user_id)
    if isinstance(result, str):
        return jsonify({"error": result}), 400
    return jsonify(result.to_dict()), 201


@app.route("/api/return", methods=["POST"])
def return_book():
    data = request.get_json(force=True)
    transaction_id = int(data.get("transaction_id", 0))

    result = lib.return_book(transaction_id)
    if result is True:
        return jsonify({"message": "Book returned successfully."})
    return jsonify({"error": result}), 400


# ── Overdue / User Borrows ───────────────────────────────────────────

@app.route("/api/overdue", methods=["GET"])
def get_overdue():
    overdue = lib.get_overdue_transactions()
    return jsonify([{
        "transaction_id": o["transaction"].transaction_id,
        "book_id": o["transaction"].book_id,
        "user_id": o["transaction"].user_id,
        "book_title": o["book_title"],
        "user_name": o["user_name"],
        "borrow_date": o["transaction"].borrow_date,
        "due_date": o["transaction"].due_date,
        "status": o["transaction"].status,
    } for o in overdue])


@app.route("/api/users/<int:user_id>/borrows", methods=["GET"])
def get_user_borrows(user_id):
    borrows = lib.get_user_borrows(user_id)
    return jsonify([{
        "transaction_id": b["transaction"].transaction_id,
        "book_id": b["transaction"].book_id,
        "book_title": b["book_title"],
        "borrow_date": b["transaction"].borrow_date,
        "due_date": b["transaction"].due_date,
        "status": b["transaction"].status,
    } for b in borrows])


# ── Transactions list (all) ─────────────────────────────────────────

@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    """Return all transactions with book/user names resolved."""
    results = []
    for t in lib.transactions:
        t.refresh_status()
        book = lib._find_book(t.book_id)
        user = lib._find_user(t.user_id)
        results.append({
            "transaction_id": t.transaction_id,
            "book_id": t.book_id,
            "user_id": t.user_id,
            "book_title": book.title if book else "Unknown",
            "user_name": user.name if user else "Unknown",
            "borrow_date": t.borrow_date,
            "due_date": t.due_date,
            "return_date": t.return_date,
            "status": t.status,
        })
    return jsonify(results)


if __name__ == "__main__":
    import socket
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    print("\n  📚  Library Management System")
    print("  ─────────────────────────────")
    print(f"  Local:   http://localhost:5001")
    print(f"  Network: http://{local_ip}:5001")
    print("  Share the Network link with people on your WiFi!\n")
    app.run(debug=True, port=5001, host="0.0.0.0")
