#!/usr/bin/env bash
set -euo pipefail
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  # Limit this invocation to Ubuntu's signed distribution sources.
  src=/etc/apt/sources.list.d/ubuntu.sources
  if [[ ! -s "$src" ]]; then src=/etc/apt/sources.list; fi
  test -s "$src"
  opts=(-o "Dir::Etc::sourcelist=$src" -o "Dir::Etc::sourceparts=-" -o Acquire::Retries=3)
  sudo apt-get "${opts[@]}" update
  sudo apt-get "${opts[@]}" install -y --no-install-recommends ffmpeg
fi
ffmpeg -version >/dev/null
ffprobe -version >/dev/null
