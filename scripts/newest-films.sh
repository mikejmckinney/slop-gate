#!/usr/bin/env bash
# Prints whether the films of a film run are the newest ones asked for on the PR: true or false.
# With --take-off it also takes the labels that ask for them off the PR, if they are.
#
# A request is a label being put on. GitHub does not promise to start one report before the next, so the time of the
# request decides and not the order of the runs: when a label was put on again after the film run was made, newer films
# are coming or already there, and the label on the PR is for those.
# Needs GH_TOKEN, REPO (owner/name), PR_NUMBER, LABELS (separated by commas), FILMED (when the film run was made, as
# GitHub writes it; empty in a pull_request workflow, where the report is a job of the film run itself). Without one of the
# last two there is nothing to compare, and the answer is true.
set -euo pipefail

newest=true
if [ -z "$LABELS" ] || [ -z "$FILMED" ]; then
	echo "$newest"
	exit 0
fi
IFS=',' read -ra labels <<<"${LABELS// /}"
asks() {
	local label
	for label in "${labels[@]}"; do [ "$label" = "$1" ] && return 0; done
	return 1
}

asked="$(gh api --paginate "repos/$REPO/issues/$PR_NUMBER/events?per_page=100" \
	--jq '.[] | select(.event == "labeled") | .created_at + " " + .label.name')"
while read -r at name; do
	# Both are UTC in the same form, so the later one sorts last.
	if asks "$name" && [[ "$at" > "$FILMED" ]]; then newest=false; fi
done <<<"$asked"

if [ "$newest" = true ] && [ "${1:-}" = "--take-off" ]; then
	on="$(gh api "repos/$REPO/issues/$PR_NUMBER/labels?per_page=100" --jq '.[].name')"
	while read -r name; do
		if asks "$name"; then
			gh api --method DELETE "repos/$REPO/issues/$PR_NUMBER/labels/$name" --silent ||
				echo "::warning::Could not take the label $name off #$PR_NUMBER. Remove it by hand before asking again." >&2
		fi
	done <<<"$on"
fi
echo "$newest"
