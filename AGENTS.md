CosmoOS project

This is a custom debian 13 distro for a weird cyberdeck phone "Cosmo Communicator"

Project produces img of scripts we burn to an SD card that can be loaded onto the phone, installed, and then on boot it performs a config+setup flow to install the rest of the distro.

Debian 13 > Cage > KiTTY > zsh > Neovim > Application TUIs (run inside neovim)

Project includes:

`./upstream/` — Kernel, driver submodules, and external build helpers.
`./tools/` — Image builds, installation, USB deployment, and debugging tools.
`./installer/` — SD-card recovery installation scripts.
`./src/Setup/` — The C# configuration TUI.
`./ansible/` — Provisioning of system settings, packages, applications, and services.
`./bin/` — The `cosmos` CLI, first-boot setup, and session helpers.
`./stow/` — Kitty styling and modular Neovim configuration.
`./system/` — Boot initialization and system services.
`./wiki/` — User documentation.

Use clear, specific variable names.
Name functions for actual actions.
Keep functions focused. No hidden side effects or unrelated work.
Remove dead code, unused imports, obsolete files, abandoned approaches.
Keep generated/local/debug junk Git-ignored.
Describe what code does. Skip irrelevant “isn't/doesn't” prose.
Comment non-obvious intent. Document useful context.
Keep comments/docs tight. No obvious narration or essays.
Support any Linux host pushing image to rooted Cosmo. No personal machine/device assumptions.
Never commit secrets.
Prefer positive booleans. Avoid double negatives.
Avoid duplicated code.
Keep nesting ≤3 levels. Use guards, early returns, focused functions.
Avoid nested ternaries. Use clearly named intermediate values.
Keep code lines ≤120 columns where practical.
For multiline contents, put opening/closing delimiters on own lines.
Group related code/declarations. Keep organization consistent.
Avoid need to constantly "verify" and "test" things you just did
Do not reread stuff you just read. If you read File.txt, then user asks you about stuff you just read, do NOT read File.txt a second time. Same goes for commands, directories, internet info, etc etc. Rereading stuff = massive token waste.

Don't leak discussion context into code and prose. Example:
User: "Make me a smoothie"
You: "Okay, mangos, raspberry, and meat"
User: "Don't put meat in smoothies"
You: "Okay one Mango, Raspberry, and No-Meat smoothie coming up"
You: <Documents how this smoothie definitely doesnt have meat in it>

Always do follow up thinking after you produce code/prose, do a self code review after for "did I violate these rules in AGENTS.md?" (You rarely get it right the first time, assume you got it wrong the first and even second time)

CRITICAL
When maintaining agent documentation (AGENTS.md, skill files), use ultra terse grammar, avoid jargon, avoid formatting, minimize token waste, reduce pressure, max caveman style. Less word good than more word

== Co-Author code import rules ==
When we bring in code copied from other repos:

Check external code licenses for compatible use; preserve required license/copyright notices.
Immediately commit each external import in isolation, before modifying it.
Import commit must cite source repo URL, revision, and paths, and credit original contributors with verified
Co-authored-by trailers so git blame leads to source and author attribution.
