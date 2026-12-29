#!/usr/bin/env bash
set -euo pipefail
# activity モードは前回 full ビルドの raw_gbizinfo_basic を据え置いて参照するので、
# 公開中のバージョンが前提。ビルドは公開中の最新のバージョンから始まる
exec "$(dirname "$0")/../shared/scripts/build-fdl.sh" "$@"
