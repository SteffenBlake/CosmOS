export ZSH=/usr/share/oh-my-zsh
zstyle ":omz:update" mode disabled
ZSH_THEME="robbyrussell"
plugins=(git docker sudo)
source "$ZSH/oh-my-zsh.sh"
source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
if [[ -r "$HOME/.config/cosmos/environment" ]]; then
  set -a
  source "$HOME/.config/cosmos/environment"
  set +a
fi
