from database import Database_Music, get_connection
import sqlite3

db = Database_Music()

conn = db.conn
cursor = conn.execute("SELECT playlist_id, name, description FROM playlists WHERE playlist_id = 1;")
row: sqlite3.Row = cursor.fetchone()

if row is not None:
    print(row["name"], row["description"])

try:
    conn.execute(
        """INSERT INTO playlist_tracks
        (playlist_id, title, artist, duration_sec, rating)
        VALUES (?, ?, ?, ?, ?);""",
        (9999, "Test", "Test", 120, 5)
    )
    conn.commit()
except sqlite3.IntegrityError:
    print("Klucze obce działają")

playlist_id = db.save_playlists("Testowa playlista","Opis testowy",[
        {
            "title": "Testowy utwor",
            "artist": "Testowy wykonawca",
            "duration_seconds": 180,
            "rating": 5
        }
    ]
)
cursor = conn.execute(
    "SELECT * FROM playlists WHERE playlist_id = ?;",
    (playlist_id,)
)

row = cursor.fetchone()
print(row["name"])

cursor = conn.execute(
    "SELECT * FROM playlist_tracks WHERE playlist_id = ?;",
    (playlist_id,)
)

row = cursor.fetchone()
print(row["title"], row["artist"])

conn.execute(
    "DELETE FROM playlists WHERE playlist_id = ?;",
    (playlist_id,)
)

count = conn.execute(
    "SELECT COUNT(*) FROM playlist_tracks WHERE playlist_id = ?;",
    (playlist_id,)
).fetchone()[0]

print(count)

cursor = conn.execute(
    "SELECT COUNT(*) FROM playlist_tracks;"
)

count = cursor.fetchone()[0]

print("Liczba utworów w bazie:", count)

#if db.test("Smells Like Teen Spirit"):
 #   print("Istnieje taki utwor")
#else:
#    print("Nie Istnieje taki")

db.displaywithtimeinmins()

conn.execute(
    "SELECT * FROM playlists WHERE playlist_id = ?",
    (playlist_id,)
)
conn.execute(
    f"SELECT * FROM playlists WHERE playlist_id = {playlist_id}"
)
playlist_id = db.save_playlists(
    "Autotest",
    "Test analityki",
    [
        {"title": "Test 1", "artist": "Autor A", "duration_seconds": 120, "rating": 5},
        {"title": "Test 2", "artist": "Autor B", "duration_seconds": 180, "rating": 3}
    ]
)
results = db.get_playlist_statistics(2)
playlist = next(row for row in results if row["playlist_id"] == playlist_id)

assert playlist["tracks_count"] == 2
assert playlist["total_duration"] == 300
assert playlist["average_rating"] == 4.0

rating_results = db.get_playlist_rating_statistics()
rating_playlist = next(row for row in rating_results if row["playlist_id"] == playlist_id)

assert rating_playlist["tracks_count"] == 2
assert rating_playlist["average_rating"] == 4.0

with db.conn:
    db.conn.execute("DELETE FROM playlists WHERE playlist_id = ?", (playlist_id,))

print("Dziala analityka")

try:
    db.save_playlists(
        "Test",
        "Test",
        [
            {"title": "Utwor1", "artist": "Autor", "duration_seconds": 180, "rating": 5},
            {"title": "Utwor2", "artist": "Autor", "duration_seconds": 200, "rating": 6}
        ]
    )
except sqlite3.IntegrityError:
    pass
result = db.conn.execute(
    "SELECT COUNT(*) FROM playlists WHERE name = ?",
    ("Test",)
).fetchone()[0]
print("Dziala ostatnie")