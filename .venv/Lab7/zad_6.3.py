from picamera2 import Picamera2
from ultralytics import YOLO
import cv2
import time
     
model = YOLO("yolo11n.pt")
confidence_threshold = 0.7
     
camera = Picamera2()
     
config = camera.create_preview_configuration(
    main={
        "size": (640, 480),
        "format": "RGB888"
    }
)
     
camera.configure(config)
camera.start()
time.sleep(2)
    
while True:
    
     frame = camera.capture_array()
  
     results = model(
         frame,
         conf=confidence_threshold,
          verbose=False
    )

     persons = 0
     for class_id, confidence in zip(results[0].boxes.cls, results[0].boxes.conf):
         name = results[0].names[int(class_id)]
         if name == "person" and float(confidence) >= confidence_threshold:
             persons += 1
     print(f"Liczba osob: {persons}")
    
     annotated_frame = results[0].plot()
     
     cv2.imshow(
        "YOLO - Raspberry Pi",
        annotated_frame
    )
     
     if cv2.waitKey(1) & 0xFF == ord("q"):
        break
   
camera.stop()
cv2.destroyAllWindows()
