#!/usr/bin/env bash
# Re-runnable: downloads open-licensed (CC0 / CC BY) SFX from Freesound via Openverse into 04_SOUND_EFFECTS.
# Already-downloaded items are skipped (ledger check). Spaced out to respect the Openverse rate limit.
cd "$(dirname "$0")/.."
export OV_TRIES=${OV_TRIES:-8}
while IFS=$'\t' read -r q dest n maxd; do
  [ -z "$q" ] && continue
  echo "== $q"
  python3 tools/openverse_fetch.py audio "$q" "04_SOUND_EFFECTS/$dest" -n "$n" --max-dur "$maxd" --min-dur 0.2 \
     --license cc0,by --source freesound --prefix "FS_" || echo "   (skipped: $q)"
  sleep "${OV_SLEEP:-12}"
done < tools/sfx_queries.tsv
