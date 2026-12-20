import json
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path.home() / "edgeai-week02")
)

from edgeai_common import (
    DEVICE,
    mqtt_connection,
    send,
    utc_now
)

TOPIC = "pi/vision/human"


class VisionPublisher:

    def __init__(self):
        self.client = mqtt_connection("vision")

    def publish(self, boxes, inference_ms):

        target = max(
            boxes,
            key=lambda box: box["confidence"],
            default=None
        )

        payload = {
            "device": DEVICE,
            "timestamp": utc_now().isoformat(),
            "detected": target is not None,
            "person_count": len(boxes),
            "position": target["position"] if target else "none",
            "cx": target["cx"] if target else None,
            "cy": target["cy"] if target else None,
            "confidence": target["confidence"] if target else None,
            "inference_ms": float(inference_ms)
        }

        send(
            self.client,
            TOPIC,
            json.dumps(payload)
        )

        return payload

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()
