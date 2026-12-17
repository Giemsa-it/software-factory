#!/usr/bin/env bash
# =============================================================================
# build-issue.sh - runs the coding agent on one issue.
#
#   Usage:  ./scripts/build-issue.sh <issue-number>
#   Basic A: I run it by hand.  Basic B: the runner runs it when n8n says so.
#
# What happens, step by step:
#   1. Safety checks: the issue is "Approved", I wrote it, the working tree is clean.
#   2. Branch issue-N: continue it if it already exists on GitHub (review
#      feedback), otherwise start a fresh one from main. Label "Building".
#   3. Give Claude Code the issue + the approved spec + my comments.
#   4. Read the last line of Claude's answer (STATUS: DONE / QUESTION / STUCK):
#        QUESTION -> post the question on the issue,  label "Waiting for you"
#        STUCK    -> post the error on the issue,     label "Stuck"
#        DONE     -> step 5
#   5. Verify the agent's work myself (don't just trust "DONE"):
#        - did it change any files?             no   -> "Stuck"
#        - do the tests pass when I run them?   no   -> "Stuck"
#        - did it change existing tests or .github/?  yes -> PR gets "Flagged"
#   6. Commit, push, open (or update) the pull request with the REAL test
#      result, label "Your QA".
#
# The agent may only edit files and run Python/tests. This script does all the
# git work, and only I can merge the pull request.
#
# Exit code 0 = the issue was moved to a new state by this script.
# Any other exit code = something went wrong before that; the "Collect results"
# workflow in n8n then marks the issue "Stuck".
# =============================================================================
set -euo pipefail   # stop on the first error

ISSUE="${1:?Usage: $0 <issue-number>}"
BRANCH="issue-$ISSUE"
TEST_COMMAND="python3 -m pytest -q"

cd "$(git rev-parse --show-toplevel)"          # always run from the repo root
mkdir -p .factory/logs
LOG_FILE=".factory/logs/issue-$ISSUE-$(date +%Y%m%d-%H%M%S).log"


# ----- Small helper functions ------------------------------------------------

# Replace the issue's state label with a new one.
set_state() {
  local from="$1" to="$2"
  gh issue edit "$ISSUE" --remove-label "$from" --add-label "$to"
}

# Write a comment on the issue. Factory comments start with 🏭 so the
# "Comment router" workflow can tell them apart from my own comments.
comment() {
  gh issue comment "$ISSUE" --body "🏭 $1"
}

# Throw away the agent's uncommitted changes and go back to main.
discard_changes() {
  git checkout -- . && git clean -fd && git checkout main
}


# ----- Step 1: Safety checks -------------------------------------------------

labels=$(gh issue view "$ISSUE" --json labels --jq '.labels[].name')
if ! echo "$labels" | grep -qx "Approved"; then
  echo "Issue #$ISSUE is not 'Approved'. Stopping."
  exit 1
fi

# Only tasks I wrote: the issue author must be the account the factory runs as.
author=$(gh issue view "$ISSUE" --json author --jq '.author.login')
me=$(gh api user --jq '.login')
if [ "$author" != "$me" ]; then
  echo "Issue #$ISSUE was written by '$author', not by '$me'. The factory only builds my own tasks."
  exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
  echo "The working tree has uncommitted changes. Commit them first."
  exit 1
fi


# ----- Step 2: Branch and label "Building" -----------------------------------

git checkout main
git pull --ff-only

if git ls-remote --exit-code --heads origin "$BRANCH" > /dev/null 2>&1; then
  # The branch exists: I sent the task back from "Your QA" with a comment.
  git fetch origin "$BRANCH"
  git checkout -B "$BRANCH" "origin/$BRANCH"
  echo "Continuing on existing branch $BRANCH"
else
  git checkout -B "$BRANCH"
fi
set_state "Approved" "Building"


# ----- Step 3: Let the agent build -------------------------------------------

title=$(gh issue view "$ISSUE" --json title --jq '.title')

# The issue text plus all comments (the AI-refined spec and my answers).
issue_text=$(gh issue view "$ISSUE" --json body,comments --jq '
  (.body // "") + "\n\n--- Comments ---\n\n" +
  ([.comments[] | .author.login + ":\n" + .body] | join("\n\n---\n\n"))')

prompt="You are the coding agent in a software factory.
Build GitHub issue #$ISSUE: $title

Follow the rules in CLAUDE.md. The approved spec is the latest
'Refined spec' comment, together with any later answers from me.
If this branch already contains work from an earlier run, keep it and
address my latest comments (review feedback) instead of starting over.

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


# ----- Step 4: Read the agent's status line ----------------------------------

status=$(grep '^STATUS:' "$LOG_FILE" | tail -1 || true)
summary=$(grep -v "^STATUS:" "$LOG_FILE" | tail -60 || true)
echo "Agent finished with: ${status:-<no status line>}"

case "$status" in
  "STATUS: QUESTION"*)
    question="${status#STATUS: QUESTION: }"
    comment "The agent has a question:

$question

_Answer in a comment - the factory then moves the task back to \`Approved\` and restarts the agent._"
    set_state "Building" "Waiting for you"
    discard_changes
    echo "The agent asked a question - see issue #$ISSUE."
    exit 0
    ;;
  "STATUS: DONE"*)
    ;;   # go on to step 5
  *)
    comment "The agent got stuck.

Last lines of output:
\`\`\`
$(tail -20 "$LOG_FILE")
\`\`\`"
    set_state "Building" "Stuck"
    discard_changes
    echo "The agent got stuck - see issue #$ISSUE."
    exit 0
    ;;
esac


# ----- Step 5: Verify the agent's work ---------------------------------------

# 5a. Did it change anything?  (a rework run may only add to earlier commits)
if [ -z "$(git status --porcelain)" ] && [ -z "$(git diff --name-only main...HEAD)" ]; then
  comment "The agent said DONE but did not change any files."
  set_state "Building" "Stuck"
  git checkout main
  exit 0
fi

# 5b. Run the tests myself.
set +e
test_output=$($TEST_COMMAND 2>&1)
test_exit=$?
set -e
test_result=$(echo "$test_output" | tail -15)

if [ "$test_exit" -ne 0 ]; then
  comment "The agent said DONE, but the tests fail when the factory runs them (\`$TEST_COMMAND\`):
\`\`\`
$test_result
\`\`\`"
  set_state "Building" "Stuck"
  discard_changes
  echo "Tests failed - see issue #$ISSUE."
  exit 0
fi

# 5c. Did it change existing tests or anything in .github/ ?
git add -A
changed_tests=$(git diff --cached --name-only --diff-filter=MDR main -- tests/)
changed_github=$(git diff --cached --name-only main -- .github/)
flagged_files=$(printf '%s\n%s\n' "$changed_tests" "$changed_github" | sed '/^$/d')


# ----- Step 6: Commit, push, pull request ------------------------------------

if [ -n "$(git diff --cached --name-only)" ]; then
  git commit -m "Issue #$ISSUE: $title"
fi
git push -u origin "$BRANCH"

warning=""
if [ -n "$flagged_files" ]; then
  warning="## ⚠️ Flagged: existing tests or .github/ changed
Check these changes carefully before merging:
\`\`\`
$flagged_files
\`\`\`
"
fi

body="Closes #$ISSUE

$warning
## What the agent did
$summary

## Test result (run by the factory: \`$TEST_COMMAND\`)
\`\`\`
$test_result
\`\`\`

_Built by the factory. Review before merging. To send it back to the agent,
comment on the issue - not here._"

pr_state=$(gh pr view "$BRANCH" --json state --jq '.state' 2>/dev/null || echo "NONE")
if [ "$pr_state" = "OPEN" ]; then
  gh pr comment "$BRANCH" --body "$body"
  pr_url=$(gh pr view "$BRANCH" --json url --jq '.url')
else
  pr_url=$(gh pr create --base main --head "$BRANCH" --title "#$ISSUE: $title" --body "$body")
fi

if [ -n "$flagged_files" ]; then
  gh pr edit "$BRANCH" --add-label "Flagged"
fi

comment "Pull request ready for review: $pr_url

_Merge it if it is good. To send it back to the agent, comment here._"
set_state "Building" "Your QA"
git checkout main
echo "Pull request ready: $pr_url"
