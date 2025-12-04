import cv2
import numpy as np
import joblib
import collections
import mediapipe as mp
import threading
import win32com.client as wincl
import time

# -------------------------
# TEXT-TO-SPEECH SETUP (ZIRA)
# -------------------------
speaker = wincl.Dispatch("SAPI.SpVoice")
voices = speaker.GetVoices()
speaker.Voice = voices.Item(2)     # <-- Zira Desktop (Female)

def speak(text):
    threading.Thread(
        target=lambda: speaker.Speak(text),
        daemon=True
    ).start()

# -------------------------
# LOAD MODEL
# -------------------------
MODEL_PATH = "sign_model.pkl"
clf = joblib.load(MODEL_PATH)

# -------------------------
# MEDIAPIPE
# -------------------------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# -------------------------
# FEATURE EXTRACTION
# -------------------------
def extract_features_from_landmarks(lm):
    coords = np.array([[p.x, p.y, p.z] for p in lm.landmark], dtype=np.float32)
    wrist = coords[0].copy()
    coords -= wrist
    max_xy = np.max(np.abs(coords[:, :2])) or 1.0
    coords[:, :2] /= max_xy
    max_z = np.max(np.abs(coords[:, 2])) or 1.0
    coords[:, 2] /= max_z
    return coords.flatten()

# -------------------------
# MAIN
# -------------------------
def main():
    cap = cv2.VideoCapture(0)
    buffer = collections.deque(maxlen=10)

    last_confirmed = ""
    stable_start_time = None
    REQUIRED_STABLE_TIME = 0.7

    with mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7
    ) as hands:

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = hands.process(rgb)

            detected_text = "No hand"

            if res.multi_hand_landmarks:
                lm = res.multi_hand_landmarks[0]
                feats = extract_features_from_landmarks(lm).reshape(1, -1)
                pred = clf.predict(feats)[0]

                buffer.append(pred)

                if len(buffer) == buffer.maxlen:
                    counts = {}
                    for p in buffer:
                        counts[p] = counts.get(p, 0) + 1
                    current_gesture = max(counts, key=counts.get)
                    detected_text = current_gesture

                    if current_gesture != last_confirmed:
                        if stable_start_time is None:
                            stable_start_time = time.time()

                        if time.time() - stable_start_time >= REQUIRED_STABLE_TIME:
                            speak(current_gesture)
                            last_confirmed = current_gesture
                            stable_start_time = None
                    else:
                        stable_start_time = None

                mp_draw.draw_landmarks(frame, lm, mp_hands.HAND_CONNECTIONS)

            else:
                buffer.clear()
                stable_start_time = None
                detected_text = "No hand"

            cv2.putText(frame, f"Detected: {detected_text}", (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            cv2.imshow("Sign Detection", frame)
            if cv2.waitKey(1) & 0xFF in (ord('q'), 27):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
