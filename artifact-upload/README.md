# artifact-upload

Wraps `actions/upload-artifact` in a bounded retry loop for known transient
Actions-results failures, notably:

```text
Failed to CreateArtifact: Unable to make request: ECONNRESET
Failed to FinalizeArtifact: Unable to make request: ECONNRESET
```

The action performs up to three uploads with backoff (15s, then 45s). It
defaults to `overwrite: true`, so a retry of the same logical matrix-job
artifact replaces a partial or previously failed upload rather than colliding
with it.

## Inputs

| Input | Required | Default | Purpose |
|---|---:|---|---|
| `name` | yes | — | Artifact name |
| `path` | yes | — | File, directory or glob |
| `retention-days` | no | `90` | Artifact retention |
| `if-no-files-found` | no | `error` | Missing-files behaviour |
| `overwrite` | no | `true` | Replace an artifact from an earlier attempt |

## Outputs

- `artifact-id`
- `artifact-url`
- `attempts`

The wrapper retries the entire upload operation. `upload-artifact` already
retries some HTTP requests internally, but Create/Finalize reset failures have
been observed escaping to the workflow despite that internal behaviour. A new
wrapper attempt is therefore still useful, but it is not an unlimited retry
policy: three attempts are bounded and visible in the run log.
