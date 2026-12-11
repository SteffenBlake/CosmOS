#!/system/bin/sh
INSTALLER_TITLE="Install CosmOS — ERASES the Linux partition"
INSTALLER_ASK_FOR_TARGET_BOOT=1
set -eu
INSTALLER_DIR=/sdcard/cosmo-customos-installer
OUTPUT=/tmp/output.txt
ERROR=/tmp/error.txt
exec > "$OUTPUT" 2> "$ERROR"
fail() {
  echo "STOP: $*" >&2
  exit 1
}
# Execute installer tools from recovery RAM because the SD mount uses noexec.
BB=/tmp/cosmos/busybox
if [ "${COSMOS_RECOVERY_SHELL:-}" != 1 ]; then
  mkdir -p /tmp/cosmos || fail 'Cannot create installer temporary directory'
  cp "$INSTALLER_DIR/busybox" "$BB" || fail 'Cannot copy installer tools into recovery temporary storage'
  chmod 700 "$BB" || fail 'Cannot set installer tool permissions'
  "$BB" true || fail 'Recovery cannot execute installer tools from temporary storage'
  export COSMOS_RECOVERY_SHELL=1
  exec "$BB" sh "$INSTALLER_DIR/install.sh" "$@"
fi
set -o pipefail
export LC_ALL=C
cd "$INSTALLER_DIR" || fail 'Installer directory is not readable'
phase=preflight
. "$INSTALLER_DIR/filesystem.sh"
report_failure() {
  status=$?
  if [ "$status" -ne 0 ]; then
    echo "STOP: Installation failed during $phase; do not boot an incomplete Linux installation." >&2
  fi
}
trap report_failure 0
has_applet() {
  for applet in $applets; do
    if [ "$applet" = "$1" ]; then
      return 0
    fi
  done
  return 1
}

require_installer_applets() {
  applets=$("$BB" --list) || fail 'Cannot list bundled installer tools'
  for required in awk blockdev cat chmod cp dd head mkdir readlink sha256sum stat sync tail; do
    has_applet "$required" || fail "Bundled installer tool is missing: $required"
  done
}

require_installer_applets
[ -x /sbin/parted_static ] || fail 'Recovery partition-label tool is unavailable'
case "${1:-}" in
  41|42) slot=$1 ;;
  *) fail 'Select an available normal Linux boot slot' ;;
esac
boot="/dev/block/mmcblk0p$slot"
root=/dev/block/by-name/linux
[ -b "$boot" ] || fail "Selected boot device is missing: $boot"
[ -b "$root" ] || fail "Linux partition alias is missing: $root"
root_device=$("$BB" readlink -f "$root") || fail 'Cannot resolve Linux partition'
[ "$root_device" = /dev/block/mmcblk0p43 ] || fail "Unexpected Linux partition: $root_device"
# Compare device numbers, since a mounted partition may use a different alias.
IFS= read -r root_dev < /sys/class/block/mmcblk0p43/dev
IFS= read -r boot_dev < /sys/class/block/mmcblk0p$slot/dev
while read -r mount_id parent_id device remainder; do
  case "$device" in
    "$root_dev"|"$boot_dev")
      fail 'A target partition is mounted; unmount it before installing'
      ;;
  esac
done < /proc/self/mountinfo
boot_partition_label=
uevent=/sys/class/block/mmcblk0p$slot/uevent
[ -r "$uevent" ] || fail "Cannot read partition identity: $uevent"
while IFS= read -r entry || [ -n "$entry" ]; do
  case "$entry" in
    PARTNAME=*)
      boot_partition_label=${entry#PARTNAME=}
      ;;
  esac
done < "$uevent"
case "$boot_partition_label" in
  EMPTY_NORMAL_BOOT_3|EMPTY_NORMAL_BOOT_4|DEBIAN_KDE) ;;
  *) fail 'Selected slot is not available for Linux' ;;
esac
if [ -b /dev/block/by-name/DEBIAN_KDE ]; then
  [ "$("$BB" readlink -f /dev/block/by-name/DEBIAN_KDE)" = "$boot" ] || fail 'Select the existing DEBIAN_KDE slot'
fi
[ "$(getprop ro.product.device)" = Cosmo_Communicator ] || fail 'Not a Cosmo Communicator'
[ -r "$INSTALLER_DIR/device.conf" ] || fail 'Installer device metadata is missing'
. "$INSTALLER_DIR/device.conf"
for value in "${ROOTFS_MIB:-}" "${BOOT_BYTES:-}"; do
  case "$value" in
    ''|*[!0-9]*)
      fail 'Invalid image size in installer metadata'
      ;;
  esac
  [ "$value" -gt 0 ] || fail 'Image size must be positive'
done
[ -n "${EXPECTED_BUILD:-}" ] && [ -n "${EXPECTED_DTBO:-}" ] &&
  [ -n "${ROOTFS_SHA256:-}" ] && [ -n "${BOOT_SHA256:-}" ] || fail 'Incomplete installer device metadata'
firmware=$(getprop ro.build.display.id)
[ "$firmware" = "$EXPECTED_BUILD" ] ||
  fail 'Android firmware differs from the device used to validate this build'
dtbo_sha256=$("$BB" sha256sum /dev/block/by-name/dtbo | "$BB" awk '{print $1}')
[ "$dtbo_sha256" = "$EXPECTED_DTBO" ] || fail 'Vendor device-tree overlay differs from the validated device'
"$BB" sha256sum -c payloads.sha256 > /tmp/cosmos-checksums.log 2>&1 || fail 'Payload checksum mismatch or missing file'
bytes=0
for part in rootfs.part.*; do
  [ -f "$part" ] || fail 'Root filesystem chunks are missing'
  "$BB" awk -v name="$part" '
    $2 == name { found=1 }
    END { exit !found }
  ' payloads.sha256 || fail "Unchecked root filesystem chunk: $part"
  bytes=$((bytes + $("$BB" stat -c %s "$part")))
done
[ "$bytes" -eq "$((ROOTFS_MIB * 1048576))" ] || fail 'Root filesystem chunks have an unexpected total size'
[ "$("$BB" stat -c %s cosmos-boot.img)" -eq "$BOOT_BYTES" ] || fail 'Boot image size differs from installer metadata'
[ "$("$BB" blockdev --getsize64 "$boot")" -ge "$BOOT_BYTES" ] || fail 'Boot slot is too small'
[ "$("$BB" blockdev --getsize64 "$root")" -ge "$((ROOTFS_MIB * 1048576))" ] || fail 'Linux partition is too small'
prepare_filesystem_tools
write_root_filesystem() {
  phase='writing Linux filesystem'
  echo 'Installing Linux filesystem...'
  "$BB" cat rootfs.part.* | "$BB" dd of="$root" bs=1048576 2>/tmp/cosmos-write.log \
    || fail 'Linux filesystem write failed'
  "$BB" sync
}

verify_root_filesystem() {
  phase='verifying Linux filesystem'
  rootfs_sha256=$("$BB" head -c "$bytes" "$root" | "$BB" sha256sum | "$BB" awk '{print $1}')
  [ "$rootfs_sha256" = "$ROOTFS_SHA256" ] || fail 'Root filesystem verification failed'
}

write_boot_image() {
  phase='writing Linux startup image'
  echo 'Installing Linux startup image...'
  "$BB" dd if=cosmos-boot.img of="$boot" bs=1048576 2>/tmp/cosmos-write.log || fail 'Linux startup image write failed'
  "$BB" sync
}

verify_boot_image() {
  phase='verifying Linux startup image'
  boot_sha256=$("$BB" head -c "$BOOT_BYTES" "$boot" | "$BB" sha256sum | "$BB" awk '{print $1}')
  [ "$boot_sha256" = "$BOOT_SHA256" ] || fail 'Boot image verification failed'
}

set_linux_boot_label() {
  phase='setting Linux boot label'
  /sbin/parted_static /dev/block/mmcblk0 name "$slot" DEBIAN_KDE \
    > /tmp/cosmos-partition-label.log 2>&1 ||
    fail 'Images written, but Linux boot-label update failed'
  "$BB" sync
}

write_root_filesystem
verify_root_filesystem
expand_linux_filesystem
write_boot_image
verify_boot_image
set_linux_boot_label
echo 'Installed and verified. Reboot and select DEBIAN_KDE.'
