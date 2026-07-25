from ultralytics import YOLO

model = YOLO(r"C:\Users\lovel\Downloads\demo\demo\detected_frames\runs\detect\train4\weights\best.pt")
print(model.names)
