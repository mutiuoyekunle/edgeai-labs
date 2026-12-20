from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)

FIGURES = Path("figures")
FIGURES.mkdir(exist_ok=True)

df = pd.read_csv(
    "results/temperature_predictions.csv"
)

df["target_time"] = pd.to_datetime(
    df["target_time"], utc=True
)

sessions = list(df.groupby("session"))

# Figure 1: Actual versus predicted temperatures

fig, axes = plt.subplots(
    len(sessions), 1,
    figsize=(12, 8),
    squeeze=False
)

for ax, (session, group) in zip(axes.flat, sessions):

    ax.plot(
        group["target_time"],
        group["actual"],
        label="Actual",
        color="black"
    )

    ax.plot(
        group["target_time"],
        group["ridge_prediction"],
        label="Ridge",
        color="royalblue"
    )

    ax.plot(
        group["target_time"],
        group["persistence_prediction"],
        label="Persistence",
        color="darkorange",
        linestyle="--"
    )

    ax.set_title(f"Testing session {session}")
    ax.set_ylabel("CPU temperature (C)")
    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M")
    )
    ax.grid(alpha=0.2)
    ax.legend()

fig.supxlabel("Target time (UTC)")
fig.tight_layout()

fig.savefig(
    FIGURES / "01_actual_vs_forecast.png",
    dpi=160
)

plt.close(fig)

# Figure 2: Absolute forecasting errors

fig, axes = plt.subplots(
    len(sessions), 1,
    figsize=(12, 8),
    squeeze=False
)

for ax, (session, group) in zip(axes.flat, sessions):

    ridge_error = (
        group["actual"] - group["ridge_prediction"]
    ).abs()

    persistence_error = (
        group["actual"] - group["persistence_prediction"]
    ).abs()

    ax.plot(
        group["target_time"],
        ridge_error,
        label="Ridge",
        color="royalblue"
    )

    ax.plot(
        group["target_time"],
        persistence_error,
        label="Persistence",
        color="darkorange"
    )

    ax.set_title(f"Testing session {session}")
    ax.set_ylabel("Absolute error (C)")
    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M")
    )
    ax.grid(alpha=0.2)
    ax.legend()

    print(f"\nSession {session}")

    for name in ["ridge", "persistence"]:
        predicted = group[f"{name}_prediction"]

        mae = mean_absolute_error(
            group["actual"], predicted
        )

        rmse = mean_squared_error(
            group["actual"], predicted
        ) ** 0.5

        print(
            f"{name}: MAE={mae:.4f}, RMSE={rmse:.4f}"
        )

fig.supxlabel("Target time (UTC)")
fig.tight_layout()

fig.savefig(
    FIGURES / "02_forecast_errors.png",
    dpi=160
)

plt.close(fig)

print("\nForecast figures saved.")
