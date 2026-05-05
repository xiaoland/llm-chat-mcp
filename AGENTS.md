# AGENTS.md

## Working Agreement

- Think and reason in English.
- Communicate with the user in Traditional Chinese.
- Verify user claims against local files, official documentation, or executable behavior when practical.
- Confirm high-level product and architecture details before implementation work that changes runtime behavior.
- Keep changes focused on the requested scope.
- Prefer direct, factual explanations with enough context to support decisions.

## Project References

- Product requirements live in [PRD.md](./PRD.md).
- Technical architecture lives in [ARCHITECTURE.md](./ARCHITECTURE.md).
- README is the repository entry point and should stay concise.

## Repository Hygiene

- Use `rg` for search.
- Use `apply_patch` for manual file edits.
- Avoid unrelated refactors.
- Avoid committing generated files, local credentials, logs, build output, dependency directories, or virtual environments.
- Before finalizing code changes, run the relevant tests or type checks when they exist.

## Documentation Hygiene

- Keep detailed product decisions in `PRD.md`.
- Keep detailed implementation design in `ARCHITECTURE.md`.
- Keep `README.md` and this file as index-style documents.
- Update cross-references when moving or renaming files.
