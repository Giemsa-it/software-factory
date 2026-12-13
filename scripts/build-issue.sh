#!/usr/bin/env bash
# =============================================================================
# build-issue.sh - Basic A: I start the coding agent myself on one issue.
#
#   Usage:  ./scripts/build-issue.sh <issue-number>
#
# What happens, step by step:
#   1. Check that the issue has the label "Approved" (only I can set that).
#   2. Create a fresh branch called issue-N from main.
#   3. Set the label "Building".
#   4. Give Claude Code the issue + the approved spec and let it work.
#   5. Read the last line of Claude's answer (STATUS: DONE / QUESTION / STUCK)
#      and move the issue to the right state:
#        DONE      -> commit, push, open a pull request, label "Your QA"
#        QUESTION  -> post the question on the issue,   label "Waiting for you"
#        STUCK     -> post the error on the issue,      label "Stuck"
#
# The agent is only allowed to edit files and run Python/tests.
# This script does all the git work, and only I can merge the pull request.
# =============================================================================
set -euo pipefail   # stop on the first error

ISSUE="${1:?Usage: $0 <issue-number>}"
BRANCH="issue-$ISSUE"

cd "$(git rev-parse --show-toplevel)"          # always run from the repo root
mkdir -p .factory/logs
LOG_FILE=".factory/logs/issue-$ISSUE-$(date +%Y%m%d-%H%M%S).log"


# ----- Small helper functions ------------------------------------------------

# Replace the issue's state label with a new one.
set_state() {
  local from="$1" to="$2"
  gh issue edit "$ISSUE" --remove-label "$from" --add-label "$to"
}

# Write a comment on the issue.
comment() {
  gh issue comment "$ISSUE" --body "$1"
}

# Throw away the agent's changes and go back to main.
discard_changes() {
  git checkout -- . && git clean -fd && git checkout main
}


# ----- Step 1: Safety checks -------------------------------------------------

labels=$(gh issue view "$ISSUE" --json labels --jq '.labels[].name')
if ! echo "$labels" | grep -qx "Approved"; then
  echo "Issue #$ISSUE is not 'Approved'. Stopping."
  exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
  echo "You have uncommitted changes. Commit them first."
  exit 1
fi


# ----- Step 2 + 3: Fresh branch and label "Building" -------------------------

git checkout main
git pull --ff-only
git checkout -B "$BRANCH"
set_state "Approved" "Building"


# ----- Step 4: Let the agent build -------------------------------------------

title=$(gh issue view "$ISSUE" --json title --jq '.title')

# The issue text plus all comments (the AI-refined spec and my answers).
issue_text=$(gh issue view "$ISSUE" --json body,comments --jq '
  (.body // "") + "\n\n--- Comments ---\n\n" +
  ([.comments[] | .author.login + ":\n" + .body] | join("\n\n---\n\n"))')

prompt="You are the coding agent in a software factory.
Build GitHub issue #$ISSUE: $title

Follow the rules in CLAUDE.md. The approved spec is the latest
'Refined spec' comment, together with any later answers from me.

$issue_text"

echo "Claude is building issue #$ISSUE on branch $BRANCH ..."
echo "(this takes a few minutes - output is saved in $LOG_FILE)"

# --permission-mode acceptEdits : the agent may edit files without asking
# --allowedTools               : the only commands the agent may run
claude -p "$prompt" \
  --permission-mode acceptEdits \
  --allowedTools "Bash(python3:*)" "Bash(python:*)" "Bash(pytest:*)" "Bash(ls:*)" "Bash(cat:*)" \
                 "Bash(git status:*)" "Bash(git diff:*)" \
  > "$LOG_FILE" 2>&1 || true      # don't stop the script if Claude fails


# ----- Step 5: Read the status line and move the issue -----------------------

status=$(grep '^STATUS:' "$LOG_FILE" | tail -1 || true)
summary=$(grep -v '^STATUS:' "$LOG_FILE" | tail -60)
echo "Agent finished with: ${status:-<no status line>}"

case "$status" in

  "STATUS: DONE"*)
    # The agent says it is done - but did it actually change anything?
    if [ -z "$(git status --porcelain)" ]; then
      comment "🏭 The agent said DONE but did not change any files."
      set_state "Building" "Stuck"
      git checkout main
      exit 1
    fi

    git add -A
    git commit -m "Issue #$ISSUE: $title"
    git push -u origin "$BRANCH" --force-with-lease

    gh pr create --base main --head "$BRANCH" \
      --title "#$ISSUE: $title" \
      --body "Closes #$ISSUE

## What the agent did
$summary

_Built by the factory. Review before merging._"

    set_state "Building" "Your QA"
    git checkout main
    echo "Pull request opened. Review it on GitHub."
    ;;

  "STATUS: QUESTION"*)
    question="${status#STATUS: QUESTION: }"
    comment "🏭 The agent has a question:

$question

_Answer in a comment, set the label back to \`Approved\` and run the build again._"
    set_state "Building" "Waiting for you"
    discard_changes
    echo "The agent asked a question - see issue #$ISSUE."
    ;;

  *)
    comment "🏭 The agent got stuck.

Last lines of output:
\`\`\`
$(tail -20 "$LOG_FILE")
\`\`\`"
    set_state "Building" "Stuck"
    discard_changes
    echo "The agent got stuck - see issue #$ISSUE."
    ;;
esac
