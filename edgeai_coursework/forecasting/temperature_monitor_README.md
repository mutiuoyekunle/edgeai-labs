
## Dependency verification and troubleshooting

Date: 15 December 2026

Before installing additional dependencies, the forecasting
virtual environment was inspected using pip show and
a Python import test.

All three required integration packages were absent:
- paho-mqtt
- influxdb-client
- python-dotenv

The import test failed with:

ModuleNotFoundError: No module named 'paho'

The forecasting application uses a separate virtual
environment from the Week 2 implementation.

Therefore, the missing integration dependencies
needed to be installed in the forecasting environment.

Installation and subsequent verification results
are pending.

## Successful integration testing

Date: 15 December 2026

Dependency verification:
- pip check reported no broken requirements.
- All required integration imports succeeded.
- Python syntax verification passed.

Live forecasting results:

| Forecast time | Target time | Latest C | Predicted C | Inference ms |
| --- | --- | ---: | ---: | ---: |
| 23:28 | 23:58 | 59.87 | 60.45 | 24.498 |
| 23:29 | 23:59 | 60.60 | 61.01 | 2.036 |

Independent MQTT verification:
- Authenticated Mosquitto subscription succeeded.
- Forecast generated at 23:31 was received.
- Target time: 00:01.
- Predicted temperature: 60.8021 C.

Independent InfluxDB verification:
- Measurement: ai_temperature_forecast.
- Field: predicted_cpu_temp_c.
- Device: edgeai.
- Model: ridge.
- Target time: 00:03.
- Stored prediction: 60.9923 C.

The Week 2 connection helper was reused without
modification.

Live forecast accuracy has not yet been evaluated.

## Grafana integration

Date: 15 December 2026

Dashboard: CPU Temperature Forecasting
Panel: Actual vs Predicted CPU Temperature

Actual measurements are retrieved from system_monitor
and aggregated into one-minute averages.

Ridge predictions are retrieved from
ai_temperature_forecast.

Initially, only actual temperatures appeared because
the dashboard displayed the last 30 minutes.

Changing the time range to now-30m through now+30m
successfully displayed both actual and predicted
temperatures.

The initial gap between the two series is expected
because the forecasting application was recently started.

The dashboard confirms successful visualisation,
but does not yet establish live forecasting accuracy.
