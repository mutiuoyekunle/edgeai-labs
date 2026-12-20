# Temperature Forecast Visualisation

Date: 15 December 2026
Source: Week 9, Part C, Step 5
Original script: plot_ridge_forecasts.py
Adapted script: plot_temperature_forecasts.py

## Retained from the original script

- Matplotlib visualisation.
- Agg backend for headless Raspberry Pi operation.
- Actual versus forecast plots.
- Absolute forecasting error plots.
- Separate subplots for different recording groups.
- PNG output at 160 DPI.

## Adaptations

1. Loaded saved evaluation predictions rather than
   loading the model and generating predictions again.

2. Replaced healthy and unhealthy bearing plots
   with separate temperature testing sessions.

3. Replaced sample indices with UTC target timestamps.

4. Replaced normalised vibration with CPU temperature
   in degrees Celsius.

5. Added persistence predictions alongside actual
   temperatures and Ridge predictions.

6. Plotted absolute errors for both Ridge and
   persistence.

7. Removed the calibrated anomaly warning threshold.

8. Plotted all available testing windows instead of
   limiting the number to 350 per recording.

9. Added per-session MAE and RMSE calculations
   for both Ridge and persistence.

## Reasons for adaptations

Reading saved predictions ensures the visualisations
correspond to the previously evaluated results.

Separating sessions prevents the plots from drawing
misleading continuous lines across multi-day gaps.

Including persistence allows direct visual comparison
with the best-performing evaluated forecasting method.

## Execution

python plot_temperature_forecasts.py

## Expected outputs

figures/01_actual_vs_forecast.png
figures/02_forecast_errors.png

## Observations

Pending execution and inspection of the generated plots.

## Limitations

The testing sessions contain different numbers of
forecasting windows.

The plots alone cannot establish the cause of
temperature changes or forecasting errors.

## AI assistance

ChatGPT assisted with adapting the plotting script
and documenting the implementation changes.

## Execution results and graph observations

Executed successfully on 15 December 2026.

Both forecast figures were generated.

Session 3:
- Actual temperatures remained relatively stable
  around 53 to 56 C for most of the session.
- Ridge consistently overestimated temperatures.
- Persistence performed better during stable periods.
- Neither model anticipated the sudden temperature
  increase towards approximately 85 C.
- Both models produced large errors during the spike.

Session 4:
- Actual temperatures generally increased.
- Ridge followed the increasing temperature more
  closely than persistence.
- Ridge MAE was approximately 71.9% lower than
  persistence MAE in this session.

| Session | Model | MAE | RMSE |
| --- | --- | ---: | ---: |
| 3 | Ridge | 4.6487 | 5.7786 |
| 3 | Persistence | 1.3715 | 4.6291 |
| 4 | Ridge | 0.9802 | 1.1185 |
| 4 | Persistence | 3.4875 | 3.5399 |

## Additional limitations

Session 4 contains only 11 overlapping forecast
windows, limiting generalisation.

The cause of the sudden temperature spike has not
been independently verified.

The final minute of each recording session may
contain incomplete sampling.

CPU utilisation and workload information could be
investigated as additional forecasting features.

Real-time temperature thresholds could complement
forecasting as a protective mechanism.
