# Factory log – what was built, what went wrong, what changed

Used as raw material for the report's evaluation and reflection sections.

## Architecture as built
- **GitHub issues + labels as states**: Ideas → Refining → Ready for approval → Approved →
  Building → (Waiting for you | Stuck) → Your QA → Done. Extra label `Flagged` (Advanced).
- **n8n (Docker on Mac)**
  - `refinement.json`: every 2 min, `Ideas` issues → `Refining` → fetch comments →
    Code node builds the prompt → runner `/refine` → post "🤖 Refined spec" → `Ready for approval`.
  - `pr-followup.json`: every 2 min, closed issues with `Your QA` → `Done`.
- **Runner** (`runner/server.py`): small Python HTTP server. `/refine` runs `claude -p` in an
  empty temp folder. Protected by an `X-Factory-Token` header. Removes `ANTHROPIC_API_KEY`
  so the Claude Pro subscription is used.
- **Model choice**: Claude Pro has no API key, so the AI step calls Claude Code (`claude -p`)
  through the runner. The prompt itself lives in n8n (Code node), copy in `prompts/refine.md`.
- **Basic A**: `scripts/build-issue.sh N`, started by me. Checks `Approved` + clean working tree →
  branch `issue-N` → `Building` → `claude -p` with issue + comments → reads `STATUS:` line →
  DONE: commit, push, open PR, `Your QA` · QUESTION: comment, `Waiting for you` ·
  STUCK: comment with output, `Stuck`. The agent may only edit files and run python/pytest/ls/cat/
  git status/git diff. Only the script does git work; only I merge.
- **CLAUDE.md**: ask instead of guessing, don't touch existing tests or `.github/`, write and run
  tests, don't commit/push, end with a STATUS line. Later added: exact test command.

## Setup problems
- n8n → runner failed with "bad or missing X-Factory-Token" several times. Likely cause: an old
  runner still running in the background with a different token. Fixed by killing whatever
  listened on port 8787 and restarting with one known token.
- When the AI step failed, the issue was left in `Refining` (the workflow only picks up `Ideas`)
  and had to be reset by hand. Weakness: no error branch.
- n8n auto-selected the wrong credential on the GitHub nodes.
- `.DS_Store` files had been committed; removed and `.gitignore` added.

## Tasks run through the factory (13 Dec)
| Issue | Task | PR | What happened |
|---|---|---|---|
| #1 | Draw a chess board in the terminal | #2 | 1 question (module/function name, start command) because the spec's open questions were unanswered when approved. Then DONE. 9 tests. |
| #3 | Show coordinates | #7 | 1 question: the task would break an existing test, so the agent asked (CLAUDE.md rule worked). Allowed to change one assertion; it changed only that. 14 tests. |
| #4 | Move a piece with a command | #8 | DONE first time (open questions answered before approval). Added a new entry point `python -m chess.play` instead of changing `python -m chess`; duplicated the render function. 43 tests. |
| #5 | White and black take turns | #9 | I added extra requirements in a comment, outside refinement → agent asked to change 2 tests (allowed). Then STUCK twice: (a) ran `python -m pytest` but only `python3` was allowed → allowed `python` and put the exact test command in CLAUDE.md; (b) pytest not installed on the Mac → installed it. Then DONE. 54 tests. |
| #6 | Pawns move legally | #10 | DONE first time. New `chess/rules.py`, no existing tests changed. 86 tests. Review found a bug: white can move black pieces (not in any spec). |

### Basic B run
| Issue | Task | PR | What happened |
|---|---|---|---|
| #11 | Player may only move own pieces (the bug found in review of #6) | #12 | First fully automatic run: I only set `Approved`, n8n started the runner, the agent built it. First attempt did nothing for ~15 min because the new workflow was not published – an unpublished workflow fails silently. Then DONE. Only `chess/game.py` + a new test file changed. 93 tests. |

## Closing the gaps against the checklist (17 Dec)
A check against the project checklist found three missing Basic B / flow requirements, plus the
first part of Advanced that was cheap to add:
- **Comment router** (new workflow): my newest comment moves a task – `Ready for approval` →
  `Ideas` (new refinement round), `Waiting for you` → `Approved`, `Your QA` → `Approved`.
  Only comments by the task's author count; factory comments (starting with `## 🤖` or `🏭`)
  are ignored, because the factory posts with my token too.
- **Collect results** (new workflow) + runner `POST /collect`: each finished build is handed to
  n8n once. A crash (exit code ≠ 0) or a timeout → comment with the last output + `Stuck`.
  The runner no longer writes to GitHub itself.
- **Only my tasks**: the build script stops unless the issue author is the account the factory
  runs as.
- **Advanced, part 1**: the build script no longer trusts "DONE". It checks that files changed,
  runs `python3 -m pytest -q` itself (fail → `Stuck`), puts the real test output in the PR, and
  adds `Flagged` + a warning to the PR if existing tests or `.github/` changed.
- **Review feedback on the same branch**: if `issue-N` already exists, the agent continues on it
  and the open PR gets a new comment instead of a new PR.
- Bug found while testing: if the agent wrote only the STATUS line, `grep -v` found nothing and
  `set -o pipefail` stopped the script. Fixed with `|| true`.

### Full-flow run (17 Dec)
| Issue | Task | PR | What happened |
|---|---|---|---|
| #13 | `help` command | #14 | First spec had 5 open questions and guessed the move format (it could not see the code). My comment → Comment router sent it back → new spec with no open questions and 13 checkable criteria. I set `Approved`; built automatically; the factory ran the tests itself (121 passed) and put the result in the PR; no tests changed, so not Flagged. My review comment on the issue → `Approved` → the agent continued on the same branch, same PR got a new comment (123 passed). Merged → `Done`. |

Observation: the spec comment's footer still says "move the label back to Ideas" – outdated now that
the router moves tasks.

## Lessons
- "Ask instead of guessing" and "don't touch tests" worked: 3 relevant questions, the agent never
  changed a test without permission.
- Unanswered open questions at approval cost an extra round. Better: answer them before
  `Approved`, or let the refinement prompt pick defaults.
- Changing requirements in a comment, outside refinement, caused more interruptions. Better: send
  the issue back to `Ideas` for a new spec.
- The agent was only as reliable as its instructions. Without pytest, tasks #1/#3/#4 could not be
  verified by the agent (they passed when I reviewed them); with an exact test command it honestly
  reported STUCK. → Argument for the Advanced idea: the runner should run the tests itself.
- On STUCK the script throws away the agent's work, so the whole task is rebuilt. Future work:
  keep the work on the branch.
- The agent builds exactly the spec and nothing more (moving the opponent's pieces) → human QA is
  still needed and specs must be precise.
- Polling has no error signal: an unpublished workflow or a stopped runner just means "nothing
  happens". A health check / alert would help.
- The agent does not clean up across files (duplicated rendering in #4) unless asked.

## Basic B (added 13 Dec)
- Runner got `/run` (starts `build-issue.sh` in a background thread, answers 202 at once,
  409 if busy) and `/status`. Builds over 30 minutes are killed (whole process group, so
  claude stops too), the issue gets a comment and `Stuck`, and the half-done work is removed.
- New n8n workflow `start-builds.json`: every 2 min ask the runner `/status` → if not running,
  get the oldest `Approved` issue → `/run`. One task at a time is enforced by the runner.
- Design choice: the build script still writes results (labels, comments, PR) to GitHub
  itself, so n8n schedules and the runner executes. Known weakness: if the build script stops
  at its safety check (e.g. uncommitted changes), the issue stays `Approved` and n8n retries
  every 2 minutes.

## Open items
- Architecture diagram, report (max 5 pages).
- Replace the temporary runner token with a long random one before submission.
