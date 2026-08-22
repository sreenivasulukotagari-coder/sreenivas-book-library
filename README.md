# Sreenivas Books - Flask Digital Library

A simple responsive Flask website where an admin can publish PDF books with cover images.
Visitors can browse, read PDFs online and download them for free.

## 1. Install Python

Use Python 3.11 or 3.12.

## 2. Create virtual environment

Windows:
    py -m venv venv
    venv\Scripts\activate

macOS/Linux:
    python3 -m venv venv
    source venv/bin/activate

## 3. Install packages

    pip install -r requirements.txt

## 4. Run

    python app.py

Open:
    http://127.0.0.1:5000

## 5. Admin

Open:
    http://127.0.0.1:5000/admin/login

Default development credentials:
    username: admin
    password: admin123

IMPORTANT: change these before public deployment using environment variables:
    SECRET_KEY
    ADMIN_USERNAME
    ADMIN_PASSWORD

## 6. Publish a book

Admin -> Add Book -> title -> author -> category -> description -> cover -> PDF -> Publish.

## 7. Deployment

For Render:
- Build command: pip install -r requirements.txt
- Start command: gunicorn app:app
- Set SECRET_KEY, ADMIN_USERNAME and ADMIN_PASSWORD environment variables.

IMPORTANT STORAGE NOTE:
This starter uses local SQLite and local uploaded files. On many cloud platforms,
the filesystem can be ephemeral, so uploaded books may disappear after a redeploy.
For a serious public site, move the database to PostgreSQL and book/cover files to
persistent object storage (for example, an S3-compatible service).

## Project structure

    sreenivas_book_library/
    ├── app.py
    ├── requirements.txt
    ├── Procfile
    ├── runtime.txt
    ├── .env.example
    ├── README.md
    ├── templates/
    └── static/
        ├── css/
        ├── js/
        └── uploads/
            ├── books/
            └── covers/
