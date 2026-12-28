from tool_contract_probe import classify
a=[{"message":{"tool_calls":[{"function":{"name":"lookup_color","arguments":{"item":"blue-sample"}}}]},"done_reason":"stop"}]
assert classify(a,True)[0]["exact_expected_call"]
b=[{"choices":[{"delta":{"tool_calls":[{"index":0,"id":"synthetic","function":{"name":"lookup_color","arguments":"{\"item\":"}}]}}]},{"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"\"blue-sample\"}"}}]},"finish_reason":"tool_calls"}]}]
assert classify(b,False)[0]["exact_expected_call"]
t=[{"message":{"content":"{\"name\":\"lookup_color\",\"parameters\":{\"item\":\"blue-sample\"}}"},"done_reason":"stop"}]
r,_=classify(t,True);assert not r["exact_expected_call"] and r["text_is_exact_tool_shaped_json"]
print("3/3 synthetic response classifier controls passed")
