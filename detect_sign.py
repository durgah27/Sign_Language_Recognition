import cv2
import numpy as np
import joblib
import collections
import mediapipe as mp
import threading
import win32com.client as wincl
import time

# TEXT-TO-SPEECH SETUP (ZIRA)

speak_engine = wincl.Dispatch("SAPI.SpVoice")
voices = speak_engine.GetVoices()
speak_engine.Voice = voices.Item(2)  # Zira Desktop (Female)

def speak(text):
    threading.Thread(target=lambda: speak_engine.Speak(text), daemon=True).start()

# LOAD MODEL

MODEL_PATH = "sign_model_two_hands.pkl"
clf = joblib.load(MODEL_PATH)

# MEDIAPIPE SETUP

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


# FEATURE EXTRACTION

def extract_features_from_landmarks(lm):
    coords = np.array([[p.x, p.y, p.z] for p in lm.landmark], dtype=np.float32)
    wrist = coords[0].copy()
    coords -= wrist
    max_xy = np.max(np.abs(coords[:, :2])) or 1.0
    coords[:, :2] /= max_xy
    max_z = np.max(np.abs(coords[:, 2])) or 1.0
    coords[:, 2] /= max_z
    return coords.flatten()  # 63 features per hand


# MAIN

def main():
    cap = cv2.VideoCapture(0)
    buffer = collections.deque(maxlen=10)

    last_confirmed = ""
    stable_start_time = None
    REQUIRED_STABLE_TIME = 0.7  # seconds required for stable gesture

    with mp_hands.Hands(
        max_num_hands=2,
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
                feats_all = []

                for lm in res.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, lm, mp_hands.HAND_CONNECTIONS)
                    feats_all.append(extract_features_from_landmarks(lm))

                # If only one hand detected, pad zeros for 2-hand model
                if len(feats_all) == 1:
                    feats_all.append(np.zeros_like(feats_all[0]))

                feats = np.concatenate(feats_all).reshape(1, -1)

                try:
                    pred = clf.predict(feats)[0]
                    buffer.append(pred)
                except Exception as e:
                    print("Model/Feature mismatch:", e)
                    feats = None

                # -------- STABILITY LOGIC --------
                if len(buffer) == buffer.maxlen:
                    counts = {}
                    for p in buffer:
                        counts[p] = counts.get(p, 0) + 1
                    current_gesture = max(counts, key=counts.get)

                    if current_gesture != last_confirmed:
                        if stable_start_time is None:
                            stable_start_time = time.time()
                        elapsed = time.time() - stable_start_time

                        if elapsed >= REQUIRED_STABLE_TIME:
                            detected_text = current_gesture
                            speak(current_gesture)
                            last_confirmed = current_gesture
                            stable_start_time = None
                        else:
                            detected_text = ""  # do not show "Detecting"
                    else:
                        stable_start_time = None
                        detected_text = last_confirmed

            else:
                buffer.clear()
                stable_start_time = None
                detected_text = "No hand"

            # Only display text if not empty
            label_text = detected_text if detected_text != "" else ""

            cv2.putText(frame, f"Detected: {label_text}", (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imshow("Sign Detection", frame)

            if cv2.waitKey(1) & 0xFF in (ord('q'), 27):
                break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
