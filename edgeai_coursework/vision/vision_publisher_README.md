## Dependency verification results

Date: 16 December 2026

The integration import test passed successfully.

The existing OpenCV, NumPy, PyTorch, Ultralytics
and Picamera2 imports also passed.

No changes to the existing detector or camera
configuration were necessary.

## MQTT publisher implementation

Original source:
Week 2 edgeai_common.py

New script:
vision_publisher.py

## Adaptations and design decisions

1. Reused the existing authenticated MQTT connection.
2. Reused QoS 1 publishing and acknowledgement.
3. Used the coursework topic pi/vision/human.
4. Separated MQTT communication from detection logic.
5. Selected the highest-confidence person when
   multiple people were detected.
6. Represented no detection explicitly using
   detected=false and null coordinates.
7. Included timestamps, confidence, person count,
   position and inference latency.
8. Left movement command generation to Node-RED.
9. Published numerical metadata rather than images.

## Limitations

Highest-confidence selection does not guarantee
consistent tracking of the same individual.

MQTT publication is synchronous and may introduce
additional processing latency.

## Testing

Independent synthetic-message testing pending.

## AI assistance

ChatGPT assisted with publisher implementation,
code explanation and integration test design.
