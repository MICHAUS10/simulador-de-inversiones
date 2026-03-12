# CLAUDE.md — Simulador de Inversiones

This file provides guidance for AI assistants (Claude Code and similar tools) working on this repository.

---

## Project Overview

**simulador-de-inversiones** is an investment simulator application. The project is currently in its initial state (no source code committed yet).

- **Repository**: MICHAUS10/simulador-de-inversiones
- **Language/Stack**: To be determined as code is added
- **Purpose**: Simulate investment strategies, returns, and portfolio behavior

---

## Repository Status

This repository was initialized on 2026-03-12 and currently contains no source files. When code is added, update this document to reflect:

- Directory structure
- Tech stack and dependencies
- Build and run instructions
- Test setup

---

## Development Workflow

### Branch Conventions

- Feature branches: `feature/<short-description>`
- Bug fixes: `fix/<short-description>`
- Documentation: `docs/<short-description>`
- AI-assisted work: `claude/<task-description>`

### Commit Message Style

Use clear, imperative commit messages:

```
feat: add compound interest calculator
fix: correct annual return percentage formula
docs: update README with setup instructions
refactor: extract portfolio calculation logic
test: add unit tests for investment model
```

### Pull Request Process

1. Open a PR against `main` (or `develop` if it exists)
2. Describe what changed and why
3. Reference any related issues

---

## AI Assistant Conventions

### When adding new code

- Follow the language/framework conventions already present in the codebase
- Keep functions focused and small
- Add tests alongside new logic
- Do not add unnecessary dependencies

### When modifying existing code

- Read the relevant files before making changes
- Preserve existing code style (indentation, naming, structure)
- Avoid unrelated refactors in the same commit
- Run tests before committing

### Financial/Investment Domain Rules

- All monetary values should use consistent precision (e.g., 2 decimal places for currency)
- Be explicit about whether rates are annual, monthly, or daily
- Document assumptions for financial formulas (e.g., compounding frequency)
- Avoid floating-point arithmetic for critical monetary calculations — use a decimal/BigDecimal library if available in the chosen stack

---

## Updating This File

This file should be updated whenever:

- The tech stack is decided and scaffolding is added
- New dependencies or tools are introduced
- Development conventions change
- Build, lint, or test commands are established

Replace placeholder sections above with accurate information as the project grows.
