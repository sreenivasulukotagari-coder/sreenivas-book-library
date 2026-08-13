import os
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "books.db")
COVER_DIR = os.path.join(BASE_DIR, "static", "uploads", "covers")
BOOK_DIR = os.path.join(BASE_DIR, "static", "uploads", "books")
ALLOWED_COVERS = {"png", "jpg", "jpeg", "webp"}
ALLOWED_BOOKS = {"pdf"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

os.makedirs(COVER_DIR, exist_ok=True)
os.makedirs(BOOK_DIR, exist_ok=True)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            description TEXT,
            category TEXT,
            cover TEXT NOT NULL,
            pdf TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped

def allowed(filename, extensions):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in extensions

@app.route("/")
def index():
    conn = db()
    books = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", books=books)

@app.route("/books")
def books():
    q = request.args.get("q", "").strip()
    conn = db()
    if q:
        rows = conn.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR category LIKE ? ORDER BY id DESC",
            (f"%{q}%", f"%{q}%", f"%{q}%")
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("books.html", books=rows, q=q)

@app.route("/book/<int:book_id>")
def book_detail(book_id):
    conn = db()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()
    if not book:
        abort(404)
    return render_template("book_detail.html", book=book)

@app.route("/read/<int:book_id>")
def read_book(book_id):
    conn = db()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()
    if not book:
        abort(404)
    return render_template("reader.html", book=book)

@app.route("/download/<int:book_id>")
def download(book_id):
    conn = db()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()
    if not book:
        abort(404)
    return send_from_directory(BOOK_DIR, book["pdf"], as_attachment=True)

@app.route("/pdf/<filename>")
def serve_pdf(filename):
    return send_from_directory(BOOK_DIR, filename)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        admin_user = os.environ.get("ADMIN_USERNAME", "admin")
        admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
        if username == admin_user and password == admin_password:
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = db()
    books = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("admin.html", books=books)

@app.route("/admin/add", methods=["GET", "POST"])
@admin_required
def add_book():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        cover = request.files.get("cover")
        pdf = request.files.get("pdf")

        if not title or not author or not cover or not pdf:
            flash("Title, author, cover and PDF are required.", "error")
            return render_template("add_book.html")

        if not allowed(cover.filename, ALLOWED_COVERS):
            flash("Cover must be PNG, JPG, JPEG or WEBP.", "error")
            return render_template("add_book.html")

        if not allowed(pdf.filename, ALLOWED_BOOKS):
            flash("Only PDF books are allowed.", "error")
            return render_template("add_book.html")

        cover_name = secure_filename(cover.filename)
        pdf_name = secure_filename(pdf.filename)

        # Avoid collisions by prefixing with a timestamp-like unique value.
        import uuid
        cover_name = f"{uuid.uuid4().hex}_{cover_name}"
        pdf_name = f"{uuid.uuid4().hex}_{pdf_name}"

        cover.save(os.path.join(COVER_DIR, cover_name))
        pdf.save(os.path.join(BOOK_DIR, pdf_name))

        conn = db()
        conn.execute(
            "INSERT INTO books(title, author, description, category, cover, pdf) VALUES (?, ?, ?, ?, ?, ?)",
            (title, author, description, category, cover_name, pdf_name)
        )
        conn.commit()
        conn.close()

        flash("Book published successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_book.html")

@app.route("/admin/delete/<int:book_id>", methods=["POST"])
@admin_required
def delete_book(book_id):
    conn = db()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book:
        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
    conn.close()

    if book:
        for folder, filename in [(COVER_DIR, book["cover"]), (BOOK_DIR, book["pdf"])]:
            path = os.path.join(folder, filename)
            if os.path.exists(path):
                os.remove(path)
        flash("Book deleted.", "success")
    return redirect(url_for("admin_dashboard"))

@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404

init_db()

if __name__ == "__main__":
    app.run(debug=True)
