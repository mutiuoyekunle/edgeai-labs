import json
import sys
import time
from pathlib import Path

import joblib
import pandas as pd

from influxdb_client import Point

# Reuse the lecturer's Week 2 connection helper
sys.path.insert(
    0, str(Path.home() / "edgeai-week02")
)

from edgeai_common import (
    DEVICE,
    BUCKET,
    ORG,
    influx_connection,
    mqtt_connection,
    send,
    store
)

BASE = Path(__file__).resolve().parent

metadata = json.loads(
    (BASE / "models/temperature_model_metadata.json")
    .read_text()
)

N_LAGS = metadata["n_lags"]
HORIZON = metadata["horizon_minutes"]

TOPIC = f"edgeai/{DEVICE}/forecast"
MEASUREMENT = "ai_temperature_forecast"

model = joblib.load(
    BASE / "models/temperature_ridge.joblib"
)


def get_history(influx, end):

    start = end - pd.Timedelta(minutes=N_LAGS)

    query = f'''
    from(bucket: "{BUCKET}")
      |> range(
          start: {start.isoformat()},
          stop: {end.isoformat()}
      )
      |> filter(fn: (r) =>
          r._measurement == "system_monitor")
      |> filter(fn: (r) =>
          r._field == "cpu_temp_c")
      |> filter(fn: (r) =>
          r.device == "{DEVICE}")
    '''

    tables = influx.query_api().query(
        query=query, org=ORG
    )

    rows = [
        {
            "_time": record.get_time(),
            "cpu_temp_c": record.get_value()
        }
        for table in tables
        for record in table.records
    ]

    if not rows:
        return None

    df = pd.DataFrame(rows)

    df["_time"] = pd.to_datetime(
        df["_time"], utc=True
    )

    # Match the training preprocessing
    history = (
        df.set_index("_time")["cpu_temp_c"]
        .resample("1min")
        .mean()
    )

    expected = pd.date_range(
        start=start,
        periods=N_LAGS,
        freq="1min"
    )

    history = history.reindex(expected)

    # Never forecast across missing minutes
    if history.isna().any():
        return None

    return history.to_numpy()


def main():

    influx = influx_connection()
    client = mqtt_connection("forecast")

    last_forecast = None

    print("Live temperature forecasting started.")
    print("MQTT topic:", TOPIC)
    print("Forecast horizon:", HORIZON, "minutes")

    try:
        while True:

            # Allow five seconds for recent writes
            end = (
                pd.Timestamp.now(tz="UTC")
                - pd.Timedelta(seconds=5)
            ).floor("min")

            if end == last_forecast:
                time.sleep(5)
                continue

            try:
                history = get_history(influx, end)

                if history is None:
                    print(
                        "Waiting for 15 consecutive "
                        "completed minutes.",
                        flush=True
                    )
                    time.sleep(10)
                    continue

                features = pd.DataFrame(
                    [history],
                    columns=[
                        f"lag_{i}"
                        for i in range(N_LAGS)
                    ]
                )

                started = time.perf_counter()

                predicted = float(
                    model.predict(features)[0]
                )

                inference_ms = (
                    time.perf_counter() - started
                ) * 1000

                persistence = float(history[-1])

                target = end + pd.Timedelta(
                    minutes=HORIZON
                )

                payload = {
                    "device": DEVICE,
                    "forecast_time": end.isoformat(),
                    "target_time": target.isoformat(),
                    "horizon_minutes": HORIZON,
                    "latest_cpu_temp_c": persistence,
                    "predicted_cpu_temp_c": predicted,
                    "persistence_cpu_temp_c": persistence,
                    "inference_ms": inference_ms
                }

                send(
                    client,
                    TOPIC,
                    json.dumps(payload)
                )

                point = (
                    Point(MEASUREMENT)
                    .tag("device", DEVICE)
                    .tag("model", "ridge")
                    .field(
                        "predicted_cpu_temp_c",
                        predicted
                    )
                    .field(
                        "persistence_cpu_temp_c",
                        persistence
                    )
                    .field(
                        "latest_cpu_temp_c",
                        persistence
                    )
                    .field(
                        "horizon_minutes",
                        HORIZON
                    )
                    .field(
                        "forecast_time",
                        end.isoformat()
                    )
                    .field(
                        "inference_ms",
                        inference_ms
                    )
                    .time(target.to_pydatetime())
                )

                store(influx, point)

                print(
                    f"\nForecast time: {end}\n"
                    f"Target time: {target}\n"
                    f"Latest: {persistence:.2f} C\n"
                    f"Ridge: {predicted:.2f} C\n"
                    f"Inference: {inference_ms:.3f} ms\n"
                    "MQTT + InfluxDB OK",
                    flush=True
                )

                last_forecast = end

            except Exception as exc:
                print(
                    f"Forecast failed: {exc}",
                    flush=True
                )

            time.sleep(5)

    except KeyboardInterrupt:
        print("Forecasting stopped.")

    finally:
        client.disconnect()
        client.loop_stop()
        influx.close()


if __name__ == "__main__":
    main()
