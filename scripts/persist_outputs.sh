#!/usr/bin/env bash
# Publish the staged allowlist onto the latest main without merging database blobs.
set -euo pipefail
mode=${1:?probe or vod}
case "$mode" in
  probe) message="Update experimental stream health and progress" ;;
  vod) message="Refresh VOD discovery catalog" ;;
  *) exit 2 ;;
esac
git diff --cached --quiet && exit 0
base=$(git rev-parse HEAD)
generated=$(git write-tree)
mapfile -t files < <(git diff --cached --name-only --no-renames)
if [[ -n "${PUSH_TOKEN:-}" ]]; then
  auth=$(printf 'x-access-token:%s' "$PUSH_TOKEN" | base64 -w0)
  echo "::add-mask::$auth"
  export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.extraheader GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $auth"
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GIT_INDEX_FILE="$tmp/index"
for attempt in 1 2 3 4; do
  git fetch --no-tags origin main
  remote=$(git rev-parse FETCH_HEAD)
  git merge-base --is-ancestor "$base" "$remote" || { echo "Remote history diverged"; exit 1; }
  git read-tree "$remote"
  defer=false
  if ! git diff --quiet "$base" "$remote" -- global-test.m3u config scripts data/tv_observations.json vod-test.m3u; then
    defer=true
    echo "::warning::Publication inputs changed. Keep upstream playlists until the next fresh build."
  fi
  for path in "${files[@]}"; do
    if $defer; then
      case "$path" in
        global*.m3u|data/playlist_snapshot.json|data/channel_target_snapshot.json) continue ;;
      esac
    fi
    if ! git diff --quiet "$base" "$remote" -- "$path"; then
      git diff --quiet "$generated" "$remote" -- "$path" && continue
      echo "::error::Concurrent update of $path. Refusing to replace upstream data."
      exit 1
    fi
    git restore --source="$generated" --staged -- "$path"
  done
  tree=$(git write-tree)
  if [[ "$tree" == "$(git rev-parse "$remote^{tree}")" ]]; then exit 0; fi
  commit=$(git commit-tree "$tree" -p "$remote" -m "$message")
  if git push origin "$commit:refs/heads/main"; then exit 0; fi
  sleep $((attempt*2))
done
exit 1
