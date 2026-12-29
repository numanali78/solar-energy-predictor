"""Offline inference using a saved weather example. Run from the repository root."""
import numpy as np
import pandas as pd
from src.train import predict


def sample(capacity=5.0):
    frame = pd.read_csv("data/peshawar_sample.csv", index_col="time", parse_dates=True)
    frame = frame.loc["2026-12-26"].copy()
    assert frame.index.equals(pd.date_range("2026-12-26", periods=24, freq="h"))
    frame["power_kw"] = capacity * predict(np.load("models/solar.npy"), frame)
    frame["energy_kwh"] = frame.power_kw * 1.0  # 1 hour per row
    return frame


if __name__ == "__main__":
    day = sample()
    print("Offline Peshawar sample | 26 Dec 2026 | 5 kW")
    print(f"Estimated energy {day.energy_kwh.sum():.2f} kWh, peak {day.power_kw.max():.2f} kW")
    print(pd.read_csv("experiment_log.csv").to_string(index=False))
