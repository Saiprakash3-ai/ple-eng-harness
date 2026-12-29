"""Opt-in text action recovery for a model that has stopped without delivery.

Only a whole, explicit model-generated action envelope can dispatch an offered
task tool during the existing time/turn-bounded corrective opportunity.
No inference from prose, tool outputs, input files, or grader data.
"""
import json
import math
import re

MAX_ACTION_BYTES = 32 * 1024

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result

def _reject_constant(value):
    raise ValueError("nonfinite number")

def _type_ok(value, typ):
    if isinstance(typ, list):
        return any(_type_ok(value, t) for t in typ)
    checks = {
        "string": lambda: isinstance(value, str),
        "boolean": lambda: isinstance(value, bool),
        "integer": lambda: type(value) is int,
        "number": lambda: type(value) in (int, float) and math.isfinite(value),
        "array": lambda: isinstance(value, list),
        "object": lambda: isinstance(value, dict),
        "null": lambda: value is None,
    }
    return checks[typ]() if typ in checks else False

def _safe_json(value, depth=0):
    if depth > 16:
        return False
    if isinstance(value, dict):
        return all(_safe_json(v, depth+1) for v in value.values())
    if isinstance(value, list):
        return all(_safe_json(v, depth+1) for v in value)
    if isinstance(value, float):
        return math.isfinite(value)
    return True

def _shape(value, schema, depth=0):
    if depth > 12 or not isinstance(schema, dict):
        return False
    typ = schema.get("type")
    if typ is not None and not _type_ok(value, typ):
        return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    if isinstance(value, list) and "items" in schema:
        return all(_shape(x, schema["items"], depth+1) for x in value)
    if isinstance(value, dict):
        props = schema.get("properties", {})
        if not isinstance(props, dict) or not set(schema.get("required", [])) <= set(value):
            return False
        if any(k not in props for k in value):
            # Explicit object parameters (e.g. mcp_call arguments) are opaque;
            # their ordinary dispatch/remote validation still applies.
            if "properties" in schema or schema.get("additionalProperties") is False:
                return False
        return all(_shape(v, props[k], depth+1) for k,v in value.items() if k in props)
    return True

def parse_action(text, tools):
    """Return (offered tool, arguments) or None; never execute anything."""
    if not isinstance(text, str):
        return None
    try:
        if len(text.encode("utf-8")) > MAX_ACTION_BYTES:
            return None
        text = text.strip()
        fenced = re.fullmatch(r"```(?:json)?[ \t]*\n(.*?)\n```", text, flags=re.S)
        if fenced:
            text = fenced.group(1)
        data = json.loads(text, object_pairs_hook=_unique, parse_constant=_reject_constant)
        if not isinstance(data, dict) or set(data) != {"tool", "arguments"} or not _safe_json(data):
            return None
        name, args = data["tool"], data["arguments"]
        if not isinstance(name, str) or not isinstance(args, dict):
            return None
        specs = [t["function"] for t in tools if isinstance(t, dict)
                 and isinstance(t.get("function"), dict) and t["function"].get("name") == name]
        if len(specs) != 1:
            return None
        # Direct MCP tools are also permissible if actually offered and their
        # supplied object schema validates. Unknown or ambiguous names fail.
        schema = specs[0].get("parameters")
        if not isinstance(schema, dict) or schema.get("type") != "object" or not _shape(args, schema):
            return None
        return name, args
    except (ValueError, TypeError, RecursionError, OverflowError, UnicodeError):
        return None

PROMPT = (
    "Use a real native tool call now. If you cannot emit native function calls, "
    'emit exactly one JSON action, for example {"tool":"bash","arguments":{"command":"pwd; ls -la"}}. '
    "Use ONLY an offered task tool name and its exact argument schema. "
    "First inspect relevant inputs; identify required paths using the instruction, "
    "register the required delivery, perform the actual work, and reopen it. "
    "Each action receives its real result. Do not give a prose plan or pretend you executed it. "
    "After completion, return an ordinary final summary; unfinished delivery is rejected."
)

def structured_format(tools):
    """Constrain the response envelope, not model reasoning or tool outputs.

    The local parser and normal tool dispatch remain authoritative. Only names
    actually offered can be selected; provider grammar support is probed.
    """
    names = sorted({t["function"]["name"] for t in tools
                    if isinstance(t, dict) and isinstance(t.get("function"), dict)
                    and isinstance(t["function"].get("name"), str)})
    return {"type":"json_schema","json_schema":{"name":"engineering_action",
             "schema":{"type":"object","properties":{
                 "tool":{"type":"string","enum":names},
                 "arguments":{"type":"object","additionalProperties":True}},
                 "required":["tool","arguments"],"additionalProperties":False}}}

def structured_catalog(tools):
    """Compact schema reminders when native tool definitions are not sent."""
    rows=[]
    for t in tools:
        f=t.get("function",{}); p=f.get("parameters",{}); props=p.get("properties",{})
        if not isinstance(props,dict): continue
        signature=", ".join(k+(" (required)" if k in p.get("required",[]) else "")+
                          ": "+str(v.get("type","object"))+
                          (" "+json.dumps(v["enum"],ensure_ascii=True) if "enum" in v else "")
                          for k,v in props.items()
                          if isinstance(v,dict))
        rows.append(str(f.get("name",""))+"("+signature+")")
    return "\n".join(rows)[:12000]

def structured_budget(left, margin):
    """More room for CPU-based multi-action recovery, still a strict cap."""
    if not math.isfinite(margin) or margin < 0: return 0,0
    if left is None: return 900,16
    if not math.isfinite(left): return 0,0
    usable=left-margin
    if usable<90: return 0,0
    return min(usable,max(180,min(1800,0.6*usable))),16

STRUCTURED_PROMPT = (
    "Use the structured JSON action envelope for your next actual tool operation. "
    "The response schema constrains the outer object; arguments must match the listed tool. "
    "Choose one tool, inspect the relevant supplied inputs, register exact requested final paths, "
    "complete the substantive engineering work, then reopen/check the real files. "
    "Do not return a summary until the delivery checkpoint has been verified. "
    "Use only authorized task tools, never hidden grader data, placeholders or fabricated work. "
    "Offered tool argument signatures:\n"
)
