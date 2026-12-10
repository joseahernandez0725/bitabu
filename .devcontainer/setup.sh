#!/bin/sh
# Codespace / dev container: Relate with its official git extension, telemetry off, and BitaBu from this checkout.
# The same steps as "Try it in 2 minutes" and the CI; after it, `bitabu demo` works at the first try. The image is
# Ubuntu 24.04 like the CI, because git-to-graph 0.14 needs glibc 2.39 (Debian 12 has 2.36).
set -eu
command -v ssh-keygen >/dev/null 2>&1 || { sudo apt-get update -qq && sudo apt-get install -y -qq openssh-client; }
curl -sSfL https://relatedb.ai/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
relate telemetry off
relate extension install git-to-graph
python -m pip install --user -q -e .
echo
echo "BitaBu is ready. Try:"
echo "  bitabu demo && cd bitabu-demo && bitabu stale"
