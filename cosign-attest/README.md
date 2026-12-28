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
| `vex-path` | no | `''` | Path to a **bare** OpenVEX document (`@context: https://openvex.dev/ns/v0.2.0`, `@id` keys) to attach as an `openvex` attestation. When empty the action is **byte-for-byte v13** — SBOM only. |
| `password` | no | `''` | Password for the encrypted private key (not needed for dry-run). |
| `dry-run` | no | `false` | Print the exact commands without executing them or touching the registry. |

## What it runs

1. `cosign sign --key <key> <image-ref>`
2. `cosign attest --key <key> --type https://spdx.dev/Document --predicate <sbom-path> <image-ref>`
3. `cosign verify --key <pub> <image-ref>`
4. `cosign verify-attestation --key <pub> --type https://spdx.dev/Document <image-ref>`

When `vex-path` is non-empty, additionally (after the SBOM steps, fail-fast):

5. `cosign attest --key <key> --type openvex --predicate <vex-path> <image-ref>`
6. `cosign verify-attestation --key <pub> --type openvex <image-ref>`

The `openvex` alias maps to predicate type `https://openvex.dev/ns` in the
registry (no version suffix). The artifact is stored under the cosign v2 default
`<digest>.att` tag. To fetch it back to a file (e.g. for `grype --vex`, which
cannot read a registry ref directly):

```bash
cosign download attestation --predicate-type 'https://openvex.dev/ns' <image-ref> \
  | jq -r '.predicate' > <name>.from-oci.json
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
