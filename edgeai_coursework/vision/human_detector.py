#!/usr/bin/env python3
"""Week 7: YOLO11n detector for live camera frames."""

from pathlib import Path
from ultralytics import YOLO

MODEL_PATH = Path.home() / "edgeai-week05" / "yolo11n.pt"

if not MODEL_PATH.is_file():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

MODEL = YOLO(str(MODEL_PATH))

def get_position(cx, frame_width):
    if cx < frame_width / 3:
        return "left"
    elif cx < 2 * frame_width / 3:
        return "centre"
    else:
        return "right"

def detect(frame_bgr):
    """Return detected objects as a list of bounding boxes."""

    frame_width = frame_bgr.shape[1]

    result = MODEL.predict(
        source=frame_bgr,
        imgsz=640,
        conf=0.35,
        iou=0.50,
        classes=[0],
        device="cpu",
        verbose=False
    )[0]

    detections = []

    for box in result.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2

        class_id = int(box.cls.item())
        confidence = float(box.conf.item())

        detections.append({
            "label": result.names[class_id],
            "confidence": confidence,
            "x": x1,
            "y": y1,
            "w": x2 - x1,
            "h": y2 - y1,
            "cx": cx,
            "cy": cy,
            "position": get_position(cx, frame_width),
        })

    return detections
