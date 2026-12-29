"""Pure synthetic control for calibrated local-only sampling."""
import copy
from local_pair_proxy import prepare_for_role, AGENT
body={"model":"test-alias","messages":[{"role":"user","content":"synthetic inert input"}],"tools":[{"type":"function","function":{"name":"inert","parameters":{"type":"object"}}}],"stream":True,"max_completion_tokens":2048}
original=copy.deepcopy(body)
agent=prepare_for_role(copy.deepcopy(body),AGENT,"agent")
assert agent["model"]==AGENT
assert agent["seed"]==42 and agent["temperature"]==0.2
assert agent["messages"]==original["messages"] and agent["tools"]==original["tools"]
assert agent["stream"] and agent["max_completion_tokens"]==2048
judge=prepare_for_role(copy.deepcopy(body),"qwen3-vl:8b-instruct","judge")
assert "seed" not in judge and "temperature" not in judge
assert original==body
print("Calibrated agent sampling and unchanged payload; judge not modified")
