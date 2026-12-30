#!/usr/bin/env python3
"""Build the build-phase provenance input record for an apko publish.

The attest job must not read the build workspace.  This script runs inside the
build job after apko resolved the package graph (via `apko lock`) and before
the build artifacts leave the job; it records the apko config hash, the exact
APKINDEX files served for the repositories used by apko, and the resolved apk
inputs (URL + data sha256 from the lock file).
"""

import argparse
import base64
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def decode_digest(value: str):
    """Convert apko's `sha256-<base64>` checksum to a hex digest map."""
    if not value or "-" not in value:
        return None
    algo, encoded = value.split("-", 1)
    if algo != "sha256":
        return None
    try:
        padded = encoded + "=" * (-len(encoded) % 4)
        return {"sha256": base64.b64decode(padded).hex()}
    except Exception:
        return None


def fetch_index_sha256(url: str) -> str:
    proc = subprocess.run(
        ["curl", "-fsSL", "--retry", "3", "--retry-delay", "2", "--max-time", "60", url],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace").strip()
        raise SystemExit(f"apko-publish: cannot fetch {url}: {err}")
    return hashlib.sha256(proc.stdout).hexdigest()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--lock", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--arch", required=True)
    p.add_argument("--base-url", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    lock_path = Path(args.lock)
    config_path = Path(args.config)
    out_path = Path(args.out)
    base = args.base_url.rstrip("/")

    lock = json.loads(lock_path.read_text())
    packages = (lock.get("contents") or {}).get("packages") or []

    indexes = []
    for repo in ("main", "bootstrap/stage3"):
        url = f"{base}/{repo}/{args.arch}/APKINDEX.tar.gz"
        indexes.append({"uri": url, "sha256": fetch_index_sha256(url)})

    input_apks = []
    for pkg in packages:
        entry = {
            "name": pkg.get("name", ""),
            "version": pkg.get("version", ""),
            "uri": pkg.get("url", ""),
        }
        digest = decode_digest(((pkg.get("data") or {}).get("checksum") or ""))
        if digest:
            entry["digest"] = digest
        input_apks.append(entry)

    document = {
        "schemaVersion": 1,
        "config": args.config,
        "configSha256": sha256_file(config_path),
        "arch": args.arch,
        "apkIndexes": indexes,
        "inputApks": input_apks,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    tmp.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    tmp.replace(out_path)
    print(
        f"apko-publish: wrote provenance inputs {out_path} "
        f"({len(indexes)} apk index(es), {len(input_apks)} input apk(s))"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
