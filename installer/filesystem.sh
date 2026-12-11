# Sourced by install.sh under the bundled BusyBox shell.
prepare_filesystem_tools() {
  for tool in e2fsck resize2fs; do
    "$BB" awk -v name="$tool" '
      $2 == name { found=1 }
      END { exit !found }
    ' payloads.sha256 || fail "Unchecked filesystem tool: $tool"
    "$BB" cp "$INSTALLER_DIR/$tool" "/tmp/cosmos/$tool"
    "$BB" chmod 700 "/tmp/cosmos/$tool"
  done
  /tmp/cosmos/e2fsck -V > /tmp/cosmos-filesystem-tools.log 2>&1 ||
    fail 'Recovery cannot execute the bundled filesystem checker'
  resizer_status=0
  /tmp/cosmos/resize2fs >> /tmp/cosmos-filesystem-tools.log 2>&1 || resizer_status=$?
  [ "$resizer_status" -eq 1 ] || fail "Bundled filesystem resizer failed its usage check (status $resizer_status)"
}

expand_linux_filesystem() {
  phase='checking Linux filesystem'
  echo 'Checking installed Linux filesystem...'
  check_status=0
  /tmp/cosmos/e2fsck -f -p "$root" > /tmp/cosmos-filesystem.log 2>&1 || check_status=$?
  case "$check_status" in
    0|1) ;;
    *)
      "$BB" tail -n 10 /tmp/cosmos-filesystem.log >&2
      fail "Linux filesystem check failed (status $check_status)"
      ;;
  esac
  phase='expanding Linux filesystem'
  echo 'Expanding Linux filesystem to fill its existing partition...'
  if ! /tmp/cosmos/resize2fs "$root" >> /tmp/cosmos-filesystem.log 2>&1; then
    "$BB" tail -n 10 /tmp/cosmos-filesystem.log >&2
    fail 'Linux filesystem expansion failed'
  fi
  "$BB" sync
}
