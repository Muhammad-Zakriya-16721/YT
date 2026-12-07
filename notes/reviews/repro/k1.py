from h import *
S, root, clip = setup(look=False)
js = json.dumps({"name":"Engineering Blueprint","medium":"blueprint","palette":["#102542","#1b3a63","#f4efe6","#d4a373"],"lighting":"soft","grain":"low","detail":"high","avoid":["text in the image"],"description":"Technical drawing on blueprint paper"})
r = look_api.act(S, root, {"op":"paste","text":js}); print("paste applied:", r.get("applied"), r.get("errors"))
from studio import steps as T
st = T.derive(T.facts_open(S)); lk = [s for s in st["steps"] if s["key"]=="look"][0]; sc=[s for s in st["steps"] if s["key"]=="scenes"][0]
print("look step:", lk["state"], lk["footer"]["text"], "| missing:", lk["footer"]["missing"], "| next enabled:", lk.get("next"))
print("scenes unlocked:", sc["unlocked"], sc["reason"])
fa = T.facts_open(S); print({k:fa[k] for k in ("look_chosen","look_gate","look_name")})
