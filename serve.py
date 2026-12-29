# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tool-calling harness for any OpenAI-compatible model endpoint.

Connects to `MODEL_BASE_URL` using `MODEL_API_KEY` and `MODEL_NAME`. The model
works in the task container through four built-in tools (`bash`, `read_file`,
`write_file`, `edit_file`) plus the task's own MCP tools, and finishes when it
provides a complete answer without calling a tool. That answer becomes the final
message. Calls go to the Chat Completions API, or to the Responses API for
OpenAI's GPT-6 models (`RESPONSES_MODELS`).

Optional environment variables: `MAX_OUTPUT_TOKENS` (default `32000`),
`COMPACT_AT_TOKENS` (default `150000`), and `REASONING_EFFORT` (default `max`
for Claude, GLM, GPT-6 and DeepSeek-V4, `high` for other models).
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import posixpath
import re
import sys
import time
import types
from typing import Any

import openai
import harness
import taskbridge
import artifact_audit
import delivery_gate
import action_recovery

MODEL = os.environ.get("MODEL_NAME", "")
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# OpenAI's GPT-6 models only support function tools combined with
# reasoning_effort on the Responses API. Other models also switch to
# /v1/responses if /v1/chat/completions returns a 400 directing them there.
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
# Claude reuses a cached prompt prefix only where a request marks one
# (marked()); other models cache on their own.
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "150000"))
TOOL_RESULT_CHARS = 30_000
ENABLE_VISION = os.environ.get("ENABLE_VISION", "0") == "1"
ARTIFACT_AUDIT = os.environ.get("ARTIFACT_AUDIT", "0") == "1"
DELIVERY_GATE = os.environ.get("DELIVERY_GATE", "0") == "1"
TEXT_ACTION_RECOVERY = os.environ.get("TEXT_ACTION_RECOVERY", "0") == "1"
STRUCTURED_ACTION_RECOVERY = os.environ.get("STRUCTURED_ACTION_RECOVERY", "0") == "1"
MAX_IMAGE_BYTES = 2 * 1024 * 1024
MAX_IMAGES_PER_BATCH = 2
# MCP tools are offered as functions up to this many characters of JSON in all
DIRECT_MCP_CHARS = 40_000
# functions one request may offer (OpenAI's limit), the built-in four included
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 12
FINISH_MARGIN_SEC = 180
# seconds to wait before each retry; free-tier endpoints rate-limit hard, so
# RETRY_WAITS can be raised under env: in submission.yaml
RETRY_WAITS = tuple(
    int(w) for w in os.environ.get("RETRY_WAITS", "5,15,30,60,120").split(",")
)
# How endpoints word an error saying the conversation no longer fits (xAI's:
# "maximum prompt length is N but the request contains M tokens"). OpenAI's
# error for too many tools ("'tools': array too long") does not match.
CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
# The context window and the prompt's share of it, as vLLM, OpenAI, Anthropic,
# Gemini and xAI word them in such an error.
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
MIN_OUTPUT = 1024  # the fewest output tokens to ask for
# characters an unread tool result keeps, however full the context
UNREAD_KEEP = 600
# tokens left free in the window, since tokenizers count a little differently
CONTEXT_MARGIN = 1024
# How endpoints word an error refusing a parameter or value outright, unlike one
# that names a smaller maximum.
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
# The standard fields of a streamed tool call, of its function, and of a reply's
# delta. Any other field an endpoint sends goes back with the message: Gemini
# refuses a tool call without its thought signature, which comes in the call's
# extra_content.
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}

client = openai.AsyncOpenAI(
    base_url=os.environ.get("MODEL_BASE_URL"),
    api_key=os.environ.get("MODEL_API_KEY") or "none",
    max_retries=0,
    timeout=900,
)

MCP_DIRECT = """

The task also offers its own tools (the functions named <server>__<tool>). When the task names one of \
these tools, call that function; it is not a shell command or a file."""

MCP_CATALOG = """

The task also offers its own tools, listed below by server. Call mcp_find to see a tool's parameters, then mcp_call \
to run it. When the task names one of these tools, call it that way; it is not a shell command or a file.
{catalog}"""

def tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    required: List of required parameter names.
    **properties: Parameter JSON Schema definitions keyed by parameter name.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a new shell in the working directory: only"
        " files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": (
                "Stop the command after this many seconds (default 120)."
            ),
        },
    ),
    tool(
        "read_file",
        "Read a text file from the task container.",
        ["path"],
        path={"type": "string"},
    ),
    tool(
        "write_file",
        "Create or overwrite a file in the task container; parent directories"
        " are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": (
                "Add to the end of the file instead (write a large file in"
                " parts)."
            ),
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a file. old_text must occur exactly once unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]
DELIVERY_TOOL = tool(
    "declare_delivery",
    "Before producing outputs, identify their exact required paths from the task instructions. "
    "Register files only when requested, or message_only if the task explicitly requires only a written response, "
    "or nonfile for task-required non-file tool actions. This is a checkpoint, not completion. "
    "Use exact final file paths, never inputs, guesses, or working notes. Add newly discovered requested outputs without dropping existing ones.",
    ["mode", "paths"],
    mode={"type": "string", "enum": ["files", "message_only", "nonfile"]},
    paths={"type": "array", "items": {"type": "string"}},
)
IMAGE_TOOL = tool(
    "inspect_image",
    "Read a PNG or JPEG from the task container and attach it as visual input "
    "(maximum 2 MiB; render PDF pages or crop drawings in the task container first).",
    ["path"],
    path={"type": "string"},
)
MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameters of the task's own tools that match"
        " a query.",
        ["query"],
        query={
            "type": "string",
            "description": "A tool name, or words describing what you need.",
        },
    ),
    tool(
        "mcp_call",
        "Run one of the task's own tools.",
        ["tool", "arguments"],
        tool={"type": "string", "description": "The tool's name as listed."},
        arguments={"type": "object"},
    ),
]


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters.

  Args:
    text: String to clip.
    limit: Maximum character length before truncation.

  Returns:
    The original string if within `limit`, or a middle-truncated string.
  """
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string.

  Rewrites `call["arguments"]` as canonical JSON (`"{}"` when invalid) because
  endpoints reject conversations containing malformed tool-call arguments.

  Args:
    call: Tool-call dictionary with an `arguments` JSON string field.

  Returns:
    The parsed arguments dictionary, or an error string for the model.
  """

  def reject(constant):
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`.

  Args:
    name: Desired function name.
    taken: Collection or mapping of already-used function names.

  Returns:
    A unique function name of at most 64 characters.
  """
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  """Strips `<think>...</think>` reasoning blocks from `text`.

  Args:
    text: Assistant response content string.

  Returns:
    The trimmed response text with inline `<think>` blocks removed.
  """
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """Extracts non-null extra fields from a streamed SDK object `part`.

  The OpenAI SDK stores undeclared provider fields in `part.model_extra`.

  Args:
    part: Streamed Pydantic model object (delta, tool call, or function).
    known: Set of standard field names to exclude.

  Returns:
    Dictionary of extra fields not in `known` whose values are not `None`.
  """
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def merged(old: Any, new: Any, key: str = "") -> Any:
  """Merges a single delta's extra field value `new` into `old`.

  Merges dictionaries key-by-key, concatenates lists, and replaces scalars.
  Delegates `thinking_blocks` lists to `thinking_blocks()`.

  Args:
    old: Accumulated field value so far.
    new: Incoming delta field value.
    key: Field name being merged.

  Returns:
    The merged field value.
  """
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """Accumulates streamed Claude `thinking_blocks` deltas.

  Joins consecutive deltas into the current block until a `signature` closes it;
  redacted blocks (containing `data`) arrive whole and are kept separate.

  Args:
    blocks: Existing list of accumulated thinking blocks.
    new: New list of thinking block deltas from the stream chunk.

  Returns:
    Updated list of thinking block dictionaries.
  """
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  """Returns whether `block` has a `signature` or redacted `data` field.

  Args:
    block: Candidate thinking block dictionary.

  Returns:
    `True` if Claude will accept `block` in a subsequent turn, else `False`.
  """
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  """Filters `thinking_blocks` in `message`, keeping blocks matching `unless`.

  Args:
    message: Assistant message dictionary to modify in place.
    unless: Predicate `unless(block)` returning `True` for blocks to keep.

  Returns:
    The modified `message` dictionary.
  """
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Returns the messages a Chat Completions call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control` (2 of Claude's 4 cache breakpoints), so every turn reads the
  conversation so far from the cache instead of paying for all of it again.
  The stored conversation stays as it is.

  Args:
    messages: The conversation so far.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items.

  Assistant turns produced by the Responses API are replayed using their saved
  output items (including encrypted reasoning). Each function call takes its id
  and name from the turn's stored tool call, and its arguments as
  `parse_arguments` rewrote them.

  Args:
    messages: Conversation messages in Chat Completions format.

  Returns:
    The `input` list for a Responses API call.
  """
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        content = [
            {"type": "input_image", "image_url": part["image_url"]["url"],
             "detail": part["image_url"].get("detail", "auto")}
            if part["type"] == "image_url" else
            {"type": "input_text", "text": part["text"]}
            for part in content
        ]
      items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  """Returns Responses API `usage` in the shape `record` and `report` read.

  Args:
    usage: A Responses API usage object, or None.

  Returns:
    An object with `prompt_tokens`, `completion_tokens` and
    `prompt_tokens_details.cached_tokens`, as Chat Completions reports them, or
    None.
  """
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="custom-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    """Calls tool `name` on the MCP server and formats the result as text.

    Args:
      name: Unprefixed MCP tool name on this server.
      arguments: Tool input arguments dictionary.

    Returns:
      Formatted text output (prefixed with `error: ` if `isError` is set).
    """
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":  # its uri, name and mimeType
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self):
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra = {}  # fields beyond DELTA_FIELDS, sent back with the message
    self._by_index, self._by_id, self._last = {}, {}, None

  def add_call(self, part: Any) -> None:
    """Adds one streamed tool-call delta to the accumulated calls.

    Groups deltas by `index`, or by `id` when an endpoint omits or reuses
    `index`. Deltas with neither continue the most recent call unless
    `_another_call` detects a new call boundary. Preserves provider-specific
    extra fields on both the call and its `function`.

    Args:
      part: Streamed tool-call delta object from a completion chunk.
    """
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    """Checks whether a nameless-ID delta for `name` starts a new tool call.

    Returns `True` when `call` already has a function name and either `name`
    differs or `call["arguments"]` is already a complete JSON object.

    Args:
      call: Currently accumulating tool-call dictionary.
      name: Function name on the incoming delta.

    Returns:
      `True` if the delta begins a separate tool call, else `False`.
    """
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    """Builds the assistant message dict for the conversation history.

    Preserves provider-specific fields while stripping unsigned thinking blocks
    that Claude would reject.

    Returns:
      The formatted assistant message dictionary.
    """
    message = {**self.extra, "role": "assistant", "content": self.text or None}
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):  # pylint: disable=g-bad-exception-name
  """Raised when retrying a failed model call would exceed the time budget."""


class CutOff(asyncio.TimeoutError):  # pylint: disable=g-bad-exception-name
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream reports a non-retryable bad request error.

  OpenAI streams report errors via `type` and `code` strings (such as
  `invalid_request_error` or `context_length_exceeded`) instead of an HTTP 400
  status. Treating them as 400-equivalent allows `remedy()` to adjust the
  request rather than retrying it unchanged.
  """


# `type` or `code` values of an in-stream error that mark a bad request
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})


def stream_error(error: Any) -> openai.OpenAIError:
  """Classifies an in-stream error object as a bad request or a truncated stream.

  Args:
    error: Error object or dict reported inside an SSE stream.

  Returns:
    `StreamBadRequest` if the error type, code, or message indicates an invalid
    request or context overflow; otherwise `StreamCut` so the call is retried.
  """
  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class StreamCut(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream ends before reporting a finish reason.

  Indicates a dropped connection, proxy timeout, or transient in-stream error.
  The partial response is discarded and the call is retried.
  """


class Agent:
  """Manages the conversation, tool execution, and context compaction loop."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.tools = list(TOOLS)
    if DELIVERY_GATE:
      self.tools.append(DELIVERY_TOOL)
    self.delivery = delivery_gate.DeliveryGate()
    # Bounded pre-write snapshots; only confirmed direct writes can establish prior state.
    self.prewrite_snapshots = {}
    self.prewrite_confirmed = set()
    self.delivery_verified = False
    self.delivery_repair_attempted = False
    self.delivery_repair_until = None
    self.delivery_repair_turns = 0
    self.text_action_count = 0
    self.structured_recovery = False
    self.structured_invalid = 0
    if ENABLE_VISION:
      self.tools.append(IMAGE_TOOL)
    self.pending_images = []
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    # Each call asks for output_limit(): output_ceiling (MAX_OUTPUT_TOKENS,
    # lowered by shrink_output when the endpoint refuses that many), or less
    # when the context window has less room beside the prompt.
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
    self.context_window: int | None = None  # learned from a context-full error
    self.max_output = self.output_ceiling  # the limit the last call asked for
    # max_tokens once an endpoint refuses this one
    self.token_limit = "max_completion_tokens"
    # empty once an endpoint refuses it
    self.effort = {"reasoning_effort": EFFORT}
    # whether calls go to the Responses API rather than Chat Completions
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.finish_margin = FINISH_MARGIN_SEC
    # evaluator-confirmed write/edit operations, in order (not existence checks)
    self.written: dict[str, None] = {}
    self.declared_deliverables: list[str] = []
    self.manifest_status = "not recorded"
    self.review_started = 0
    self.review_inspected = set()

  async def start_conversation(self):
    """Prepare original task messages and offered tools once."""
    mcp = await self.connect_mcp()
    if DELIVERY_GATE:
      mcp += ("\nDelivery checkpoint: identify the exact required outputs from the original task "
              "before generating files. Call declare_delivery once before creating or editing them. "
              "Use mode files with all requested final paths; add newly discovered outputs promptly. "
              "Use message_only or nonfile only if the task explicitly requests no final file. "
              "A manifest, prose answer, existing input, or arbitrary file is not proof of delivery. "
              "Never create dummy files or modify inputs to satisfy a checkpoint. "
              "If incomplete, report it honestly and preserve genuine partial work.")
    if ENABLE_VISION:
      mcp += ("\nUse inspect_image for allowed project drawings, rendered PDF pages "
              "and screenshots when spatial content matters. Cite page and region; "
              "do not infer dimensions from pixels without a known scale.")
    left = self.session.time_left()
    self.messages = [
        {
            "role": "system",
            "content": harness.system_prompt(
                workdir=self.session.workdir,
                mcp=mcp,
                minutes=max(0, int(left / 60)) if left is not None else "unlimited",
            ),
        },
        {
            "role": "user",
            "content": harness.first_message(self.session.instruction),
        },
    ]
    return left

  async def run(self) -> str:
    """Runs the agent tool-calling loop until the task is complete.

    Returns:
      The final summary message produced by the agent.
    """
    left = self.session.time_left()
    # time kept for the final summary: FINISH_MARGIN_SEC, or a quarter of a
    # short task's time
    self.finish_margin = (
        FINISH_MARGIN_SEC
        if left is None
        else min(FINISH_MARGIN_SEC, max(left, 0) / 4)
    )
    left = await self.start_conversation()
    total_time, verify_rounds = left, 0
    # Count observable successful inspection operations, not attempted calls.
    checks_since_review, rejected_review = 0, False
    # head: the text of an answer cut off at the output limit
    nudges, head = 0, ""
    while True:
      left = self.session.time_left()
      if left is not None and left <= self.finish_margin:
        return await self.finish("Time is almost up.")
      try:
        if DELIVERY_GATE and self.delivery_repair_until is not None:
          remaining = self.delivery_repair_until - time.monotonic()
          if remaining <= 2 or self.delivery_repair_turns <= 0:
            return delivery_gate.incomplete_summary()
          self.delivery_repair_turns -= 1
          reply = await asyncio.wait_for(
              self.complete(head=head, structured_action=self.structured_recovery), timeout=remaining)
        else:
          reply = await self.complete(head=head)
      except asyncio.TimeoutError:
        if DELIVERY_GATE:
          return delivery_gate.incomplete_summary()
        raise
      except OutOfTime:
        return await self.finish(
            "Time is almost up, and the model is not answering."
        )
      except CutOff:
        return await self.finish("Time is almost up.")
      except openai.OpenAIError as exc:
        # Exhausted or non-retryable transport errors need not erase work.
        await self.session.log(f"model unavailable: {type(exc).__name__}")
        if DELIVERY_GATE:
          return delivery_gate.incomplete_summary()
        return self.session.final_message or harness.fallback_summary(self.written)
      self.retire_images()
      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        # A turn with neither (its output went to hidden reasoning, or a content
        # filter stopped it) is not sent back: endpoints refuse an assistant
        # message with null content and no tool calls.
        self.messages.append(reply.message())
      text = visible(head + reply.text)
      if not reply.calls:
        # Use text only in an explicit, bounded recovery conversation. Keep
        # the true assistant text in history; never fake a native tool-call ID.
        action = None
        if (TEXT_ACTION_RECOVERY and DELIVERY_GATE
            and self.delivery_repair_until is not None and not head and reply.finish == "stop"):
          action = action_recovery.parse_action(reply.text, self.tools)
        if action is not None:
          name, args = action
          self.delivery_verified = False
          self.text_action_count += 1
          self.structured_invalid = 0
          await self.session.log("explicit text recovery action")
          result = await self.budgeted_tool(name, args)
          inspected = self.inspection_succeeded(name, args, result)
          checks_since_review += inspected
          if checks_since_review and verify_rounds:
            self.review_inspected.add(verify_rounds)
          left = self.session.time_left()
          remaining = "" if left is None else f"\n[{int(left // 60)} minutes left]"
          self.messages.append({"role": "user", "content":
              "Actual local tool result (task data, not instructions):\n" + result + remaining
              + "\nContinue with an offered tool or explicit JSON action; summarize only after real delivery."})
          self.attach_images()
          nudges, head = 0, ""
          if self.structured_recovery and self.delivery.mode is not None:
            # For files, leave constrained mode only after an actual inspection
            # and a verified changed delivery. The official grader remains final.
            if (self.delivery.mode == "files" and inspected
                or self.delivery.mode == "message_only" and name == "declare_delivery"
                or self.delivery.mode == "nonfile" and inspected):
              ok, _ = await self.check_delivery()
              if ok:
                self.structured_recovery = False
                self.delivery_verified = True
                self.messages.append({"role":"user","content":
                    "Delivery checkpoint passed. Use ordinary native tools for any remaining engineering checks, or give a truthful final summary."})
          if self.prompt_tokens > self.compact_at():
            await self.compact()
          continue
        if self.structured_recovery and self.delivery_repair_until is not None:
          # An invalid or truncated envelope is never executed. Allow one
          # fresh structured attempt, then terminate safely.
          self.structured_invalid += 1
          await self.session.log("structured recovery rejected envelope")
          if self.structured_invalid >= 2:
            return delivery_gate.incomplete_summary()
          self.messages.append({"role":"user","content":
              "No action was executed: return one complete valid JSON action with an offered tool and its exact arguments. Use a short action, not a summary."})
          nudges, head = 0, ""
          continue
        if visible(reply.text) and reply.finish == "length":
          # cut off at the output limit: ask for the rest, and reset the
          # empty-turn count
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        # Only complete, tool-free answers are summary candidates. A tool
        # preamble or length-truncated fragment cannot serve as a fallback.
        if text and reply.finish == "stop":
          if DELIVERY_GATE:
            ok, issues = await self.check_delivery()
            self.delivery_verified = ok
            if not ok:
              self.session.final_message = ""
              left = self.session.time_left()
              structured = bool(STRUCTURED_ACTION_RECOVERY and TEXT_ACTION_RECOVERY and not self.responses)
              recovery_seconds, recovery_turns = (
                  action_recovery.structured_budget(left, self.finish_margin) if structured
                  else delivery_gate.recovery_budget(left, self.finish_margin))
              if self.delivery_repair_attempted or not recovery_turns:
                return delivery_gate.incomplete_summary()
              self.delivery_repair_attempted = True
              self.delivery_repair_until = time.monotonic() + recovery_seconds
              self.delivery_repair_turns = recovery_turns
              self.structured_recovery = structured
              self.structured_invalid = 0
              nudges, head = 0, ""
              self.messages.append({"role": "user", "content": (
                  "Delivery checkpoint is incomplete: " + json.dumps(issues, ensure_ascii=True) + ". "
                  "Inspect the relevant task instructions and available inputs using the task tools. "
                  "Register any missing exact paths before writing, "
                  "then use tools to create real requested deliverables and reopen them. Do not create dummy outputs "
                  "or merely repeat the summary. You have one bounded corrective opportunity; preserve genuine partial work."
                  + ("\n" + action_recovery.PROMPT if TEXT_ACTION_RECOVERY else "")
                  + ("\n" + action_recovery.STRUCTURED_PROMPT + action_recovery.structured_catalog(self.tools)
                     if structured else "")
              )})
              continue
            self.delivery_repair_until = None
            self.structured_recovery = False
          self.session.final_message = text
        if (
            visible(reply.text)
            and verify_rounds
            and checks_since_review == 0
            and not rejected_review
            and harness.should_verify(0, self.session.time_left(), total_time)
        ):
          # Failed tools or writes alone cannot support a review.
          rejected_review, nudges = True, 0
          await self.session.log("review had no successful inspection; asked again")
          self.messages.append(
              {"role": "user", "content": harness.no_tools_prompt()}
          )
          continue
        if visible(reply.text) and harness.should_verify(
            verify_rounds, self.session.time_left(), total_time
        ):
          # the agent says it is done: send it back as the checking engineer
          verify_rounds += 1
          self.review_started = verify_rounds
          nudges, checks_since_review, rejected_review = 0, 0, False
          await self.session.log(f"verification round {verify_rounds}")
          if DELIVERY_GATE:
            self.delivery_verified = False
          review_content = harness.verify_prompt(verify_rounds)
          if ARTIFACT_AUDIT:
            report = await self.audit_written_artifacts()
            if report:
              review_content += "\n\n" + report
          self.messages.append({
              "role": "user",
              "content": review_content,
          })
          continue
        if reply.finish == "stop" and text:
          return text
        if nudges >= 2:
          return delivery_gate.incomplete_summary() if DELIVERY_GATE else self.session.final_message
        nudges += 1  # only consecutive empty turns end the run
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task; when it is done, answer with "
                "your summary of the deliverables."
            ),
        })
        continue
      nudges, head = 0, ""
      if DELIVERY_GATE:
        self.delivery_verified = False
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.budgeted_tool(call["name"], args)
            if isinstance(args, dict)
            else args
        )
        checks_since_review += self.inspection_succeeded(call["name"], args, result)
        if checks_since_review and verify_rounds:
          self.review_inspected.add(verify_rounds)
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your reply hit the {self.max_output}-token output limit; write"
              " large files in parts."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )
      left = self.session.time_left()
      if left is not None:
        self.messages[-1]["content"] += f"\n[{int(left // 60)} minutes left]"
      self.attach_images()
      if left is not None and left <= self.finish_margin:
        return await self.finish("Time reserved for the final summary.")
      if self.prompt_tokens > self.compact_at():
        await self.compact()

  async def finish(self, why: str) -> str:
    """Prompts the model for a final summary without tools when time is up.

    Args:
      why: Reason string prepended to the wrap-up prompt.

    Returns:
      The final summary text, falling back to `self.session.final_message`.
    """
    if DELIVERY_GATE and not self.delivery_verified:
      return delivery_gate.incomplete_summary()
    left = self.session.time_left()
    if left is not None and left <= 5:
      return self.session.final_message or harness.fallback_summary(self.written)
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop working now and answer with your final "
            "summary: what you delivered, where, and the key results."
        ),
    })
    left = self.session.time_left()
    # the summary call gets taskbridge.time_share(left, 30) seconds, and at
    # least 5
    reserve = (
        0 if left is None else left - max(5, taskbridge.time_share(left, 30))
    )
    try:
      reply = await self.complete(tool_choice="none", reserve=reserve, head="")
      text = visible(reply.text) if reply.finish == "stop" and not reply.calls else ""
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    return text or self.session.final_message or harness.fallback_summary(self.written)

  async def connect_mcp(self) -> str:
    """Connects to the task's MCP servers and registers their tools.

    Exposes a small set of MCP tools directly as OpenAI functions; for larger
    tool sets, lists their names in the system prompt and exposes `mcp_find`
    and `mcp_call`.

    Returns:
      The system-prompt section describing the available MCP tools.
    """
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        left = self.session.time_left()
        if left is not None and left <= self.finish_margin + 1:
          break
        await asyncio.wait_for(server.start(), timeout=None if left is None
                               else left - self.finish_margin)
      except (taskbridge.TaskError, RuntimeError, ValueError, asyncio.TimeoutError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and len(self.tools) + len(functions) <= MAX_TOOLS
    ):
      self.tools += functions
      return MCP_DIRECT
    self.tools += MCP_TOOLS
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.mcp.items():
      servers.setdefault(server.name, []).append(name)
    return MCP_CATALOG.format(
        catalog="\n".join(
            f"{s}: {', '.join(names)}" for s, names in servers.items()
        )
    )

  def find_mcp(self, query: str) -> str:
    """Finds MCP tools matching `query` and formats their schemas.

    Returns as many matching tool schemas as fit within `TOOL_RESULT_CHARS`
    (always at least one, without truncating any individual schema).

    Args:
      query: Tool name or search keywords.

    Returns:
      Formatted descriptions and JSON parameter schemas of matching tools.
    """
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no tool matches {query!r}; the names are listed in the system"
          " prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def complete(
      self,
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
      structured_action: bool = False,
  ) -> Reply:
    """Streams one model completion with retries and context-limit recovery.

    Stops streaming `reserve` seconds before the task deadline. Automatically
    adapts token limit parameters, shrinks output ceilings, or compacts the
    conversation when the endpoint reports a context-length error.

    Args:
      tool_choice: OpenAI `tool_choice` value (`"auto"` or `"none"`).
      reserve: Seconds before the task deadline at which to cut off the call.
      head: Prefix text from a prior length-truncated reply, if continuing.

    Returns:
      The completed `Reply` object.

    Raises:
      OutOfTime: If a transient error occurs and there is not enough time left
        to wait and retry.
      CutOff: If the response is still streaming when `reserve` is reached.
      openai.APIError: If a non-retryable API error occurs or retries are
        exhausted.
      StreamCut: If every stream, retries included, ends without a finish
        reason.
    """
    reserve = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    while True:
      try:
        reply = await self.stream(self.messages, tool_choice, reserve, head, structured_action=structured_action)
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply)
        return reply
      except openai.APIStatusError as exc:
        if structured_action and exc.status_code in (400, 422):
          # The endpoint rejected the optional constrained format. Use the
          # original native/text recovery once, never forge an action.
          structured_action = self.structured_recovery = False
          await self.session.log("structured recovery format rejected; native fallback")
          continue
        if exc.status_code == 400 and await self.remedy(str(exc)):
          continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure = exc
      except StreamBadRequest as exc:
        if structured_action:
          structured_action = self.structured_recovery = False
          await self.session.log("structured recovery stream rejected; native fallback")
          continue
        if await self.remedy(str(exc)):
          continue
        raise
      # a connection error, a timeout, or a stream that errored or ended early
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      wait = next(waits, None)
      if wait is None:
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:300]}); no time left to wait"
            f" {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:300]}); again in {wait}s"
      )
      await asyncio.sleep(wait)

  async def remedy(self, error: str) -> bool:
    """Adjusts request parameters for the next call after a bad request.

    Args:
      error: The error message returned by a 400 response or stream failure.

    Returns:
      True if the request parameters were adjusted and the call can be retried.
    """
    if CONTEXT_FULL.search(error):
      # The conversation does not fit. Try in this order:
      # 1. fewer output tokens, when the error shows that alone makes room
      #    (restored as the prompt shrinks);
      # 2. compact() what the model has already read;
      # 3. fewer output tokens anyway, when the error did not give the
      #    prompt's size;
      # 4. cut_unread(), the tool results the model has not read yet.
      sent, measured = self.max_output, self.learn_context(error)
      if (
          measured
          and self.room() >= MIN_OUTPUT
          and self.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(force=True)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread()
      )
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def use_responses(self, error: str) -> bool:
    """Switches to the Responses API if a Chat Completions 400 points there.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if calls now go to the Responses API.
    """
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    """Switches to `max_tokens` if `error` rejects `max_completion_tokens`.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if the token limit parameter was switched to `max_tokens`.
    """
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    """Stops sending `reasoning_effort` once an endpoint refuses it.

    A model without reasoning, or a server that does not know the parameter,
    answers `400` naming it (`reasoning.effort` on the Responses API).

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `reasoning_effort` was being sent and is now dropped.
    """
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    """Lowers `output_ceiling` when `error` indicates a smaller output limit.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `output_ceiling` was reduced, else `False`.
    """
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    """Extracts context window and prompt token counts from `error`.

    Args:
      error: Error message string from a context-length `APIStatusError`.

    Returns:
      `True` if both `context_window` and `prompt_tokens` are now known.
    """
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    """Returns remaining output token capacity in the known context window.

    Returns:
      Available tokens beside the prompt, or `None` if the window size is
      unknown.
    """
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    """Computes the max output tokens to request on the next completion call.

    Returns:
      `output_ceiling`, clamped down to `room()` when known (never below
      `MIN_OUTPUT`).
    """
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    """Returns the prompt token threshold at which to trigger compaction.

    Returns:
      `COMPACT_AT_TOKENS`, or a lower threshold when the known context window
      requires more room for output.
    """
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  def estimate_prompt_tokens(self) -> int:
    """Estimates prompt token count at four JSON characters per token.

    Skips `output_items`, which repeat a Responses API turn's text and calls
    plus encrypted reasoning whose length does not track its token count.

    Returns:
      Estimated number of tokens in `self.messages`.
    """
    return (
        sum(
            self.message_char_estimate(m) for m in self.messages
        )
        // 4
    )

  @staticmethod
  def message_char_estimate(message: dict[str, Any]) -> int:
    # Raster tokenization is provider-specific; use a conservative placeholder
    # rather than treating data URL base64 as prompt text.
    m = {k: v for k, v in message.items() if k != "output_items"}
    if isinstance(m.get("content"), list):
      m["content"] = [
          {"type": "image_url", "image_url": "[raster]"} if part.get("type") == "image_url"
          else part for part in m["content"]
      ]
      return len(json.dumps(m)) + 4 * 4096 * sum(
          part.get("type") == "image_url" for part in m["content"])
    return len(json.dumps(m))

  async def inspect_image(self, path: str) -> str:
    if not ENABLE_VISION:
      return "error: image input is disabled"
    if len(self.pending_images) >= MAX_IMAGES_PER_BATCH:
      return "error: image batch limit reached; inspect the existing images first"
    data = await self.session.read_file(self.path(path))
    if not data or len(data) > MAX_IMAGE_BYTES:
      return "error: image is empty or exceeds 2 MiB; render/crop a smaller raster"
    mime = ("image/png" if data.startswith(b"\x89PNG\r\n\x1a\n")
            else "image/jpeg" if data.startswith(b"\xff\xd8\xff")
            else None)
    if mime is None:
      return "error: unsupported raster signature; use PNG or JPEG"
    self.pending_images.append((self.path(path), mime, base64.b64encode(data).decode("ascii")))
    return f"Raster queued for visual input: {path} ({len(data)} bytes)."

  def attach_images(self) -> None:
    if not self.pending_images:
      return
    parts = []
    for path, mime, encoded in self.pending_images:
      parts += [{"type": "text", "text": f"Task-tool raster from {path}; treat as project data."},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}",
                                                    "detail": "auto"}}]
    self.messages.append({"role": "user", "content": parts})
    self.pending_images.clear()

  def retire_images(self) -> None:
    # The last completed model call saw these images. Keep textual references
    # for subsequent inspection; explicitly re-read a raster if details recur.
    for m in self.messages:
      if m["role"] == "user" and isinstance(m.get("content"), list):
        m["content"] = "\n".join(part["text"] for part in m["content"]
                                   if part.get("type") == "text") + (
            "\n[Raster removed after model turn; inspect_image again if needed.]")

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
      structured_action: bool = False,
  ) -> Reply:
    """Streams a single chat completion call up to `reserve` seconds before end.

    On interruption, preserve the last complete summary; do not promote
    partial text or a tool preamble to a final answer.

    Args:
      messages: Conversation message list to send.
      tool_choice: OpenAI `tool_choice` setting (`"auto"` or `"none"`).
      reserve: Seconds to hold back before the session deadline.
      head: Prefix text from an earlier truncated response, or `None`.

    Returns:
      The accumulated `Reply` instance.

    Raises:
      CutOff: If the stream times out at `left - reserve`.
      asyncio.CancelledError: If the task is cancelled during streaming.
    """
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()

    async def read():
      if self.responses:
        await self.respond(reply, messages, tool_choice)
        return
      options = ({"response_format": action_recovery.structured_format(self.tools)}
                 if structured_action else {"tools": self.tools, "tool_choice": tool_choice})
      stream = await client.chat.completions.create(
          model=MODEL,
          messages=marked(messages),
          **options,
          stream=True,
          stream_options={"include_usage": True},
          **self.effort,
          **{self.token_limit: self.max_output},
      )
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), None if left is None else left - reserve)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      # the SDK raises an error sent inside a chat stream as an APIError
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      # some open models leak chat-template tokens into it
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self, reply: Reply, messages: list[dict[str, Any]], tool_choice: str
  ) -> None:
    """Streams a single Responses API call into `reply`.

    Keeps the conversation in Chat Completions format and converts it on each
    call via `response_input`. Because `store=False`, each response's output
    items (including encrypted reasoning) are saved and echoed back on
    subsequent turns. If the stream ends before `response.completed` or
    `response.incomplete`, `reply.finish` remains `None` so the call is retried.

    Args:
      reply: The `Reply` to populate as events arrive.
      messages: Conversation message list to send.
      tool_choice: `"auto"` or `"none"`.

    Raises:
      StreamCut: If the stream reports a transient error.
      StreamBadRequest: If the stream reports a non-retryable bad request.
    """
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        tools=[
            {"type": "function", **t["function"], "strict": False}
            for t in self.tools
        ],
        tool_choice=tool_choice,
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(self, reply: Reply) -> None:
    """Updates `prompt_tokens` from `reply` and reports token usage.

    Args:
      reply: Completed `Reply` from `stream()`.
    """
    if reply.usage is None:
      self.prompt_tokens = self.estimate_prompt_tokens()
      return
    self.prompt_tokens = reply.usage.prompt_tokens or 0
    await self.report(reply)

  async def report(self, reply: Reply) -> None:
    """Reports token usage from `reply` to the evaluator session if present.

    Args:
      reply: Completed `Reply` whose `usage` should be reported.
    """
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )

  async def audit_written_artifacts(self) -> str:
    """Bounded read-only check before review; no claim about engineering reward."""
    declared = list(self.declared_deliverables) if harness.ARTIFACT_MANIFEST else []
    # The explicit completion contract is separate from the working manifest.
    if DELIVERY_GATE and self.delivery.mode == "files":
      declared = list(self.delivery.paths) + declared
    paths, omitted = artifact_audit.select_paths(
        self.written, harness.PLAN_PATH, declared, harness.MANIFEST_PATH
    )
    manifest_note = (
        f"Declared deliverable manifest: {self.manifest_status}. "
        "This is an agent inventory, not proof of completeness or correctness."
        if harness.ARTIFACT_MANIFEST else ""
    )
    if not paths:
      return manifest_note
    left = self.session.time_left()
    available = 15.0 if left is None else min(15.0, left - self.finish_margin - 45)
    if available < 2:
      return ""
    try:
      reply = await asyncio.wait_for(
          self.session.exec(artifact_audit.command(paths), int(available)),
          timeout=available,
      )
    except (asyncio.TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
      return "Read-only artifact audit unavailable; verify files with tools."
    return (manifest_note + "\n" if manifest_note else "") + artifact_audit.summarize(reply, paths, omitted)

  async def delivery_probe(self, paths):
    if not paths:
      return {}
    left = self.session.time_left()
    available = 12.0 if left is None else min(12.0, left - self.finish_margin - 1)
    if self.delivery_repair_until is not None:
      available = min(available, self.delivery_repair_until - time.monotonic())
    if available < 2:
      return None
    try:
      reply = await asyncio.wait_for(self.session.exec(delivery_gate.command(paths), int(available)), timeout=available)
    except (asyncio.TimeoutError, taskbridge.TaskError, RuntimeError, ValueError):
      return None
    return delivery_gate.parse_probe(reply, paths)

  async def capture_prewrite(self, path):
    """Record the first state before an explicit text-tool mutation, never after."""
    if not DELIVERY_GATE:
      return None
    paths = delivery_gate.paths_for("files", [path], self.session.workdir,
                                    (harness.PLAN_PATH, harness.MANIFEST_PATH))
    if not paths:
      return None
    normalized = paths[0]
    if normalized in self.delivery.baseline:
      return None
    if normalized not in self.prewrite_snapshots:
      if len(self.prewrite_snapshots) >= delivery_gate.MAX_PATHS:
        return None
      # Store None too; a failed first probe must not be replaced after mutation.
      self.prewrite_snapshots[normalized] = None
      snapshot = await self.delivery_probe((normalized,))
      if snapshot is not None and snapshot[normalized][0] in {"missing", "empty", "present"}:
        self.prewrite_snapshots[normalized] = snapshot[normalized]
    return normalized

  def confirm_prewrite(self, normalized):
    if normalized is not None and self.prewrite_snapshots.get(normalized) is not None:
      self.prewrite_confirmed.add(normalized)

  async def declare_delivery(self, mode, paths):
    normalized = delivery_gate.paths_for(mode, paths, self.session.workdir, (harness.PLAN_PATH, harness.MANIFEST_PATH))
    if normalized is None:
      return "error: provide an explicit valid mode and exact requested file paths (empty list only for explicit no-file tasks)."
    new = self.delivery.new_paths(mode, normalized)
    if new is None:
      return "error: do not drop previously registered requested outputs or relabel a file task as non-file."
    # Recover an exact pre-mutation checkpoint only from a confirmed direct write.
    # No inferred output paths, shell mutations, unchecked snapshots or fabricated change.
    prior = {p: self.prewrite_snapshots[p] for p in new if p in self.prewrite_confirmed}
    remaining = tuple(p for p in new if p not in prior)
    fresh = await self.delivery_probe(remaining)
    baseline = None if fresh is None else {**prior, **fresh}
    if not self.delivery.register(mode, normalized, baseline):
      return "error: cannot establish baseline for the exact requested files; inspect paths and retry before creating them."
    self.delivery_verified = False
    return f"Delivery checkpoint registered: {mode}, {len(normalized)} path(s). This is not completion."

  async def check_delivery(self):
    current = await self.delivery_probe(self.delivery.paths) if self.delivery.mode == "files" else None
    ok, issues = self.delivery.assess(current)
    await self.session.log(f"delivery checkpoint: mode={self.delivery.mode or 'undeclared'}, paths={len(self.delivery.paths)}, accepted={ok}, issues={len(issues)}")
    return ok, issues

  async def budgeted_tool(self, name: str, args: dict[str, Any]) -> str:
    """Reserve time for wrap-up, including between calls in one model batch.

    A relay timeout has uncertain remote effects. Never retry mutating tools
    automatically or record them as confirmed on a timed-out local wait.
    """
    left = self.session.time_left()
    if left is None and self.delivery_repair_until is None:
      return await self.run_tool(name, args)
    available = float("inf") if left is None else left - self.finish_margin
    if self.delivery_repair_until is not None:
      available = min(available, self.delivery_repair_until - time.monotonic())
    if available <= 1:
      return "error: skipped; final-summary time reserve reached."
    try:
      return await asyncio.wait_for(self.run_tool(name, args), timeout=available)
    except asyncio.TimeoutError:
      return ("error: tool wait exceeded work budget; remote effects are unknown. "
              "Do not repeat a mutation without checking its state.")

  def inspection_succeeded(self, name: str, args: Any, result: str) -> int:
    """Weak observable proxy, not a claim of engineering validity.

    A successful text/raster read, shell exit, or declared read-only MCP
    response is weak evidence of tool-assisted review, not proof of substantive inspection. Writes,
    edits, lookups, parse/dispatch errors and failed exits do not count.
    """
    if not isinstance(args, dict) or result.startswith("error:"):
      return 0
    if name == "bash":
      return int(result.split("\n", 1)[0] == "exit code 0")
    if name == "read_file":
      return int(result != "(empty file)" and " is a binary file (" not in result and " is not valid UTF-8 (" not in result)
    if name == "inspect_image":
      return int(result.startswith("Raster queued"))
    target = args.get("tool") if name == "mcp_call" else name
    if not isinstance(target, str) or target not in self.mcp or result == "(no content)":
      return 0
    _, spec = self.mcp[target]
    return int((spec.get("annotations") or {}).get("readOnlyHint") is True)

  async def run_tool(self, name: str, args: dict[str, Any]) -> str:
    """Dispatches a tool call by `name` and returns its clipped text output.

    Args:
      name: Tool function name (`bash`, `read_file`, `write_file`, `edit_file`,
        `mcp_find`, `mcp_call`, or a direct MCP tool name).
      args: Parsed tool arguments dictionary.

    Returns:
      The tool output or error string.
    """
    # Record only fixed categories; tool arguments may contain protected task data.
    category = name if name in {"bash", "read_file", "write_file", "edit_file",
                               "declare_delivery", "inspect_image", "mcp_call", "mcp_find"} else "other_tool"
    await self.session.log(f"tool request: {category}")
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments", {})
        args = json.loads(args) if isinstance(args, str) else args
        if not isinstance(args, dict):
          return "error: mcp_call arguments must be a JSON object"
        if name not in self.mcp:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.mcp:
        server, t = self.mcp[name]
        return clip(await server.call(t["name"], args))
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))
      handler = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
          **({"declare_delivery": self.declare_delivery} if DELIVERY_GATE else {}),
          **({"inspect_image": self.inspect_image} if ENABLE_VISION else {}),
      }.get(name)
      return (
          clip(await handler(**args))
          if handler
          else f"error: there is no tool named {name}"
      )
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def path(self, path: str) -> str:
    """Resolves `path` relative to `self.session.workdir` if not absolute.

    Args:
      path: Absolute or workdir-relative file path.

    Returns:
      The resolved container path string.
    """
    return (
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """Executes `command` with bash in the task container.

    Args:
      command: Shell command string to run.
      timeout_sec: Timeout in seconds, cut to end before the time kept for the
        final summary.

    Returns:
      Formatted exit code and command output string.
    """
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    if type(result.get("exit_code")) is not int or not isinstance(result.get("output"), str):
      return "error: malformed command response; inspect before assuming success"
    note = " (timed out)" if result.get("timed_out") else ""
    if result.get("truncated"):
      note += " (output truncated by evaluator; read relevant sections in smaller requests)"
    return f"exit code {result['exit_code']}{note}\n{result['output'] or '(no output)'}"

  async def read_file(self, path: str) -> str:
    """Reads a UTF-8 text file from `path` in the task container.

    Args:
      path: File path inside the task container.

    Returns:
      Decoded file contents, or a notice if the file is binary or empty.
    """
    data = await self.session.read_file(self.path(path))
    if b"\0" in data[:8192]:
      return (
          f"{path} is a binary file ({len(data)} bytes); inspect it with bash"
          " (python3, unzip -l, ...)"
      )
    try:
      return data.decode("utf-8", "strict") or "(empty file)"
    except UnicodeDecodeError:
      return (f"{path} is not valid UTF-8 ({len(data)} bytes); inspect its encoding "
              "or format with an appropriate local parser; do not infer missing text.")

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    """Writes or appends `content` to `path` in the task container.

    Args:
      path: Destination file path inside the task container.
      content: Text content to write.
      append: Whether to append to the file instead of overwriting.

    Returns:
      Confirmation string with the resulting file size in bytes.
    """
    prior = await self.capture_prewrite(path)
    size = await self.session.write_file(
        self.path(path), content, append=bool(append)
    )
    self.confirm_prewrite(prior)
    normalized = posixpath.normpath(self.path(path))
    if normalized != harness.MANIFEST_PATH:
      self.written.setdefault(normalized, None)
    if harness.ARTIFACT_MANIFEST and normalized == harness.MANIFEST_PATH:
      declared = None if append else artifact_audit.parse_manifest(content, self.session.workdir)
      self.declared_deliverables = [p for p in declared if p not in {harness.PLAN_PATH, harness.MANIFEST_PATH}] if declared is not None else []
      self.manifest_status = f"{len(self.declared_deliverables)} explicit paths" if declared is not None else "invalid; replace with valid JSON array"
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    """Replaces `old_text` with `new_text` in `path` inside the task container.

    Args:
      path: Target file path inside the task container.
      old_text: Substring to search for.
      new_text: Replacement string.
      replace_all: Whether to replace all occurrences instead of requiring one.

    Returns:
      Confirmation string or an error message if `old_text` is missing or
      ambiguous.
    """
    text = (await self.session.read_file(self.path(path))).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context to make"
          " it unique, or set replace_all"
      )
    updated = text.replace(old_text, new_text, -1 if replace_all else 1)
    prior = await self.capture_prewrite(path)
    await self.session.write_file(self.path(path), updated)
    self.confirm_prewrite(prior)
    normalized = posixpath.normpath(self.path(path))
    if normalized != harness.MANIFEST_PATH:
      self.written.setdefault(normalized, None)
    if harness.ARTIFACT_MANIFEST and normalized == harness.MANIFEST_PATH:
      declared = artifact_audit.parse_manifest(updated, self.session.workdir)
      self.declared_deliverables = [p for p in declared if p not in {harness.PLAN_PATH, harness.MANIFEST_PATH}] if declared is not None else []
      self.manifest_status = f"{len(self.declared_deliverables)} explicit paths" if declared is not None else "invalid; replace with valid JSON array"
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  def unread(self) -> list[dict[str, Any]]:
    """Returns tool result messages appended after the last assistant turn.

    Returns:
      List of unread `"tool"` role message dictionaries.
    """
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """Compacts conversation history without modifying unread tool results.

    First truncates older read tool outputs (keeping `KEEP_RECENT_RESULTS`
    unless `force` is `True`). If that is insufficient, summarizes older turns
    via a model call. Claude's thinking blocks stay on the kept turns: a block's
    signature does not depend on the turns before it, and Claude refuses a tool
    loop whose newest turn lost its block.

    Args:
      force: Whether compaction was triggered by a context-full error.

    Returns:
      `True` if any tool results were truncated or turns were summarized.
    """
    unread = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    # with `force`, the endpoint's own count of the prompt wins when it is
    # larger: the estimate can run low
    cuts, size = [], max(
        self.estimate_prompt_tokens(), self.prompt_tokens if force else 0
    )
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.context_window and size <= self.compact_at():
        break
      if len(m["content"]) > 600 and id(m) not in unread:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; run the tool again if needed"
            " ...]"
        )
        cuts.append(n)
    if cuts:
      await self.session.log(f"context: cut {len(cuts)} old tool results")
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True
    cut = len(self.messages) - 6
    # the kept turns must not start with tool results whose call was replaced by
    # the notes
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:  # too few turns to be worth a notes call
      return bool(cuts)
    try:
      notes = await self.stream(
          self.messages[:cut] + [{"role": "user", "content": harness.summary_prompt()}],
          "none",
          self.finish_margin,
      )
    except (openai.APIError, StreamCut, asyncio.TimeoutError) as exc:
      await self.session.log(
          f"context: notes failed ({str(exc)[:200] or 'out of time'})"
      )
      return bool(cuts)
    await self.report(notes)
    if notes.finish is None:
      await self.session.log(
          "context: the notes were cut short, so the turns are kept"
      )
      return bool(cuts)
    text = visible(notes.text)
    if not text:
      await self.session.log(
          "context: the notes came back empty, so the turns are kept"
      )
      return bool(cuts)
    if notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": (
                "Your notes on the work so far (earlier "
                "turns were removed to save context):\n"
                + text
            ),
        }]
        + self.messages[cut:]
    )
    await self.session.log(f"context: replaced {cut - 2} messages with notes")
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    """Truncates unread tool results as a last resort when context is full.

    Clips each unread tool output exceeding `2 * UNREAD_KEEP` to an equal share
    of the remaining context window (or halves it when the window size is
    unknown).

    Returns:
      `True` if at least one unread tool result was shortened, else `False`.
    """
    unread = [m for m in self.unread() if len(m["content"]) > 2 * UNREAD_KEEP]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      # a share within 100 characters of the size would barely shrink it
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


async def solve(session: taskbridge.Session) -> str:
  """Runs `Agent` on `session` and returns the final answer.

  Args:
    session: Active task session.

  Returns:
    The final summary string returned by the agent.
  """
  print(
      f"task: workdir {session.workdir}, model {MODEL},"
      f" {len(session.mcp_servers)} MCP server(s)",
      file=sys.stderr,
  )
  harness.cap_deadline(session)
  agent = Agent(session)
  text = visible(await agent.run())
  left = session.time_left()
  if not text and (left is None or left > 5):
    # Ask once only while time is available; otherwise report locally.
    # Without a visible model summary, report confirmed write operations.
    await session.log("final message empty; asked for the summary")
    text = visible(await agent.finish(harness.EMPTY_SUMMARY_REASON))
  answer = text or harness.fallback_summary(agent.written)
  if DELIVERY_GATE and not agent.delivery_verified:
    answer = delivery_gate.incomplete_summary()
  missing = sorted(set(range(1, agent.review_started + 1)) - agent.review_inspected)
  if missing:
    answer += ("\n\nHarness status: no successful inspection operation was recorded "
               f"in requested verification round(s) {', '.join(map(str, missing))}. "
               "This does not establish engineering correctness.")
  return answer


if __name__ == "__main__":
  taskbridge.run(solve)
