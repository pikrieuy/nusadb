#!/usr/bin/env bash
# Health check NusaDB. Exit 0 = sehat, 1 = bermasalah.
URL="${NUSADB_URL:-http://127.0.0.1:8133}"
OUT=$(curl -s -m 10 "$URL/health" 2>/dev/null)
if echo "$OUT" | grep -q '"status":"ok"'; then
  echo "$(date '+%Y-%m-%d %H:%M:%S') OK $OUT"
  exit 0
fi
echo "$(date '+%Y-%m-%d %H:%M:%S') FAIL ${OUT:-no-response}" >&2
exit 1
