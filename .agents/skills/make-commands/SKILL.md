---
name: make-commands
description: Choose CosmOS Make commands and wait for running build jobs.
---
Run from repo root.
Compilers run on Docker host architecture; outputs target ARM64.

.agents/skills/make-commands/scripts/wait-build.py — Find checkout's top-level Make jobs; watch sequentially for 10 minutes total.
Print not found, finished (exit code unavailable), or pending (timeout). Exit 124 means timeout; repeat to keep waiting.
Use tool session waits while helper runs. Read build logs afterward.

make help — Show common commands.
make build / make all / make image — Build raw SD installer image.
make install — Select target, configure account, build, erase and write SD card.
make install DEFAULTS=1 — Use defaults; erase sole target without prompts.
make deploy — Sync changed development files and Debian packages over USB; apply changed Ansible inputs; restart changed session.
make release — Build image; write compressed image and SHA256SUMS under out/.
make compress-release — Compress existing image; write SHA256SUMS.
make release-base — Archive provisioned base and installer tools for CI.
make assemble-release — Assemble transferred base, kernel/boot, and TUI packages in a fresh checkout.
make packages — Build kernel, config TUI, application Debian packages.
make packages-kernel — Build kernel, boot support, and tracking packages.
make packages-applications — Package pinned sources and the official Codex runtime; APPLICATION=codex selects one.
make packages-setup — Package config TUI.
make repository — Build packages and signed APT site in out/apt; SIGNING_HOME=… selects key directory.
make builder — Build kernel/image Docker environment.
make builder-applications — Build host-native tools targeting ARM64.
make kernel — Build Linux kernel, device tree, modules.
make radio — Build radio firmware loader; depends on kernel outputs.
make filesystem-tools — Build recovery filesystem tools.
make wizard — Build ARM64 config TUI.
make bootstrap — Create Debian root filesystem.
make provision — Provision image bootstrap software.
make rootfs — Package root filesystem image.
make compare — Compare built kernel device tree with connected rooted Android; needs adb and dtc.
make boot — Build boot image.
make validate — Build and inspect installer image.
make check — Check source and provisioning syntax.
sudo make clean — Remove build outputs; keep download caches and acquired boot data. (Requires user to run)
sudo make format-card DEVICE=/dev/… — Erase and format desktop SD card. (Requires user to run)
sudo make burn-card DEVICE=/dev/… DISK_SEQUENCE=… — Write built image through desktop reader. (Requires user to run)
make burn-phone DEVICE=… CARD=… CARD_CID=… — Write built image through rooted Android.
make burn-linux DEVICE=… CARD=… CARD_CID=… — Write built image through Linux USB console.

VERSION=… selects release label; default dev.
COSMOS_USERNAME=… selects image account; default cosmos.
PASSWORD_FILE=… supplies image account password file.
DEVICE=… selects phone or desktop disk; CARD=… selects phone SD card.
