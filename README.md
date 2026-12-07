# Smart Body Posture Recognition and Guiding System

A real-time posture detection system designed for self-service health kiosks. A camera captures a side view of the user, MediaPipe finds body landmarks, and the system measures neck and torso inclination. If bad posture lasts more than 2 seconds, it sends a warning through a Telegram bot.

This was our bachelor thesis project at Presidency University, Bengaluru (Sep 2023 – Jan 2024), built by a team of five.

## Demo

| Input | Output |
| --- | --- |
| ![Input frame](input/input_frame.png) | ![Output frame](output/output_frame.png) |

Full videos: [input](input/Input1.mp4) and [output](output/Output1.mp4).

### Telegram alert

<img src="output/telegram_alert.jpg" alt="Telegram alert" width="300">

## Why this project

Health kiosks measure parameters such as BMI and blood pressure, and those readings are less reliable when the user stands or sits badly. The system checks posture during measurement and gives the user immediate feedback to correct it.

## How it works

1. **Capture.** A camera records the user from the side.
2. **Landmark detection.** MediaPipe Pose returns body landmarks. The system uses the left ear, left shoulder, right shoulder and left hip.
3. **Alignment check.** The distance between the two shoulder points tells whether the camera has a true side view. A small distance means the shoulders overlap, so the view is aligned.
4. **Angle measurement.** The system computes two angles against a vertical axis:
   - **Neck inclination:** shoulder to ear.
   - **Torso inclination:** hip to shoulder.
5. **Classification.** A frame is bad posture when the neck angle is 40° or more, or the torso angle is 10° or more. Both thresholds were set by hand and can be changed at the top of the script.
6. **Feedback.** The screen shows the live angles, colored skeleton lines (green for good, red for bad) and a timer for time spent in each posture.
7. **Alert.** If bad posture lasts longer than 2 seconds, a Telegram message is sent.

## Tech stack

Python, OpenCV, MediaPipe, Telegram Bot API (via `requests`).

## Project structure

```
.
├── posture_detection.py   # main script
├── requirements.txt
├── .env.example           # Telegram settings template
├── input/                 # sample input video and a frame from it
└── output/                # processed output video and a frame from it
```

## Getting started

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Run on a video:

```bash
python posture_detection.py --input input/sample_input.mp4 --output output/sample_output.mp4
```

Run on a webcam:

```bash
python posture_detection.py --input 0
```

### Telegram alerts (optional)

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Get your chat ID, for example by messaging your bot and opening `https://api.telegram.org/bot<TOKEN>/getUpdates`.
3. Set both values as environment variables:

```bash
export TELEGRAM_BOT_TOKEN="your-token"
export TELEGRAM_CHAT_ID="your-chat-id"
```

Without these variables the system still runs and processes video; it only skips sending alerts. Alerts are rate-limited to one every 30 seconds.

## Configuration

These constants are at the top of `posture_detection.py`:

| Setting | Default | Meaning |
| --- | --- | --- |
| `NECK_THRESHOLD` | 40 | Neck angle (degrees) above which posture is bad |
| `TORSO_THRESHOLD` | 10 | Torso angle (degrees) above which posture is bad |
| `ALIGN_THRESHOLD` | 100 | Shoulder distance (px) below which the view counts as aligned |
| `BAD_POSTURE_SECONDS` | 2 | Time in bad posture before an alert |
| `ALERT_COOLDOWN_SECONDS` | 30 | Minimum time between alerts |

## Limitations

- It needs a clean side view. Front or angled views give wrong angles.
- Thresholds are set by intuition and have not been validated against clinical posture measurements.
- It handles one person and uses only the left side of the body.
- The alignment threshold is in pixels, so it depends on video resolution and distance from the camera.
- MediaPipe Pose assumes the person's face is visible, so performance drops when the face is covered.

## Possible improvements

- Calibrate thresholds from labeled posture data.
- Scale the alignment check with frame size or body size.
- Add a sound or on-screen alert on the kiosk itself.
- Support seated posture and a front-view mode.

## Team

- Aniket Kumar
- Digant Kumar Sahu
- Nikhil
- Arun Prakash Reddy
- Likith Sai Aditya

Guided by Mr. Sakthivel, Assistant Professor, School of Computer Science, Presidency University, Bengaluru.

## References

- Bazarevsky et al., *BlazePose: On-device Real-time Body Pose Tracking*, 2020. https://doi.org/10.48550/arXiv.2006.10204
- [MediaPipe Pose documentation](https://developers.google.com/mediapipe/solutions/vision/pose_landmarker)

## License

Add a license before publishing, for example MIT (`LICENSE` file). Delete this line afterwards.
