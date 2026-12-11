# CosmOS — Implementation Requirements

## Repository & Documentation

- [ ] Implement in https://github.com/SteffenBlake/CosmOS
- [ ] Use the SHA-1 Git object format for CosmOS and its wiki, matching the PennyOS submodule. Use SHA-256 for release artifact checksums.
- [ ] Include https://github.com/planet-community/pennyos as a pinned Git submodule.
- [ ] Include https://github.com/SteffenBlake/CosmOS.wiki.git as a Git submodule.
- [ ] Maintain device-specific patches within CosmOS.
- [ ] Keep README.md to a single paragraph describing the project's purpose, followed by a link to the wiki's Getting Started page.
- [ ] Maintain installation, usage, configuration documentation in the wiki.

## Device Compatibility

- [ ] Inspect each target Cosmo Communicator before installation and record its display-panel variant, keyboard layout, Android firmware, root access, recovery interface, and partition identities in local device artifacts.
- [ ] Validate the detected hardware against pinned upstream support and bundle the required device-specific patches.
- [ ] Validate recovery installer compatibility before writing an installation image; acquire radio firmware and Wi-Fi calibration locally during Linux startup before Wi-Fi initialization.

### Target Device Display and Touch Support

- [ ] Support the Novatek variant with the NT36672 panel driver and the matching touch-controller integration.
- [ ] Add the display and touch support missing from the pinned PennyOS base, which currently supports the Solomon SSD2092 combination. Reuse or adapt compatible upstream drivers where available; otherwise port the required functionality from the Cosmo vendor kernel sources.
- [ ] Maintain the required kernel configuration, device-tree entries, panel initialization and power sequences, touch-controller support, and any required firmware-loading changes as patches or sources within CosmOS.
- [ ] Include this hardware support and matching kernel modules in installation images and `cosmos upgrade` payloads.
- [ ] Validate on the target phone: readable output at the native 2160 × 1080 landscape resolution, correct orientation and brightness control, touch alignment across the screen, display off/on, and working display and touch after lid-triggered suspend/resume. Do not claim the variant is supported until these checks pass.

## OS Architecture

- [ ] Base the OS on PennyOS and Debian ARM64.
- [ ] Use Ansible for declarative, idempotent system provisioning.
- [ ] Let `make build COSMOS_USERNAME=name PASSWORD_FILE=/path/to/file` set image credentials. Prompt for account settings in `make install`, showing defaults and confirming custom passwords. Provide `make install DEFAULTS=1` to skip prompts and authorize writing the uniquely identified SD card; require explicit DEVICE/CARD when targets are ambiguous. Keep plaintext passwords out of logs, Make command arguments, Git, and the final image.
- [ ] Provide `make deploy` to transfer the current userspace repository and setup wizard to a running Linux phone over USB and apply provisioning, preserving home files, persistent preferences, and personal Neovim overrides.
- [ ] Use GNU Stow for symlink-based application configuration management.
- [ ] Use Cage as the Wayland compositor and Kitty as the terminal emulator.
- [ ] Boot directly into Cage → Kitty → Neovim.
- [ ] Launch Neovim in `~`.
- [ ] Configure login, optional automatic login, Wi-Fi, lid suspension, brightness, keyboard backlighting, and power management.
- [ ] Optimize boot time, memory consumption, CPU utilization, and battery life.

## GitOps

- [ ] Include a writable Git checkout of CosmOS in the installed OS.
- [ ] Manage application configurations through Stow packages within the repository.
- [ ] Support live configuration editing, testing, committing, and pushing from the device.
- [ ] Pin upstream OS revisions, package versions, and external binaries. Let Lazy manage Neovim plugin versions without repository pins.
- [ ] Store persistent user preferences in ~/.config/cosmos/config.yaml.
- [ ] Have Ansible reconcile installed packages, services, configurations, symlinks, and environment variables against user preferences on every apply. Disabling an optional module must not uninstall its packages or delete its personal data.
- [ ] Follow XDG conventions for configuration, data, cache, and state.
- [ ] Keep credentials and personal data separate from the OS repository.
- [ ] Use environment variables to control optional functionality and associated Neovim plugin installation/loading, following conventions in pixxel-nvim.

### Management CLI

Provide a `cosmos` CLI with:

- [ ] `cosmos version`: Display installed version.
- [ ] `cosmos shutdown`: Power off through systemd-logind without sudo or a password prompt for the active local configured user session. Provide Space S S for shutdown and Space S R for reboot in Neovim.
- [ ] `cosmos reboot`: Reboot through systemd-logind without sudo or a password prompt for the active local configured user session, including when the USB debug console is also logged in. Manage the permission through Polkit.
- [ ] `cosmos update`: Fetch and merge the latest release, reconcile submodules to their pinned revisions, and apply userspace provisioning. Do not install kernel or hardware-driver updates or flash partitions. `--check` only reports available updates without changing the checkout or installed system.
- [ ] `cosmos upgrade`: Install a matched kernel, device tree, initramfs, kernel modules, and out-of-tree radio drivers, and update the Linux boot image in `DEBIAN_KDE`. Update the existing root filesystem in place; never format or replace the `linux` partition.
- [ ] `cosmos config`: Launch the configuration wizard. Support `--section <name>` to open an individual configuration section directly.
- [ ] `cosmos apply`: Apply the current local repository's userspace configuration via Ansible. Kernel and hardware-driver installation is restricted to image creation and `cosmos upgrade`.
- [ ] `cosmos edit`: Open the OS repository in Neovim.

- [ ] Use standard Git merge semantics for updates. Preserve local modifications and commits. Stop before provisioning if merging fails or conflicts remain, and require users to resolve them.

- [ ] Both `cosmos update` and `cosmos upgrade` must preserve home directories, credentials, persistent preferences, application data, and all other user-owned files. Neither command may invoke the initial rootfs installation procedure.

## First-Boot Setup

- [ ] Default to account `cosmos` with home `/home/cosmos` and account/sudo password `cosmos`, expired using `chage --lastday 0`. Use Debian's standard console login and PAM to require changing the default password at first login, before launching the CosmOS session. Keep the root password separate. Allow custom image account settings; custom passwords are not expired automatically. Disable automatic login by default and expose an opt-in `auto_login` preference after the password change. Do not re-expire or reset passwords during on-device provisioning.

- [ ] Include a disposable Bash first-boot wrapper launched by the initial terminal session. Explain that Wi-Fi is required to download selected applications and plugins; open Wi-Fi setup first and keep reopening it until a Wi-Fi connection can reach the package server.
- [ ] Implement the setup wizard using .NET 11 and Terminal.Gui.
- [ ] Install the wizard as a self-contained ARM64 executable, launched via `cosmos config`
- [ ] Organize configuration sections into tabs.
- [ ] Provide Next, Back, Finish, and global Exit controls. Plain B/N/F/E keys activate these controls when focus is outside a text field; typing in fields must remain unaffected.
- [ ] Make each configuration section independently invocable and reusable.
- [ ] Include configuration sections for:
  - [ ] Username and optional password; leaving the password blank must not block setup completion.
  - [ ] Optional automatic login, disabled by default.
  - [ ] Hostname.
  - [ ] Timezone.
  - [ ] Keyboard layout.
  - [ ] Nerd Font selection.
  - [ ] Font size.
  - [ ] Colour scheme.
  - [ ] Network configuration.
  - [ ] Optional application modules.
  - [ ] Module-specific service configuration.
- [ ] Default all implemented optional application modules to selected.
- [ ] Include a configuration section for future SMS integration.
- [ ] Persist user selections for subsequent Ansible runs.
- [ ] Do not store passwords in `config.yaml`, the OS repository, or provisioning logs; apply them through the system account-management mechanism.
- [ ] The configuration TUI validates and saves preferences only. On Finish it returns success to its caller; cancellation returns failure. The first-boot Bash wrapper invokes `cosmos apply` only after the TUI saves successfully and Wi-Fi internet access is confirmed.
- [ ] After successful provisioning, the wrapper must complete cleanup: remove the installed first-boot wrapper and pending marker, and ensure future Ansible runs do not recreate the wrapper. Then launch the Neovim home session. Keep the reusable configuration TUI installed.
- [ ] Exiting or cancelling setup, or a failed provisioning run, must leave first-boot setup pending and available again on the next boot.
- [ ] Log first-boot phases, Wi-Fi failures, configuration completion/cancellation, provisioning results, and cleanup to the user state directory. Keep current and previous provisioning logs under `/var/log/cosmos`, showing changed tasks, failures, and the recap without verbose debug output. Never capture the Wi-Fi/configuration TUI screen or log passwords.
- [ ] Stage optional password changes only in a private, temporary user runtime file; pass them to account management over standard input and remove the staged file after use or wrapper exit.

## Nerd Font selection

- [ ] Lists available Nerd Fonts.
- [ ] Supports interactive font selection.
- [ ] Downloads and installs the selected Nerd Font. (via ansible during apply)
- [ ] Configures Kitty to use it (via ansible during apply)
- [ ] Persists font preferences.
- [ ] `cosmos config --section font` opens font selection directly.
- [ ] `cosmos config --section font --update` checks for a newer release of the selected Nerd Font and records the selected release version and download checksum in persistent preferences. It does not install the font; instruct the user to run `cosmos apply`, which installs that pinned release and configures Kitty.
- [ ] Default: Ubuntu

## Core Software

Install and configure through Ansible:

- [ ] GNU Stow.
- [ ] Neovim.
- [ ] Install the latest stable official ARM64 Neovim Debian package through Ansible, using the published release checksum; do not use Debian stable’s older Neovim package.
- [ ] lazy.nvim.
- [ ] Cage.
- [ ] Kitty.
- [ ] Zsh as the default shell.
- [ ] Oh My Zsh.
- [ ] zsh-autosuggestions.
- [ ] zsh-syntax-highlighting.
- [ ] Shell completions.
- [ ] Git.
- [ ] GitHub CLI.
- [ ] OpenSSH.
- [ ] Lazygit.
- [ ] Lazydocker.
- [ ] Docker.
- [ ] Codex CLI.
- [ ] Provide root [C]odex → [T]oggle. Show its terminal buffer in a right-side Neovim split, retain its buffer and running process while hidden, close the split and discard the buffer when the CLI exits, and start a new CLI session on the next toggle after exit.
- [ ] fzf.
- [ ] ripgrep.
- [ ] fd.
- [ ] NetworkManager and nmtui: discover nearby Wi-Fi networks, retain saved profiles and credentials, and automatically connect to available saved networks when disconnected.
- [ ] MPV.
- [ ] FFmpeg.
- [ ] Required multimedia and graphics dependencies.

## Neovim Configuration

- [ ] Reference https://github.com/SteffenBlake/pixxel-nvim for configuration structure, organization, naming, conventions, and environment-based feature toggles.
- [ ] Port applicable utility plugins, configurations, and hotkeys.
- [ ] Dont copy over programming oriented plugins/configs, this nvim setup is not for programming but for prose
- [ ] Tailor the configuration to CosmOS's functionality and handheld display.
- [ ] Use lazy.nvim to install, build, and load Neovim plugins in the user's data directory. Keep Lazy's generated lockfile in the user's state directory outside the repository; do not pin plugin versions in the OS repository. Ansible installs Neovim and system dependencies, not plugin repositories. Complete a headless Lazy install of missing plugins as the configured desktop user after on-device provisioning and before first-boot cleanup.
- [ ] Load optional personal Neovim overrides from `$XDG_CONFIG_HOME/cosmos/nvim.lua` (default `~/.config/cosmos/nvim.lua`), outside the repository. Every configuration section implements `setup(context)` to populate or mutate shared configuration and `run(context)` to consume it. Complete every managed setup and then personal setup before starting any run stage; personal run executes last. Build lualine options/sections and which-key options/mappings in context during setup. Only their run stages configure the plugins and register the accumulated mappings. Keep weather implementation and configuration entirely in personal overrides outside the repository; personal setup adds its lualine component.
- [ ] Configure Alpha.nvim as the branded OS home screen and application launcher.
- [ ] Provide [S]ystem actions: [U]pdate, Up[G]rade, [C]onfig, [A]pply, [V]ersion, [W]i-Fi (nmtui), and [S]ound (alsamixer). Keep `cosmos edit` out of the menu. Run these inside Neovim terminal buffers; retain command output until dismissed.
- [ ] Configure which-key.nvim with Space as leader and zero popup delay. Follow pixxel-nvim: shared group names in `which-key-config`, feature mappings registered by their owning modules using `which-key.add`, and bracketed mnemonic letters. Use native Neovim commands for document creation.
- [ ] Use lualine for live status information: local clock, current project, and a Git branch with its Nerd Font glyph when applicable.
- [ ] Right-align the current filename with a Nerd Font file glyph and cursor position formatted `L<current>/<total>|C<current>/<total>`. Count characters rather than UTF-8 bytes. Hide document information on the home screen.
- [ ] Use a consistent colorscheme-derived foreground and background in the status bar, `▕ ▏` dividers with matching gaps in the home-screen frame, and `nf-dev-solidity` at the far left. Do not add a fixed CosmOS text label to the status bar.
- [ ] Brand the splash as CosmOS, with the angular emblem, Nerd Font geometric framing and stripes, a large CosmOS wordmark, and asymmetric status panels. Derive colors from the active Neovim colorscheme. Show only “Press [Space] to begin” as the central action; Space acts only as the leader key and immediately opens which-key; it has no standalone launcher action. Adapt the layout to the window size.
- [ ] Provide battery, connectivity, notification, and OS version indicators.
- [ ] Provide nvim-scrollbar with cursor position and Git change markers, using colors from the active colorscheme; exclude the splash and application panels.
- [ ] Show Git additions, changes, and deletions with Gitsigns.
- [ ] Highlight yanked text briefly and share the system clipboard through wl-clipboard.
- [ ] Provide Space A T for a plain shell in a bottom split and Space A G for Lazygit; retain lualine and return to Neovim when they exit.
- [ ] Group spelling controls under Space P [P]rose: S toggles spellcheck, C corrects a word, N/P visit next/previous errors, and A adds a word to the personal dictionary. Enable English spellcheck for text, Markdown, mail, and commit messages.
- [ ] Provide Space P R to toggle vim-ditto repeated-word highlighting in the current buffer, using paragraph scope. Keep ignored words in user-owned Neovim data.
- [ ] Configure Telescope for fuzzy searching and navigation.
- [ ] Configure nvim-tree for directory browsing and changing CWD, following pixxel-nvim conventions.
- [ ] File navigation bindings: Space F H for history, F R for current-buffer text search, F S for file search within CWD, F T for the tree, and F B for open buffers. Do not bind F G.
- [ ] Configure Snacks.image for image rendering and previews.
- [ ] Integrate MPV for video and audio playback.
- [ ] Support distraction-free writing and reading.
- [ ] Conditionally install and load integrations based on environment variables managed by Ansible. This only applies to integrations that relate to Optional application modules that are toggled via cosmos config

## Project Management

- [ ] Support fuzzy searching and recently used project ordering.
- [ ] Open projects directly from Neovim.
- [ ] Provide Neovim hotkeys for returning home and switching projects; reserve Space P for [P]rose.

## Notifications

- [ ] Implement a lightweight headless D-Bus notification daemon conforming to the freedesktop Notifications specification.
- [ ] Route notifications to the active Neovim instance through RPC.
- [ ] Use nvim-notify for notification presentation.
- [ ] Provide searchable notification history through Telescope. [S]ystem > [N]otification History
- [ ] Integrate notification history and unread indicators into the nvim home screen.

## Optional Application Modules

Each module must have:

- [ ] A persistent configuration toggle.
- [ ] A corresponding environment variable.
- [ ] Ansible-managed installation and configuration.
- [ ] Conditional Neovim integration where applicable. Group enabled applications under Space → [A]pplications using lowercase mnemonic keys. Run external TUIs in the current Neovim window as terminal buffers, retaining lualine; return to the previous document or home on clean exit. Reader runs natively in Neovim.
- [ ] Alpha.nvim launcher integration.

- [ ] Disabling a module must retain its installed packages, credentials, preferences, and personal data. Ansible must stop and disable its managed background services and timers, set its feature environment variable to disabled, and remove its Alpha launcher and Neovim hotkeys. Do not install or load its optional Neovim integration while disabled. Re-enabling the module must reuse its retained data.

### Discord
- [ ] Discordo.
- [ ] Notification integration.
- [ ] nvim hotkey: [A]pplications > [D]iscord

### Email
- [ ] aerc.
- [ ] Neovim message composition.
- [ ] Notification integration.
- [ ] nvim hotkey: [A]pplications > [E]mail

### Ebooks
- [ ] reader.nvim.
- [ ] Configurable Calibre Content Server connection.
- [ ] Telescope-based OPDS catalog browsing and searching.
- [ ] Book metadata and cover previews.
- [ ] Download and open EPUBs directly in Neovim.
- [ ] Persistent local library and reading progress.
- [ ] nvim hotkey: [A]pplications > [R]eader

### Budgeting
- [ ] hledger.
- [ ] hledger-textual.
- [ ] ledger.nvim.
- [ ] SimpleFIN synchronization for BMO Canada chequing and credit card accounts.
- [ ] Scheduled transaction imports.
- [ ] Expense categorization.
- [ ] Monthly budgets.
- [ ] Savings goals.
- [ ] Spending and financial reports.
- [ ] nvim hotkey: [A]pplications > [B]udgeting


### Calculator
- [ ] Numbat.
- [ ] nvim hotkey: [A]pplications > [C]alculator

### SMS (Reserved)
- [ ] Reserve configuration and environment-variable toggles for future SMS integration.

## Installation Media

- [ ] Distribute one SD-card disk image named `CosmOS-<version>-arm64.img.xz`.
- [ ] The decompressed `.img` must contain a partition table and a FAT32 partition with the complete `cosmo-customos-installer` directory at its root. Writing the disk image to an SD card must create the partition, filesystem, directories, and installer files without manual formatting or copying.
- [ ] The card is installation media: after writing it and inserting it into the Cosmo, the user launches the CosmOS installer from the phone's existing recovery menu. Do not describe the card as directly booting Linux or as an ISO.
- [ ] Bundle two Linux payloads inside the installer directory: `cosmos-boot.img` and the ext4 `cosmos-rootfs.img`. The installer writes both into the phone's internal storage; the existing bootloader remains in place.
- [ ] Package the boot payload as an Android boot image with header v1, 2048-byte pages, a gzip-compressed ARM64 kernel with appended DTB, an initramfs, and no AVB footer. It must fit the 32 MiB Linux boot slot. Include matching kernel modules in the rootfs payload.
- [ ] Integrate the installer with Planet's `list_installers.sh` recovery interface. Resolve and validate target partitions before writing: install the boot payload into the selected normal Linux boot slot, labelled `DEBIAN_KDE` after installation, and the rootfs payload into the partition named `linux`.
- [ ] Require the multiboot partition layout before installation. If the required partitions are absent or too small, stop and report the prerequisite; do not silently repartition the phone.
- [ ] Bundle static ARM64 e2fsck and resize2fs in the recovery installer; check and expand the unmounted Linux filesystem to its existing partition size after payload verification and before booting.
- [ ] Verify payload checksums before writing and verify the written bytes afterward. Initial rootfs installation replaces the existing contents of `linux`; clearly identify that target before confirmation.
- [ ] Do not overwrite the stock Android boot partition, Android user data, bootloader partitions, NVRAM, or multiboot configuration during installation.
- [ ] Keep proprietary radio firmware and per-device Wi-Fi calibration out of Git and public release artifacts. During Linux startup, check for installed files before initializing the radio; when missing, mount Android's vendor and nvdata partitions read-only without journal replay, copy and validate the files locally, then unmount the source partitions before Wi-Fi setup. Recovery must not mount Android partitions for this purpose.
- [ ] Required radio firmware files are `ROMv4_be_patch_1_0_hdr.bin`, `ROMv4_be_patch_1_1_hdr.bin`, `WIFI_RAM_CODE_6759`, and `WMT_SOC.cfg`; install them under `/lib/firmware` and provide PennyOS's `/etc/firmware/WIFI_RAM_CODE_6759` compatibility link. Install the device's `WIFI` calibration file at `/opt/pennyos/conn/nvram/WIFI` with root-only access.
- [ ] Validate the release DTB against the target device's vendor DTBO and bootloader memory reservations before flashing. Read the necessary device data locally; do not publish private device dumps.
- [ ] FAT32 limits each file to less than 4 GiB. If the rootfs payload exceeds that limit, split it into ordered parts and have the installer stream them in order into the target partition without requiring a complete reassembled file on the SD card.

## GitHub Release Pipeline

- [ ] Implement GitHub Actions triggered by version tags.
- [ ] Derive the release version from the Git tag.
- [ ] Initialize pinned submodules.
- [ ] Use GNU Make as the shared build entry point for local builds and GitHub Actions.
- [ ] Build the ARM64 Linux boot and ext4 rootfs payloads and package them into the SD-card installation image defined above.
- [ ] During image creation, use Ansible only to install and configure the boot, hardware, network, terminal, and initial-setup environment. Install Codex, navigation tools, and enabled optional applications on the device through Ansible after Wi-Fi and initial configuration; use distribution packages, isolated package-manager environments, or pinned upstream releases/source installs as appropriate. Lazy manages Neovim plugins on the device.
- [ ] Include first-boot setup infrastructure and the Stow source needed by Kitty. After Wi-Fi and configuration, download the writable OS repository at the image’s recorded source commit and initialize its hardware-source submodule before provisioning.
- [ ] Embed the release version and source commit.
- [ ] Validate the installation image's partition table, FAT32 filesystem, installer directory, payload checksums, boot-image format and size, and matching kernel modules. Perform target-device DTBO and memory-reservation checks during installation.
- [ ] Generate `SHA256SUMS` for the compressed installation image and include payload checksums inside the installer directory.
- [ ] Attach `CosmOS-<version>-arm64.img.xz` and `SHA256SUMS` to the corresponding GitHub release.
