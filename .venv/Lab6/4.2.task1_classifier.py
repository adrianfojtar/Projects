from pathlib import Path
import time

import cv2
import mediapipe as mp

from picamera2 import Picamera2
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# ---------------------------------------------------------
# 1. Konfiguracja modelu klasyfikatora
# ---------------------------------------------------------

MODEL_PATH = Path(__file__).resolve().parents[2] / "efficientnet_lite0.tflite"

base_options = python.BaseOptions(
    model_asset_path=str(MODEL_PATH)
)

options = vision.ImageClassifierOptions(
    base_options=base_options,
    max_results=3,
    score_threshold=0.0
)

classifier = vision.ImageClassifier.create_from_options(options)


# ---------------------------------------------------------
# 2. Konfiguracja kamery Picamera2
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

# Czekamy chwilę na uruchomienie kamery
time.sleep(1)

print("Kamera uruchomiona.")
print("Nacisnij 'q', aby zakonczyc program.")


# ---------------------------------------------------------
# 3. Główna pętla programu
# ---------------------------------------------------------

prev_time = 0
current_object = None
appearance_time = None


def report_disappearance(object_name, started_at, ended_at):
    print(
        f"[{time.strftime('%H:%M:%S', time.localtime(ended_at))}] "
        f"Obiekt zniknal: {object_name}"
    )
    print(f"Czas obecnosci: {ended_at - started_at:.1f} s")

try:

    while True:

        # -------------------------------------------------
        # Pobranie klatki z Picamera2
        # -------------------------------------------------

        rgb_frame = picam2.capture_array()


        # -------------------------------------------------
        # Konwersja obrazu do MediaPipe Image
        # -------------------------------------------------

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )


        # -------------------------------------------------
        # Klasyfikacja obrazu
        # -------------------------------------------------

        classification_result = classifier.classify(mp_image)
        curr_time = time.time()

        detected_object = None
        if classification_result.classifications:
            categories = (
                classification_result
                .classifications[0]
                .categories
            )
            if categories and categories[0].score >= 0.60:
                detected_object = categories[0].category_name

        if detected_object != current_object:
            if current_object is not None and appearance_time is not None:
                report_disappearance(
                    current_object,
                    appearance_time,
                    curr_time,
                )

            current_object = detected_object
            appearance_time = curr_time if detected_object is not None else None

            if detected_object is not None:
                print(
                    f"[{time.strftime('%H:%M:%S', time.localtime(curr_time))}] "
                    f"Pojawil sie obiekt: {detected_object}"
                )


        # -------------------------------------------------
        # Obliczanie FPS
        # -------------------------------------------------

        fps = (
            1 / (curr_time - prev_time)
            if prev_time > 0
            else 0
        )

        prev_time = curr_time


        # -------------------------------------------------
        # Przygotowanie obrazu do OpenCV
        # -------------------------------------------------

        # Picamera2 daje nam RGB888.
        # OpenCV oczekuje obrazu BGR.
        display_frame = cv2.cvtColor(
            rgb_frame,
            cv2.COLOR_RGB2BGR
        )


        # -------------------------------------------------
        # Wyświetlenie FPS
        # -------------------------------------------------

        cv2.putText(
            display_frame,
            f"FPS: {fps:.1f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )


        # -------------------------------------------------
        # Wyświetlenie wyników klasyfikacji
        # -------------------------------------------------

        if classification_result.classifications:

            categories = (
                classification_result
                .classifications[0]
                .categories
            )

            for idx, category in enumerate(categories):

                label = (
                    f"{category.category_name}: "
                    f"{category.score:.2f}"
                )

                cv2.putText(
                    display_frame,
                    label,
                    (10, 70 + idx * 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 0),
                    2
                )


        # -------------------------------------------------
        # Wyświetlenie obrazu
        # -------------------------------------------------

        cv2.imshow(
            "MediaPipe - Image Classifier",
            display_frame
        )


        # q = zakończenie programu
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break


except KeyboardInterrupt:

    print("\nProgram przerwany przez Ctrl+C.")


finally:

    # -----------------------------------------------------
    # 4. Zatrzymanie kamery i zamknięcie okien
    # -----------------------------------------------------

    if current_object is not None and appearance_time is not None:
        report_disappearance(current_object, appearance_time, time.time())

    picam2.stop()
    classifier.close()

    cv2.destroyAllWindows()

    print("Koniec programu.")