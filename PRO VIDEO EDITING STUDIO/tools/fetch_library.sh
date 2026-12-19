#!/usr/bin/env bash
# Re-runnable library downloader. Reads tools/library_sources.tsv. Skips already-downloaded items
# (ledger), keeps only commercial-use licences, logs everything to 17_LICENSES_AND_SOURCES/SOURCES_LEDGER.csv.
cd "$(dirname "$0")/.."
grep -v '^#' tools/library_sources.tsv | while IFS=$'\t' read -r tool type q dest n mind maxd; do
  [ -z "$q" ] && continue
  have=$(ls "$dest" 2>/dev/null | grep -cE '^(WC|FS)_')
  echo "== [$tool] $q -> $dest (have $have)"
  if [ "$tool" = commons ]; then
    timeout 900 python3 tools/commons_fetch.py "$q" "$dest" -n "$n" --type "$type" --min-dur "$mind" --max-dur "$maxd" --max-mb 25
  else
    OV_TRIES=6 timeout 900 python3 tools/openverse_fetch.py audio "$q" "$dest" -n "$n" --min-dur "$mind" --max-dur "$maxd" --license cc0,by --source freesound --prefix FS_
  fi
  sleep "${FETCH_SLEEP:-20}"
done
echo "ALL DONE"
