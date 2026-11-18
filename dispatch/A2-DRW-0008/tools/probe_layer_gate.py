"""Distinguish a source dependency violation from a declared violation."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.test_arch_models_declared import case
from tests.test_arch_register import write_arch


def check(root: Path, label: str) -> tuple[int, list[tuple[str, str]]]:
    command = ["-m", "codist.arch", "check", "ARCH-0001.md", "--root", ".", "--json"]
    source = Path(__file__).resolve().parents[3] / "src"
    env = dict(os.environ, PYTHONPATH=str(source), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    print(f"{label}\n[cmd] python {' '.join(command)} (fixture root)", flush=True)
    result = subprocess.run([sys.executable, *command], cwd=root, env=env, capture_output=True)
    print(result.stdout.decode("utf-8"), end="")
    if result.stderr:
        print(result.stderr.decode("utf-8"), end="")
    print(f"[exit {result.returncode}]")
    rows = json.loads(result.stdout)["findings"]
    return result.returncode, [(row["code"], row["path"]) for row in rows]


def main() -> None:
    with TemporaryDirectory() as temp:
        root = Path(temp)
        block = case(root)
        block["modules"].append(dict(id="sample_cli", component="core", layer="cli", status="existing"))
        block.pop("confirmation", None)
        arch_path = write_arch(root, block)
        domain = root / "src/codist/sibling.py"
        delivery = root / "src/codist/sample_cli.py"
        delivery.write_text("from . import sibling\n", encoding="utf-8")
        assert check(root, "allowed source import: cli -> domain") == (0, [])

        original_arch = arch_path.read_bytes()
        delivery.write_text("value = 1\n", encoding="utf-8")
        domain.write_text("from . import sample_cli\n", encoding="utf-8")
        assert arch_path.read_bytes() == original_arch and not block.get("violations")
        print("sources: sibling.py(domain):1 -> sample_cli.py(cli); ARCH unchanged; violations empty")
        assert check(root, "forbidden source import without self-report") == (0, [])

        block["violations"] = [{"module": "sibling", "owner": "supervisor", "due": "M3"}]
        write_arch(root, block)
        assert check(root, "same forbidden source plus declared violation") == (
            2, [("E_ARCH_RATCHET_NEW", "/violations")]
        )


if __name__ == "__main__":
    main()
