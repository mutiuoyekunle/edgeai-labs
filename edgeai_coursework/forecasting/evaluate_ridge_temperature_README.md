# Temperature Forecasting Evaluation

Date: 15 December 2026
Source: Week 9, Part B, Step 4
Original script: evaluate_ridge_bearing.py
Adapted script: evaluate_ridge_temperature.py

## Retained from the original script

- Loading the trained Ridge model using Joblib.
- Persistence baseline.
- Training mean baseline.
- Mean Absolute Error (MAE).
- Root Mean Squared Error (RMSE).
- JSON evaluation results.

## Adaptations

1. Loaded the temperature model and its metadata
   instead of the bearing model.

2. Loaded previously constructed testing windows
   rather than rebuilding one-sample-ahead windows.

3. Evaluated predictions 30 minutes ahead.

4. Used the latest available temperature as the
   persistence prediction.

5. Calculated the training mean using only the
   earlier training sessions.

6. Removed healthy and unhealthy bearing comparisons
   because the temperature dataset has no such labels.

7. Removed calibration-based anomaly warning limits
   and warning fractions.

8. Added separate Ridge evaluation for each testing
   session.

9. Saved actual temperatures, Ridge predictions,
   baseline predictions and timestamps to CSV.

10. Retained errors in degrees Celsius instead of
    normalised vibration units.

## Recorded results

Forecast horizon: 30 minutes
Testing windows: 255

| Method | MAE (C) | RMSE (C) |
| --- | ---: | ---: |
| Persistence | 1.4628 | 4.5875 |
| Training mean | 5.4614 | 6.3799 |
| Ridge Regression | 4.4904 | 5.6573 |

## Ridge results per session

| Session | Windows | MAE (C) | RMSE (C) |
| --- | ---: | ---: | ---: |
| 3 | 244 | 4.6487 | 5.7786 |
| 4 | 11 | 0.9802 | 1.1185 |

## Observations

Persistence achieved lower MAE and RMSE than Ridge.

Ridge achieved lower MAE and RMSE than the training
mean baseline.

The difference between the two testing sessions
requires further investigation using forecast plots.

## Limitations

Session 3 contributes 244 of the 255 testing windows.
Overall results are therefore dominated by session 3.

The reasons for the forecasting errors have not yet
been established.

The model has not been retrained or tuned using
these testing results.

## Execution

python evaluate_ridge_temperature.py

## Outputs

results/evaluation.json
results/temperature_predictions.csv

## AI assistance

ChatGPT assisted with adapting the evaluation script
and explaining the baseline comparisons.
All recorded metrics were produced by executing the
script on the Raspberry Pi.
