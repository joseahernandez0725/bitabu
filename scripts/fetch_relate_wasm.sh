#!/usr/bin/env bash
# Fetch Relate's WebAssembly build for the Cypher page of Pages, pinned to one version and checked against the
# integrity npm publishes for it before anything is copied.
#   bash scripts/fetch_relate_wasm.sh <folder>
# The version and its sha512 come from: npm view @relate/relate-wasm@<version> dist.integrity
set -euo pipefail
VERSION="1.6.0"
INTEGRITY="sha512-pmGhfJ10eF9eFI8zBDYm80diFOCn3FDmzLXYEMHfz2UZnVrsVxN+gpl3kn9H7Fx7REV0dOSmkA3FkMR72BqyXQ=="
out="$1"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -sSfL -o "$tmp/pkg.tgz" "https://registry.npmjs.org/@relate/relate-wasm/-/relate-wasm-$VERSION.tgz"
got="sha512-$(openssl dgst -sha512 -binary "$tmp/pkg.tgz" | base64 | tr -d '\n')"
if [ "$got" != "$INTEGRITY" ]; then
  echo "relate-wasm $VERSION: integrity mismatch ($got)" >&2
  exit 1
fi
tar -xzf "$tmp/pkg.tgz" -C "$tmp"
mkdir -p "$out"
cp "$tmp/package/relate.js" "$tmp/package/relate_bg.wasm" "$tmp/package/package.json" "$out/"
cp -r "$tmp/package/snippets" "$out/"
echo "relate-wasm $VERSION (Apache-2.0, see package.json) in $out"
