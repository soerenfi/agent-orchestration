# syntax=docker/dockerfile:1

FROM ubuntu:24.04

# Match the existing host CLI. Update deliberately alongside the host client.
ARG CODEX_VERSION=0.180.0

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install --yes --no-install-recommends \
        ca-certificates \
        curl \
        git \
        jq \
        nodejs \
        npm \
        python3 \
        ripgrep \
    && rm -rf /var/lib/apt/lists/*

RUN npm install --global --no-audit --no-fund "@openai/codex@${CODEX_VERSION}" \
    && npm cache clean --force \
    && rm -rf /root/.npm \
    && codex --version

# OpenShell uses this non-root identity and the /sandbox workspace.
RUN groupadd --gid 10001 sandbox \
    && useradd --uid 10001 --gid sandbox --create-home \
        --home-dir /sandbox --shell /bin/bash sandbox \
    && chmod 0700 /sandbox \
    && install -d --owner=sandbox --group=sandbox --mode=0700 /sandbox/.codex

ENV HOME=/sandbox

USER sandbox:sandbox
WORKDIR /sandbox

# OpenShell launches the command passed after `--`; this also supports Docker.
CMD ["codex"]
