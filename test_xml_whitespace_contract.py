import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree

from xml_whitespace_contract import CASES, probe

COMMAND = ["validator", "validate", "{schema}", "{xml}"]

class Contract(unittest.TestCase):
    def test_stdlib_parsed_values_match_expectations(self):
        for name, (raw, accepts) in CASES.items():
            with self.subTest(name=name):
                root = ElementTree.fromstring(raw)
                self.assertEqual(root.attrib["label"] == "a b" and root.text == "left\nright", accepts)

    def test_files_are_written_as_exact_bytes(self):
        calls = []
        def validator(argv, **_):
            schema, xml = map(Path, argv[-2:])
            self.assertIn(b'type="string"', schema.read_bytes())
            expected, accepts = CASES[xml.stem]
            self.assertEqual(xml.read_bytes(), expected)
            calls.append(xml.stem)
            return subprocess.CompletedProcess(argv, 0 if accepts else 3)
        self.assertEqual(probe(COMMAND, 3, validator), [])
        self.assertEqual(calls, list(CASES))

    def test_incorrect_validator_can_fail_both_directions(self):
        def validator(argv, **_):
            name = Path(argv[-1]).stem
            if name == "literal-crlf-text":
                return subprocess.CompletedProcess(argv, 1)
            if name == "referenced-tab-attribute":
                return subprocess.CompletedProcess(argv, 0)
            return subprocess.CompletedProcess(argv, 0 if CASES[name][1] else 1)
        self.assertEqual(probe(COMMAND, 1, validator),
                         [("literal-crlf-text", 0, 1), ("referenced-tab-attribute", 1, 0)])

    def test_wrong_failure_code_is_not_a_valid_rejection(self):
        always_error = lambda argv, **_: subprocess.CompletedProcess(argv, 2)
        self.assertEqual(len(probe(COMMAND, 1, always_error)), len(CASES))

    def test_bad_template_never_runs_subprocess(self):
        for template in ([], ["{schema}", "{xml}"], ["app", "--schema={schema}", "{xml}"]):
            with self.assertRaises(ValueError):
                probe(template, 1, lambda *_, **__: self.fail("unexpected command"))

    def test_cli_executes_trusted_argv(self):
        inner = ("import sys; from xml.etree.ElementTree import parse; "
                 "x=parse(sys.argv[2]).getroot(); "
                 "sys.exit(0 if x.get('label')=='a b' and x.text=='left\\nright' else 3)")
        script = Path(__file__).with_name("xml_whitespace_contract.py")
        r = subprocess.run([sys.executable, str(script), "--reject-code", "3", "--",
                            sys.executable, "-c", inner, "{schema}", "{xml}"], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(b"10/10", r.stdout)

if __name__ == "__main__":
    unittest.main()
