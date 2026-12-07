"""Smart Body Posture Recognition and Guiding System.

Reads a side-view video (or webcam), measures neck and torso inclination with
MediaPipe Pose, and sends a Telegram alert when bad posture lasts too long.

Usage:
    python posture_detection.py --input input/sample_input.mp4 --output output/sample_output.mp4
    python posture_detection.py --input 0          # webcam
"""
import argparse
import math as m
import os
import time

import cv2
import mediapipe as mp
import requests

# ---------- Settings ----------
NECK_THRESHOLD = 40        # degrees; neck inclination above this is bad posture
TORSO_THRESHOLD = 10       # degrees; torso inclination above this is bad posture
ALIGN_THRESHOLD = 100      # px; shoulder distance below this means a side view
BAD_POSTURE_SECONDS = 2    # bad posture longer than this triggers an alert
ALERT_COOLDOWN_SECONDS = 30  # minimum gap between two Telegram alerts

FONT = cv2.FONT_HERSHEY_SIMPLEX
BLUE, RED, GREEN = (255, 127, 0), (50, 50, 255), (127, 255, 0)
LIGHT_GREEN, YELLOW, PINK = (127, 233, 100), (0, 255, 255), (255, 0, 255)


def find_distance(x1, y1, x2, y2):
    return m.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def find_angle(x1, y1, x2, y2):
    """Angle in degrees between the segment (x1,y1)-(x2,y2) and the vertical axis."""
    denom = m.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2) * y1
    if denom == 0:
        return 0.0
    cos_val = max(-1.0, min(1.0, (y2 - y1) * (-y1) / denom))
    return m.degrees(m.acos(cos_val))


def send_warning():
    """Send a Telegram message. Credentials come from environment variables."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram not configured (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID).")
        return
    message = "Warning: Your posture seems incorrect. Please straighten up for better posture and comfort."
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(url, params={"chat_id": chat_id, "text": message}, timeout=10)
        print("Warning message sent." if r.status_code == 200 else "Failed to send warning.")
    except requests.RequestException as e:
        print(f"Failed to send warning: {e}")


def main():
    parser = argparse.ArgumentParser(description="Posture detection with MediaPipe")
    parser.add_argument("--input", default="input/sample_input.mp4",
                        help="video path, or 0 for webcam")
    parser.add_argument("--output", default="output/sample_output.mp4")
    args = parser.parse_args()

    source = int(args.input) if args.input.isdigit() else args.input
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise SystemExit(f"Could not open input: {args.input}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    out = cv2.VideoWriter(args.output, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    mp_pose = mp.solutions.pose
    pose = mp_pose.Pose()
    lmk = mp_pose.PoseLandmark

    good_frames = bad_frames = 0
    last_alert = 0.0

    print("Processing..")
    while cap.isOpened():
        ok, image = cap.read()
        if not ok:
            break

        result = pose.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        if result.pose_landmarks is None:
            out.write(image)  # no person detected in this frame
            continue
        lm = result.pose_landmarks.landmark

        def pt(idx):
            return int(lm[idx].x * w), int(lm[idx].y * h)

        l_sx, l_sy = pt(lmk.LEFT_SHOULDER)
        r_sx, r_sy = pt(lmk.RIGHT_SHOULDER)
        l_ex, l_ey = pt(lmk.LEFT_EAR)
        l_hx, l_hy = pt(lmk.LEFT_HIP)

        # Camera alignment check: shoulders overlap in a true side view.
        offset = find_distance(l_sx, l_sy, r_sx, r_sy)
        if offset < ALIGN_THRESHOLD:
            cv2.putText(image, f"{int(offset)} Aligned", (w - 150, 30), FONT, 0.9, GREEN, 2)
        else:
            cv2.putText(image, f"{int(offset)} Not Aligned", (w - 150, 30), FONT, 0.9, RED, 2)

        neck = find_angle(l_sx, l_sy, l_ex, l_ey)
        torso = find_angle(l_hx, l_hy, l_sx, l_sy)

        for p, c in [((l_sx, l_sy), YELLOW), ((l_ex, l_ey), YELLOW),
                     ((l_sx, l_sy - 100), YELLOW), ((r_sx, r_sy), PINK),
                     ((l_hx, l_hy), YELLOW), ((l_hx, l_hy - 100), YELLOW)]:
            cv2.circle(image, p, 7, c, -1)

        good = neck < NECK_THRESHOLD and torso < TORSO_THRESHOLD
        if good:
            good_frames, bad_frames = good_frames + 1, 0
            text_color, line_color = LIGHT_GREEN, GREEN
        else:
            good_frames, bad_frames = 0, bad_frames + 1
            text_color = line_color = RED

        cv2.putText(image, f"Neck : {int(neck)}  Torso : {int(torso)}", (10, 30), FONT, 0.9, text_color, 2)
        cv2.putText(image, str(int(neck)), (l_sx + 10, l_sy), FONT, 0.9, text_color, 2)
        cv2.putText(image, str(int(torso)), (l_hx + 10, l_hy), FONT, 0.9, text_color, 2)
        cv2.line(image, (l_sx, l_sy), (l_ex, l_ey), line_color, 4)
        cv2.line(image, (l_sx, l_sy), (l_sx, l_sy - 100), line_color, 4)
        cv2.line(image, (l_hx, l_hy), (l_sx, l_sy), line_color, 4)
        cv2.line(image, (l_hx, l_hy), (l_hx, l_hy - 100), line_color, 4)

        good_time, bad_time = good_frames / fps, bad_frames / fps
        if good_time > 0:
            cv2.putText(image, f"Good Posture Time : {good_time:.1f}s", (10, h - 20), FONT, 0.9, GREEN, 2)
        else:
            cv2.putText(image, f"Bad Posture Time : {bad_time:.1f}s", (10, h - 20), FONT, 0.9, RED, 2)

        if bad_time > BAD_POSTURE_SECONDS and time.time() - last_alert > ALERT_COOLDOWN_SECONDS:
            send_warning()
            last_alert = time.time()

        out.write(image)

    print("Finished.")
    cap.release()
    out.release()


if __name__ == "__main__":
    main()
