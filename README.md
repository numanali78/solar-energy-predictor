# Solar Energy Predictor

Estimate solar power and daily energy for a selected city and system size. The Streamlit dashboard displays Open-Meteo conditions, today's and tomorrow's generation estimates, peak time, a 24-hour chart and CSV export. The separate evaluation and experiments screens compare NumPy and scikit-learn.

![Example Peshawar forecast for a 5 kW system](docs/dashboard.png)

## Setup

Tested with Python 3.13. Run all commands from the repository root. Install dependencies once using an internet connection.

```powershell
git clone https://github.com/numanali78/solar-energy-predictor.git
cd solar-energy-predictor
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Linux or macOS use `python3.13 -m venv .venv` and `source .venv/bin/activate` after cloning. If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` wherever the commands use `python`.

## Quick mode (offline)

Run either command after setup. No API keys, training, uploads or Ollama installation are needed.

```bash
python -m src.quick
python -m streamlit run app.py -- --quick
```

The first prints a summary and exits. The second opens the offline dashboard. Both use the saved model and 24 hourly weather records for Peshawar on 26 December 2026. At 5 kW expect **12.19 kWh** total and **2.22 kW** peak. These are example estimates. The live screenshot above covers a different day.

## Full dashboard

```bash
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. Search for a city, select the correct location and enter the installed kW. Refresh fetches updated conditions. Stop with Ctrl+C. Internet access is required for live weather. If the API is unavailable use quick mode.

For optional open-ended chat, install Ollama, run `ollama pull gemma3:1b` and ensure the local Ollama service is running on port 11434. Common forecast questions read dashboard values directly. Enabling Wikipedia lookup sends eligible definition topics to Wikipedia. AI explanations can contain errors.

## Reproduce training and evaluation

```bash
python -m src.train
python -m tests.test_quick
python -m tests.test_hours
python -m tests.test_chat_live
```

Training rebuilds `models/solar.npy`, `data/holdout.csv` and [experiment_log.csv](experiment_log.csv). Only the last test needs live API access. The offline tests execute the notebook cells, check the dashboard and verify energy integration across clock changes. To work interactively, open [the notebook](notebooks/regression.ipynb) in VS Code with the Jupyter extension and install `ipykernel` in the environment.

The first 1,992 hourly records train the regressions. The final 504 hours (22 September through 12 October 2016) form a chronological test set. Power is divided by the assumed 6.3 kW capacity. NumPy solves least squares without an intercept. Scikit-learn fits the same features independently. Predicted power fractions are clipped to [0, 1].

| Implementation | MAE (kW/kW) | RMSE (kW/kW) | R² |
|---|---:|---:|---:|
| NumPy | 0.05394 | 0.09564 | 0.87474 |
| Scikit-learn | 0.05394 | 0.09564 | 0.87474 |

The scores use historical US weather and measured production at one array. They do not establish day-ahead forecast accuracy in Pakistan or another region. Tilt, shade, equipment and local losses may change output. No live meter readings are collected.

## Files and attribution

- [Data dictionary](data_dictionary.md) describes units, features, estimates and validation outputs.
- [Source code](src/) contains training, interval integration, quick mode and optional chat. [Model notes](models/README.md) explain the saved weights.
- The hourly SERF East training data was prepared from [PVAnalytics](https://github.com/pvlib/pvanalytics/tree/main/pvanalytics/data) files `serf_east_15min_ac_power.csv` and `serf_east_psm3_data.csv`. See [license](LICENSE-PVan).
- Weather and geocoding via [Open-Meteo](https://open-meteo.com/). Saved weather was adapted to local hourly fields under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- The local [countries database](https://github.com/mledoze/countries) is distributed under [ODbL](LICENSE-countries.txt).
