# video_to_images.py
import cv2, os, argparse, time

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True, help="Path to video file (mp4/avi)")
    p.add_argument("--label", required=True, help="Label name to save frames under (e.g. HELLO)")
    p.add_argument("--out_dir", default="data", help="Root data folder (default: data)")
    p.add_argument("--every", type=int, default=5, help="Save every Nth frame (default 5)")
    p.add_argument("--max_frames", type=int, default=1000, help="Max frames to save (default 1000)")
    args = p.parse_args()

    save_dir = os.path.join(args.out_dir, args.label)
    os.makedirs(save_dir, exist_ok=True)

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        print("❌ Could not open video:", args.video)
        return

    existing = len([f for f in os.listdir(save_dir) if f.lower().endswith(('.jpg','.jpeg','.png'))])
    print(f"🔁 Writing frames to {save_dir}. Already have {existing} images.")

    frame_idx = 0
    saved = 0
    start = time.time()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_idx % args.every == 0:
            ts = int(time.time()*1000)
            fname = f"{args.label}{existing+saved}{ts}.jpg"
            path = os.path.join(save_dir, fname)
            cv2.imwrite(path, frame)
            saved += 1
            if saved >= args.max_frames:
                print("✅ Reached max_frames limit.")
                break
        frame_idx += 1

    cap.release()
    elapsed = time.time() - start
    print(f"✅ Done. Saved {saved} frames to {save_dir} in {elapsed:.1f}s")

if __name__ == "__main__":
    main()