from __future__ import annotations

import argparse
import os
import time
from dataclasses import dataclass
from pathlib import Path

import cv2

RUNTIME_CACHE_DIR = Path(__file__).resolve().parent / ".runtime-cache"
MATPLOTLIB_CACHE_DIR = RUNTIME_CACHE_DIR / f"matplotlib-{os.getpid()}"
MATPLOTLIB_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MATPLOTLIB_CACHE_DIR))

import mediapipe as mp


mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_face_detection = mp.solutions.face_detection
mp_hands = mp.solutions.hands


FACE_COLOR = (0, 212, 255)
HAND_COLOR = (76, 255, 136)
TEXT_COLOR = (245, 245, 245)
PANEL_COLOR = (28, 31, 35)


@dataclass
class FpsCounter:
    last_time: float = time.perf_counter()
    fps: float = 0.0

    def update(self) -> float:
        now = time.perf_counter()
        elapsed = now - self.last_time
        self.last_time = now

        if elapsed > 0:
            current_fps = 1.0 / elapsed
            self.fps = current_fps if self.fps == 0 else (self.fps * 0.85) + (current_fps * 0.15)

        return self.fps


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Display simultaneous face detection and MediaPipe hand tracking."
    )
    parser.add_argument("--camera", type=int, default=0, help="Camera index to open.")
    parser.add_argument("--width", type=int, default=1280, help="Requested camera width.")
    parser.add_argument("--height", type=int, default=720, help="Requested camera height.")
    parser.add_argument("--max-hands", type=int, default=2, help="Maximum hands to track.")
    parser.add_argument(
        "--face-model",
        type=int,
        choices=(0, 1),
        default=0,
        help="MediaPipe face model: 0 for short range, 1 for full range.",
    )
    parser.add_argument(
        "--hand-model-complexity",
        type=int,
        choices=(0, 1),
        default=1,
        help="MediaPipe hand model complexity. Use 0 for faster tracking.",
    )
    parser.add_argument(
        "--face-confidence",
        type=float,
        default=0.5,
        help="Minimum face detection confidence.",
    )
    parser.add_argument(
        "--hand-detection-confidence",
        type=float,
        default=0.5,
        help="Minimum hand detection confidence.",
    )
    parser.add_argument(
        "--hand-tracking-confidence",
        type=float,
        default=0.5,
        help="Minimum hand tracking confidence.",
    )
    return parser.parse_args()


def open_camera(camera_index: int, width: int, height: int) -> cv2.VideoCapture:
    capture = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)

    if not capture.isOpened():
        capture.release()
        capture = cv2.VideoCapture(camera_index)

    if not capture.isOpened():
        raise RuntimeError(f"Unable to open camera index {camera_index}.")

    capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    return capture


def relative_to_pixel(
    x: float,
    y: float,
    image_width: int,
    image_height: int,
) -> tuple[int, int]:
    return int(min(max(x, 0.0), 1.0) * image_width), int(min(max(y, 0.0), 1.0) * image_height)


def draw_text(
    image,
    text: str,
    origin: tuple[int, int],
    color: tuple[int, int, int] = TEXT_COLOR,
    scale: float = 0.65,
) -> None:
    cv2.putText(image, text, origin, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(image, text, origin, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 2, cv2.LINE_AA)


def draw_face(image, detection) -> None:
    image_height, image_width = image.shape[:2]
    location = detection.location_data
    box = location.relative_bounding_box

    x1, y1 = relative_to_pixel(box.xmin, box.ymin, image_width, image_height)
    x2, y2 = relative_to_pixel(
        box.xmin + box.width,
        box.ymin + box.height,
        image_width,
        image_height,
    )

    cv2.rectangle(image, (x1, y1), (x2, y2), FACE_COLOR, 2)

    confidence = detection.score[0] if detection.score else 0.0
    label_y = max(y1 - 8, 24)
    draw_text(image, f"Face {confidence:.0%}", (x1, label_y), FACE_COLOR)

    for keypoint in location.relative_keypoints:
        point = relative_to_pixel(keypoint.x, keypoint.y, image_width, image_height)
        cv2.circle(image, point, 4, FACE_COLOR, -1, cv2.LINE_AA)


def draw_hands(image, hand_results) -> int:
    if not hand_results.multi_hand_landmarks:
        return 0

    for hand_landmarks, handedness in zip(
        hand_results.multi_hand_landmarks,
        hand_results.multi_handedness or [],
    ):
        mp_drawing.draw_landmarks(
            image,
            hand_landmarks,
            mp_hands.HAND_CONNECTIONS,
            mp_drawing_styles.get_default_hand_landmarks_style(),
            mp_drawing_styles.get_default_hand_connections_style(),
        )

        wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
        image_height, image_width = image.shape[:2]
        x, y = relative_to_pixel(wrist.x, wrist.y, image_width, image_height)
        label = handedness.classification[0].label if handedness.classification else "Hand"
        score = handedness.classification[0].score if handedness.classification else 0.0
        draw_text(image, f"{label} hand {score:.0%}", (x + 8, max(y - 8, 24)), HAND_COLOR)

    return len(hand_results.multi_hand_landmarks)


def draw_status_panel(image, face_count: int, hand_count: int, fps: float) -> None:
    cv2.rectangle(image, (12, 12), (320, 104), PANEL_COLOR, -1)
    cv2.rectangle(image, (12, 12), (320, 104), (85, 91, 99), 1)
    draw_text(image, f"Faces: {face_count}", (28, 42), FACE_COLOR, 0.7)
    draw_text(image, f"Hands: {hand_count}", (28, 70), HAND_COLOR, 0.7)
    draw_text(image, f"FPS: {fps:4.1f}   Q/Esc: quit", (28, 96), TEXT_COLOR, 0.55)


def main() -> None:
    args = parse_args()
    capture = open_camera(args.camera, args.width, args.height)
    fps_counter = FpsCounter()

    with mp_face_detection.FaceDetection(
        model_selection=args.face_model,
        min_detection_confidence=args.face_confidence,
    ) as face_detector, mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=args.max_hands,
        model_complexity=args.hand_model_complexity,
        min_detection_confidence=args.hand_detection_confidence,
        min_tracking_confidence=args.hand_tracking_confidence,
    ) as hand_tracker:
        while True:
            success, frame = capture.read()
            if not success:
                break

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb_frame.flags.writeable = False

            face_results = face_detector.process(rgb_frame)
            hand_results = hand_tracker.process(rgb_frame)

            rgb_frame.flags.writeable = True

            face_count = 0
            if face_results.detections:
                face_count = len(face_results.detections)
                for detection in face_results.detections:
                    draw_face(frame, detection)

            hand_count = draw_hands(frame, hand_results)
            draw_status_panel(frame, face_count, hand_count, fps_counter.update())

            cv2.imshow("Face + MediaPipe Hand Tracking", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break

    capture.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
