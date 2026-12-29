# Data dictionary

## data/solar_train.csv

Each row represents one hourly mean at NREL SERF East in the US. The prepared file spans 1 July through 12 October 2016. Training removes missing or infinite values, duplicate timestamps, invalid signs and incomplete days. The source preparation averaged 15-minute observations and set negative standby readings to zero.

| Field | Unit or type | Meaning |
|---|---|---|
| time | Local timestamp | Start of hourly interval at source site |
| temperature | °C | Ambient air temperature |
| ghi | W/m² | Global horizontal irradiance |
| power_kw | kW | Measured AC output, the training target before scaling |
| capacity_kw | kW | Assumed system rating, 6.3 throughout |

The derived target is power_kw / capacity_kw. The three regression inputs are G = ghi / 1000, G × (temperature − 25), and G². Wind and cloud cover are display fields only.

## data/peshawar_sample.csv

Saved Open-Meteo weather for Peshawar. Fields time, temperature and ghi use the units above with Pakistan local time. Quick mode selects 26 December 2026. The sample has no measured power labels.

## Live forecast and CSV export

Open-Meteo provides Unix timestamps, temperature_2m (°C), shortwave_radiation (W/m²), cloud_cover (%) and wind_speed_10m (km/h). The hourly radiation average describes the preceding hour. The app pairs it with the temperature at the interval start.

| Field | Meaning |
|---|---|
| start, end | Local timestamps with UTC offsets, clipped to local day boundaries |
| city, capacity_kw | Selected city and user-entered installed kW |
| temperature, ghi | Hourly weather inputs as above |
| power_kw | Estimated output in kW after scaling by installed capacity |
| energy_kwh | Estimated power times elapsed hours |

The offline export uses time instead of start and omits end, city and capacity_kw. Each offline interval lasts one hour.

## data/holdout.csv and experiment_log.csv

The holdout file includes time, Actual (measured AC power divided by capacity), Predicted (NumPy estimate) and Scikit-learn (reference estimate). All output columns use kW per installed kW.

The experiment log contains one row per method. train_hours and test_hours count hourly observations. test_start and test_end are the first and last held-out interval starts. mae and rmse are mean absolute error and root mean squared error in kW/kW. r2 is the unitless coefficient of determination.

## data/countries.json

Optional general knowledge lookup. The application reads name, cca3 and altSpellings as country identifiers, capital as a list of cities and currencies as a mapping from currency codes to details. These records play no role in forecasting.
