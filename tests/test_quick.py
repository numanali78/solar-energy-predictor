import json
import sys
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

scope = {}
for cell in json.loads(Path("notebooks/regression.ipynb").read_text(encoding="utf-8"))["cells"]:
    if cell["cell_type"] == "code":
        exec(cell["source"], scope)

with patch.object(sys, "argv", ["app.py", "--quick"]), patch("requests.get", side_effect=AssertionError):
    app = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not app.exception and not app.error
    assert app.metric[0].value == "12.19 kWh"
    for page in ["Model evaluation", "Academic experiments"]:
        app.segmented_control[0].set_value(page).run()
        assert not app.exception and not app.error
        print(page, "OK")
