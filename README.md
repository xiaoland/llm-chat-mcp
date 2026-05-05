# llm-chat-mcp

`llm-chat-mcp` is a minimal MCP server that lets agents call configured chatbot-style LLM backends through one simple tool.

The project is designed for agents such as Codex, Gemini CLI, Claude Code, and other MCP clients that need an external model for review, synthesis, comparison, or second opinions.

## Current Direction

- Runtime: Python 3.13.
- Package manager: PDM.
- MCP framework: FastMCP.
- First provider SDK focus: `google-genai`.
- Public tool surface: one `llm_chat` tool.
- Session storage: a small project-owned `ThreadStore`.

## Documentation

- [PRD.md](./PRD.md): product goals, user stories, scope, and acceptance criteria.
- [ARCHITECTURE.md](./ARCHITECTURE.md): configuration model, tool contract, provider/dialect split, ThreadStore design, and directory structure.
- [AGENTS.md](./AGENTS.md): working rules for agents editing this repository.

## Repository Status

The first implementation is in place: PDM project setup, FastMCP server, one `llm_chat` tool, TOML config loading, model reference validation, Gemini dialect support, in-memory thread storage, and unit tests.

Use [llm-chat-mcp.example.toml](./llm-chat-mcp.example.toml) as the starting config.

```sh
pdm install
pdm run test
pdm run serve -- --config llm-chat-mcp.example.toml
```
