# Current handoff

Goal: two independent OpenShell containers, Codex directing OpenCode, with
two external providers: ChatGPT subscription-backed Codex and local Ollama.
Hermes is excluded; Blender is optional later.

Running: native Docker 29.9.1 on Ubuntu-24.04 WSL; OpenShell 0.1.12;
OpenCode 2.7.0 in opencode-v2; Ollama 0.40.26 with Qwen. Phone access uses
Meshnet -> Windows portproxy :4097 -> WSL localhost -> OpenShell SSH forward.
OpenShell is enabled with linger. OpenCode autostart was coupled to the
gateway and verified after a gateway restart, retaining sandbox identity.

Setup scripts/instructions are scripts/setup_workstation.py, setup/,
scripts/setup_meshnet_phone.ps1 and docs/setup.md. Inventory is reference.
The full installer and fresh-machine reboot have not been exercised.
Do not add more extensive setup testing; the owner prioritizes usage budget.

Current checkpoint: review/clean up and commit the setup documentation and
scripts. The proposed Codex setup command was canceled before execution; no
Codex image, provider or sandbox was created. Proceed step by step.

Codex image scaffolding is in codex/ (Dockerfile, build-context ignore and
README); it has not been built. The setup scripts' 12 tests pass.

Next, after the owner's next setup instruction: create the Codex provider
and independent sandbox using the vendor
credential-placeholder pattern. Host Codex 0.180.0 is signed in via ChatGPT.
Pinned vendor example is cached in .local/codex-vendor-example with source
metadata; its provider profile supports gateway-held access credentials.
Do not copy host login files into a workload. Avoid sharing/rotating the
current host refresh token; initial access-token import can be renewed later.
Connect Codex -> OpenCode only after the Codex sandbox runs.
