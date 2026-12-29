import numpy as np
import pandas as pd
from src.train import predict

weights = np.load("models/solar.npy")

def forecast(payload,zone,capacity):
    c = payload["current"]
    now = pd.Timestamp(c["time"],unit="s",tz="UTC").tz_convert(zone)
    current = pd.DataFrame({"temperature":[c["temperature_2m"]],"ghi":[c["shortwave_radiation"]]})
    if current.isna().any().any() or any(c[k] is None for k in ("cloud_cover","wind_speed_10m")):
        raise ValueError("Missing current conditions")
    a = pd.DataFrame(payload["hourly"])
    a.index = pd.to_datetime(a.pop("time"),unit="s",utc=True).dt.tz_convert(zone)
    if not (a.index.to_series().diff().iloc[1:] == pd.Timedelta(hours=1)).all():
        raise ValueError("Non-hourly forecast")
    a["temperature"] = a.temperature_2m
    a["ghi"] = a.shortwave_radiation.shift(-1)
    a = a.iloc[:-1][["temperature","ghi"]].copy()
    if a.isna().any().any():
        raise ValueError("Incomplete forecast")
    a["power_kw"] = predict(weights,a)*capacity
    a["end"] = a.index + pd.Timedelta(hours=1)
    dates = pd.date_range(now.date(),periods=3,tz=zone,nonexistent="shift_forward",ambiguous=True)
    def window(left,right):
        frame = a[(a.end>left)&(a.index<right)].copy()
        frame.index = frame.index.where(frame.index>=left,left)
        frame["end"] = frame.end.clip(upper=right)
        hours = (frame.end-frame.index)/pd.Timedelta(hours=1)
        if not np.isclose(hours.sum(),(right-left)/pd.Timedelta(hours=1)):
            raise ValueError("Incomplete day")
        frame["energy_kwh"] = frame.power_kw*hours
        return frame
    today,tomorrow = [window(l,r) for l,r in zip(dates,dates[1:])]
    return now,predict(weights,current)[0]*capacity,today,tomorrow,window(now,now+pd.Timedelta(hours=24))
