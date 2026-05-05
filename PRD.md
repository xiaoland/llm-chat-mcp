# Product Requirements

## Summary

`llm-chat-mcp` provides a small MCP server that lets an agent call configured chatbot-style LLM backends through one tool: `llm_chat`.

The product is a model collaboration gateway. An agent can ask a configured model for code review, architecture critique, summarization, comparison, or independent reasoning while the gateway handles provider credentials, model allowlists, session history, and provider-specific API differences.

## Users

- Coding agents that support MCP tools.
- Developers running local agent workflows.
- Future shared agent environments that need a controlled list of external LLM backends.

## Goals

- Expose configured LLM chat backends through one MCP tool.
- Keep the tool input short enough for agents to use reliably.
- Put provider credentials, base URLs, model choices, variants, and dialects in configuration.
- Support stateless calls and simple persistent chat threads.
- Keep provider-specific request and response mapping inside dialect adapters.
- Return normalized output that includes assistant text, usage metadata, finish reason, request ID, response ID when available, and thread ID when used.
- Build the first implementation with Python 3.13, PDM, FastMCP, and Google Gen AI SDK support.

## Deferred Scope

- Automatic model routing.
- Multi-tool management surface for listing, clearing, exporting, or pricing models.
- Rich agent orchestration, task lifecycle, artifacts, and push notifications.
- Multimodal content parts.
- Provider-managed thread APIs.
- Prompt and response logging by default.

## Product Principles

- One public chat tool is easier for agents to call than several specialized tools.
- Provider and model selection should be explicit and constrained by configuration.
- The MCP tool schema should enumerate available model references, giving agents valid choices at call time.
- The gateway should own only the minimum session state required for useful follow-up messages.
- Provider-specific capabilities should be visible in configuration and dialect code.

## Tool Contract

### `llm_chat`

Input:

```json
{
  "model": "provider-id:model-id[:variant]",
  "prompt": "string",
  "thread_id": "optional string"
}
```

`model` is a configured model reference. The generated MCP JSON Schema enumerates all allowed values from configuration.

`prompt` is the current user message.

`thread_id` controls session behavior:

- Omitted: stateless call.
- `"new"`: create a new thread and return the created thread ID.
- Any other string: load that thread, append the user prompt, call the model, and append the assistant response.

Output:

```json
{
  "model": "provider-id:model-id[:variant]",
  "message": "assistant text",
  "thread_id": "optional thread id",
  "usage": {
    "input_tokens": 0,
    "output_tokens": 0,
    "total_tokens": 0
  },
  "finish_reason": "string",
  "request_id": "gateway request id",
  "response_id": "provider response id when available"
}
```

## Model Reference Rules

Model references use this grammar:

```text
model_ref = provider_id ":" model_id [ ":" variant ]
```

Examples:

```text
gemini:gemini-flash
openai:main-reasoning:high
anthropic:fast-review
local:openai-compatible-model
```

`provider_id` routes to one configured provider instance.

`model_id` is the configured model identifier or alias for that provider.

`variant` is an optional configured suffix. A dialect may map it to reasoning effort, quality preset, latency preset, or another provider-specific setting.

## Configuration Requirements

The server must support configured providers with:

- `enabled`
- `dialect`
- `base_url`
- `api_key_env`
- allowed models
- optional model variants
- timeout limits
- output token limits
- optional extra headers

The gateway must read secrets from environment variables and avoid embedding credentials in config files.

## First Implementation Scope

- PDM project setup.
- Python 3.13 runtime constraint.
- FastMCP stdio server.
- One `llm_chat` tool.
- Config loading from TOML.
- Provider registry with model reference parsing.
- Gemini dialect backed by `google-genai`.
- In-memory ThreadStore.
- Unit tests for model reference parsing, config loading, ThreadStore behavior, and Gemini request normalization.

## Acceptance Criteria

- An MCP client can call `llm_chat` with a configured Gemini model reference.
- The `model` parameter schema exposes configured model references as enum values.
- A stateless call sends one prompt and returns normalized assistant text.
- A call with `thread_id = "new"` returns a thread ID and stores the turn.
- A follow-up call with an existing thread ID includes previous messages.
- The server starts successfully when credentials are absent for disabled providers.
- The server fails clearly when an enabled provider's API key env var is missing.
- Tests cover config parsing, model reference validation, thread append/load behavior, and normalized error shape.

## Future Considerations

- OpenAI Responses dialect.
- Anthropic Messages dialect.
- OpenAI-compatible chat completions dialect for local gateways and compatible hosted providers.
- SQLite ThreadStore.
- Streamed responses.
- Multimodal content parts.
- HTTP transport for shared environments.
- A2A wrapper after the MCP gateway is stable.
