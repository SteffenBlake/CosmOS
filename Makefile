SHELL := /bin/bash
VERSION ?= dev
COSMOS_USERNAME ?= cosmos
PASSWORD_FILE ?=
DEFAULTS ?= 0
export VERSION COSMOS_USERNAME PASSWORD_FILE DEFAULTS
.DEFAULT_GOAL := help
.DELETE_ON_ERROR:

# Make tracks source timestamps; Docker, Kbuild and dotnet handle their own internals.
KERNEL_INPUTS := $(wildcard hardware/*.* upstream/pennyos/kernel/*.config \
	upstream/pennyos/kernel/patches/*.patch upstream/pennyos/devicetree/*.patch) $(addprefix \
	upstream/pennyos/devicetree/,pennyos-power-key.dtsi pennyos-lid-keys.dtsi pennyos-kbd-backlight.dtsi \
	pennyos-leds.dtsi pennyos-consys.dtsi mt6771-mtk-lk-compat.dtsi) sources.lock.json tools/build/kernel \
	tools/build/kernel-config.mk tools/build/prepare-kernel.py tools/build/prepare-console.py
WIZARD_INPUTS := $(shell find src/Setup -path '*/bin' -prune -o -path '*/obj' -prune -o -print) global.json \
	tools/build/wizard
IMAGE := out/CosmOS-$(VERSION)-arm64.img
RELEASE_IMAGE := $(IMAGE).xz
KERNEL_OUTPUTS := out/kernel/Image.gz out/kernel/mt6771-planet-cosmocom.dtb out/kernel/release out/modules/.installed
PROVISION_INPUTS := $(shell find ansible bin stow/kitty system/services \
	upstream/pennyos/tools/rootfs/files -print) sources.lock.json tools/build/provision tools/build/stage-bootstrap-files
ROOTFS_OUTPUTS := out/cosmos-rootfs.img out/packages-arm64.lock

RADIO_INPUTS := $(wildcard hardware/radio/*.patch) tools/build/radio tools/build/prepare-radio.py \
	upstream/pennyos/kernel/connectivity/pennyos-conn.patch upstream/pennyos/tools/wmt/penny-wmtd.c
RADIO_OUTPUTS := $(addprefix out/radio/,pennyos_shim.ko btif.ko wmt_drv.ko wmt_chrdev_wifi.ko \
	wlan_drv_gen3.ko cosmos-wmtd release)
FILESYSTEM_TOOLS := out/filesystem-tools/e2fsck out/filesystem-tools/resize2fs

.PHONY: clean help all build builder kernel wizard radio filesystem-tools bootstrap provision \
	rootfs boot image validate check install deploy format-card burn-card burn-phone burn-linux device release FORCE
help:
	@echo 'make install       Select Android, Linux USB, or a desktop card reader; build and write its SD card.'
	@echo 'make install DEFAULTS=1  Use default account settings and erase the sole target without prompts.'
	@echo 'make build COSMOS_USERNAME=name PASSWORD_FILE=/path  Customize image credentials.'
	@echo 'sudo make clean    Remove generated build outputs for a clean rebuild.'
	@echo 'make deploy        Update the running Linux phone directly over USB.'
	@echo 'make build         Build the raw installation image; reuse current outputs.'
	@echo 'make release       Compress the image and generate release checksums.'
	@echo 'make kernel | wizard | bootstrap | rootfs | boot | image  Build individual stages.'
	@echo 'sudo make format-card DEVICE=/dev/…  Erase and format a card as FAT32.'
	@echo 'sudo make burn-card DEVICE=/dev/…    Write the built image to a card.'
	@echo 'make validate      Validate the installation image.'
	@echo 'make check         Check source and provisioning syntax.'
	@echo 'make device        Select the connected phone and acquire its boot data.'
all: build
build: image
install:
	@python3 tools/install-device.py install --version "$(VERSION)" \
		$(if $(filter 1,$(DEFAULTS)),--defaults) \
		$(if $(DEVICE),--device "$(DEVICE)") $(if $(CARD),--card "$(CARD)")
deploy: wizard
	@python3 tools/deploy.py $(if $(DEVICE),--device "$(DEVICE)") --version "$(VERSION)"
burn-phone:
	@python3 tools/install-device.py burn-android --device "$(DEVICE)" --card "$(CARD)" \
		--cid "$(CARD_CID)" --version "$(VERSION)"
burn-linux:
	@python3 tools/install-device.py burn-linux --device "$(DEVICE)" --card "$(CARD)" \
		--cid "$(CARD_CID)" --version "$(VERSION)"
format-card:
	@python3 tools/card.py format --device "$(DEVICE)"
burn-card:
	@python3 tools/card.py burn --device "$(DEVICE)" --version "$(VERSION)" --disk-sequence "$(DISK_SEQUENCE)"

builder: build/.cosmos-builder-ready
build/.cosmos-builder-ready: tools/build/Dockerfile
	@mkdir -p build
	docker build -t cosmos-build -f tools/build/Dockerfile .
	@touch $@

kernel: $(KERNEL_OUTPUTS)
$(KERNEL_OUTPUTS) &: $(KERNEL_INPUTS) build/.cosmos-builder-ready
	./tools/build/run kernel
	@touch $(KERNEL_OUTPUTS)

radio: $(RADIO_OUTPUTS)
$(RADIO_OUTPUTS) &: $(RADIO_INPUTS) $(KERNEL_OUTPUTS) build/.cosmos-builder-ready
	./tools/build/run radio
	@touch $(RADIO_OUTPUTS)

filesystem-tools: $(FILESYSTEM_TOOLS)
$(FILESYSTEM_TOOLS) &: tools/build/filesystem-tools sources.lock.json build/.cosmos-builder-ready
	./tools/build/run filesystem-tools
	@touch $(FILESYSTEM_TOOLS)

wizard: out/wizard/cosmos-setup
out/wizard/cosmos-setup: $(WIZARD_INPUTS)
	./tools/build/run wizard
	@touch $@

bootstrap: build/rootfs/.cosmos-bootstrap-complete
build/rootfs/.cosmos-bootstrap-complete: tools/build/bootstrap sources.lock.json build/.cosmos-builder-ready
	./tools/build/run bootstrap

# Repackage when the image version or source commit changes.
FORCE:
out/build-version: FORCE
	@mkdir -p out
	@build_identity=$$(printf '%s\n' '$(VERSION)' "$$(git rev-parse HEAD)"); \
		printf '%s\n' "$$build_identity" | cmp -s - $@ || printf '%s\n' "$$build_identity" > $@

provision: out/packages-arm64.lock
.artifacts/image-account.json: FORCE
	@python3 tools/configure-account.py

out/packages-arm64.lock: $(PROVISION_INPUTS) .artifacts/image-account.json \
	build/rootfs/.cosmos-bootstrap-complete build/.cosmos-builder-ready
	./tools/build/run provision

rootfs: out/cosmos-rootfs.img
out/cosmos-rootfs.img: $(RADIO_OUTPUTS) $(KERNEL_OUTPUTS) out/wizard/cosmos-setup out/build-version \
	out/packages-arm64.lock tools/build/rootfs tools/build/install-radio bin/cosmos-first-boot
	./tools/build/run rootfs

device:
ifeq ($(DEVICE_SOURCE),cached)
	@python3 tools/validate-device-cache.py
else
	@DEVICE="$(DEVICE)" python3 tools/acquire-device.py
endif

boot: out/cosmos-boot.img
out/cosmos-boot.img: $(KERNEL_OUTPUTS) out/packages-arm64.lock system/init tools/build/boot \
	upstream/pennyos/tools/check-lk-dtb.py upstream/pennyos/tools/kbuild/mkbootimg.py .artifacts/device/dtbo.img \
	.artifacts/device/live.dts .artifacts/device/identity.json
	./tools/build/run boot

image: device
	$(MAKE) $(IMAGE)

.artifacts/device/dtbo.img .artifacts/device/live.dts .artifacts/device/identity.json &:
	@DEVICE="$(DEVICE)" python3 tools/acquire-device.py
$(IMAGE): $(FILESYSTEM_TOOLS) $(ROOTFS_OUTPUTS) $(KERNEL_OUTPUTS) out/cosmos-boot.img \
	tools/build/image tools/build/validate.py system/init $(wildcard installer/*) \
	.artifacts/device/dtbo.img .artifacts/device/live.dts \
	.artifacts/device/identity.json out/build-version
	./tools/build/run image

release: image
	$(MAKE) $(RELEASE_IMAGE) out/SHA256SUMS

$(RELEASE_IMAGE) out/SHA256SUMS &: $(IMAGE)
	xz -T2 -k -f "$(IMAGE)"
	cd out && sha256sum "$(notdir $(RELEASE_IMAGE))" > SHA256SUMS

validate: image
	./tools/build/run validate
check: builder
	./tools/build/run check

# Device acquisitions and download caches stay in .artifacts.
clean:
	@if [ -d build/rootfs ] && [ "$$(id -u)" -ne 0 ]; then \
		echo 'The generated root filesystem contains root-owned files. Run sudo make clean.' >&2; \
		exit 1; \
	fi
	rm -rf build out src/Setup/bin src/Setup/obj
