# Software Factory

A small software factory: I write a task as a GitHub issue, an AI step in n8n refines it
into a spec, I approve it, a coding agent builds it on branch `issue-N`, and I review the
pull request. Nothing is merged without my review.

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

## Getting started

1. `docker compose up -d` (n8n on http://localhost:5678)
2. `./scripts/create-labels.sh <owner>/<repo>`
3. Import workflows from `n8n/workflows/`
