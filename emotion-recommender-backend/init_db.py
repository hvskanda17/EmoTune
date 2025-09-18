import sqlite3

# Connect to database (creates it if it doesn't exist)
conn = sqlite3.connect("emotions.db")
cursor = conn.cursor()

# --- Drop old tables if they exist (for re-run convenience) ---
cursor.execute("DROP TABLE IF EXISTS songs")
cursor.execute("DROP TABLE IF EXISTS quotes")
cursor.execute("DROP TABLE IF EXISTS emotions")

# --- Create tables ---
cursor.execute("""
CREATE TABLE emotions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE
)
""")

cursor.execute("""
CREATE TABLE songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    emotion_id INTEGER,
    title TEXT,
    artist TEXT,
    url TEXT,
    FOREIGN KEY(emotion_id) REFERENCES emotions(id)
)
""")

cursor.execute("""
CREATE TABLE quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    emotion_id INTEGER,
    text TEXT,
    author TEXT,
    FOREIGN KEY(emotion_id) REFERENCES emotions(id)
)
""")

# --- Insert sample emotions ---
emotions = ['Happy', 'Sad', 'Stressed', 'Excited']
cursor.executemany("INSERT INTO emotions (name) VALUES (?)",
                   [(e,) for e in emotions])

# --- Insert sample songs ---
songs = [
    (1, 'Happy', 'Pharrell Williams', 'https://open.spotify.com/track/60nZcImufyMA1MKQY3dcCH'),
    (2, 'Someone Like You', 'Adele', 'https://open.spotify.com/track/4kflIGfjdZJW4ot2ioixTB'),
    (3, 'Weightless', 'Marconi Union', 'https://open.spotify.com/track/5Vt8lvGTiJ6zEoW1FXdFMO'),
    (4, 'Can\'t Stop the Feeling!', 'Justin Timberlake', 'https://open.spotify.com/track/6JV2JOEocMgcZxYSZelKcc')
]
cursor.executemany("""
INSERT INTO songs (emotion_id, title, artist, url) VALUES (?, ?, ?, ?)
""", songs)

# --- Insert sample quotes ---
quotes = [
    (1, 'Happiness depends upon ourselves.', 'Aristotle'),
    (2, 'This too shall pass.', 'Persian proverb'),
    (3, 'It is not stress that kills us, it is our reaction to it.', 'Hans Selye'),
    (4, 'The future belongs to those who believe in the beauty of their dreams.', 'Eleanor Roosevelt')
]
cursor.executemany("""
INSERT INTO quotes (emotion_id, text, author) VALUES (?, ?, ?)
""", quotes)

conn.commit()
conn.close()

print("✅ Database 'emotions.db' created and seeded successfully.")
