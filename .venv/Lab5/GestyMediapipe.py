from pathlib import Path
import time

import mediapipe as mp
from picamera2 import Picamera2

script_dir = Path(__file__).resolve().parent
model_path = script_dir / "gesture_recognizer.task"

if not model_path.is_file():
    raise FileNotFoundError(
        f"Nie znaleziono modelu Gesture Recognizer: {model_path}. "
        "Umiesc plik gesture_recognizer.task obok tego skryptu."
    )

# ---------------------------------------------------------
# 1. Konfiguracja kamery
# ---------------------------------------------------------
picam2 = Picamera2()

config = picam2.create_preview_configuration(
    main={
        "size": (640, 480),
        "format": "RGB888"
    }
)

picam2.configure(config)
picam2.start()
time.sleep(1)

# ---------------------------------------------------------
# 2. Konfiguracja MediaPipe
# ---------------------------------------------------------

BaseOptions = mp.tasks.BaseOptions
GestureRecognizer = mp.tasks.vision.GestureRecognizer
GestureRecognizerOptions = mp.tasks.vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode


def count_fingers(hand, image_width, image_height):
    def distance(first, second):
        dx = (first.x - second.x) * image_width
        dy = (first.y - second.y) * image_height
        return (dx * dx + dy * dy) ** 0.5

    thumb_up = distance(hand[4], hand[5]) > 1.1 * distance(hand[3], hand[5])
    other_fingers = sum(
        hand[tip].y < hand[pip].y
        for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18))
    )
    return other_fingers + thumb_up


def print_result(result, output_image, timestamp_ms):
    finger_counts = [
        count_fingers(hand, output_image.width, output_image.height)
        for hand in result.hand_landmarks
    ]

    total_fingers = sum(finger_counts)
    if finger_counts:
        hands_text = ", ".join(
            f"dłoń {index}: {count}"
            for index, count in enumerate(finger_counts, start=1)
        )
        message = f"Palce uniesione: {total_fingers} ({hands_text})"
    else:
        message = "Palce uniesione: 0 (nie wykryto dłoni)"

    gestures = [
        f"{hand_gestures[0].category_name} {hand_gestures[0].score:.2f}"
        for hand_gestures in result.gestures
        if hand_gestures
    ]
    if gestures:
        message += " | Gest: " + ", ".join(gestures)

    print(f"\r\033[K{message}", end="", flush=True)


options = GestureRecognizerOptions(

    base_options=BaseOptions(
        model_asset_path=str(model_path)
    ),

    running_mode=VisionRunningMode.LIVE_STREAM,

    num_hands=2,

    result_callback=print_result,
)

# ---------------------------------------------------------
# 3. Uruchomienie Gesture Recognizer
# ---------------------------------------------------------

with GestureRecognizer.create_from_options(options) as recognizer:

    print("Rozpoznawanie gestow uruchomione.")
    print("Ctrl+C aby zakonczyc.")

    try:

        while True:

            # Pobranie klatki z kamery
            rgb_frame = picam2.capture_array()

            # Konwersja numpy -> MediaPipe Image
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=rgb_frame
            )

            # Timestamp wymagany przez LIVE_STREAM
            timestamp_ms = int(time.monotonic() * 1000)

            # Rozpoznanie gestu
            recognizer.recognize_async(
                mp_image,
                timestamp_ms
            )

    except KeyboardInterrupt:

        print("\nKoniec programu.")

# ---------------------------------------------------------
# 4. Zatrzymanie kamery
# ---------------------------------------------------------

picam2.stop()