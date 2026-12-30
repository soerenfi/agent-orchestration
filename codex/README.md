# Codex workload image

Ubuntu 24.04 with Codex CLI 0.180.0, matching the recorded host version.
Includes Git, curl, jq, Python, ripgrep and the Node.js/npm runtime.
Runs as the non-root `sandbox` user (UID/GID 10001), with home and working
directory `/sandbox`. The image contains no credentials or project files.

Build from the infrastructure repository root when ready:

```bash
docker build --tag agent-infrastructure/codex:0.180.0 ./codex
```

The build checks `codex --version`. This Dockerfile has not yet been built
or qualified with the installed OpenShell 0.1.12 gateway. The Codex package
version is fixed; the Ubuntu tag and apt packages are not immutable pins.

For OpenShell, use the built image as `--from` and pass `-- codex` as the
workload command. Policy and a ChatGPT subscription-backed provider still
need configuration outside this image. Follow the gateway-held credential
and sandbox-placeholder design in [the architecture](../docs/architecture/overview.md);
keep host login files outside the workload.

The packaging follows the Ubuntu/npm approach in NVIDIA's
[Codex app-server example](https://github.com/NVIDIA/OpenShell/tree/edf7e5aaf8d81f0b400054c14df0e8698cd29c5c/examples/codex-app-server).
This image defaults to the interactive CLI; it does not configure or expose
an app server.
