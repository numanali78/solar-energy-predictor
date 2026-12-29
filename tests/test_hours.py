from src.intervals import forecast, pd
for date,zone,n in [('2026-03-08','America/New_York',23),('2026-11-01','America/New_York',25),('2026-12-01','Asia/Kathmandu',24)]:
    t=int(pd.Timestamp(date,tz=zone).timestamp())
    c=dict(time=t,temperature_2m=25,shortwave_radiation=500,cloud_cover=0,wind_speed_10m=1)
    h=dict(time=list(range(t//3600*3600,t+60*3600,3600)),temperature_2m=25,shortwave_radiation=500)
    _,p,d,b,f=forecast(dict(current=c,hourly=h),zone,5)
    for frame,length in [(d,n),(b,24),(f,24)]:
        assert abs(frame.energy_kwh.sum()-length*p)<1e-8
    print(zone,n,'OK')
