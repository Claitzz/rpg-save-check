# RPG Save Check

A small local command-line tool for auditing ordered scene and revision numbers
in text RPG saves. It identifies duplicates, gaps, wrong base revisions and
mixed campaign branches before you recover a session. No dependencies beyond
Python 3.9+, no network, and no writes to the input files.

```sh
python save_check.py examples/base.json examples/delta-003.json
# OK: 'harbor/main', scene 3 / REV 6 (2 base record(s), 1 delta(s))

python save_check.py examples/base.json examples/delta-003.json examples/delta-005-gap.json
# ERROR: examples/delta-005-gap.json: expected scene 4, got 5
```

Supply deltas **oldest first**. Files are not reordered. A save without deltas
can be checked on its own. Exit status: 0 valid, 1 file or validation error,
2 command-line usage error.

## Generic JSON schema, version 1

Inputs must be UTF-8 JSON documents with unique object keys.

- **Base:** an object with integer `version: 1`, non-empty string `campaign`
  (use an identifier including branch, e.g. `harbor/main`), and non-empty
  `history` of objects with integer `scene` (at least 1) and `revision`
  (at least 0). Scene and revision may begin at different numbers and both
  must increase by exactly one between records.
- **Delta:** an object with the same `version` and `campaign`, plus integer
  `base_revision`, `scene`, and `revision`. The base revision must equal the
  previous revision; the next scene and revision must each increase by one.
- Other keys, such as `summary`, are ignored. Adapt an existing export to this
  schema on a **copy** before running the checker.

All examples are fictional. This checks ordering and identity only, not
cryptographic integrity, narrative continuity, game rules, save compatibility
or whether a campaign is safe to resume. It does not apply deltas or repair
files.

```sh
python -B -m unittest -v test_save_check
```
