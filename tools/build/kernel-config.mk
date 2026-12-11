# Run from the kernel source directory. Kbuild manages compilation dependencies.
.DEFAULT_GOAL := .config
FRAGMENTS := /work/upstream/pennyos/kernel/cosmocom.config /work/upstream/pennyos/kernel/slim.config \
	/work/upstream/pennyos/kernel/debug.config /work/upstream/pennyos/kernel/rootfs.config \
	/work/hardware/cosmos.config
.config: $(FRAGMENTS) /work/tools/build/kernel-config.mk
	$(MAKE) defconfig
	scripts/kconfig/merge_config.sh -m .config $(FRAGMENTS)
	$(MAKE) olddefconfig
