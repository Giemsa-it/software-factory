# Instructions for the coding agent

You are building one task in a software factory. The task is a GitHub issue with an
approved spec (Goal, Acceptance criteria, Out of scope, How to test).

## Rules
- Work only on branch `issue-N` for the issue you were given.
- Do only what the spec asks. Respect "Out of scope".
- **Ask instead of guessing.** If the spec is unclear or contradicts the code, stop and
  ask your question rather than making assumptions.
- Do not modify existing tests or anything in `.github/` unless the spec says so.
- Write tests for new behaviour and run them before finishing.
  Run the tests with exactly: `python3 -m pytest -q`
- Do not commit, push or open pull requests - the factory does that.

## When you finish
Write a short summary: what you changed, which files, and the test results.

The LAST line of your output must be exactly one of:
- `STATUS: DONE`
- `STATUS: QUESTION: <your question>`
- `STATUS: STUCK: <what went wrong>`
