#!/usr/bin/env python3
"""Week 7: view the same live frame before and after detection.

Default: a browser preview on 127.0.0.1:8765 (use an SSH tunnel remotely).
Optional: --desktop opens a local OpenCV window on a Pi with a desktop.
No frames are saved or sent to an external service.
"""

import argparse
from itertools import count
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
from picamera2 import Picamera2
from human_detector import detect
from vision_publisher import VisionPublisher

PAGE = b'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Week 7 | Live camera and detector</title>
<style>
body{font:16px system-ui,Arial,sans-serif;background:#f4f6f8;color:#17283a;margin:0;padding:24px}
main{max-width:1320px;margin:auto}h1{font-size:26px;margin-bottom:8px}
p{line-height:1.5}.hint{color:#475569}img{width:100%;height:auto;border:1px solid #b7c3d1;border-radius:8px;background:#101820}
footer{margin-top:14px;color:#475569;font-size:14px}
</style></head><body><main><h1>Week 7: camera versus detection</h1>
<p>Both panels show the <em>same frame</em>. Left: what the camera captures. Right: the detector's output.</p>
<img src="/stream.mjpg" alt="Live side-by-side camera and detection output">
<footer>Preview only. No images are saved. Stop it with Ctrl+C in the Pi terminal. Do not point the camera at people who have not agreed to take part.</footer>
</main></body></html>'''


def labelled_pair(frame_bgr, results, frame_number, capture_ms, inference_ms,
                  infer_every, updated, displayed_fps):
    """Build one side-by-side BGR image from one camera frame."""
    original = frame_bgr.copy()
    annotated = frame_bgr.copy()

    height, width = frame_bgr.shape[:2]

    left_boundary = width // 3
    right_boundary = 2 * width // 3

    for boundary in (left_boundary, right_boundary):
        cv2.line(
            annotated,
            (boundary, 0),
            (boundary, height - 1),
            (0, 255, 255),
            2
        )
    for item in results:
        x, y = int(item["x"]), int(item["y"])
        w, h = int(item["w"]), int(item["h"])

        cx, cy = int(item["cx"]), int(item["cy"])

        confidence = item["confidence"]
        position = item["position"]

        cv2.rectangle(
            annotated,
            (x, y),
            (x + w, y + h),
            (24, 200, 50),
            2
        )

        cv2.circle(
            annotated,
            (cx, cy),
            5,
            (0, 0, 255),
            -1
        )

        label = f"Person {confidence:.1%} | {position}"

        cv2.putText(
            annotated,
            label,
            (x, max(55, y - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (24, 200, 50),
            2
        )

    for image, title in ((original, 'ORIGINAL CAMERA'),
                         (annotated, 'DETECTION OUTPUT')):
        cv2.rectangle(image, (0, 0), (image.shape[1], 45), (25, 39, 57), -1)
        cv2.putText(image, title, (12, 30), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (255, 255, 255), 2)

    status = ('updated' if updated else 'previous result')
    cv2.rectangle(annotated, (0, annotated.shape[0] - 70),
                  (annotated.shape[1], annotated.shape[0]), (25, 39, 57), -1)
    cv2.putText(annotated, f'{len(results)} found | {status}',
                (12, annotated.shape[0] - 43), cv2.FONT_HERSHEY_SIMPLEX,
                0.58, (255, 255, 255), 2)
    cv2.putText(annotated, f'Detect {inference_ms:.1f} ms | every {infer_every} frame(s)',
                (12, annotated.shape[0] - 17), cv2.FONT_HERSHEY_SIMPLEX,
                0.48, (255, 255, 255), 1)

    cv2.rectangle(original, (0, original.shape[0] - 46),
                  (original.shape[1], original.shape[0]), (25, 39, 57), -1)
    cv2.putText(original, f'Frame {frame_number} | capture {capture_ms:.1f} ms',
                (12, original.shape[0] - 26), cv2.FONT_HERSHEY_SIMPLEX,
                0.56, (255, 255, 255), 1)
    cv2.putText(original, f'Preview {displayed_fps:.1f} fps (incl. display work)',
                (12, original.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX,
                0.43, (255, 255, 255), 1)
    return cv2.hconcat([original, annotated])


class FrameStore:
    def __init__(self):
        self.condition = threading.Condition()
        self.data = None
        self.sequence = 0
        self.finished = False
        self.error = None

    def publish(self, jpeg):
        with self.condition:
            self.data = jpeg
            self.sequence += 1
            self.condition.notify_all()

    def finish(self, error=None):
        with self.condition:
            self.error = error
            self.finished = True
            self.condition.notify_all()

    def next_frame(self, last_sequence):
        with self.condition:
            self.condition.wait_for(
                lambda: self.sequence > last_sequence or self.finished,
                timeout=5.0)
            return self.sequence, self.data, self.finished


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(PAGE)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(PAGE)
                return
            if self.path != '/stream.mjpg':
                self.send_error(404, 'Not found')
                return
            self.send_response(200)
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            last = 0
            try:
                while True:
                    sequence, jpeg, finished = store.next_frame(last)
                    if sequence > last and jpeg is not None:
                        last = sequence
                        self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\n')
                        self.wfile.write(f'Content-Length: {len(jpeg)}\r\n\r\n'.encode())
                        self.wfile.write(jpeg + b'\r\n')
                        self.wfile.flush()
                    if finished:
                        break
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # Student closed or refreshed the browser.

        def log_message(self, format_string, *args):
            pass  # Avoid printing one line for every preview connection.

    return Handler


def run_camera(args, store):
    """Capture fresh frames; compute detection; publish JPEGs only in memory."""
    boxes = []
    inference_ms = 0.0
    last_published = None
    publisher = None
    try:
        publisher = VisionPublisher()

        with Picamera2() as camera:
            config = camera.create_video_configuration(
                main={'size': (640, 480), 'format': 'RGB888'})
            camera.configure(config)
            camera.start()
            time.sleep(1.5)
            for number in (range(1, args.frames + 1) if args.frames else count(1)):
                start = time.perf_counter_ns()
                frame = camera.capture_array('main')
                captured = time.perf_counter_ns()
                capture_ms = (captured - start) / 1_000_000
                # First frame is always inferred. After that, use the chosen rate.
                updated = number == 1 or number % args.infer_every == 0
                if updated:
                    boxes = detect(frame)
                    inference_ms = (time.perf_counter_ns() - captured) / 1_000_000
                    payload = publisher.publish(boxes, inference_ms)

                    print(
                        f"MQTT | detected={payload['detected']} "
                        f"| position={payload['position']} "
                        f"| confidence={payload['confidence']}"
                    )
                now = time.monotonic()
                fps = 0.0 if last_published is None else 1.0 / max(now - last_published, 1e-6)
                result = labelled_pair(frame, boxes, number, capture_ms,
                                       inference_ms, args.infer_every, updated, fps)
                last_published = now
                if args.desktop:
                    cv2.imshow('Week 7 | original (left) and detection (right)', result)
                    if cv2.waitKey(1) & 0xff in (ord('q'), 27):
                        print('Preview closed with Q or Escape.')
                        break
                else:
                    success, encoded = cv2.imencode(
                        '.jpg', result, [cv2.IMWRITE_JPEG_QUALITY, 70])
                    if not success:
                        raise RuntimeError('Could not encode the preview frame')
                    store.publish(encoded.tobytes())
    except Exception as exc:
        store.finish(str(exc))
        print('Camera/preview error:', exc)
    finally:
        if publisher is not None:
            publisher.close()

        if args.desktop:
            cv2.destroyAllWindows()

        store.finish()


def main():
    parser = argparse.ArgumentParser(description='Week 7 side-by-side live preview')
    parser.add_argument('--infer-every', type=int, default=2,
                        help='detect every Nth frame (default: 2)')
    parser.add_argument('--frames', type=int, default=0,
                        help='frames before stopping; 0 means until Ctrl+C/Q')
    parser.add_argument('--desktop', action='store_true',
                        help='open a Pi desktop window instead of a browser')
    parser.add_argument('--port', type=int, default=8765,
                        help='localhost browser port (default: 8765)')
    args = parser.parse_args()
    if args.infer_every < 1 or args.frames < 0 or not 1024 <= args.port <= 65535:
        parser.error('Use --infer-every >= 1, --frames >= 0 and port 1024-65535')
    if args.desktop and not (os.getenv('DISPLAY') or os.getenv('WAYLAND_DISPLAY')):
        parser.error('--desktop needs a graphical Pi desktop. Use browser preview over SSH.')

    store = FrameStore()
    if args.desktop:
        print('A desktop window will open. Press Q or Escape to stop.')
        run_camera(args, store)
        return

    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(store))
    except OSError as exc:
        parser.error(f'Cannot open localhost port {args.port}: {exc}')
    server.timeout = 0.4
    producer = threading.Thread(target=run_camera, args=(args, store), daemon=True)
    producer.start()
    print(f'On the Pi desktop: http://127.0.0.1:{args.port}')
    print(f'Over SSH: ssh -L {args.port}:127.0.0.1:{args.port} USER@PI_IP')
    print(f'Then open http://localhost:{args.port} on your laptop. Ctrl+C stops the preview.')
    try:
        while not store.finished:
            server.handle_request()
    except KeyboardInterrupt:
        print('\nStopping the preview. Camera resources will be released when Python exits.')
    finally:
        server.server_close()
    if store.error:
        raise SystemExit(f'Preview stopped: {store.error}')


if __name__ == '__main__':
    main()
