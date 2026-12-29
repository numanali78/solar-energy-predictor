from streamlit.testing.v1 import AppTest
a=AppTest.from_file("../app.py",default_timeout=160).run()
assert not a.exception and not a.error, (a.exception,a.error)
print(a.metric[1].value,flush=True)
a.chat_input[0].set_value("What is today's estimated energy in kWh? Give just the value with units.").run()
assert a.metric[1].value in a.session_state["solar_history"][-1]["content"]
assert len(a.session_state["solar_history"])==2
a.button[-1].click().run()
assert not a.session_state["solar_history"]

