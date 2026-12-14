#!/usr/bin/env bash
set -uo pipefail
bundle_directory=$1
if bash "$bundle_directory/deploy-on-device.sh" "$bundle_directory" 2>&1 \
    | python3 -u "$bundle_directory/log-output.py"; then
  status=0
else
  status=$?
fi
printf '%s\n' "$status" > /run/cosmos-deploy.status
exit "$status"
