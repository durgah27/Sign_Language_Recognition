import numpy as np

def extract_features_two_hands(results):
    """
    Extracts 3D landmarks from 2 hands and flattens into a single vector.
    Pads missing hand with zeros if only 1 hand detected.
    """
    all_coords = []

    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            coords = np.array([[p.x, p.y, p.z] for p in handLms.landmark], dtype=np.float32)
            wrist = coords[0].copy()
            coords -= wrist
            max_xy = np.max(np.abs(coords[:, :2])) or 1.0
            coords[:, :2] /= max_xy
            max_z = np.max(np.abs(coords[:, 2])) or 1.0
            coords[:, 2] /= max_z
            all_coords.append(coords.flatten())

    # Pad missing hand
    while len(all_coords) < 2:
        all_coords.append(np.zeros(63, dtype=np.float32))

    return np.concatenate(all_coords)  # 2 hands → 126 features
