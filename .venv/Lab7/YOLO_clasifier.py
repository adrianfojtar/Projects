import time
import cv2
from picamera2 import Picamera2
from ultralytics import YOLO

# ---------------------------------------------------------
# 1. Konfiguracja modelu YOLO11n
# ---------------------------------------------------------

MODEL_PATH = "yolo11n.pt"

model = YOLO(MODEL_PATH)

CONF_THRESHOLD = 0.20  # Minimalny próg pewności 20%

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
print("Model YOLO11n zaladowany.")
print("Nacisnij 'q', aby zakonczyc program.")

# ---------------------------------------------------------
# 3. Główna pętla programu
# ---------------------------------------------------------

prev_time = 0

try:
    while True:

        # -------------------------------------------------
        # Pobranie klatki z Picamera2
        # -------------------------------------------------

        frame = picam2.capture_array()

        # -------------------------------------------------
        # Przygotowanie obrazu dla OpenCV i YOLO
        # -------------------------------------------------

        display_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_RGB2BGR
        )

        # -------------------------------------------------
        # Detekcja obiektów YOLO11n
        # -------------------------------------------------

        results = model.predict(
            source=display_frame,
            conf=CONF_THRESHOLD,
            imgsz=640,
            verbose=False
        )

        result = results[0]

        # -------------------------------------------------
        # Obliczanie FPS
        # -------------------------------------------------

        curr_time = time.time()

        fps = (
            1 / (curr_time - prev_time)
            if prev_time > 0
            else 0
        )

        prev_time = curr_time

        # -------------------------------------------------
        # Rysowanie ramek wykrytych obiektów
        # -------------------------------------------------

        for box in result.boxes:

            # Współrzędne ramki
            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            # Identyfikator klasy
            class_id = int(box.cls[0])

            # Poziom pewności
            confidence = float(box.conf[0])

            # Nazwa wykrytego obiektu
            class_name = model.names[class_id]

            # Etykieta
            label = f"{class_name}: {confidence:.2f}"

            # Rysowanie ramki
            cv2.rectangle(
                display_frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            # Wyświetlenie nazwy obiektu
            cv2.putText(
                display_frame,
                label,
                (x1, max(y1 - 10, 15)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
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
        # Wyświetlenie liczby wykrytych obiektów
        # -------------------------------------------------

        object_count = len(result.boxes)

        cv2.putText(
            display_frame,
            f"Objects: {object_count}",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2
        )

        # -------------------------------------------------
        # Wyświetlenie obrazu OpenCV
        # -------------------------------------------------

        cv2.imshow(
            "YOLO11n - Object Detection",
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

    picam2.stop()
    cv2.destroyAllWindows()

    print("Koniec programu.")