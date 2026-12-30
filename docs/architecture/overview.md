# Architecture: Codex directs OpenCode

## Target setup

```mermaid
flowchart TB
    You["You / ChatGPT voice"]
    subgraph Providers["Providers outside the sandboxes"]
        ChatGPT["Codex provider<br/>ChatGPT subscription<br/>credentials held by OpenShell gateway"]
        Ollama["Ollama provider<br/>local Qwen runtime"]
    end
    subgraph OpenShell["OpenShell: independent isolated containers"]
        Codex["Codex sandbox<br/>planning and orchestration"]
        OpenCode["OpenCode sandbox<br/>implementation and heavy lifting"]
    end
    You -->|"direction"| Codex
    Codex -->|"model requests"| ChatGPT
    OpenCode -->|"model requests"| Ollama
    Codex -->|"tasks through an approved application channel"| OpenCode
    OpenCode -->|"results"| Codex
```

Codex and OpenCode have separate workspaces. They do not receive the Docker
socket or gateway management credentials. The task/results channel is still
to be connected. An optional third Blender sandbox is later work; Hermes is
out of scope.

## Verified current setup

- OpenShell 0.1.12 is running as an enabled WSL user service, with linger.
- OpenCode 2.7.0 runs in opencode-v2, using the external Ollama/Qwen provider.
- The Codex provider and second sandbox are the immediate next implementation.
- Phone access: Meshnet IPv4:4097 -> Windows localhost -> WSL localhost ->
  OpenShell SSH forwarding -> OpenCode.
- OpenCode autostart is coupled to the gateway. A gateway restart recovered
  the same sandbox identity and HTTP 200. Future sandbox creation uses
  restart policy always; the existing native field remains never.

Codex supports [ChatGPT subscription sign-in](https://developers.openai.com/codex/auth/).
Use the vendor's provider-backed credential-placeholder pattern, rather than
putting the host login files inside an untrusted workload.

See [setup instructions](../setup.md), [selected versions](../../setup/manifest.json)
and [inventory reference](../reference/system-inventory.md).
