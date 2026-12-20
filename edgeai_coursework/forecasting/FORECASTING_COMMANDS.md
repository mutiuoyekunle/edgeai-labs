# Week 9 - CPU Temperature Forecasting Commands

Coursework: Task 3
Implementation date: 15 December 2026

This document records the commands used during the
adaptation of the Week 9 forecasting methodology to
Raspberry Pi CPU temperature forecasting.

Individual script README files explain the adaptations,
technical decisions, results and limitations.

## 1. Raspberry Pi connection

```bash
ssh edgeai@10.125.124.166
```

## 2. System and infrastructure verification

```bash
hostname
date
docker ps
systemctl is-active system_monitor.service
df -h /
```

## 3. Load existing Week 2 configuration

```bash
cd ~/edgeai-week02

set -a
source .env
set +a
```

Existing credentials are reused without copying them
into the forecasting source code.

## 4. Verify InfluxDB export options

```bash
docker exec w02-influxdb influx query --help
```

Confirmed that the --raw option was available for
exporting query results.

## 5. Export historical CPU temperature data

```bash
mkdir -p ~/edgeai_coursework/forecasting/data

docker exec w02-influxdb influx query \
  --org "$INFLUX_ORG" \
  --token "$INFLUX_TOKEN" \
  --raw \
  'from(bucket: "cpu_data")
    |> range(start: -30d)
    |> filter(fn: (r) => r._measurement == "system_monitor")
    |> filter(fn: (r) => r._field == "cpu_temp_c")' \
  > ~/edgeai_coursework/forecasting/data/cpu_temperature_raw.csv
```

This query was adapted from the Week 2 InfluxDB
querying methodology.

The requested query range was 30 days, but the
available measurements covered approximately seven
days due to retention and recording availability.

## 6. Verify exported data

```bash
cd ~/edgeai_coursework/forecasting/data

ls -lh cpu_temperature_raw.csv

wc -l cpu_temperature_raw.csv

head -n 8 cpu_temperature_raw.csv

tail -n 5 cpu_temperature_raw.csv
```

Recorded results:
- File size: 852 KB
- CSV lines: 6542
- Actual temperature readings: 6537
- First reading: 8 December 2026
- Last reading: 15 December 2026

CSV line count includes annotation and header rows.

## 7. Forecasting virtual environment

Environment setup commands:

```bash
cd ~/edgeai_coursework/forecasting

python3 -m venv .venv

source .venv/bin/activate

python -m pip install numpy pandas scikit-learn matplotlib joblib
```

The forecasting environment is separate from the
camera and Week 2 virtual environments.

The exact original package installation versions
should be confirmed from the installed environment.

## 8. Explore historical data

```bash
python - <<'PY'
import pandas as pd

df = pd.read_csv(
    "data/cpu_temperature_raw.csv",
    comment="#"
)

df["_time"] = pd.to_datetime(df["_time"], utc=True)
df = df.sort_values("_time")

print("Total readings:", len(df))
print("First reading:", df["_time"].min())
print("Last reading:", df["_time"].max())

print("\nTemperature statistics:")
print(df["_value"].describe())

print("\nReadings per day:")
print(df.groupby(df["_time"].dt.date).size())

print("\nMissing values:")
print(df[["_time", "_value"]].isna().sum())

print("\nLargest gaps between readings:")
print(df["_time"].diff().nlargest(10))
PY
```

Recorded observations:
- 6537 temperature readings.
- Minimum temperature: 36.4 C.
- Maximum temperature: 90.3 C.
- Mean temperature: 58.1654 C.
- No missing timestamp or temperature values.
- Four separate recording periods.
- Largest recording gap exceeded three days.

The lecturer was contacted regarding the historical
data coverage limitation.

## 9. Prepare temperature data

Original Week 9 script:
prepare_bearing_data.py

Adapted script:

```bash
nano prepare_temperature_data.py
```

Execute:

```bash
python prepare_temperature_data.py

ls -lh data/

head -n 10 data/cpu_temperature_prepared.csv
```

Recorded results:
- Session 1: 464 one-minute records.
- Session 2: 288 one-minute records.
- Session 3: 288 one-minute records.
- Session 4: 55 one-minute records.
- Total: 1095 prepared records.
- Missing minutes within sessions: 0.

Output:
data/cpu_temperature_prepared.csv

Detailed adaptations:
prepare_temperature_data_README.md

## 10. Train Ridge Regression model

Original Week 9 script:
train_ridge_bearing.py

Adapted script:

```bash
nano train_ridge_temperature.py
```

Execute:

```bash
python train_ridge_temperature.py

ls -lh models/

cat models/temperature_model_metadata.json
```

Model configuration:
- Ridge Regression.
- Alpha: 1.0.
- Lag features: 15.
- Forecast horizon: 30 minutes.
- Training sessions: 1 and 2.
- Testing sessions: 3 and 4.

Recorded results:
- Training records: 752.
- Testing records: 343.
- Training windows: 664.
- Testing windows: 255.

Outputs:
models/temperature_ridge.joblib
models/temperature_model_metadata.json
data/temperature_train.csv
data/temperature_test.csv

Detailed adaptations:
train_ridge_temperature_README.md

## 11. Evaluate forecasting performance

Original Week 9 script:
evaluate_ridge_bearing.py

Adapted script:

```bash
nano evaluate_ridge_temperature.py
```

Execute:

```bash
python evaluate_ridge_temperature.py

cat results/evaluation.json

ls -lh results/
```

Recorded results:

| Method | MAE (C) | RMSE (C) |
| --- | ---: | ---: |
| Persistence | 1.4628 | 4.5875 |
| Training mean | 5.4614 | 6.3799 |
| Ridge | 4.4904 | 5.6573 |

Persistence performed better overall than Ridge.

Outputs:
results/evaluation.json
results/temperature_predictions.csv

Detailed adaptations:
evaluate_ridge_temperature_README.md

## 12. Generate forecasting graphs

Original Week 9 script:
plot_ridge_forecasts.py

Adapted script:

```bash
nano plot_temperature_forecasts.py
```

Execute:

```bash
python plot_temperature_forecasts.py

ls -lh figures/
```

Generated figures:
figures/01_actual_vs_forecast.png
figures/02_forecast_errors.png

Session-level results:

| Session | Model | MAE (C) | RMSE (C) |
| --- | --- | ---: | ---: |
| 3 | Ridge | 4.6487 | 5.7786 |
| 3 | Persistence | 1.3715 | 4.6291 |
| 4 | Ridge | 0.9802 | 1.1185 |
| 4 | Persistence | 3.4875 | 3.5399 |

Detailed adaptations:
plot_temperature_forecasts_README.md

## 13. Transfer forecasting figures to Mac

Run from the Mac terminal, outside the Pi SSH session:

```bash
scp edgeai@10.125.124.166:~/edgeai_coursework/forecasting/figures/*.png ~/Downloads/
```

Open the generated figures:

```bash
open ~/Downloads/01_actual_vs_forecast.png

open ~/Downloads/02_forecast_errors.png
```

## 14. Check live integration dependencies

```bash
python -m pip show paho-mqtt influxdb-client python-dotenv
```

```bash
python -c "import paho.mqtt.client, influxdb_client, dotenv; print('All dependencies available')"
```

Observed error:

ModuleNotFoundError: No module named 'paho'

All three packages were missing from the forecasting
virtual environment.

## 15. Install missing integration dependencies

```bash
python -m pip install "paho-mqtt>=2.1,<3" "influxdb-client>=1.48,<2" "python-dotenv>=1.0,<2"
```

Verify installation:

```bash
python -m pip check

python -c "import paho.mqtt.client, influxdb_client, dotenv; print('All dependencies available')"

python -m pip show paho-mqtt influxdb-client python-dotenv
```

Successful verification:
- No broken requirements found.
- All dependencies available.

## 16. Inspect existing Week 2 connection helper

```bash
ls -lh ~/edgeai-week02/edgeai_common.py
```

Check function signatures:

```bash
grep -nE '^(def |DEVICE|BUCKET|ORG)' ~/edgeai-week02/edgeai_common.py
```

Inspect implementation:

```bash
sed -n '1,85p' ~/edgeai-week02/edgeai_common.py
```

Confirmed:
- Automatic loading of existing .env configuration.
- MQTT username and password authentication.
- MQTT QoS 1.
- Publication acknowledgement.
- MQTT reconnection configuration.
- Synchronous InfluxDB writes.
- JSON serialisation required in the calling script.

The existing connection helper was reused without
modification.

## 17. Create live forecasting application

Original Week 9 script:
bearing_monitor.py

Adapted script:

```bash
nano temperature_monitor.py
```

Verify Python syntax:

```bash
python -m py_compile temperature_monitor.py
```

Execute:

```bash
python temperature_monitor.py
```

Recorded live forecasting results:

| Forecast time | Target time | Latest C | Ridge C | Inference ms |
| --- | --- | ---: | ---: | ---: |
| 23:28 | 23:58 | 59.87 | 60.45 | 24.498 |
| 23:29 | 23:59 | 60.60 | 61.01 | 2.036 |

MQTT publication and InfluxDB writes completed
successfully.

Detailed adaptations:
temperature_monitor_README.md

## 18. Independently verify MQTT publication

Leave temperature_monitor.py running.

Open a separate SSH connection:

```bash
ssh edgeai@10.125.124.166

cd ~/edgeai-week02

set -a; source .env; set +a
```

Subscribe to the forecasting topic:

```bash
docker exec w02-mosquitto mosquitto_sub \
  -h localhost \
  -u "$MQTT_USER" \
  -P "$MQTT_PASS" \
  -t "edgeai/edgeai/forecast" \
  -v -C 1
```

Recorded result:
- Forecast time: 15 December 2026, 23:31 UTC.
- Target time: 16 December 2026, 00:01 UTC.
- Predicted temperature: 60.8021 C.
- Authenticated MQTT subscription successful.

## 19. Independently verify InfluxDB storage

```bash
docker exec w02-influxdb influx query \
  --org "$INFLUX_ORG" \
  --token "$INFLUX_TOKEN" \
  'from(bucket: "cpu_data")
    |> range(start: -1h, stop: 1h)
    |> filter(fn: (r) =>
        r._measurement == "ai_temperature_forecast")
    |> filter(fn: (r) =>
        r._field == "predicted_cpu_temp_c")
    |> last()'
```

Recorded result:
- Measurement: ai_temperature_forecast.
- Field: predicted_cpu_temp_c.
- Device: edgeai.
- Model: ridge.
- Target time: 16 December 2026, 00:03 UTC.
- Predicted temperature: 60.9923 C.

The query includes future timestamps because forecasts
are stored against their target time.

## 20. Grafana dashboard

Grafana address:
http://10.125.124.166:3000

Dashboard:
CPU Temperature Forecasting

Panel:
Actual vs Predicted CPU Temperature

### Query A: Actual CPU temperature

```flux
from(bucket: "cpu_data")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "system_monitor")
  |> filter(fn: (r) => r._field == "cpu_temp_c")
  |> filter(fn: (r) => r.device == "edgeai")
  |> aggregateWindow(
      every: 1m,
      fn: mean,
      createEmpty: false
  )
  |> set(key: "_field", value: "Actual")
```

### Query B: Ridge temperature forecast

```flux
from(bucket: "cpu_data")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) =>
      r._measurement == "ai_temperature_forecast")
  |> filter(fn: (r) =>
      r._field == "predicted_cpu_temp_c")
  |> filter(fn: (r) => r.device == "edgeai")
  |> set(key: "_field", value: "Ridge forecast")
```

Verified dashboard configuration:
- Visualisation: Time series.
- Unit: Celsius.
- From: now-30m.
- To: now+30m.

Initially, only actual temperatures were displayed
because the dashboard was restricted to historical time.

Extending the time range to include future timestamps
successfully displayed both series.

Recommended refresh interval: one minute.

## 21. Stop and restart forecasting

Stop the running application:

Ctrl+C

Restart:

```bash
cd ~/edgeai_coursework/forecasting

source .venv/bin/activate

python temperature_monitor.py
```

Stopping the forecasting application does not require
stopping Docker or the system_monitor service.

## 22. Individual adaptation documentation

```bash
nano prepare_temperature_data_README.md

nano train_ridge_temperature_README.md

nano evaluate_ridge_temperature_README.md

nano plot_temperature_forecasts_README.md

nano temperature_monitor_README.md
```

Verify documentation files:

```bash
ls -lh *_README.md
```

## 23. Outstanding limitations

- Historical measurements span more than seven days
  but do not provide seven continuous days of data.
- Lecturer confirmation regarding data coverage
  remains pending.
- Ridge did not outperform persistence overall.
- Live forecasting accuracy has not been evaluated.
- Automatic startup and simultaneous operation with
  human detection are covered under Task 4.

## 24. AI assistance

ChatGPT assisted with understanding the Week 9
methodology, adapting scripts, troubleshooting,
explaining experimental results and organising
technical documentation.

Experimental measurements were obtained by executing
the applications on the Raspberry Pi.

This command reference was reconstructed from the
development conversation and recorded terminal output.
It is not a complete shell history.
