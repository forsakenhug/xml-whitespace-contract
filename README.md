# XML Whitespace Contract

A small acceptance matrix for RELAX NG validators. It writes ten disposable XML
fixtures and runs a validator you supply. It checks both sides of XML 1.0
normalization: literal tabs/newlines in attributes become spaces, and literal
CR/CRLF in element content become LF. Numeric character references retain the
referenced characters; they are not equivalent to literal whitespace.

```sh
python xml_whitespace_contract.py --reject-code 2 -- rng validate '{schema}' '{xml}'
python -m unittest -v
```

Supply a trusted local program and use the two placeholders as separate
arguments. No shell is invoked. Pass the validator's documented rejection
code (default 1). Exit 0 means all cases matched, 1 means a validator result
differed, and 2 means the probe could not run. Use known test binaries: the
probe does not sandbox programs you supply. It does not read your XML,
test DTDs, normalize files in place, or claim to validate all of XML.

For [relaxng-rust #148](https://github.com/dholroyd/relaxng-rust/issues/148),
Linux `rng` built from commit `774a7cf50c8fa7d6074e2fd11751ac3d0db8dc08` accepted
the canonical case but rejected five valid cases with literal whitespace.
It rejected all four negative controls as expected. A libxml2 2.14.6
RELAX NG reference run passed the full 10-case matrix. The probe reports the
difference; it does not modify either validator.

References: XML 1.0 [line-end handling](https://www.w3.org/TR/xml/#sec-line-ends)
and [attribute-value normalization](https://www.w3.org/TR/xml/#AVNormalize).
