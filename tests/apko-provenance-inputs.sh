#!/usr/bin/env bash
# Offline regression test for apko-publish/provenance_inputs.py:
# it must hash the configured APKINDEX URLs and convert apko's base64
# sha256 data checksums into in-toto hex digests.
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
script="$repo_root/apko-publish/provenance_inputs.py"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

base="$tmp/repo"
mkdir -p "$base/main/x86_64" "$base/bootstrap/stage3/x86_64" "$tmp/config"
printf 'main index\n' > "$base/main/x86_64/APKINDEX.tar.gz"
printf 'bootstrap index\n' > "$base/bootstrap/stage3/x86_64/APKINDEX.tar.gz"
printf 'contents: {}\n' > "$tmp/config/hello.yaml"

cat > "$tmp/lock.json" <<'JSON'
{
  "contents": {
    "packages": [
      {
        "name": "busybox",
        "version": "1.0-r0",
        "url": "https://example.invalid/main/x86_64/busybox-1.0-r0.apk",
        "data": {
          "checksum": "sha256-AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA="
        }
      }
    ]
  }
}
JSON

python3 "$script" \
  --lock "$tmp/lock.json" \
  --config "$tmp/config/hello.yaml" \
  --arch x86_64 \
  --base-url "file://$base" \
  --out "$tmp/inputs.json"

main_sha=$(sha256sum "$base/main/x86_64/APKINDEX.tar.gz" | cut -d' ' -f1)
bootstrap_sha=$(sha256sum "$base/bootstrap/stage3/x86_64/APKINDEX.tar.gz" | cut -d' ' -f1)
config_sha=$(sha256sum "$tmp/config/hello.yaml" | cut -d' ' -f1)

jq -e \
  --arg main "$main_sha" \
  --arg bootstrap "$bootstrap_sha" \
  --arg config "$config_sha" '
    .schemaVersion == 1 and
    .arch == "x86_64" and
    .configSha256 == $config and
    ([.apkIndexes[] | select(.uri | endswith("/main/x86_64/APKINDEX.tar.gz")) | .sha256] == [$main]) and
    ([.apkIndexes[] | select(.uri | endswith("/bootstrap/stage3/x86_64/APKINDEX.tar.gz")) | .sha256] == [$bootstrap]) and
    (.inputApks | length == 1) and
    (.inputApks[0].name == "busybox") and
    (.inputApks[0].version == "1.0-r0") and
    (.inputApks[0].digest.sha256 == "0102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f20")
  ' "$tmp/inputs.json" >/dev/null

echo "apko provenance inputs test: OK"
