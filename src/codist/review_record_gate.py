"""统一注册门的 ``codist/review@2`` 判定（一处判定、四处接线）。

四个注册门（PRD / ARCH / 里程碑 / 图纸）原来各自只认
:func:`codist.review_placeholder.require_record` 的 legacy 形状；``@2`` 报告带着
``input.artifact{sha256,bytes_len}``、``input.pins`` 与四面包的 ``coverage``，会被
当成 legacy 的 ``{kind,id,rev,hash}`` 读，于是报 ``artifact 必须恰好是 ...`` /
``评审记录缺 ['scope']``。本模块把 ``@2`` 分支收成**一处**：

- ``schema == codist/review@2``：用**本次注册对象**的字节与 scope 造一个独立
  ``artifact``，交给 :func:`codist.review_checks.gates` 的注册门。判定（P0–P3 表、
  stale、coverage、放行结论）只在 ``review_checks`` 一处；本模块不写第二张表、
  不写第二种 stale 判定。``pass`` / ``pass-with-notes`` → 放行（返回 ``[]``），
  其余原样返回该 gate 的 findings（丢掉 ``fix``，与既有调用面形状一致）。
- 其它（legacy 记录 / ``.placeholder.json`` / 都没有）：原样
  :func:`codist.review_placeholder.require_record`，历史行为不变。

``pins`` / ``scope`` 由被注册的**机器块自己**算，不读已注册快照、不猜：

- ``pins`` 是本次工件声明的上游 ``[{kind,id,rev,hash}]``。它解开「先评审后注册、
  先注册后评审」的死锁：``review_checks.gates(required_pins=...)`` 用它替掉
  ``review_store.registered_upstream_pins``——后者只读**已注册**快照，新版本在注册
  前永远读不到自己的必需 pin。
- ``scope`` 是本次工件的四项范围（anchors / req_refs / ac_refs / tasks），门用它
  逐项核对报告 ``coverage``，不拿报告自己的 coverage 自证。

两者都可以传**零参函数**：函数只在 ``@2`` 路径被调用，legacy 注册不会因为新的读盘
（例如 ARCH 读上一版快照算差集）而判红，历史行为一字不变。函数读不到事实时抛
:class:`GateInputsUnreadable`，本模块把它转成失败 findings（fail-closed，不把读取
失败当成空范围）。

``digest`` 是本次注册的**内容哈希**（``prd_hash`` / ``arch_hash`` /
``drawing_hash`` / 计划 ``content_hash``）：``@2`` 路径不用它，legacy 路径必须用它
核对占位/记录指向的是不是这一版；缺了按 ``E_FIELD_MISSING`` 拒，不静默放行。
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import agents_config, arch_schema, channel_adapter, doc_review, ledger_time_view, review_channel, review_checks, review_debt, review_inputs, review_lenses, review_model, review_placeholder, review_schema
from .canonical import canonical_bytes, sha256_hex
from .drawing_codes import OTHER_CODES, drawing_finding
from .ledger_store import empty_skeleton

#: ``path`` 未给时，各 kind 的默认工作稿（仍要求落在项目根内、读得到字节）。
_DEFAULT_PATH = {
    "prd": "prd/{id}.md",
    "arch": "arch/{id}.md",
    "drawing": "drawings/{id}.md",
    "milestones": "docs/MILESTONES.draft.md",
}

def document_run(args, root, raw, channel, path_for):
    """Build and execute a candidate review. The CLI owns all publication."""
    if review_channel.legacy_config_present(root):
        legacy, _, error = review_channel._read_json(root / review_channel.CONFIG_NAME)
        if error:
            return {}, [review_schema.finding(error[0], "/channel/reuse", error[1])], {}, {}
        if problems := review_channel.config_findings(legacy):
            refusal = review_channel._findings_refusal(problems)
            return {}, [review_schema.finding(refusal["code"], "/channel/reuse", refusal["message"])], {}, {}
    path = Path(args.artifact).absolute()
    relative = path.relative_to(root).as_posix() if path.is_relative_to(root) else ""
    if not relative or path_for(root, relative).resolve() != path:
        inputs = {"ok": False, "findings": [review_schema.finding("E_CAPABILITY", "/artifact", "文档候选须位于项目根内")]}
    else:
        loader = review_inputs.prior_document_loader(root)
        inputs = review_checks.document_receipt_inputs(root, args.type, relative, raw,
                                                      prior_loader=loader)
    at = args.at or review_schema.AT_UNSPECIFIED
    if inputs["ok"] and not review_schema.is_offset_time(at):
        inputs = {**inputs, "ok": False, "findings": [review_schema.finding("E_FIELD_MISSING", "/at", "文档评审需要带时区的 --at")]}
    resolved = review_inputs.resolve_document_policy(review_model._events(root), inputs.get("artifact") or {}, args.at)
    config = agents_config.resolve(root, include_legacy=False)
    groups = config.review[args.type]
    if inputs["ok"] and not review_channel.legacy_config_present(root) and channel["probe"].get("config_sha256") != config.config_digest:
        inputs = {**inputs, "ok": False, "findings": [review_schema.finding("E_REVIEW_RECORD_STALE", "/channel", "探针后通道配置发生变化")]}
    try:
        result = doc_review.run_document_review(inputs, raw, groups, channel["probe"],
                                               execute=review_inputs.execute_document, request=channel_adapter.ExecRequest,
                                               author_channel=resolved.author, at=at)
    except review_lenses.LensError as exc:
        result = doc_review._early_input_failure([review_schema.finding("E_FIELD_MISSING", exc.path, exc.detail)], at)
    problems = list(result.findings)
    if not problems and (not result.ok or not result.report["reviewer"]["independence_declared"]):
        problems = [review_schema.finding(result.code or "E_REVIEW_RECORD_STALE", "/reviewer", result.report["brief"])]
    if not problems:
        try:
            if path_for(root, relative).read_bytes() != raw:
                problems = [review_schema.finding("E_REVIEW_RECORD_STALE", "/artifact", "评审执行期间候选字节发生变化")]
        except (OSError, review_lenses.LensError) as exc:
            problems = [review_schema.finding("E_REVIEW_RECORD_STALE", "/artifact", f"评审执行后候选不可复读：{exc}")]
    return result.report, problems, result.files, review_inputs.document_failures(result, channel, problems, schema=doc_review.FAILURE_SCHEMA)


class GateInputsUnreadable(Exception):
    """``pins`` / ``scope`` 的零参函数读不到事实：转成失败 findings，不猜空集合。"""

    def __init__(self, findings: list[dict[str, str]]) -> None:
        super().__init__(findings[0]["message"] if findings else "注册门输入读不到")
        self.findings = findings


def _resolve(value: Any) -> Any:
    """值或零参函数 → 值；``scope`` 的差集要读上一版快照，只在 ``@2`` 路径求值。"""
    return value() if callable(value) else value


def _target_path(
    root: str | Path, kind: str, artifact_id: str, path: Any,
) -> Path | None:
    """被签对象的路径：显式 ``path`` 优先，否则按 kind 的默认工作稿。"""
    if path is not None:
        return Path(path)
    pattern = _DEFAULT_PATH.get(kind)
    if pattern is None:
        return None
    return Path(root) / pattern.format(id=artifact_id)


def _artifact(
    root: str | Path, *, kind: str, artifact_id: str, revision: int,
    path: Any, snapshot: Any, scope: Any,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """本次注册对象的独立 artifact：字节哈希 + 仓库相对路径 + 机器块 scope。

    ``snapshot`` 是调用方在注册入口**首次读入**的字节：提交的机器块与门核的字节
    必须是同一份，不在门里再读一次盘。没有快照的直接调用才读 ``path``。它也可以是
    零参函数（只有机器块的只读检查用它在 ``@2`` 路径读并核对注册路径字节）。
    """
    target = _target_path(root, kind, artifact_id, path)
    if target is None:
        return None, [review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/artifact/kind",
            f"未知制品 kind {kind!r}：没有默认工作稿，拿不到被签对象的字节",
        )]
    raw = _resolve(snapshot)
    if raw is None:
        try:
            raw = target.read_bytes()
        except OSError as exc:
            return None, [review_schema.finding(
                "E_FIELD_MISSING", "/artifact/path",
                f"读不到被签对象 {target}（{exc}）：没有独立字节就核对不了 @2 报告，"
                "判不了即拒",
            )]
    try:
        relative = target.resolve().relative_to(Path(root).resolve()).as_posix()
    except (OSError, ValueError):
        # 根外路径不能回退成 basename：那会让门去核仓库里的同名文件，而不是本次
        # 注册对象。拿不到仓库相对路径就判不了绑定，fail-closed。
        return None, [review_schema.finding(
            "E_FIELD_MISSING", "/artifact/path",
            f"被签对象 {target} 不在项目根 {Path(root)} 之内：拿不到仓库相对路径，"
            "无法把 @2 报告绑到本次注册的字节，判不了即拒",
        )]
    view: dict[str, Any] = {
        "kind": kind, "id": artifact_id, "rev": revision, "label": target.name,
        "path": relative, "sha256": hashlib.sha256(raw).hexdigest(), "bytes_len": len(raw),
    }
    scope_value = _resolve(scope)
    if scope_value is not None:
        view["scope"] = scope_value
    return view, []


def gate(
    root: str | Path, *, kind: str, artifact_id: str, revision: int,
    digest: str | None = None, path: str | Path | None = None, snapshot: Any = None,
    pins: Any = None, scope: Any = None, pin_only: bool = False, now: str | None = None,
    legacy_fix: str = "", events: Any = None, proof_out: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """注册门的唯一入口：``@2`` 走 ``review_checks.gates``，其余走 legacy 记录。

    返回失败 findings 列表；空列表表示放行。``pins`` / ``scope`` 可以是值或零参函数
    （见模块 docstring）；``now`` 透传给门（豁免有效期用，调用方注入，不取墙钟）。
    ``pin_only`` 透传调用方已核实的纯重钉结论。
    ``legacy_fix`` 只装饰 **legacy** 分支的 findings（里程碑门历来为每条拒绝附
    ``fix:`` 行）；``@2`` findings 保持 gate 的原样形状，不掺入调用方的 fix。
    """
    report_path = review_placeholder.review_path(root, artifact_id, revision)
    raw, report, report_present = b"", None, True
    try:
        raw = report_path.read_bytes()
        report = json.loads(raw.decode("utf-8"))
    except FileNotFoundError:
        report_present = False
    except (OSError, ValueError):
        pass
    if not (isinstance(report, dict) and report.get("schema") == review_schema.SCHEMA):
        if not empty_skeleton(root):
            if problems := review_checks.document_policy_findings(root, kind, now, events=events):
                return problems
        res = _legacy(root, kind=kind, artifact_id=artifact_id, revision=revision, digest=digest, legacy_fix=legacy_fix,
                      review_snapshot=(report_present, report))
        if proof_out is not None and not res:
            proof_out.update({"mode": "legacy", "report_sha256": hashlib.sha256(raw).hexdigest() if raw else None, "report_bytes_len": len(raw), "waived_blocking": []})
        return res
    try:
        required_pins = _resolve(pins)
        artifact, problems = _artifact(root, kind=kind, artifact_id=artifact_id, revision=revision, path=path, snapshot=snapshot, scope=scope)
    except GateInputsUnreadable as exc:
        return [dict(item) for item in exc.findings]
    if artifact is None:
        return problems
    gate_kw = {"proof_out": proof_out} if proof_out is not None else {}
    verdict = review_checks.gates(
        root, report=report, artifact=artifact, required_pins=required_pins,
        pin_only=pin_only, now=now, events=events, **gate_kw,
    )["registration"]
    if verdict["verdict"] in review_schema.PASSING_CONCLUSIONS:
        if proof_out is not None:
            proof_out.update({"mode": "review@2", "report_sha256": hashlib.sha256(raw).hexdigest(), "report_bytes_len": len(raw), "artifact_sha256": artifact["sha256"], "artifact_bytes_len": artifact["bytes_len"]})
        return []
    return [{key: value for key, value in item.items() if key != "fix"} for item in verdict["findings"]]


def _legacy(
    root: str | Path, *, kind: str, artifact_id: str, revision: int,
    digest: str | None, legacy_fix: str = "", review_snapshot: tuple[bool, Any] | None = None,
) -> list[dict[str, str]]:
    """历史路径：占位或 legacy 评审记录，与 ``require_record`` 逐字一致。"""
    if digest is None:
        findings = [review_schema.finding(
            "E_FIELD_MISSING", "/artifact/hash",
            "legacy 注册门需要本次制品的注册 hash（digest）："
            "判不了占位/记录指向的是不是这一版，判不了即拒",
        )]
    else:
        findings = [
            dict(item) for item in review_placeholder.require_record(
                root, kind=kind, artifact_id=artifact_id, revision=revision, digest=digest,
                review_snapshot=review_snapshot,
            )
        ]
    if legacy_fix:
        return [{**item, "fix": legacy_fix} for item in findings]
    return findings


__all__ = ["GateInputsUnreadable", "gate"]


def _hex64(val: Any) -> bool:
    return isinstance(val, str) and len(val) == 64 and all(c in "0123456789abcdef" for c in val)


def policy_snapshot(events: Sequence[Mapping[str, Any]], kind: str, artifact_id: str, revision: int, snap_sha: str | None, claimed_exec: str | None, at: str) -> dict[str, Any]:
    res = review_inputs.resolve_document_policy(events, {"kind": kind, "id": artifact_id, "rev": revision, "sha256": snap_sha or ""}, at, claimed_exec=claimed_exec)
    return {"applies": res.applies, "required": res.required, "require_native": res.require_native, "need_exec": res.need_exec,
            "trusted_exec": res.trusted_exec, "author": [res.author.get("provider"), res.author.get("model")] if isinstance(res.author, Mapping) else None}


def proof_fp(proof: Mapping[str, Any]) -> str:
    return sha256_hex(canonical_bytes(ledger_time_view.thaw_value(proof)))


def build_receipt_proof(mode_tag: str, gate_proof: Mapping[str, Any], snap_sha: str, snap_len: int, digest: str) -> tuple[str | None, str, dict[str, Any] | None]:
    if mode_tag != "gate":
        return None, mode_tag, {"mode": mode_tag, "snap_sha": snap_sha, "digest": digest, "report_sha256": None, "report_bytes_len": 0, "doc_receipt": None, "policy": None, "waived_blocking": []}
    if gate_proof.get("mode") == "review@2":
        if gate_proof.get("artifact_sha256") != snap_sha or gate_proof.get("artifact_bytes_len") != snap_len or not _hex64(gate_proof.get("report_sha256")):
            return None, "review@2", None
        return gate_proof.get("claimed_exec"), "review@2", {"mode": "review@2", "snap_sha": snap_sha, "digest": digest, "report_sha256": gate_proof["report_sha256"], "report_bytes_len": gate_proof.get("report_bytes_len"), "doc_receipt": gate_proof.get("doc_receipt"), "policy": gate_proof.get("policy"), "waived_blocking": list(gate_proof.get("waived_blocking") or ())}
    if gate_proof.get("mode") == "legacy":
        return None, "legacy", {"mode": "legacy", "snap_sha": snap_sha, "digest": digest, "report_sha256": gate_proof.get("report_sha256"), "report_bytes_len": gate_proof.get("report_bytes_len", 0), "doc_receipt": None, "policy": None, "waived_blocking": []}
    return None, "", None


def verify_receipt_proof(proof: Mapping[str, Any], *, pmode: str, snap_sha: str | None, cexec: str | None, digest: str, pfp: str, cur_pol: dict[str, Any], at: str) -> bool:
    if proof_fp(proof) != pfp or proof.get("mode") != pmode or proof.get("snap_sha") != snap_sha or proof.get("digest") != digest:
        return False
    if pmode == "review@2":
        doc_rec = proof.get("doc_receipt")
        if proof.get("policy") != ledger_time_view.freeze_value(cur_pol) or not _hex64(proof.get("report_sha256")) or (doc_rec is not None and (not isinstance(doc_rec, Mapping) or doc_rec.get("exec_sha256") != cexec)):
            return False
        if cur_pol["need_exec"] and (not isinstance(doc_rec, Mapping) or not _hex64(doc_rec.get("sha256")) or type(doc_rec.get("bytes_len")) is not int or not _hex64(doc_rec.get("exec_sha256")) or type(doc_rec.get("exec_bytes_len")) is not int):
            return False
    waived = proof.get("waived_blocking")
    if not isinstance(waived, (tuple, list)):
        return False
    for it in waived:
        if not isinstance(it, Mapping) or it.get("status") != "waived" or not isinstance(w := it.get("waiver"), Mapping):
            return False
        if not set(w).issubset({"authorization", "expires_at", "reason"}) or not isinstance(w.get("expires_at"), str):
            return False
        if ("authorization" in w and review_debt._waiver_problem(dict(w))) or not review_debt.waiver_active(it, now=at):
            return False
    return True


def dedupe_findings(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    """同一个 (code, path, message) 只留一条：多个检查器会覆盖同一事实。"""
    seen: set[tuple[str, str, str]] = set()
    result: list[dict[str, str]] = []
    for item in findings:
        key = (item.get("code", ""), item.get("path", ""), item.get("message", ""))
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def prd_review_scope(block: dict[str, Any]) -> dict[str, list[str]]:
    """本次注册 PRD 的独立范围：自己的 REQ / AC 集合（不由报告 coverage 自证）。"""
    requirements = [
        item.get("req_id") for item in block.get("requirements") or []
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    ]
    acceptance = [
        item.get("ac_id") for item in block.get("acceptance") or []
        if isinstance(item, dict) and isinstance(item.get("ac_id"), str)
    ]
    return {
        "anchors": [],
        "req_refs": requirements,
        "ac_refs": acceptance,
        "tasks": [],
    }


def arch_fixture_findings(effective: bool) -> list[dict[str, str]]:
    """Expose every use of the ARCH fixture flag as a warning or a refusal."""
    if not effective:
        return [drawing_finding("W_ARCH_PRE_EFFECTIVE_FIXTURE", "/review", "生效前夹具通道")]
    code = "E_REVIEW_RECORD_MISSING"
    return [{**arch_schema.finding(code, "/review", "文档评审已生效，ARCH 注册必须核验收据"), "fix": OTHER_CODES[code]["fix"]}]


def arch_draft_bytes(raw: bytes, block: dict[str, Any]) -> bytes:
    """Bind the captured draft to the ARCH content being registered."""
    try:
        draft, findings = arch_schema.parse(raw.decode("utf-8"))
        if draft is not None and not findings and arch_schema.content_digest(draft) == arch_schema.content_digest(block):
            return raw
    except ValueError as exc:
        raise GateInputsUnreadable([review_schema.finding("E_REVIEW_RECORD_STALE", "/artifact/path", str(exc))]) from exc
    raise GateInputsUnreadable([review_schema.finding(
        "E_REVIEW_RECORD_STALE", "/artifact/path", "被评 ARCH 草稿与已签待注册的机器块不一致",
    )])


def drawing_review_pins(block: dict[str, Any]) -> list[dict[str, Any]]:
    """本图声明的必需上游 pin：顶层 ``prd`` + ``architecture.arch``。"""
    from .drawing_schema import arch_of, is_dict

    pins: list[dict[str, Any]] = []
    if is_dict(prd := block.get("prd")):
        pins.append({"kind": "prd", "id": prd.get("id"), "rev": prd.get("rev"), "hash": prd.get("hash")})
    if is_dict(arch := arch_of(block).get("arch")):
        pins.append({
            "kind": "arch", "id": arch.get("arch_id", arch.get("id")),
            "rev": arch.get("revision", arch.get("rev")), "hash": arch.get("hash"),
        })
    return pins


_ARCH_FIXTURE_COMMAND = re.compile(
    r"""(?:\bcodist\.arch\b|\barch\.py\b|\barch\.main\(|^[ \t]*arch\b)[\s'",`\\[(]+register\b"""
    r"""(?:[^\r\n;|]|\n(?<=[\\`]\n)|\n(?=[ \t]*['"]))*?"""
    r"""(?<![\w\[-])--no-placeholder(?![\w-])""", re.MULTILINE
)
_COMMAND_FILE_SUFFIXES = {".py", ".sh", ".ps1", ".bat", ".cmd", ".md", ".rst", ".txt", ".yaml", ".yml", ".toml", ".json"}


def check_arch_fixture_commands(root: Path, events, at: str) -> str:
    """Warn about repository commands still using the pre-cutover ARCH fixture option."""
    if not review_inputs.document_review_effective(events, kind="arch", at=at):
        return "文档评审尚未生效"
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
             ".", ":(exclude)tests", ":(exclude)ledger", ":(exclude)run"],
            cwd=root, capture_output=True, timeout=10,
        )
    except subprocess.TimeoutExpired as exc:
        raise OSError("git ls-files 枚举仓库命令超时") from exc
    if result.returncode:
        raise OSError("git ls-files 无法枚举待检查的仓库命令")
    offenders = []
    for relative in sorted(set(result.stdout.decode("utf-8").split("\0"))):
        if Path(relative).suffix.lower() not in _COMMAND_FILE_SUFFIXES:
            continue
        path = review_inputs._safe_repo_file(root, relative)
        if path is None:
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        offenders.extend(f"{relative}:{source.count(chr(10), 0, match.start()) + 1}"
                         for match in _ARCH_FIXTURE_COMMAND.finditer(source))
    if offenders:
        return f"WARN {'、'.join(offenders)}；fix: {OTHER_CODES['E_REVIEW_RECORD_MISSING']['fix']}"
    return "未发现生效期内的 ARCH 夹具命令"
