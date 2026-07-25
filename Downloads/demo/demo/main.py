import logging
import face_recognition
from ultralytics import YOLO
import face_recognition_with_names
import cv2
import numpy as np
import os
from datetime import datetime

# -------------------------------
# CONFIGURATION
# -------------------------------
CONFIG = {
    "BASE_DIR": os.path.dirname(os.path.abspath(__file__)),
    "CUSTOM_MODEL_PATH": os.path.join(os.path.dirname(os.path.abspath(__file__)), "detected_frames", "runs", "detect", "train4", "weights", "best.pt"),  # Custom model for gun detection
    "YOLO_M_PATH": "yolov8m.pt",
    "KNOWN_FACES_DIR": os.path.join(os.path.dirname(os.path.abspath(__file__)), "known_faces"),
    "LOG_FILE": "detection.log",
    "CONF_THRESHOLD": 0.45,
    "SKIP_FRAMES": 5,
    "OBJECT_CLASSES": [
        "person", "car", "truck", "bus", "bicycle", "motorbike",
        "cat", "dog", "cow", "elephant", "horse", "sheep", "bear", "zebra", "giraffe",
        "suitcase", "handbag", "gun", "bottle", "laptop", "cell phone", "knife"
    ]
}

# -------------------------------
# LOGGING SETUP
# -------------------------------
logging.basicConfig(
    filename=CONFIG["LOG_FILE"],
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# -------------------------------
# LOAD YOLO MODELS
# -------------------------------
print("🔹 Loading YOLO models...")
try:
    model_custom = YOLO(CONFIG["CUSTOM_MODEL_PATH"])
    model_m = YOLO(CONFIG["YOLO_M_PATH"])
    print("✅ YOLO models loaded successfully!")
    logging.info("YOLO models loaded successfully.")
except Exception as e:
    print(f"❌ Error loading YOLO models: {e}")
    logging.error(f"Error loading YOLO models: {e}")
    exit(1)

# -------------------------------
# LOAD KNOWN FACES
# -------------------------------
print("🔹 Loading known faces...")
try:
    known_faces, known_names = face_recognition_with_names.load_known_faces(CONFIG["KNOWN_FACES_DIR"])
    print(f"✅ Loaded {len(known_names)} known faces: {known_names}")
    logging.info(f"Loaded {len(known_names)} known faces: {known_names}")
except Exception as e:
    print(f"❌ Error loading known faces: {e}")
    logging.error(f"Error loading known faces: {e}")
    known_faces, known_names = [], []

# -------------------------------
# DETECTION SETTINGS
# -------------------------------
CONF_THRESHOLD = CONFIG["CONF_THRESHOLD"]
SKIP_FRAMES = CONFIG["SKIP_FRAMES"]
OBJECT_CLASSES = CONFIG["OBJECT_CLASSES"]

# -------------------------------
# TRACKING
# -------------------------------
detected_objects_log = {}      # {label: time}
recognized_faces_log = {}    # {name: time}
frame_count = 0

# -------------------------------
# VIDEO CAPTURE
# -------------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ Camera not found!")
    logging.error("Camera not found!")
    exit()

font = cv2.FONT_HERSHEY_SIMPLEX
print("✅ Camera started. Press 'q' to exit.")

# -------------------------------
# MAIN LOOP
# -------------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        continue

    frame_count += 1
    if frame_count % SKIP_FRAMES != 0:
        continue

    frame_resized = cv2.resize(frame, (960, 540))
    timestamp = datetime.now().strftime("%H:%M:%S")

    # ========== OBJECT DETECTION ==========
    detected_labels = []

    for model_name, model in zip(["Custom", "YOLOv8m"], [model_custom, model_m]):
        results = model(frame_resized, conf=CONF_THRESHOLD, verbose=False)
        for result in results:
            for box in result.boxes:
                cls = int(box.cls[0])
                label = result.names[cls]
                # Fix for custom model misclassifying guns as persons
                if model_name == "Custom" and label == "person":
                    label = "gun"
                if label not in OBJECT_CLASSES:
                    continue

                conf = float(box.conf[0])
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                # Draw bounding box
                color = (0, 255, 0) if model_name == "Custom" else (0, 165, 255)
                cv2.rectangle(frame_resized, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame_resized, f"{label} ({model_name}) {conf:.2f}", (x1, y1 - 5), font, 0.6, color, 2)

                # Record first detection time
                key = f"{label} ({model_name})"
                if key not in detected_objects_log:
                    detected_objects_log[key] = timestamp
                    logging.info(f"Detected object: {key} at {timestamp}")

                detected_labels.append(key)

    # ========== FACE RECOGNITION ==========
    if known_faces:
        rgb_frame = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            matches = face_recognition.compare_faces(known_faces, face_encoding, tolerance=0.5)
            name = "Unknown"

            if True in matches:
                match_index = matches.index(True)
                name = known_names[match_index]

            cv2.rectangle(frame_resized, (left, top), (right, bottom), (255, 0, 0), 2)
            cv2.putText(frame_resized, name, (left, top - 10), font, 0.6, (255, 0, 0), 2)

            if name not in recognized_faces_log:
                recognized_faces_log[name] = timestamp
                logging.info(f"Recognized face: {name} at {timestamp}")

    # ========== SIDE PANEL ==========
    panel_width = 320
    panel = 255 * np.ones((540, panel_width, 3), dtype=np.uint8)

    # Object summary
    cv2.putText(panel, "Detected Objects", (10, 30), font, 0.8, (0, 0, 0), 2)
    y_offset = 60
    for obj, t in list(detected_objects_log.items())[-15:]:
        cv2.putText(panel, f"{obj} - {t}", (10, y_offset), font, 0.6, (0, 100, 0), 2)
        y_offset += 30

    # Face summary
    cv2.putText(panel, "Recognized Faces", (10, y_offset + 20), font, 0.8, (0, 0, 0), 2)
    y_offset += 50
    for name, t in list(recognized_faces_log.items())[-10:]:
        cv2.putText(panel, f"{name} - {t}", (10, y_offset), font, 0.6, (0, 0, 255), 2)
        y_offset += 30

    # ========== COMBINE DISPLAY ==========
    combined = cv2.hconcat([frame_resized, panel])
    cv2.imshow("🚀 Live Object & Face Recognition", combined)

    # Exit on Q
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# -------------------------------
# CLEANUP
# -------------------------------
cap.release()
cv2.destroyAllWindows()
print("✅ Program closed successfully.")
logging.info("Program closed successfully.")