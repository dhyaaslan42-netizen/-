#!/usr/bin/env bash
# Archive a project (without the 04_render cache) into 15_EXPORTS/_backups/<project>_<date>.tar.gz
# and copy its final exports to 15_EXPORTS/<project>/.
set -euo pipefail
cd "$(dirname "$0")/.."
P="${1:?usage: tools/backup_project.sh 01_PROJECTS/<project>}"; P="${P%/}"; N="$(basename "$P")"
mkdir -p 15_EXPORTS/_backups "15_EXPORTS/$N"
tar --exclude="$N/04_render" -czf "15_EXPORTS/_backups/${N}_$(date +%Y%m%d_%H%M).tar.gz" -C "$(dirname "$P")" "$N"
cp -n "$P"/05_exports/* "15_EXPORTS/$N/" 2>/dev/null || true
echo "backup: 15_EXPORTS/_backups/${N}_*.tar.gz ; exports copied to 15_EXPORTS/$N/"
