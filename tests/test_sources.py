"""Regression cases for sources."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import quotetrustfence as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="sources"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class SourcesTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("sources.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "sources.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_multiple_sources_and_approval(self):
        result = check()
        self.assertEqual(result["summary"]["exposed_roots"], 2)
        self.assertEqual(
            result["details"]["root_impact"],
            [
                {"root": "doc", "reason": "untrusted", "instruction_ids": ["summary"]},
                {"root": "notes", "reason": "unapproved", "instruction_ids": ["summary"]},
            ],
        )
        self.assertEqual(check(trusted_roots=["system", "notes"])["summary"]["exposed_roots"], 1)

    def test_quote_only(self):
        result = check(records=load("clean")["records"])
        self.assertTrue(result["ok"])
        self.assertEqual(result["details"]["root_impact"][0]["instruction_ids"], [])

    def test_diamond_counts_each_destination_once(self):
        rows = load()["records"]
        rows.extend(
            [
                dict(id=name, origin="derived", channel="quoted_data", parents=["doc"])
                for name in ["a", "b"]
            ]
        )
        rows[0]["parents"] = ["a", "b"]
        result = check(records=rows[::-1])
        self.assertEqual(result["details"]["root_impact"][0]["instruction_ids"], ["summary"])
        self.assertEqual(result, check(records=rows))

    def test_boolean_required(self):
        with self.assertRaisesRegex(ValueError, "root_impact"):
            check(root_impact=1)
