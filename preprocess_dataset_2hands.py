import cv2, os, joblib
import mediapipe as mp
import numpy as np

# Import feature extraction for 2 hands
from extract_features import extract_features_two_hands  

mp_hands = mp.solutions.hands

DATA_DIR = "data"
OUTPUT_FILE = "features_labels_2hands.pkl"

X = []
y = []

with mp_hands.Hands(static_image_mode=True, max_num_hands=2) as hands:
    for label in os.listdir(DATA_DIR):
        label_dir = os.path.join(DATA_DIR, label)
        if not os.path.isdir(label_dir):
            continue
        for img_file in os.listdir(label_dir):
            if not img_file.lower().endswith((".jpg",".png",".jpeg")):
                continue
            path = os.path.join(label_dir, img_file)
            img = cv2.imread(path)
            if img is None:
                continue
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = hands.process(img_rgb)
            feats = extract_features_two_hands(results)
            X.append(feats)
            y.append(label)

X = np.array(X)
y = np.array(y)

joblib.dump((X, y), OUTPUT_FILE)
print(f"✅ Saved features & labels to {OUTPUT_FILE}. Shape: {X.shape}")
