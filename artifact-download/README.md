# artifact-download

Wraps `actions/download-artifact` in a bounded retry loop for transient
Actions-results/network failures. It is the counterpart of
[`artifact-upload`](../artifact-upload/).

## Inputs

Pass exactly the same download selector used by the wrapped action:

- one of `name`, `pattern` or `artifact-ids`;
- `path` (required);
- optional `merge-multiple`, `run-id`, `repository` and `github-token`.

The action attempts up to three downloads with backoff (15s, then 45s).

## Outputs

- `download-path`
- `attempts`

`overwrite` semantics do not apply: downloads are idempotent, so a retry simply
re-executes the same request into the destination directory.
