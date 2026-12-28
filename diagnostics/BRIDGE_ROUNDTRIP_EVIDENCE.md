# Neutral WebSocket file-I/O round trip

This is a scripted neutral file-handling test, not a model benchmark or Kaggle reward. It uses the actual V28 taskbridge Session and private connection handler, and the actual PLE evaluator relay and protocol v1 at commit 40357c967e22240509792623c54ffd4a61e044d3. The local source taskbridge.py blob 91df666725772670297b7d75ac52bc82d0b46e4e matches candidate 33b2ec3489588a07ab59b25dadb373e3b9523749.

The executor is local and allowlists exactly three predetermined synthetic file operations, instead of Docker. The loopback WebSocket, request/result framing, protocol checks, evaluator read/write shell helpers, byte counts and final done handling are real. No model, gated task, external HTTP, or arbitrary commands are involved.

Result: all 12 checks passed; read 29 bytes, write 29 bytes, reopen 29 bytes; three unique matching request/result IDs; zero malformed frames; input unchanged; output exact. Local runtime uses websockets 16.0, which differs from the candidate's pinned 15.0.1. This does not test actual Docker, production dependency pin, model-selected actions, or end-to-end benchmark success.

The prior synthetic comparison #85 passed both opaque-copy trials using Qwen3.5:9b-q4_K_M while #81 Llama 0/2 did not issue a tool call. This round trip separately tests the bridge with a scripted action sequence; it is not evidence of a bridge defect or a new development reward.

Reproduction: put the exact candidate source and official evaluator checkout on PYTHONPATH, then run `python diagnostics/test_bridge_roundtrip.py`. A loopback socket and standard local shell tools are required. Results are written to `bridge-roundtrip-report.json`.
