import argparse
import math
from pathlib import Path

import mediapipe as mp


script_dir = Path(__file__).resolve().parent

parser = argparse.ArgumentParser(
    description="Rozpoznawanie gestów dłoni na zdjęciu JPG lub PNG."
)
parser.add_argument(
    "image",
    nargs="?",
    type=Path,
    default=script_dir / "photo.jpg",
    help="ścieżka do zdjęcia JPG lub PNG (domyślnie: photo.jpg obok skryptu)",
)
args = parser.parse_args()

image_path = args.image.resolve()
model_path = script_dir / "hand_landmarker.task"

if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
    parser.error("obraz musi być zapisany w formacie JPG lub PNG")
if not image_path.is_file():
    parser.error(f"nie znaleziono pliku ze zdjęciem: {image_path}")
if not model_path.is_file():
    parser.error(f"nie znaleziono modelu: {model_path}")

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(model_path)),
    running_mode=RunningMode.IMAGE,
    num_hands=1,
    min_hand_detection_confidence=0.3,
)

with HandLandmarker.create_from_options(options) as landmarker:
    image = mp.Image.create_from_file(str(image_path))
    result = landmarker.detect(image)

if not result.hand_landmarks:
    print("Nie wykryto dłoni na zdjęciu.")
else:
    hand = result.hand_landmarks[0]

    index_up = hand[8].y < hand[6].y
    middle_up = hand[12].y < hand[10].y
    ring_up = hand[16].y < hand[14].y
    pinky_up = hand[20].y < hand[18].y

    print(
        "Palec wskazujący jest wyprostowany."
        if index_up
        else "Palec wskazujący jest zgięty."
    )
    print(
        "Palec środkowy jest wyprostowany."
        if middle_up
        else "Palec środkowy jest zgięty."
    )

    def distance(first: int, second: int) -> float:
        dx = (hand[first].x - hand[second].x) * image.width
        dy = (hand[first].y - hand[second].y) * image.height
        return math.hypot(dx, dy)

    palm_width = distance(5, 17)
    thumb_folded = distance(4, 5) < 0.45 * palm_width
    other_fingers_folded = (
        not index_up and not middle_up and not ring_up and not pinky_up
    )
    thumb_extended = distance(4, 2) > 0.45 * palm_width

    if index_up and middle_up and not ring_up and not pinky_up and thumb_folded:
        print("Rozpoznano gest V.")
    elif other_fingers_folded and thumb_extended and hand[4].y < hand[3].y:
        print("Kciuk w górę — OK.")
    elif other_fingers_folded and thumb_extended and hand[4].y > hand[3].y:
        print("Kciuk w dół — nie OK.")
    else:
        print("Nie rozpoznano gestu V ani kciuka w górę/w dół.")
