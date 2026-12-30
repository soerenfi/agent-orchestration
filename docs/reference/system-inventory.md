# System inventory reference

Observed on 2026-12-30. These values describe the working workstation; the
[setup guide](../setup.md) is the entry point for installation and operation.

| Component | Observation |
|---|---|
| Host | WSL 3.0.5.0, Ubuntu-24.04 distro, Ubuntu 24.04.5 userspace, x86_64 |
| Networking | WSL NAT; Windows localhost route to WSL, Meshnet interface on Windows |
| Docker | 29.9.1; native dockerd process, active docker.service, Ubuntu daemon, local Unix endpoint |
| OpenShell | Debian package 0.1.12-1; CLI/gateway 0.1.12; authenticated local mTLS endpoint on port 17670 |
| Gateway service | Enabled and running user service; linger enabled; packaged default configuration |
| Sandbox | opencode-v2; Ready; supervisor healthy; OpenCode and opencode-pty processes observed |
| OpenCode image | ghcr.io/anomalyco/opencode:2.7.0, digest pinned in setup/manifest.json |
| App startup | Main process writes embedded non-secret config, then execs opencode serve on port 4097 |
| Provider | ollama, type ollama-openai, no config keys; attached to sandbox |
| Ollama | Server API reports 0.40.26 on WSL localhost port 11434 |
| Model | qwen4:35b-a3b-q4_K_M; GGUF; Q4_K_M; manifest records exact reported digest and size |
| Local forwarding | Enabled opencode-openshell user service; live SSH loopback listener on 4097 |
| Forward registry | Saved PID record says dead despite active systemd-owned SSH listener; do not use that stale record alone |
| Windows route | Workstation Meshnet IPv4:4097 -> 127.0.0.1:4097 |
| Windows firewall | Enabled inbound TCP rule; local address is workstation Meshnet IPv4, port 4097; remote scope Any |
| Windows startup | OpenCode Meshnet Forwarding task; SYSTEM, highest privileges, boot trigger |
| OpenCode HTTP | Local web page 200; unauthenticated /api/info responds 401 |

## Startup and access

OpenShell's user service is enabled with linger. The OpenCode forwarding
service is wanted by and PartOf the gateway service. A gateway restart
returned the same sandbox identity, a new main process and HTTP 200.
The existing native restart policy is never; new setups request always.

The current Windows boot task refreshes the Meshnet portproxy route.
The setup script adds an explicit user-logon WSL task; that new task has
not been installed on this workstation. Unrelated services and the legacy
4096 route are outside this project's ownership.

## Model metadata

The configured model is ollama/qwen4:35b-a3b-q4_K_M at
http://host.openshell.internal:11434/v1. Ollama reports GGUF, Q4_K_M,
family qwen4exp and parameter_size 56.4B, which differs from the name.
The original model import/download source is not recorded. No model weights
were read or generation requested during inventory.

This reference does not certify sandbox isolation or a fresh-machine setup.
The separate Codex provider, sandbox and task channel are still planned.
