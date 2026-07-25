import os
import cv2
import face_recognition  # <-- ఈ ఇంపోర్ట్ లేకపోవడం వల్లే NameError వచ్చింది

def load_known_faces(known_faces_dir):
    """
    Loads images from the specified directory and extracts face encodings.
    """
    known_faces = []
    known_names = []

    if not os.path.exists(known_faces_dir):
        print(f"⚠️ Known faces directory '{known_faces_dir}' not found.")
        return known_faces, known_names

    for filename in os.listdir(known_faces_dir):
        if filename.lower().endswith((".jpg", ".jpeg", ".png")):
            image_path = os.path.join(known_faces_dir, filename)
            try:
                # Load image and get face encodings
                image = face_recognition.load_image_file(image_path)
                encodings = face_recognition.face_encodings(image)
                
                if encodings:
                    known_faces.append(encodings[0])
                    name = os.path.splitext(filename)[0]  # Get name from filename
                    known_names.append(name)
                    print(f"✅ Loaded face: {name}")
                else:
                    print(f"⚠️ No face detected in {filename}")
            except Exception as e:
                print(f"❌ Error processing {filename}: {e}")

    return known_faces, known_names