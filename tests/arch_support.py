"""``@7`` 首次注册的测试夹具：一份可验证的测试 ARCH + 临时 root 的安装器。

真实 ``ARCH-0001`` 只用于 ``tests/test_drawing_arch_pin.py`` 的“真正文”正例；
其余注册用例的图纸模块与真实 ARCH 无关，所以用一份模块集合覆盖夹具的测试
ARCH（``ARCH-9001`` rev1），pin 门同样走三方 hash / 模块 / 层判定。
"""

from __future__ import annotations

import json
from pathlib import Path

from codist import arch_schema
from codist.canonical import content_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

TEST_ARCH_ID = "ARCH-9001"
TEST_ARCH_REVISION = 1
TEST_ARCH_MODULES = (
    "demo.domain",
    "demo.cli",
    "demo.late",
    "alpha",
    "beta",
    "shared",
    "ledger",
    "ledger_core",
)
TEST_ARCH_LAYERS = ("domain", "service", "io", "cli", "adapter", "agent")


def _legacy_arch_block() -> dict:
    return {
        "schema": "codist/arch@2",
        "arch_id": TEST_ARCH_ID,
        "revision": TEST_ARCH_REVISION,
        "title": "测试 ARCH：覆盖图纸夹具的模块与六层闭集",
        "components": [{"id": "demo", "layer": "domain"}],
        "layers": [
            {"id": layer, "may_depend_on": [], "must_not_depend_on": []}
            for layer in TEST_ARCH_LAYERS
        ],
        "modules": [
            {"id": module, "component": "demo", "layer": "domain"}
            for module in TEST_ARCH_MODULES
        ],
        "drivers": [],
        "adrs": [],
        "prd": {
            "id": "PRD-0001",
            "rev": 1,
            "hash": "0" * 64,
        },
    }


TEST_ARCH_BLOCK = _legacy_arch_block()
TEST_ARCH_HASH = content_hash(TEST_ARCH_BLOCK)


def arch_markdown(block: dict) -> str:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# {block['arch_id']}\n\n```codist-arch\n{body}\n```\n"


def pin(
    block: dict,
    *,
    arch_id: str = TEST_ARCH_ID,
    revision: int = TEST_ARCH_REVISION,
    digest: str = TEST_ARCH_HASH,
) -> dict:
    """把图纸钉到测试 ARCH；不改 schema（``@7`` 由调用方或 ``upgrade_to_v7`` 写）。"""
    block.setdefault("architecture", {})["arch"] = {
        "arch_id": arch_id,
        "revision": revision,
        "hash": digest,
    }
    return block


def install(root: str | Path, block: dict | None = None) -> str:
    """在临时 root 写 ``arch/ARCH-9001.md`` 与对应的 ``arch.registered`` 事件。

    返回写入正文重算出的 hash；重复调用幂等（同事件不追加）。
    """
    source = TEST_ARCH_BLOCK if block is None else block
    arch_id, revision = source["arch_id"], source["revision"]
    digest = content_hash({key: value for key, value in source.items() if key != "confirmation"})
    directory = Path(root) / "arch"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{arch_id}.md").write_text(arch_markdown(source), encoding="utf-8", newline="\n")
    ledger = Ledger(root)
    existing = ledger.find_event(
        "arch.registered", arch_id=arch_id, revision=revision, arch_hash=digest
    )
    if existing is None:
        fixture_append(ledger,
            "arch.registered",
            {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": arch_id, "rev": revision},
            {
                "arch_id": arch_id,
                "revision": revision,
                "arch_hash": digest,
                "prd": source.get("prd"),
                "component_count": len(source.get("components") or []),
                "module_count": len(source.get("modules") or []),
            },
        )
    return digest


def load_arch(path: str | Path) -> dict:
    block, findings = arch_schema.parse(Path(path).read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


__all__ = [
    "TEST_ARCH_BLOCK",
    "TEST_ARCH_HASH",
    "TEST_ARCH_ID",
    "TEST_ARCH_LAYERS",
    "TEST_ARCH_MODULES",
    "TEST_ARCH_REVISION",
    "arch_markdown",
    "install",
    "load_arch",
    "pin",
]
