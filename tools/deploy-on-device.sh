#!/usr/bin/env bash
set -euo pipefail
bundle_directory=$1
status_file=/run/cosmos-deploy.status
trap 'status=$?; printf "%s\n" "$status" > "$status_file"' EXIT
export DEBIAN_FRONTEND=noninteractive

source /etc/cosmos/account.env
cosmos_repo="$COSMOS_HOME/CosmOS"
mkdir -p "$cosmos_repo" "$COSMOS_HOME/.config/cosmos" /usr/local/libexec
cp -a "$bundle_directory/repository/." "$cosmos_repo/"
install -m 755 "$bundle_directory/cosmos-setup" /usr/local/libexec/cosmos-setup
if [ -f "$bundle_directory/nvim-user.lua" ] && [ ! -e "$COSMOS_HOME/.config/cosmos/nvim.lua" ]; then
  install -m 600 "$bundle_directory/nvim-user.lua" "$COSMOS_HOME/.config/cosmos/nvim.lua"
fi
chown -R "$COSMOS_USER:$COSMOS_USER" "$cosmos_repo" "$COSMOS_HOME/.config"
rm -f /var/lib/cosmos/repository-pending

echo 'Applying CosmOS packages, plugins and configuration...'
preferences=${COSMOS_HOME}/.config/cosmos/config.yaml
arguments=(-i localhost, -c local "$cosmos_repo/ansible/provision.yml")
if [ -f "$preferences" ]; then
  arguments+=(-e "@$preferences")
fi
ansible-playbook "${arguments[@]}" 2>&1 \
  | python3 -u "$bundle_directory/repository/tools/log-output.py"
echo "Installing missing Neovim plugins through Lazy as $COSMOS_USER..."
runuser --login "$COSMOS_USER" --command "bash ${cosmos_repo}/tools/sync-neovim" 2>&1 \
  | python3 -u "$bundle_directory/repository/tools/log-output.py"
printf 'CosmOS %s\n' "${COSMOS_DEPLOY_VERSION:-dev}" > /etc/cosmos-release
chown -R "$COSMOS_USER:$COSMOS_USER" "$COSMOS_HOME/.config"
systemctl daemon-reload
systemctl restart getty@tty1.service
echo 'CosmOS deployment complete; the desktop session has restarted.'
