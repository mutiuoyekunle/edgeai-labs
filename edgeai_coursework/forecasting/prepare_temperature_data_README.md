cd ~/edgeai_coursework/forecasting

cat > prepare_temperature_data_README.md <<'EOF'
# Temperature Data Preparation

Date: 15 December 2026
Source: Week 9, Part A, Step 2
Original script: prepare_bearing_data.py
Adapted script: prepare_temperature_data.py

## Purpose

Adapt the lecturer's bearing data preparation
methodology to historical Raspberry Pi CPU temperature
measurements for coursework Task 3.

## Adaptations

1. Replaced Healthy.csv and Unhealthy data.csv with
   cpu_temperature_raw.csv exported from InfluxDB.

2. Ignored InfluxDB CSV annotation rows using comment="#".

3. Converted timestamps to UTC datetime values and
   sorted the observations chronologically.

4. Added duplicate timestamp removal.

5. Replaced the original fixed dataset selection with
   all available exported temperature readings.

6. Identified independent recording sessions whenever
   consecutive readings were more than one minute apart.

7. Resampled each session independently into one-minute
   averages using Pandas resample("1min").mean().

8. Preserved session identifiers to prevent forecasting
   windows from crossing missing recording periods.

9. Retained temperatures in degrees Celsius rather than
   normalising vibration measurements.

10. Moved chronological splitting and feature scaling
    to the training script.

## Reason for session separation

The dataset contains substantial gaps between recording
periods. The largest gap exceeds three days.

Interpolating across these periods would introduce
unobserved temperatures. Joining the sessions directly
would incorrectly represent readings several days apart
as consecutive one-minute observations.

## Recorded results

Original readings: 6537
Historical coverage: 8 to 15 December 2026
Raw temperature minimum: 36.4 C
Raw temperature maximum: 90.3 C
Raw temperature mean: 58.1654 C

| Session | Original readings | One-minute records |
| --- | ---: | ---: |
| 1 | 2771 | 464 |
| 2 | 1721 | 288 |
| 3 | 1717 | 288 |
| 4 | 328 | 55 |
| Total | 6537 | 1095 |

Missing minutes within individual sessions: 0

## Limitations

The dataset spans more than seven days but does not
contain seven days of continuous measurements.

The lecturer has been contacted for clarification.

The one-minute session separation threshold is an
implementation decision, not a prescribed lab setting.

The first and last minute of each session may contain
fewer observations than a complete minute.

## Execution

python prepare_temperature_data.py

## Output

data/cpu_temperature_prepared.csv

## AI assistance

ChatGPT assisted with adapting the supplied methodology,
explaining the code and identifying missing data risks.
The adapted script was executed on the Raspberry Pi.
EOF
