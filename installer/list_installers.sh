#!/system/bin/sh
INSTALLER_DIR=/sdcard/cosmo-customos-installer
INSTALLER_FILE=/tmp/installers.txt
PARTITION_FILE=/tmp/part_name.txt
echo "CosmOS (replaces Linux),$INSTALLER_DIR/install.sh" >> "$INSTALLER_FILE"
: > "$PARTITION_FILE"
# Keep Planet's three-entry order; recovery associates these entries with slots.
# install.sh independently rejects recovery, Android and occupied non-Linux slots.
for partition_number in 38 41 42; do
  partition_label="Unavailable slot $partition_number"
  if [ -r /sys/class/block/mmcblk0p$partition_number/uevent ]; then
    while IFS= read -r entry || [ -n "$entry" ]; do
      case "$entry" in
        PARTNAME=*)
          partition_label=${entry#PARTNAME=}
          ;;
      esac
    done < /sys/class/block/mmcblk0p$partition_number/uevent
  fi
  echo "$partition_label" >> "$PARTITION_FILE"
done
