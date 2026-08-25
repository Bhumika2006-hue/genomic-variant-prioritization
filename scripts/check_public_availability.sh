#!/usr/bin/env bash
set -euo pipefail

frontend_url="${LOCUS_FRONTEND_URL:-https://genomic-variant-prioritization.vercel.app/}"
backend_url="${LOCUS_BACKEND_HEALTH_URL:-https://bhumika-tewari-282006-locus-variant-prioritizati-ae2eff5.hf.space/health}"

if [[ "${LOCUS_SIMULATE_AVAILABILITY_FAILURE:-false}" == "true" ]]; then
  echo "A safe availability-alert verification was requested."
  exit 1
fi

frontend_status="$(curl --silent --show-error --location --max-time 45 --output /dev/null --write-out '%{http_code}' "$frontend_url")"
health_body="$(curl --silent --show-error --location --max-time 90 "$backend_url")"

python3 - "$frontend_status" "$health_body" <<'PY'
import json
import sys

frontend_status, raw_health = sys.argv[1], sys.argv[2]
try:
    health = json.loads(raw_health)
except json.JSONDecodeError as exc:
    raise SystemExit(f"The backend health response was not valid JSON: {exc}")

if frontend_status != "200":
    raise SystemExit(f"The public workspace returned HTTP {frontend_status}.")
if health.get("status") != "ready":
    raise SystemExit(f"The protected service reported {health.get('status', 'an unknown status')}.")

print(json.dumps({"frontend": frontend_status, "backend": health["status"], "releaseMode": health.get("releaseMode")}, sort_keys=True))
PY
