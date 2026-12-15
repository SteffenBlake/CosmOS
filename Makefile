SHELL := /bin/bash
VERSION ?= dev
COSMOS_USERNAME ?= cosmos
PASSWORD_FILE ?=
DEFAULTS ?= 0
export VERSION COSMOS_USERNAME PASSWORD_FILE DEFAULTS
.DEFAULT_GOAL := help
.DELETE_ON_ERROR:

WIZARD_INPUTS := $(shell find src/Setup -path '*/bin' -prune -o -path '*/obj' -prune -o -print) global.json \
	tools/build/wizard
IMAGE := out/CosmOS-$(VERSION)-arm64.img
RELEASE_IMAGE := $(IMAGE).xz
KERNEL_OUTPUTS := out/kernel/Image.gz out/kernel/mt6771-planet-cosmocom.dtb out/kernel/release \
	out/kernel/.config out/kernel/System.map out/modules/.installed
INITRAMFS_INPUTS := tools/build/initramfs system/init upstream/linux/usr/gen_init_cpio.c
PROVISION_INPUTS := ansible/image.yml ansible/vars/defaults.yml ansible/library/cosmos_sync_commands.py \
	$(shell find ansible/roles/base ansible/roles/hardware ansible/roles/preferences \
	ansible/roles/repository ansible/roles/session bin LICENSES stow/kitty system/services system/keyboard \
	system/udev packaging/apt -type f -o -type l) \
	tools/build/provision tools/build/stage-bootstrap-files
ROOTFS_OUTPUTS := out/cosmos-rootfs.img out/packages-arm64.lock

RADIO_INPUTS := tools/build/radio src/Radio/cosmos-wmtd.c
RADIO_OUTPUTS := out/radio/cosmos-wmtd out/radio/release
FILESYSTEM_TOOLS := out/filesystem-tools/e2fsck out/filesystem-tools/resize2fs

.PHONY: clean help all build builder kernel wizard radio filesystem-tools bootstrap provision \
	rootfs boot image validate check install deploy format-card burn-card burn-phone burn-linux compare release \
	packages packages-kernel packages-applications packages-setup repository builder-applications \
	release-base assemble-release compress-release FORCE
help:
	@echo 'make install       Select Android, Linux USB, or a desktop card reader; build and write its SD card.'
	@echo 'make install DEFAULTS=1  Use default account settings and erase the sole target without prompts.'
	@echo 'make build COSMOS_USERNAME=name PASSWORD_FILE=/path  Customize image credentials.'
	@echo 'sudo make clean    Remove generated build outputs for a clean rebuild.'
	@echo 'make deploy        Update the running Linux phone directly over USB.'
	@echo 'make build         Build the raw installation image; reuse current outputs.'
	@echo 'make release       Compress the image and generate release checksums.'
	@echo 'make packages      Build kernel, config TUI, and application Debian packages.'
	@echo 'make repository    Build and sign the APT repository under out/apt.'
	@echo 'make kernel | wizard | bootstrap | rootfs | boot | image  Build individual stages.'
	@echo 'sudo make format-card DEVICE=/dev/…  Erase and format a card as FAT32.'
	@echo 'sudo make burn-card DEVICE=/dev/…    Write the built image to a card.'
	@echo 'make validate      Validate the installation image.'
	@echo 'make check         Check source and provisioning syntax.'
	@echo 'make compare       Compare kernel hardware configuration with a connected rooted Android phone.'
all: build
build: image
install:
	@python3 tools/install-device.py install --version "$(VERSION)" \
		$(if $(filter 1,$(DEFAULTS)),--defaults) \
		$(if $(DEVICE),--device "$(DEVICE)") $(if $(CARD),--card "$(CARD)")
deploy: packages
	@python3 tools/deploy.py $(if $(DEVICE),--device "$(DEVICE)")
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
	docker build --platform "linux/$$(docker version --format '{{.Server.Arch}}')" \
		-t cosmos-build -f tools/build/Dockerfile .
	@touch $@

kernel: $(KERNEL_OUTPUTS)
$(KERNEL_OUTPUTS) &: FORCE tools/build/kernel out/build-version build/.cosmos-builder-ready
	./tools/build/run kernel

radio: $(RADIO_OUTPUTS)
$(RADIO_OUTPUTS) &: $(RADIO_INPUTS) $(KERNEL_OUTPUTS) build/.cosmos-builder-ready
	./tools/build/run radio

filesystem-tools: $(FILESYSTEM_TOOLS)
$(FILESYSTEM_TOOLS) &: tools/build/filesystem-tools sources.lock.json build/.cosmos-builder-ready
	./tools/build/run filesystem-tools
	@touch $(FILESYSTEM_TOOLS)

wizard: out/wizard/cosmos-setup
out/wizard/cosmos-setup: $(WIZARD_INPUTS)
	./tools/build/run wizard
	@touch $@

build/bootstrap-inputs: FORCE build/.cosmos-builder-ready
	@python3 tools/build-inputs.py $@ tools/build/bootstrap tools/build/Dockerfile \
		ansible/vars/bootstrap-packages.yml \
		--value "$$(python3 -c 'import json; print(json.load(open("sources.lock.json"))["debian_snapshot"])')"

bootstrap: build/bootstrap-rootfs/.cosmos-bootstrap-complete
build/bootstrap-rootfs/.cosmos-bootstrap-complete: build/bootstrap-inputs
	./tools/build/run bootstrap

# Record the source revision in the assembled image.
FORCE:
out/build-version: FORCE
	@mkdir -p out
	@build_identity=$$(printf '%s\n' '$(VERSION)' "$$(git rev-parse HEAD)"); \
		printf '%s\n' "$$build_identity" | cmp -s - $@ || printf '%s\n' "$$build_identity" > $@

out/package-version: FORCE
	@mkdir -p out
	@printf '%s\n' '$(VERSION)' | cmp -s - $@ || printf '%s\n' '$(VERSION)' > $@

provision: build/provisioned-rootfs/.cosmos-provision-complete out/base-packages-arm64.lock
.artifacts/image-account.json: FORCE
	@python3 tools/configure-account.py

build/provision-inputs: FORCE .artifacts/image-account.json
	@python3 tools/build-inputs.py $@ $(PROVISION_INPUTS) .artifacts/image-account.json

build/provisioned-rootfs/.cosmos-provision-complete out/base-packages-arm64.lock &: \
	build/provision-inputs build/bootstrap-rootfs/.cosmos-bootstrap-complete build/.cosmos-builder-ready
	@mkdir -p out
	./tools/build/run provision

packages: packages-kernel packages-applications packages-setup

packages-kernel: out/kernel-packages.list
out/kernel-packages.list: $(KERNEL_OUTPUTS) $(RADIO_OUTPUTS) out/package-version \
	tools/packages.py tools/package_files.py $(wildcard packaging/kernel/*) tools/build/packages-kernel $(INITRAMFS_INPUTS) \
	upstream/linux/LICENSES/preferred/GPL-2.0 LICENSE src/Radio/PROTOCOL.json \
	$(shell find upstream/mkbootimg -name "*.py") LICENSES/Apache-2.0 \
	bin/cosmos-wifi-init bin/cosmos-radio-firmware system/services/cosmos-wmt.service \
	system/services/cosmos-wifi.service
	./tools/build/run packages-kernel

ifeq ($(APPLICATION),)
APPLICATION_MANIFEST := out/application-packages.list
else
APPLICATION_MANIFEST := out/application-$(APPLICATION)-packages.list
endif
packages-applications: $(APPLICATION_MANIFEST)
builder-applications: build/.cosmos-applications-builder-ready
build/.cosmos-applications-builder-ready: tools/build/Dockerfile.applications
	@mkdir -p build
	docker build --platform "linux/$$(docker version --format '{{.Server.Arch}}')" \
		-t cosmos-build-applications -f tools/build/Dockerfile.applications .
	@touch $@

$(APPLICATION_MANIFEST): FORCE tools/application_packages.py tools/codex_release.py sources.lock.json \
	tools/packages.py tools/package_files.py \
	tools/build/packages-applications build/.cosmos-applications-builder-ready
	./tools/build/run packages-applications $(if $(APPLICATION),--application "$(APPLICATION)")

packages-setup: out/setup-packages.list
out/setup-packages.list: out/wizard/cosmos-setup out/package-version tools/packages.py tools/package_files.py \
	tools/build/packages-setup build/.cosmos-builder-ready
	./tools/build/run packages-setup

repository: packages
	python3 tools/apt-repository.py --packages out/kernel-packages.list --packages out/application-packages.list \
		--packages out/setup-packages.list \
		$(if $(SIGNING_HOME),--signing-home "$(SIGNING_HOME)")

rootfs: out/cosmos-rootfs.img
$(ROOTFS_OUTPUTS) &: out/kernel-packages.list out/setup-packages.list out/build-version \
	build/provisioned-rootfs/.cosmos-provision-complete tools/build/rootfs bin/cosmos-first-boot
	./tools/build/run rootfs

compare: kernel
	@DEVICE="$(DEVICE)" python3 tools/compare-device.py

boot: out/cosmos-boot.img
out/cosmos-boot.img: $(KERNEL_OUTPUTS) $(INITRAMFS_INPUTS) tools/build/boot \
	packaging/kernel/build-boot.py $(shell find upstream/mkbootimg -name "*.py")
	./tools/build/run boot

image: $(IMAGE)

$(IMAGE): $(FILESYSTEM_TOOLS) $(ROOTFS_OUTPUTS) $(KERNEL_OUTPUTS) out/cosmos-boot.img \
	tools/build/image tools/build/validate.py system/init $(wildcard installer/*) \
	out/build-version
	./tools/build/run image

# CI transfers the provisioned filesystem separately from compiled packages.
release-base: provision filesystem-tools
	./tools/build/run export-base

assemble-release: builder
	./tools/build/run import-base
	./tools/build/run rootfs
	./tools/build/run image
	$(MAKE) compress-release

release: image
	$(MAKE) $(RELEASE_IMAGE) out/SHA256SUMS

$(RELEASE_IMAGE) out/SHA256SUMS &: $(IMAGE)
	$(MAKE) compress-release

compress-release:
	xz -T2 -k -f "$(IMAGE)"
	cd out && sha256sum "$(notdir $(RELEASE_IMAGE))" > SHA256SUMS

validate: image
	./tools/build/run validate
check: builder
	./tools/build/run check

# Device acquisitions and download caches stay in .artifacts.
clean:
	@if [ "$$(id -u)" -ne 0 ] && \
		{ [ -d build/bootstrap-rootfs ] || [ -d build/provisioned-rootfs ] || [ -d build/rootfs ]; }; then \
		echo 'The generated root filesystem contains root-owned files. Run sudo make clean.' >&2; \
		exit 1; \
	fi
	rm -rf build out src/Setup/bin src/Setup/obj
