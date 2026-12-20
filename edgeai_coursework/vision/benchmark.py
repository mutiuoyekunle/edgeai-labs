#!/usr/bin/env python3
"""Week 7: run the detector on fresh camera frames; save timing data only."""

import argparse
import csv
import math
import statistics
import time
from pathlib import Path

from picamera2 import Picamera2
from human_detector import detect

OUTPUT = Path('outputs') / 'detection_timings.csv'


def p95_nearest_rank(values):
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def main():
    parser = argparse.ArgumentParser(description='Live camera and detector test')
    parser.add_argument('--frames', type=int, default=120,
                        help='Number of frames to capture, including skipped ones')
    parser.add_argument('--infer-every', type=int, default=2,
                        help='Run the detector on every Nth captured frame')
    args = parser.parse_args()
    if args.frames < 1 or args.infer_every < 1:
        parser.error('--frames and --infer-every must both be positive')

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with Picamera2() as camera:
        config = camera.create_video_configuration(
            main={'size': (640, 480), 'format': 'RGB888'}
        )
        camera.configure(config)
        camera.start()
        time.sleep(1.5)

        for frame_number in range(1, args.frames + 1):
            start = time.perf_counter_ns()
            frame_bgr = camera.capture_array('main')
            captured = time.perf_counter_ns()
            capture_ms = (captured - start) / 1_000_000

            if frame_number % args.infer_every != 0:
                continue

            # This example uses the fully working face detector in week7_detector.py.
            # To use the detector from last week's files, adapt only that module.
            boxes = detect(frame_bgr)
            finished = time.perf_counter_ns()
            inference_ms = (finished - captured) / 1_000_000
            rows.append((frame_number, capture_ms, inference_ms, len(boxes)))
            print(f'Frame {frame_number:3}: {len(boxes)} faces; '
                  f'capture {capture_ms:.1f} ms; detect {inference_ms:.1f} ms')

    with OUTPUT.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(['frame_number', 'capture_call_ms', 'detection_ms', 'faces_found'])
        for row in rows:
            writer.writerow([row[0], f'{row[1]:.3f}', f'{row[2]:.3f}', row[3]])

    if rows:
        detection_times = [row[2] for row in rows]
        print(f'Inferred {len(rows)} of {args.frames} captured frames.')
        print(f'Detection time: median {statistics.median(detection_times):.1f} ms; '
              f'p95 {p95_nearest_rank(detection_times):.1f} ms')
    else:
        print('No frames were selected for inference; lower --infer-every.')
    print('Saved measurement data:', OUTPUT.resolve())
    print('No camera frames or faces were saved by this program.')


if __name__ == '__main__':
    main()
