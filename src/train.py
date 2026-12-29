from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

def clean(path):
    a=pd.read_csv(path)
    a['time']=pd.to_datetime(a.time,errors='coerce')
    a=a.set_index('time')[['temperature','ghi','power_kw','capacity_kw']].apply(pd.to_numeric,errors='coerce')
    a=a.replace([np.inf,-np.inf],np.nan).dropna().sort_index()
    a=a[a.index.notna() & ~a.index.duplicated()]
    a=a[(a.ghi>=0)&(a.capacity_kw>0)&(a.power_kw>=0)]
    a=a[a.groupby(a.index.date).ghi.transform('size')==24]
    if len(a)<720 or any(a.index.minute) or any(a.index.second):
        raise ValueError('Use at least 30 complete days of hourly readings on the hour.')
    a['output']=a.power_kw/a.capacity_kw
    return a

def features(a):
    light = a.ghi.to_numpy() / 1000
    return np.column_stack([light, light * (a.temperature.to_numpy() - 25), light**2])


def predict(weights, a):
    return np.clip(features(a) @ weights, 0, 1)


if __name__ == '__main__':
    data = clean('data/solar_train.csv')
    cut = int(len(data) // 24 * .8) * 24
    fit, test = data.iloc[:cut], data.iloc[cut:]
    x, y = features(fit), fit.output
    weights = np.linalg.lstsq(x, y, rcond=None)[0]
    reference = LinearRegression(fit_intercept=False).fit(x, y)
    np.testing.assert_allclose(weights, reference.coef_, atol=1e-9)
    np.save('models/solar.npy', weights)
    results = test[['output']].rename(columns={'output':'Actual'})
    results['Predicted'] = predict(weights, test)
    results['Scikit-learn'] = np.clip(reference.predict(features(test)), 0, 1)
    results.to_csv('data/holdout.csv')
    print(weights, len(fit), len(test), r2_score(test.output, results.Predicted))
    log = []
    for label in ("Predicted", "Scikit-learn"):
        values = results[label]
        log.append(dict(method="NumPy" if label=="Predicted" else label,
                        train_hours=len(fit), test_hours=len(test),
                        test_start=str(test.index.min()), test_end=str(test.index.max()),
                        mae=mean_absolute_error(test.output, values),
                        rmse=mean_squared_error(test.output, values)**0.5,
                        r2=r2_score(test.output, values)))
    pd.DataFrame(log).to_csv("experiment_log.csv", index=False, float_format="%.8f")
