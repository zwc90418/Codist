"""Read-only probe for the import edges required by DRW-0049/T04 rev12."""

import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from codist import arch, arch_layers


def check() -> tuple[int, dict]:
    stdout = StringIO()
    with redirect_stdout(stdout):
        status = arch.main(["check", "arch/ARCH-0001.md", "--json"])
    return status, json.loads(stdout.getvalue())


def main() -> None:
    root = Path.cwd()
    baseline, report = check()
    print(json.dumps({"case": "baseline", "exit": baseline, **report}, ensure_ascii=False))
    assert baseline == 0, report

    read_bytes = Path.read_bytes
    for source in ("ratchet_inputs", "ledger_store"):
        target = root / "src" / "codist" / f"{source}.py"

        def source_with_import(path: Path) -> bytes:
            raw = read_bytes(path)
            if path.resolve() == target:
                return raw + b"\n\ndef _probe():\n    from .arch_headroom import validate_provisional_layer\n"
            return raw

        with patch.object(Path, "read_bytes", source_with_import):
            edges = arch_layers.scan_imports(root)
            status, report = check()
        cycle = [source, "arch_headroom", "grant", "ledger_store"]
        if source == "ratchet_inputs":
            cycle.append(source)
        assert all(pair in edges for pair in zip(cycle, cycle[1:])), cycle
        print(json.dumps({"case": source, "exit": status, "cycle": cycle, **report}, ensure_ascii=False))
        assert status == 2 and any(
            item["code"] == "E_ARCH_LAYER_IMPORT" and item["path"] == f"{source} → arch_headroom"
            for item in report["findings"]
        ), report


if __name__ == "__main__":
    main()
