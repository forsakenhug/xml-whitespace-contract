"""Probe a RELAX NG CLI for XML 1.0 whitespace behavior using synthetic files."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

SCHEMA = b"""<element xmlns="http://relaxng.org/ns/structure/1.0" name="note">
  <attribute name="label"><value type="string">a b</value></attribute>
  <value type="string">left&#10;right</value>
</element>
"""

CASES = {
    "canonical": (b'<note label="a b">left\nright</note>', True),
    "literal-tab-attribute": (b'<note label="a\tb">left\nright</note>', True),
    "literal-lf-attribute": (b'<note label="a\nb">left\nright</note>', True),
    "literal-crlf-attribute": (b'<note label="a\r\nb">left\nright</note>', True),
    "literal-crlf-text": (b'<note label="a b">left\r\nright</note>', True),
    "literal-cr-text": (b'<note label="a b">left\rright</note>', True),
    "referenced-tab-attribute": (b'<note label="a&#9;b">left\nright</note>', False),
    "referenced-cr-text": (b'<note label="a b">left&#13;right</note>', False),
    "double-space-attribute": (b'<note label="a  b">left\nright</note>', False),
    "wrong-text": (b'<note label="a b">left right</note>', False),
}

def probe(template, reject_code, run=subprocess.run):
    if not template or not template[0] or any(template.count(token) != 1
                    for token in ("{schema}", "{xml}")) or template[0] in ("{schema}", "{xml}"):
        raise ValueError("command needs one separate {schema} and one separate {xml} argument")
    if not 1 <= reject_code <= 255:
        raise ValueError("reject exit code must be between 1 and 255")

    failures = []
    with TemporaryDirectory(prefix="xml-whitespace-") as temporary:
        folder = Path(temporary)
        schema = folder / "note.rng"
        schema.write_bytes(SCHEMA)
        for name, (payload, accepts) in CASES.items():
            xml = folder / (name + ".xml")
            xml.write_bytes(payload)
            values = {"{schema}": str(schema), "{xml}": str(xml)}
            command = [values.get(arg, arg) for arg in template]
            actual = run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=10).returncode
            expected = 0 if accepts else reject_code
            if actual != expected:
                failures.append((name, expected, actual))
    return failures

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reject-code", type=int, default=1)
    p.add_argument("command", nargs=argparse.REMAINDER, help="trusted validator argv after --")
    args = p.parse_args()
    template = args.command[1:] if args.command and args.command[0] == "--" else args.command
    try:
        failures = probe(template, args.reject_code)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        p.exit(2, f"Cannot run probe: {exc}\n")
    for name, expected, actual in failures:
        print(f"{name}: expected exit {expected}, got {actual}")
    print(f"{len(CASES)-len(failures)}/{len(CASES)} contracts passed")
    return int(bool(failures))

if __name__ == "__main__":
    raise SystemExit(main())
