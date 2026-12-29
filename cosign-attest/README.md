# cosign-attest

Sign a container image with cosign, attest its SPDX SBOM, optionally attach an
OpenVEX VEX document, and verify everything back. Keys are staged under
`$RUNNER_TEMP` and removed in an `always()` cleanup step.

## Inputs

| Input | Required | Default | Description |
| --- | --- | --- | --- |
| `image-ref` | yes | — | Fully qualified image reference (tag or digest) to sign and attest. Prefer a digest so the attestation covers the digest and all its aliases. |
| `signing-key` | yes | — | Path to the cosign private key. |
| `verify-key` | yes | — | Path to the cosign public key used for verification. |
| `sbom-path` | no | `out/sbom-x86_64.spdx.json` | Path to the SPDX SBOM document to attest. |
| `vex-path` | no | `''` | Path to a **bare** OpenVEX document (`@context: https://openvex.dev/ns/v0.2.0`, `@id` keys) to attach as an `openvex` attestation. When empty the action is SBOM-only. |
| `password` | no | `''` | Password for the encrypted private key (not needed for dry-run). |
| `tlog` | no | `true` | Notarize each sign/attest in Rekor. Explicitly pinned (cosign v3 default, but a future default flip must not silently drop the witness). `false` ⇒ registry-local only, no bundle. |
| `rekor-url` | no | `''` | Rekor instance. Empty ⇒ cosign's default public good instance (`https://rekor.sigstore.dev`). Set for a self-hosted/private witness. |
| `bundle-dir` | no | `out/cosign-bundles` | Where the Sigstore bundle files (carrying the Rekor `tlogEntries`) are written. |
| `artifact-name` | no | `image` | Bundle filename base; `.sign/.sbom/.vex.bundle.json` are appended. |
| `dry-run` | no | `false` | Print the exact commands without executing them or touching the registry. |

## Outputs

| Output | Description |
| --- | --- |
| `tlog-entries` | JSON array `{kind, logIndex, logId, integratedTime, bundle}` for `sign`/`sbom`/`vex`. Empty `[]` when `tlog=false` or the log is unreachable. Publish as the audit trail; `logIndex` resolves at `https://search.sigstore.dev/?logIndex=<logIndex>`. |
| `bundle-dir` | The directory written (echo of the input) so callers can upload it as an artifact. |

## What it runs

1. `cosign sign --tlog-upload=<tlog> [--rekor-url=<url>] [--bundle <dir>/<name>.sign.bundle.json] --key <key> <image-ref>`
2. `cosign attest --tlog-upload=<tlog> [--rekor-url=<url>] [--bundle <dir>/<name>.sbom.bundle.json] --key <key> --type https://spdx.dev/Document --predicate <sbom-path> <image-ref>`
3. `cosign verify --key <pub> <image-ref>`
4. `cosign verify-attestation --key <pub> --type https://spdx.dev/Document <image-ref>`

When `vex-path` is non-empty, additionally (after the SBOM steps, fail-fast):

5. `cosign attest --tlog-upload=<tlog> [--rekor-url=<url>] [--bundle <dir>/<name>.vex.bundle.json] --key <key> --type openvex --predicate <vex-path> <image-ref>`
6. `cosign verify-attestation --key <pub> --type openvex <image-ref>`

## Rekor witness

With `tlog=true` every signature/attestation is uploaded to Rekor and cosign writes a
Sigstore bundle whose `verificationMaterial.tlogEntries[]` is the offline-verifiable
proof that *this key attested this digest at this time*. The action parses those entries
into `tlog-entries` (and `search.sigstore.dev/?logIndex=N` for a human link), so a third
party can independently confirm provenance without trusting your registry.

The `openvex` alias maps to predicate type `https://openvex.dev/ns` in the
registry (no version suffix).

Storage format note (cosign v3): `cosign attest` defaults to
`--new-bundle-format=true`, so each attestation is pushed as a Sigstore bundle
OCI referrer (`application/vnd.dev.sigstore.bundle.v0.3+json`, annotation
`dev.sigstore.bundle.predicateType`) — not the v2 `<digest>.att` tag. On v3,
`cosign download attestation` prints the whole bundle and the in-toto statement
is base64 inside `.dsseEnvelope.payload`; `jq -r '.predicate'` on the raw
download returns `null`. Decode through the statement (the filter also covers
the bare-envelope and v2 shapes):

```bash
cosign download attestation --predicate-type 'https://openvex.dev/ns' <image-ref> \
  | jq -sr '
      def stmt: if has("predicate") then .
        elif has("dsseEnvelope") then (.dsseEnvelope.payload | @base64d | fromjson)
        elif has("payload") then (.payload | @base64d | fromjson)
        else error("unknown attestation shape") end;
      first(.[] | stmt) | .predicate' > <name>.from-oci.json
```

## Rekor / tlog behaviour

The action issues no `--tlog-upload` / `--no-upload` flag, so cosign v2 uploads
each attestation to Rekor by default. This matches the pre-existing SBOM attest
behaviour; the VEX attestation deliberately inherits the same policy rather than
diverging from it. For a private repository cosign prompts to confirm the Rekor
upload — non-interactive callers must set `COSIGN_YES: 'true'` in the job
environment (as `containers/.github/workflows/publish.yml` does), otherwise
`verify-attestation` finds zero tlog entries and fails.

## Backward compatibility

Omitting `vex-path` (or passing `''`) reproduces `cosign-attest@v13` exactly:
same plan recorded to `$RUNNER_TEMP/cosign-attest-commands.txt`, same commands,
same `dry-run` short-circuit. Only images that actually ship a VEX document
should pass `vex-path`; callers commonly gate it on file existence.

## Versioning

This action ships from the shared moving tag of `nexaflow-internal/actions`.
The `vex-path` input first appears in the tag that contains this change.
