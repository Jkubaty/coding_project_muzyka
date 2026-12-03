import sqlite3
from models import Track, Playlist
import json
from pathlib import Path


def get_connection(db_path: str = "music.db") -> (
        sqlite3.Connection):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

ALLOWED_SORT_COLS = {"track_id", "title", "artist", "duration_sec", "rating"}

class Database_Music():
    def __init__(self):
        self.conn = get_connection()
        self.cursor = self.conn.cursor()
        self.create_tables()
        self.migrate_playlists()
    def create_tables(self):
        DDL_Musics = """
            CREATE TABLE IF NOT EXISTS playlists (
            playlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT
        );
        """
        DDL_MUSIC_TRACK = """
            CREATE TABLE IF NOT EXISTS playlist_tracks (
            track_id INTEGER PRIMARY KEY AUTOINCREMENT,
            playlist_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            artist TEXT NOT NULL,
            duration_sec INTEGER CHECK (duration_sec > 0),
            rating INTEGER CHECK (rating BETWEEN 1 AND 5),
            FOREIGN KEY (playlist_id) REFERENCES playlists(playlist_id) ON DELETE CASCADE
            );
            """
        self.conn.execute(DDL_Musics)
        self.conn.execute(DDL_MUSIC_TRACK)

    #def test(self, title: str):
     #   Po_nazwie = """
      #  SELECT * from playlist_tracks WHERE title = ?;
       # """
        #wynik = self.conn.execute(Po_nazwie, (title,)).fetchone()
        #return wynik
    def displaywithtimeinmins(self):
        query = """
            SELECT
                t.track_id,
                p.name AS playlist,
                t.title,
                t.artist,
                ROUND(t.duration_sec / 60.0, 2) AS duration_min,
                t.rating
            FROM playlist_tracks AS t
            JOIN playlists AS p ON p.playlist_id = t.playlist_id
            ORDER BY p.name, t.track_id;
        """
        rows = self.conn.execute(query).fetchall()

        for row in rows:
            print(f"{row['track_id']:>3} | {row['playlist']:<15} | "
                  f"{row['title']:<25} | {row['artist']:<20} | "
                  f"{row['duration_min']:>6} min | {row['rating']}★")
        return rows

    def save_playlists(self, name: str, descrition: str, tracks: list[dict]) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO playlists (name, description) VALUES (?, ?);",
          (name, descrition)
            )
            playlist_id: int = cur.lastrowid
            payload = [
                (playlist_id, track["title"], track["artist"], track["duration_seconds"], track["rating"])
                for track in tracks
            ]
            self.conn.executemany(
                """INSERT INTO playlist_tracks (playlist_id, title, artist, duration_sec, rating)
                VALUES (?, ?, ?, ?, ?);""",
                payload
            )
            return playlist_id

    def migrate_playlists(self) -> None:
        path = Path("src/data/playlists.json")
        count = self.conn.execute(
            "SELECT COUNT(*) FROM playlists;"
        ).fetchone()[0]
        print("Liczba playlist:", count)
        print("Czy JSON istnieje:", path.exists())
        if count == 0 and path.exists():
            with open(path, "r", encoding="utf-8") as file:
                playlists = json.load(file)
            tracks = []
            for item in playlists:
                track_data = {
                    "track_id": item["id"],
                    "title": item["title"],
                    "artist": item["author"],
                    "duration_seconds": item["duration"],
                    "rating": 5
                }
                if isinstance(track_data["duration_seconds"], str):
                    minutes, seconds = track_data["duration_seconds"].split(":")
                    track_data["duration_seconds"] = int(minutes) * 60 + int(seconds)

                tracks.append(Track.from_dict(track_data))

            playlist = Playlist(1, "Playlista", tracks)
            self.save_playlists(
                playlist.name,
                None,
                [track.to_dict() for track in playlist.tracks]
            )
            path.rename(path.with_suffix(".json.bak"))

    def get_playlist_statistics(self, min_tracks: int = 0) -> list[dict]:
        sql = """
            SELECT
                p.playlist_id,
                p.name,
                COUNT(pt.track_id) AS tracks_count,
                COALESCE(SUM(pt.duration_sec), 0) AS total_duration,
                COALESCE(AVG(pt.rating), 0) AS average_rating
            FROM playlists AS p
            LEFT JOIN playlist_tracks AS pt
                ON p.playlist_id = pt.playlist_id
            GROUP BY p.playlist_id, p.name
            HAVING COUNT(pt.track_id) >= ?
            ORDER BY p.playlist_id;
        """

        rows = self.conn.execute(sql, (min_tracks,)).fetchall()
        return [dict(row) for row in rows]

    def get_playlist_rating_statistics(self) -> list[dict]:
        sql = """
            SELECT
                p.playlist_id,
                p.name,
                COUNT(pt.track_id) AS tracks_count,
                COALESCE(AVG(pt.rating), 0) AS average_rating
            FROM playlists AS p
            LEFT JOIN playlist_tracks AS pt
                ON p.playlist_id = pt.playlist_id
            GROUP BY p.playlist_id, p.name
            HAVING COUNT(pt.track_id) > 0
            ORDER BY average_rating DESC;
        """

        rows = self.conn.execute(sql).fetchall()
        return [dict(row) for row in rows]

    def search_tracks_safe(
            self,
            phrase: str,
            sort_by: str = "track_id",
    ) -> list[sqlite3.Row]:
        if sort_by not in ALLOWED_SORT_COLS:
            raise ValueError(f"Niedozwolona kolumna sortowania: {sort_by}")
        sql = (
            "SELECT track_id, title, artist, duration_sec, rating "
            "FROM playlist_tracks "
            "WHERE title LIKE :pattern OR artist LIKE :pattern "
            f"ORDER BY {sort_by} ASC;"
        )
        params = {"pattern": f"%{phrase}%"}
        return self.conn.execute(sql, params).fetchall()
    def search_by_rating(self, rate: int):
        searching_rating = (
            "SELECT title, artist, duration_sec, rating"
            "FROM playlist_tracks"
            "WHERE rating LIKE :rate "
            "ORDER BY title ASC"
        )
        cursor = self.conn.execute(searching_rating, {rate: int})
        return cursor.fetchall()

asd=Database_Music()

