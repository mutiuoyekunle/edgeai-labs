import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DATA = Path("data")
MODELS = Path("models")
MODELS.mkdir(exist_ok=True)

N_LAGS = 15
HORIZON = 30
ALPHA = 1.0

df = pd.read_csv(
    DATA / "cpu_temperature_prepared.csv"
)

df["_time"] = pd.to_datetime(df["_time"], utc=True)

# Label each minute by its end time,
# when its average becomes available.
df["_time"] += pd.Timedelta(minutes=1)

df = df.sort_values("_time")


def lagged(data):
    rows = []

    for session, group in data.groupby("session"):
        group = group.sort_values("_time")

        values = group["cpu_temp_c"].to_numpy()
        times = group["_time"].tolist()

        for i in range(N_LAGS - 1,
                       len(values) - HORIZON):

            history = values[i - N_LAGS + 1:i + 1]
            target = values[i + HORIZON]

            rows.append({
                "session": session,
                "forecast_time": times[i],
                "target_time": times[i + HORIZON],
                **{
                    f"lag_{j}": value
                    for j, value in enumerate(history)
                },
                "actual": target
            })

    return pd.DataFrame(rows)


# Chronological split
train = df[df["session"].isin([1, 2])]
test = df[df["session"].isin([3, 4])]

train_windows = lagged(train)
test_windows = lagged(test)

features = [f"lag_{j}" for j in range(N_LAGS)]

x_train = train_windows[features]
y_train = train_windows["actual"]

# Fit scaling and Ridge using training data only
model = make_pipeline(
    StandardScaler(),
    Ridge(alpha=ALPHA)
)

model.fit(x_train, y_train)

# Save model and datasets
joblib.dump(model, MODELS / "temperature_ridge.joblib")

train_windows.to_csv(
    DATA / "temperature_train.csv", index=False
)

test_windows.to_csv(
    DATA / "temperature_test.csv", index=False
)

metadata = {
    "n_lags": N_LAGS,
    "horizon_minutes": HORIZON,
    "alpha": ALPHA,
    "training_sessions": [1, 2],
    "testing_sessions": [3, 4],
    "training_windows": len(train_windows),
    "testing_windows": len(test_windows)
}

(MODELS / "temperature_model_metadata.json").write_text(
    json.dumps(metadata, indent=2)
)

print("Training records:", len(train))
print("Testing records:", len(test))

print("\nTraining windows:", len(train_windows))
print("Testing windows:", len(test_windows))

print("\nTraining windows per session:")
print(train_windows.groupby("session").size())

print("\nTesting windows per session:")
print(test_windows.groupby("session").size())

print("\nFirst training example:")
print(train_windows.iloc[0])

print("\nModel trained and saved successfully.")
