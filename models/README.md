# Saved model

Run `python -m src.train` from the repository root to regenerate solar.npy. This float64 array stores the three NumPy coefficients in feature order G, G × (T − 25), G². G is irradiance in kW/m² and T is air temperature in °C. The model has no intercept.

The least-squares solve completes in one operation, so there are no intermediate epoch checkpoints. The scikit-learn comparison is fitted again during training.
