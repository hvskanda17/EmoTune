from flask import Flask, request, redirect, send_from_directory, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from flask_cors import CORS
import io
import base64
import numpy as np
import cv2
from keras.models import model_from_json

# 👇 Import the emotion detection helper
from face_emotion import detect_emotion_once

app = Flask(__name__)
CORS(app)

FRONTEND_FOLDER = r"D:\hackathon\frontEnd"   # path to your frontend folder
DB_FILE = "users.db"
CONTENT_DB_FILE = os.path.join(os.path.dirname(__file__), "data.db")

# -----------------------------
# Emotion model (lazy-loaded)
# -----------------------------
MODEL_JSON_PATH = os.path.join(os.path.dirname(__file__), '..', 'facedetectie', 'facedetectie', 'emotiondetector.json')
MODEL_WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), '..', 'facedetectie', 'facedetectie', 'emotiondetector.h5')
_emotion_model = None
_face_cascade = None

EMOTION_LABELS = {0: 'angry', 1: 'disgust', 2: 'fear', 3: 'happy', 4: 'neutral', 5: 'sad', 6: 'surprise'}

def load_emotion_model_once():
    global _emotion_model, _face_cascade
    if _emotion_model is None:
        with open(MODEL_JSON_PATH, 'r') as jf:
            model_json = jf.read()
        _emotion_model = model_from_json(model_json)
        _emotion_model.load_weights(MODEL_WEIGHTS_PATH)
    if _face_cascade is None:
        haar_file = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        _face_cascade = cv2.CascadeClassifier(haar_file)

def _preprocess_face(gray_image):
    img = cv2.resize(gray_image, (48, 48))
    img = img.astype('float32') / 255.0
    img = np.reshape(img, (1, 48, 48, 1))
    return img

def predict_emotion_from_image_bytes(image_bytes: bytes) -> str:
    load_emotion_model_once()
    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if bgr is None:
        return "neutral"
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    faces = _face_cascade.detectMultiScale(bgr, 1.3, 5)
    if len(faces) == 0:
        # fallback to center crop if face not found
        h, w = gray.shape[:2]
        sz = min(h, w)
        y0 = (h - sz) // 2
        x0 = (w - sz) // 2
        face_gray = gray[y0:y0+sz, x0:x0+sz]
    else:
        x, y, w, h = faces[0]
        face_gray = gray[y:y+h, x:x+w]
    inp = _preprocess_face(face_gray)
    preds = _emotion_model.predict(inp, verbose=0)
    idx = int(np.argmax(preds))
    return EMOTION_LABELS.get(idx, 'neutral')

# -----------------------------
# Database initialisation
# -----------------------------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def add_admin_user():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("SELECT * FROM users WHERE email = ?", ("admin@example.com",))
        if not c.fetchone():
            hashed = generate_password_hash("admin")
            c.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                ("admin", "admin@example.com", hashed)
            )
            conn.commit()
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()

init_db()
add_admin_user()

# -----------------------------
# Helper to query content database
# -----------------------------
def query_db(query, params=()):
    conn = sqlite3.connect(CONTENT_DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def normalize_emotion(emotion):
    return (emotion or "").strip().title()

# -----------------------------
# Fallback content (20 quotes & 20 songs)
# -----------------------------
FALLBACK_QUOTES = [
    {"text": "This too shall pass.", "author": "Unknown"},
    {"text": "The only way out is through.", "author": "Robert Frost"},
    {"text": "Keep going. Everything you need will come to you at the perfect time.", "author": "Unknown"},
    {"text": "No rain, no flowers.", "author": "Unknown"},
    {"text": "What we think, we become.", "author": "Buddha"},
    {"text": "Turn your wounds into wisdom.", "author": "Oprah Winfrey"},
    {"text": "Stars can’t shine without darkness.", "author": "Unknown"},
    {"text": "You are stronger than you think.", "author": "Unknown"},
    {"text": "Happiness depends upon ourselves.", "author": "Aristotle"},
    {"text": "Courage is grace under pressure.", "author": "Ernest Hemingway"},
    {"text": "Act as if what you do makes a difference. It does.", "author": "William James"},
    {"text": "It always seems impossible until it’s done.", "author": "Nelson Mandela"},
    {"text": "Feelings are much like waves; we can’t stop them from coming but we can choose which one to surf.", "author": "Jonatan Mårtensson"},
    {"text": "The best way out is always through.", "author": "Robert Frost"},
    {"text": "Be kind to yourself.", "author": "Unknown"},
    {"text": "Peace begins with a smile.", "author": "Mother Teresa"},
    {"text": "All the darkness in the world cannot extinguish the light of a single candle.", "author": "Francis of Assisi"},
    {"text": "New beginnings are often disguised as painful endings.", "author": "Lao Tzu"},
    {"text": "Where focus goes, energy flows.", "author": "Tony Robbins"},
    {"text": "You don’t have to control your thoughts; you just have to stop letting them control you.", "author": "Dan Millman"},
]

FALLBACK_SONGS = [
    {"title": "Happy", "artist": "Pharrell Williams", "url": "https://open.spotify.com/track/60nZcImufyMA1MKQY3dcCH"},
    {"title": "Stronger", "artist": "Kanye West", "url": "https://open.spotify.com/track/5xTtaWoae3wi06K5WfVUUH"},
    {"title": "Shake It Off", "artist": "Taylor Swift", "url": "https://open.spotify.com/track/5mYrXbnpP3q7RAy0jXJfpU"},
    {"title": "Don't Stop Believin'", "artist": "Journey", "url": "https://open.spotify.com/track/4bHsxqR3GMrXTxEPLuK5ue"},
    {"title": "Rise Up", "artist": "Andra Day", "url": "https://open.spotify.com/track/1qN5R1s74C2bZ4Vfqakiob"},
    {"title": "Weightless", "artist": "Marconi Union", "url": "https://open.spotify.com/track/5Vt8lvGTiJ6zEoW1FXdFMO"},
    {"title": "Lovely Day", "artist": "Bill Withers", "url": "https://open.spotify.com/track/3Z2pE5oJYdM0oQ0Xl7G2aX"},
    {"title": "Good as Hell", "artist": "Lizzo", "url": "https://open.spotify.com/track/7u7PAViPZqdoYk8Cq9Mtl2"},
    {"title": "A Sky Full of Stars", "artist": "Coldplay", "url": "https://open.spotify.com/track/2RttW7RAu5nOAfq6YFvApB"},
    {"title": "Can’t Stop the Feeling!", "artist": "Justin Timberlake", "url": "https://open.spotify.com/track/6JV2JOEocMgcZxYSZelKcc"},
    {"title": "Roar", "artist": "Katy Perry", "url": "https://open.spotify.com/track/6C7RJEIUDqKkJRZVWdkfkH"},
    {"title": "On Top of the World", "artist": "Imagine Dragons", "url": "https://open.spotify.com/track/6KuHjfXHkfnIjdmcIvt9r0"},
    {"title": "Good Life", "artist": "OneRepublic", "url": "https://open.spotify.com/track/5GorFaKkP2mLREQvhSblIg"},
    {"title": "Brave", "artist": "Sara Bareilles", "url": "https://open.spotify.com/track/6O2zU7xzIt93h2FRJeqOyk"},
    {"title": "Firework", "artist": "Katy Perry", "url": "https://open.spotify.com/track/4lCv7b86sLynZbXhfScfm2"},
    {"title": "Beautiful Day", "artist": "U2", "url": "https://open.spotify.com/track/1l9d7B8W0IHy3Gzdes5e7X"},
    {"title": "Stronger (What Doesn’t Kill You)", "artist": "Kelly Clarkson", "url": "https://open.spotify.com/track/7qEHsqek33rTcFNT9PFqLf"},
    {"title": "Here Comes The Sun", "artist": "The Beatles", "url": "https://open.spotify.com/track/6dGnYIeXmHdcikdzNNDMm2"},
    {"title": "Best Day Of My Life", "artist": "American Authors", "url": "https://open.spotify.com/track/7BqBn9nzAq8spo5e7cZ0dJ"},
    {"title": "Walking On Sunshine", "artist": "Katrina & The Waves", "url": "https://open.spotify.com/track/1x5sYLZiu9rA0vBBYwBoGL"},
]

# -----------------------------
# Frontend routes
# -----------------------------
@app.route("/")
def index():
    return send_from_directory(FRONTEND_FOLDER, "index.html")

@app.route("/<path:filename>")
def serve_frontend(filename):
    return send_from_directory(FRONTEND_FOLDER, filename)

# -----------------------------
# Custom API – 20 songs & 20 quotes for an emotion
# -----------------------------
@app.route("/api/emotion/<emotion>", methods=["GET"])
def api_emotion(emotion):
    try:
        emotion_key = normalize_emotion(emotion)
        songs = query_db("SELECT title, artist, url FROM songs WHERE emotion = ? LIMIT 20", (emotion_key,))
        quotes = query_db("SELECT text, author FROM quotes WHERE emotion = ? LIMIT 20", (emotion_key,))
        if len(songs) < 20:
            songs += FALLBACK_SONGS[:20 - len(songs)]
        if len(quotes) < 20:
            quotes += FALLBACK_QUOTES[:20 - len(quotes)]
        return jsonify({
            "emotion": emotion_key,
            "songs_count": len(songs),
            "quotes_count": len(quotes),
            "songs": songs,
            "quotes": quotes
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -----------------------------
# 🔹 Face Emotion Detection APIs
# -----------------------------
@app.route("/api/face_emotion", methods=["GET"])
def api_face_emotion():
    """
    Legacy: server-side webcam single-frame detection (if available).
    """
    emotion = detect_emotion_once()
    return jsonify({"detected_emotion": emotion})

@app.route("/api/face_emotion_image", methods=["POST"])
def api_face_emotion_image():
    """
    Accepts JSON { image: "data:image/jpeg;base64,..." } captured in the browser
    and returns the predicted emotion string.
    """
    data = request.get_json(silent=True) or {}
    data_url = data.get("image", "")
    try:
        if "," in data_url:
            base64_part = data_url.split(",", 1)[1]
        else:
            base64_part = data_url
        image_bytes = base64.b64decode(base64_part)
        emotion = predict_emotion_from_image_bytes(image_bytes)
        # normalize to Title case category the frontend uses
        mapped = {
            "angry": "Angry",
            "disgust": "Angry",
            "fear": "Stressed",
            "happy": "Happy",
            "neutral": "Relaxed",
            "sad": "Sad",
            "surprise": "Excited",
        }.get(emotion.lower(), "Relaxed")
        return jsonify({"detected_emotion": mapped})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# -----------------------------
# Signup
# -----------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm = request.form.get("confirm_password")

        if not username or not email or not password or not confirm:
            return redirect("/signup.html?error=empty")
        if password != confirm:
            return redirect("/signup.html?error=mismatch")

        hashed_password = generate_password_hash(password)
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                      (username, email, hashed_password))
            conn.commit()
            conn.close()
            return redirect("/login.html?message=signup_success")
        except sqlite3.IntegrityError:
            return redirect("/signup.html?error=exists")
    return send_from_directory(FRONTEND_FOLDER, "signup.html")

# -----------------------------
# Login
# -----------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        if not email or not password:
            return redirect("/login.html?error=empty")

        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            return redirect("/main.html")
        else:
            return redirect("/login.html?error=invalid")
    return send_from_directory(FRONTEND_FOLDER, "login.html")

# -----------------------------
# Run the app
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
# ------------------------------------------------------
# EXTRA ROUTE : Web page that shows the browser webcam feed
# ------------------------------------------------------

@app.route("/camera")
def camera_page():
    """
    Serves a simple HTML page that uses the browser's camera
    and calls the /api/face_emotion endpoint.
    """
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset='utf-8'>
        <title>Emotion Camera</title>
    </head>
    <body>
        <h1>Emotion Camera Test Page</h1>
        <video id="video" width="400" autoplay playsinline></video>
        <button id="detect">Detect Emotion</button>
        <p id="result"></p>

        <script>
        // 1️⃣ Start the webcam preview
        navigator.mediaDevices.getUserMedia({video:true})
          .then(stream => { document.getElementById('video').srcObject = stream; })
          .catch(err => console.error('Camera error:', err));

        // 2️⃣ When the button is clicked, ask the backend to run
        //     the server-side webcam detector
        document.getElementById('detect').addEventListener('click', async () => {
            const res = await fetch('/api/face_emotion');
            const data = await res.json();
            document.getElementById('result').textContent =
                'Detected emotion (server camera): ' + data.detected_emotion;
        });
        </script>
    </body>
    </html>
    """
