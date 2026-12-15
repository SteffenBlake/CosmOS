# CosmOS — Project Todo

[x] Implemented, ready for user testing · [-] Partially implemented · [ ] Not implemented

## Repository & Documentation

- [x] Maintain CosmOS at https://github.com/SteffenBlake/CosmOS.
- [x] Use SHA-1 Git repositories for CosmOS and its wiki.
- [x] Pin original upstream build tools as Git submodules.
- [x] Include the wiki as a Git submodule.
- [x] Maintain device support in the linux-cosmo-communicator submodule.
- [x] Have the kernel repository own its driver submodules and build references.
- [x] Keep README.md to a purpose paragraph followed by the Getting Started link.
- [x] Document installation in the wiki.
- [x] Document usage in the wiki.
- [x] Document personal Neovim configuration in the wiki.

## Device Support

- [x] Support rooted Cosmo Communicators with the multiboot recovery layout.
- [x] Install through the phone’s recovery menu.
- [x] Acquire the phone’s radio firmware automatically before Wi-Fi setup.
- [x] Acquire the phone’s Wi-Fi calibration automatically before Wi-Fi setup.
- [x] Keep device-specific calibration private.
- [x] Keep proprietary firmware out of public releases.
- [x] Reuse maintained upstream drivers where available.
- [x] Keep OEM-derived device support in the driver submodules.
- [x] Package matching kernel modules with the kernel.
- [x] Support the Novatek display variant.
- [x] Support the matching Novatek touch controller.
- [x] Display readable output at 2160 × 1080 landscape resolution.
- [x] Use the correct display orientation.
- [x] Support display brightness control.
- [x] Align touch input across the screen.
- [x] Support turning the display off and on.
- [x] Restore the display after lid-triggered suspend/resume.
- [x] Restore touch input after lid-triggered suspend/resume.
- [x] Show the phone’s battery level.
- [x] Show the phone’s charging state.
- [x] Support lid-triggered suspension.
- [x] Support keyboard backlighting.
- [x] Configure power management.
- [x] Optimize boot time.
- [x] Optimize memory consumption.
- [x] Optimize CPU utilization.
- [x] Optimize battery life.

## OS & Configuration Management

- [x] Base the OS on Debian ARM64 with Cosmo Communicator hardware support.
- [x] Use Ansible for declarative system provisioning.
- [x] Keep repeated configuration applies fast and idempotent.
- [x] Manage application configurations through GNU Stow.
- [x] Use Cage as the Wayland compositor.
- [x] Use Kitty as the terminal emulator.
- [x] Open the CosmOS session after login.
- [x] Open first-boot setup while setup is pending.
- [x] Open Neovim after setup is complete.
- [x] Launch Neovim in the home directory.
- [x] Include a writable CosmOS Git checkout on the phone.
- [x] Support live configuration editing on the phone.
- [x] Apply local configuration changes through Ansible.
- [x] Support committing configuration changes from the phone.
- [x] Support pushing configuration changes from the phone.
- [x] Pin source revisions used to build released packages.
- [x] Update system packages through APT.
- [x] Provide Aptitude for interactive package management.
- [x] Let Lazy manage unpinned Neovim plugins.
- [x] Persist user preferences outside the repository.
- [x] Reconcile installed packages against enabled features.
- [x] Reconcile managed services against enabled features.
- [x] Reconcile application configurations against user preferences.
- [x] Reconcile configuration symlinks through Stow.
- [x] Reconcile feature environment variables against enabled features.
- [x] Follow XDG directory conventions.
- [x] Keep credentials outside the OS repository.
- [x] Keep personal data outside the OS repository.

### Management CLI

- [x] `cosmos version`: Show the installed version.
- [x] `cosmos shutdown`: Shut down without sudo or a password prompt for the active local user.
- [x] `cosmos reboot`: Reboot without sudo or a password prompt for the active local user, including with a USB debug session open.
- [x] `cosmos config`: Open the configuration TUI.
- [x] `cosmos config --section <name>`: Open the requested configuration section.
- [x] `cosmos apply`: Apply the local repository’s configuration through Ansible.
- [x] `cosmos edit`: Open the OS repository in Neovim.

## Hardware Diagnostics

- [x] Provide `cosmos test` for a quick interactive hardware and driver health check.
- [x] Report pass/fail for each diagnostic step.
- [x] Include touchscreen input tests.
- [x] Ask the user to touch a target at each screen corner.
- [x] Ask the user to touch a target at the screen center.
- [x] Report expected and observed touch coordinates for each target.
- [x] Include screen brightness control tests.
- [x] Include keyboard backlight control tests.
- [x] Include checks for the other supported hardware and drivers.
- [x] Ask for user input where a diagnostic needs physical interaction or observation.
- [x] Continue through remaining diagnostic steps after a failure.
- [x] Let the user press a displayed keyboard shortcut to skip a diagnostic step.
- [x] Mark user-skipped diagnostic steps as failed.
- [x] Show a final diagnostic summary.
- [x] Save timestamped diagnostic reports under `/tmp/cosmos-test/`.
- [x] Print the saved report location when diagnostics finish.
- [x] Include per-step results in a machine-readable report for LLM investigation.
- [x] Include relevant driver state and error details in the report to help identify failures.

## Development Commands

- [x] Build an image with a custom username.
- [x] Build an image with a custom password supplied through a private file.
- [x] Prompt for account settings in `make install`.
- [x] Show defaults in installer prompts.
- [x] Ask for custom passwords twice.
- [x] Support unattended installation with `make install DEFAULTS=1`.
- [x] Require an explicit target when unattended installation targets are ambiguous.
- [x] Keep plaintext passwords out of command arguments.
- [x] Keep plaintext passwords out of logs.
- [x] Keep plaintext passwords out of Git.
- [x] Keep plaintext passwords out of the built image.
- [x] Use `make deploy` for development updates over USB.
- [x] Deploy changed managed files.
- [x] Propagate managed-file deletions during deployment.
- [x] Install changed local Debian packages through APT during deployment.
- [x] Run Ansible when deployed provisioning inputs change.
- [x] Preserve home files during deployment.
- [x] Preserve preferences during deployment.
- [x] Preserve personal Neovim overrides during deployment.
- [x] Restart sessions affected by deployment.
- [x] Leave rebooting for kernel changes to the user.
- [x] Provide optional `make compare` for phone-specific bootloader compatibility information.

## Login & First-Boot Setup

- [x] Default the username to `cosmos`.
- [x] Default the account/sudo password to `cosmos`.
- [x] Require changing the default password at first login.
- [x] Keep the root password separate.
- [x] Allow custom image credentials.
- [x] Leave custom image passwords unexpired.
- [x] Disable automatic login by default.
- [x] Offer automatic login after the initial password change.
- [x] Preserve existing passwords during later configuration applies.
- [x] Explain why first-boot setup needs Wi-Fi.
- [x] Open Wi-Fi setup before the configuration TUI.
- [x] Reopen Wi-Fi setup until internet access is available.
- [x] Discover nearby Wi-Fi networks.
- [x] Remember saved Wi-Fi networks.
- [x] Reconnect automatically to available saved Wi-Fi networks.
- [x] Run the configuration TUI inside the styled terminal environment.
- [x] Apply configuration after the TUI saves and closes.
- [x] Keep setup pending when configuration is cancelled.
- [x] Keep setup pending when provisioning fails.
- [x] Leave failed setup in a normal shell with a retry command.
- [x] Remove the disposable setup launcher after successful provisioning.
- [x] Remove the pending setup state after successful provisioning.
- [x] Keep later configuration applies from recreating completed setup.
- [x] Open Neovim after setup cleanup.
- [x] Keep the reusable configuration TUI installed.
- [x] Log first-boot progress and failures.
- [x] Retain current and previous provisioning logs.
- [x] Include timestamps in logs.
- [x] Show concise, styled provisioning output.
- [x] Keep TUI screen contents out of logs.
- [x] Keep passwords out of logs and saved preferences.
- [x] Remove temporary password data after use or wrapper exit.

## Configuration TUI

- [x] Implement the TUI with .NET 11 and Terminal.Gui.
- [x] Ship a self-contained ARM64 executable.
- [x] Organize configuration sections into tabs.
- [x] Provide Next.
- [x] Provide Back.
- [x] Provide Save and Apply.
- [x] Provide Cancel.
- [x] Support B/N/S/C shortcuts outside text inputs.
- [x] Preserve normal typing inside text inputs.
- [x] Open dropdowns with Enter or Space.
- [x] Navigate dropdowns with arrow keys.
- [x] Select dropdown entries with Enter.
- [x] Cancel dropdown selection with Escape.
- [x] Move between inputs in top-to-bottom order with Tab/Shift-Tab.
- [x] Move between inputs in top-to-bottom order with Up/Down.
- [x] Provide username configuration.
- [x] Provide an optional password field.
- [x] Ask for password confirmation.
- [x] Provide automatic-login configuration.
- [x] Provide hostname configuration.
- [x] Populate the timezone dropdown from installed OS timezones.
- [x] Provide keyboard-layout selection.
- [x] Initialize keyboard-layout selection from the system’s current layout.
- [x] Default the installed image to the Japanese Cosmo keyboard layout.
- [x] Provide font-size configuration.
- [x] Provide colour-scheme configuration.
- [x] Provide network configuration within the TUI.
- [x] Provide optional-application toggles.
- [x] Select implemented optional applications by default.
- [x] Provide module-specific service configuration.
- [x] Reserve configuration for future SMS integration.
- [x] Persist selections for subsequent configuration applies.
- [x] Save and close before the wrapper starts applying configuration.
- [x] Leave the system unchanged when configuration is cancelled.

## Fonts

- [x] List available Nerd Fonts.
- [x] Provide interactive font selection.
- [x] Download the selected Nerd Font during apply.
- [x] Install the selected Nerd Font during apply.
- [x] Configure Kitty for the selected font.
- [x] Persist the selected font.
- [x] Render Japanese through a monospace CJK fallback.
- [x] Retain fixed-width Nerd Font symbols alongside Japanese text.
- [x] Open font selection with `cosmos config --section font`.
- [x] Offer a font update through `cosmos config --section font --update`.
- [x] Apply the selected font update through `cosmos apply`.
- [x] Default to Ubuntu Mono.

## Core Software

- [x] GNU Stow.
- [x] Neovim.
- [x] lazy.nvim.
- [x] Cage.
- [x] Kitty.
- [x] Zsh as the default shell.
- [x] Oh My Zsh.
- [x] zsh-autosuggestions.
- [x] zsh-syntax-highlighting.
- [x] Shell completions.
- [x] Git.
- [x] GitHub CLI.
- [x] OpenSSH.
- [x] Lazygit.
- [x] Lazydocker.
- [x] Docker.
- [x] Codex CLI.
- [x] fzf.
- [x] ripgrep.
- [x] fd.
- [x] NetworkManager.
- [x] nmtui.
- [x] MPV.
- [x] FFmpeg.
- [x] Multimedia dependencies.
- [x] Graphics dependencies for the session.

## Neovim Configuration

- [x] Follow pixxel-nvim’s modular configuration structure.
- [x] Follow pixxel-nvim’s naming conventions.
- [x] Follow pixxel-nvim’s feature-toggle conventions.
- [x] Port applicable utility plugins.
- [x] Port applicable utility hotkeys.
- [x] Focus the configuration on prose rather than programming.
- [x] Adapt the layout to the handheld display.
- [x] Have Lazy install missing plugins when Neovim starts.
- [x] Have Lazy build plugins needing compilation.
- [x] Keep plugin installations outside the OS repository.
- [x] Keep Lazy’s generated lockfile outside the OS repository.
- [x] Load personal overrides from `~/.config/cosmos/nvim.lua`, respecting XDG_CONFIG_HOME.
- [x] Give configuration sections a shared-context setup stage.
- [x] Give configuration sections a context-consuming run stage.
- [x] Finish all managed setup before personal setup.
- [x] Finish all setup before any run stage.
- [x] Execute personal run last.
- [x] Allow other modules to contribute lualine configuration during setup.
- [x] Allow other modules to contribute which-key configuration during setup.
- [x] Keep weather implementation in personal overrides.
- [x] Configure Alpha.nvim as the branded home screen.
- [x] Open which-key immediately with Space as leader.
- [x] Let feature modules contribute their own mappings.
- [x] Use bracketed mnemonic labels.
- [x] Use native Neovim commands for document creation.

### System Menu

- [x] [P]ackages: Aptitude.
- [x] [C]onfig.
- [x] [A]pply config.
- [x] [V]ersion.
- [x] [W]i-Fi: nmtui.
- [x] Audio [M]ixer: alsamixer.
- [x] [S]hutdown.
- [x] [R]eboot.
- [x] Toggle OpenVPN through System → [O]penVPN.
- [x] Run System commands inside Neovim terminal buffers.
- [x] Retain System command output until dismissed.

### Codex

- [x] Provide root [C]odex → [T]oggle.
- [x] Open Codex in a right-side split.
- [x] Retain its buffer while hidden.
- [x] Keep its process running while hidden.
- [x] Close its panel when the CLI exits.
- [x] Discard its buffer when the CLI exits.
- [x] Start a new session when toggled after exit.

### Status Bar & Home Screen

- [x] Show the local clock.
- [x] Show the current project.
- [x] Show the current Git branch with its Nerd Font icon.
- [x] Right-align the filename with its Nerd Font icon.
- [x] Right-align cursor position as `L<current>/<total>|C<current>/<total>`.
- [x] Count cursor characters rather than UTF-8 bytes.
- [x] Hide document information on the home screen.
- [x] Derive status-bar colors from the active colorscheme.
- [x] Use `▕ ▏` dividers with matching frame gaps.
- [x] Place the Solidity icon at the far left.
- [x] Show a battery level icon beside the clock.
- [x] Reflect charging state in the battery icon.
- [x] Show a Wi-Fi connectivity icon beside the battery.
- [x] Show VPN connection state beside Wi-Fi.
- [x] Brand the splash as CosmOS.
- [x] Include the angular emblem.
- [x] Include geometric framing.
- [x] Include decorative stripes.
- [x] Include the large CosmOS wordmark.
- [x] Include asymmetric status panels.
- [x] Derive splash colors from the active colorscheme.
- [x] Use “Press [Space] to begin” as the sole central action.
- [x] Adapt the splash to the window size.
- [x] Animate the READY indicator.
- [x] Animate the OPS MODE ONLINE square.
- [x] Animate SYS-CTRL progress indicators.
- [x] Vary the startup readout’s OK indicators independently.
- [x] Show the OS version.
- [x] Show notification state.

### Navigation & Prose

- [x] Show cursor position through nvim-scrollbar.
- [x] Show Git changes through nvim-scrollbar.
- [x] Use colorscheme-derived scrollbar styling.
- [x] Exclude the splash from the scrollbar.
- [x] Exclude application panels from the scrollbar.
- [x] Show Git changes with Gitsigns.
- [x] Highlight copied text briefly.
- [x] Share the system clipboard through wl-clipboard.
- [x] Space A T: Open a plain shell in a bottom split.
- [x] Space A G: Open Lazygit.
- [x] Retain the status bar in application terminals.
- [x] Return to the previous document or home after a clean application exit.
- [x] Group prose controls under Space P.
- [x] Space P S: Toggle spellcheck.
- [x] Space P C: Correct a word.
- [x] Space P N: Next spelling error.
- [x] Space P P: Previous spelling error.
- [x] Space P A: Add a word to the personal dictionary.
- [x] Enable English spelling for text files.
- [x] Enable English spelling for Markdown.
- [x] Enable English spelling for mail.
- [x] Enable English spelling for commit messages.
- [x] Space P R: Toggle repeated-word highlighting.
- [x] Use paragraph scope for repeated-word highlighting.
- [x] Keep ignored words in user-owned data.
- [x] Configure Telescope for fuzzy navigation.
- [x] Configure nvim-tree for directory browsing.
- [x] Allow changing the working directory through nvim-tree.
- [x] Space F H: File history.
- [x] Space F R: Search the current buffer.
- [x] Space F S: Search files in the working directory.
- [x] Space F T: File tree.
- [x] Space F B: Open buffers.
- [x] Render images through Snacks.image.
- [x] Preview images through Snacks.image.
- [x] Play video through MPV.
- [x] Play audio through MPV.
- [x] Provide distraction-free writing.
- [x] Provide distraction-free reading.

## Projects

- [x] Fuzzy-search projects.
- [x] Order projects by recent use.
- [x] Open projects directly from Neovim.
- [x] Provide a hotkey for returning home.
- [x] Provide a hotkey for switching projects.
- [x] Reserve Space P for prose.

## Notifications

- [x] Provide a lightweight headless desktop notification daemon.
- [x] Deliver notifications to the active Neovim instance.
- [x] Present notifications through nvim-notify.
- [x] Search notification history through Telescope.
- [x] Open notification history from the System menu.
- [x] Show notification history on the home screen.
- [x] Show unread notification indicators on the home screen.

## Optional Applications

- [x] Provide persistent module toggles.
- [x] Expose module feature environment variables.
- [x] Install enabled applications through Ansible.
- [x] Configure enabled application services through Ansible.
- [x] Load optional Neovim integrations according to enabled modules.
- [x] List enabled applications under Space → [A]pplications.
- [x] Run external application TUIs inside Neovim.
- [x] Run Reader natively in Neovim.
- [x] Preserve installed packages when a module is disabled.
- [x] Preserve credentials when a module is disabled.
- [x] Preserve preferences when a module is disabled.
- [x] Preserve personal data when a module is disabled.
- [x] Stop a module’s background services when it is disabled.
- [x] Disable a module’s background services when it is disabled.
- [x] Stop a module’s timers when it is disabled.
- [x] Disable a module’s timers when it is disabled.
- [x] Hide disabled modules from application bindings.
- [x] Skip disabled modules’ optional Neovim plugins.
- [x] Reuse retained data when a module is re-enabled.

### Discord

- [x] Install Discordo.
- [x] Integrate Discord notifications.
- [x] [A]pplications → [D]iscord.

### Email

- [x] Install aerc.
- [x] Compose email in Neovim.
- [x] Integrate email notifications.
- [x] [A]pplications → [E]mail.

### Ebooks

- [x] Integrate reader.nvim.
- [x] Configure a Calibre Content Server connection.
- [x] Browse OPDS catalogs through Telescope.
- [x] Search OPDS catalogs through Telescope.
- [x] Preview book metadata.
- [x] Preview book covers.
- [x] Download EPUBs in Neovim.
- [x] Open local EPUBs in Neovim.
- [x] Maintain a persistent local library.
- [x] Persist reading progress.
- [x] [A]pplications → [R]eader.

### Budgeting

- [x] Install hledger.
- [x] Install hledger-textual.
- [x] Integrate ledger.nvim.
- [x] Synchronize BMO Canada chequing accounts through SimpleFIN.
- [x] Synchronize BMO Canada credit cards through SimpleFIN.
- [x] Schedule transaction imports.
- [x] Support expense categorization.
- [x] Support monthly budgets.
- [x] Support savings goals.
- [x] Provide spending reports.
- [x] Provide financial reports.
- [x] [A]pplications → [B]udgeting.

### Calculator

- [x] Install Numbat.
- [x] [A]pplications → [C]alculator.

### SMS

- [x] Reserve a configuration toggle for future SMS integration.
- [x] Reserve a feature environment variable for future SMS integration.

## Installation Media

- [x] Build `CosmOS-<version>-arm64.img.xz` SD installation media.
- [x] Have writing the image produce a ready-to-use installation card.
- [x] Launch the installer through the existing recovery menu.
- [x] Install Linux into the designated internal Linux partitions.
- [x] Replace the existing Linux installation during a fresh install.
- [x] Preserve rooted Android during installation.
- [x] Preserve Android user data during installation.
- [x] Preserve the bootloader during installation.
- [x] Preserve device calibration during installation.
- [x] Preserve the multiboot layout during installation.
- [x] Report missing target partitions.
- [x] Report insufficient target-partition space.
- [x] Identify the target before installation confirmation.
- [x] Detect corrupted installation payloads.
- [x] Report failed writes.
- [x] Expand the installed filesystem to fill its Linux partition.
- [x] Support rootfs payloads larger than FAT32’s file-size limit.
- [x] Build images independently of a connected phone.
- [x] Build images independently of saved phone dumps.
- [x] Include the networking needed for first-boot setup.
- [x] Include the readable terminal environment needed for first-boot setup.
- [x] Include the configuration TUI needed for first-boot setup.
- [x] Defer Neovim installation until setup.
- [x] Defer Codex installation until setup.
- [x] Defer navigation-tool installation until setup.
- [x] Defer optional-application installation until setup.
- [x] Download the writable OS checkout during setup.
- [x] Use the image’s recorded source revision for the initial OS checkout.

## Packages & Releases

- [x] Share Make build commands between local builds and GitHub Actions.
- [x] Trigger release builds with version tags.
- [x] Allow manually triggering a release build for an existing tag.
- [x] Derive the release version from the Git tag.
- [x] Initialize pinned source submodules in the workflow.
- [x] Build and release the complete SD image through GitHub Actions.
- [x] Embed the release version in the image.
- [x] Embed the source commit in the image.
- [x] Generate SHA-256 release checksums.
- [x] Configure SD-image uploads to the GitHub release.
- [x] Configure checksum uploads to the GitHub release.
- [x] Build kernel Debian packages from the kernel submodule.
- [x] Build configuration TUI Debian packages.
- [x] Build Neovim Debian packages from its upstream submodule.
- [x] Package pinned official Codex ARM64 releases as Debian packages.
- [x] Build Discordo Debian packages from its upstream submodule.
- [x] Publish application packages through the CosmOS APT repository.
- [x] Publish kernel packages through the CosmOS APT repository.
- [x] Publish configuration TUI packages through the CosmOS APT repository.
- [x] Host the signed APT repository on GitHub Pages.
- [x] Include the CosmOS APT repository configuration in the image.
- [x] Include the public signing key in the image.
- [x] Keep the private signing key in GitHub secrets.
- [x] Install kernel updates through Debian packages.
- [x] Back up the existing Linux boot image before a kernel update.
- [x] Preserve installed versioned kernels until explicitly removed.

## Future Experiments

- [ ] Develop a custom fingerprint-reader driver that exposes swipes as Linux input events.
- [ ] Have the custom fingerprint-reader driver expose taps as Linux input events.
