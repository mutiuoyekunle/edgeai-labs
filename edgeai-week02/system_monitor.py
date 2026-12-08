"""Publish Raspberry Pi health readings every ten seconds."""
import json
import time
from pathlib import Path

import psutil
from influxdb_client import Point
from edgeai_common import (
    DEVICE, influx_connection, mqtt_connection, send, store, utc_now
)

INTERVAL_S = 10


def temperature_c():
    path = Path("/sys/class/thermal/thermal_zone0/temp")
    try:
        return float(path.read_text().strip()) / 1000.0
    except (OSError, ValueError):
        return None


def main():
    client = mqtt_connection("monitor", report_status=True)
    influx = influx_connection()
    print(f"Monitoring {DEVICE}; Ctrl+C to stop", flush=True)
    try:
        while True:
            ts = utc_now()
            readings = {
                "mem_percent": round(psutil.virtual_memory().percent, 2)
            }
            temp = temperature_c()
            if temp is not None:
                readings["cpu_temp_c"] = round(temp, 2)

            message = {
                "schema": "edgeai.week02.v1",
                "device": DEVICE,
                "ts": ts.isoformat(),
                **readings,
            }

            try:
                send(
                    client,
                    f"edgeai/{DEVICE}/system",
                    json.dumps(message)
                )
                point = Point("system_monitor").tag("device", DEVICE)
                point = point.time(ts)
                for key, value in readings.items():
                    point = point.field(key, float(value))
                store(influx, point)
                print(f"{ts.isoformat()} {readings}", flush=True)
            except Exception as exc:
                print(f"Write failed; retrying: {exc}", flush=True)

            time.sleep(INTERVAL_S)

    except KeyboardInterrupt:
        print("Stopped by operator.")
    finally:
        try:
            send(
                client,
                f"edgeai/{DEVICE}/status",
                "offline",
                retain=True
            )
        except Exception:
            pass
        client.disconnect()
        client.loop_stop()
        influx.close()


if __name__ == "__main__":
    main()
