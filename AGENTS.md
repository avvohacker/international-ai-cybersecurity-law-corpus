# Agent instructions

## Objective

Keep this corpus source-verified, reproducible and internally consistent. A
change is complete only when the record, stored text/units, manifest, tests,
documentation and generated build agree.

## Workflow

- **Verify once, narrowly.** Prefer the smallest check that covers the change,
  and rerun only the failed check after a repair. Do not repeat passing full
  suites or broaden validation without a concrete reason.

## Repository invariants

- `catalog/instruments/*.json` is the source of truth. `units.jsonl` is
  generated from `text/en.txt`; never hand-edit units.
- Every record declares at least one domain (`ai`, `cyber`). Keep the AI and
  cybersecurity counts separate; a cyber-only record must not enter the AI
  totals, and a joint record is counted once in each layer.
- Every acquired original has a URL, access date, byte count and SHA-256 in
  `catalog/acquisitions.json`.
- Every stored file is listed in the instrument manifest with a role, size and
  hash; `make validate` must pass.
- Unit text must be an exact slice of `text/en.txt`; labels must be unique.
  Never fabricate a source, date, party, declaration, quotation or hash.
- When segmentation changes, update the record, README, docs and tests together.
- Preserve third-party rights: official texts are not relicensed under the
  repository licence.

## Commands

```bash
make test                                  # build + integrity/determinism tests
make build                                 # regenerate build/
python3 tools/build.py --check              # schema and corpus validation
python3 tools/acquire.py --check           # verify stored original hashes
python3 tools/segment.py <id> --mode ...   # regenerate units after text changes
python3 tools/make_manifest.py             # regenerate manifests after file changes
```

## Git and publication

- The sole author for every commit is `Avvohacker <avvohacker@gmail.com>`.

- The remote is
  `https://github.com/avvohacker/international-ai-cybersecurity-law-corpus`
  (renamed from `international-ai-law-corpus`); use the current name in
  documentation, code and links.
- Do not commit caches, virtual environments, secrets or files outside the
  repository.
- If a push is rejected, resolve the divergence without discarding user
  changes, then push. Do not force-push.

## Output

- Keep responses concise and sectioned: what changed, what was checked, and
  what remains.
