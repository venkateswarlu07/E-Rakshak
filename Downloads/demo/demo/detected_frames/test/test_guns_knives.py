from ultralytics import YOLO

# Load trained YOLOv8 model
model = YOLO("runs/train/weights/best.pt")

# Detect guns and knives in validation images
results = model.predict("guns-knives-coco/valid/images/", save=True)

print("Detection complete! Check 'runs/predict/' for results.")
