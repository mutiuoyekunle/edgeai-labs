"""Matrix benchmark published to MQTT and InfluxDB."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import json
import time
import numpy as np
from influxdb_client import Point
from edgeai_common import (
    DEVICE, influx_connection, mqtt_connection, send, store, utc_now
)

SIZES = (500, 1000, 2000)
REPEATS = 3


def main():
    rng = np.random.default_rng(2026)
    client = mqtt_connection("benchmark")
    influx = influx_connection()
    try:
        a0 = np.ones((32, 32), dtype=np.float32)
        _ = a0 @ a0  # Warm-up is not timed.
        for size in SIZES:
            for trial in range(1, REPEATS + 1):
                a = rng.random((size, size), dtype=np.float32)
                b = rng.random((size, size), dtype=np.float32)
                start = time.perf_counter()
                _ = a @ b
                elapsed = time.perf_counter() - start
                ts = utc_now()

                result = {
                    "schema": "edgeai.week02.v1",
                    "device": DEVICE,
                    "ts": ts.isoformat(),
                    "matrix_size": size,
                    "trial": trial,
                    "duration_s": round(elapsed, 5),
                }
                send(
                    client, f"edgeai/{DEVICE}/benchmark",
                    json.dumps(result)
                )
                point = (
                    Point("cpu_benchmark")
                    .tag("device", DEVICE)
                    .tag("matrix_size", str(size))
                    .field("duration_s", float(elapsed))
                    .field("trial", trial)
                    .time(ts)
                )
                store(influx, point)
                print(
                    f"size={size} trial={trial} "
                    f"duration={elapsed:.4f}s | MQTT + DB OK"
                )
        print("Benchmark complete: 9 measurements written.")
    finally:
        client.disconnect()
        client.loop_stop()
        influx.close()


if __name__ == "__main__":
    main()
