#!/usr/bin/env bash
# Creates the factory's state labels. Requires the GitHub CLI (gh auth login).
# Usage: ./scripts/create-labels.sh owner/repo
set -euo pipefail
REPO="${1:?Usage: $0 owner/repo}"

create() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }

create "Ideas"              "c5def5" "Rough task written by me"
create "Refining"           "bfd4f2" "AI step is turning the idea into a spec"
create "Ready for approval" "fbca04" "Read the spec: comment or approve"
create "Approved"           "0e8a16" "Approved by me, waiting for the factory"
create "Building"           "1d76db" "Coding agent is working on branch issue-N"
create "Waiting for you"    "d93f0b" "Agent asked a question on the issue"
create "Stuck"              "b60205" "Agent failed or ran over 30 minutes"
create "Your QA"            "5319e7" "Pull request ready for my review"
create "Done"               "000000" "PR merged or issue closed"
create "Flagged"            "e11d21" "Agent changed tests or .github/ - review carefully"

echo "Labels created in $REPO"
