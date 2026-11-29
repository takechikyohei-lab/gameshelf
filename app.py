"""GameShelf - ゲームコレクション管理アプリ

所持ゲームの登録・進捗管理・評価ができるサーバーサイドWebアプリ。
データはSQLiteに保存される。
"""
import os
import sqlite3
from datetime import datetime

from flask import Flask, g, redirect, render_template, request, url_for

app = Flask(__name__)
DATABASE = os.path.join(os.path.dirname(__file__), "games.db")

STATUSES = ["積みゲー", "プレイ中", "クリア", "プレイ予定"]
PLATFORMS = ["Switch", "Switch 2", "PS5", "PS4", "PC", "Xbox", "スマホ", "その他"]
GENRES = ["RPG", "アクション", "アドベンチャー", "シミュレーション",
          "シューティング", "パズル", "スポーツ", "ホラー", "その他"]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            platform TEXT NOT NULL DEFAULT 'その他',
            genre TEXT NOT NULL DEFAULT 'その他',
            status TEXT NOT NULL DEFAULT '積みゲー',
            rating INTEGER NOT NULL DEFAULT 0,
            play_hours REAL NOT NULL DEFAULT 0,
            memo TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    count = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    if count == 0:
        now = datetime.now().isoformat(timespec="seconds")
        samples = [
            ("ゼルダの伝説 ティアーズ オブ ザ キングダム", "Switch", "アクション", "クリア", 5, 120.0, "祠コンプリートした", now),
            ("エルデンリング", "PS5", "RPG", "プレイ中", 4, 45.5, "ボス戦で苦戦中", now),
            ("星のカービィ ディスカバリー", "Switch", "アクション", "積みゲー", 0, 0.0, "セールで購入", now),
        ]
        db.executemany(
            "INSERT INTO games (title, platform, genre, status, rating, play_hours, memo, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            samples,
        )
    db.commit()
    db.close()


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    platform = request.args.get("platform", "")
    sort = request.args.get("sort", "new")

    sql = "SELECT * FROM games WHERE 1=1"
    params = []
    if q:
        sql += " AND title LIKE ?"
        params.append(f"%{q}%")
    if status:
        sql += " AND status = ?"
        params.append(status)
    if platform:
        sql += " AND platform = ?"
        params.append(platform)

    order = {
        "new": "id DESC",
        "rating": "rating DESC, id DESC",
        "hours": "play_hours DESC, id DESC",
        "title": "title ASC",
    }.get(sort, "id DESC")
    sql += f" ORDER BY {order}"

    games = get_db().execute(sql, params).fetchall()
    return render_template(
        "index.html", games=games, q=q, status=status, platform=platform,
        sort=sort, statuses=STATUSES, platforms=PLATFORMS,
    )


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            get_db().execute(
                "INSERT INTO games (title, platform, genre, status, rating, play_hours, memo, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    title,
                    request.form.get("platform", "その他"),
                    request.form.get("genre", "その他"),
                    request.form.get("status", "積みゲー"),
                    int(request.form.get("rating", 0) or 0),
                    float(request.form.get("play_hours", 0) or 0),
                    request.form.get("memo", "").strip(),
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            get_db().commit()
        return redirect(url_for("index"))
    return render_template("form.html", game=None, statuses=STATUSES,
                           platforms=PLATFORMS, genres=GENRES)


@app.route("/edit/<int:game_id>", methods=["GET", "POST"])
def edit(game_id):
    db = get_db()
    game = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    if game is None:
        return redirect(url_for("index"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.execute(
                "UPDATE games SET title = ?, platform = ?, genre = ?, status = ?,"
                " rating = ?, play_hours = ?, memo = ? WHERE id = ?",
                (
                    title,
                    request.form.get("platform", "その他"),
                    request.form.get("genre", "その他"),
                    request.form.get("status", "積みゲー"),
                    int(request.form.get("rating", 0) or 0),
                    float(request.form.get("play_hours", 0) or 0),
                    request.form.get("memo", "").strip(),
                    game_id,
                ),
            )
            db.commit()
        return redirect(url_for("index"))
    return render_template("form.html", game=game, statuses=STATUSES,
                           platforms=PLATFORMS, genres=GENRES)


@app.route("/delete/<int:game_id>", methods=["POST"])
def delete(game_id):
    db = get_db()
    db.execute("DELETE FROM games WHERE id = ?", (game_id,))
    db.commit()
    return redirect(url_for("index"))


@app.route("/stats")
def stats():
    db = get_db()
    games = db.execute("SELECT * FROM games").fetchall()

    # 集計はSQLではなく、取得したデータをPython側で計算する
    total = len(games)
    status_counts = {}
    platform_counts = {}
    rating_sum = 0
    rating_count = 0
    total_hours = 0.0
    cleared = 0
    for game in games:
        status_counts[game["status"]] = status_counts.get(game["status"], 0) + 1
        platform_counts[game["platform"]] = platform_counts.get(game["platform"], 0) + 1
        if game["rating"] > 0:
            rating_sum += game["rating"]
            rating_count += 1
        total_hours += game["play_hours"]
        if game["status"] == "クリア":
            cleared += 1

    by_status = [
        {"status": s, "c": c}
        for s, c in sorted(status_counts.items(), key=lambda x: -x[1])
    ]
    by_platform = [
        {"platform": p, "c": c}
        for p, c in sorted(platform_counts.items(), key=lambda x: -x[1])
    ]
    avg_rating = rating_sum / rating_count if rating_count else 0
    clear_rate = round(cleared / total * 100, 1) if total else 0
    return render_template(
        "stats.html", total=total, by_status=by_status, by_platform=by_platform,
        avg_rating=round(avg_rating, 2), total_hours=total_hours,
        cleared=cleared, clear_rate=clear_rate,
    )


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
