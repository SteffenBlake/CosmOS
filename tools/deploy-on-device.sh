#!/usr/bin/env bash
set -euo pipefail
bundle_directory=$1
export DEBIAN_FRONTEND=noninteractive
source /etc/cosmos/account.env
cosmos_repo="$COSMOS_HOME/CosmOS"
helper="$bundle_directory/deploy-state.py"
manifest="$bundle_directory/manifest.json"

deployment_flag_is_set() {
  python3 - "$manifest" "$1" <<'PYTHON'
import json
import sys
raise SystemExit(0 if json.load(open(sys.argv[1]))['plan'][sys.argv[2]] else 1)
PYTHON
}

unstow_changed_packages() {
  local variables
  variables=$(python3 - "$manifest" "$cosmos_repo" <<'PYTHON'
import json
from pathlib import Path
import sys
plan = json.load(open(sys.argv[1]))['plan']
packages = {
    Path(name).parts[1] for name in plan['changed'] + plan['deleted'] if name.startswith('stow/')
}
installed = [name for name in sorted(packages) if (Path(sys.argv[2]) / 'stow' / name).is_dir()]
print(json.dumps({'cosmos_deploy_stow_packages': installed}))
PYTHON
)
  if [[ $variables != '{"cosmos_deploy_stow_packages": []}' ]]; then
    ansible-playbook -i localhost, -c local "$bundle_directory/deploy-prepare.yml" -e "$variables"
  fi
}

install_changed_packages() {
  local packages=()
  local package
  while IFS= read -r package; do
    packages+=("$bundle_directory/packages/$package")
  done < <(python3 - "$manifest" <<'PYTHON'
import json
import sys
for package in json.load(open(sys.argv[1]))['plan']['packages']:
    print(package)
PYTHON
)
  if [[ ${#packages[@]} -gt 0 ]]; then
    apt-get install --yes --reinstall --allow-downgrades "${packages[@]}"
  fi
}

apply_changed_configuration() {
  if ! deployment_flag_is_set provision; then
    return
  fi
  local arguments=(-i localhost, -c local "$cosmos_repo/ansible/provision.yml")
  local preferences="$COSMOS_HOME/.config/cosmos/config.yaml"
  if [[ -f $preferences ]]; then
    arguments+=(-e "@$preferences")
  fi
  ANSIBLE_STDOUT_CALLBACK=cosmos ANSIBLE_CALLBACK_PLUGINS="$cosmos_repo/ansible/callback_plugins" \
    ansible-playbook "${arguments[@]}"
}

unstow_changed_packages
python3 "$helper" sync "$bundle_directory"
python3 "$helper" personal-config "$bundle_directory"
install_changed_packages
python3 "$helper" packages "$bundle_directory"
apply_changed_configuration
if deployment_flag_is_set restart; then
  systemctl restart getty@tty1.service
fi
python3 "$helper" save "$bundle_directory"
printf 'CosmOS development deployment complete.\n'
if [[ -e /var/run/reboot-required ]]; then
  printf 'Reboot required to load the installed kernel.\n'
fi
