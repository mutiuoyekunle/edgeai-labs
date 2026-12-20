import pandas as pd

# Load historical temperature readings
df = pd.read_csv(
    "data/cpu_temperature_raw.csv",
    comment="#"
)

df["_time"] = pd.to_datetime(df["_time"], utc=True)

df = df.sort_values("_time")
df = df.drop_duplicates(subset="_time")

# Identify separate recording sessions
df["session"] = (
    df["_time"].diff() > pd.Timedelta(minutes=1)
).cumsum() + 1

prepared = []

# Resample each session independently
for session, group in df.groupby("session"):

    minute_data = (
        group.set_index("_time")["_value"]
        .resample("1min")
        .mean()
        .rename("cpu_temp_c")
        .reset_index()
    )

    minute_data["session"] = session

    prepared.append(minute_data)

    print(f"\nSession {session}")
    print("Original readings:", len(group))
    print("Start:", group["_time"].min())
    print("End:", group["_time"].max())
    print("One-minute records:", len(minute_data))
    print("Missing minutes:",
          minute_data["cpu_temp_c"].isna().sum())

# Combine prepared sessions
result = pd.concat(prepared, ignore_index=True)

result.to_csv(
    "data/cpu_temperature_prepared.csv",
    index=False
)

print("\nTotal prepared records:", len(result))
print("Total missing values:",
      result["cpu_temp_c"].isna().sum())

print("\nPrepared data:")
print(result.head(10))
