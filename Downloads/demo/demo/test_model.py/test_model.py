import cv2
from ultralytics import YOLO
import warnings
import pyttsx3
import numpy as np
import time
import winsound  # For beep alert (Windows)

# Stop pyttsx3 warning at the end
warnings.filterwarnings("ignore", category=UserWarning, module='pyttsx3')

# -------------------------------
# Load YOLO model
# -------------------------------
model = YOLO("best.pt")

# Correct class mapping: treat class 2 (person) as gun
model.model.names = {0: 'gun', 1: 'knife', 2: 'gun'}

CONF_THRESHOLD = 0.25

# -------------------------------
# Voice setup
# -------------------------------
engine = pyttsx3.init()
engine.setProperty("rate", 160)

def speak_once(text, last_spoken, cooldown=5):
    """Speak text only if cooldown time has passed."""
    current_time = time.time()
    if current_time - last_spoken.get(text, 0) > cooldown:
        engine.say(text)
        engine.runAndWait()
        last_spoken[text] = current_time

# -------------------------------
# Webcam setup
# -------------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ Error: Could not open camera.")
    exit()

# Placeholder images for side windows
empty_img = np.zeros((300, 400, 3), dtype=np.uint8)
cv2.putText(empty_img, "No Detection", (60, 160),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)

gun_frame = empty_img.copy()
knife_frame = empty_img.copy()

# To control voice repetition
last_spoken = {"Gun detected": 0, "Knife detected": 0}

while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Failed to grab frame")
        break

    h, w, _ = frame.shape

    # Crop center area (optional)
    crop_x1, crop_x2 = int(w * 0.2), int(w * 0.8)
    crop_y1, crop_y2 = int(h * 0.1), int(h * 0.9)
    cropped_frame = frame[crop_y1:crop_y2, crop_x1:crop_x2]
    main_display = cv2.resize(cropped_frame, (800, 600))

    results = model(frame, verbose=False)

    gun_detected = False
    knife_detected = False
    gun_count = 0
    knife_count = 0

    for result in results:
        for box in result.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            xmin, ymin, xmax, ymax = map(int, box.xyxy[0])

            if conf < CONF_THRESHOLD:
                continue

            # Map class ID to name
            class_name = model.model.names.get(cls_id, None)
            if class_name is None:
                continue

            if class_name == "gun":
                color = (0, 0, 255)
                gun_detected = True
                gun_count += 1
                # Optional beep
                winsound.Beep(1000, 150)
            elif class_name == "knife":
                color = (0, 255, 0)
                knife_detected = True
                knife_count += 1
            else:
                continue

            # Draw detection
            cv2.rectangle(main_display, (xmin, ymin), (xmax, ymax), color, 2)
            cv2.putText(main_display, f"{class_name} {conf:.2f}",
                        (xmin, max(ymin - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # Crop and show in side panel
            crop = frame[ymin:ymax, xmin:xmax]
            if crop.size > 0:
                crop_resized = cv2.resize(crop, (400, 300))
                if class_name == "gun":
                    gun_frame = crop_resized.copy()
                    cv2.putText(gun_frame, "GUN", (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                elif class_name == "knife":
                    knife_frame = crop_resized.copy()
                    cv2.putText(knife_frame, "KNIFE", (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    # Build side panel with counts
    gun_resized = cv2.resize(gun_frame, (400, 300))
    knife_resized = cv2.resize(knife_frame, (400, 300))
    right_panel = np.vstack([gun_resized, knife_resized])  # stack vertically

    # Combine main + side panels
    combined = np.hstack([main_display, right_panel])

    # Display weapon counts
    cv2.putText(combined, f"Guns: {gun_count}", (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    cv2.putText(combined, f"Knives: {knife_count}", (10, 100),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.imshow("E-Rakshak Weapon Detection", combined)

    # Voice alerts
    if gun_detected:
        speak_once("Gun detected", last_spoken)
    if knife_detected:
        speak_once("Knife detected", last_spoken)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
