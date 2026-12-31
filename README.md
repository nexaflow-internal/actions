# nexaflow-internal/actions

Public collection of GitHub Actions used by nexaflow CI. The set is a selective copy of Chainguard's actions (with attribution preserved below) plus small nexaflow-specific adapters. Actions are deliberately granular — one concern each, no god-object hiding the whole pipeline. `melange-build` builds, indexes and tests one melange package and replaces `make ci/build` in the `packages` registry. This repository is public and contains no secrets.

## Actions

| Action | Origin | Purpose |
| --- | --- | --- |
| [`wgetsum`](wgetsum/) | copied from `chainguard-dev/actions@805da2efdffdc42b8afd8880e575a48b471ef544` | Download a file with wget and verify its checksum |
| [`setup-go`](setup-go/) | nexaflow | Install Go and configure GOBIN under the runner temp directory |
| [`setup-yam`](setup-yam/) | nexaflow; wraps `chainguard-dev/yam` | Install yam |
| [`setup-rclone`](setup-rclone/) | nexaflow; installs upstream rclone via `wgetsum` | Install rclone |
| [`setup-apko`](setup-apko/) | nexaflow; installs `chainguard-dev/apko` | Install apko |
| [`setup-melange`](setup-melange/) | nexaflow; installs `chainguard-dev/melange` | Install melange |
| [`setup-bubblewrap`](setup-bubblewrap/) | nexaflow | Install bubblewrap and verify user-namespace support |
| [`setup-cosign`](setup-cosign/) | nexaflow; installs `sigstore/cosign` | Install cosign |
| [`setup-crane`](setup-crane/) | nexaflow; installs `google/go-containerregistry` crane | Install crane |
| [`setup-grype`](setup-grype/) | nexaflow; installs `anchore/grype` | Install grype |
| [`melange-build`](melange-build/) | nexaflow; replaces `make ci/build` | Build, index and emit signed SLSA provenance for one melange package |
| [`melange-lint`](melange-lint/) | nexaflow; replaces `make ci/lint` | Lint all melange manifests |
| [`melange-test`](melange-test/) | nexaflow | Test one already-built melange package |
| [`apko-publish`](apko-publish/) | nexaflow | Build once and publish an apko image under a primary tag plus alias tags (same digest), with optional SOURCE_DATE_EPOCH |
| [`artifact-download`](artifact-download/) | nexaflow; wraps `actions/download-artifact` | Download a run artifact with bounded retries for transient results/network failures |
| [`artifact-upload`](artifact-upload/) | nexaflow; wraps `actions/upload-artifact` | Upload a run artifact with bounded retries for Create/Finalize ECONNRESET failures |
| [`cosign-attest`](cosign-attest/) | nexaflow | Sign an image, attest its SPDX SBOM (and optional OpenVEX / SLSA provenance), then verify |
| [`registry-self-test`](registry-self-test/) | nexaflow | Verify a published image manifest is retrievable (crane); alias mode asserts every tag resolves to the same digest |
| [`ci-tag-sweep`](ci-tag-sweep/) | nexaflow | Best-effort delete of transient CI image tags via Harbor API (tag-only, manifest untouched); idempotent, never fails the caller |
| [`image-promote`](image-promote/) | nexaflow | Promote an existing image digest to primary + alias tags via crane copy (no rebuild); asserts source and every target resolve to the same digest |
| [`scan-grype`](scan-grype/) | nexaflow | Scan images by published tag/index digest with grype (attached OpenVEX applied when present); JSON reports + step summary |
| [`apk-upload-pool`](apk-upload-pool/) | nexaflow; replaces `make ci/upload-pool` | Publish built apks and their `.attest.tar.gz` provenance to the S3 pool |
| [`apk-index-sync`](apk-index-sync/) | nexaflow | Publish the apk pool into a signed APKINDEX |
| [`apk-publish-index`](apk-publish-index/) | nexaflow; replaces `make ci/publish-index` | Publish the apk pool into a signed APKINDEX |
| [`apk-reconcile`](apk-reconcile/) | nexaflow; replaces `make ci/reconcile` | Read-only nightly pool/index invariant check, including provenance presence |
| [`catalog-snapshot`](catalog-snapshot/) | nexaflow | Stage and sync the frozen catalog snapshot to Garage |
| [`reports-snapshot`](reports-snapshot/) | nexaflow | Upload grype/SBOM/meta reports to the Garage reports/ prefix (non-destructive copy) |

## Versioning

All actions are published from this single repository under one moving major
tag: every tag (`v12`, `v13`, …) contains the whole tree, so any action can be
referenced as `nexaflow-internal/actions/<name>@vN`. The highest tag is the
current release. Internal self-references between actions deliberately lag
one major (e.g. the v13 tree references `wgetsum@v12`); exceptions are new
actions that must pin at least the tag in which they first appear — at merge
time of this table, `scan-grype`/`setup-grype` pin `@v14`. Documentation/CI-only
changes after a tag are not republished.

Note that `wgetsum` shells out to `wget`, so the runner must have `wget`
installed.

## Usage

```yaml
- uses: nexaflow-internal/actions/wgetsum@v13
- uses: nexaflow-internal/actions/setup-grype@v14
- uses: nexaflow-internal/actions/scan-grype@v14
  with:
    targets: ${{ steps.targets.outputs.json }}   # JSON array of {slug,name,ref}
    registry-user: ${{ secrets.REGISTRY_USER }}
    registry-password: ${{ secrets.REGISTRY_PASSWORD }}
```

## Attribution

`wgetsum/action.yaml` and `wgetsum/README.md` were copied from [chainguard-dev/actions](https://github.com/chainguard-dev/actions) at the pinned commit `805da2efdffdc42b8afd8880e575a48b471ef544`. Only the usage examples in the copied README were retargeted to this repository; the action code is unchanged. Upstream is licensed under Apache License 2.0, preserved verbatim in [LICENSE](LICENSE). The remaining actions are nexaflow-authored; `setup-yam` and `setup-melange` install upstream Chainguard tools rather than copying their code.
