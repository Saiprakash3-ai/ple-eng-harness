"""Writes a LiteLLM config that serves google-cloud/<id> names from the free AI Studio Gemini API.

Local dev runs only (docs/models.md allows any LiteLLM proxy that serves the sponsored names). In Stage 2 the
evaluator's own proxy serves the real google-cloud model; nothing here is part of the submitted harness.

usage: python ci/free_proxy.py <served_as> <aistudio_model> <out.yaml>
"""
import sys

served_as, aistudio_model, out = sys.argv[1:4]
with open(out, "w", encoding="utf-8") as f:
  f.write(f"""model_list:
  - model_name: {served_as}
    litellm_params: {{model: gemini/{aistudio_model}, api_key: os.environ/GEMINI_API_KEY}}
litellm_settings:
  drop_params: true
  num_retries: 6
  request_timeout: 1800
general_settings:
  master_key: os.environ/MODEL_PROXY_KEY
""")
print(open(out, encoding="utf-8").read())
