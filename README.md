**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/QuoteTrustFence/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="QuoteTrustFence · Trace every source of an instruction" width="100%">

**Trace an instruction back to every untrusted or unapproved source, even when the report shows just one witness path.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

A summary combines a quoted document, a trusted system message and local notes. A single witness path points to the document, but removing it would still leave the unapproved notes.

From the checkout with Python 3.11 or later

```bash
python quotetrustfence.py examples/sources.json --json
```

[Input](examples/sources.json) → [Full report](examples/sources.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="Both doc and notes reach the summary. Only system is on the trusted-root list." width="100%">

> Removing `doc` alone leaves a second path from `notes`. Check the complete `root_impact` list before promoting a summary to an instruction.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{"records":4,"tainted":3,"instruction_violations":1,"exposed_roots":2}
```

</details>

## From a witness path to all affected instructions

Set `root_impact` to `true` for a reverse index in `details.root_impact`. Both `doc` (untrusted) and `notes` (declared trusted but missing from `trusted_roots`) reach `summary`. A root used only as quoted data has an empty `instruction_ids` list. `exposed_roots` counts only roots reaching at least one instruction.

Multiple paths to the same instruction count once per root. The regular `violations` list retains one path per finding. The graph must be acyclic and contain at most 2,000 records. The caller supplies provenance and approvals. The check does not inspect text or validate source identities.

## Why QuoteTrustFence?

- A quote becomes an instruction.
- A derived summary inherits an untrusted parent.
- A trusted root is misidentified.

## How it works

Treat user-approved trusted IDs and explicitly untrusted imported records differently; validate parent lineage transitively, and enforce that derived records with any untrusted ancestor remain quoted-data. Provide witness ancestry for violations without inspecting content.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python quotetrustfence.py examples/clean.json
python -m pip install .
quotetrustfence examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
quotetrustfence examples/flagged.json
```

<img src="assets/demo.svg" alt="QuoteTrustFence terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from quotetrustfence import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][1]["channel"] = "instruction"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "records": 3,
  "tainted": 2,
  "instruction_violations": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
quotetrustfence examples/clean.json --json > report.json
```

## Input and output

records topologically unordered {id,origin trusted/untrusted/derived,parents:[IDs],channel instruction/quoted_data}; trusted_roots list IDs approved by caller; no content required. All derived nodes need parents.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `trusted_roots` | array (1) | array (1) |
| `records` | array (3) | array (3) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `records` | `3` | `3` |
| `tainted` | `2` | `2` |
| `instruction_violations` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
quotetrustfence [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Metadata-flow policy simulator, not a prompt-injection detector or a security guarantee. Never executes imported text; trusts caller's root identity assignment.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
