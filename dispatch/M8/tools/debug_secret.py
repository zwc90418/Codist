import pathlib

from codist.portability import _CREDENTIAL, _credential_value, _is_placeholder

lines = pathlib.Path("tests/test_channel_adapter.py").read_text(encoding="utf-8").splitlines()
for number in (184, 323):
    line = lines[number - 1]
    print(number, repr(line))
    for match in _CREDENTIAL.finditer(line):
        value = _credential_value(line, match.end(), match.group("sep"))
        print("   key=", match.group("key"), "value=", repr(value), "placeholder=", None if value is None else _is_placeholder(value))
