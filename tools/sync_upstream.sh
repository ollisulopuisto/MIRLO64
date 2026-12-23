#!/bin/bash
# sync_upstream.sh: this fork's branches up to date with upstream, with no build (a merge is "[skip ci]").
#
#   main           upstream's main merged in (a fast-forward while the fork's main has no work of its own)
#   patched-v0.1   main merged in (the default branch: scheduled workflows and new pull requests start from it)
#
# The chain stops at the first branch whose merge conflicts (nothing of it is touched; the branches after it wait for a
# person), and says so. A merge that changes the hardware's sources (rtl/, target/, platform/, projects/) says "FIT NEEDED":
# the recorded fits (projects/fits.json) and the bitstream of the branch are stale until a seed sweep.
#   PUSH=1   push what merged (the default: only report), REMOTE=origin, UPSTREAM=upstream (a remote of tortugaveloz/MIRLO64)
# Exit status: 0 all current or merged, 1 a conflict or a refused push, 2 not a clean start.
set -uo pipefail
REMOTE=${REMOTE:-origin}; UPSTREAM=${UPSTREAM:-upstream}; CHAIN=(main patched-v0.1)
git diff --quiet && git diff --cached --quiet || { echo "sync: the work tree is not clean"; exit 2; }
git fetch -q "$REMOTE" || exit 2
git fetch -q "$UPSTREAM" main || exit 2
prev_orig=$(git rev-parse --abbrev-ref HEAD)
report=(); status=0; pushes=(); merged_any=0; fit_needed=0
hw_files() { git diff --name-only "$REMOTE/$1" HEAD -- rtl target platform projects ':!projects/fits.json' | wc -l | tr -d ' '; }
fit_note() { [ "$1" = 0 ] || echo " -- FIT NEEDED ($1 hardware files changed)"; }
prev="$UPSTREAM/main"
for b in "${CHAIN[@]}"; do
    [ $status -ne 0 ] && { report+=("$b: waiting"); continue; }
    git checkout -q -B "$b" "$REMOTE/$b" || exit 2
    if git merge-base --is-ancestor "$prev" HEAD; then
        report+=("$b: current")
    elif git merge-base --is-ancestor HEAD "$prev"; then
        git merge -q --ff-only "$prev" || exit 2
        hw=$(hw_files "$b")
        report+=("$b: fast-forwarded to ${prev#*/}$(fit_note "$hw")"); pushes+=("$b:refs/heads/$b"); merged_any=1; [ "$hw" != 0 ] && fit_needed=1
    elif git merge --no-ff --no-edit -q -m "Merge ${prev#*/} into $b [skip ci]

Co-Authored-By: sync_upstream.sh <noreply@github.com>" "$prev" >/dev/null 2>&1; then
        hw=$(hw_files "$b")
        report+=("$b: merged ${prev#*/}$(fit_note "$hw")"); pushes+=("$b:refs/heads/$b"); merged_any=1; [ "$hw" != 0 ] && fit_needed=1
    else
        report+=("$b: CONFLICT merging ${prev#*/}: $(git diff --name-only --diff-filter=U | tr '\n' ' ')"); git merge --abort; status=1
    fi
    prev=$b
done
[ "${PUSH:-0}" = 1 ] && for p in "${pushes[@]:-}"; do [ -z "$p" ] || git push -q "$REMOTE" "$p" || { report+=("push of ${p%%:*} REFUSED"); status=1; }; done
git checkout -q "$prev_orig" 2>/dev/null || true
printf 'sync: %s\n' "${report[@]}"
[ -n "${GITHUB_OUTPUT:-}" ] && { echo "merged=$merged_any"; echo "fit_needed=$fit_needed"; } >> "$GITHUB_OUTPUT"
exit $status
