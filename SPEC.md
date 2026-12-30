# Agent orchestration target

The owner directs work through ChatGPT voice. Codex plans and coordinates
OpenCode, which uses locally hosted Qwen for implementation, builds and tests.
Use two independent OpenShell sandboxes and two providers outside them:

- Codex sandbox -> ChatGPT subscription-backed Codex provider.
- OpenCode sandbox -> local Ollama provider.
- Codex -> OpenCode through a narrow application task/results channel.

A separate Blender sandbox is optional later work. Hermes is out of scope.
Trusted host-side controls retain policy, credentials and management access.

Current task: keep a lean setup/run guide for the working OpenShell/OpenCode
system, then bring up the independent Codex sandbox with subscription access.
The owner prioritizes a minimal working setup and weekly usage budget. Do not
expand testing or retain obsolete experiment reports as active documentation.

Preserve the existing OpenCode sandbox and workspace. Keep this repository,
credentials and Docker/control sockets outside workloads. Do not disable host
protections, publish, push, or run unattended coding loops.
