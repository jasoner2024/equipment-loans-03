#!/usr/bin/env bash
# Local helper for the equipment loan service.
# Works with Docker or Podman, on macOS (Terminal) and Windows (Git Bash).
# You need neither Python nor Terraform on your laptop: they run in a container.
#
#   bash dev.sh check               check your set-up (run this first)
#   bash dev.sh start 2.3           start (or go back to) a question: branch q2-3 from the latest main
#   bash dev.sh submit 2.3          commit everything, push, and open or update the pull request
#                                   (with no change since the last submit, it makes an empty commit,
#                                   so the workflows run again)
#   bash dev.sh test [args]         run the unit tests (args go to pytest, e.g. -k booking, or tools)
#   bash dev.sh lint                run the linter and the format check
#   bash dev.sh python [args]       run Python in the container, e.g. python tools/x.py
#                                   (files it writes in the project are copied back to your laptop)
#   bash dev.sh tf <folder> <cmd>   run Terraform in a folder, e.g. tf terraform/q1-3 apply -auto-approve
#                                   (each run starts with no state; use "shell" for several commands)
#   bash dev.sh run | logs | stop   start the API on http://localhost:8080, show its logs, stop it
#   bash dev.sh shell               open a shell in the development container (changes are not saved)
#
# Settings (optional): ENGINE=docker|podman  PORT=8080  EXTRA_BUILD_ARGS="--network host"

set -euo pipefail
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*"   # stop Git Bash on Windows from changing paths
cd "$(dirname "$0")"

DEV_IMAGE=loanbook-dev
APP_IMAGE=loanbook-app
APP_NAME=loanbook-app
TF_CACHE=loanbook-tf-cache
# Terraform's own name resolver asks for the IPv4 and IPv6 addresses at the same time. On a
# Podman machine one answer was sometimes lost, so Terraform got only IPv6 addresses (which the
# machine cannot reach) and failed after 30 seconds. One question at a time avoids that.
TF_DNS=--dns-option=single-request
PORT="${PORT:-8080}"

say()  { printf '%s\n' "$*"; }
stop_msg() { say ""; say "STOP: $*"; exit 1; }

pick_engine() {
  if [ -n "${ENGINE:-}" ]; then
    command -v "$ENGINE" >/dev/null 2>&1 || stop_msg "ENGINE=$ENGINE is not installed."
    "$ENGINE" info >/dev/null 2>&1 || stop_msg "$ENGINE is installed but not running."
    return
  fi
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then ENGINE=docker; return; fi
  if command -v podman >/dev/null 2>&1 && podman info >/dev/null 2>&1; then ENGINE=podman; return; fi
  if command -v docker >/dev/null 2>&1; then
    stop_msg "Docker is installed but not running. Start Docker Desktop, wait until it says running, then try again."
  fi
  if command -v podman >/dev/null 2>&1; then
    stop_msg "Podman is installed but not running. Run: podman machine start   (first time: podman machine init)"
  fi
  stop_msg "Neither Docker nor Podman was found. Tell the interviewer."
}

# Interactive containers need winpty in Git Bash on Windows.
tty_prefix() {
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) if command -v winpty >/dev/null 2>&1; then printf 'winpty'; fi ;;
  esac
}

build() {  # build <image> <dockerfile> [extra args...]
  local image="$1" file="$2"; shift 2
  local extra=()
  if [ -n "${EXTRA_BUILD_ARGS:-}" ]; then read -r -a extra <<< "$EXTRA_BUILD_ARGS"; fi
  # Up to 3 tries: just after "podman machine start" or a Docker Desktop start, the network
  # inside the engine is often not ready for the first download.
  local n
  for n in 1 2 3; do
    if "$ENGINE" build ${extra[@]+"${extra[@]}"} "$@" -t "$image" -f "$file" .; then return 0; fi
    if [ "$n" -lt 3 ]; then
      say "The build failed (often the network is not ready yet). Trying again in 15 seconds ($n of 3)." >&2
      sleep 15
    fi
  done
  return 1
}

build_dev()  {
  build "$DEV_IMAGE" Dockerfile.dev -q >/dev/null \
    || stop_msg "The development image did not build. Check your internet connection and tell the interviewer."
}
in_dev()     { "$ENGINE" run --rm "$DEV_IMAGE" "$@"; }

# Runs inside the container for "python" and "tf". It notes which project files the command
# creates or changes, so that in_dev_save can copy them back to the laptop.
# shellcheck disable=SC2016  # expanded inside the container, not here
SAVE_SCRIPT='
mode="$1"; shift
touch /tmp/.start
if [ "$mode" = tf ]; then
  ( dir="$1"; shift
    cd "$dir" || exit 1
    n=1   # init downloads providers: try 3 times, in case the network is not ready yet
    until terraform init -input=false -no-color > /tmp/init.log 2>&1; do
      [ "$n" -lt 3 ] || { cat /tmp/init.log; exit 1; }
      echo "terraform init failed (often the network is not ready yet). Trying again in 10 seconds ($n of 3)." >&2
      n=$((n + 1)); sleep 10
    done
    terraform "$@"; rc=$?
    if [ -d out ]; then
      for f in out/*; do
        case "$f" in
          *.json|*.txt|*.md|*.yaml|*.csv) printf "\n== %s\n" "$f"; cat "$f"; echo ;;
          *) printf "\n== %s (%s bytes)\n" "$f" "$(wc -c < "$f")" ;;
        esac
      done
    fi
    exit $rc )
  rc=$?
  find . -type f -newer /tmp/.start -name "*.tf" > /tmp/changed.txt
else
  "$@"; rc=$?
  find . -type f -newer /tmp/.start ! -path "*/__pycache__/*" ! -path "./.pytest_cache/*" \
    ! -path "./.ruff_cache/*" ! -path "*/.terraform/*" ! -path "*/out/*" \
    ! -name "*.tfstate*" ! -name ".terraform.lock.hcl" > /tmp/changed.txt
fi
tar -cf /tmp/changed.tar -T /tmp/changed.txt
exit $rc'

# Run a command in the development container, then copy the project files it created or
# changed (for example docs/api.md, or code formatted by ruff or terraform fmt) back to the
# laptop. Terraform state, out/ folders and caches stay in the container.
in_dev_save() {  # in_dev_save py|tf <args...>
  local cid rc=0 tmp
  cid=$("$ENGINE" create $TF_DNS -v "$TF_CACHE:/opt/terraform-cache" "$DEV_IMAGE" sh -c "$SAVE_SCRIPT" sh "$@") \
    || stop_msg "Could not create the container."
  "$ENGINE" start -a "$cid" || rc=$?
  tmp=$(mktemp "${TMPDIR:-/tmp}/devsh.XXXXXX")
  if "$ENGINE" cp "$cid:/tmp/changed.tar" - 2>/dev/null | tar -xOf - changed.tar > "$tmp" 2>/dev/null \
     && [ -n "$(tar -tf "$tmp" 2>/dev/null)" ]; then
    tar -xf "$tmp"
    tar -tf "$tmp" | sed 's#^\./##; s#^#Saved on your laptop: #' >&2
  fi
  rm -f "$tmp"
  "$ENGINE" rm -f "$cid" >/dev/null 2>&1 || true
  return "$rc"
}

wait_for_app() {
  if ! command -v curl >/dev/null 2>&1; then sleep 5; return 0; fi
  for _ in $(seq 1 30); do
    if curl -fsS "http://localhost:$PORT/health" >/dev/null 2>&1; then return 0; fi
    sleep 1
  done
  return 1
}

# Question number to branch name: 2.3 -> q2-3, 3.x -> q3-x.
branch_for() {
  case "${1:-}" in
    [0-3].[0-9]|[0-3].[xX]) printf 'q%s' "$(printf '%s' "$1" | tr '.X' '-x')" ;;
    *) stop_msg "Give the question number, for example: bash dev.sh $2 2.3" ;;
  esac
}

# owner/repository of the origin remote, for the pull request link.
repo_path() {
  git remote get-url origin | sed -E 's#^(git@github\.com:|https://github\.com/)##; s#\.git$##'
}

cmd="${1:-help}"
[ $# -gt 0 ] && shift

case "$cmd" in
  check)
    say "[1/5] Container engine"
    pick_engine
    say "      Using $ENGINE: $("$ENGINE" --version)"
    say "[2/5] Building the development image (first time: 2 to 4 minutes)"
    build "$DEV_IMAGE" Dockerfile.dev || stop_msg "The image did not build. Check your internet connection and tell the interviewer."
    say "[3/5] Running the unit tests"
    in_dev pytest -q || stop_msg "The unit tests failed. Tell the interviewer."
    say "[4/5] Running the linter"
    in_dev sh -c "ruff check . && ruff format --check ." || stop_msg "The linter failed. Tell the interviewer."
    say "[5/5] Terraform"
    in_dev terraform version || stop_msg "Terraform did not start. Tell the interviewer."
    say ""
    say "SETUP OK ($ENGINE)"
    ;;
  start)
    q="${1:-}"; b=$(branch_for "$q" start)
    if [ -n "$(git status --porcelain)" ]; then
      stop_msg "You have changes that are not submitted. Submit them first: bash dev.sh submit <question>"
    fi
    git switch -q main
    git pull -q --ff-only origin main || stop_msg "Could not update main. Tell the interviewer."
    if git show-ref --verify --quiet "refs/heads/$b"; then
      git switch -q "$b"
      say "Back on question $q (branch $b)."
    else
      git switch -q -c "$b"
      say "Started question $q on branch $b. Work on it, then run: bash dev.sh submit $q"
    fi
    ;;
  submit)
    q="${1:-}"; b=$(branch_for "$q" submit)
    current=$(git rev-parse --abbrev-ref HEAD)
    [ "$current" = "$b" ] || stop_msg "You are on branch $current, not $b. Run: bash dev.sh start $q"
    # AI must stay off for the whole test: this file turns it off in VS Code.
    if ! git diff --quiet origin/main -- .vscode/settings.json 2>/dev/null; then
      stop_msg "Do not change .vscode/settings.json (it keeps AI off). Undo it: git checkout origin/main -- .vscode/settings.json"
    fi
    git add -A
    # Commit messages follow the "type(scope): text" style, for example chore(q2-3): work in progress
    if ! git diff --cached --quiet; then
      git commit -q -m "chore($b): ${2:-work in progress}"
    elif [ "$(git rev-parse HEAD)" = "$(git rev-parse -q --verify "origin/$b" 2>/dev/null || true)" ]; then
      # Nothing new since the last submit: an empty commit makes the workflows run again.
      git commit -q --allow-empty -m "chore($b): run again"
      say "No change since the last submit: made an empty commit so the workflows run again."
    fi
    git push -q -u origin "$b" || stop_msg "The push failed. Sign in to GitHub (see the set-up sheet), then submit again."
    link="https://github.com/$(repo_path)/compare/main...$b?expand=1"
    url=""
    if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
      state=$(gh pr view "$b" --json state -q .state 2>/dev/null || true)
      if [ "$state" != "OPEN" ]; then
        gh pr create --head "$b" --base main --title "Q$q" --body "Question $q" >/dev/null 2>&1 || true
      fi
      url=$(gh pr view "$b" --json url,state -q 'select(.state == "OPEN") | .url' 2>/dev/null || true)
    fi
    if [ -n "$url" ]; then
      say "Submitted. Pull request: $url"
    else
      # No gh, gh signed in to another account, or the pull request could not be created.
      say "Submitted. If this is the first submit for question $q, open this link and click"
      say "'Create pull request' (title: Q$q):  $link"
    fi
    say "Do not merge. Leave the pull request open."
    ;;
  test)
    pick_engine; build_dev
    if [ $# -eq 0 ]; then in_dev pytest -q; else in_dev pytest "$@"; fi
    ;;
  lint)
    pick_engine; build_dev
    in_dev sh -c "ruff check . && ruff format --check --diff ."
    ;;
  python)
    pick_engine; build_dev
    # Files the script writes in the project are copied back to the laptop.
    in_dev_save py python "$@"
    ;;
  tf)
    [ $# -ge 2 ] || stop_msg "Example: bash dev.sh tf terraform/q1-3 apply -auto-approve"
    pick_engine; build_dev
    # Runs init, then your command, then prints the files written to out/. Each run starts
    # with no state. .tf files changed by "fmt" are copied back to the laptop.
    in_dev_save tf "$@"
    ;;
  run)
    pick_engine
    say "Building the production image..."
    build "$APP_IMAGE" Dockerfile -q --build-arg APP_VERSION=local >/dev/null
    "$ENGINE" rm -f "$APP_NAME" >/dev/null 2>&1 || true
    "$ENGINE" run -d --name "$APP_NAME" -p "$PORT:8080" "$APP_IMAGE" >/dev/null
    if wait_for_app; then
      say "Running: http://localhost:$PORT/health  /version  /items  /loans"
      say "Stop it with: bash dev.sh stop"
    else
      say "The app did not answer on port $PORT. Logs:"
      "$ENGINE" logs "$APP_NAME" || true
      exit 1
    fi
    ;;
  logs) pick_engine; "$ENGINE" logs "$APP_NAME" ;;
  stop) pick_engine; "$ENGINE" rm -f "$APP_NAME" >/dev/null 2>&1 || true; say "Stopped." ;;
  shell)
    pick_engine; build_dev
    $(tty_prefix) "$ENGINE" run --rm -it $TF_DNS "$DEV_IMAGE" bash
    ;;
  help|-h|--help)
    sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'
    ;;
  *)
    say "Unknown command: $cmd"; say "Run: bash dev.sh help"; exit 2 ;;
esac
