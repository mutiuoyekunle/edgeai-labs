cat > train_ridge_temperature_README.md <<'EOF'
# Ridge Temperature Forecasting Model

Date: 15 December 2026
Source: Week 9, Part B, Step 3
Original script: train_ridge_bearing.py
Adapted script: train_ridge_temperature.py

## Retained from the original script

- Ridge Regression.
- Alpha value of 1.0.
- Historical lag features.
- Training on earlier observations.
- Joblib model serialisation.
- JSON model metadata.

## Adaptations

1. Replaced normalised bearing vibration with CPU
   temperature measured in degrees Celsius.

2. Changed N_LAGS from 30 to 15.

3. Introduced HORIZON = 30 to predict temperatures
   30 minutes ahead rather than one recorded sample ahead.

4. Replaced NumPy sliding_window_view with explicit
   session-based forecasting window construction.

5. Selected the target using values[i + HORIZON].

6. Used sessions 1 and 2 for training and sessions
   3 and 4 for testing.

7. Removed the separate calibration dataset because
   alpha remains fixed and no anomaly threshold is tuned.

8. Introduced a scikit-learn pipeline containing
   StandardScaler and Ridge Regression.

9. Fitted feature scaling using training data only.

10. Shifted minute timestamps to the end of each
    averaging interval to represent when the average
    becomes available.

11. Added forecast_time and target_time to each window.

12. Saved training and testing windows separately.

13. Moved final performance evaluation to the
    evaluation script.

## Reason for using 15 lag features

The shortest recording session contains 55 one-minute
records. Using 30 lag features with a 30-minute forecast
horizon would produce no valid windows in that session.

Using 15 lag features produces 11 valid windows.

This choice was based on data availability, not evidence
that 15 is the optimal lag count.

## Recorded training results

Training records: 752
Testing records: 343
Training windows: 664
Testing windows: 255

| Session | Purpose | Forecasting windows |
| --- | --- | ---: |
| 1 | Training | 420 |
| 2 | Training | 244 |
| 3 | Testing | 244 |
| 4 | Testing | 11 |

Model file size: approximately 1.8 KB

## Verified training example

Forecast time: 8 December 2026, 16:17 UTC
Target time: 8 December 2026, 16:47 UTC
Latest input temperature: 52.9 C
Actual target temperature: 55.925 C

The actual target is a training label, not a prediction.

## Limitations

Only two recording sessions are available for training.
Forecasting windows overlap and are not independent
experimental trials.

The small model file does not establish runtime memory
consumption or inference latency.

## Execution

python train_ridge_temperature.py

## Outputs

models/temperature_ridge.joblib
models/temperature_model_metadata.json
data/temperature_train.csv
data/temperature_test.csv

## AI assistance

ChatGPT assisted with adapting the forecasting horizon,
session boundaries, scaling pipeline and code explanation.
The model was trained on the Raspberry Pi.
EOF
