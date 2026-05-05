# Architecture

## Overview

`llm-chat-mcp` is a FastMCP server with one public tool, `llm_chat`.

The server reads provider configuration at startup, generates a constrained tool schema, routes calls through a provider registry, maps normalized chat requests through dialect adapters, and optionally stores conversation history in a small ThreadStore.

```mermaid
flowchart LR
  Client["MCP client"] --> Tool["llm_chat"]
  Tool --> Registry["Provider registry"]
  Registry --> Config["Provider config"]
  Registry --> Dialect["Dialect adapter"]
  Tool --> Threads["ThreadStore"]
  Dialect --> API["Provider API"]
```

## Technology Stack

- Python 3.13.
- PDM for dependency and script management.
- FastMCP for MCP server and tool registration.
- Pydantic for schemas and configuration validation.
- `google-genai` for the first Gemini dialect.
- Python stdlib `sqlite3` for future durable local sessions.

## Configuration Model

Providers are concrete backend instances. Dialects are API mapping implementations.

```toml
[server]
default_timeout_seconds = 120
default_max_output_tokens = 4096

[providers.gemini]
enabled = true
dialect = "gemini_generate_content"
base_url = "https://generativelanguage.googleapis.com"
api_key_env = "GEMINI_API_KEY"
timeout_seconds = 120

[[providers.gemini.models]]
id = "gemini-flash"
provider_model = "gemini-3-flash-preview"
max_output_tokens = 8192
variants = []

[providers.openai-main]
enabled = false
dialect = "openai_responses"
base_url = "https://api.openai.com/v1"
api_key_env = "OPENAI_API_KEY"

[[providers.openai-main.models]]
id = "main-reasoning"
provider_model = "gpt-example"
variants = ["minimal", "low", "medium", "high"]
default_variant = "medium"
```

### Provider Config

```python
class ProviderConfig(BaseModel):
    id: str
    enabled: bool
    dialect: str
    base_url: AnyUrl
    api_key_env: str
    timeout_seconds: int | None = None
    extra_headers: dict[str, str] = Field(default_factory=dict)
    models: list[ModelConfig]
```

### Model Config

```python
class ModelConfig(BaseModel):
    id: str
    provider_model: str | None = None
    variants: list[str] = Field(default_factory=list)
    default_variant: str | None = None
    max_output_tokens: int | None = None
```

`id` is the public model ID used inside `model_ref`.

`provider_model` is the native provider model name. When omitted, it defaults to `id`.

## Model Reference

The public `llm_chat.model` parameter uses:

```text
provider-id:model-id[:variant]
```

Parsing result:

```python
class ResolvedModelRef(BaseModel):
    provider_id: str
    model_id: str
    provider_model: str
    variant: str | None
    dialect: str
```

The registry validates:

- provider exists
- provider is enabled
- model exists under the provider
- variant is allowed for that model
- API key env var exists for enabled providers

## Tool Schema Generation

At startup, the provider registry expands enabled provider models into allowed model references.

Example enum:

```json
{
  "model": {
    "type": "string",
    "enum": [
      "gemini:gemini-flash",
      "openai-main:main-reasoning:minimal",
      "openai-main:main-reasoning:low",
      "openai-main:main-reasoning:medium",
      "openai-main:main-reasoning:high"
    ]
  }
}
```

FastMCP integration can use either a dynamically generated Pydantic input model or explicit tool schema registration. The implementation should choose the smallest path that preserves model enum generation.

## Public Tool

### `llm_chat`

Input:

```python
class LlmChatInput(BaseModel):
    model: str
    prompt: str
    thread_id: str | None = None
```

Output:

```python
class LlmChatOutput(BaseModel):
    model: str
    message: str
    thread_id: str | None = None
    usage: TokenUsage | None = None
    finish_reason: str | None = None
    request_id: str
    response_id: str | None = None
```

The public tool accepts exactly `model`, `prompt`, and `thread_id` for the first version.

## Internal Chat Schema

```python
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: list[TextPart]

class TextPart(BaseModel):
    type: Literal["text"] = "text"
    text: str

class ChatRequest(BaseModel):
    model_ref: ResolvedModelRef
    messages: list[ChatMessage]
    max_output_tokens: int | None = None
    request_id: str

class ChatResponse(BaseModel):
    message: ChatMessage
    usage: TokenUsage | None = None
    finish_reason: str | None = None
    response_id: str | None = None
```

## Dialects

Dialects map the internal schema to provider-native APIs.

```python
class ChatDialect(Protocol):
    async def chat(
        self,
        provider: ProviderConfig,
        request: ChatRequest,
    ) -> ChatResponse:
        ...
```

Initial dialects:

- `gemini_generate_content`
- `openai_responses`
- `anthropic_messages`
- `openai_chat_completions`

First implementation ships `gemini_generate_content`.

Variant mapping belongs in dialect code. For example, an OpenAI Responses dialect can map `variant = "high"` to a reasoning-effort field, while Gemini can expose configured variants only after a clear native mapping exists.

## ThreadStore

The project owns a small ThreadStore to keep session behavior explicit and easy to test.

```python
class ThreadStore(Protocol):
    async def create(self) -> str:
        ...

    async def get(self, thread_id: str) -> list[ChatMessage]:
        ...

    async def append(self, thread_id: str, messages: list[ChatMessage]) -> None:
        ...

    async def clear(self, thread_id: str) -> None:
        ...
```

First implementation:

- `MemoryThreadStore`
- process-local storage
- generated opaque thread IDs

Future implementation:

- `SqliteThreadStore`
- file path from config
- simple append-only turns table

## Request Flow

1. MCP client calls `llm_chat`.
2. Tool validates `model` against generated enum and parses the model reference.
3. Tool creates a gateway `request_id`.
4. Tool loads or creates thread history when `thread_id` is provided.
5. Tool appends the user prompt to the message list.
6. Tool calls the dialect adapter selected by provider config.
7. Tool stores the assistant message when a thread is active.
8. Tool returns normalized output.

## Error Shape

Errors should be normalized before returning through MCP:

```python
class GatewayError(BaseModel):
    code: str
    message: str
    provider_id: str | None = None
    model: str | None = None
    request_id: str | None = None
    retryable: bool = False
```

Initial error codes:

- `invalid_model_ref`
- `provider_disabled`
- `missing_api_key`
- `thread_not_found`
- `provider_timeout`
- `provider_rate_limited`
- `provider_auth_failed`
- `provider_error`

## Directory Structure

```text
llm-chat-mcp/
  README.md
  AGENTS.md
  PRD.md
  ARCHITECTURE.md
  pyproject.toml
  pdm.lock
  .python-version
  .env.example
  .gitignore

  src/
    llm_chat_mcp/
      __init__.py
      __main__.py
      server.py
      config.py
      errors.py

      schemas/
        __init__.py
        chat.py
        config.py
        errors.py

      tools/
        __init__.py
        chat.py

      providers/
        __init__.py
        registry.py
        refs.py

      dialects/
        __init__.py
        base.py
        registry.py
        gemini_generate_content.py
        openai_responses.py
        anthropic_messages.py
        openai_chat_completions.py

      sessions/
        __init__.py
        base.py
        memory.py
        sqlite.py

  tests/
    conftest.py
    test_config.py
    test_model_refs.py
    test_thread_store.py
    test_llm_chat.py
```

## Testing Strategy

First test layer:

- model reference parsing
- config loading and validation
- enabled provider/model enum expansion
- ThreadStore create/get/append/clear behavior
- dialect request normalization with mocked SDK calls
- normalized error mapping

Provider integration tests should require explicit environment variables and stay out of the default test run.

## Security

- Read API keys from environment variables.
- Keep secrets out of TOML examples committed to the repository.
- Log request IDs, provider IDs, model references, durations, and error codes by default.
- Prompt and response logging requires an explicit debug setting.
- Tool output should include normalized metadata and assistant text.
- Raw provider responses require an explicit debug path.
