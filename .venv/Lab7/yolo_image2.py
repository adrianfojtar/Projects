from ultralytics import YOLO
   
model = YOLO("yolo11n.pt")
     
results = model("bicycle2.jpg")
     
result = results[0]
    
for box in result.boxes:
     
     class_id = int(box.cls[0])
     confidence = float(box.conf[0])
    
     class_name = model.names[class_id]
     print(
           f"Obiekt: {class_name}, "
           f"confidence: {confidence:.2f}"
     )
