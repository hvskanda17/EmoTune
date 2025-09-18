import cv2
from keras.models import model_from_json
import numpy as np

# ---- Load Model ----
with open("emotiondetector.json", "r") as json_file:
    model_json = json_file.read()
model = model_from_json(model_json)
model.load_weights("emotiondetector.h5")

haar_file = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(haar_file)

labels = {
    0: 'angry',
    1: 'disgust',
    2: 'fear',
    3: 'happy',
    4: 'neutral',
    5: 'sad',
    6: 'surprise'
}

def extract_features(image):
    feature = np.array(image)
    feature = feature.reshape(1, 48, 48, 1)
    return feature / 255.0

def detect_emotion_once():
    """
    Opens webcam once, captures one frame, detects a face
    and returns the predicted emotion as string.
    """
    webcam = cv2.VideoCapture(0)
    ret, frame = webcam.read()
    webcam.release()

    if not ret:
        return "No camera frame"

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(frame, 1.3, 5)

    for (p, q, r, s) in faces:
        image = gray[q:q + s, p:p + r]
        image = cv2.resize(image, (48, 48))
        img = extract_features(image)
        pred = model.predict(img)
        return labels[pred.argmax()]

    return "No face detected"
