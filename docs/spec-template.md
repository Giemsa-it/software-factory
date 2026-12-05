# Spec template

Every task is refined into this format before it can be approved.

```markdown
## Goal
One or two sentences: what should exist when this is done, and why.

## Context
Relevant existing code/files and dependencies on other issues (e.g. "needs #3").

## Acceptance criteria
- [ ] Concrete, testable statement
- [ ] Concrete, testable statement

## Out of scope
What the agent must NOT do in this task.

## How to test
Commands to run and what they should show (e.g. `pytest chess/tests`).

## Open questions
Questions I must answer before approval. "None" if none.
```

## Why these sections (for the report)

- **Goal**: keeps the agent focused on outcome, not just activity.
- **Context**: agents guess when they lack context; dependencies stop it building on missing code.
- **Acceptance criteria**: the yardstick for my QA and for any later AI review.
- **Out of scope**: limits scope creep, the most common agent failure.
- **How to test**: lets the agent (and runner) verify its own work.
- **Open questions**: forces ambiguity to surface *before* building, not during.
