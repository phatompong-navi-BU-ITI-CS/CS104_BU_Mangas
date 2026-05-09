from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = 'bu-mangas-secret-key'
DB_PATH = Path('database.db')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript('''
    CREATE TABLE IF NOT EXISTS Categories (
        category_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS Users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE,
        phone TEXT
    );

    CREATE TABLE IF NOT EXISTS Manga (
        manga_id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category_id INTEGER NOT NULL,
        price REAL NOT NULL CHECK(price >= 0),
        stock INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(category_id) REFERENCES Categories(category_id)
    );

    CREATE TABLE IF NOT EXISTS Orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES Users(user_id)
    );

    CREATE TABLE IF NOT EXISTS Order_Items (
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        manga_id INTEGER NOT NULL,
        qty INTEGER NOT NULL CHECK(qty > 0),
        FOREIGN KEY(order_id) REFERENCES Orders(order_id),
        FOREIGN KEY(manga_id) REFERENCES Manga(manga_id)
    );
    ''')

    # Seed categories
    cur.execute('SELECT COUNT(*) FROM Categories')
    if cur.fetchone()[0] == 0:
        cur.executemany(
            'INSERT INTO Categories(name) VALUES (?)',
            [('Action',), ('Romance',), ('Fantasy',), ('Comedy',), ('Horror',)]
        )

    conn.commit()
    conn.close()


@app.route('/')
def dashboard():
    conn = get_db()
    total_manga = conn.execute('SELECT COUNT(*) FROM Manga').fetchone()[0]
    total_users = conn.execute('SELECT COUNT(*) FROM Users').fetchone()[0]
    total_orders = conn.execute('SELECT COUNT(*) FROM Orders').fetchone()[0]
    mangas = conn.execute('''
        SELECT Manga.*, Categories.name AS category_name
        FROM Manga
        JOIN Categories ON Manga.category_id = Categories.category_id
        ORDER BY manga_id DESC
    ''').fetchall()
    conn.close()
    return render_template(
        'dashboard.html',
        total_manga=total_manga,
        total_users=total_users,
        total_orders=total_orders,
        mangas=mangas
    )


@app.route('/manga/add', methods=['GET', 'POST'])
def add_manga():
    conn = get_db()
    categories = conn.execute('SELECT * FROM Categories').fetchall()

    if request.method == 'POST':
        title = request.form['title']
        category_id = request.form['category_id']
        price = request.form['price']
        stock = request.form['stock']

        conn.execute(
            'INSERT INTO Manga(title, category_id, price, stock) VALUES (?, ?, ?, ?)',
            (title, category_id, price, stock)
        )
        conn.commit()
        conn.close()
        flash('เพิ่มมังงะสำเร็จ')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('add_manga.html', categories=categories)


@app.route('/manga/edit/<int:manga_id>', methods=['GET', 'POST'])
def edit_manga(manga_id):
    conn = get_db()
    manga = conn.execute('SELECT * FROM Manga WHERE manga_id = ?', (manga_id,)).fetchone()
    categories = conn.execute('SELECT * FROM Categories').fetchall()

    if request.method == 'POST':
        conn.execute('''
            UPDATE Manga
            SET title=?, category_id=?, price=?, stock=?
            WHERE manga_id=?
        ''', (
            request.form['title'],
            request.form['category_id'],
            request.form['price'],
            request.form['stock'],
            manga_id
        ))
        conn.commit()
        conn.close()
        flash('แก้ไขข้อมูลสำเร็จ')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('edit_manga.html', manga=manga, categories=categories)


@app.route('/manga/delete/<int:manga_id>')
def delete_manga(manga_id):
    conn = get_db()
    conn.execute('DELETE FROM Manga WHERE manga_id = ?', (manga_id,))
    conn.commit()
    conn.close()
    flash('ลบข้อมูลสำเร็จ')
    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True)