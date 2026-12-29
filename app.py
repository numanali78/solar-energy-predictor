from src.intervals import forecast, weights
import requests
import streamlit as st
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score


st.set_page_config(page_title="Solar Energy Predictor", page_icon="☀️", layout="wide")
from html import escape
st.html("<style>" + open("dashboard.css",encoding="utf-8-sig").read() + "</style>")
brand, nav = st.columns([1.1,1],vertical_alignment="center")
heading = brand.empty()


def header(subtitle):
    heading.html(f'<div class="brand"><span class="sun">☀</span><div>Solar Energy Predictor<div class="subline">{escape(subtitle)}</div></div></div>')


header("Solar power and energy estimates")
with nav.container(key="nav"):
    page = st.segmented_control("Section", ["Forecast", "Model evaluation", "Academic experiments"],
                                default="Forecast", label_visibility="collapsed",width="stretch") or "Forecast"


def chart(df, unit):
    st.echarts_chart({
        "tooltip":{"trigger":"axis"},
        "color":["#098477","#e79523"],
        "legend":{"show":len(df.columns)>1},
        "grid":{"left":60,"right":30,"bottom":40},
        "xAxis":{"type":"category","data":list(df.index),"boundaryGap":False},
        "yAxis":{"type":"value","name":unit},
        "series":[dict(name=c,type="line",showSymbol=False,data=df[c].round(4).tolist(),
                       areaStyle={"opacity":.12 if len(df.columns)==1 else 0},
                       lineStyle={"type":"dashed" if i else "solid"})
                  for i,c in enumerate(df)]
    }, height=300)


if page != "Forecast":
    test = pd.read_csv("data/holdout.csv",index_col=0,parse_dates=True)
    def metrics(column):
        error = test.Actual - test[column]
        return {"MAE":error.abs().mean(),"RMSE":np.sqrt((error**2).mean()),
                "R²":r2_score(test.Actual,test[column])}
    st.caption("NREL SERF East, USA · Chronological holdout · 504 hours · Errors in kW per installed kW")
    if page == "Model evaluation":
        for col,(label,v) in zip(st.columns(3),metrics("Predicted").items()):
            col.metric(label,f"{v:.4f}",border=True)
        st.subheader("Actual vs predicted")
        data = test[["Actual","Predicted"]]
        daily = data.resample("D").sum()
        daily.index = daily.index.strftime("%d %b")
        chart(daily,"kWh/kW")
        day = st.selectbox("Hourly comparison", test.index.normalize().unique(),format_func=lambda d:str(d)[:10])
        hourly = data.loc[str(day)[:10]]
        hourly.index = hourly.index.strftime("%H:%M")
        chart(hourly,"kW/kW")
        st.caption("Historical weather and measured AC output. These scores exclude future weather forecast errors.")
    else:
        st.subheader("Multiple linear regression")
        st.write("NumPy solves least squares directly on 1,992 training hours. Scikit-learn fits the same design independently. Zero intercept gives zero power without radiation. Output is bounded to [0, 1] per installed kW.")
        st.dataframe(pd.DataFrame({"NumPy":metrics("Predicted"),"Scikit-learn":metrics("Scikit-learn")}).T)
        st.write("G is shortwave radiation in kW/m² and T is air temperature in °C.")
        st.dataframe(pd.DataFrame({"Feature":["G","G × (T − 25)","G²"],"Coefficient":weights}))
    st.stop()


import sys
if "--quick" in sys.argv:
    from src.quick import sample
    header("Quick mode · Offline sample · Peshawar · 26 Dec 2026")
    st.info("Saved weather example. These estimates are not live or measured generation.")
    capacity = st.number_input("System size (kW)", min_value=.01, value=5., step=.5)
    day = sample(capacity)
    daily, peak = st.columns(2)
    daily.metric("Estimated energy", f"{day.energy_kwh.sum():.2f} kWh")
    peak.metric("Peak power", f"{day.power_kw.max():.2f} kW")
    chart(day[["power_kw"]].set_axis(day.index.strftime("%H:%M")), "kW")
    st.download_button("Download CSV", day.to_csv(), "sample.csv", "text/csv")
    st.stop()



@st.cache_data(ttl=86400,show_spinner=False)
def cities(name):
    r = requests.get("https://geocoding-api.open-meteo.com/v1/search",params={"name":name,"count":20},timeout=15)
    r.raise_for_status()
    return [c for c in r.json().get("results",[]) if c.get("timezone")]


@st.cache_data(ttl=600,show_spinner="Updating weather…")
def weather(lat,lon):
    r = requests.get("https://api.open-meteo.com/v1/forecast",params=dict(
        latitude=lat,longitude=lon,timeformat="unixtime",past_days=1,forecast_days=4,
        current="temperature_2m,cloud_cover,shortwave_radiation,wind_speed_10m",
        hourly="temperature_2m,shortwave_radiation"),timeout=20)
    r.raise_for_status()
    return r.json()


with st.container(key="controls"):
    left,middle,right,refresh = st.columns([2,3.2,1.55,1.25],vertical_alignment="bottom")
query = left.text_input("Search city","Peshawar").strip()
capacity = right.number_input("System size (kW)",min_value=.01,value=5.,step=.5)
try:
    options = cities(query) if len(query)>=2 else []
    if not options:
        st.info("Enter at least two letters and try a city or nearby town.")
        st.stop()
    city = middle.selectbox("Location",options,format_func=lambda c:", ".join(
        filter(None,[c["name"],c.get("admin1"),c.get("country")])))
    coords = city["latitude"],city["longitude"]
    if refresh.button("Refresh forecast",type="primary",width="stretch"):
        weather.clear(*coords)
    payload = weather(*coords)
    now,power,today,tomorrow,next24 = forecast(payload,city["timezone"],capacity)
except (requests.RequestException,KeyError,ValueError,TypeError) as exc:
    st.error(f"Open-Meteo data unavailable or incomplete. Please retry. {exc}")
    st.stop()

header(f"{now:%A, %d %B · %H:%M} · {city['timezone']}")
peak = today.power_kw.idxmax().strftime("%H:%M") if today.power_kw.max()>0 else "—"
a, b = today.energy_kwh.sum(), tomorrow.energy_kwh.sum()
pct = power / capacity * 100
cards = st.columns([2.12,1,1,1])
with cards[0].container(key="now"):
    st.metric("Estimated now",f"{power:.2f} kW")
    st.html(f'<div class="track"><div style="width:{pct}%"></div></div><div class="subline">{pct:.0f}% of your {capacity:g} kW system</div>')
with cards[1].container(key="day"):
    st.metric("Today",f"{a:.2f} kWh")
    st.html('<div class="subline">Full local day</div>')
with cards[2].container(key="next"):
    st.metric("Tomorrow",f"{b:.2f} kWh")
    change = (b-a)/a*100 if a else None
    comparison = "Full local day" if change is None else ("Similar to today" if abs(change)<.5 else
        f"{abs(change):.0f}% {'more' if change>0 else 'less'} than today")
    color = "#b24400" if b<a else "#13715b"
    st.html(f'<div class="subline" style="color:{color}">{comparison}</div>')
cards[3].container(key="peak").metric("Peak starts today",peak)
c = payload["current"]
st.html(f"""<div class="weather">
<div>Temperature<strong>{c['temperature_2m']} °C</strong></div>
<div>Cloud cover<strong>{c['cloud_cover']}%</strong></div>
<div>Solar radiation<strong>{c['shortwave_radiation']} W/m²</strong></div>
<div>Wind<strong>{c['wind_speed_10m']} km/h</strong></div></div>""")

with st.container(key="graph"):
    title,download = st.columns([3,1],vertical_alignment="center")
    title.html('<strong style="font-size:21px">Next 24 hours (kW)</strong>')
    export = pd.concat([today,tomorrow]).assign(city=city["name"],capacity_kw=capacity)
    with download.container(horizontal=True,horizontal_alignment="right"):
        st.download_button("Download CSV",export.to_csv(index_label="start"),"solar.csv","text/csv")
    values = next24.power_kw.to_numpy().copy()
    values[0] = power
    labels = ["Now"] + next24.index[1:].strftime("%H:%M").tolist()
    from itertools import groupby
    areas = []
    for dark, group in groupby(range(len(values)),key=lambda i: values[i]<=0):
        ids = list(group)
        if dark:
            areas.append([{"name":"No generation" if len(ids)>=6 else "", "xAxis":ids[0]},
                          {"xAxis":ids[-1]}])
    st.echarts_chart({
        "grid":{"left":42,"right":12,"top":14,"bottom":34},
        "tooltip":{"trigger":"axis","axisPointer":{"type":"shadow"}},
        "xAxis":{"type":"category","data":labels,"axisTick":{"show":False},
                 "axisLabel":{"color":"#536674","hideOverlap":True,"interval":1}},
        "yAxis":{"type":"value","min":0,"splitNumber":4,"splitLine":{"lineStyle":{"color":"#dae2e8"}}},
        "series":[{"name":"Estimated kW","type":"bar","barWidth":"62%",
                   "data":[{"value":round(float(v),3),"itemStyle":{"color":"#15232d" if i==0 else "#dd9300"}} for i,v in enumerate(values)],
                   "markArea":{"silent":True,"itemStyle":{"color":"#e8ecf0"},
                               "label":{"position":"inside","color":"#526573"},"data":areas}}]
    },height=275)

best = int(np.argmax(values))
tip = "No solar generation is forecast in the next 24 hours."
if values[best]>0:
    first = last = best
    threshold = .65 * values[best]
    while first and values[first-1]>=threshold:
        first -= 1
    while last+1<len(values) and values[last+1]>=threshold:
        last += 1
    start = "Now" if first==0 else next24.index[first].strftime("%a %H:%M")
    end = next24.end.iloc[last].strftime("%a %H:%M")
    low, high = min(values[first:last+1]),values[best]
    span = f"{high:.2f}" if low==high else f"{low:.2f}–{high:.2f}"
    tip = f"{start} until {end} · Estimated {span} kW. Check your appliance’s power rating and other loads first."
st.html(f"""<div class="notes"><div class="note"><strong>Best time for heavy appliances</strong>{tip}</div>
<div class="note"><strong>How reliable is this?</strong>Trained on one US array (July to October 2016, assumed 6.3 kW) using radiation and temperature.
Accuracy in {escape(city['name'])} is unverified. Tilt, shade, equipment and local losses can change output. No live meter data.
Weather by <a href="https://open-meteo.com/">Open-Meteo</a>.</div></div>""")

from src.solar_chat import solar_chat
import json

solar_chat(json.dumps({
    "location": [city["name"],city.get("admin1"),city.get("country"),*coords],
    "local_time": now.isoformat(), "capacity_kW":capacity, "now_kW":round(power,2),
    "today_kWh":round(today.energy_kwh.sum(),2),
    "tomorrow_kWh":round(tomorrow.energy_kwh.sum(),2), "today_peak_start":peak,
    "tomorrow_peak_start":tomorrow.power_kw.idxmax().strftime("%H:%M") if tomorrow.power_kw.max()>0 else "—",
    "tomorrow_peak_kW":round(tomorrow.power_kw.max(),2),
    "today_peak_kW":round(today.power_kw.max(),2),
    "weather":c, "units":payload["current_units"],
    "next_24h_kW":dict(zip(next24.index.strftime("%d %H:%M %z"),next24.power_kw.round(2)))
},ensure_ascii=False))

