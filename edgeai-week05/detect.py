import argparse
import time
import csv
import json
import hashlib
import platform
from pathlib import Path

import cv2
from ultralytics import YOLO

def parse_args():
    parser = argparse.ArgumentParser(
        description="Edge AI object detection"
    )

    parser.add_argument("--source", required=True)
    parser.add_argument("--model", default="yolo11n.pt")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--conf", type=float, default=0.35)
    parser.add_argument("--iou", type=float, default=0.50)
    parser.add_argument("--max-frames", type=int, default=60)
    parser.add_argument("--save", action="store_true")

    return parser.parse_args()


def main():
    args = parse_args()

    start = time.perf_counter_ns()

    model = YOLO(args.model)

    load_ms = (time.perf_counter_ns() - start) / 1_000_000

    print(f"Model: {args.model}")
    print(f"Model loading time: {load_ms:.3f} ms")

    cap = cv2.VideoCapture(args.source)

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open source: {args.source}")

    frame_count = 0

    try:
        while frame_count < args.max_frames:

            decode_start = time.perf_counter_ns()

            ret, frame = cap.read()

            decode_ms = (
                time.perf_counter_ns() - decode_start
            ) / 1_000_000

            if not ret:
                break

            results = model.predict(
                source=frame,
                imgsz=args.imgsz,
                conf=args.conf,
                iou=args.iou,
                device="cpu",
                verbose=False
            )

            result = results[0]

            frame_count += 1

            print(
                f"Frame {frame_count}: "
                f"Decode={decode_ms:.3f} ms, "
                f"Detections={len(result.boxes)}"
            )

    finally:
        cap.release()

    print(f"Total frames processed: {frame_count}")

if __name__ == "__main__":
    main()
