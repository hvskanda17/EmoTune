import sqlite3

def create_db():
    conn = sqlite3.connect('data.db')  # creates 'data.db' in the project folder
    c = conn.cursor()

    # --- Table for songs ---
    c.execute('''
        CREATE TABLE IF NOT EXISTS songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emotion TEXT,
            title TEXT,
            artist TEXT,
            url TEXT
        )
    ''')

    # --- Table for quotes ---
    c.execute('''
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emotion TEXT,
            text TEXT,
            author TEXT
        )
    ''')

    # --- Table for storing detected emotions ---
    c.execute('''
        CREATE TABLE IF NOT EXISTS emotions_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            emotion TEXT,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- Insert sample songs ---
    c.execute('SELECT COUNT(*) FROM songs')
    if c.fetchone()[0] == 0:
        c.executemany('INSERT INTO songs (emotion, title, artist, url) VALUES (?,?,?,?)', [
            ("Happy", "Happy", "Pharrell Williams", "https://open.spotify.com/track/60nZcImufyMA1MKQY3dcCH"),
            ("Sad", "Someone Like You", "Adele", "https://open.spotify.com/track/4kflIGfjdZJW4ot2ioixTB"),
            ("Stressed", "Weightless", "Marconi Union", "https://open.spotify.com/track/5Vt8lvGTiJ6zEoW1FXdFMO"),
            ("Excited", "Can't Stop the Feeling!", "Justin Timberlake", "https://open.spotify.com/track/6JV2JOEocMgcZxYSZelKcc")
        ])

    # --- Insert sample quotes ---
    c.execute('SELECT COUNT(*) FROM quotes')
    if c.fetchone()[0] == 0:
        c.executemany('INSERT INTO quotes (emotion, text, author) VALUES (?,?,?)', [
            ("Happy", "Happiness depends upon ourselves.", "Aristotle"),
            ("Sad", "This too shall pass.", "Persian proverb"),
            ("Stressed", "It is not stress that kills us, it is our reaction to it.", "Hans Selye"),
            ("Excited", "The future belongs to those who believe in the beauty of their dreams.", "Eleanor Roosevelt")
        ])

    conn.commit()
    conn.close()
    print("✅ Database 'data.db' created and seeded successfully.")

if __name__ == "__main__":
    create_db()
