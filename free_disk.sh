#!/usr/bin/env bash
# Extra disk cleanup on GitHub-hosted runners, beyond the workflow's own step: some task images
# (e.g. footing-settlement-verification) filled the disk on 2026-12-16. Started by pace_proxy.py
# so the fix lives on ci-tools and does not change the harness version. Leaves uv, Python and Docker alone.
df -h / | tail -1
sudo rm -rf /usr/local/.ghcup /usr/share/swift /usr/lib/jvm /opt/az /opt/microsoft /opt/google \
  /usr/local/share/powershell /usr/local/share/chromium /usr/local/lib/node_modules /opt/pipx \
  /opt/hostedtoolcache/go /opt/hostedtoolcache/Ruby /opt/hostedtoolcache/PyPy /opt/hostedtoolcache/node \
  /opt/hostedtoolcache/Java_* /usr/share/miniconda /usr/local/julia* /usr/share/az_* 2>/dev/null
sudo apt-get clean >/dev/null 2>&1
df -h / | tail -1
