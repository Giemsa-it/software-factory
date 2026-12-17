# Software Factory

A small software factory: I write a task as a GitHub issue, an AI step in n8n refines it
into a spec, I approve it, a coding agent builds it on branch `issue-N`, and I review the
pull request. Nothing is merged without my review.

## How a task flows through the factory

![One issue travelling through the factory](docs/architecture-flow.gif)

Static version: [docs/architecture.png](docs/architecture.png)

## Repository layout

| Folder           | Contents                                              |
|------------------|-------------------------------------------------------|
| `n8n/workflows/` | Exported n8n workflows (JSON), imported manually after review |
| `runner/`        | The runner that starts the coding agent (Basic B)     |
| `prompts/`       | Prompt for the refinement AI step                     |
| `docs/`          | Spec template, architecture diagram, notes            |
| `scripts/`       | Setup scripts (labels etc.)                           |
| `chess/`         | The product the factory builds                        |
| `CLAUDE.md`      | Standing instructions for the coding agent            |

## States (issue labels)

`Ideas` → `Refining` → `Ready for approval` → `Approved` → `Building`
→ (`Waiting for you` | `Stuck`) → `Your QA` → `Done`

Only I set `Approved`. One task is built at a time. Branch name: `issue-N`.

## How it runs

| Workflow / script | What it does |
|---|---|
| `n8n/workflows/refinement.json` | `Ideas` → AI writes a spec → `Ready for approval` |
| `n8n/workflows/start-builds.json` | If the runner is free, starts the oldest `Approved` issue (Basic B) |
| `n8n/workflows/collect-results.json` | Collects each build result from the runner; a crash or timeout → `Stuck` |
| `n8n/workflows/comment-router.json` | My comment moves a task: `Ready for approval` → back to refinement, `Waiting for you` / `Your QA` → `Approved` |
| `n8n/workflows/pr-followup.json` | Merged PR closes the issue → `Done` |
| `scripts/build-issue.sh N` | Runs the agent on issue N, verifies its work (runs the tests, flags changed tests or `.github/`) and opens a PR (can also be run by hand = Basic A) |
| `runner/server.py` | HTTP server n8n calls: `/refine`, `/run`, `/status`, `/collect`. One build at a time, 30-minute limit |

## Getting started

1. Start n8n (http://localhost:5678)
2. `./scripts/create-labels.sh <owner>/<repo>`
3. `export FACTORY_TOKEN=<long random string>` and `python3 runner/server.py`
4. Import the workflows from `n8n/workflows/`, choose credentials, publish
