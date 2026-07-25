import json
import os

# --------- CONFIG ---------
base_dir = "C:/Users/lovel/Downloads/demo/demo/detected_frames"
splits = ["train", "valid", "test"]
# ---------------------------

for split in splits:
    coco_json = os.path.join(base_dir, split, "_annotations.coco.json")
    images_dir = os.path.join(base_dir, split, "images")
    labels_dir = os.path.join(base_dir, split, "labels")

    if not os.path.exists(coco_json):
        print(f"⚠️ Skipping {split}, no {coco_json}")
        continue

    os.makedirs(labels_dir, exist_ok=True)

    # Load COCO JSON
    with open(coco_json, "r") as f:
        coco = json.load(f)

    # Map COCO category IDs to YOLO IDs
    categories = {cat["id"]: i for i, cat in enumerate(coco["categories"])}
    # Map image_id → image info
    images = {img["id"]: img for img in coco["images"]}

    count = 0
    # Process each annotation
    for ann in coco["annotations"]:
        img_info = images[ann["image_id"]]
        img_w, img_h = img_info["width"], img_info["height"]

        # COCO bbox = [x, y, width, height]
        x, y, w, h = ann["bbox"]

        # Convert to YOLO format (normalized)
        x_center = (x + w / 2) / img_w
        y_center = (y + h / 2) / img_h
        w /= img_w
        h /= img_h

        class_id = categories[ann["category_id"]]

        # Create YOLO label file
        label_filename = os.path.splitext(img_info["file_name"])[0] + ".txt"
        label_path = os.path.join(labels_dir, label_filename)

        with open(label_path, "a") as f:
            f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}\n")

        count += 1

    print(f"✅ {split} done → {count} annotations converted, labels in {labels_dir}")
