import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)

DATA = Path("data")
MODELS = Path("models")
RESULTS = Path("results")

RESULTS.mkdir(exist_ok=True)

metadata = json.loads(
    (MODELS / "temperature_model_metadata.json").read_text()
)

N_LAGS = metadata["n_lags"]

model = joblib.load(
    MODELS / "temperature_ridge.joblib"
)

test = pd.read_csv(DATA / "temperature_test.csv")

prepared = pd.read_csv(
    DATA / "cpu_temperature_prepared.csv"
)

train = prepared[
    prepared["session"].isin(metadata["training_sessions"])
]

features = [f"lag_{j}" for j in range(N_LAGS)]

x_test = test[features]
y_test = test["actual"].to_numpy()

# Ridge Regression predictions
ridge = model.predict(x_test)

# Persistence baseline
persistence = x_test.iloc[:, -1].to_numpy()

# Training mean baseline
training_mean = np.full(
    len(y_test),
    train["cpu_temp_c"].mean()
)


def scores(actual, predicted):
    return {
        "MAE": float(
            mean_absolute_error(actual, predicted)
        ),
        "RMSE": float(
            np.sqrt(mean_squared_error(actual, predicted))
        )
    }


results = {
    "horizon_minutes": metadata["horizon_minutes"],
    "test_windows": len(test),
    "persistence": scores(y_test, persistence),
    "training_mean": scores(y_test, training_mean),
    "ridge": scores(y_test, ridge)
}

# Save predictions for plotting
test["ridge_prediction"] = ridge
test["persistence_prediction"] = persistence
test["training_mean_prediction"] = training_mean

test["absolute_error"] = np.abs(y_test - ridge)

test.to_csv(
    RESULTS / "temperature_predictions.csv",
    index=False
)

(RESULTS / "evaluation.json").write_text(
    json.dumps(results, indent=2)
)

print("30-minute forecasting evaluation")
print("Testing windows:", len(test))

for name in ["persistence", "training_mean", "ridge"]:
    print(
        f"{name:15s} "
        f"MAE={results[name]['MAE']:.4f} C  "
        f"RMSE={results[name]['RMSE']:.4f} C"
    )

print("\nRidge results per testing session:")

for session, group in test.groupby("session"):
    print(
        "Session:", session,
        "Windows:", len(group),
        scores(group["actual"], group["ridge_prediction"])
    )

print("\nFirst five predictions:")

print(test[[
    "forecast_time",
    "target_time",
    "actual",
    "ridge_prediction",
    "persistence_prediction"
]].head())

print("\nEvaluation results saved.")

