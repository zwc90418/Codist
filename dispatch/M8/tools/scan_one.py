import pathlib

from codist.portability import _scan

root = pathlib.Path(".")
for finding in _scan(root, "tests/test_channel_adapter.py"):
    print(finding.code, finding.line, finding.detail)
