# Launch the desktop after the standard console login has authenticated the user.
if [ -r /etc/cosmos/account.env ]; then
    . /etc/cosmos/account.env
    if [ "$(id -un)" = "$COSMOS_USER" ] && [ "$(tty 2>/dev/null)" = /dev/tty1 ]; then
        exec /usr/local/bin/cosmos-session
    fi
fi
