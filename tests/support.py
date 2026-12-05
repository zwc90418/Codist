"""测试共用夹具：从设计文档里取样例 PRD。"""

from __future__ import annotations

import copy
import json
import os
import shutil
from collections.abc import Mapping, MutableMapping
from pathlib import Path
from typing import TypeVar

from codist import prd
from codist.canonical import prd_digest, prd_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

ROOT = Path(__file__).resolve().parents[1]
PRD_DOC = ROOT / "docs" / "PRD.draft.md"

#: 测试隔离（D-CH19）需过滤的 DSH 会话环境变量；这是测试隔离，不是产品行为。
DSH_ENV_KEYS: tuple[str, ...] = ("DSH_WEB_URL", "DSH_HOME", "DSH_SESSION_ID")
_EnvT = TypeVar("_EnvT", bound=MutableMapping[str, str])


def scrub_dsh_env(env: _EnvT) -> _EnvT:
    """就地过滤 ``DSH_WEB_URL`` / ``DSH_HOME`` / ``DSH_SESSION_ID`` 并返回 ``env``。

    这是测试隔离辅助函数，不是产品行为；用于子进程 ``env`` 复制后显式净化，
    避免仅依赖 ``tests/__init__.py`` 的包导入期净化。
    """
    for key in DSH_ENV_KEYS:
        env.pop(key, None)
    if os.name == "nt":
        targets = frozenset(DSH_ENV_KEYS)
        for existing in [k for k in list(env) if k.upper() in targets]:
            env.pop(existing, None)
    return env


def assert_no_live_dsh(env: Mapping[str, str] | None = None) -> None:
    """断言环境中不存在非空 ``DSH_*`` 会话变量（测试隔离断言助手）。"""
    mapping = os.environ if env is None else env
    if os.name == "nt" and mapping is not os.environ:
        targets = frozenset(DSH_ENV_KEYS)
        leaked = sorted(k for k, v in mapping.items() if k.upper() in targets and v)
    else:
        leaked = [key for key in DSH_ENV_KEYS if mapping.get(key)]
    if leaked:
        raise AssertionError(f"live DSH env leaked into test: {', '.join(leaked)}")

#: REQ-109：操作员签名的显式授权来源。样例 PRD 来自 docs（历史格式，没有这个字段）；
#: 测试支持补上它，让“operator 必须带授权来源”的新判据不会把所有既有夹具判红。
SAMPLE_AUTHORIZATION = "operator@2026-10-20T00:00:00Z:样例 PRD 的操作员确认（docs/PRD.draft.md §4.2）"

#: 真实仓库 ``reviews/REVIEW-DEBT.json`` 的精确评审债期望（单处维护）。
#: 每次注册新的图纸 / PRD / ARCH revision 产生占位债（或清账）时，只需同步这一处；
#: 不得放宽断言（如改用 >= / 子集），也不得从 REVIEW-DEBT.json 自身推导期望值，
#: 否则会失去对未预期债务增删/重排的变更探测能力。
#: 当前基线：81 条总债（30 条已清、51 条未清）；顺序按实测 review_debt.outstanding('.') 固定。
#: M10A 新增 5 条图纸占位债：DRW-0048 rev1、DRW-0049 rev20、DRW-0054 rev1、DRW-0055 rev1、DRW-0057 rev1。
EXPECTED_DEBT_TOTAL: int = 81
EXPECTED_DEBT_OUTSTANDING: tuple[tuple[str, int, str], ...] = (
    ("ARCH-0001", 32, "placeholder"),
    ("ARCH-0001", 33, "placeholder"),
    ("ARCH-0001", 34, "placeholder"),
    ("ARCH-0001", 35, "placeholder"),
    ("ARCH-0001", 36, "placeholder"),
    ("ARCH-0001", 37, "placeholder"),
    ("ARCH-0001", 38, "placeholder"),
    ("ARCH-0001", 39, "placeholder"),
    ("ARCH-0001", 40, "placeholder"),
    ("ARCH-0001", 41, "placeholder"),
    ("ARCH-0001", 42, "placeholder"),
    ("ARCH-0001", 43, "placeholder"),
    ("ARCH-0001", 44, "placeholder"),
    ("ARCH-0001", 45, "placeholder"),
    ("ARCH-0001", 46, "placeholder"),
    ("ARCH-0001", 47, "placeholder"),
    ("DRW-0023", 9, "placeholder"),
    ("DRW-0024", 1, "placeholder"),
    ("DRW-0025", 1, "placeholder"),
    ("DRW-0026", 1, "placeholder"),
    ("DRW-0026", 2, "placeholder"),
    ("DRW-0027", 1, "placeholder"),
    ("DRW-0028", 1, "placeholder"),
    ("DRW-0029", 1, "placeholder"),
    ("DRW-0030", 1, "placeholder"),
    ("DRW-0030", 2, "placeholder"),
    ("DRW-0031", 1, "placeholder"),
    ("DRW-0031", 2, "placeholder"),
    ("DRW-0031", 3, "placeholder"),
    ("DRW-0032", 1, "placeholder"),
    ("DRW-0033", 1, "placeholder"),
    ("DRW-0034", 1, "placeholder"),
    ("DRW-0035", 1, "placeholder"),
    ("DRW-0036", 1, "placeholder"),
    ("DRW-0037", 1, "placeholder"),
    ("DRW-0038", 1, "placeholder"),
    ("DRW-0039", 1, "placeholder"),
    ("DRW-0040", 1, "placeholder"),
    ("DRW-0041", 1, "placeholder"),
    ("DRW-0041", 2, "placeholder"),
    ("DRW-0044", 1, "placeholder"),
    ("DRW-0046", 1, "placeholder"),
    ("DRW-0047", 1, "placeholder"),
    ("PRD-0001", 38, "placeholder"),
    ("PRD-0001", 39, "placeholder"),
    ("ARCH-0001", 48, "placeholder"),
    ("DRW-0048", 1, "placeholder"),
    ("DRW-0049", 20, "placeholder"),
    ("DRW-0054", 1, "placeholder"),
    ("DRW-0055", 1, "placeholder"),
    ("DRW-0057", 1, "placeholder"),
)


def sample_block(*, compliant: bool = True) -> dict:
    """取 ``docs/PRD.draft.md`` §4.2 的机器块（深拷贝，可随意改）。

    ``compliant=True``（默认）时给 ``manual`` 验收补上 REQ-115 / AC-141 要求的
    ``why`` / ``judge`` / ``due``，并重算确认摘要：``docs/PRD.draft.md`` 的样例
    早于这条契约，而本轮不能改 ``docs/``，所以由测试夹具补成当前契约下的合法形状。
    要核对与文档逐字一致的原文（黄金哈希/摘要）时传 ``compliant=False``。
    """
    text = PRD_DOC.read_text(encoding="utf-8")
    block, findings = prd.parse_document(text)
    assert findings == [], findings
    assert block is not None
    sample = copy.deepcopy(block)
    confirmation = sample.get("confirmation")
    if isinstance(confirmation, dict) and confirmation.get("by") == "operator":
        confirmation.setdefault("authorization", SAMPLE_AUTHORIZATION)
    if compliant:
        _fill_manual_policy(sample)
        _fill_readonly_commands(sample)
    return sample


#: 样例 manual AC 的补齐值：照 AC 原文写“人工观察账本/文档状态”，不编需求。
SAMPLE_MANUAL_POLICY = {
    "why": "该验收依赖人工观察账本事件与文档状态，单条只读命令判不了",
    "judge": "operator",
    "due": "2026-12-31",
}


def _fill_manual_policy(block: dict) -> None:
    """把样例里缺 ``why`` / ``judge`` / ``due`` 的 manual 补成当前契约的合法形状。"""
    changed = False
    for acceptance in block.get("acceptance") or []:
        if not isinstance(acceptance, dict):
            continue
        verify = acceptance.get("verify")
        if not isinstance(verify, dict) or verify.get("kind") != "manual":
            continue
        for key, value in SAMPLE_MANUAL_POLICY.items():
            if not isinstance(verify.get(key), str) or not verify[key].strip():
                verify[key] = value
                changed = True
    confirmation = block.get("confirmation")
    if changed and isinstance(confirmation, dict) and isinstance(
        confirmation.get("digest"), str
    ):
        confirmation["digest"] = prd_digest(block["requirements"], block["acceptance"])


#: 样例里早于 REQ-115、且命令本身会写仓库或不在只读能力表里的 command AC。
#: ``compliant=True`` 时换成只读命令（账本 verify / 既有只读测试），让样例满足
#: “command 只承载单条只读判据”。要看与 docs 逐字一致的原文用 ``compliant=False``。
_SAMPLE_WRITE_COMMANDS = {
    "AC-01": "{python} -m codist.ledger verify --full",
    "AC-02": "{python} -m codist.ledger verify --full",
    "AC-04": "{python} -m codist.ledger verify --full",
    "AC-05": "{python} -m unittest tests.test_ledger_read",
}


def _fill_readonly_commands(block: dict) -> None:
    """把样例里会写仓库的 command 换成只读命令，并重算确认摘要。"""
    changed = False
    for acceptance in block.get("acceptance") or []:
        if not isinstance(acceptance, dict):
            continue
        ac_id = acceptance.get("ac_id")
        replacement = _SAMPLE_WRITE_COMMANDS.get(ac_id)
        verify = acceptance.get("verify")
        if replacement is None or not isinstance(verify, dict):
            continue
        if verify.get("kind") != "command":
            continue
        if verify.get("cmd") != replacement:
            verify["cmd"] = replacement
            changed = True
    confirmation = block.get("confirmation")
    if changed and isinstance(confirmation, dict) and isinstance(
        confirmation.get("digest"), str
    ):
        confirmation["digest"] = prd_digest(block["requirements"], block["acceptance"])


def sample_markdown(block: dict | None = None) -> str:
    """把机器块包成一份最小可校验的 PRD 文件内容。"""
    block = sample_block() if block is None else block
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# 样例\n\n正文只解释，不是契约。\n\n```codist-prd\n{body}\n```\n"


def signed_sample(at: str = "2026-10-20T00:00:00.000Z") -> dict:
    """样例 + 操作员确认 + 投影快照，可用于全量校验与注册。"""
    block = sample_block()
    block["confirmation"] = {
        "by": "operator",
        "at": at,
        "digest": prd_digest(block["requirements"], block["acceptance"]),
        "authorization": SAMPLE_AUTHORIZATION,
        "projection": {
            "requirements": copy.deepcopy(block["requirements"]),
            "acceptance": copy.deepcopy(block["acceptance"]),
        },
    }
    return block


def codes_of(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def write_review_record(
    root: Path,
    prd_block: dict,
    *,
    at: str = "2026-01-01T00:00:00Z",
) -> Path:
    """给最小测试根写一份能过 REQ-78/79/80/81/89 的评审记录。

    只服务“不该被评审门拦住”的既有测试根：原子性候选与架构 verdict 都从传入的
    PRD 机器块生成；能力清单为空（测试根没有 produces）；差异清单为空。
    """
    from codist.prd_duplicates import atomicity_candidates

    requirements = [
        row for row in prd_block.get("requirements") or []
        if isinstance(row, dict) and isinstance(row.get("req_id"), str)
    ]
    candidates = [
        {"req_id": row["req_id"], "signals": row.get("signals") or ["source_refs"],
         "conclusion": "keep", "reason": "测试夹具：单一判定，不需要拆分"}
        for row in atomicity_candidates(requirements)
    ]
    verdicts = [
        {"req_id": row["req_id"], "rules": ["R3"], "conclusion": "fit"}
        for row in requirements
    ]
    record = {
        "schema": "codist/prd-review@1",
        "artifact": {
            "kind": "prd",
            "id": prd_block["prd_id"],
            "rev": prd_block["revision"],
            "hash": prd_hash(prd_block),
        },
        # REQ-108：四项可核事实缺一不可；测试根用它过注册门，所以四项都写全。
        "conclusion": "pass",
        "at": at,
        "scope": {
            "requirements": [row["req_id"] for row in requirements],
            "acceptance": list(prd_block.get("acceptance") or []),
        },
        "reviewer": {"by": "codex", "role": "independent-reviewer",
                     "read_prd": False, "read_first_extraction": False,
                     "independence_declared": True},
        "atomicity": {"candidates": candidates},
        "architecture": {"verdicts": verdicts},
        "capabilities": [],
        "blind_extraction": {
            "at": at,
            "independence_declared": True,
            "diff": [],
        },
        "architecture_novice": {
            "questions": [{"domain": "scale", "question": "规模？"}],
            "recommendation": {"name": "monolith"},
            "alternatives": [],
            "cost_card": {"easy": "简单", "hard": "扩展", "revisit": "当 QPS > 1000"},
            "unknown_answer": False,
            "assumptions": [],
            "high_tier": [],
            "mode": "standard",
        },
    }
    path = (
        root / "reviews"
        / f"{prd_block['prd_id']}.rev{prd_block['revision']}.review.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    return path


def drop_closed_milestone(root: Path, milestone: str = "M1") -> None:
    """把复制账本的当前段截断到指定里程碑收口之前，并删掉 HEAD 让读取面重建。

    T04 的冻结门要求“已收口里程碑不再接受新 revision”；需要验证注册/改写
    旧行为的夹具，必须回到收口前的世界。这里只截断到收口事件之前，不碰
    收口前的任何事件。当前段不存在或找不到收口事件时保持原样。
    """
    ledger = Ledger(root)
    path = ledger.path
    if not path.is_file():
        return
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    events = [json.loads(line) for line in lines]
    close_seq = next(
        (
            event["seq"]
            for event in events
            if event.get("type") == "milestone.closed"
            and isinstance(event.get("payload"), dict)
            and event["payload"].get("milestone_id") == milestone
        ),
        None,
    )
    if close_seq is None:
        return
    kept = [line for line, event in zip(lines, events) if event["seq"] < close_seq]
    path.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8", newline="")
    ledger.head_path.unlink(missing_ok=True)
    # 截断到收口前会连带删掉收口之后注册的 PRD 版本；夹具里的 PRD 正文仍是当前版，
    # 不补事件会让“PRD 已注册”与正文版本对不上（E_PRD_HASH_MISMATCH）。
    ensure_current_prd_event(root)


def ensure_current_prd_event(root: Path) -> None:
    """确保 root 的 PRD 正文版本在（可能被截断的）账本里有 ``prd.registered``。"""
    path = root / "prd" / "PRD-0001.md"
    if not path.is_file():
        return
    block, findings = prd.parse_document(path.read_text(encoding="utf-8"))
    if block is None or findings:
        return
    ledger = Ledger(root)
    revision = block["revision"]
    content_hash = prd_hash(block)
    if ledger.find_event(
        "prd.registered",
        prd_id=block["prd_id"],
        revision=revision,
        prd_hash=content_hash,
    ) is not None:
        return
    confirmation = block["confirmation"]
    fixture_append(ledger,
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": block["prd_id"], "rev": revision},
        {
            "prd_id": block["prd_id"],
            "revision": revision,
            "prd_hash": content_hash,
            "digest": prd_digest(block["requirements"], block["acceptance"]),
            "title": block["title"],
            "req_count": len(block["requirements"]),
            "ac_count": len(block["acceptance"]),
            "confirmed_by": confirmation["by"],
            "confirmed_at": confirmation["at"],
        },
    )


def copy_unclosed_root(directory: str | Path, *, milestone: str = "M1") -> Path:
    """复制一份最小仓库根（PRD/图纸/账本/docs/OWNERS），并回到该里程碑收口前。

    给需要走真实 CLI、但又要验证“收口前语义”的负例用：调用方把 ``--root``
    指到它，夹具图与首行码断言都不受真仓库当前收口状态影响。
    """
    root = Path(directory) / "repo"
    root.mkdir()
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp")
    for name in ("prd", "drawings", "ledger", "docs"):
        shutil.copytree(ROOT / name, root / name, ignore=ignore)
    shutil.copy2(ROOT / "OWNERS.json", root / "OWNERS.json")
    drop_closed_milestone(root, milestone)
    # 截断账本会删掉历史 drawing.validated 的 prd pin；给每个已登记 PRD 版本补一份
    # 形状合法的评审记录，让“未收口里程碑”测试不被 REQ-78–81 的门噪音干扰。
    for artifact in sorted((root / "prd").glob("*.rev*.json")):
        try:
            data = json.loads(artifact.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        machine = data.get("machine") if isinstance(data, dict) else None
        if isinstance(machine, dict):
            write_review_record(root, machine)
    return root
