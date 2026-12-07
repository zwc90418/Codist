"""DRW-0056/T01: shared read-only review transport seam tests (offline native runner stub).

传输前置测试：本阶段仅通过原生适配器 runner 接缝证明共享只读传输（选组、只读执行、
候选答卷限量交付、回退、真实退出记录、无退出码记 null、模拟通道与真实尝试分离）；
四类文档端到端 CLI 与真实注册门由 T03 扩展并验收，不以 T01 绿灯冒充四类已审。
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import inspect
import io
import json
import os
import re
import subprocess
import tempfile
import tokenize
import unittest
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest.mock import Mock, patch

from codist import (
    arch_schema, canonical, channel_adapter, declarations, doc_delta, doc_facts,
    doc_materials, doc_review,
    drawing_registry, milestones, review, review_channel, review_checks, review_inputs,
    review_lenses, review_model, review_placeholder, review_record_gate,
    review_rubric, review_schema, review_transport,
)
from codist.ledger_store import Ledger
from tests.review_fakes import baseline_answer
from tests.registration_support import fixture_append


def _read_prompt_text(prompt_file: Path) -> str:
    raw = prompt_file.read_text(encoding="utf-8")
    try:
        envelope = json.loads(raw)
    except ValueError:
        return raw
    if (isinstance(envelope, dict) and envelope.get("event") == "user"
            and isinstance(envelope.get("message"), dict)
            and envelope["message"].get("role") == "user"
            and isinstance(envelope["message"].get("content"), str)):
        return envelope["message"]["content"]
    return raw


def _extract_request_hash(prompt_file: Path) -> str:
    match = re.search(r'"request_hash":"([a-f0-9]{64})"', _read_prompt_text(prompt_file))
    assert match is not None, "native prompt missing request_hash receipt instruction"
    return match.group(1)


def _imported_modules(source: str) -> set[str]:
    tree = ast.parse(source)
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                mods.add(node.module)
            mods.update(alias.name for alias in node.names)
    return mods


def _decode_doc_json(raw: bytes) -> tuple[dict | None, str]:
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError) as exc:
        return None, f"invalid JSON: {exc}"
    if not isinstance(obj, dict) or not isinstance(obj.get("doc_type"), str) or not isinstance(obj.get("items"), list):
        return None, "missing doc_type or items"
    return obj, ""


#: R33 结构判定用的源文件根（测试自身只读源码，不导入被测模块的私有实现）。
_SRC_CODIST = Path(__file__).resolve().parents[1] / "src" / "codist"
#: 事实层/证明层模块：整模块禁止的读盘出口与能力参数。
_FACT_MODULES = ("doc_facts", "doc_delta")
_IO_CALLS = frozenset({
    "open", "read_text", "read_bytes", "readlines", "exists", "is_file", "is_dir",
    "glob", "rglob", "iterdir", "stat", "readlink",
})
_CAPABILITY_PARAMS = frozenset({"root", "root_path", "reader", "file_reader", "session", "store", "ledger"})


def _source_tree(module: str) -> ast.Module:
    path = _SRC_CODIST / f"{module}.py"
    assert path.is_file(), f"缺少模块 {path}"
    return ast.parse(path.read_text(encoding="utf-8"))


def _dotted(node: ast.AST) -> str:
    """把 ``a.b.c`` / ``a().b`` 形状的调用目标折成可比较的点号名（取最后两段）。"""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return _dotted(node.func)
    return ""


def _iter_functions(tree: ast.AST):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node


def _called_names(tree: ast.AST) -> set[str]:
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            out.add(_dotted(node.func))
    return out


def _is_disk_call(call: str, names: frozenset[str] | set[str]) -> bool:
    """``names`` 里的名字只有「裸名」或 ``review_store.x`` 才算读盘出口。

    ``operation.registered_revisions``／``session.read_once`` 是会话方法：会话本身就是
    R33 指定的唯一取数权，按最后一段匹配会把合规路径误判成绕过。
    """
    if call in names:
        return True
    head, _, tail = call.rpartition(".")
    return bool(head) and head == "review_store" and tail in names


def _local_functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}

def _reachable_functions(tree: ast.Module, entries: tuple[str, ...]) -> dict[str, ast.FunctionDef]:
    """按模块内 ``Name(...)`` 调用闭包追可达函数（生产图不是对象图，只看名字）。"""
    pool = _local_functions(tree)
    seen: set[str] = set()
    stack = [name for name in entries if name in pool]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        for call in _called_names(pool[name]).intersection(pool):
            if call not in seen:
                stack.append(call)
    return {name: pool[name] for name in sorted(seen)}


def _module_imports(module: str) -> set[str]:
    """本仓模块级与函数内 ``from .doc_x import ...`` 的本地依赖（含局部 import）。"""
    tree = _source_tree(module)
    edges: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level and node.module:
                edges.add(node.module.split(".")[0])
            elif node.module and node.module.startswith("codist."):
                edges.add(node.module.split(".")[1])
    return edges


def _production_graph(modules: tuple[str, ...]) -> dict[str, set[str]]:
    return {module: _module_imports(module) for module in modules}


def _ifexp_depth(node: ast.AST) -> int:
    """条件表达式嵌套深度（同一语句里 ``a if x else (b if y else c)`` 记 2）。"""
    if isinstance(node, ast.IfExp):
        return 1 + max(_ifexp_depth(node.body), _ifexp_depth(node.orelse))
    children = [child for child in ast.iter_child_nodes(node) if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))]
    return max((_ifexp_depth(child) for child in children), default=0)


def _strongly_connected(graph: dict[str, set[str]]) -> list[list[str]]:
    """Tarjan SCC（只看图内节点）。"""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    out: list[list[str]] = []
    counter = [0]

    def visit(node: str) -> None:
        index[node] = low[node] = counter[0]
        counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        for nxt in sorted(graph.get(node, ())):
            if nxt not in graph:
                continue
            if nxt not in index:
                visit(nxt)
                low[node] = min(low[node], low[nxt])
            elif nxt in on_stack:
                low[node] = min(low[node], index[nxt])
        if low[node] == index[node]:
            group: list[str] = []
            while True:
                top = stack.pop()
                on_stack.discard(top)
                group.append(top)
                if top == node:
                    break
            out.append(sorted(group))

    for node in sorted(graph):
        if node not in index:
            visit(node)
    return out


@contextlib.contextmanager
def _read_counter():
    """统计 ``Path.open/read_bytes/read_text`` 的物理读取次数（按解析后的绝对路径）。"""
    counts: dict[Path, int] = {}
    orig_open, orig_read_bytes, orig_read_text = Path.open, Path.read_bytes, Path.read_text
    depth = [0]

    def _touch(target: Path) -> Path:
        resolved = Path(target).resolve()
        counts[resolved] = counts.get(resolved, 0) + 1
        return resolved

    def _open(p_self: Path, *args, **kwargs):
        mode = kwargs.get("mode", args[0] if args else "r")
        if depth[0] == 0 and mode in ("r", "rb", "rt"):
            _touch(p_self)
        return orig_open(p_self, *args, **kwargs)

    def _read_bytes(p_self: Path) -> bytes:
        _touch(p_self)
        depth[0] += 1
        try:
            return orig_read_bytes(p_self)
        finally:
            depth[0] -= 1

    def _read_text(p_self: Path, *args, **kwargs) -> str:
        _touch(p_self)
        depth[0] += 1
        try:
            return orig_read_text(p_self, *args, **kwargs)
        finally:
            depth[0] -= 1

    with patch.multiple(Path, open=_open, read_bytes=_read_bytes, read_text=_read_text):
        yield counts


class DocReviewRun(unittest.TestCase):
    """DRW-0056/T01 共享只读传输接缝测试（传输前置，端到端由 T03 验证）。"""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

    _REVIEW_AT = "2026-12-01T12:00:00+08:00"
    _GATE_AT = "2026-12-01T12:05:00+08:00"
    _AUTHOR = {"provider": "worker-vendor", "model": "worker-model"}

    def _host_event(self, root, scope, at):
        Ledger(root).append(
            "operator.override", {"role": "supervisor", "id": "fixture-supervisor"},
            {"kind": "review", "id": "document-review"},
            {"scope": scope, "reason": "offline document review fixture", "capability_ref": "PRD-0001#REQ-209"}, at=at,
        )

    def _bind_doc(self, root, artifact, *, author=None, digest=None, at=None):
        scope = {"kind": review_inputs.DOC_HOST_SCOPE, "artifact": artifact,
                 **(author if author is not None else self._AUTHOR)}
        if digest is not None:
            scope["exec_sha256"] = digest
        self._host_event(root, scope, at or self._REVIEW_AT)

    def _cli_prd(self, name, *, author=None):
        root = self._fresh_root(name)
        reqs, acs = self._sample_reqs_acs()
        path = "prd/PRD-0001.md"
        raw = self._write_doc(root, path, self._prd_md(1, reqs, acs))
        inputs = review_checks.document_receipt_inputs(root, "prd", path, raw)
        self.assertTrue(inputs["ok"], inputs["findings"])
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-12-01T11:00:00+08:00")
        if author != {}:
            self._bind_doc(root, inputs["artifact"], author=author)
        return root, path, inputs

    def _cli_candidate(self, root, path, inputs, make_answer, *, plan=(0,), groups=None):
        kind, artifact = inputs["artifact"]["kind"], inputs["artifact"]
        target = f"reviews/{artifact['id']}.rev{artifact['rev']}.review.json"
        groups = self._groups()[:len(plan)] if groups is None else groups
        config = {kind: [{k: v for k, v in group.items() if k != "project"} for group in groups]}
        self._write_doc(root, ".codist/agents.json", json.dumps({"review": config}))
        home = root / "empty-home"
        home.mkdir(exist_ok=True)
        bin_dir = root / "runner-bin"
        bin_dir.mkdir(exist_ok=True)
        for name in ("codex", "agy"):
            stub = bin_dir / (name + (".exe" if os.name == "nt" else ""))
            stub.touch()
            stub.chmod(0o755)
        prompts, requests = [], []

        def runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            prompt = _read_prompt_text(prompt_file)
            request_hash = _extract_request_hash(prompt_file)
            self.assertEqual(cwd, root)
            self.assertIn("--sandbox", argv)
            if argv[0] == "codex":
                self.assertIn("--ephemeral", argv)
                self.assertEqual(argv[argv.index("--sandbox") + 1], "read-only")
            else:
                self.assertEqual(argv[argv.index("--mode") + 1], "plan")
            diagnostic = "ASSIGNED_KEYS:" not in prompt
            if not diagnostic:
                operation = plan[len(prompts)]
                prompts.append(prompt)
                requests.append(request_hash)
                if operation == "launch":
                    raise FileNotFoundError("offline launch failure")
                if operation == "timeout":
                    raise subprocess.TimeoutExpired(argv, timeout)
            else:
                operation = 0
            answer = {"probe": True} if diagnostic or operation == "probe" else make_answer(prompt)
            if operation in ("empty", "unbound"):
                answer = None if operation == "empty" else answer
            request_hash = "f" * 64 if operation == "unbound" else request_hash
            stderr.write_bytes(b"")
            if argv[0] == "codex":
                records = [{"type": "turn.completed"}]
                if answer is not None:
                    envelope = json.dumps({"request_hash": request_hash, "result": answer}, ensure_ascii=False)
                    records.insert(0, {"type": "item.completed", "item": {"type": "agent_message", "text": envelope}})
            else:
                records = [{"event": "result", "result": {"status": "SUCCESS",
                            "response": json.dumps(answer, ensure_ascii=False) if answer is not None else "",
                            "structured_output": {"request_hash": request_hash, "state": "succeeded"}}}]
            stdout.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
            return channel_adapter.ProcessResult(operation if type(operation) is int else 0)

        output, error = io.StringIO(), io.StringIO()
        old = Path.cwd()
        try:
            os.chdir(root)
            with (
                patch.dict(os.environ, {"CODIST_HOME": str(home), "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]}),
                patch.object(channel_adapter._default, "_runner", runner),
                contextlib.redirect_stdout(output),
                contextlib.redirect_stderr(error),
            ):
                code = review.main(["run", "--type", kind, "--artifact", path, "--root", str(root),
                                    "--report", target, "--at", self._REVIEW_AT, "--json"])
        finally:
            os.chdir(old)
        return code, output.getvalue(), error.getvalue(), root / target, prompts, requests

    def _cli_gate(self, root, inputs, *, now=None):
        artifact = inputs["artifact"]
        return review_record_gate.gate(root, kind=artifact["kind"], artifact_id=artifact["id"],
                                       revision=artifact["rev"], path=root / artifact["path"],
                                       pins=inputs["pins"], scope=inputs["scope"], now=now or self._GATE_AT)

    def _cli_receipts(self, root, formal):
        report = json.loads(formal.read_bytes())
        ref = report["input"]["doc_receipt"]
        execution = (root / ref["exec_path"]).read_bytes()
        self.assertEqual(canonical.sha256_hex(execution), ref["exec_sha256"])
        return report, ref, json.loads(execution)

    def _cli_failures(self, root):
        return [json.loads(path.read_bytes()) for path in sorted((root / "reviews/attempts").glob("*.fail.json"))]

    def test_r3_registration_stops_on_authoritative_rebuild_failure(self):
        root, path, inputs = self._cli_prd("rebuild-stale")
        code, _, err, formal, _, _ = self._cli_candidate(
            root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()))
        self.assertEqual(code, 0, err)
        report, ref, _ = self._cli_receipts(root, formal)
        self._bind_doc(root, inputs["artifact"], digest=ref["exec_sha256"])
        self.assertEqual(self._cli_gate(root, inputs), [])
        failure = review_schema.finding("E_REVIEW_RECORD_STALE", "/input/prior", "权威重建失败")
        with (
            patch.object(review_checks, "document_receipt_inputs", return_value={
                "ok": False, "code": failure["code"], "findings": [failure],
            }) as rebuild,
            patch.object(review_checks, "verify_document_receipt", wraps=review_checks.verify_document_receipt) as replay,
            patch.object(review_checks, "seal_prior_bytes", wraps=review_checks.seal_prior_bytes) as seal,
        ):
            gates = review_checks.gates(
                root, report=report, artifact={**inputs["artifact"], "scope": inputs["scope"]},
                required_pins=inputs["pins"], now=self._GATE_AT,
            )
        registration = gates["registration"]
        self.assertNotEqual(registration["verdict"], "pass", registration)
        self.assertIn((failure["code"], failure["path"], failure["message"]),
                      [(f["code"], f["path"], f["message"]) for f in registration["findings"]])
        rebuild.assert_called_once()
        replay.assert_not_called()
        seal.assert_not_called()

    def test_r3_prior_native_policy_precedes_read_capability(self):
        for variant in ("native", "missing-receipt-hash", "custom-declared", "pre-cutover"):
            with self.subTest(variant=variant):
                root, inputs, report, files, digest, reqs, acs = self._policy_prd_evidence(
                    variant, "missing-receipt-hash" if variant == "pre-cutover" else variant,
                )
                path = inputs["artifact"]["path"]
                cutover = "13:00" if variant == "pre-cutover" else "09:00"
                self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, f"2026-12-01T{cutover}:00+08:00")
                for relative, data in files.items():
                    self._write_doc(root, relative, data.decode("utf-8"))
                self._write_doc(root, "reviews/PRD-0001.rev1.review.json", canonical.canonical_bytes(report).decode("utf-8"))
                self._bind_doc(root, inputs["artifact"], digest=digest)
                self._register_prd(root, 1, reqs, acs, at=self._GATE_AT)
                changed = [reqs[0], {**reqs[1], "statement": "新版需求"}]
                raw2 = self._write_doc(root, path, self._prd_md(2, changed, acs))
                loader = review_inputs.prior_document_loader(root)
                explicit = {}
                if variant == "pre-cutover":
                    auto = review_checks.document_receipt_inputs(root, "prd", path, raw2, prior_loader=loader)
                    self.assertFalse(auto["prior_check"]["supplied"])
                    explicit = {"prior_report": report, "prior_file_reader": files.__getitem__,
                                "prior_trusted_exec_sha256": digest, "prior_author_channel": self._AUTHOR}
                issued = []
                original_seal = review_checks.seal_prior_bytes

                def observe_seal(**kwargs):
                    sealed = original_seal(**kwargs)
                    if isinstance(sealed, review_checks.SealedBytes):
                        issued.append(sealed.path)
                    return sealed

                with patch.object(review_checks, "seal_prior_bytes", side_effect=observe_seal):
                    delta = review_checks.document_receipt_inputs(
                        root, "prd", path, raw2, prior_loader=loader, **explicit,
                    )
                if variant in ("native", "pre-cutover"):
                    self.assertTrue(delta["prior_check"]["receipt_verified"], delta["findings"])
                    self.assertIn(("req_refs", "REQ-01"), delta["inherited"])
                    self.assertTrue(issued)
                else:
                    self.assertFalse(delta["prior_check"]["receipt_verified"], delta["findings"])
                    self.assertEqual(delta["inherited"], {})
                    self.assertEqual([(f["code"], f["path"]) for f in delta["prior_check"]["findings"]],
                                     [("E_REVIEW_RECORD_STALE", "/input/doc_receipt/exits/0")])
                    self.assertIn("原生新会话", delta["prior_check"]["findings"][0]["message"])
                    self.assertEqual(issued, [])

    def _policy_prd_evidence(self, name, variant="native"):
        root = self._fresh_root(name)
        reqs, acs = self._sample_reqs_acs()
        path = "prd/PRD-0001.md"
        raw = self._write_doc(root, path, self._prd_md(1, reqs, acs))
        inputs = review_checks.document_receipt_inputs(root, "prd", path, raw)
        groups = self._groups()[:1]
        adapter, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric()))
        bundle = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups), execute=adapter.execute,
            request=channel_adapter.ExecRequest, author_channel=self._AUTHOR, at=self._REVIEW_AT,
        )
        self.assertTrue(bundle.ok, bundle.findings)

        def edit(proof):
            if variant == "custom-declared":
                proof.update(channel="custom-cli", read_only="declared")

        def edit_exits(rows):
            if variant == "missing-receipt-hash":
                rows[0].pop("receipt_hash")
            edit(rows[0])

        def edit_receipt(receipt):
            edit_exits(receipt["exits"])
            edit(receipt["independence"]["reviewers"][0])
            edit(receipt["independence"]["reviewer"])

        def edit_execution(execution):
            edit_exits(execution["exits"])
            edit(execution["reviewers"][0])

        report, files, digest = self._r49_rebind(
            bundle, mutate_receipt=edit_receipt, mutate_exec=edit_execution,
            mutate_report=lambda report: edit(report["reviewer"]["channel"]), drop_raw=False,
        )
        return root, inputs, report, files, digest, reqs, acs

    def test_r4_e1_explicit_and_discovered_prior_enforce_same_cutover(self):
        for variant in ("missing-receipt-hash", "custom-declared"):
            with self.subTest(variant=variant):
                root, inputs, report, files, digest, reqs, acs = self._policy_prd_evidence(variant, variant)
                artifact = inputs["artifact"]
                self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-12-01T12:01:00+08:00")
                self._bind_doc(root, artifact, digest=digest, at="2026-12-01T12:02:00+08:00")
                self._register_prd(root, 1, reqs, acs, at="2026-12-01T12:03:00+08:00")
                for relative, data in files.items():
                    self._write_doc(root, relative, data.decode("utf-8"))
                self._write_doc(root, "reviews/PRD-0001.rev1.review.json", canonical.canonical_bytes(report).decode("utf-8"))
                path = artifact["path"]
                raw = self._write_doc(root, path, self._prd_md(2, [reqs[0], {**reqs[1], "statement": "新版需求"}], acs))
                explicit = {"prior_report": report, "prior_trusted_exec_sha256": digest, "prior_author_channel": self._AUTHOR}
                outcomes = []
                for kwargs in ({}, explicit, {**explicit, "prior_file_reader": files.__getitem__}):
                    with (
                        patch.object(review_checks, "read_prior_bytes", wraps=review_checks.read_prior_bytes) as read,
                    ):
                        loader = Mock(wraps=review_inputs.prior_document_loader(root))
                        result = review_checks.document_receipt_inputs(root, "prd", path, raw, prior_loader=loader, **kwargs)
                    prior = result["prior_check"]
                    self.assertFalse(prior["receipt_verified"], "前报不得签发读取凭据")
                    self.assertEqual(result["inherited"], {})
                    self.assertEqual([(f["code"], f["path"]) for f in prior["findings"]],
                                     [("E_REVIEW_RECORD_STALE", "/input/doc_receipt/exits/0")])
                    read.assert_not_called()
                    outcomes.append((prior, loader.call_count))
                self.assertEqual(outcomes, [(outcomes[0][0], 1)] * 3)

    def _r4_registration(self, root, inputs, report, files, digest, *, at=None, author=None):
        return review_checks.gates(
            root, report=report, artifact={**inputs["artifact"], "scope": inputs["scope"]},
            required_pins=inputs["pins"], now=at or self._REVIEW_AT, file_reader=files.__getitem__,
            trusted_exec_sha256=digest, author_channel=self._AUTHOR if author is None else author,
        )["registration"]

    def test_r4_e2_historical_receipt_keeps_legacy_exit_shape(self):
        root, inputs, report, files, digest, _, _ = self._policy_prd_evidence("historical", "missing-receipt-hash")
        self._bind_doc(root, inputs["artifact"], digest=digest, at="2026-12-01T11:00:00+08:00")
        self.assertEqual(self._r4_registration(root, inputs, report, files, digest)["verdict"], "pass")
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-12-01T13:00:00+08:00")
        result = self._r4_registration(root, inputs, report, files, digest)
        self.assertEqual(result["verdict"], "pass", result["findings"])

    def test_r4_e3_future_policy_cannot_clear_wrong_explicit_exec(self):
        root, inputs, report, files, digest, _, _ = self._policy_prd_evidence("future")
        self.assertNotEqual(digest, "f" * 64)
        baseline = self._r4_registration(root, inputs, report, files, "f" * 64)
        self.assertEqual([(f["code"], f["path"]) for f in baseline["findings"]],
                         [("E_REVIEW_RECORD_STALE", "/input/doc_receipt/exec")])
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-12-01T13:00:00+08:00")
        result = self._r4_registration(root, inputs, report, files, "f" * 64)
        self.assertEqual(result, baseline)

    def test_r4_e4_active_policy_uses_bound_native_receipt(self):
        root, inputs, report, files, digest, _, _ = self._policy_prd_evidence("active")
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-12-01T13:00:00+08:00")
        self._bind_doc(root, inputs["artifact"], digest=digest, at="2026-12-01T13:30:00+08:00")
        result = self._r4_registration(root, inputs, report, files, "f" * 64, at="2026-12-01T14:00:00+08:00",
                                       author=report["reviewer"]["channel"])
        self.assertEqual(result["verdict"], "pass", result["findings"])
        self.assertEqual(result["findings"], [])

    def _assert_r5_registration_stale(self, name, **gate_time):
        root, inputs, report, files, digest, _, _ = self._policy_prd_evidence(name)
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-11-14T10:00:00+08:00")
        result = review_checks.gates(
            root, report=report, artifact={**inputs["artifact"], "scope": inputs["scope"]},
            required_pins=inputs["pins"], file_reader=files.__getitem__,
            trusted_exec_sha256=digest, author_channel=self._AUTHOR, **gate_time,
        )["registration"]
        self.assertEqual(result["verdict"], "fail", "生效后仅有调用方绑定的收据必须拒绝")
        self.assertEqual([(f["code"], f["path"]) for f in result["findings"]],
                         [("E_REVIEW_RECORD_STALE", "/input/doc_receipt/exec")])

    def test_r5_f1_omitted_object_time_requires_ledger_binding(self):
        self._assert_r5_registration_stale("omitted-time")

    def test_r5_f2_invalid_object_time_requires_ledger_binding(self):
        self._assert_r5_registration_stale("invalid-time", now="bad")

    def test_r5_f3_naive_object_time_requires_ledger_binding(self):
        self._assert_r5_registration_stale("naive-time", now="2026-11-14T12:00:00")

    def test_r5_f4_future_object_time_requires_ledger_binding(self):
        self._assert_r5_registration_stale("future-time", now="2030-01-01T00:00:00+08:00")

    def test_r3_versioned_host_scope_checks_both_shapes(self):
        root = self._fresh_root("scope-shape")
        artifact = {"kind": "prd", "id": "PRD-0001", "rev": 1, "sha256": "a" * 64}
        digest = "b" * 64

        def resolve(project=root, candidate=artifact, at=self._GATE_AT):
            result = review_inputs.resolve_document_policy(
                Ledger(project).verified_events(), candidate, at, claimed_exec=digest,
            )
            return result.applies, result.author, result.trusted_exec

        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE, "at": self._REVIEW_AT}, self._REVIEW_AT)
        self.assertEqual(resolve(), (False, None, None))
        invalid = [{**artifact, "rev": value} for value in (True, "1", 0)]
        invalid.extend({k: v for k, v in artifact.items() if k != missing} for missing in artifact)
        for malformed in invalid:
            with self.subTest(artifact=malformed):
                bad_root = self._fresh_root("bad-binding")
                self._host_event(bad_root, {"kind": review_inputs.DOC_POLICY_SCOPE}, self._REVIEW_AT)
                self._bind_doc(bad_root, malformed, digest=digest)
                self.assertEqual(resolve(bad_root), (True, None, None))
        self._bind_doc(root, artifact, digest="bad")
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, self._GATE_AT)
        self.assertEqual(resolve(), (True, None, None))
        self._bind_doc(root, artifact, digest=digest, at=self._GATE_AT)
        self.assertEqual(resolve(candidate={**artifact, "rev": True}), (True, None, None))
        self.assertEqual(resolve(), (True, self._AUTHOR, digest))

    def test_r3_fallback_records_first_failure_when_candidate_disappears(self):
        root, path, inputs = self._cli_prd("fallback-unreadable")
        answer = self._clear_items_ans(self._prd_baseline_rubric())
        answers = []

        def remove_after_second_answer(prompt):
            answers.append(answer(prompt))
            if len(answers) == 2:
                (root / path).unlink()
            return answers[-1]

        code, output, err, formal, _, requests = self._cli_candidate(
            root, path, inputs, remove_after_second_answer, plan=(7, 0),
        )
        self.assertNotEqual(code, 0, err)
        self.assertFalse(formal.exists())
        self.assertEqual(len(requests), 2)
        attempts = [row for row in self._cli_failures(root) if row["attempt"] is not None]
        self.assertEqual(len(attempts), 1, "首败报告必须落盘")
        failed, = attempts
        self.assertEqual((failed["attempt"]["exit_code"], failed["attempt"]["request_hash"]), (7, requests[0]))
        overall, = [row for row in self._cli_failures(root) if row["attempt"] is None]
        finding, = json.loads(output)
        self.assertEqual((finding["code"], finding["path"]), ("E_REVIEW_RECORD_STALE", "/artifact"))
        self.assertEqual(overall["findings"], [finding])

    def test_r3_shard_failure_does_not_label_successful_attempt_failed(self):
        root, path, _ = self._cli_prd("shard-failure")
        reqs, acs = self._sample_reqs_acs()
        raw = self._write_doc(root, path, self._prd_md(1, reqs, acs, extra_prose="SHARD BODY\n" * 200))
        budget = 4600
        inputs = review_checks.document_receipt_inputs(root, "prd", path, raw, max_prompt_bytes=budget)
        answer = self._clear_items_ans(self._prd_baseline_rubric())
        groups = self._groups()[:1]
        adapter, _, _ = self._doc_adapter(lambda prompt: {} if "shard=2/" in prompt else answer(prompt))
        result = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups), execute=adapter.execute, request=channel_adapter.ExecRequest,
            author_channel=self._AUTHOR, at=self._REVIEW_AT, max_prompt_bytes=budget,
        )
        exits = result.receipt["exits"]
        self.assertEqual([(row["shard_index"], row["ok"]) for row in exits], [(1, True), (2, False)])
        failures = [json.loads(data) for data in review_inputs.document_failures(
            result, {}, list(result.findings), schema=doc_review.FAILURE_SCHEMA,
        ).values()]
        self.assertEqual([row["attempt"] for row in failures], [exits[1], None])
        self.assertEqual([(f["path"], f["message"]) for f in failures[0]["findings"]],
                         [("/shards/2", exits[1]["reason"])])
        self.assertEqual(failures[1]["findings"], list(result.findings))

    def _exercise_cli_document_types(self):
        root = self._fresh_root("formal-four-types")
        reqs, acs = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs, acs)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs))
        self._write_doc(root, "arch/ARCH-0001.md", self._arch_md(1, prd_pin, ["REQ-01", "REQ-02"]))
        impact = {"schema": "codist/arch-impact@1", "prd": self._pin_ref(prd_pin),
                  "arch": self._pin_ref(arch_pin), "level": "none", "reason": "fixture"}
        self._write_doc(root, "reviews/PRD-0001.rev1__ARCH-0001.rev1.impact.json", json.dumps(impact))
        task = self._make_task("T01", prd_pin, ["REQ-01"], ["AC-01", "AC-02"], title="cover M1")
        ms_path = "docs/MILESTONES.draft.md"
        prd_path = "prd/PRD-0002.md"
        ms_rows = [
            {"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "one", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "next", "after": ["M1"], "from_state": "one", "to_state": "two", "req_refs": ["REQ-02"]},
        ]
        arch_rubric, lines = self._arch_rubric_payload()
        for row in lines.values():
            row["focus"].sort()
        self._host_event(root, {"kind": review_inputs.DOC_POLICY_SCOPE}, "2026-12-01T11:00:00+08:00")

        def check(kind, path, content, answer, marker, *, bind_at=None):
            raw = self._write_doc(root, path, content)
            inputs = review_checks.document_receipt_inputs(root, kind, path, raw)
            self.assertTrue(inputs["ok"], inputs["findings"])
            self._bind_doc(root, inputs["artifact"], at=bind_at)
            code, output, err, formal, prompts, requests = self._cli_candidate(root, path, inputs, answer)
            self.assertEqual(code, 0, (err, output))
            self.assertTrue(any(marker in prompt and review_rubric.RUBRIC in prompt for prompt in prompts))
            report, ref, execution = self._cli_receipts(root, formal)
            self.assertTrue(report["reviewer"]["independence_declared"])
            self.assertEqual([row["exit_code"] for row in execution["exits"]], [0])
            self.assertEqual(execution["exits"][0]["request_hash"], requests[0])
            self.assertEqual(json.loads(output)["exec_sha256"], ref["exec_sha256"])
            self._bind_doc(root, inputs["artifact"], digest=ref["exec_sha256"], at=bind_at)
            self.assertEqual(self._cli_gate(root, inputs), [])
            return report, ref

        check("prd", prd_path, self._prd_md(1, reqs, acs).replace("PRD-0001", "PRD-0002"),
              self._clear_items_ans(self._prd_baseline_rubric()), "PRD-0002")
        check("arch", "arch/ARCH-0002.md", self._arch_md(1, prd_pin, ["REQ-01", "REQ-02"]).replace("ARCH-0001", "ARCH-0002"),
              self._clear_items_ans(arch_rubric, extra_cov={"lines": lines}), "ARCH-MARKER-REV1")
        check("drawing", "drawings/DRW-0001.md", self._drawing_md(1, prd_pin, arch_pin, [task]),
              self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01"])), "DRW-MARKER-DRW-0001-REV1")
        check("milestones", ms_path, self._milestones_md(prd_pin, arch_pin, [], ms_list=ms_rows),
              self._clear_items_ans(self._milestones_baseline_rubric()), "MS-MARKER-001")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = milestones.main(["confirm", ms_path, "--root", str(root), "--now", self._REVIEW_AT])
        self.assertEqual(code, 0, output.getvalue())
        m2_task = self._make_task("T01", prd_pin, ["REQ-02"], ["AC-02"], title="cover M2")
        m2_path = "drawings/DRW-0002.md"
        m2_drawing = self._drawing_md(1, prd_pin, arch_pin, [m2_task], drawing_id="DRW-0002")
        m2_raw = self._write_doc(root, m2_path, m2_drawing.replace('"milestone": "M1"', '"milestone": "M2"'))
        self._register_drawing(root, 1, m2_raw, drawing_id="DRW-0002")
        ms_rows[1]["to_state"] = "two-updated"
        advice = [{"drawing": "DRW-0002", "task": "T01", "action": "keep", "reason": "T01 covers REQ-02 and AC-02"}]
        delta = {"milestone": {"delta": {"to_state": "two-updated", "drawing_advice": advice}}}
        report, ref = check("milestones", ms_path, self._milestones_md(prd_pin, arch_pin, [], ms_list=ms_rows),
                            self._clear_items_ans(delta), "MS-MARKER-001")
        self.assertEqual((report["input"]["artifact"]["rev"], report["mode"]), (2, "delta"))
        self.assertEqual(json.loads((root / ref["path"]).read_bytes())["summary"]["inherited_count"], 1)

    def _groups(self) -> list[dict]:
        return [
            {
                "channel": "codex", "provider": "custom", "model": "gpt-6.2-astra",
                "effort": "high", "priority": 1, "timeout_s": 60,
                "project": str(self.tmp), "read_only": True,
            },
            {
                "channel": "agy", "provider": "google", "model": "gemini-4-carbon",
                "effort": "high", "priority": 2, "timeout_s": 60,
                "project": str(self.tmp), "read_only": True,
            },
            {
                "channel": "custom-cli", "provider": "local-cli", "model": "doc-cli-v1",
                "effort": "high", "priority": 3, "timeout_s": 60,
                "project": str(self.tmp), "argv": ["dummy-reviewer", "--read-only", "{prompt_file}", "{output_file}"],
            },
        ]

    def _probe_for(self, groups: list[dict], index: int = 0) -> dict:
        grp = groups[index]
        return {
            "actual_group_index": index,
            "actual_group": {
                "name": f"group-{index + 1}", "kind": grp["channel"],
                "provider": grp["provider"], "model": grp["model"],
                "effort": grp["effort"], "priority": grp["priority"], "timeout_s": grp["timeout_s"],
            },
        }

    def _exec_host(self, result: doc_review.DocReviewResult, author: dict) -> dict:
        path = result.report["input"]["doc_receipt"]["exec_path"]
        return {"trusted_exec_sha256": canonical.sha256_hex(result.files[path]), "author_channel": author}

    def _rebind_bundle_blob(self, ref: dict, data: bytes, *, prefix: str = "") -> str:
        digest = canonical.sha256_hex(data)
        path = re.sub(r"[0-9a-f]{64}\.json$", f"{digest}.json", ref[prefix + "path"])
        ref.update({prefix + "path": path, prefix + "sha256": digest, prefix + "bytes_len": len(data)})
        return path

    def test_four_document_types_execute_then_register(self) -> None:
        """C-01（传输前置，端到端由 T03 验证）：四类文档中性题面与既有 code 包装器共用只读传输与候选字节预算。"""
        self._exercise_cli_document_types()
        # 边界核对：公开入口不能通过未声明 plan 绕过只读校验；review_transport 不导入 channel_adapter/review_channel
        with self.assertRaises(TypeError):
            review_channel.readonly_transport(self._groups()[:1], self._probe_for(self._groups()[:1], 0), "p", _decode_doc_json, None, None, plan=[])  # type: ignore[call-arg]
        with self.assertRaises(TypeError):
            review_transport.run_readonly(self._groups()[:1], self._probe_for(self._groups()[:1], 0), "p", _decode_doc_json, None, None, plan=[])  # type: ignore[call-arg]
        imported = _imported_modules(Path(review_transport.__file__).read_text(encoding="utf-8"))
        self.assertTrue(all(bad not in name for name in imported for bad in ("channel_adapter", "review_channel")), imported)

        groups = self._groups()

        # 1) 四类文档中性题面 + 解码回调：原生 runner 收到只读参数与原题面，answer_sha256 严格绑定 raw
        for idx, doc_type in enumerate(("prd", "arch", "drawing", "milestones")):
            with self.subTest(doc_type=doc_type):
                marker = f"DOC-MARKER-{doc_type.upper()}-001"
                raw_prompt = f"文档评审（{doc_type}）：核对候选快照标记 {marker} 并输出 JSON。"
                expected_doc = {"doc_type": doc_type, "marker": marker, "items": [{"id": f"{doc_type}-1", "verdict": "ok"}]}
                seen_argv: list[tuple[str, ...]] = []
                seen_prompts: list[str] = []
                seen_requests: list[channel_adapter.ExecRequest] = []
                use_group_idx = 0 if idx % 2 == 0 else 1

                def doc_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None, _doc=expected_doc):
                    seen_argv.append(tuple(argv))
                    text = _read_prompt_text(prompt_file)
                    seen_prompts.append(text)
                    req_hash = _extract_request_hash(prompt_file)
                    stderr.write_bytes(b"")
                    if argv[0] == "codex":
                        receipt = json.dumps({"request_hash": req_hash, "result": _doc}, ensure_ascii=False)
                        stdout.write_text(
                            json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": receipt}}, ensure_ascii=False) + "\n"
                            '{"type":"turn.completed"}\n',
                            encoding="utf-8",
                        )
                    else:
                        stdout.write_text(
                            json.dumps({
                                "event": "result",
                                "result": {
                                    "status": "SUCCESS",
                                    "response": json.dumps(_doc, ensure_ascii=False),
                                    "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                                },
                            }, ensure_ascii=False) + "\n",
                            encoding="utf-8",
                        )
                    return channel_adapter.ProcessResult(0)

                adapter = channel_adapter.ChannelAdapter(runner=doc_runner)

                def spy_execute(group, req):
                    seen_requests.append(req)
                    return adapter.execute(group, req)

                res = review_channel.readonly_transport(
                    groups[:2], self._probe_for(groups[:2], use_group_idx),
                    raw_prompt, _decode_doc_json, spy_execute, channel_adapter.ExecRequest,
                )
                self.assertTrue(res.ok, res.summary)
                self.assertEqual(res.answer, expected_doc)
                self.assertIsNotNone(res.raw)
                self.assertEqual(len(seen_requests), 1)
                self.assertIs(seen_requests[0].read_only, True)
                self.assertEqual(seen_requests[0].prompt, raw_prompt)
                self.assertIn(marker, seen_prompts[0])
                if use_group_idx == 0:
                    self.assertIn("--sandbox", seen_argv[0])
                    self.assertEqual(seen_argv[0][seen_argv[0].index("--sandbox") + 1], "read-only")
                else:
                    self.assertIn("--mode", seen_argv[0])
                    self.assertEqual(seen_argv[0][seen_argv[0].index("--mode") + 1], "plan")
                    self.assertIn("--sandbox", seen_argv[0])
                self.assertEqual(len(res.attempts), 1)
                self.assertEqual(res.attempts[0].attempt, 1)
                self.assertEqual(res.attempts[0].exit_code, 0)
                self.assertTrue(res.attempts[0].ok)
                self.assertTrue(res.attempts[0].request_hash)
                assert res.raw is not None
                self.assertEqual(res.attempts[0].answer_sha256, hashlib.sha256(res.raw).hexdigest())

        # 2) answer_sha256 对规范化文本/字节解码器保持稳定，始终等于 sha256(res.raw)
        spaced_response = '  { "doc_type" : "prd" , "items" : [ ] }  '

        def spaced_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            req_hash = _extract_request_hash(prompt_file)
            stderr.write_bytes(b"")
            stdout.write_text(
                json.dumps({
                    "event": "result",
                    "result": {
                        "status": "SUCCESS", "response": spaced_response,
                        "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                    },
                }, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return channel_adapter.ProcessResult(0)

        norm_adapter = channel_adapter.ChannelAdapter(runner=spaced_runner)
        norm_res = review_channel.readonly_transport(
            [groups[1]], self._probe_for([groups[1]], 0), "normalize check",
            lambda raw: (json.dumps(json.loads(raw.decode("utf-8")), separators=(",", ":")), ""),
            norm_adapter.execute, channel_adapter.ExecRequest,
        )
        self.assertTrue(norm_res.ok, norm_res.summary)
        assert norm_res.raw is not None
        self.assertNotEqual(norm_res.answer.encode("utf-8"), norm_res.raw)
        self.assertEqual(norm_res.attempts[0].answer_sha256, hashlib.sha256(norm_res.raw).hexdigest())

        # 3) 候选答卷预算（decode 前上限）：超 max_bytes 在进 decode 前被拒（适配器流扫描预算另由 channel_adapter 控制）
        decode_calls: list[bytes] = []
        big_doc = {"doc_type": "prd", "items": [{"id": "REQ-1", "pad": "x" * 200}]}

        def big_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            req_hash = _extract_request_hash(prompt_file)
            stderr.write_bytes(b"")
            receipt = json.dumps({"request_hash": req_hash, "result": big_doc}, ensure_ascii=False)
            stdout.write_text(
                json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": receipt}}, ensure_ascii=False) + "\n"
                '{"type":"turn.completed"}\n',
                encoding="utf-8",
            )
            return channel_adapter.ProcessResult(0)

        bounded_adapter = channel_adapter.ChannelAdapter(runner=big_runner)
        bounded_res = review_channel.readonly_transport(
            groups[:1], self._probe_for(groups[:1], 0), "bounded check",
            lambda raw: (decode_calls.append(raw), _decode_doc_json(raw))[1],
            bounded_adapter.execute, channel_adapter.ExecRequest, max_bytes=64,
        )
        self.assertFalse(bounded_res.ok)
        self.assertEqual(decode_calls, [])
        self.assertIn("超过上限(64B)", bounded_res.attempts[0].reason)

        # 4) 无只读凭据反例（runner 调用次数为 0）、Windows 保留/非法 answer_file（题面回调 0 次）、畸形探针契约、只读 Mapping
        runner_calls = 0

        def never_runner(*args, **kwargs):
            nonlocal runner_calls
            runner_calls += 1
            raise AssertionError("unverified group must not invoke runner")

        bad_group = {
            "channel": "custom-cli", "provider": "local-cli", "model": "unsafe-cli",
            "effort": "high", "priority": 1, "timeout_s": 60,
            "project": str(self.tmp), "argv": ["dummy-reviewer", "{prompt_file}", "{output_file}"],
        }
        unsafe_adapter = channel_adapter.ChannelAdapter(runner=never_runner)
        with self.assertRaises(review_lenses.LensError):
            review_channel.readonly_transport(
                [bad_group], self._probe_for([bad_group], 0), "unsafe check",
                _decode_doc_json, unsafe_adapter.execute, channel_adapter.ExecRequest,
            )
        self.assertEqual(runner_calls, 0)

        for bad_name in ("C:ans.json", "ans.json:ads", "CON.json", "CONOUT$", "COM¹.txt", "CON .json", "NUL", "sub/ans.json", "ans.json."):
            prompt_calls = 0

            def bad_prompt(ch, path):
                nonlocal prompt_calls
                prompt_calls += 1
                return path

            with self.subTest(bad_answer_file=bad_name):
                with self.assertRaises(ValueError):
                    review_channel.readonly_transport(
                        groups[:1], self._probe_for(groups[:1], 0), bad_prompt,
                        _decode_doc_json, unsafe_adapter.execute, channel_adapter.ExecRequest, answer_file=bad_name,
                    )
                self.assertEqual(prompt_calls, 0)

        with self.assertRaises(review_lenses.LensError) as malformed_ctx:
            review_channel.review_once(
                groups[:1], {"actual_group_index": 0, "actual_group": "not-a-dict"},
                lambda p: f"prompt {p}", unsafe_adapter.execute, channel_adapter.ExecRequest,
            )
        self.assertEqual(malformed_ctx.exception.path, "/reviewer/channel")

        # 原生适配器诊断（如 custom-cli 输出超限 output_file_too_large）只进入失败原因，不调用 decode（即便解码器接受空串）
        diag_decode_calls = 0

        def oversized_custom_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            Path(argv[-1]).write_bytes(b"x" * (channel_adapter._MAX_RECORD_BYTES + 32))
            stdout.write_bytes(b"")
            stderr.write_bytes(b"")
            return channel_adapter.ProcessResult(0)

        def permissive_decode(raw: bytes) -> tuple[dict | None, str]:
            nonlocal diag_decode_calls
            diag_decode_calls += 1
            return {"accepted": raw.decode("utf-8", errors="replace")}, ""

        diag_adapter = channel_adapter.ChannelAdapter(runner=oversized_custom_runner)
        custom_only = [groups[2]]
        diag_res = review_channel.readonly_transport(
            custom_only, self._probe_for(custom_only, 0), "oversized custom check",
            permissive_decode, diag_adapter.execute, channel_adapter.ExecRequest,
        )
        self.assertFalse(diag_res.ok)
        self.assertEqual(diag_decode_calls, 0)
        self.assertEqual(len(diag_res.attempts), 1)
        self.assertFalse(diag_res.attempts[0].ok)
        self.assertIn("output_file_too_large", diag_res.attempts[0].reason)

        fake_groups = [
            {"channel": "fake", "provider": "offline", "model": "m1", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True},
        ]
        ro_probe = MappingProxyType({"actual_group_index": 0, "actual_group": {"kind": "fixture", "provider": "offline", "model": "m1"}})
        self.assertFalse(review_transport.is_pure_fixture(fake_groups, ro_probe))

        # 5) 既有 code 三栏包装器行为不变（经 review_once 走同一共享传输）
        code_ans = baseline_answer()
        code_seen: list[tuple[tuple[str, ...], str]] = []

        def code_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            text = _read_prompt_text(prompt_file)
            code_seen.append((tuple(argv), text))
            req_hash = _extract_request_hash(prompt_file)
            stderr.write_bytes(b"")
            receipt = json.dumps({"request_hash": req_hash, "result": code_ans}, ensure_ascii=False)
            stdout.write_text(
                json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": receipt}}, ensure_ascii=False) + "\n"
                '{"type":"turn.completed"}\n',
                encoding="utf-8",
            )
            return channel_adapter.ProcessResult(0)

        code_adapter = channel_adapter.ChannelAdapter(runner=code_runner)
        raw_code, proof_code = review_channel.review_once(
            groups[:1], self._probe_for(groups[:1], 0),
            lambda p: f"代码评审 baseline。只把结构化作答写成 JSON 对象到此文件：{p}\n作答文件必须是完整三栏 JSON。\n",
            code_adapter.execute, channel_adapter.ExecRequest,
        )
        self.assertEqual(json.loads(raw_code), code_ans)
        self.assertEqual(proof_code["read_only"], "declared")
        self.assertEqual(code_seen[0][0][code_seen[0][0].index("--sandbox") + 1], "read-only")
        self.assertIn("无法写盘", code_seen[0][1].splitlines()[0])

    def test_probe_only_or_empty_answer_fails(self) -> None:
        """C-02（传输前置，端到端由 T03 验证）：仅探针与模拟 fake 不产生真实退出码；退出 0 无答卷拒绝 E_FIELD_MISSING。"""
        for operation in ("probe", "empty"):
            with self.subTest(cli=operation):
                root, path, inputs = self._cli_prd(operation)
                code, _, err, formal, _, _ = self._cli_candidate(
                    root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()),
                    plan=(operation,), groups=self._groups()[1:2])
                self.assertNotEqual(code, 0)
                self.assertIn("E_FIELD_MISSING", err)
                self.assertFalse(formal.exists())
                failed, overall = self._cli_failures(root)
                self.assertEqual(failed["verdict"], "fail")
                self.assertEqual(failed["attempt"]["exit_code"], 0)
                self.assertIsNone(overall["attempt"])
                self.assertIn("E_REVIEW_RECORD_STALE", {f["code"] for f in self._cli_gate(root, inputs)})
        groups = self._groups()

        # 1) 仅探针：probe 成功不触发 execute，也不产生执行尝试或答卷证据
        execute_calls = 0

        def forbidden_runner(*args, **kwargs):
            nonlocal execute_calls
            execute_calls += 1
            raise AssertionError("probe-only or fake channel must not invoke execution runner")

        fake_group = {
            "channel": "fake", "provider": "offline", "model": "m1",
            "effort": "high", "priority": 1, "timeout_s": 10,
            "project": str(self.tmp), "read_only": True,
        }
        probe_adapter = channel_adapter.ChannelAdapter(runner=forbidden_runner)
        probe_decision = probe_adapter.probe(fake_group)
        self.assertEqual(probe_decision.actual_index, 0)
        self.assertEqual(execute_calls, 0)

        (self.tmp / ".codist").mkdir(exist_ok=True)
        cfg_group = {k: v for k, v in fake_group.items() if k != "project"}
        (self.tmp / ".codist" / "agents.json").write_text(
            json.dumps({"review": {"prd": [cfg_group]}}, ensure_ascii=False), encoding="utf-8",
        )
        with patch.dict(os.environ, {"CODIST_HOME": str(self.tmp / "home")}), patch.object(channel_adapter, "_default", probe_adapter):
            probe_res = review_channel.probe(
                known_codes=review_channel.CODES, root=str(self.tmp),
                type="prd", artifact="prd/PRD-0001.md", artifact_hash="a" * 64,
            )
        self.assertTrue(probe_res["ok"], probe_res)
        self.assertEqual(execute_calls, 0)
        self.assertNotIn("answer_sha256", probe_res["payload"])
        self.assertNotIn("exec_attempts", probe_res["payload"])

        # 2) fake 通道不调用 runner：不得向真实执行证据 attempts 写入模拟 exit_code=0
        fake_res = review_channel.readonly_transport(
            [fake_group], self._probe_for([fake_group], 0), "文档评审题面",
            _decode_doc_json, probe_adapter.execute, channel_adapter.ExecRequest,
        )
        self.assertEqual(execute_calls, 0)
        self.assertFalse(fake_res.ok)
        self.assertEqual(fake_res.attempts, ())
        self.assertEqual(len(fake_res.simulated_attempts), 1)
        self.assertIsNone(fake_res.simulated_attempts[0].exit_code)

        # 2b) 非模拟通道 execute 返回 None：即使已落盘有效 answer_file 也不得记成功尝试
        none_decode_calls = 0

        def writes_file_returns_none(group, req):
            (req.log_dir / "ans.json").write_text(
                json.dumps({"doc_type": "prd", "items": [{"id": "REQ-1", "verdict": "ok"}]}), encoding="utf-8",
            )
            return None

        def count_decode(raw: bytes):
            nonlocal none_decode_calls
            none_decode_calls += 1
            return _decode_doc_json(raw)

        custom_only = [groups[2]]
        none_res = review_channel.readonly_transport(
            custom_only, self._probe_for(custom_only, 0), "missing exec_result check",
            count_decode, writes_file_returns_none, channel_adapter.ExecRequest, answer_file="ans.json",
        )
        self.assertFalse(none_res.ok)
        self.assertEqual(none_decode_calls, 0)
        self.assertEqual(len(none_res.attempts), 1)
        self.assertFalse(none_res.attempts[0].ok)
        self.assertEqual(none_res.attempts[0].error, "missing_exec_result")
        self.assertIsNone(none_res.attempts[0].exit_code)

        # 2c) 非模拟通道返回缺失 ok / 非布尔 ok / 矛盾 terminal 的不完整结果：拒绝且不调用 decode
        valid_msg = json.dumps({"doc_type": "prd", "items": [{"id": "REQ-1", "verdict": "ok"}]}).encode("utf-8")
        for bad_label, bad_result in (
            ("missing_ok_and_terminal", SimpleNamespace(last_message=valid_msg)),
            ("non_bool_ok", SimpleNamespace(ok=1, terminal="succeeded", last_message=valid_msg)),
            ("contradictory_terminal", SimpleNamespace(ok=True, terminal="failed", last_message=valid_msg)),
            ("missing_terminal", SimpleNamespace(ok=True, terminal="", last_message=valid_msg)),
        ):
            with self.subTest(invalid_exec_result=bad_label):
                bad_decodes = 0

                def _bad_decode(raw: bytes):
                    nonlocal bad_decodes
                    bad_decodes += 1
                    return _decode_doc_json(raw)

                inv_res = review_channel.readonly_transport(
                    groups[:1], self._probe_for(groups[:1], 0), "invalid result check",
                    _bad_decode, lambda g, r, _res=bad_result: _res, channel_adapter.ExecRequest,
                )
                self.assertFalse(inv_res.ok)
                self.assertEqual(bad_decodes, 0)
                self.assertEqual(len(inv_res.attempts), 1)
                self.assertFalse(inv_res.attempts[0].ok)
                self.assertEqual(inv_res.attempts[0].error, "invalid_exec_result")
                self.assertIsNone(inv_res.attempts[0].exit_code)

        # 2d) 零字节/纯空白（含全角空格 U+3000）备用文件不得被宽松解码器当成成功答卷；非空有效备用文件仍可用
        for blank_label, blank_bytes in (
            ("zero_bytes", b""),
            ("whitespace_only", b"   \n\t  "),
            ("ideographic_space", "\u3000".encode("utf-8")),
        ):
            with self.subTest(blank_backup=blank_label):
                blank_decodes = 0

                def _blank_custom_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
                    stdout.write_bytes(b"")
                    stderr.write_bytes(b"")
                    return channel_adapter.ProcessResult(0)

                blank_adapter = channel_adapter.ChannelAdapter(runner=_blank_custom_runner)

                def _exec_with_blank_backup(group, req, _raw=blank_bytes):
                    (req.log_dir / "ans.json").write_bytes(_raw)
                    return blank_adapter.execute(group, req)

                def _permissive_blank(raw: bytes):
                    nonlocal blank_decodes
                    blank_decodes += 1
                    return {"raw": raw.decode("utf-8", errors="replace")}, ""

                blank_res = review_channel.readonly_transport(
                    custom_only, self._probe_for(custom_only, 0), "blank backup check",
                    _permissive_blank, _exec_with_blank_backup, channel_adapter.ExecRequest, answer_file="ans.json",
                )
                self.assertFalse(blank_res.ok)
                self.assertEqual(blank_decodes, 0)
                self.assertEqual(len(blank_res.attempts), 1)
                self.assertEqual(blank_res.attempts[0].terminal, "empty_output")
                self.assertEqual(blank_res.attempts[0].exit_code, 0)

        def _valid_backup_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            stdout.write_bytes(b"")
            stderr.write_bytes(b"")
            return channel_adapter.ProcessResult(0)

        valid_backup_adapter = channel_adapter.ChannelAdapter(runner=_valid_backup_runner)

        def _exec_with_valid_backup(group, req):
            (req.log_dir / "ans.json").write_bytes(valid_msg)
            return valid_backup_adapter.execute(group, req)

        valid_backup_res = review_channel.readonly_transport(
            custom_only, self._probe_for(custom_only, 0), "valid backup check",
            _decode_doc_json, _exec_with_valid_backup, channel_adapter.ExecRequest, answer_file="ans.json",
        )
        self.assertTrue(valid_backup_res.ok, valid_backup_res.summary)
        self.assertEqual(valid_backup_res.source, "ans.json")
        self.assertEqual(valid_backup_res.attempts[0].exit_code, 0)

        # 3) 真实通道进程退出 0 却无输出 / 无合格答卷：共享传输返回失败，code 包装器拒 E_FIELD_MISSING
        for label, kind in (("empty_stdout", "empty"), ("non_structured_json", "bad_json")):
            with self.subTest(case=label):
                def zero_no_answer(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None, _kind=kind):
                    req_hash = _extract_request_hash(prompt_file)
                    stderr.write_bytes(b"")
                    if _kind == "empty":
                        stdout.write_text(
                            json.dumps({
                                "event": "result",
                                "result": {
                                    "status": "SUCCESS", "response": "",
                                    "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                                },
                            }, ensure_ascii=False) + "\n",
                            encoding="utf-8",
                        )
                    else:
                        stdout.write_text(
                            json.dumps({
                                "event": "result",
                                "result": {
                                    "status": "SUCCESS", "response": json.dumps({"note": "looks good"}),
                                    "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                                },
                            }, ensure_ascii=False) + "\n",
                            encoding="utf-8",
                        )
                    return channel_adapter.ProcessResult(0)

                adapter = channel_adapter.ChannelAdapter(runner=zero_no_answer)
                agy_only = [groups[1]]
                tr = review_channel.readonly_transport(
                    agy_only, self._probe_for(agy_only, 0), "文档评审题面",
                    _decode_doc_json, adapter.execute, channel_adapter.ExecRequest,
                )
                self.assertFalse(tr.ok)
                self.assertIsNone(tr.answer)
                self.assertIsNone(tr.proof)
                self.assertEqual(len(tr.attempts), 1)
                self.assertEqual(tr.attempts[0].exit_code, 0)
                self.assertFalse(tr.attempts[0].ok)
                self.assertIsNone(tr.attempts[0].answer_sha256)
                self.assertEqual(tr.attempts[0].terminal, "empty_output" if kind == "empty" else "invalid_answer")

                with self.assertRaises(review_lenses.LensError) as ctx:
                    review_channel.review_once(
                        agy_only, self._probe_for(agy_only, 0),
                        lambda p: f"代码评审 baseline。写入 {p}\n作答文件必须是完整三栏 JSON。\n",
                        adapter.execute, channel_adapter.ExecRequest,
                    )
                self.assertEqual(ctx.exception.code, "E_FIELD_MISSING")
                self.assertEqual(ctx.exception.path, "/lenses")

    def test_fallback_records_actual_exits(self) -> None:
        """C-03（传输前置，端到端由 T03 验证）：第一组退出 7，第二组退出 0 且解码成功，依序保留退出码与实际 reviewer。"""
        root, path, inputs = self._cli_prd("cli-fallback")
        code, output, err, formal, _, requests = self._cli_candidate(
            root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()), plan=(7, 0))
        self.assertEqual(code, 0, (output, err))
        report, ref, execution = self._cli_receipts(root, formal)
        self.assertEqual([row["exit_code"] for row in execution["exits"]], [7, 0])
        self.assertEqual([row["request_hash"] for row in execution["exits"]], requests)
        self.assertEqual(report["reviewer"]["channel"]["channel"], "agy")
        self.assertEqual(report["exits"], [])
        failed, = self._cli_failures(root)
        self.assertEqual(failed["attempt"], execution["exits"][0])
        self._bind_doc(root, inputs["artifact"], digest=ref["exec_sha256"])
        self.assertEqual(self._cli_gate(root, inputs), [])
        groups = self._groups()[:2]
        probe_result = self._probe_for(groups, 0)
        expected_doc = {"doc_type": "arch", "items": [{"id": "ARCH-1", "verdict": "ok"}]}
        invoked: list[str] = []

        def fallback_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            invoked.append(argv[0])
            req_hash = _extract_request_hash(prompt_file)
            if argv[0] == "codex":
                stdout.write_text('{"type":"turn.failed"}\n', encoding="utf-8")
                stderr.write_text("codex exited with 7\n", encoding="utf-8")
                return channel_adapter.ProcessResult(7)
            stderr.write_bytes(b"")
            stdout.write_text(
                json.dumps({
                    "event": "result",
                    "result": {
                        "status": "SUCCESS",
                        "response": json.dumps(expected_doc, ensure_ascii=False),
                        "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                    },
                }, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return channel_adapter.ProcessResult(0)

        adapter = channel_adapter.ChannelAdapter(runner=fallback_runner)
        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf):
            res = review_channel.readonly_transport(
                groups, probe_result, "ARCH 评审题面",
                _decode_doc_json, adapter.execute, channel_adapter.ExecRequest,
            )
        self.assertTrue(res.ok, res.summary)
        self.assertEqual(invoked, ["codex", "agy"])
        self.assertEqual(res.answer, expected_doc)
        assert res.raw is not None
        serialized_attempts = json.loads(json.dumps([a.to_dict() for a in res.attempts], ensure_ascii=False))
        self.assertEqual([item["attempt"] for item in serialized_attempts], [1, 2])
        self.assertEqual([item["exit_code"] for item in serialized_attempts], [7, 0])
        self.assertEqual([item["ok"] for item in serialized_attempts], [False, True])
        self.assertEqual([item["channel"] for item in serialized_attempts], ["codex", "agy"])
        self.assertIsNone(serialized_attempts[0]["answer_sha256"])
        self.assertEqual(serialized_attempts[1]["answer_sha256"], hashlib.sha256(res.raw).hexdigest())
        assert res.proof is not None
        self.assertEqual(
            (res.proof["group_index"], res.proof["provider"], res.proof["model"], res.proof["fallback_from"]),
            (1, "google", "gemini-4-carbon", [0]),
        )
        self.assertEqual(probe_result["initial_group_index"], 0)
        self.assertEqual(probe_result["actual_group_index"], 1)
        self.assertEqual(probe_result["actual_group"]["model"], "gemini-4-carbon")
        self.assertEqual(probe_result["actual_group"]["provider"], "google")

    def test_fallback_exhaustion_fails_without_fake_exit(self) -> None:
        """C-04（传输前置，端到端由 T03 验证）：启动失败、非零退出、超时直至耗尽，无退出码记 null 且不补 0。"""
        root, path, inputs = self._cli_prd("cli-exhaustion")
        code, _, err, formal, _, requests = self._cli_candidate(
            root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()), plan=("launch", "timeout"))
        self.assertNotEqual(code, 0, err)
        self.assertFalse(formal.exists())
        *failed, overall = self._cli_failures(root)
        self.assertEqual(len(failed), 2)
        self.assertIsNone(overall["attempt"])
        self.assertTrue(all(item["verdict"] == "fail" for item in failed))
        self.assertEqual([item["attempt"]["exit_code"] for item in failed], [None, None])
        self.assertEqual([item["attempt"]["request_hash"] for item in failed], requests)
        self.assertEqual([item["attempt"]["error"] for item in failed], ["process_launch_failed", "process_timeout"])
        self.assertTrue(all(item["attempt"]["reason"] for item in failed))
        groups = self._groups()
        probe_result = self._probe_for(groups, 0)

        def failing_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            if argv[0] == "codex":
                raise OSError("executable launch failed")
            if argv[0] == "agy":
                stdout.write_text('{"event":"result","result":{"status":"FAILED"}}\n', encoding="utf-8")
                stderr.write_text("agy returned 9\n", encoding="utf-8")
                return channel_adapter.ProcessResult(9)
            raise subprocess.TimeoutExpired(cmd=argv, timeout=timeout)

        adapter = channel_adapter.ChannelAdapter(runner=failing_runner)
        res = review_channel.readonly_transport(
            groups, probe_result, "图纸评审题面",
            _decode_doc_json, adapter.execute, channel_adapter.ExecRequest,
        )
        self.assertFalse(res.ok)
        self.assertIsNone(res.answer)
        self.assertIsNone(res.proof)
        self.assertEqual(len(res.attempts), 3)

        attempts_json = json.dumps([a.to_dict() for a in res.attempts], ensure_ascii=False)
        self.assertIn('"exit_code": null', attempts_json)
        rows = json.loads(attempts_json)
        self.assertEqual([r["attempt"] for r in rows], [1, 2, 3])
        self.assertEqual([r["exit_code"] for r in rows], [None, 9, None])
        self.assertEqual([r["ok"] for r in rows], [False, False, False])
        self.assertEqual(rows[0]["terminal"], "failed")
        self.assertEqual(rows[0]["error"], "process_launch_failed")
        self.assertIn("process_launch_failed", rows[0]["reason"])
        self.assertEqual(rows[1]["exit_code"], 9)
        self.assertIn("exit=9", rows[1]["reason"])
        self.assertEqual(rows[2]["terminal"], "timed_out")
        self.assertEqual(rows[2]["error"], "process_timeout")
        self.assertIn("process_timeout", rows[2]["reason"])
        self.assertTrue(all(r["answer_sha256"] is None for r in rows))

        # 原生适配器返回 process_timeout / process_launch_failed 时，stderr 中的敏感标记同样不得进入收据
        stderr_secret = "STDERR_SECRET_MARKER_888"

        def stderr_then_fail_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            stderr.write_text(f"echoed arg --token={stderr_secret}\n", encoding="utf-8")
            if argv[0] == "codex":
                raise OSError(f"spawn failed {stderr_secret}")
            raise subprocess.TimeoutExpired(cmd=argv, timeout=timeout)

        stderr_adapter = channel_adapter.ChannelAdapter(runner=stderr_then_fail_runner)
        stderr_res = review_channel.readonly_transport(
            groups[:2], self._probe_for(groups[:2], 0), "stderr secret check",
            _decode_doc_json, stderr_adapter.execute, channel_adapter.ExecRequest,
        )
        self.assertFalse(stderr_res.ok)
        self.assertEqual([(a.exit_code, a.terminal, a.error) for a in stderr_res.attempts], [
            (None, "failed", "process_launch_failed"),
            (None, "timed_out", "process_timeout"),
        ])
        self.assertNotIn(stderr_secret, stderr_res.summary)
        self.assertTrue(all(stderr_secret not in a.reason for a in stderr_res.attempts))
        self.assertTrue(all(stderr_secret not in f["reason"] for f in stderr_res.failures))

        # 注入执行器返回的超时/启动失败另一字段带敏感标记时，收据只用固定映射值且不泄露标记
        field_secret = "FIELD_SECRET_MARKER_777"

        def leaky_field_execute(group, req):
            if group["channel"] == "codex":
                return SimpleNamespace(ok=False, terminal="timed_out", error=f"secret={field_secret}", exit_code=None)
            return SimpleNamespace(ok=False, terminal=f"secret={field_secret}", error="process_launch_failed", exit_code=None)

        field_res = review_channel.readonly_transport(
            groups[:2], self._probe_for(groups[:2], 0), "leaky field check",
            _decode_doc_json, leaky_field_execute, channel_adapter.ExecRequest,
        )
        self.assertFalse(field_res.ok)
        self.assertEqual([(a.exit_code, a.terminal, a.error) for a in field_res.attempts], [
            (None, "timed_out", "process_timeout"),
            (None, "failed", "process_launch_failed"),
        ])
        self.assertNotIn(field_secret, field_res.summary)
        self.assertTrue(all(field_secret not in a.reason and field_secret not in a.terminal and field_secret not in a.error for a in field_res.attempts))
        self.assertTrue(all(field_secret not in f["reason"] for f in field_res.failures))

        # 首组返回不完整失败结果（缺 error/stderr）时不抛 AttributeError，记 invalid_exec_result 并成功回退次组
        fallback_doc = {"doc_type": "drawing", "items": [{"id": "DRW-1", "verdict": "ok"}]}

        def good_second_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            req_hash = _extract_request_hash(prompt_file)
            stderr.write_bytes(b"")
            stdout.write_text(
                json.dumps({
                    "event": "result",
                    "result": {
                        "status": "SUCCESS",
                        "response": json.dumps(fallback_doc, ensure_ascii=False),
                        "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                    },
                }, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return channel_adapter.ProcessResult(0)

        good_second_adapter = channel_adapter.ChannelAdapter(runner=good_second_runner)

        # 首组返回不完整失败结果（缺 error/stderr）或非法类型 exit_code（如字符串/布尔）时不抛错、不泄露标记并成功回退次组
        bad_exit_marker = "BAD_EXIT_MARKER_666"
        for bad_fail_label, bad_fail_obj in (
            ("missing_attrs", SimpleNamespace(ok=False, terminal="failed")),
            ("str_exit_code", SimpleNamespace(ok=False, terminal="failed", error="exec_failed", stderr=None, exit_code=bad_exit_marker)),
            ("bool_exit_code", SimpleNamespace(ok=False, terminal="failed", error="exec_failed", stderr=None, exit_code=True)),
        ):
            with self.subTest(bad_fail=bad_fail_label):
                def bad_fail_then_good(group, req, _obj=bad_fail_obj):
                    if group["channel"] == "codex":
                        return _obj
                    return good_second_adapter.execute(group, req)

                inc_probe = self._probe_for(groups[:2], 0)
                with contextlib.redirect_stderr(io.StringIO()):
                    inc_res = review_channel.readonly_transport(
                        groups[:2], inc_probe, "incomplete fail fallback",
                        _decode_doc_json, bad_fail_then_good, channel_adapter.ExecRequest,
                    )
                self.assertTrue(inc_res.ok, inc_res.summary)
                self.assertEqual(inc_res.answer, fallback_doc)
                self.assertEqual([(a.ok, a.error, a.exit_code) for a in inc_res.attempts], [
                    (False, "invalid_exec_result", None),
                    (True, "", 0),
                ])
                self.assertNotIn(bad_exit_marker, inc_res.summary)
                self.assertTrue(all(bad_exit_marker not in a.reason for a in inc_res.attempts))
                self.assertTrue(all(bad_exit_marker not in f["reason"] for f in inc_res.failures))

        # 直接由注入 execute 抛出启动/超时异常同样记 exit_code=None 并继续回退；命令参数不进收据；请求工厂抛错与编程错误不吞
        secret_marker = "SECRET_CLI_TOKEN_DO_NOT_LEAK_999"

        def direct_exc_execute(group, req):
            if group["channel"] == "codex":
                raise OSError(f"direct spawn fail {secret_marker}")
            raise subprocess.TimeoutExpired(cmd=["agy", f"--token={secret_marker}"], timeout=60)

        direct_res = review_channel.readonly_transport(
            groups[:2], self._probe_for(groups[:2], 0), "direct exc",
            _decode_doc_json, direct_exc_execute, channel_adapter.ExecRequest,
        )
        self.assertFalse(direct_res.ok)
        self.assertEqual([(a.exit_code, a.terminal, a.error) for a in direct_res.attempts], [
            (None, "failed", "process_launch_failed"),
            (None, "timed_out", "process_timeout"),
        ])
        self.assertNotIn(secret_marker, direct_res.summary)
        self.assertTrue(all(secret_marker not in a.reason for a in direct_res.attempts))
        self.assertTrue(all(secret_marker not in f["reason"] for f in direct_res.failures))

        req_exec_calls = 0

        def counting_execute(group, req):
            nonlocal req_exec_calls
            req_exec_calls += 1
            raise AssertionError("execute must not be called when request factory raises")

        def failing_request(*args, **kwargs):
            raise OSError("request construction failed")

        with self.assertRaises(OSError):
            review_channel.readonly_transport(
                groups[:1], self._probe_for(groups[:1], 0), "req factory fail",
                _decode_doc_json, counting_execute, failing_request,
            )
        self.assertEqual(req_exec_calls, 0)

        with self.assertRaises(RuntimeError):
            review_channel.readonly_transport(
                groups[:1], self._probe_for(groups[:1], 0), "bug check",
                _decode_doc_json, lambda g, r: (_ for _ in ()).throw(RuntimeError("unexpected bug")),
                channel_adapter.ExecRequest,
            )

    # ------------------------------------------------------------------ #
    # DRW-0056/T02 helpers & tests (C-01..C-04 / AC-234)
    # ------------------------------------------------------------------ #

    def _write_doc(self, root: Path, rel: str, text: str) -> bytes:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        raw = text.encode("utf-8")
        p.write_bytes(raw)
        return raw

    def _prd_md(self, rev: int, reqs: list[dict], acs: list[dict], *, extra_prose: str = "") -> str:
        block = {
            "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": rev,
            "requirements": reqs, "acceptance": acs, "glossary": [], "out_of_scope": [],
        }
        return f"# PRD-0001 rev{rev}\n\n{extra_prose}\n```codist-prd\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"

    def _pin_ref(self, pin: dict) -> dict:
        return {k: pin[k] for k in ("id", "rev", "hash")}

    def _arch_md(self, rev: int, prd_pin: dict, comp_reqs: list[str]) -> str:
        block = {
            "schema": "codist/arch@4", "arch_id": "ARCH-0001", "revision": rev, "prd": self._pin_ref(prd_pin),
            "layers": [
                {"id": "domain", "role": "domain", "definition": "pure", "depends_on": [], "rejects": ["io"]},
                {"id": "cli", "role": "delivery", "definition": "cli", "depends_on": ["domain"], "rejects": ["agent"]},
            ],
            "components": [{"id": "core", "req_refs": comp_reqs, "rejects": ["ui"]}],
            "modules": [{"id": "m_core", "layer": "domain", "component": "core", "status": "existing"}],
            "adrs": [{"id": "ADR-0001", "gap": "g", "decision": "d", "modules": ["m_core"], "components": ["core"], "req_refs": comp_reqs}],
            "target_state": [{"id": "TS-01", "statement": "s", "modules": ["m_core"], "req_refs": comp_reqs}],
            "technology": [{"point": "lang", "reason": "r", "decision": "python"}],
            "build_buy": [],
        }
        return f"# ARCH-0001 rev{rev}\n\nARCH-MARKER-REV{rev}\n```codist-arch\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"

    def _drawing_md(self, rev: int, prd_pin: dict, arch_pin: dict, tasks: list[dict], *, drawing_id: str = "DRW-0001") -> str:
        req_refs = sorted({r for t in tasks for r in t["traces"]["req_refs"]})
        ac_refs = sorted({a for t in tasks for a in t["traces"]["ac_refs"]})
        block = {
            "schema": "codist/drawing@7", "drawing_id": drawing_id, "revision": rev,
            "title": f"Drawing {drawing_id} rev{rev}", "milestone": "M1", "entry": tasks[0]["task_id"],
            "prd": self._pin_ref(prd_pin), "scope": {"req_refs": req_refs, "ac_refs": ac_refs}, "tasks": tasks,
            "architecture": {
                "arch": {"arch_id": arch_pin["id"], "revision": arch_pin["rev"], "hash": arch_pin["hash"]},
                "modules": [{"id": "m_core", "layer": "domain", "component": "core"}],
                "entrypoints": [{"id": "EP-01", "kind": "test", "created_by": tasks[0]["task_id"], "invoke": "{python} -m unittest", "auth": "none", "limits": {"timeout_s": 60}, "resolution_by": [], "e2e": {"cmd": "{python} -m unittest", "expect_exit": 0}}],
                "wiring": [],
            },
        }
        return f"# {drawing_id} rev{rev}\n\nDRW-MARKER-{drawing_id}-REV{rev}\n```codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"

    def _milestones_md(self, prd_pin: dict, arch_pin: dict, reqs: list[str], *, ms_list: list[dict] | None = None) -> str:
        ms = ms_list if ms_list is not None else [{"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "done", "req_refs": reqs}]
        block = {
            "schema": "codist/milestones@2", "prd": self._pin_ref(prd_pin), "arch": self._pin_ref(arch_pin),
            "scale_hint": {"mode": "target_count", "target": len(ms), "derived_count": len(ms), "rationale": "covers all requirements"},
            "milestones": ms,
        }
        return f"# MILESTONES\n\nMS-MARKER-001\n```codist-milestones\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"

    def _register_prd(self, root: Path, rev: int, reqs: list[dict], acs: list[dict], *, at: str | None = None) -> dict:
        block = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": rev, "requirements": reqs, "acceptance": acs, "glossary": [], "out_of_scope": []}
        digest = canonical.prd_hash(block)
        snap = {"schema": "codist/prd-snapshot@1", "prd_id": "PRD-0001", "revision": rev, "prd_hash": digest, "machine": block}
        self._write_doc(root, f"prd/PRD-0001.rev{rev}.json", json.dumps(snap, ensure_ascii=False, indent=2) + "\n")
        reg_path = root / "prd" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["entries"] if reg_path.exists() else []
        entries = [e for e in entries if e["revision"] != rev] + [{"prd_id": "PRD-0001", "revision": rev, "prd_hash": digest}]
        self._write_doc(root, "prd/REGISTRY.json", json.dumps({"schema": "codist/prd-registry@1", "entries": entries}, ensure_ascii=False, indent=2) + "\n")
        ts = at or f"2026-12-01T10:0{rev}:00+08:00"
        fixture_append(Ledger(root), "prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": rev}, {"prd_id": "PRD-0001", "revision": rev, "prd_hash": digest, "digest": digest, "title": f"PRD rev{rev}", "req_count": len(reqs), "ac_count": len(acs), "confirmed_by": "operator", "confirmed_at": ts}, at=ts)
        return {"kind": "prd", "id": "PRD-0001", "rev": rev, "hash": digest}

    def _register_arch(self, root: Path, rev: int, prd_pin: dict, comp_reqs: list[str]) -> dict:
        md = self._arch_md(rev, prd_pin, comp_reqs)
        block, _ = arch_schema.parse(md)
        assert block is not None
        digest = arch_schema.content_digest(block)
        self._write_doc(root, f"arch/ARCH-0001.rev{rev}.md", md)
        reg_path = root / "arch" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["archs"] if reg_path.exists() else []
        entries = [e for e in entries if e["revision"] != rev] + [{"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest, "prd": self._pin_ref(prd_pin)}]
        self._write_doc(root, "arch/REGISTRY.json", json.dumps({"schema": "codist/arch-registry@1", "archs": entries}, ensure_ascii=False, indent=2) + "\n")
        ts = f"2026-12-01T10:1{rev}:00+08:00"
        fixture_append(Ledger(root), "arch.registered", {"role": "validator", "id": "codist.arch"}, {"kind": "arch", "id": "ARCH-0001", "rev": rev}, {"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest, "prd": self._pin_ref(prd_pin), "confirmation": {"by": "operator", "at": ts}}, at=ts)
        return {"kind": "arch", "id": "ARCH-0001", "rev": rev, "hash": digest}

    def _register_drawing(self, root: Path, rev: int, raw_md: bytes, *, drawing_id: str = "DRW-0001") -> dict:
        from codist import drawing_parse
        block, _ = drawing_parse.parse_document(raw_md.decode("utf-8"))
        assert block is not None
        digest = declarations.drawing_hash(block)
        snap_raw = drawing_registry.artifact_bytes(block)
        snap_path = root / "drawings" / f"{drawing_id}.rev{rev}.json"
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        snap_path.write_bytes(snap_raw)
        self._write_doc(root, f"drawings/archive/{drawing_id}.rev{rev}.md", raw_md.decode("utf-8"))
        reg_path = root / "drawings" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["entries"] if reg_path.exists() else []
        entries = [e for e in entries if not (e["drawing_id"] == drawing_id and e["revision"] == rev)] + [{"drawing_id": drawing_id, "revision": rev, "drawing_hash": digest}]
        self._write_doc(root, "drawings/REGISTRY.json", json.dumps({"schema": "codist/drawing-registry@1", "entries": entries}, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(root), "drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": drawing_id, "rev": rev}, {"drawing_id": drawing_id, "revision": rev, "drawing_hash": digest, "json_hash": canonical.sha256_hex(snap_raw), "prd": self._pin_ref(block["prd"]), "task_ids": [t["task_id"] for t in block["tasks"]], "milestone": block["milestone"]}, at=f"2026-12-01T10:2{rev}:00+08:00")
        return {"kind": "drawing", "id": drawing_id, "rev": rev, "hash": digest}

    def _parse_prompt_meta(self, prompt_text: str) -> tuple[str, str, list[str], dict[int, str]]:
        m_path = re.search(r"path=(\S+)", prompt_text)
        m_sha = re.search(r"sha256=([0-9a-f]{64})", prompt_text)
        m_keys = re.search(r"ASSIGNED_KEYS: (\[.*?\])\n", prompt_text)
        assert m_path and m_sha and m_keys
        lines: dict[int, str] = {}
        for ln in prompt_text.partition("CONTENT:\n")[2].splitlines():
            lm = re.match(r"L(\d+): (.*)", ln)
            if lm:
                num = int(lm.group(1))
                lines[num] = lines.get(num, "") + lm.group(2)
        return m_path.group(1), m_sha.group(1), json.loads(m_keys.group(1)), lines

    def _find_line(self, lines: dict[int, str], token: str) -> tuple[int, str]:
        for ln, txt in sorted(lines.items()):
            if any(f'"{k}": "{token}"' in txt for k in ("req_id", "ac_id", "task_id", "id")):
                return ln, token
        for ln, txt in sorted(lines.items()):
            if token in txt:
                return ln, token
        first_ln = min(lines)
        return first_ln, lines[first_ln][:20] or " "

    def _doc_adapter(self, make_answer):
        seen_prompts: list[str] = []
        seen_argv: list[tuple[str, ...]] = []

        def runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            seen_argv.append(tuple(argv))
            text = _read_prompt_text(prompt_file)
            seen_prompts.append(text)
            req_hash = _extract_request_hash(prompt_file)
            ans = make_answer(text)
            stderr.write_bytes(b"")
            receipt = json.dumps({"request_hash": req_hash, "result": ans}, ensure_ascii=False)
            stdout.write_text(
                json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": receipt}}, ensure_ascii=False) + "\n"
                '{"type":"turn.completed"}\n',
                encoding="utf-8",
            )
            return channel_adapter.ProcessResult(0)

        return channel_adapter.ChannelAdapter(runner=runner), seen_prompts, seen_argv

    def _prd_baseline_rubric(self, evidence_ref: str = "REQ-01") -> dict:
        return {"questions": {q.id: {"verdict": "clear", "evidence": [evidence_ref]} for q in review_rubric.PRD_BASELINE_QUESTIONS}}

    def _arch_rubric_payload(self, evidence_ref: str = "REQ-01") -> tuple[dict, dict]:
        ev = [{"module": "m_core", "observation": f"checked {evidence_ref} in m_core"}]
        guards = {
            "entry_smoke": {"real_entry_e2e": True, "offline_external_isolation": True, "evidence": ev},
            "startup_config": {"centralized": True, "startup_validated": True, "evidence": ev},
            "narrow_design": {"narrow_flat": True, "responsibility_sliced": True, "io_separated": True, "speculative_framework": False, "evidence": ev},
            "simple_stack": {"overlapping_libraries": False, "unneeded_reimplementation": False, "unneeded_distributed_components": False, "evidence": ev},
            "shared_writes": {"concurrent_shared_writes": False, "protected": True, "evidence": ev},
        }
        lenses = {
            "biz": {"evidence": [evidence_ref]},
            "break": {"evidence": [evidence_ref]},
            "arch": {"guards": guards},
        }
        lines = {ln: {"conclusion": "pass", "focus": list(review_rubric.ARCH_LINE_FOCUS[ln]), "evidence": [evidence_ref]} for ln in review_rubric.ARCH_LINES}
        return {"lenses": lenses, "omissions": []}, lines

    def _drawing_rubric_payload(self, ac_refs: list[str], tasks: list[str], evidence_ref: str = "DRW-0001/T01") -> dict:
        qs = {q.id: {"verdict": "clear", "evidence": [evidence_ref]} for q in review_rubric.DRAWING_QUESTIONS}
        qs["drawing-four#2"]["wiring"] = "EP-01 -> unittest"
        qs["drawing-four#4"]["tasks"] = tasks
        return {"questions": qs, "ac_verdicts": {ac: {"verdict": "strong", "evidence": [ac]} for ac in ac_refs}}

    def _milestones_baseline_rubric(self, evidence_ref: str = "REQ-01") -> dict:
        return {"milestone": {"patterns": {p.id: {"hit": False, "evidence": [evidence_ref]} for p in review_rubric.MILESTONE_PATTERNS}}}

    def test_scope_is_local_and_missing_one_ac_fails(self) -> None:
        """C-01（AC-234/c1 & W-04）：本地 scope 漏答第二个 AC 只投影第一个、真实注册门拒绝；四类文档共用既有 rubric 与候选身份。"""
        root = self.tmp / "c01"
        root.mkdir()
        groups = self._groups()[:1]
        author = {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"

        reqs = [{"req_id": "REQ-01", "statement": "系统支持只读文档评审", "origin": "user", "source_refs": ["codist/demo#01"], "acceptance": ["AC-01", "AC-02"]}]
        acs = [
            {"ac_id": "AC-01", "criterion": "覆盖项一", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
            {"ac_id": "AC-02", "criterion": "覆盖项二", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
        ]
        raw_prd = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs, extra_prose="PRD-MARKER-C01"))
        inputs = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_prd)
        self.assertTrue(inputs["ok"], inputs["findings"])
        self.assertEqual(inputs["scope"], {"anchors": [], "req_refs": ["REQ-01"], "ac_refs": ["AC-01", "AC-02"], "tasks": []})

        # 1) 模型漏答 AC-02 却自报全覆盖 → 只投影 AC-01，收据点名遗漏 AC-02，真实注册覆盖门拒绝
        def missing_ac2_answer(prompt_text: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(prompt_text)
            items = []
            for k in keys:
                if k == "AC-02":
                    continue
                ln, q = self._find_line(lines, k)
                items.append({"key": k, "verdict": "clear", "reason": f"verified {k}", "evidence": {"material": path, "line": ln, "quote": q}})
            return {
                "snapshot_sha256": sha, "items": items,
                "coverage": {"anchors": [], "req_refs": ["REQ-01"], "ac_refs": ["AC-01", "AC-02"], "tasks": []},
                "rubric": self._prd_baseline_rubric("REQ-01"), "findings": [],
            }

        adapter, prompts, argvs = self._doc_adapter(missing_ac2_answer)
        res = doc_review.run_document_review(
            inputs, raw_prd, groups, self._probe_for(groups, 0),
            execute=adapter.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at,
        )
        self.assertFalse(res.ok)
        self.assertEqual(res.verdict, "fail")
        self.assertEqual(res.report["coverage"]["ac_refs"], ["AC-01"])
        self.assertEqual(res.report["coverage"]["req_refs"], ["REQ-01"])
        self.assertIn("PRD-MARKER-C01", prompts[0])
        self.assertIn(review_rubric.RUBRIC, prompts[0])
        self.assertEqual(argvs[0][argvs[0].index("--sandbox") + 1], "read-only")
        shard_items = {it["key"]: it for sh in res.shards for it in sh["items"]}
        self.assertEqual(shard_items["AC-02"]["status"], "missing")
        self.assertEqual(shard_items["AC-02"]["reason"], "omitted_from_answer")
        self.assertIsNotNone(res.failure_report)
        self.assertTrue(res.failure_path.startswith("reviews/attempts/"))
        self.assertNotIn("PRD-0001.rev1.json", res.failure_path)
        gate_art = {**inputs["artifact"], "scope": inputs["scope"]}
        reg = review_checks.gates(root, report=res.report, artifact=gate_art, required_pins=[], now=at)["registration"]
        self.assertEqual(reg["verdict"], "fail")
        forged_pass = json.loads(json.dumps(res.report))
        forged_pass["conclusion"] = "pass"
        forged_pass["reviewer"]["independence_declared"] = True
        reg_cov = review_checks.gates(root, report=forged_pass, artifact=gate_art, required_pins=[], now=at)["registration"]
        self.assertEqual(reg_cov["verdict"], "fail")
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and "AC-02" in f["message"] for f in reg_cov["findings"]), reg_cov["findings"])

        # 2) 发现阻断项也可以已审（projected to coverage），但结论为 fail 不放行
        def blocking_finding_answer(prompt_text: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(prompt_text)
            items = []
            for k in keys:
                ln, q = self._find_line(lines, k)
                items.append({"key": k, "verdict": "finding" if k == "AC-02" else "clear", "reason": f"checked {k}", "evidence": {"material": path, "line": ln, "quote": q}})
            rub = self._prd_baseline_rubric("REQ-01")
            rub["questions"]["prd-baseline#6"]["verdict"] = "finding"
            return {
                "snapshot_sha256": sha, "items": items, "rubric": rub,
                "findings": [{"severity": "P1", "code": "E_RUBRIC_PRD_UNVERIFIABLE", "path": "/acceptance/AC-02", "message": "AC-02 缺边界", "evidence": ["REQ-01"]}],
            }

        blk_adapter, _, _ = self._doc_adapter(blocking_finding_answer)
        blk_res = doc_review.run_document_review(
            inputs, raw_prd, groups, self._probe_for(groups, 0),
            execute=blk_adapter.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at,
        )
        self.assertFalse(blk_res.ok)
        self.assertEqual(blk_res.verdict, "fail")
        self.assertEqual(blk_res.report["coverage"]["ac_refs"], ["AC-01", "AC-02"])
        self.assertFalse(blk_res.report["reviewer"]["independence_declared"])

        # 3) 里程碑候选身份与确认门共用解析器（MILESTONES + 下一版），不改旧已确认 plan.milestones.json 回读；四类文档均用既有 rubric 通过
        prd_pin = self._register_prd(root, 1, reqs, acs)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01"])
        plan_doc = {"schema": "codist/plan@2", "prd": {k: prd_pin[k] for k in ("id", "rev", "hash")}, "arch": {k: arch_pin[k] for k in ("id", "rev", "hash")}, "milestones": [{"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "done", "req_refs": ["REQ-01"]}], "requirement_milestone": {"REQ-01": "M1"}}
        self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan_doc, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1}, at="2026-12-01T11:00:00+08:00")
        events = Ledger(root).verified_events()
        raw_ms = self._write_doc(root, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin, arch_pin, ["REQ-01"]))
        ms_inputs = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms)
        self.assertTrue(ms_inputs["ok"], ms_inputs["findings"])
        self.assertEqual(ms_inputs["artifact"]["id"], "MILESTONES")
        self.assertEqual(ms_inputs["artifact"]["rev"], milestones.next_rev(events))
        self.assertEqual(ms_inputs["artifact"]["rev"], review_model.milestone_candidate_from_revisions([1])[1])
        self.assertEqual(ms_inputs["axes"]["mode"], "delta")
        old_plan_axes = review_model.axes(root, "milestones", "docs/plan.milestones.json")
        self.assertEqual((old_plan_axes["artifact_id"], old_plan_axes["revision"]), ("PLAN", 1))

        # 3b) 单次读取身份（P1-1）：盘上已是 rev2，传入被改过的 rev1 字节或 .rev2.md 路径配 rev1 块 → 拒 E_REVIEW_RECORD_STALE（绝不二次读盘误判为 rev2）
        raw_prd_v2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs, acs))
        edited_v1 = self._prd_md(1, [{**reqs[0], "statement": "原地篡改过的 rev1"}], acs).encode("utf-8")
        stale_v1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", edited_v1)
        self.assertFalse(stale_v1["ok"])
        self.assertEqual(stale_v1["code"], "E_REVIEW_RECORD_STALE")
        path_rev_mismatch = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.rev2.md", raw_prd)
        self.assertFalse(path_rev_mismatch["ok"])
        self.assertEqual(path_rev_mismatch["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_prd_v2)["artifact"]["rev"], 2)

        # 3c) 机器事实不可读传播（P1-7）：损坏 coverage.json 或 drawings/REGISTRY.json 阻止放行
        bad_root = self.tmp / "c01_bad_facts"
        bad_root.mkdir()
        raw_bad_prd = self._write_doc(bad_root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs))
        self._write_doc(bad_root, "reqdiscuss/demo/coverage.json", "{corrupt-json")
        bad_prd_in = review_checks.document_receipt_inputs(bad_root, "prd", "prd/PRD-0001.md", raw_bad_prd)
        self.assertFalse(bad_prd_in["ok"])
        self.assertEqual(bad_prd_in["code"], "E_RUBRIC_FACTS_UNREADABLE")
        adp_bf, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []})
        bf_res = doc_review.run_document_review(bad_prd_in, raw_bad_prd, groups, self._probe_for(groups, 0), execute=adp_bf.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(bf_res.ok)
        self.assertEqual(bf_res.code, "E_RUBRIC_FACTS_UNREADABLE")

        # 3d) 内容寻址无碰撞（P2-4）+ 启动/解码失败摘要保留（P2-6）
        r1_adp, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "run1", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []})
        r2_adp, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "run2-diff", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []})
        ok_r1 = doc_review.run_document_review(inputs, raw_prd, groups, self._probe_for(groups, 0), execute=r1_adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        ok_r2 = doc_review.run_document_review(inputs, raw_prd, groups, self._probe_for(groups, 0), execute=r2_adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(ok_r1.ok and ok_r2.ok)
        self.assertNotEqual(ok_r1.report["input"]["doc_receipt"]["path"], ok_r2.report["input"]["doc_receipt"]["path"])
        combined_files = {**ok_r1.files, **ok_r2.files}
        self.assertTrue(review_checks.verify_document_receipt(ok_r1.report, inputs["artifact"], inputs["scope"], file_reader=combined_files.__getitem__, raw=raw_prd, **self._exec_host(ok_r1, author))["ok"])
        self.assertTrue(review_checks.verify_document_receipt(ok_r2.report, inputs["artifact"], inputs["scope"], file_reader=combined_files.__getitem__, raw=raw_prd, **self._exec_host(ok_r2, author))["ok"])

        # 启动异常、超限输出与无效答卷均按尝试精确绑定摘要（P2-4, P2-6），不同时点失败落点不碰撞（P2-3）
        g2 = self._groups()[:2]
        def launch_fail_only(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            raise OSError("spawn boom")
        lf1 = doc_review.run_document_review(inputs, raw_prd, groups, self._probe_for(groups, 0), execute=channel_adapter.ChannelAdapter(runner=launch_fail_only).execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T12:00:00+08:00")
        lf2 = doc_review.run_document_review(inputs, raw_prd, groups, self._probe_for(groups, 0), execute=channel_adapter.ChannelAdapter(runner=launch_fail_only).execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T12:05:00+08:00")
        self.assertNotEqual(lf1.failure_path, lf2.failure_path)
        self.assertEqual(lf1.failure_path, f"reviews/attempts/PRD-0001.rev1.{canonical.sha256_hex(lf1.failure_bytes)}.fail.json")

        bad_payload_str = json.dumps({"items": ["not-a-dict"]})
        bad_payload_sha = canonical.sha256_hex(bad_payload_str.encode("utf-8"))
        def oversize_then_bad(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            req_hash = _extract_request_hash(prompt_file)
            stderr.write_bytes(b"")
            if "codex" in argv[0]:
                big_receipt = json.dumps({"request_hash": req_hash, "result": {"items": [], "pad": "X" * 3000}}, ensure_ascii=False)
                stdout.write_text(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": big_receipt}}, ensure_ascii=False) + "\n{\"type\":\"turn.completed\"}\n", encoding="utf-8")
                return channel_adapter.ProcessResult(0)
            stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": bad_payload_str, "structured_output": {"request_hash": req_hash, "state": "succeeded"}}}, ensure_ascii=False) + "\n", encoding="utf-8")
            return channel_adapter.ProcessResult(0)
        ex_res = doc_review.run_document_review(inputs, raw_prd, g2, self._probe_for(g2, 0), execute=channel_adapter.ChannelAdapter(runner=oversize_then_bad).execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_answer_bytes=1024)
        self.assertFalse(ex_res.ok)
        self.assertEqual(len(ex_res.receipt["exits"]), 2)
        self.assertIsNone(ex_res.receipt["exits"][0]["answer_sha256"])  # 超限跳过解码不得串用第 2 次摘要
        self.assertEqual(ex_res.receipt["exits"][1]["terminal"], "invalid_answer")
        self.assertEqual(ex_res.receipt["exits"][1]["answer_sha256"], bad_payload_sha)
        # 默认执行路径（execute=None）同样按尝试精确绑定坏答卷摘要且保留回退探针（R3 P2-3）
        def_adp = channel_adapter.ChannelAdapter(runner=oversize_then_bad)
        fb_probed = []
        orig_probe = def_adp.probe
        def _spy_probe(grp):
            fb_probed.append(grp["channel"])
            return orig_probe(grp)
        def_adp.probe = _spy_probe  # type: ignore[method-assign]
        with patch.object(channel_adapter, "_default", def_adp):
            ex_def = doc_review.run_document_review(inputs, raw_prd, g2, self._probe_for(g2, 0), execute=None, request=None, author_channel=author, at=at, max_answer_bytes=1024)
        self.assertFalse(ex_def.ok)
        self.assertEqual(len(ex_def.receipt["exits"]), 2)
        self.assertIsNone(ex_def.receipt["exits"][0]["answer_sha256"])
        self.assertEqual(ex_def.receipt["exits"][1]["answer_sha256"], bad_payload_sha)
        self.assertEqual(fb_probed, ["agy"])
        # 直接抛出 OSError 未返回 ExecResult 时，不拿 prompt_sha256 冒充 request_hash（R3 P1-2）
        def raw_os_err(grp, req):
            raise OSError("pre-exec boom")
        pre_err = doc_review.run_document_review(inputs, raw_prd, groups, self._probe_for(groups, 0), execute=raw_os_err, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertIsNone(pre_err.receipt["exits"][0]["exit_code"])
        self.assertEqual(pre_err.receipt["exits"][0]["request_hash"], "")
        self.assertTrue(doc_review.is_hex64(pre_err.receipt["exits"][0]["prompt_sha256"]))
        self.assertIsNone(lf1.receipt["exits"][0]["exit_code"])
        self.assertTrue(doc_review.is_hex64(lf1.receipt["exits"][0]["request_hash"]))
        self.assertTrue(doc_review.is_hex64(lf1.receipt["exits"][0]["prompt_sha256"]))

        # 3e) 当前 pin 坏 hash、缺必需上游 pin、已注册前版快照不可读均 fail-closed（P1-4）
        bad_pin_root = self.tmp / "c01_bad_pins"
        bad_pin_root.mkdir()
        prd_bp = self._register_prd(bad_pin_root, 1, reqs, acs)
        arch_bp = self._register_arch(bad_pin_root, 1, prd_bp, ["REQ-01"])
        wrong_prd_pin = {**prd_bp, "hash": "0" * 64}
        t1_bp = {"task_id": "T01", "title": "t1", "kind": "build", "depends_on": [], "steps": [{"n": 1, "intent": "green", "do": "d", "expect": "e", "run": {"id": "C-01", "cmd": "{python} -m unittest", "expect_exit": 0}}], "deliverables": [], "expected": [], "done_when": {"evidence": ["C-01"], "fail": []}, "must_not": [], "traces": {"prd": {k: wrong_prd_pin[k] for k in ("id", "rev", "hash")}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "touches": [], "declarations": {"authority_of": [], "owners": [], "writes": [], "created": [], "modified": []}}
        raw_bp_drw = self._write_doc(bad_pin_root, "drawings/DRW-0001.md", self._drawing_md(1, wrong_prd_pin, arch_bp, [t1_bp]))
        bp_drw_in = review_checks.document_receipt_inputs(bad_pin_root, "drawing", "drawings/DRW-0001.md", raw_bp_drw)
        self.assertFalse(bp_drw_in["ok"])
        self.assertEqual(bp_drw_in["code"], "E_REVIEW_RECORD_STALE")
        no_prd_arch = self._arch_md(2, prd_bp, ["REQ-01"]).replace('"prd":', '"unused_prd":')
        raw_no_prd_arch = self._write_doc(bad_pin_root, "arch/ARCH-0001.md", no_prd_arch)
        self.assertFalse(review_checks.document_receipt_inputs(bad_pin_root, "arch", "arch/ARCH-0001.md", raw_no_prd_arch)["ok"])
        # 已注册 PRD rev1 快照文件丢失 → PRD rev2 不可当成空差异
        (bad_pin_root / "prd" / "PRD-0001.rev1.json").unlink()
        raw_bp_prd2 = self._write_doc(bad_pin_root, "prd/PRD-0001.md", self._prd_md(2, reqs, acs))
        miss_prev_in = review_checks.document_receipt_inputs(bad_pin_root, "prd", "prd/PRD-0001.md", raw_bp_prd2)
        self.assertFalse(miss_prev_in["ok"])
        self.assertEqual(miss_prev_in["code"], "E_RUBRIC_FACTS_UNREADABLE")

        # 四类文档各自用既有 rubric 执行并产出独立通过候选
        root_clean = self.tmp / "c01_four"
        root_clean.mkdir()
        prd_pin_c = self._register_prd(root_clean, 1, reqs, acs)
        arch_pin_c = self._register_arch(root_clean, 1, prd_pin_c, ["REQ-01"])
        raw_arch_c = self._write_doc(root_clean, "arch/ARCH-0001.md", self._arch_md(2, prd_pin_c, ["REQ-01", "REQ-02"]))
        t1 = {"task_id": "T01", "title": "t1", "kind": "build", "depends_on": [], "steps": [{"n": 1, "intent": "green", "do": "d", "expect": "e", "run": {"id": "C-01", "cmd": "{python} -m unittest", "expect_exit": 0}}], "deliverables": [], "expected": [], "done_when": {"evidence": ["C-01"], "fail": []}, "must_not": [], "traces": {"prd": {k: prd_pin_c[k] for k in ("id", "rev", "hash")}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01", "AC-02"]}, "touches": [], "declarations": {"authority_of": [], "owners": [], "writes": [], "created": [], "modified": []}}
        raw_drw_c = self._write_doc(root_clean, "drawings/DRW-0001.md", self._drawing_md(1, prd_pin_c, arch_pin_c, [t1]))
        raw_ms_c = self._write_doc(root_clean, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin_c, arch_pin_c, ["REQ-01"]))
        raw_prd_c = self._write_doc(root_clean, "prd/PRD-0002.md", self._prd_md(1, reqs, acs).replace("PRD-0001", "PRD-0002"))

        arch_rub, arch_lines = self._arch_rubric_payload("REQ-01")
        cases = [
            ("prd", "prd/PRD-0002.md", raw_prd_c, root_clean, self._prd_baseline_rubric("REQ-01"), None, "PRD-0002"),
            ("arch", "arch/ARCH-0001.md", raw_arch_c, root_clean, arch_rub, {"lines": arch_lines}, "ARCH-MARKER-REV2"),
            ("drawing", "drawings/DRW-0001.md", raw_drw_c, root_clean, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01"]), None, "DRW-MARKER-DRW-0001-REV1"),
            ("milestones", "docs/MILESTONES.draft.md", raw_ms_c, root_clean, self._milestones_baseline_rubric("REQ-01"), None, "MS-MARKER-001"),
        ]
        for dtype, rpath, rbytes, rroot, rub_obj, extra_cov, expected_body_tok in cases:
            with self.subTest(doc_type=dtype):
                d_in = review_checks.document_receipt_inputs(rroot, dtype, rpath, rbytes)
                self.assertTrue(d_in["ok"], d_in["findings"])

                def ok_ans(pt: str, _rub=rub_obj, _ec=extra_cov) -> dict:
                    p, sha, keys, lines = self._parse_prompt_meta(pt)
                    its = []
                    for k in keys:
                        ln, q = self._find_line(lines, k)
                        its.append({"key": k, "verdict": "clear", "reason": f"ok {k}", "evidence": {"material": p, "line": ln, "quote": q}})
                    out = {"snapshot_sha256": sha, "items": its, "rubric": _rub, "findings": []}
                    if _ec:
                        out["coverage"] = _ec
                    return out

                adp, seen_p, _ = self._doc_adapter(ok_ans)
                r = doc_review.run_document_review(d_in, rbytes, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
                self.assertTrue(r.ok, r.findings)
                self.assertIn(expected_body_tok, seen_p[0])
                self.assertIn(review_rubric.RUBRIC, seen_p[0])
                self.assertTrue(r.report["reviewer"]["independence_declared"])
                self.assertEqual(r.receipt["exits"][0]["exit_code"], 0)
                if dtype == "drawing":
                    # 题面交付适用上游材料，支持引用上游已展示行并可重放；未展示行拒绝（P1-5）
                    arch_mat = "arch/ARCH-0001.rev1.md"
                    shown_ln, shown_txt = d_in["upstream_excerpts"][arch_mat][0]
                    self.assertIn(shown_txt, seen_p[0])
                    def up_cite_ans(pt: str, _rub=rub_obj) -> dict:
                        p, sha, keys, lines = self._parse_prompt_meta(pt)
                        its = []
                        for k in keys:
                            if k == "T01":
                                its.append({"key": k, "verdict": "clear", "reason": "cited upstream arch", "evidence": {"material": arch_mat, "line": shown_ln, "quote": shown_txt[:12].strip()}})
                            else:
                                ln, q = self._find_line(lines, k)
                                its.append({"key": k, "verdict": "clear", "reason": f"ok {k}", "evidence": {"material": p, "line": ln, "quote": q}})
                        return {"snapshot_sha256": sha, "items": its, "rubric": _rub, "findings": []}
                    adp_up, _, _ = self._doc_adapter(up_cite_ans)
                    r_up = doc_review.run_document_review(d_in, rbytes, groups, self._probe_for(groups, 0), execute=adp_up.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
                    self.assertTrue(r_up.ok, r_up.findings)
                    up_host = self._exec_host(r_up, author)
                    rep_up = review_checks.verify_document_receipt(r_up.report, d_in["artifact"], d_in["scope"], file_reader=r_up.files.__getitem__, raw=rbytes, root=rroot, **up_host)
                    self.assertTrue(rep_up["ok"], rep_up["findings"])
                    # 篡改收据 upstream_lines 加入未展示行 → 重放重算展示清单并拒绝 E_REVIEW_RECORD_STALE（R3 P1-5）
                    t_rec = json.loads(json.dumps(r_up.receipt))
                    t_rec["upstream_lines"][arch_mat] = sorted(set(t_rec["upstream_lines"][arch_mat]) | {99})
                    t_rb = canonical.canonical_bytes(t_rec) + b"\n"
                    t_rep = json.loads(json.dumps(r_up.report))
                    t_rpath = self._rebind_bundle_blob(t_rep["input"]["doc_receipt"], t_rb)
                    t_files = {**r_up.files, t_rpath: t_rb}
                    self.assertEqual(review_checks.verify_document_receipt(t_rep, d_in["artifact"], d_in["scope"], file_reader=t_files.__getitem__, raw=rbytes, root=rroot, **up_host)["code"], "E_REVIEW_RECORD_STALE")
                    # 清空收据 pins/upstream_lines（即使逐项引文都在候选正文）→ root 重放以候选权威 pins 拒绝；upstream_excerpts 路径删材料哈希同拒（R4 P1-5）
                    clr_rec = json.loads(json.dumps(r.receipt))
                    clr_rec["pins"] = []
                    clr_rec["upstream_lines"] = {}
                    clr_rb = canonical.canonical_bytes(clr_rec) + b"\n"
                    clr_rep = json.loads(json.dumps(r.report))
                    clr_rpath = self._rebind_bundle_blob(clr_rep["input"]["doc_receipt"], clr_rb)
                    self.assertEqual(review_checks.verify_document_receipt(clr_rep, d_in["artifact"], d_in["scope"], file_reader={**r.files, clr_rpath: clr_rb}.__getitem__, raw=rbytes, root=rroot, **self._exec_host(r, author))["code"], "E_REVIEW_RECORD_STALE")
                    no_mat_rep = json.loads(json.dumps(r_up.report))
                    no_mat_rep["input"]["materials"].pop(arch_mat, None)
                    no_mat = review_checks.verify_document_receipt(no_mat_rep, d_in["artifact"], d_in["scope"], file_reader=r_up.files.__getitem__, raw=rbytes, root=rroot, **up_host)
                    self.assertEqual(no_mat["code"], "E_REVIEW_RECORD_STALE")
                    self.assertEqual([f["path"] for f in no_mat["findings"]], ["/input/materials"])
                    # 已验证上游材料磁盘不可读时生产边界 fail-closed（R3 P1-5）
                    arch_snap = rroot / arch_mat
                    saved_arch = arch_snap.read_bytes()
                    try:
                        arch_snap.unlink()
                        self.assertFalse(review_checks.document_receipt_inputs(rroot, dtype, rpath, rbytes)["ok"])
                    finally:
                        arch_snap.write_bytes(saved_arch)

        # 4) 切换接缝：只接受宿主受信 EffectivePolicy，拒绝报告自报对象
        self.assertFalse(doc_review.requires_doc_receipt(None, kind="prd", object_at=at))
        with self.assertRaises(TypeError):
            doc_review.requires_doc_receipt({"effective_at": at}, kind="prd", object_at=at)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            doc_review.requires_doc_receipt(doc_review.EffectivePolicy("2026-12-01T12:00:00"), kind="prd", object_at=at)
        pol = doc_review.EffectivePolicy("2026-12-01T12:00:00+08:00", trusted_source="ledger:seq=10")
        self.assertFalse(doc_review.requires_doc_receipt(pol, kind="prd", object_at="2026-12-01T11:59:59+08:00"))
        self.assertTrue(doc_review.requires_doc_receipt(pol, kind="prd", object_at="2026-12-01T12:00:00+08:00"))
        self.assertTrue(doc_review.requires_doc_receipt(pol, kind="prd", object_at=None))

    def test_unknown_duplicate_or_forged_evidence_rejected(self) -> None:
        """C-02（AC-234/c2）：未知键、重复键、伪造材料、错引行号与快照不匹配均拒绝；doc_review 不反向导入 review_checks。"""
        imported = _imported_modules(Path(doc_review.__file__).read_text(encoding="utf-8"))
        self.assertTrue(all(bad not in name for name in imported for bad in ("review_checks", "review.py", "channel_adapter", "prd")), imported)
        self.assertNotIn("review_checks", imported)

        root = self.tmp / "c02"
        root.mkdir()
        groups = self._groups()[:1]
        author = {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"
        reqs = [{"req_id": "REQ-01", "statement": "规则文本", "origin": "user", "source_refs": ["codist/demo#01"], "acceptance": ["AC-01", "AC-02"]}]
        acs = [
            {"ac_id": "AC-01", "criterion": "判据甲", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
            {"ac_id": "AC-02", "criterion": "判据乙", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
        ]
        raw = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs, extra_prose="HEADER-LINE-ONLY"))
        inputs = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw)
        self.assertTrue(inputs["ok"])

        def make_valid_items(prompt_text: str) -> tuple[str, str, list[dict]]:
            path, sha, keys, lines = self._parse_prompt_meta(prompt_text)
            items = []
            for k in keys:
                ln, q = self._find_line(lines, k)
                items.append({"key": k, "verdict": "clear", "reason": f"ok {k}", "evidence": {"material": path, "line": ln, "quote": q}})
            return path, sha, items

        scenarios = ("unknown_key", "padded_key", "duplicate_key", "forged_material", "wrong_line_quote", "snapshot_mismatch", "unhashable_verdict", "non_dict_finding", "bad_finding_status")
        for kind in scenarios:
            with self.subTest(case=kind):
                def bad_ans(pt: str, _k=kind) -> dict:
                    path, sha, items = make_valid_items(pt)
                    findings: list = []
                    if _k == "unknown_key":
                        items.append({"key": "AC-999", "verdict": "clear", "reason": "extra", "evidence": {"material": path, "line": 1, "quote": "PRD-0001"}})
                    elif _k == "padded_key":
                        items[0]["key"] = f" {items[0]['key']} "
                    elif _k == "duplicate_key":
                        items.append(dict(items[0]))
                    elif _k == "forged_material":
                        items[0]["evidence"] = {"material": "prd/FORGED.md", "line": 1, "quote": "AC-01"}
                    elif _k == "wrong_line_quote":
                        items[0]["evidence"] = {"material": path, "line": 1, "quote": "AC-01"}
                    elif _k == "snapshot_mismatch":
                        sha = "0" * 64
                    elif _k == "unhashable_verdict":
                        items[0]["verdict"] = ["clear"]
                    elif _k == "non_dict_finding":
                        findings = ["bad-string-finding"]
                    elif _k == "bad_finding_status":
                        findings = [{"severity": "P1", "status": [], "code": "E_RUBRIC_PRD_UNVERIFIABLE", "path": "/", "message": "x"}]
                    return {
                        "snapshot_sha256": sha, "items": items,
                        "coverage": {"anchors": [], "req_refs": ["REQ-01"], "ac_refs": ["AC-01", "AC-02"], "tasks": []},
                        "rubric": self._prd_baseline_rubric("REQ-01"), "findings": findings,
                    }

                adp, _, _ = self._doc_adapter(bad_ans)
                res = doc_review.run_document_review(inputs, raw, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
                self.assertFalse(res.ok)
                self.assertEqual(res.verdict, "fail")
                self.assertFalse(res.report["reviewer"]["independence_declared"])
                self.assertEqual(res.receipt["verdict"], "fail")
                self.assertFalse(res.receipt["independence"]["declared"])
                if kind == "unknown_key":
                    self.assertEqual(res.receipt["summary"]["unknown_keys"], ["AC-999"])
                    self.assertNotIn("AC-999", res.report["coverage"]["ac_refs"])
                elif kind == "duplicate_key":
                    dup = res.receipt["summary"]["duplicate_keys"][0]
                    self.assertNotIn(dup, res.report["coverage"]["ac_refs"] + res.report["coverage"]["req_refs"])
                elif kind in ("forged_material", "wrong_line_quote"):
                    self.assertTrue(res.receipt["summary"]["forged_evidence"])
                    self.assertGreaterEqual(res.receipt["summary"]["missing_count"], 1)
                elif kind == "snapshot_mismatch":
                    self.assertEqual(res.code, "E_REVIEW_RECORD_STALE")

        # 2) 长行跨分片错引拒绝 + materials_text 不能覆盖已核对 raw（P1-10）
        long_line = "REQ-01 " + ("A" * 3000) + " SECOND-HALF-ONLY-TOKEN " + ("B" * 3000)
        raw_long = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs, extra_prose=long_line))
        long_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_long, max_prompt_bytes=3600)
        long_in["materials_text"] = {"prd/PRD-0001.md": "FORGED-OVERRIDE\nSECOND-HALF-ONLY-TOKEN\n"}
        def cross_slice_quote(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = []
            for k in keys:
                ln, q = self._find_line(lines, k)
                if k == "REQ-01":
                    self.assertNotIn("SECOND-HALF-ONLY-TOKEN", pt)
                    items.append({"key": k, "verdict": "clear", "reason": "forged cross half", "evidence": {"material": path, "line": ln, "quote": "SECOND-HALF-ONLY-TOKEN"}})
                else:
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln, "quote": q}})
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        adp_cs, _, _ = self._doc_adapter(cross_slice_quote)
        cs_res = doc_review.run_document_review(long_in, raw_long, groups, self._probe_for(groups, 0), execute=adp_cs.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=3600)
        self.assertFalse(cs_res.ok)
        self.assertTrue(any("quote_not_at_line" in fe["reason"] for fe in cs_res.receipt["summary"]["forged_evidence"]), cs_res.receipt["summary"])

        # 3) 异构多分片 rubric 合并（P1-8）：分片分别答不同问题合并通过；冲突拒绝；全分片独立性校验（P1-9）
        def split_rubric_ans(pt: str, *, conflict: bool = False) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            all_qs = list(review_rubric.PRD_BASELINE_QUESTIONS)
            if "shard=1/" in pt:
                qs = {q.id: {"verdict": "clear", "evidence": ["REQ-01"]} for q in all_qs[:3]}
            elif "shard=2/" in pt:
                qs = {q.id: {"verdict": "clear", "evidence": ["REQ-01"]} for q in all_qs[3:]}
                if conflict:
                    qs[all_qs[0].id] = {"verdict": "finding", "evidence": ["REQ-01"]}
            else:
                qs = {}
            return {"snapshot_sha256": sha, "items": items, "rubric": {"questions": qs} if qs else {}, "findings": []}
        adp_m, _, _ = self._doc_adapter(lambda pt: split_rubric_ans(pt, conflict=False))
        merged_res = doc_review.run_document_review(long_in, raw_long, groups, self._probe_for(groups, 0), execute=adp_m.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=3600)
        self.assertTrue(merged_res.ok, merged_res.findings)
        adp_cf, _, _ = self._doc_adapter(lambda pt: split_rubric_ans(pt, conflict=True))
        cf_res = doc_review.run_document_review(long_in, raw_long, groups, self._probe_for(groups, 0), execute=adp_cf.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=3600)
        self.assertFalse(cf_res.ok)
        self.assertEqual(cf_res.code, "E_FIELD_OUT_OF_RANGE")

        # 分片 1 走作者同通道，分片 2 走独立通道 → 整份报告不得声明独立（P1-9）
        g2 = self._groups()[:2]
        same_author = {"provider": g2[0]["provider"], "model": g2[0]["model"]}
        def mixed_chan_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            text = _read_prompt_text(prompt_file)
            if "shard=2/" in text and "codex" in argv[0]:
                stderr.write_text("force fallback to group 1\n", encoding="utf-8")
                return channel_adapter.ProcessResult(7)
            req_hash = _extract_request_hash(prompt_file)
            ans = split_rubric_ans(text, conflict=False)
            stderr.write_bytes(b"")
            if "codex" in argv[0]:
                receipt = json.dumps({"request_hash": req_hash, "result": ans}, ensure_ascii=False)
                stdout.write_text(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": receipt}}, ensure_ascii=False) + "\n{\"type\":\"turn.completed\"}\n", encoding="utf-8")
            else:
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": json.dumps(ans, ensure_ascii=False), "structured_output": {"request_hash": req_hash, "state": "succeeded"}}}, ensure_ascii=False) + "\n", encoding="utf-8")
            return channel_adapter.ProcessResult(0)
        mix_res = doc_review.run_document_review(long_in, raw_long, g2, self._probe_for(g2, 0), execute=channel_adapter.ChannelAdapter(runner=mixed_chan_runner).execute, request=channel_adapter.ExecRequest, author_channel=same_author, at=at, max_prompt_bytes=3600)
        self.assertTrue(mix_res.ok, mix_res.findings)
        self.assertFalse(mix_res.report["reviewer"]["independence_declared"])
        self.assertFalse(mix_res.receipt["independence"]["declared"])

        # 4) 单项证据撑破分片上限拒绝（P2-2）+ 最终 schema 校验失败收据与失败报告一致（P2-3）
        adp_big_r, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "R" * 900, "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []})
        over_res = doc_review.run_document_review(inputs, raw, groups, self._probe_for(groups, 0), execute=adp_big_r.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_shard_bytes=600)
        self.assertFalse(over_res.ok)
        self.assertEqual(over_res.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(over_res.receipt["verdict"], "fail")
        for es in over_res.receipt["evidence_shards"]:
            self.assertLessEqual(len(over_res.files[es["path"]]), 600)

        adp_ok_s, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []})
        bad_at_res = doc_review.run_document_review(inputs, raw, groups, self._probe_for(groups, 0), execute=adp_ok_s.execute, request=channel_adapter.ExecRequest, author_channel=author, at="not-an-iso-time")
        self.assertFalse(bad_at_res.ok)
        self.assertEqual(bad_at_res.verdict, "fail")
        self.assertEqual(bad_at_res.receipt["verdict"], "fail")
        self.assertFalse(bad_at_res.receipt["independence"]["declared"])
        self.assertIsNotNone(bad_at_res.failure_report)
        self.assertEqual(bad_at_res.failure_report["receipt"]["sha256"], bad_at_res.report["input"]["doc_receipt"]["sha256"])

    def test_delta_coverage_needs_prior_evidence(self) -> None:
        """C-03（AC-234/c3 & W-04）：delta 仅继承可信前报未变项并留来源；篡改前报/改输入/错候选版均拒；等价切片 pin 换版不拒。"""
        root = self.tmp / "c03"
        root.mkdir()
        groups = self._groups()[:1]
        author = {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"

        reqs1 = [
            {"req_id": "REQ-01", "statement": "不变需求一", "origin": "user", "source_refs": ["codist/demo#01"], "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "旧版需求二", "origin": "user", "source_refs": ["codist/demo#02"], "acceptance": ["AC-02"]},
        ]
        acs1 = [
            {"ac_id": "AC-01", "criterion": "不变验收一", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
            {"ac_id": "AC-02", "criterion": "旧版验收二", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
        ]
        raw1 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        in1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw1)

        def full_prd_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": f"base {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}

        adp1, _, _ = self._doc_adapter(full_prd_ans)
        prior_res = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(prior_res.ok, prior_res.findings)

        # 注册 PRD rev1 与 ARCH rev1，使 PRD rev2 进入 delta + 档位=仅架构完成
        prd_pin1 = self._register_prd(root, 1, reqs1, acs1)
        arch_pin1 = self._register_arch(root, 1, prd_pin1, ["REQ-01", "REQ-02"])

        reqs2 = [reqs1[0], {**reqs1[1], "statement": "新版需求二（已修改）"}]
        acs2 = [acs1[0], {**acs1[1], "criterion": "新版验收二（已修改）"}]
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs2))
        in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(prior_res, author, raw=raw1))
        self.assertTrue(in2["ok"], in2["findings"])
        self.assertEqual(in2["axes"]["mode"], "delta")

        # 1) 正例：模型只审变更项 REQ-02/AC-02；REQ-01/AC-01 从已验证前报继承并保留来源
        delta_rubric = {"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}

        def delta_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            self.assertEqual(sorted(keys), ["AC-02", "REQ-02"])
            items = [{"key": k, "verdict": "clear", "reason": f"delta {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": delta_rubric, "findings": []}

        adp2, _, _ = self._doc_adapter(delta_ans)
        delta_res = doc_review.run_document_review(in2, raw2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(delta_res.ok, delta_res.findings)
        self.assertEqual(delta_res.report["coverage"]["req_refs"], ["REQ-01", "REQ-02"])
        self.assertEqual(delta_res.report["coverage"]["ac_refs"], ["AC-01", "AC-02"])
        by_key = {it["key"]: it for sh in delta_res.shards for it in sh["items"]}
        self.assertEqual(by_key["REQ-01"]["source"], "inherited")
        self.assertEqual(by_key["REQ-01"]["inherited_from"]["artifact_rev"], 1)
        self.assertEqual(by_key["REQ-01"]["inherited_from"]["artifact_sha256"], in1["artifact"]["sha256"])
        self.assertEqual(by_key["REQ-02"]["source"], "current")
        self.assertTrue(review_checks.verify_document_receipt(delta_res.report, in2["artifact"], in2["scope"], file_reader=delta_res.files.__getitem__, raw=raw2, root=root, trusted_exec_sha256=delta_res.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author, expected_inherited=in2["inherited"])["ok"])
        self.assertEqual(review_checks.verify_document_receipt(delta_res.report, in2["artifact"], in2["scope"], file_reader=delta_res.files.__getitem__, raw=raw2)["code"], "E_REVIEW_RECORD_STALE")

        # 1a) 三代继承（rev1 -> rev2 -> rev3）：区分注册内容摘要与原文字节摘要，缺祖先三件套或篡改祖先均拒，完整可回读则通过（R3 P1-3）
        self._register_prd(root, 2, reqs2, acs2)
        reqs3 = [reqs1[0], {**reqs2[1], "statement": "第三版需求二（再次修改）"}]
        raw3 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs3, acs2))
        # 无 prior_chain（读不到 rev1 报告/收据/分片/原始答卷）→ 拒绝 E_REVIEW_RECORD_STALE
        in3_nochain = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(delta_res, author, raw=raw2))
        self.assertFalse(in3_nochain["ok"])
        self.assertEqual(in3_nochain["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_nochain["inherited"], {})
        # 提供完整可回读的 rev1 祖先三件套 → 三代继承通过且保留 REQ-01/AC-01
        chain_ok = {1: self._chain_entry(prior_res, author, raw=raw1)}
        in3_ok = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(delta_res, author, raw=raw2), prior_chain=chain_ok)
        self.assertTrue(in3_ok["ok"], in3_ok["findings"])
        self.assertIn(("req_refs", "REQ-01"), in3_ok["inherited"])
        self.assertIn(("ac_refs", "AC-01"), in3_ok["inherited"])
        self.assertNotIn(("req_refs", "REQ-02"), in3_ok["inherited"])
        # 篡改祖先 rev1 报告 → 三代继承失败 E_REVIEW_RECORD_STALE
        bad_anc_rep = json.loads(json.dumps(prior_res.report))
        bad_anc_rep["brief"] = "tampered ancestor brief"
        in3_badanc = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(delta_res, author, raw=raw2), prior_chain={1: {**chain_ok[1], "report": bad_anc_rep}})
        self.assertFalse(in3_badanc["ok"])
        self.assertEqual(in3_badanc["code"], "E_REVIEW_RECORD_STALE")
        # rev3 将 REQ-02 改回 rev1 并传入合法 rev1 前报 → delta 事实基线仍为最新注册版 rev2，REQ-02 不得跳到 rev1 继承；缺 rev2 受信窗口时未改项归 prior_evidence_unverifiable，补 rev2 受信窗口后 REQ-01 合法继承
        raw3_revert = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs1, acs1))
        in3_rev_nowin = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3_revert, **self._prior_args(prior_res, author, raw=raw1))
        self.assertTrue(in3_rev_nowin["ok"], in3_rev_nowin["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), in3_rev_nowin["inherited"])
        self.assertEqual(in3_rev_nowin["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        in3_rev = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3_revert, **self._prior_args(prior_res, author, raw=raw1), prior_chain={2: self._chain_entry(delta_res, author, raw=raw2)})
        self.assertTrue(in3_rev["ok"], in3_rev["findings"])
        self.assertNotEqual(in3_rev["previous_item_digests"][("req_refs", "REQ-02")], in3_rev["item_digests"][("req_refs", "REQ-02")])
        self.assertEqual(in3_rev["previous_item_digests"][("req_refs", "REQ-02")], in2["item_digests"][("req_refs", "REQ-02")])
        self.assertNotIn(("req_refs", "REQ-02"), in3_rev["inherited"])
        self.assertIn(("req_refs", "REQ-02"), in3_rev["delta_current"])
        self.assertIn(("req_refs", "REQ-01"), in3_rev["inherited"])
        # 回到 rev2 语义继续后续子用例（清理临时注册的 rev2 需要独立子根，故这里用独立子根测试改 AC-01）
        root_sub = self.tmp / "c03_sub"
        root_sub.mkdir()
        self._register_prd(root_sub, 1, reqs1, acs1)
        self._register_arch(root_sub, 1, prd_pin1, ["REQ-01", "REQ-02"])
        raw_ac1_chg = self._write_doc(root_sub, "prd/PRD-0001.md", self._prd_md(2, reqs1, [{**acs1[0], "criterion": "被修改后的 AC-01 判据"}, acs1[1]]))
        in_ac1_chg = review_checks.document_receipt_inputs(root_sub, "prd", "prd/PRD-0001.md", raw_ac1_chg, **self._prior_args(prior_res, author, raw=raw1))
        self.assertTrue(in_ac1_chg["ok"], in_ac1_chg["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), in_ac1_chg["inherited"])
        self.assertNotIn(("ac_refs", "AC-01"), in_ac1_chg["inherited"])
        self.assertIn(("req_refs", "REQ-02"), in_ac1_chg["inherited"])
        root = root_sub
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs2))

        # 2) 反例：篡改前报分片字节 / 改外层结论冒充通过独立 / 前报快照失真 → 不继承并拒绝 E_REVIEW_RECORD_STALE，即使模型主动答全未改项仍为 missing 且不进 coverage
        tampered_files = dict(prior_res.files)
        first_shard_path = prior_res.receipt["evidence_shards"][0]["path"]
        tampered_files[first_shard_path] = tampered_files[first_shard_path] + b" "
        tamp_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(prior_res, author, raw=raw1, files=tampered_files))
        self.assertFalse(tamp_in["ok"])
        self.assertEqual(tamp_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(tamp_in["inherited"], {})
        self.assertEqual(tamp_in["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        def answer_all_scope(pt: str) -> dict:
            path, sha, _keys, lines = self._parse_prompt_meta(pt)
            its = [{"key": k, "verdict": "clear", "reason": f"forced {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in ("REQ-01", "REQ-02", "AC-01", "AC-02")]
            return {"snapshot_sha256": sha, "items": its, "rubric": delta_rubric, "findings": []}
        adp_t, _, _ = self._doc_adapter(answer_all_scope)
        tampered_res = doc_review.run_document_review(tamp_in, raw2, groups, self._probe_for(groups, 0), execute=adp_t.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(tampered_res.ok)
        self.assertEqual(tampered_res.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(tampered_res.receipt["summary"]["inherited_count"], 0)
        tamp_by_key = {it["key"]: it for sh in tampered_res.shards for it in sh["items"]}
        self.assertEqual(tamp_by_key["REQ-01"]["status"], "missing")
        self.assertEqual(tamp_by_key["REQ-01"]["reason"], "prior_evidence_stale")
        self.assertNotIn("REQ-01", tampered_res.report["coverage"]["req_refs"])
        self.assertNotIn("AC-01", tampered_res.report["coverage"]["ac_refs"])

        # 前报实际因阻断 finding 失败（收据 verdict=fail / independence=False），仅篡改外层 conclusion=pass & independence_declared=True → 拒 E_REVIEW_RECORD_STALE（P1-3）
        def fail_prior_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            its = [{"key": k, "verdict": "finding" if k == "REQ-01" else "clear", "reason": "blk", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            rub = self._prd_baseline_rubric("REQ-01")
            rub["questions"]["prd-baseline#1"]["verdict"] = "finding"
            return {"snapshot_sha256": sha, "items": its, "rubric": rub, "findings": [{"severity": "P1", "code": "E_RUBRIC_PRD_UNVERIFIABLE", "path": "/requirements/REQ-01", "message": "blk", "evidence": ["REQ-01"]}]}
        adp_fp, _, _ = self._doc_adapter(fail_prior_ans)
        fail_prior_res = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp_fp.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertFalse(fail_prior_res.ok)
        spoofed_outer = json.loads(json.dumps(fail_prior_res.report))
        spoofed_outer["conclusion"] = "pass"
        spoofed_outer["reviewer"]["independence_declared"] = True
        spoof_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **{**self._prior_args(fail_prior_res, author, raw=raw1), "prior_report": spoofed_outer})
        self.assertFalse(spoof_in["ok"])
        self.assertEqual(spoof_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(spoof_in["inherited"], {})
        # 保留含阻断 finding 的原答卷，删报告 findings 且重绑收据/exec 把结论改成 pass → 仍从原答卷重建阻断并拒 E_REVIEW_RECORD_STALE（R4 P1-3）
        scrub_rep = json.loads(json.dumps(fail_prior_res.report))
        scrub_rep["findings"] = []
        scrub_rep["conclusion"] = "pass"
        scrub_rep["reviewer"]["independence_declared"] = True
        scrub_rec = json.loads(json.dumps(fail_prior_res.receipt))
        scrub_rec["verdict"] = "pass"
        scrub_rec["independence"]["declared"] = True
        scrub_rb = canonical.canonical_bytes(scrub_rec) + b"\n"
        scrub_rpath = scrub_rep["input"]["doc_receipt"]["path"]
        scrub_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(scrub_rb), "bytes_len": len(scrub_rb)})
        scrub_files = {**fail_prior_res.files, scrub_rpath: scrub_rb}
        scrub_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **{**self._prior_args(fail_prior_res, author, raw=raw1, files=scrub_files), "prior_report": scrub_rep})
        self.assertFalse(scrub_in["ok"])
        self.assertEqual(scrub_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(scrub_in["inherited"], {})

        bad_snap_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(prior_res, author, raw=raw1 + b"\n"))
        self.assertFalse(bad_snap_in["ok"])
        self.assertEqual(bad_snap_in["code"], "E_REVIEW_RECORD_STALE")

        # 2b) 未注册的同 ID/rev1 草稿（与已注册 PRD rev1 内容哈希不同）不得作为继承来源；无正面 prior_check 时服务入口拒绝非空 inherited（P1-3）
        unreg_root = self.tmp / "c03_unreg"
        unreg_root.mkdir()
        unreg_reqs = [{**reqs1[0], "statement": "未注册的 rev1 草稿"}, reqs1[1]]
        raw_unreg1 = self._write_doc(unreg_root, "prd/PRD-0001.md", self._prd_md(1, unreg_reqs, acs1))
        in_unreg1 = review_checks.document_receipt_inputs(unreg_root, "prd", "prd/PRD-0001.md", raw_unreg1)
        adp_u1, _, _ = self._doc_adapter(full_prd_ans)
        unreg_prior = doc_review.run_document_review(in_unreg1, raw_unreg1, groups, self._probe_for(groups, 0), execute=adp_u1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T09:50:00+08:00")
        self.assertTrue(unreg_prior.ok, unreg_prior.findings)
        unreg_in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(unreg_prior, author, raw=raw_unreg1))
        self.assertFalse(unreg_in2["ok"])
        self.assertEqual(unreg_in2["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(unreg_in2["inherited"], {})

        no_pcheck_in = {**in2, "prior_check": None}
        adp_np, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [], "rubric": delta_rubric, "findings": []})
        np_res = doc_review.run_document_review(no_pcheck_in, raw2, groups, self._probe_for(groups, 0), execute=adp_np.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(np_res.ok)
        self.assertEqual(np_res.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(np_res.receipt["summary"]["inherited_count"], 0)

        # 3) 反例：变更项 REQ-02 漏答 → 不能继承，列缺口并 fail
        def omit_changed_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": f"ok {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys if k != "REQ-02"]
            return {"snapshot_sha256": sha, "items": items, "rubric": delta_rubric, "findings": []}

        adp_oc, _, _ = self._doc_adapter(omit_changed_ans)
        oc_res = doc_review.run_document_review(in2, raw2, groups, self._probe_for(groups, 0), execute=adp_oc.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(oc_res.ok)
        self.assertEqual(oc_res.report["coverage"]["req_refs"], ["REQ-01"])

        # 4) 上游 pin 换版（含跨图 depends_on）等价切片允许继承；切片实质变化或伪造同版 pin hash 禁止继承（P1-4, P1-5）
        t1 = {"task_id": "T01", "title": "unchanged", "kind": "build", "depends_on": [], "steps": [{"n": 1, "intent": "green", "do": "d", "expect": "e", "run": {"id": "C-01", "cmd": "{python} -m unittest", "expect_exit": 0}}], "deliverables": [], "expected": [], "done_when": {"evidence": ["C-01"], "fail": []}, "must_not": [], "traces": {"prd": {k: prd_pin1[k] for k in ("id", "rev", "hash")}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "touches": [], "declarations": {"authority_of": [], "owners": [], "writes": [], "created": [], "modified": []}}
        t2_v1 = {**t1, "task_id": "T02", "title": "task2 v1", "traces": {"prd": {k: prd_pin1[k] for k in ("id", "rev", "hash")}, "req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}}
        raw_d1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd_pin1, arch_pin1, [t1, t2_v1]))
        in_d1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d1)
        adp_d1, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []})
        d1_res = doc_review.run_document_review(in_d1, raw_d1, groups, self._probe_for(groups, 0), execute=adp_d1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(d1_res.ok, d1_res.findings)
        self._register_drawing(root, 1, raw_d1)

        # 注册 PRD rev2：REQ-01/REQ-02/AC-01/AC-02 全等价，仅新增无关 REQ-99/AC-99；任务 traces.prd 同步更新为合法图纸
        reqs_eq = reqs1 + [{"req_id": "REQ-99", "statement": "无关新增需求", "origin": "user", "source_refs": ["codist/demo#99"], "acceptance": ["AC-99"]}]
        acs_eq = acs1 + [{"ac_id": "AC-99", "criterion": "无关验收", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}]
        prd_pin_eq = self._register_prd(root, 2, reqs_eq, acs_eq)
        t1_eq = {**t1, "traces": {**t1["traces"], "prd": self._pin_ref(prd_pin_eq)}}
        t2_v2 = {**t2_v1, "title": "task2 v2 changed", "traces": {**t2_v1["traces"], "prd": self._pin_ref(prd_pin_eq)}}
        raw_d2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd_pin_eq, arch_pin1, [t1_eq, t2_v2]))
        in_d2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertTrue(in_d2["ok"], in_d2["findings"])
        self.assertTrue(in_d2["prior_check"]["pins_equivalent"])

        def drw_delta_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            self.assertNotIn("T01", keys)
            self.assertIn("T02", keys)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}

        adp_d2, _, _ = self._doc_adapter(drw_delta_ans)
        d2_res = doc_review.run_document_review(in_d2, raw_d2, groups, self._probe_for(groups, 0), execute=adp_d2.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(d2_res.ok, d2_res.findings)
        d2_items = {it["key"]: it for sh in d2_res.shards for it in sh["items"]}
        self.assertEqual(d2_items["T01"]["source"], "inherited")
        self.assertEqual(d2_items["T02"]["source"], "current")

        # 消费切片变化（PRD rev3 改了 REQ-01 statement）→ pins_equivalent=False，执行后 T01 不得继承，漏答 T01 失败
        reqs_chg = [{**reqs1[0], "statement": "被改过的 REQ-01"}, reqs1[1]]
        prd_pin_chg = self._register_prd(root, 3, reqs_chg, acs1)
        t1_chg_pin = {**t1, "traces": {**t1["traces"], "prd": self._pin_ref(prd_pin_chg)}}
        t2_chg_pin = {**t2_v2, "traces": {**t2_v2["traces"], "prd": self._pin_ref(prd_pin_chg)}}
        raw_d2_chg = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd_pin_chg, arch_pin1, [t1_chg_pin, t2_chg_pin]))
        in_d2_chg = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2_chg, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertTrue(in_d2_chg["ok"], in_d2_chg["findings"])
        self.assertFalse(in_d2_chg["prior_check"]["pins_equivalent"])
        self.assertEqual(in_d2_chg["inherited"], {})
        adp_d2_omit, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2] if k != "T01"], "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []})
        d2_chg_res = doc_review.run_document_review(in_d2_chg, raw_d2_chg, groups, self._probe_for(groups, 0), execute=adp_d2_omit.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(d2_chg_res.ok)
        self.assertNotIn("T01", d2_chg_res.report["coverage"]["tasks"])

        # 前报同版 pin hash 篡改 → 拒 E_REVIEW_RECORD_STALE（P1-5）
        forged_pin_prior = json.loads(json.dumps(d1_res.report))
        forged_pin_prior["input"]["pins"][0]["hash"] = "f" * 64
        forged_pin_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **{**self._prior_args(d1_res, author, raw=raw_d1), "prior_report": forged_pin_prior})
        self.assertFalse(forged_pin_in["ok"])
        self.assertEqual(forged_pin_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertFalse(forged_pin_in["prior_check"]["pins_equivalent"])

        # 跨图 pin（DRW-0002 依赖 DRW-0001/T01）：DRW-0001 rev2 未改 T01（等价）允许继承；rev3 改了 T01 不得继承（P1-4）
        t_dep = {**t1, "task_id": "T01", "depends_on": ["DRW-0001/T01"]}
        raw_x1 = self._write_doc(root, "drawings/DRW-0002.md", self._drawing_md(1, prd_pin1, arch_pin1, [t_dep], drawing_id="DRW-0002"))
        in_x1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_x1)
        self.assertTrue(in_x1["ok"], in_x1["findings"])
        self.assertTrue(any(p["kind"] == "drawing" and p["id"] == "DRW-0001" and p["rev"] == 1 for p in in_x1["pins"]), in_x1["pins"])
        adp_x1, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref="DRW-0002/T01"), "findings": []})
        x1_res = doc_review.run_document_review(in_x1, raw_x1, groups, self._probe_for(groups, 0), execute=adp_x1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:40:00+08:00")
        self.assertTrue(x1_res.ok, x1_res.findings)
        self._register_drawing(root, 1, raw_x1, drawing_id="DRW-0002")
        t2_same_prd = {**t2_v1, "title": "task2 v2 changed"}
        raw_d2_same_prd = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd_pin1, arch_pin1, [t1, t2_same_prd]))
        self._register_drawing(root, 2, raw_d2_same_prd)  # DRW-0001 rev2 only changed T02; T01 slice unchanged!
        raw_x2 = self._write_doc(root, "drawings/DRW-0002.md", self._drawing_md(2, prd_pin1, arch_pin1, [t_dep], drawing_id="DRW-0002"))
        in_x2_eq = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_x2, **self._prior_args(x1_res, author, raw=raw_x1))
        self.assertTrue(in_x2_eq["ok"], in_x2_eq["findings"])
        self.assertTrue(in_x2_eq["prior_check"]["pins_equivalent"])
        self.assertIn(("tasks", "T01"), in_x2_eq["inherited"])
        t1_chg = {**t1, "done_when": {"evidence": ["C-01", "C-99"], "fail": []}}
        raw_d3 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(3, prd_pin1, arch_pin1, [t1_chg, t2_same_prd]))
        self._register_drawing(root, 3, raw_d3)  # DRW-0001 rev3 changed T01!
        in_x2_chg = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_x2, **self._prior_args(x1_res, author, raw=raw_x1))
        self.assertTrue(in_x2_chg["ok"], in_x2_chg["findings"])
        self.assertFalse(in_x2_chg["prior_check"]["pins_equivalent"])
        self.assertEqual(in_x2_chg["inherited"], {})

        # 5) 真实已确认里程碑 + 逐跳中间变化 + 调查点名全场景（也在独立测试方法中各自单独验证）
        self.test_delta_missing_prior_keeps_unchanged_rows_missing()
        self.test_delta_reverted_item_cannot_skip_registered_predecessor()
        self.test_delta_confirmed_milestone_round_trip()
        self.test_delta_drawing_projection_is_not_source()
        self.test_delta_equivalent_repin_with_valid_task_traces()
        self.test_delta_middle_hop_changed_slice_only()
        self.test_delta_prior_replay_requires_historical_facts()
        self.test_delta_rebound_bundle_needs_trusted_execution()

        # 5b) 三代继承中间跳内容篡改反例：生产者拒绝伪造分流；即便绕过生产者篡改落盘包，消费重放仍拒 E_REVIEW_RECORD_STALE
        hop_root = self.tmp / "c03_hop"
        hop_root.mkdir()
        h_prd1 = self._register_prd(hop_root, 1, reqs1, acs1)
        self._register_arch(hop_root, 1, h_prd1, ["REQ-01", "REQ-02"])
        h_raw1 = self._write_doc(hop_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        h_in1 = review_checks.document_receipt_inputs(hop_root, "prd", "prd/PRD-0001.md", h_raw1)
        adp_h1, _, _ = self._doc_adapter(full_prd_ans)
        h_res1 = doc_review.run_document_review(h_in1, h_raw1, groups, self._probe_for(groups, 0), execute=adp_h1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(h_res1.ok, h_res1.findings)
        reqs_b = [{**reqs1[0], "statement": "中间跳被改成 B"}, reqs1[1]]
        h_raw2 = self._write_doc(hop_root, "prd/PRD-0001.md", self._prd_md(2, reqs_b, acs1))
        h_in2_real = review_checks.document_receipt_inputs(hop_root, "prd", "prd/PRD-0001.md", h_raw2, **self._prior_args(h_res1, author, raw=h_raw1))
        h1_rec_sha = h_res1.report["input"]["doc_receipt"]["sha256"]
        h1_sh_sha = h_res1.receipt["evidence_shards"][0]["sha256"]
        fake_inh_req1 = {"field": "req_refs", "key": "REQ-01", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_mid_hop", "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(h_res1.report)), "receipt_sha256": h1_rec_sha, "shard_sha256": h1_sh_sha, "artifact_rev": 1, "artifact_sha256": h_in1["artifact"]["sha256"], "item_digest": h_in1["item_digests"][("req_refs", "REQ-01")]}}
        # 生产者拒绝把 delta_current 的 REQ-01 同时塞进 inherited
        adp_h2_bad, _, _ = self._doc_adapter(self._clear_items_ans(delta_rubric))
        h_bad_prod = doc_review.run_document_review({**h_in2_real, "inherited": {**h_in2_real["inherited"], ("req_refs", "REQ-01"): fake_inh_req1}}, h_raw2, groups, self._probe_for(groups, 0), execute=adp_h2_bad.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:20:00+08:00")
        self.assertFalse(h_bad_prod.ok)
        self.assertEqual(h_bad_prod.code, "E_REVIEW_RECORD_STALE")
        # 绕过生产者直接篡改 rev2 分片声称 REQ-01 继承自 rev1 → rev3 消费重放拒 E_REVIEW_RECORD_STALE
        adp_h2, _, _ = self._doc_adapter(self._clear_items_ans(delta_rubric))
        h_res2 = doc_review.run_document_review(h_in2_real, h_raw2, groups, self._probe_for(groups, 0), execute=adp_h2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:20:00+08:00")
        self.assertTrue(h_res2.ok, h_res2.findings)
        h2_forged_rep, h2_forged_files = self._forge_inherited_row_bundle(h_res2, ("req_refs", "REQ-01"), fake_inh_req1)
        self._register_prd(hop_root, 2, reqs_b, acs1)
        h_raw3 = self._write_doc(hop_root, "prd/PRD-0001.md", self._prd_md(3, reqs_b, acs1))
        h_in3 = review_checks.document_receipt_inputs(hop_root, "prd", "prd/PRD-0001.md", h_raw3, prior_report=h2_forged_rep, prior_artifact_raw=h_raw2, prior_file_reader=h2_forged_files.__getitem__, prior_trusted_exec_sha256=h2_forged_rep["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(h_res1, author, raw=h_raw1)})
        self.assertFalse(h_in3["ok"])
        self.assertEqual(h_in3["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(h_in3["inherited"], {})

        wrong_rev_prior = json.loads(json.dumps(prior_res.report))
        wrong_rev_prior["input"]["artifact"]["rev"] = 2
        wrong_rev_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=wrong_rev_prior, prior_artifact_raw=raw1)
        self.assertFalse(wrong_rev_in["ok"])
        self.assertEqual(wrong_rev_in["code"], "E_REVIEW_RECORD_STALE")

    def test_sharded_receipts_rebuild_coverage_within_size(self) -> None:
        """C-04（AC-234/c4）：超容量正文与逐项证据确定性分片，主报告 ≤64 KB，收据可重建全量覆盖，缺损/篡改/截断失败。"""
        root = self.tmp / "c04"
        root.mkdir()
        groups = self._groups()[:1]
        author = {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"

        reqs, acs = [], []
        for i in range(1, 51):
            rid, aid = f"REQ-{i:03d}", f"AC-{i:03d}"
            reqs.append({"req_id": rid, "statement": f"需求条目 {rid}：" + ("详细规格说明文本" * 24), "origin": "user", "source_refs": [f"codist/big#{i:02d}"], "acceptance": [aid]})
            acs.append({"ac_id": aid, "criterion": f"验收条目 {aid}：" + ("可机器核验边界描述" * 24), "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}})
        raw_big = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs, extra_prose="BIG-PRD-BODY\n" * 200))
        self.assertGreater(len(raw_big), 65536)

        inputs = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_big, max_prompt_bytes=12000)
        self.assertTrue(inputs["ok"], inputs["findings"])

        def shard_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = []
            for k in keys:
                ln, q = self._find_line(lines, k)
                items.append({"key": k, "verdict": "clear", "reason": f"verified {k} in shard " + ("detail " * 8), "evidence": {"material": path, "line": ln, "quote": q}})
            all_qs = list(review_rubric.PRD_BASELINE_QUESTIONS)
            rub = {"questions": {q.id: {"verdict": "clear", "evidence": ["REQ-001"]} for q in all_qs[:3]}} if "shard=1/" in pt else (
                {"questions": {q.id: {"verdict": "clear", "evidence": ["REQ-001"]} for q in all_qs[3:]}} if "shard=2/" in pt else {}
            )
            return {"snapshot_sha256": sha, "items": items, "rubric": rub, "findings": []}

        adp1, prompts1, _ = self._doc_adapter(shard_ans)
        adp2, _, _ = self._doc_adapter(shard_ans)
        res1 = doc_review.run_document_review(inputs, raw_big, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=12000, max_shard_bytes=4096)
        res2 = doc_review.run_document_review(inputs, raw_big, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=12000, max_shard_bytes=4096)

        self.assertTrue(res1.ok, res1.findings)
        self.assertTrue(res2.ok, res2.findings)
        self.assertGreater(len(res1.receipt["content_shards"]), 1)
        self.assertGreater(len(res1.receipt["evidence_shards"]), 1)
        self.assertEqual(res1.receipt["content_shards"], res2.receipt["content_shards"])
        self.assertEqual(res1.receipt["evidence_shards"], res2.receipt["evidence_shards"])
        self.assertEqual(res1.report["coverage"], res2.report["coverage"])
        self.assertEqual(sum(s["end_byte"] - s["start_byte"] for s in res1.receipt["content_shards"]), len(raw_big))
        self.assertLessEqual(len(res1.report_bytes), 65536)
        self.assertNotIn("items", res1.report["input"]["doc_receipt"])
        for pt in prompts1:
            self.assertLessEqual(len(pt.encode("utf-8")), 12000)
        for es in res1.receipt["evidence_shards"]:
            self.assertLessEqual(len(res1.files[es["path"]]), 4096)

        main_host = self._exec_host(res1, author)
        rebuilt = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=raw_big, **main_host)
        self.assertTrue(rebuilt["ok"], rebuilt["findings"])
        self.assertEqual(rebuilt["coverage"], inputs["scope"])

        # 缺一片证据 → 失败 E_REVIEW_RECORD_STALE
        missing_files = dict(res1.files)
        missing_files.pop(res1.receipt["evidence_shards"][1]["path"])
        miss_check = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=missing_files.__getitem__, raw=raw_big, **main_host)
        self.assertFalse(miss_check["ok"])
        self.assertEqual(miss_check["code"], "E_REVIEW_RECORD_STALE")

        # 删一份原始答卷文件 → 失败 E_REVIEW_RECORD_STALE（P1-2）
        no_ans_files = dict(res1.files)
        no_ans_files.pop(res1.receipt["answer_files"][1]["path"])
        no_ans_check = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=no_ans_files.__getitem__, raw=raw_big, **main_host)
        self.assertFalse(no_ans_check["ok"])
        self.assertEqual(no_ans_check["code"], "E_REVIEW_RECORD_STALE")

        # 改分片哈希（篡改 1 字节）→ 失败 E_REVIEW_RECORD_STALE
        bad_hash_files = dict(res1.files)
        p0 = res1.receipt["evidence_shards"][0]["path"]
        bad_hash_files[p0] = bad_hash_files[p0][:-1] + b" \n"
        hash_check = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=bad_hash_files.__getitem__, raw=raw_big, **main_host)
        self.assertFalse(hash_check["ok"])
        self.assertEqual(hash_check["code"], "E_REVIEW_RECORD_STALE")

        def _rebind_receipt(mod_rec: dict, extra_files: dict[str, bytes] | None = None) -> tuple[dict, dict[str, bytes]]:
            files = {**res1.files, **(extra_files or {})}
            for entry in (*mod_rec["answer_files"], *mod_rec["evidence_shards"]):
                if entry["path"] in (extra_files or {}):
                    data = files[entry["path"]]
                    files[self._rebind_bundle_blob(entry, data)] = data
            rb = canonical.canonical_bytes(mod_rec) + b"\n"
            rep = json.loads(json.dumps(res1.report))
            files[self._rebind_bundle_blob(rep["input"]["doc_receipt"], rb)] = rb
            return rep, files

        def _rebind_execution(rep, files, receipt):
            ref = rep["input"]["doc_receipt"]
            execution = json.loads(res1.files[ref["exec_path"]])
            execution.update(
                exits=receipt["exits"],
                reviewers=receipt["independence"]["reviewers"],
                content_shards=receipt["content_shards"],
            )
            ref["attempt_count"] = len(receipt["exits"])
            data = canonical.canonical_bytes(execution) + b"\n"
            files[self._rebind_bundle_blob(ref, data, prefix="exec_")] = data
            return {"trusted_exec_sha256": canonical.sha256_hex(data), "author_channel": author}

        # 截断正文分片 / 篡改正文分片 SHA / 缺少中间分片执行 / 空正文清单 → 均拒 E_REVIEW_RECORD_STALE（P1-2）
        trunc_rec = json.loads(json.dumps(res1.receipt))
        trunc_rec["content_shards"] = trunc_rec["content_shards"][:-1]
        for idx, cs in enumerate(trunc_rec["content_shards"], 1):
            cs["index"], cs["total"] = idx, len(trunc_rec["content_shards"])
        rep_t, files_t = _rebind_receipt(trunc_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_t, inputs["artifact"], inputs["scope"], file_reader=files_t.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        bad_cs_rec = json.loads(json.dumps(res1.receipt))
        bad_cs_rec["content_shards"][0]["sha256"] = "0" * 64
        rep_cs, files_cs = _rebind_receipt(bad_cs_rec)
        bad_cs_host = _rebind_execution(rep_cs, files_cs, bad_cs_rec)
        bad_cs_out = review_checks.verify_document_receipt(rep_cs, inputs["artifact"], inputs["scope"], file_reader=files_cs.__getitem__, raw=raw_big, **bad_cs_host)
        self.assertEqual(bad_cs_out["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in bad_cs_out["findings"]], ["/input/doc_receipt/content_shards"])

        miss_mid_rec = json.loads(json.dumps(res1.receipt))
        miss_mid_rec["exits"] = [ex for ex in miss_mid_rec["exits"] if ex.get("shard_index") != 2]
        rep_mid, files_mid = _rebind_receipt(miss_mid_rec)
        miss_mid_host = _rebind_execution(rep_mid, files_mid, miss_mid_rec)
        miss_mid_out = review_checks.verify_document_receipt(rep_mid, inputs["artifact"], inputs["scope"], file_reader=files_mid.__getitem__, raw=raw_big, **miss_mid_host)
        self.assertEqual(miss_mid_out["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in miss_mid_out["findings"]], ["/input/doc_receipt/answers/2"])

        empty_cs_rec = json.loads(json.dumps(res1.receipt))
        empty_cs_rec["content_shards"] = []
        rep_ecs, files_ecs = _rebind_receipt(empty_cs_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_ecs, inputs["artifact"], inputs["scope"], file_reader=files_ecs.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        # 证据分片夹带 scope 外额外项 → 拒 E_REVIEW_RECORD_STALE（P1-2）
        s0_obj = json.loads(res1.files[p0].decode("utf-8"))
        s0_obj["items"].append({"field": "ac_refs", "key": "AC-999", "status": "missing", "source": "current", "reason": "injected"})
        s0_raw = canonical.canonical_bytes(s0_obj) + b"\n"
        extra_rec = json.loads(json.dumps(res1.receipt))
        extra_rec["evidence_shards"][0].update({"sha256": canonical.sha256_hex(s0_raw), "bytes_len": len(s0_raw)})
        rep_ex, files_ex = _rebind_receipt(extra_rec, {p0: s0_raw})
        rep_ex["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in extra_rec["evidence_shards"]]))
        self.assertEqual(review_checks.verify_document_receipt(rep_ex, inputs["artifact"], inputs["scope"], file_reader=files_ex.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        # 篡改分片项 reason / quote / 未知 source / artifact_rev=0 → 均拒 E_REVIEW_RECORD_STALE（R2 P1-1/P1-3）
        def _mut_shard0(mutator) -> str:
            obj = json.loads(res1.files[p0].decode("utf-8"))
            mutator(obj["items"][0])
            raw_m = canonical.canonical_bytes(obj) + b"\n"
            rec_m = json.loads(json.dumps(res1.receipt))
            rec_m["evidence_shards"][0].update({"sha256": canonical.sha256_hex(raw_m), "bytes_len": len(raw_m)})
            rep_m, files_m = _rebind_receipt(rec_m, {p0: raw_m})
            rep_m["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in rec_m["evidence_shards"]]))
            return review_checks.verify_document_receipt(rep_m, inputs["artifact"], inputs["scope"], file_reader=files_m.__getitem__, raw=raw_big, **main_host)["code"]

        self.assertEqual(_mut_shard0(lambda it: it.update({"reason": "tampered reason"})), "E_REVIEW_RECORD_STALE")
        self.assertEqual(_mut_shard0(lambda it: it["evidence"].update({"quote": "tampered"})), "E_REVIEW_RECORD_STALE")
        self.assertEqual(_mut_shard0(lambda it: it.update({"source": "unknown_magic"})), "E_REVIEW_RECORD_STALE")
        self.assertEqual(_mut_shard0(lambda it: it.update({"source": "inherited", "inherited_from": {k: "a" * 64 for k in doc_review.INHERIT_SHAS} | {"artifact_rev": 0}})), "E_REVIEW_RECORD_STALE")

        # 矛盾退出 / 重复成功尝试 / 越界 shard_index / 非列表 content_shards 不抛异常均拒 E_REVIEW_RECORD_STALE（R2 P1-2/P2-1）
        contra_rec = json.loads(json.dumps(res1.receipt))
        contra_rec["exits"][0]["terminal"] = "exec_failed"
        rep_ct, files_ct = _rebind_receipt(contra_rec)
        contra_host = _rebind_execution(rep_ct, files_ct, contra_rec)
        contra_out = review_checks.verify_document_receipt(rep_ct, inputs["artifact"], inputs["scope"], file_reader=files_ct.__getitem__, raw=raw_big, **contra_host)
        self.assertEqual(contra_out["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in contra_out["findings"]], ["/input/doc_receipt/exits/0"])

        dup_win_rec = json.loads(json.dumps(res1.receipt))
        dup_win_rec["exits"].append(dict(dup_win_rec["exits"][0]))
        rep_dw, files_dw = _rebind_receipt(dup_win_rec)
        duplicate_host = _rebind_execution(rep_dw, files_dw, dup_win_rec)
        duplicate_exit = review_checks.verify_document_receipt(rep_dw, inputs["artifact"], inputs["scope"], file_reader=files_dw.__getitem__, raw=raw_big, **duplicate_host)
        self.assertEqual(duplicate_exit["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in duplicate_exit["findings"]], [f"/input/doc_receipt/exits/{len(res1.receipt['exits'])}"])

        oor_rec = json.loads(json.dumps(res1.receipt))
        oor_rec["exits"].append({**oor_rec["exits"][0], "shard_index": 99, "ok": False, "terminal": "exec_failed"})
        rep_oor, files_oor = _rebind_receipt(oor_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_oor, inputs["artifact"], inputs["scope"], file_reader=files_oor.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        int_cs_rec = json.loads(json.dumps(res1.receipt))
        int_cs_rec["content_shards"] = 5
        rep_ics, files_ics = _rebind_receipt(int_cs_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_ics, inputs["artifact"], inputs["scope"], file_reader=files_ics.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        # 无候选原文 raw=None 不得声明已重放（R3 P1-1）
        self.assertEqual(review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=None)["code"], "E_REVIEW_RECORD_STALE")

        # 原始答卷夹带 scope 外多余未知键（即使证据分片未收录）→ 重放拒绝 E_REVIEW_RECORD_STALE（R3 P1-1）
        a0_entry = res1.receipt["answer_files"][0]
        a0_obj = json.loads(res1.files[a0_entry["path"]].decode("utf-8"))
        a0_obj["items"].append({"key": "REQ-999", "verdict": "clear", "reason": "sneaky extra", "evidence": a0_obj["items"][0]["evidence"]})
        a0_raw = canonical.canonical_bytes(a0_obj) + b"\n"
        a0_sha = canonical.sha256_hex(a0_raw)
        extra_ans_rec = json.loads(json.dumps(res1.receipt))
        extra_ans_rec["answer_files"][0].update({"sha256": a0_sha, "bytes_len": len(a0_raw)})
        for ex in extra_ans_rec["exits"]:
            if ex.get("shard_index") == a0_entry["shard_index"] and ex.get("ok") is True:
                ex["answer_sha256"] = a0_sha
        # 同时更新证据分片里引用该分片的 answer_sha256，证明只有“答卷含未知键”这一条触发拒绝
        mut_files_ea = {a0_entry["path"]: a0_raw}
        for es in extra_ans_rec["evidence_shards"]:
            sobj = json.loads(res1.files[es["path"]].decode("utf-8"))
            for row in sobj["items"]:
                if row.get("shard_index") == a0_entry["shard_index"]:
                    row["answer_sha256"] = a0_sha
            sraw = canonical.canonical_bytes(sobj) + b"\n"
            es.update({"sha256": canonical.sha256_hex(sraw), "bytes_len": len(sraw)})
            mut_files_ea[es["path"]] = sraw
        rep_ea, files_ea = _rebind_receipt(extra_ans_rec, mut_files_ea)
        ea_host = _rebind_execution(rep_ea, files_ea, extra_ans_rec)
        rep_ea["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in extra_ans_rec["evidence_shards"]]))
        self.assertEqual(review_checks.verify_document_receipt(rep_ea, inputs["artifact"], inputs["scope"], file_reader=files_ea.__getitem__, raw=raw_big, **ea_host)["code"], "E_REVIEW_RECORD_STALE")

        # 删掉只读凭据 / 换不存在通道 / 合法通道互换(codex->agy) / 替换合法 request_hash / 篡改 prompt_sha256 / 篡改执行证明 → 均拒 E_REVIEW_RECORD_STALE（R3/R4 P1-2, P1-4）
        for mut_ex in (
            lambda r: r["exits"][0].update({"read_only": ""}),
            lambda r: r["exits"][0].update({"channel": "ghost-chan"}),
            lambda r: r["exits"][0].update({"channel": "agy"}),
            lambda r: r["exits"][0].update({"request_hash": "b" * 64}),
            lambda r: r["exits"][0].update({"prompt_sha256": "c" * 64}),
            lambda r: r["independence"]["reviewers"][0].update({"model": "other-model"}),
        ):
            mrec = json.loads(json.dumps(res1.receipt))
            mut_ex(mrec)
            mrep, mfiles = _rebind_receipt(mrec)
            self.assertEqual(review_checks.verify_document_receipt(mrep, inputs["artifact"], inputs["scope"], file_reader=mfiles.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        # 带 expected_facts 时重算每片 prompt_sha256：真收据通过；即使同改 receipt+exec+reviewers 的 prompt_sha256 仍被重算拒绝（R4 P1-4）
        self.assertTrue(review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=raw_big, expected_facts=inputs["machine_facts"], **main_host)["ok"])
        ps_rec = json.loads(json.dumps(res1.receipt))
        ps_rec["exits"][0]["prompt_sha256"] = "d" * 64
        ps_rec["independence"]["reviewers"][0]["prompt_sha256"] = "d" * 64
        ps_rep, ps_files = _rebind_receipt(ps_rec)
        ps_host = _rebind_execution(ps_rep, ps_files, ps_rec)
        self.assertEqual(review_checks.verify_document_receipt(ps_rep, inputs["artifact"], inputs["scope"], file_reader=ps_files.__getitem__, raw=raw_big, expected_facts=inputs["machine_facts"], **ps_host)["code"], "E_REVIEW_RECORD_STALE")

        # 不可哈希结构（channel=[]、read_only={}、start_byte=0.0）与坏结构（artifact=[1]、coverage.req_refs=5）均返回带路径的 E_REVIEW_RECORD_STALE 无未捕异常（R3/R4 P2-1）
        for bad_mut in (
            lambda r: r["exits"][0].update({"channel": []}),
            lambda r: r["exits"][0].update({"read_only": {}}),
            lambda r: r["content_shards"][0].update({"start_byte": 0.0}),
        ):
            brec = json.loads(json.dumps(res1.receipt))
            bad_mut(brec)
            brep, bfiles = _rebind_receipt(brec)
            bres = review_checks.verify_document_receipt(brep, inputs["artifact"], inputs["scope"], file_reader=bfiles.__getitem__, raw=raw_big, **main_host)
            self.assertEqual(bres["code"], "E_REVIEW_RECORD_STALE")
            self.assertTrue(all(f.get("path") for f in bres["findings"]))
        bad_art_obj = json.loads(res1.files[p0].decode("utf-8"))
        bad_art_obj["artifact"] = [1]
        bad_art_raw = canonical.canonical_bytes(bad_art_obj) + b"\n"
        bad_art_rec = json.loads(json.dumps(res1.receipt))
        bad_art_rec["evidence_shards"][0].update({"sha256": canonical.sha256_hex(bad_art_raw), "bytes_len": len(bad_art_raw)})
        rep_ba, files_ba = _rebind_receipt(bad_art_rec, {p0: bad_art_raw})
        rep_ba["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in bad_art_rec["evidence_shards"]]))
        self.assertEqual(review_checks.verify_document_receipt(rep_ba, inputs["artifact"], inputs["scope"], file_reader=files_ba.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        bad_cov_rep = json.loads(json.dumps(res1.report))
        bad_cov_rep["coverage"]["req_refs"] = 5
        self.assertEqual(review_checks.verify_document_receipt(bad_cov_rep, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=raw_big, **main_host)["code"], "E_REVIEW_RECORD_STALE")

        # 全局键列表超过预算、但分桶后每片均可放下时应正常分片完成，且紧张预算下仍可拆分并重建
        adp_tight, tight_prompts, _ = self._doc_adapter(shard_ans)
        tight_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_big, max_prompt_bytes=2400)
        tight_res = doc_review.run_document_review(tight_in, raw_big, groups, self._probe_for(groups, 0), execute=adp_tight.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=2400, max_shard_bytes=4096)
        self.assertTrue(tight_res.ok, tight_res.findings)
        self.assertGreater(len(tight_res.receipt["content_shards"]), 1)
        for pt in tight_prompts:
            self.assertLessEqual(len(pt.encode("utf-8")), 2400)
        self.assertTrue(review_checks.verify_document_receipt(tight_res.report, tight_in["artifact"], tight_in["scope"], file_reader=tight_res.files.__getitem__, raw=raw_big, **self._exec_host(tight_res, author))["ok"])
        tiny_root = self.tmp / "c04_tiny"
        tiny_root.mkdir()
        t_reqs = [{"req_id": "REQ-01", "statement": "短", "origin": "user", "source_refs": ["codist/t#01"], "acceptance": ["AC-01"]}]
        t_acs = [{"ac_id": "AC-01", "criterion": "短", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}]
        raw_tiny = self._write_doc(tiny_root, "prd/PRD-0001.md", self._prd_md(1, t_reqs, t_acs))
        tiny_in = review_checks.document_receipt_inputs(tiny_root, "prd", "prd/PRD-0001.md", raw_tiny, max_prompt_bytes=1400)
        adp_sub, sub_prompts, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01") if "shard=1/" in pt else {}, "findings": []})
        sub_res = doc_review.run_document_review(tiny_in, raw_tiny, groups, self._probe_for(groups, 0), execute=adp_sub.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=1400, max_shard_bytes=4096)
        self.assertTrue(sub_res.ok, sub_res.findings)
        self.assertGreater(len(sub_res.receipt["content_shards"]), 1)
        for pt in sub_prompts:
            self.assertLessEqual(len(pt.encode("utf-8")), 1400)
        self.assertTrue(review_checks.verify_document_receipt(sub_res.report, tiny_in["artifact"], tiny_in["scope"], file_reader=sub_res.files.__getitem__, raw=raw_tiny, **self._exec_host(sub_res, author))["ok"])

        # 单独 CR（\r）换行的跨片文档在生产与重放端行号完全一致（R3 P2-4）
        cr_root = self.tmp / "c04_cr"
        cr_root.mkdir()
        cr_reqs = [{"req_id": f"REQ-{i:02d}", "statement": f"CR 需求 {i:02d} " + ("细节" * 40), "origin": "user", "source_refs": [f"codist/cr#{i:02d}"], "acceptance": [f"AC-{i:02d}"]} for i in range(1, 7)]
        cr_acs = [{"ac_id": f"AC-{i:02d}", "criterion": f"CR 验收 {i:02d} " + ("判据" * 40), "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}} for i in range(1, 7)]
        raw_cr = self._prd_md(1, cr_reqs, cr_acs, extra_prose="CR-LINE\n" * 60).replace("\r\n", "\n").replace("\n", "\r").encode("utf-8")
        (cr_root / "prd").mkdir(parents=True, exist_ok=True)
        (cr_root / "prd" / "PRD-0001.md").write_bytes(raw_cr)
        cr_in = review_checks.document_receipt_inputs(cr_root, "prd", "prd/PRD-0001.md", raw_cr, max_prompt_bytes=3600)
        self.assertTrue(cr_in["ok"], cr_in["findings"])
        def cr_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": f"cr {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            rub = self._prd_baseline_rubric("REQ-01") if "shard=1/" in pt else {}
            return {"snapshot_sha256": sha, "items": items, "rubric": rub, "findings": []}
        adp_cr, _, _ = self._doc_adapter(cr_ans)
        cr_res = doc_review.run_document_review(cr_in, raw_cr, groups, self._probe_for(groups, 0), execute=adp_cr.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=3600, max_shard_bytes=4096)
        self.assertTrue(cr_res.ok, cr_res.findings)
        self.assertGreater(len(cr_res.receipt["content_shards"]), 1)
        cr_replay = review_checks.verify_document_receipt(cr_res.report, cr_in["artifact"], cr_in["scope"], file_reader=cr_res.files.__getitem__, raw=raw_cr, **self._exec_host(cr_res, author))
        self.assertTrue(cr_replay["ok"], cr_replay["findings"])

    def _fresh_root(self, prefix: str) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory(prefix=f"{prefix}_", dir=self.tmp)))

    def _prior_args(self, res: doc_review.DocReviewResult, author: dict, *, raw: bytes | None = None, files: dict[str, bytes] | None = None) -> dict:
        out: dict = {
            "prior_report": res.report,
            "prior_file_reader": (files if files is not None else res.files).__getitem__,
            "prior_trusted_exec_sha256": res.report["input"]["doc_receipt"]["exec_sha256"],
            "prior_author_channel": author,
        }
        if raw is not None:
            out["prior_artifact_raw"] = raw
        return out

    def _chain_entry(self, res: doc_review.DocReviewResult, author: dict, *, raw: bytes | None = None, files: dict[str, bytes] | None = None) -> dict:
        out: dict = {
            "report": res.report,
            "file_reader": (files if files is not None else res.files).__getitem__,
            "trusted_exec_sha256": res.report["input"]["doc_receipt"]["exec_sha256"],
            "author_channel": author,
        }
        if raw is not None:
            out["raw"] = raw
        return out

    def _forge_inherited_row_bundle(self, res: doc_review.DocReviewResult, pair: tuple[str, str], fake_row: dict) -> tuple[dict, dict[str, bytes]]:
        rec = json.loads(json.dumps(res.receipt))
        rep = json.loads(json.dumps(res.report))
        files = dict(res.files)
        for es in rec["evidence_shards"]:
            sobj = json.loads(files[es["path"]].decode("utf-8"))
            changed = False
            for idx, row in enumerate(sobj["items"]):
                if (row.get("field"), row.get("key")) == pair:
                    sobj["items"][idx] = fake_row
                    changed = True
            if changed:
                sraw = canonical.canonical_bytes(sobj) + b"\n"
                es.update({"sha256": canonical.sha256_hex(sraw), "bytes_len": len(sraw)})
                files[es["path"]] = sraw
        rec_b = canonical.canonical_bytes(rec) + b"\n"
        r_path = rep["input"]["doc_receipt"]["path"]
        rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(rec_b), "bytes_len": len(rec_b), "shards_sha256": canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in rec["evidence_shards"]]))})
        files[r_path] = rec_b
        return rep, files

    def _sample_reqs_acs(self) -> tuple[list[dict], list[dict]]:
        reqs = [
            {"req_id": "REQ-01", "statement": "不变需求一", "origin": "user", "source_refs": ["codist/demo#01"], "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "可变需求二", "origin": "user", "source_refs": ["codist/demo#02"], "acceptance": ["AC-02"]},
        ]
        acs = [
            {"ac_id": "AC-01", "criterion": "不变验收一", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
            {"ac_id": "AC-02", "criterion": "可变验收二", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}},
        ]
        return reqs, acs

    def _make_task(self, task_id: str, prd_pin: dict, req_refs: list[str], ac_refs: list[str], *, title: str = "t") -> dict:
        return {
            "task_id": task_id, "title": title, "kind": "build", "depends_on": [],
            "steps": [{"n": 1, "intent": "green", "do": "d", "expect": "e", "run": {"id": "C-01", "cmd": "{python} -m unittest", "expect_exit": 0}}],
            "deliverables": [], "expected": [], "done_when": {"evidence": ["C-01"], "fail": []}, "must_not": [],
            "traces": {"prd": self._pin_ref(prd_pin), "req_refs": req_refs, "ac_refs": ac_refs},
            "touches": [], "declarations": {"authority_of": [], "owners": [], "writes": [], "created": [], "modified": []},
        }

    def _clear_items_ans(self, rub: dict, *, force_keys: list[str] | None = None, extra_cov: dict | None = None):
        def _ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            use_keys = force_keys if force_keys is not None else keys
            items = [{"key": k, "verdict": "clear", "reason": f"ok {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in use_keys]
            out: dict = {"snapshot_sha256": sha, "items": items, "rubric": rub, "findings": []}
            if extra_cov is not None:
                out["coverage"] = extra_cov
            return out
        return _ans

    def test_delta_missing_prior_keeps_unchanged_rows_missing(self) -> None:
        """无前报或坏前报时，即便模型主动答全，未改项仍记 missing + 原因、不进顶层 coverage；重放亦拒未改项伪称 current。"""
        root = self._fresh_root("delta_no_prior")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        raw1 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        in1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        prd_pin1 = self._register_prd(root, 1, reqs1, acs1)
        self._register_arch(root, 1, prd_pin1, ["REQ-01", "REQ-02"])
        reqs2 = [reqs1[0], {**reqs1[1], "statement": "修改后需求二"}]
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs1))
        in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=None)
        self.assertTrue(in2["ok"], in2["findings"])
        self.assertEqual(in2["inherited"], {})
        self.assertEqual(in2["delta_missing"][("req_refs", "REQ-01")], "missing_prior_report")
        self.assertEqual(in2["delta_missing"][("ac_refs", "AC-01")], "missing_prior_report")
        self.assertEqual(in2["delta_missing"][("ac_refs", "AC-02")], "missing_prior_report")
        self.assertEqual(in2["delta_current"], [("req_refs", "REQ-02")])

        delta_rub = {"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}
        adp, _, _ = self._doc_adapter(self._clear_items_ans(delta_rub, force_keys=["REQ-01", "REQ-02", "AC-01", "AC-02"]))
        res = doc_review.run_document_review(in2, raw2, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(res.ok)
        self.assertEqual(res.verdict, "fail")
        self.assertEqual(res.code, "E_FIELD_MISSING")
        by_key = {it["key"]: it for sh in res.shards for it in sh["items"]}
        for k in ("REQ-01", "AC-01", "AC-02"):
            self.assertEqual(by_key[k]["status"], "missing")
            self.assertEqual(by_key[k]["source"], "inherited")
            self.assertEqual(by_key[k]["reason"], "missing_prior_report")
        self.assertEqual(by_key["REQ-02"]["status"], "covered")
        self.assertEqual(by_key["REQ-02"]["source"], "current")
        self.assertEqual(res.report["coverage"]["req_refs"], ["REQ-02"])
        self.assertEqual(res.report["coverage"]["ac_refs"], [])

        # 重放端核对三类分流：若伪造一份把未改可继承项 REQ-01 全部当作 current 审出的 delta 报告，传宿主 expected_inherited/expected_missing 必须拒 E_REVIEW_RECORD_STALE
        in2_valid = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(res1, author, raw=raw1))
        self.assertTrue(in2_valid["ok"], in2_valid["findings"])
        honest, _, honest_replay = self._run_and_verify_delta(root, in2_valid, raw2, delta_rub, author)
        self.assertTrue(honest.ok, honest.findings)
        self.assertTrue(honest_replay["ok"], honest_replay["findings"])
        fake_all_cur_in = {**in2_valid, "inherited": {}, "delta_missing": {}, "delta_current": doc_review.scope_pairs(in2_valid["scope"])}
        adp_fc, _, _ = self._doc_adapter(self._clear_items_ans(delta_rub))
        fc_res = doc_review.run_document_review(fake_all_cur_in, raw2, groups, self._probe_for(groups, 0), execute=adp_fc.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(fc_res.ok, fc_res.findings)
        replay_args = dict(file_reader=fc_res.files.__getitem__, raw=raw2, root=root, **self._exec_host(fc_res, author))
        intact = review_checks.verify_document_receipt(fc_res.report, in2_valid["artifact"], in2_valid["scope"], **replay_args)
        self.assertTrue(intact["ok"], intact["findings"])
        ver_cur_wash = review_checks.verify_document_receipt(fc_res.report, in2_valid["artifact"], in2_valid["scope"], expected_inherited=in2_valid["inherited"], expected_missing=in2_valid["delta_missing"], **replay_args)
        self.assertFalse(ver_cur_wash["ok"])
        self.assertEqual(ver_cur_wash["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(ver_cur_wash["findings"][0]["path"], "/evidence_shards/1")
        self.assertIn("不得声明为本轮 current", ver_cur_wash["findings"][0]["message"])
        ver_miss_wash = review_checks.verify_document_receipt(fc_res.report, in2["artifact"], in2["scope"], expected_inherited=in2["inherited"], expected_missing=in2["delta_missing"], **replay_args)
        self.assertFalse(ver_miss_wash["ok"])
        self.assertEqual(ver_miss_wash["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(ver_miss_wash["findings"][0]["path"], "/evidence_shards/1")
        self.assertIn("不得声明为 covered", ver_miss_wash["findings"][0]["message"])

        # 注册 rev2 后把这份全 current 错报 fc_res 作为 rev3 前报（无论是否带 prior_chain）均必须拒 E_REVIEW_RECORD_STALE（R7 P1-1）
        self._register_prd(root, 2, reqs2, acs1)
        raw3 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs2, acs1))
        in3_fc = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(fc_res, author, raw=raw2))
        self.assertFalse(in3_fc["ok"])
        self.assertEqual(in3_fc["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_fc["inherited"], {})
        self.assertEqual(in3_fc["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        in3_fc_ch = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(fc_res, author, raw=raw2), prior_chain={1: self._chain_entry(res1, author, raw=raw1)})
        self.assertFalse(in3_fc_ch["ok"])
        self.assertEqual(in3_fc_ch["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_fc_ch["inherited"], {})
        # 伪造 rev2 的 mode="baseline" 试图绕过历史 delta 分流检查 → 同样拒 E_REVIEW_RECORD_STALE
        fc_fake_base = {**fc_res.report, "mode": "baseline"}
        in3_fb = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **{**self._prior_args(fc_res, author, raw=raw2), "prior_report": fc_fake_base})
        self.assertFalse(in3_fb["ok"])
        self.assertEqual(in3_fb["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_fb["inherited"], {})

    def test_delta_reverted_item_cannot_skip_registered_predecessor(self) -> None:
        """A→B→A 场景：rev3 相对已注册 rev2 的真实变化不得跳到 rev1 继承，生产与消费重放双拒伪造继承。"""
        root = self._fresh_root("delta_revert")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        raw1 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        in1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        prd_pin1 = self._register_prd(root, 1, reqs1, acs1)
        self._register_arch(root, 1, prd_pin1, ["REQ-01", "REQ-02"])
        reqs2 = [reqs1[0], {**reqs1[1], "statement": "中间版改为 B"}]
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs1))
        in2_r2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(res1, author, raw=raw1))
        self.assertTrue(in2_r2["ok"], in2_r2["findings"])
        delta_rub = {"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}
        adp2, _, _ = self._doc_adapter(self._clear_items_ans(delta_rub))
        res2 = doc_review.run_document_review(in2_r2, raw2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(res2.ok, res2.findings)
        self._register_prd(root, 2, reqs2, acs1)
        raw3 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs1, acs1))
        # 无 rev2 受信窗口时未改项 REQ-01 必须落 delta_missing[prior_evidence_unverifiable]
        in3_nowin = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(res1, author, raw=raw1))
        self.assertTrue(in3_nowin["ok"], in3_nowin["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), in3_nowin["inherited"])
        self.assertEqual(in3_nowin["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        in3 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(res1, author, raw=raw1), prior_chain={2: self._chain_entry(res2, author, raw=raw2)})
        self.assertTrue(in3["ok"], in3["findings"])
        self.assertNotIn(("req_refs", "REQ-02"), in3["inherited"])
        self.assertIn(("req_refs", "REQ-02"), in3["delta_current"])
        self.assertIn(("req_refs", "REQ-01"), in3["inherited"])

        adp3, _, _ = self._doc_adapter(self._clear_items_ans(delta_rub))
        res3 = doc_review.run_document_review(in3, raw3, groups, self._probe_for(groups, 0), execute=adp3.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(res3.ok, res3.findings)
        by_key = {it["key"]: it for sh in res3.shards for it in sh["items"]}
        self.assertEqual(by_key["REQ-02"]["source"], "current")
        self.assertEqual(by_key["REQ-01"]["source"], "inherited")
        self.assertEqual(by_key["REQ-01"]["inherited_from"]["artifact_rev"], 1)

        # 生产者拒绝把 delta_current 的 REQ-02 塞进 inherited；即便绕过生产者篡改落盘包，消费重放仍拒 E_REVIEW_RECORD_STALE
        r1_sh_sha = res1.receipt["evidence_shards"][0]["sha256"]
        fake_req2 = {
            "field": "req_refs", "key": "REQ-02", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_skip",
            "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(res1.report)), "receipt_sha256": res1.report["input"]["doc_receipt"]["sha256"], "shard_sha256": r1_sh_sha, "artifact_rev": 1, "artifact_sha256": in1["artifact"]["sha256"], "item_digest": in1["item_digests"][("req_refs", "REQ-02")]},
        }
        adp3f, prompts_3f, _ = self._doc_adapter(self._clear_items_ans(delta_rub))
        bad_prod = doc_review.run_document_review({**in3, "inherited": {**in3["inherited"], ("req_refs", "REQ-02"): fake_req2}}, raw3, groups, self._probe_for(groups, 0), execute=adp3f.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(bad_prod.ok)
        self.assertEqual(bad_prod.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(len(prompts_3f), 0)
        forged_rep3, forged_files3 = self._forge_inherited_row_bundle(res3, ("req_refs", "REQ-02"), fake_req2)
        self._register_prd(root, 3, reqs1, acs1)
        raw4 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(4, reqs1, acs1))
        in4 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw4, prior_report=forged_rep3, prior_artifact_raw=raw3, prior_file_reader=forged_files3.__getitem__, prior_trusted_exec_sha256=forged_rep3["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(res1, author, raw=raw1), 2: self._chain_entry(res2, author, raw=raw2)})
        self.assertFalse(in4["ok"])
        self.assertEqual(in4["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in4["inherited"], {})

    def test_delta_confirmed_milestone_round_trip(self) -> None:
        """真实 milestones confirm 端到端：合法 rev2 执行+回放通过、四代中间版通过、拒计划 JSON 候选、拒重复确认/改摘要/删原文。"""
        root = self._fresh_root("delta_ms_rt")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        prd_pin = self._register_prd(root, 1, reqs1, acs1)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        impact = {"schema": "codist/arch-impact@1", "prd": self._pin_ref(prd_pin), "arch": self._pin_ref(arch_pin), "level": "none", "reason": "bootstrap"}
        self._write_doc(root, "reviews/PRD-0001.rev1__ARCH-0001.rev1.impact.json", json.dumps(impact, ensure_ascii=False, indent=2) + "\n")
        # 注册覆盖 M2(REQ-02/AC-02) 的 DRW-0001 与覆盖 M1(REQ-01/AC-01) 的无关图纸 DRW-9999，验证 downstream_drawings 按受影响里程碑闭包收敛（R7 P1-4）
        t_m2 = self._make_task("T01", prd_pin, ["REQ-02"], ["AC-02"], title="cover m2")
        raw_drw_m2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd_pin, arch_pin, [t_m2]).replace('"milestone": "M1"', '"milestone": "M2"'))
        self._register_drawing(root, 1, raw_drw_m2)
        t_m1 = self._make_task("T01", prd_pin, ["REQ-01"], ["AC-01"], title="cover m1")
        raw_drw_m1 = self._write_doc(root, "drawings/DRW-9999.md", self._drawing_md(1, prd_pin, arch_pin, [t_m1], drawing_id="DRW-9999"))
        self._register_drawing(root, 1, raw_drw_m1, drawing_id="DRW-9999")

        ms1_list = [
            {"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "second", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_done", "req_refs": ["REQ-02"]},
        ]
        raw_ms1 = self._write_doc(root, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin, arch_pin, [], ms_list=ms1_list))
        in_ms1 = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms1)
        self.assertTrue(in_ms1["ok"], in_ms1["findings"])
        self.assertEqual(in_ms1["artifact"]["id"], "MILESTONES")
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._milestones_baseline_rubric("REQ-01")))
        ms1_res = doc_review.run_document_review(in_ms1, raw_ms1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(ms1_res.ok, ms1_res.findings)
        # 用正式产出的 MILESTONES rev1 评审报告及证据包过真实确认门（非手写事件）
        for rel_p, blob in ms1_res.files.items():
            dst = root / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(blob)
        self._write_doc(root, "reviews/MILESTONES.rev1.review.json", ms1_res.report_bytes.decode("utf-8"))
        out_buf = io.StringIO()
        code = milestones.main(["confirm", "docs/MILESTONES.draft.md", "--root", str(root), "--now", at])
        self.assertEqual(code, 0, out_buf.getvalue())

        # 把正式确认产物 plan.milestones.json 放到草案 .json 路径，或把合法草案字节放到 docs/plan.milestones.json 路径 → 均拒 E_REVIEW_RECORD_STALE（R6/R7 P2-1）
        plan_json_raw = (root / "docs" / "plan.milestones.json").read_bytes()
        in_plan_as_draft = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.json", plan_json_raw)
        self.assertFalse(in_plan_as_draft["ok"])
        self.assertEqual(in_plan_as_draft["code"], "E_REVIEW_RECORD_STALE")
        in_draft_at_plan = review_checks.document_receipt_inputs(root, "milestones", "docs/plan.milestones.json", json.dumps(in_ms1["block"], ensure_ascii=False).encode("utf-8"))
        self.assertFalse(in_draft_at_plan["ok"])
        self.assertEqual(in_draft_at_plan["code"], "E_REVIEW_RECORD_STALE")
        # 正式计划同义路径（docs/./plan.milestones.json、docs/sub/../plan.milestones.json、大小写别名 DOCS/plan.milestones.json）同样拒 E_REVIEW_RECORD_STALE（R8 P2-4 / R9 P2-3 / R10 P2-4）
        syn_paths = ["docs/./plan.milestones.json", "docs/sub/../plan.milestones.json"]
        if os.name == "nt" or ((root / "DOCS/plan.milestones.json").exists() and os.path.samefile(root / "DOCS/plan.milestones.json", root / "docs/plan.milestones.json")):
            syn_paths.append("DOCS/plan.milestones.json")
            self.assertEqual(review_model.identify("milestones", "DOCS/plan.milestones.json", root=root), ("milestones", "PLAN", None))
        for syn_p in syn_paths:
            in_syn = review_checks.document_receipt_inputs(root, "milestones", syn_p, json.dumps(in_ms1["block"], ensure_ascii=False).encode("utf-8"))
            self.assertFalse(in_syn["ok"])
            self.assertEqual(in_syn["code"], "E_REVIEW_RECORD_STALE")
        # 缺 milestones 字段、缺/空必填行字段（req_refs/after）与非法类型（req_refs=1 / after=1）在首次消费前返回带字段路径 finding，不抛 KeyError/TypeError（R8 P2-3 / R9 P2-2 / R10 P2-1）
        bad_ms_raw = json.dumps({"schema": milestones.SCHEMA, "prd": self._pin_ref(prd_pin), "arch": self._pin_ref(arch_pin)}, ensure_ascii=False).encode("utf-8")
        in_bad_ms = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.json", bad_ms_raw)
        self.assertFalse(in_bad_ms["ok"])
        self.assertEqual(in_bad_ms["code"], "E_FIELD_MISSING")
        self.assertTrue(any(f["path"] == "/milestones" for f in in_bad_ms["findings"]), in_bad_ms["findings"])
        for bad_fld in ("req_refs", "after"):
            bad_row = {**ms1_list[0], bad_fld: 1}
            bad_row_raw = json.dumps({**in_ms1["block"], "milestones": [bad_row]}, ensure_ascii=False).encode("utf-8")
            in_bad_row = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.json", bad_row_raw)
            self.assertFalse(in_bad_row["ok"])
            self.assertEqual(in_bad_row["code"], "E_TYPE_MISMATCH")
            self.assertTrue(any(f["path"] == f"/milestones/0/{bad_fld}" for f in in_bad_row["findings"]), in_bad_row["findings"])
            miss_row = {k: v for k, v in ms1_list[0].items() if k != bad_fld}
            in_miss_row = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.json", json.dumps({**in_ms1["block"], "milestones": [miss_row]}, ensure_ascii=False).encode("utf-8"))
            self.assertFalse(in_miss_row["ok"])
            self.assertEqual(in_miss_row["code"], "E_FIELD_MISSING")
            self.assertTrue(any(f["path"] == f"/milestones/0/{bad_fld}" for f in in_miss_row["findings"]), in_miss_row["findings"])
        in_empty_req = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.json", json.dumps({**in_ms1["block"], "milestones": [{**ms1_list[0], "req_refs": []}]}, ensure_ascii=False).encode("utf-8"))
        self.assertFalse(in_empty_req["ok"])
        self.assertEqual(in_empty_req["code"], "E_FIELD_MISSING")
        self.assertTrue(any(f["path"] == "/milestones/0/req_refs" for f in in_empty_req["findings"]), in_empty_req["findings"])
        # 只含空白的 req_refs=[" "] 在消费前拒绝，不让整行退出应审范围（R11 P2-1）
        in_ws_req = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.json", json.dumps({**in_ms1["block"], "milestones": [{**ms1_list[0], "req_refs": [" "]}]}, ensure_ascii=False).encode("utf-8"))
        self.assertFalse(in_ws_req["ok"])
        self.assertEqual(in_ws_req["code"], "E_TYPE_MISMATCH")
        self.assertTrue(any(f["path"] == "/milestones/0/req_refs" for f in in_ws_req["findings"]), in_ws_req["findings"])
        # 历史快照行形状错误也立返 finding，不抛 TypeError（R9 P2-2）
        hist_bad_raw = f"# MILESTONES\n\n```codist-milestones\n{json.dumps({**in_ms1['block'], 'milestones': [{**ms1_list[0], 'req_refs': 1}]}, ensure_ascii=False)}\n```\n".encode("utf-8")
        hist_bad_rep = json.loads(json.dumps(ms1_res.report))
        hist_bad_rep["input"]["artifact"].update({"sha256": canonical.sha256_hex(hist_bad_raw), "bytes_len": len(hist_bad_raw)})
        in_hist_bad = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms1, prior_report=hist_bad_rep, prior_artifact_raw=hist_bad_raw, prior_file_reader=ms1_res.files.__getitem__, prior_trusted_exec_sha256=ms1_res.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author)
        self.assertFalse(in_hist_bad["ok"])
        self.assertTrue(any(f["path"] == "/input/prior/artifact" for f in in_hist_bad["findings"]), in_hist_bad["findings"])

        # rev2 保持 M1(REQ-01) 不变，修改 M2(REQ-02) 的目标态；交同一份未改 ID 的旧候选报告且不显式传 prior_artifact_raw（从证据包 snapshot 回读）
        ms2_list = [ms1_list[0], {**ms1_list[1], "to_state": "m2_done_v2"}]
        raw_ms2 = self._write_doc(root, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin, arch_pin, [], ms_list=ms2_list))
        in_ms2 = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms2, **self._prior_args(ms1_res, author))
        self.assertTrue(in_ms2["ok"], in_ms2["findings"])
        self.assertEqual(in_ms2["axes"]["mode"], "delta")
        self.assertTrue(in_ms2["machine_facts"]["to_state"]["provable"], in_ms2["machine_facts"]["to_state"])
        self.assertEqual(in_ms2["machine_facts"]["downstream_drawings"], ["DRW-0001"])
        self.assertIn(("req_refs", "REQ-01"), in_ms2["inherited"])
        self.assertEqual(in_ms2["delta_current"], [("req_refs", "REQ-02")])
        ms_delta_rub = {"milestone": {"delta": {"to_state": "m2_done_v2", "drawing_advice": [{"drawing": "DRW-0001", "task": "T01", "action": "keep", "reason": "T01 already covers REQ-02/AC-02"}]}}}
        adp2, _, _ = self._doc_adapter(self._clear_items_ans(ms_delta_rub))
        ms2_res = doc_review.run_document_review(in_ms2, raw_ms2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(ms2_res.ok, ms2_res.findings)
        ms2_by_key = {it["key"]: it for sh in ms2_res.shards for it in sh["items"]}
        self.assertEqual(ms2_by_key["REQ-01"]["source"], "inherited")
        self.assertEqual(ms2_by_key["REQ-02"]["source"], "current")
        ms2_ver = review_checks.verify_document_receipt(ms2_res.report, in_ms2["artifact"], in_ms2["scope"], file_reader=ms2_res.files.__getitem__, raw=raw_ms2, root=root, trusted_exec_sha256=ms2_res.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author, expected_inherited=in_ms2["inherited"], expected_missing=in_ms2["delta_missing"])
        self.assertTrue(ms2_ver["ok"], ms2_ver["findings"])

        # 只清空 facts_file 里的 downstream_drawings 并重绑 facts_file+receipt，保留原受信 exec_sha256 → 拒 E_REVIEW_RECORD_STALE（R7 P1-5）
        f2_path = ms2_res.receipt["facts_file"]["path"]
        f2_obj = json.loads(ms2_res.files[f2_path].decode("utf-8"))
        f2_obj["facts"]["downstream_drawings"] = []
        f2_raw = canonical.canonical_bytes(f2_obj) + b"\n"
        rec2_t = json.loads(json.dumps(ms2_res.receipt))
        rec2_t["facts_file"].update({"sha256": canonical.sha256_hex(f2_raw), "bytes_len": len(f2_raw)})
        rec2_t_b = canonical.canonical_bytes(rec2_t) + b"\n"
        rep2_t = json.loads(json.dumps(ms2_res.report))
        r2_p = rep2_t["input"]["doc_receipt"]["path"]
        rep2_t["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(rec2_t_b), "bytes_len": len(rec2_t_b)})
        t2_files = {**ms2_res.files, f2_path: f2_raw, r2_p: rec2_t_b}
        ver_t2 = review_checks.verify_document_receipt(rep2_t, in_ms2["artifact"], in_ms2["scope"], file_reader=t2_files.__getitem__, raw=raw_ms2, root=root, trusted_exec_sha256=ms2_res.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author, expected_inherited=in_ms2["inherited"], expected_missing=in_ms2["delta_missing"])
        self.assertFalse(ver_t2["ok"])
        self.assertEqual(ver_t2["code"], "E_REVIEW_RECORD_STALE")

        # 旧里程碑 delta 包（无 prompt_format、无 prior_source 且 exec 无 facts_sha256）：缺宿主 expected_facts 时拒 E_REVIEW_RECORD_STALE（防改 downstream_drawings 绕过）；传宿主 expected_facts 时原包通过、篡改包被拒（R8 P1-4）
        lrec2 = json.loads(json.dumps(ms2_res.receipt))
        lrec2.pop("prompt_format", None)
        lrec2.pop("prior_source", None)
        lex2_raw = canonical.canonical_bytes({"schema": doc_review.EXEC_SCHEMA, "artifact": lrec2["artifact"], "exits": lrec2["exits"], "reviewers": lrec2["independence"]["reviewers"]}) + b"\n"
        lrec2_b = canonical.canonical_bytes(lrec2) + b"\n"
        lrep2 = json.loads(json.dumps(ms2_res.report))
        lrep2["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(lrec2_b), "bytes_len": len(lrec2_b), "exec_sha256": canonical.sha256_hex(lex2_raw), "exec_bytes_len": len(lex2_raw)})
        lfiles2 = {**ms2_res.files, r2_p: lrec2_b, lrep2["input"]["doc_receipt"]["exec_path"]: lex2_raw}
        ver_l2_nofacts = review_checks.verify_document_receipt(lrep2, in_ms2["artifact"], in_ms2["scope"], file_reader=lfiles2.__getitem__, raw=raw_ms2, root=root, trusted_exec_sha256=canonical.sha256_hex(lex2_raw), author_channel=author, expected_inherited=in_ms2["inherited"], expected_missing=in_ms2["delta_missing"])
        self.assertFalse(ver_l2_nofacts["ok"])
        self.assertEqual(ver_l2_nofacts["code"], "E_REVIEW_RECORD_STALE")
        ver_l2_ok = review_checks.verify_document_receipt(lrep2, in_ms2["artifact"], in_ms2["scope"], file_reader=lfiles2.__getitem__, raw=raw_ms2, root=root, expected_facts=in_ms2["machine_facts"], trusted_exec_sha256=canonical.sha256_hex(lex2_raw), author_channel=author, expected_inherited=in_ms2["inherited"], expected_missing=in_ms2["delta_missing"])
        self.assertFalse(ver_l2_ok["ok"], "@1 旧里程碑包缺必填受信字段必须拒绝")
        self.assertEqual(ver_l2_ok["code"], "E_REVIEW_RECORD_STALE")
        lrec2_tam = {**lrec2, "facts_file": {**lrec2["facts_file"], "sha256": canonical.sha256_hex(f2_raw), "bytes_len": len(f2_raw)}}
        lrec2_tam_b = canonical.canonical_bytes(lrec2_tam) + b"\n"
        lrep2_tam = json.loads(json.dumps(lrep2))
        lrep2_tam["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(lrec2_tam_b), "bytes_len": len(lrec2_tam_b)})
        ver_l2_tam = review_checks.verify_document_receipt(lrep2_tam, in_ms2["artifact"], in_ms2["scope"], file_reader={**lfiles2, f2_path: f2_raw, r2_p: lrec2_tam_b}.__getitem__, raw=raw_ms2, root=root, expected_facts=in_ms2["machine_facts"], trusted_exec_sha256=canonical.sha256_hex(lex2_raw), author_channel=author, expected_inherited=in_ms2["inherited"], expected_missing=in_ms2["delta_missing"])
        self.assertFalse(ver_l2_tam["ok"])
        self.assertEqual(ver_l2_tam["code"], "E_REVIEW_RECORD_STALE")

        # 候选计划闭包验证（R7 P1-4）：给 M2 新增无图纸覆盖的 REQ-03 → provable=False；新增有图纸覆盖的 M3 → provable=True 且仅影响 DRW-0003
        cand_root = self._fresh_root("delta_ms_cand_plan")
        reqs_p1, acs_p1 = self._sample_reqs_acs()
        p_pin1 = self._register_prd(cand_root, 1, reqs_p1, acs_p1)
        a_pin1 = self._register_arch(cand_root, 1, p_pin1, ["REQ-01", "REQ-02"])
        self._register_drawing(cand_root, 1, self._write_doc(cand_root, "drawings/DRW-0001.md", self._drawing_md(1, p_pin1, a_pin1, [self._make_task("T01", p_pin1, ["REQ-02"], ["AC-02"], title="c2")])))
        self._register_drawing(cand_root, 1, self._write_doc(cand_root, "drawings/DRW-9999.md", self._drawing_md(1, p_pin1, a_pin1, [self._make_task("T01", p_pin1, ["REQ-01"], ["AC-01"], title="c1")], drawing_id="DRW-9999")), drawing_id="DRW-9999")
        base_plan = {"schema": milestones.PLAN_SCHEMA, "prd": self._pin_ref(p_pin1), "arch": self._pin_ref(a_pin1), "milestones": [{"id": "M1", "scope": "base", "after": [], "from_state": "init", "to_state": "m1_done"}, {"id": "M2", "scope": "second", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_done"}], "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M2"}}
        self._write_doc(cand_root, "docs/plan.milestones.json", json.dumps(base_plan, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(cand_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(a_pin1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(base_plan))}, at=at)
        reqs_p2 = reqs_p1 + [{"req_id": "REQ-03", "statement": "新需求三", "origin": "user", "source_refs": ["codist/demo#03"], "acceptance": ["AC-03"]}]
        acs_p2 = acs_p1 + [{"ac_id": "AC-03", "criterion": "新验收三", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}]
        p_pin2 = self._register_prd(cand_root, 2, reqs_p2, acs_p2)
        raw_add_uncov = self._write_doc(cand_root, "docs/MILESTONES.draft.md", self._milestones_md(p_pin2, a_pin1, [], ms_list=[ms1_list[0], {**ms1_list[1], "req_refs": ["REQ-02", "REQ-03"]}]))
        in_uncov = review_checks.document_receipt_inputs(cand_root, "milestones", "docs/MILESTONES.draft.md", raw_add_uncov)
        self.assertTrue(in_uncov["ok"], in_uncov["findings"])
        self.assertFalse(in_uncov["machine_facts"]["to_state"]["provable"])
        self.assertTrue(any("REQ-03" in str(g) for g in in_uncov["machine_facts"]["to_state"]["gaps"]))
        self.assertEqual(in_uncov["machine_facts"]["downstream_drawings"], ["DRW-0001"])
        self._register_drawing(cand_root, 1, self._write_doc(cand_root, "drawings/DRW-0003.md", self._drawing_md(1, p_pin2, a_pin1, [self._make_task("T01", p_pin2, ["REQ-03"], ["AC-03"], title="c3")], drawing_id="DRW-0003")), drawing_id="DRW-0003")
        raw_new_m3 = self._write_doc(cand_root, "docs/MILESTONES.draft.md", self._milestones_md(p_pin2, a_pin1, [], ms_list=[ms1_list[0], ms1_list[1], {"id": "M3", "title": "third", "after": ["M2"], "from_state": "m2_done", "to_state": "m3_done", "req_refs": ["REQ-03"]}]))
        in_m3 = review_checks.document_receipt_inputs(cand_root, "milestones", "docs/MILESTONES.draft.md", raw_new_m3)
        self.assertTrue(in_m3["ok"], in_m3["findings"])
        self.assertTrue(in_m3["machine_facts"]["to_state"]["provable"], in_m3["machine_facts"]["to_state"])
        self.assertEqual(in_m3["machine_facts"]["downstream_drawings"], ["DRW-0003"])

        # 纯删除独立末端 M3（及其唯一需求 REQ-03）时，不扩大到保留的 M1/M2（M1 无图纸也不使 provable=False，downstream_drawings 仅含 DRW-0003）（R8 P2-2）
        del_root = self._fresh_root("delta_ms_pure_del")
        dp2 = self._register_prd(del_root, 1, reqs_p2, acs_p2)
        da1 = self._register_arch(del_root, 1, dp2, ["REQ-01", "REQ-02", "REQ-03"])
        self._register_drawing(del_root, 1, self._write_doc(del_root, "drawings/DRW-0001.md", self._drawing_md(1, dp2, da1, [self._make_task("T01", dp2, ["REQ-02"], ["AC-02"], title="c2")])))
        self._register_drawing(del_root, 1, self._write_doc(del_root, "drawings/DRW-0003.md", self._drawing_md(1, dp2, da1, [self._make_task("T01", dp2, ["REQ-03"], ["AC-03"], title="c3")], drawing_id="DRW-0003")), drawing_id="DRW-0003")
        # 注意：故意不注册覆盖 M1(REQ-01) 的图纸，证明纯删除 M3 不会把无关 M1 的既有缺口算进本次 provable
        plan_with_m3 = {"schema": milestones.PLAN_SCHEMA, "prd": self._pin_ref(dp2), "arch": self._pin_ref(da1), "milestones": [{"id": "M1", "scope": "base", "after": [], "from_state": "init", "to_state": "m1_done"}, {"id": "M2", "scope": "second", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_done"}, {"id": "M3", "scope": "third", "after": ["M2"], "from_state": "m2_done", "to_state": "m3_done"}], "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M2", "REQ-03": "M3"}}
        self._write_doc(del_root, "docs/plan.milestones.json", json.dumps(plan_with_m3, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(del_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(da1), "milestone_count": 3, "requirement_count": 3, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan_with_m3))}, at=at)
        dp3 = self._register_prd(del_root, 2, reqs_p1, acs_p1)
        raw_del_m3 = self._write_doc(del_root, "docs/MILESTONES.draft.md", self._milestones_md(dp3, da1, [], ms_list=[ms1_list[0], ms1_list[1]]))
        in_del = review_checks.document_receipt_inputs(del_root, "milestones", "docs/MILESTONES.draft.md", raw_del_m3)
        self.assertTrue(in_del["ok"], in_del["findings"])
        self.assertTrue(in_del["machine_facts"]["to_state"]["provable"], in_del["machine_facts"]["to_state"])
        self.assertEqual(in_del["machine_facts"]["downstream_drawings"], ["DRW-0003"])
        # 删除全部里程碑（milestones=[]）不得得到 provable=True，直接拒 /milestones（R9 P1-3）
        raw_empty_ms = self._write_doc(del_root, "docs/MILESTONES.empty.md", self._milestones_md(dp3, da1, [], ms_list=[]))
        in_empty_ms = review_checks.document_receipt_inputs(del_root, "milestones", "docs/MILESTONES.empty.md", raw_empty_ms)
        self.assertFalse(in_empty_ms["ok"])
        self.assertEqual(in_empty_ms["code"], "E_FIELD_MISSING")
        self.assertTrue(any(f["path"] == "/milestones" for f in in_empty_ms["findings"]), in_empty_ms["findings"])
        # 删除 M3 但其需求 REQ-03 仍留在候选 PRD 且未重新归属 → to_state.provable 必须为 False（R9 P1-3）
        raw_orph_del = self._write_doc(del_root, "docs/MILESTONES.orph.md", self._milestones_md(dp2, da1, [], ms_list=[ms1_list[0], ms1_list[1]]))
        in_orph_del = review_checks.document_receipt_inputs(del_root, "milestones", "docs/MILESTONES.orph.md", raw_orph_del)
        self.assertTrue(in_orph_del["ok"], in_orph_del["findings"])
        self.assertFalse(in_orph_del["machine_facts"]["to_state"]["provable"])
        self.assertTrue(any("REQ-03" in str(g.get("detail", "")) for g in in_orph_del["machine_facts"]["to_state"]["gaps"]))
        # 纯删除 M1（其 REQ-01 已退出候选 PRD），但保留的 M2 仍含悬空 after=["M1"] → to_state.provable 必须为 False 且报阻断 gap（R10 P1-3）
        dp4_no_r1 = self._register_prd(del_root, 3, [reqs_p1[1]], [acs_p1[1]])
        raw_dang_del = self._write_doc(del_root, "docs/MILESTONES.dang.md", self._milestones_md(dp4_no_r1, da1, [], ms_list=[ms1_list[1]]))
        in_dang_del = review_checks.document_receipt_inputs(del_root, "milestones", "docs/MILESTONES.dang.md", raw_dang_del)
        self.assertTrue(in_dang_del["ok"], in_dang_del["findings"])
        self.assertFalse(in_dang_del["machine_facts"]["to_state"]["provable"])
        self.assertTrue(any("M1" in str(g.get("detail", "")) and "M2" in str(g.get("detail", "")) for g in in_dang_del["machine_facts"]["to_state"]["blocking"]))
        # 重复里程碑 ID（首行 M2 含悬空 after=["M1"]、末行 M2 含 after=[]）不得遮住悬空依赖：入口拒 /milestones/1/id，直接调用 milestone_delta_facts 亦判 provable=False（R11 P1-3）
        dup_m2_list = [ms1_list[1], {**ms1_list[1], "after": []}]
        raw_dup_m2 = self._write_doc(del_root, "docs/MILESTONES.dupid.md", self._milestones_md(dp4_no_r1, da1, [], ms_list=dup_m2_list))
        in_dup_m2 = review_checks.document_receipt_inputs(del_root, "milestones", "docs/MILESTONES.dupid.md", raw_dup_m2)
        self.assertFalse(in_dup_m2["ok"])
        self.assertEqual(in_dup_m2["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertTrue(any(f["path"] == "/milestones/1/id" for f in in_dup_m2["findings"]), in_dup_m2["findings"])
        dup_m2_blk, _ = milestones.parse_document(raw_dup_m2.decode("utf-8"))
        assert dup_m2_blk is not None
        del_operation = review_checks.open_operation(del_root)
        base_ms, base_ms_findings = del_operation.verified_snapshot(
            ("milestones", review_model.PLAN_ID, 1), {"role": "doc", "require_digest": True}
        )
        del_prd, del_prd_findings = del_operation.verified_snapshot(dp4_no_r1, {"pin_hash": dp4_no_r1["hash"]})
        base_prd, base_prd_findings = del_operation.verified_snapshot(dp2, {"pin_hash": dp2["hash"]})
        del_drawings, del_drawings_findings = review_checks.latest_drawings(del_operation)
        direct_findings = base_ms_findings + del_prd_findings + base_prd_findings + del_drawings_findings
        assert not direct_findings, direct_findings
        assert base_ms is not None and del_prd is not None and base_prd is not None
        direct_mf = doc_facts.milestone_delta_facts(
            dup_m2_blk, base_ms.block, del_prd.block, base_prd.block, del_drawings, direct_findings
        )
        self.assertFalse(direct_mf["to_state"]["provable"])
        for bag in (direct_mf["to_state"]["gaps"], direct_mf["to_state"]["blocking"]):
            self.assertTrue(any("重复里程碑 id" in str(g.get("detail", "")) for g in bag), bag)
            self.assertTrue(any("M1" in str(g.get("detail", "")) and "M2" in str(g.get("detail", "")) for g in bag), bag)
        # 草案附带顶层 requirement_milestone 时仍按 milestones.SCHEMA 读 title/req_refs，修改 title 必变摘要；且与确认投影摘要一致（R12 P1-2）
        rm_draft_a = {"schema": milestones.SCHEMA, "prd": self._pin_ref(dp4_no_r1), "arch": self._pin_ref(da1), "milestones": [{**ms1_list[0], "title": "A"}], "requirement_milestone": {"REQ-01": "M1"}}
        rm_draft_b = {**rm_draft_a, "milestones": [{**ms1_list[0], "title": "B"}]}
        self.assertEqual(review_checks.item_digests("milestones", rm_draft_a), review_checks.item_digests("milestones", milestones.plan_document(rm_draft_a)))
        self.assertNotEqual(review_checks.item_digests("milestones", rm_draft_a)[("req_refs", "REQ-01")], review_checks.item_digests("milestones", rm_draft_b)[("req_refs", "REQ-01")])
        rm_ti = review_checks._text_info("milestones", f"# MS\n\n```codist-milestones\n{json.dumps(rm_draft_a, ensure_ascii=False, indent=2)}\n```\n", "docs/MILESTONES.draft.md")
        assert rm_ti is not None and rm_ti[6]
        ln_title = next(i for i, l in enumerate(rm_ti[0], 1) if '"title": "A"' in l)
        # S4 保守判据：来源引文只要连续且完全落入唯一业务对象 ("ms","M1") 内即可归属该对象
        self.assertEqual(review_checks._norm_evidence(del_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ln_title, "quote": '"A"'}, "docs/MILESTONES.draft.md", rm_ti, {}, {})["oid"], ("ms", "M1"))
        self.assertEqual(review_checks._norm_evidence(del_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ln_title, "quote": '"title": "A"'}, "docs/MILESTONES.draft.md", rm_ti, {}, {})["oid"], ("ms", "M1"))
        # 里程碑紧凑 JSON 对象内连续宽引文归属 ("ms","M1")，确认投影 PLAN_SCHEMA 仍不得作为原文
        cf_json = json.dumps({"schema": milestones.SCHEMA, "prd": self._pin_ref(dp4_no_r1), "arch": self._pin_ref(da1), "milestones": [{"id": "M1", "title": "scope", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]}]}, ensure_ascii=False, separators=(",", ":"))
        cf_ti = review_checks._text_info("milestones", f"# MS\n\n```codist-milestones\n{cf_json}\n```\n", "docs/MILESTONES.draft.md")
        assert cf_ti is not None and cf_ti[6]
        ln_cf = next(i for i, l in enumerate(cf_ti[0], 1) if '"id":"M1","title":"scope"' in l)
        self.assertEqual(review_checks._norm_evidence(del_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ln_cf, "quote": '"id":"M1","title":"scope"'}, "docs/MILESTONES.draft.md", cf_ti, {}, {})["oid"], ("ms", "M1"))
        self.assertEqual(review_checks._norm_evidence(del_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ln_cf, "quote": '"m1_done"'}, "docs/MILESTONES.draft.md", cf_ti, {}, {})["oid"], ("ms", "M1"))
        # 草案含重复 req_refs=["REQ-01","REQ-01"] 与确认投影按同一投影口径计算摘要（R11 P2-3）；原始 req_refs 数组与跨字段引文移出 in_slice 不得跨无正文中间版跳过（R12/R13 P1-3）；旧 R11 乱序重复继承行兼容且每节点惰性缓存一次（R13 P2-2 / P2-3）
        dupr_root = self._fresh_root("delta_ms_dup_req_dig")
        dr_p1 = self._register_prd(dupr_root, 1, reqs_p1, acs_p1)
        dr_a1 = self._register_arch(dupr_root, 1, dr_p1, ["REQ-01", "REQ-02"])
        dr_ms1 = [{**ms1_list[0], "req_refs": ["REQ-01", "REQ-01"]}, ms1_list[1]]
        dr_raw1 = self._write_doc(dupr_root, "docs/MILESTONES.draft.md", self._milestones_md(dr_p1, dr_a1, [], ms_list=dr_ms1))
        dr_in1 = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw1)
        def _ms_cite_field(tok: str, *, exact_val: bool = False):
            def _ans(pt: str) -> dict:
                path, sha, keys, lines = self._parse_prompt_meta(pt)
                ln_t, q_t = self._find_line(lines, tok)
                q_use = tok if exact_val else q_t
                items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_t, "quote": q_use} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
                return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
            return _ans
        # S4 改判（approval-s4.md）：M1.req_refs 数组重数由 ["REQ-01","REQ-01"] 减为 ["REQ-01"] 属于对象原文变化，
        # 因此 rev1→rev2 归 delta_current，rev1→rev2(prior_chain)→rev3(恢复) 归 prior_chain_changed_intermediate；
        # 仅当三代对象原始字节逐跳一致时才合法继承。
        dr_adp1, _, _ = self._doc_adapter(_ms_cite_field('"m1_done"', exact_val=True))
        dr_res1 = doc_review.run_document_review(dr_in1, dr_raw1, groups, self._probe_for(groups, 0), execute=dr_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(dr_res1.ok, dr_res1.findings)
        dr_adp1_raw, _, _ = self._doc_adapter(self._clear_items_ans(self._milestones_baseline_rubric("REQ-01")))
        dr_res1_raw = doc_review.run_document_review(dr_in1, dr_raw1, groups, self._probe_for(groups, 0), execute=dr_adp1_raw.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:01:00+08:00")
        self.assertTrue(dr_res1_raw.ok, dr_res1_raw.findings)
        dr_plan1 = milestones.plan_document(dr_in1["block"])
        self._write_doc(dupr_root, "docs/plan.milestones.json", json.dumps(dr_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(dupr_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(dr_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(dr_plan1))}, at=at)
        dr_raw2 = self._write_doc(dupr_root, "docs/MILESTONES.draft.md", self._milestones_md(dr_p1, dr_a1, [], ms_list=[ms1_list[0], {**ms1_list[1], "to_state": "m2_v2"}]))
        dr_in2_with = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw2, **self._prior_args(dr_res1, author))
        dr_in2_none = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw2, prior_report=None)
        self.assertEqual(dr_in2_with["previous_item_digests"], dr_in2_none["previous_item_digests"])
        # S4 改判：rev1→rev2 数组重数变化，REQ-01 进入 delta_current（不再继承）
        self.assertNotIn(("req_refs", "REQ-01"), dr_in2_with["inherited"])
        self.assertIn(("req_refs", "REQ-01"), dr_in2_with["delta_current"])
        dr_t2 = self._make_task("T01", dr_p1, ["REQ-02"], ["AC-02"], title="cover m2")
        dr_drw2 = self._write_doc(dupr_root, "drawings/DRW-0001.md", self._drawing_md(1, dr_p1, dr_a1, [dr_t2]).replace('"milestone": "M1"', '"milestone": "M2"'))
        self._register_drawing(dupr_root, 1, dr_drw2)
        dr_in2_bundle = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw2, **self._prior_args(dr_res1, author))
        dr_adp2, _, _ = self._doc_adapter(self._clear_items_ans({"milestone": {"delta": {"to_state": "m2_v2", "drawing_advice": [{"drawing": "DRW-0001", "task": "T01", "action": "keep", "reason": "ok"}]}}}))
        dr_res2 = doc_review.run_document_review(dr_in2_bundle, dr_raw2, groups, self._probe_for(groups, 0), execute=dr_adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:08:00+08:00")
        self.assertTrue(dr_res2.ok, dr_res2.findings)
        dr_plan2 = milestones.plan_document(dr_in2_none["block"])
        self._write_doc(dupr_root, "docs/plan.milestones.json", json.dumps(dr_plan2, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(dupr_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 2}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(dr_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(dr_plan2))}, at="2026-12-01T11:10:00+08:00")
        dr_raw3 = self._write_doc(dupr_root, "docs/MILESTONES.draft.md", self._milestones_md(dr_p1, dr_a1, [], ms_list=[{**ms1_list[0], "req_refs": ["REQ-01", "REQ-01"]}, {**ms1_list[1], "to_state": "m2_v3"}]))
        dr_in3_raw = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw3, **self._prior_args(dr_res1_raw, author))
        self.assertNotIn(("req_refs", "REQ-01"), dr_in3_raw["inherited"])
        self.assertEqual(dr_in3_raw["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        dr_in3_val_nobundle = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw3, **self._prior_args(dr_res1, author))
        self.assertNotIn(("req_refs", "REQ-01"), dr_in3_val_nobundle["inherited"])
        self.assertEqual(dr_in3_val_nobundle["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # S4 改判：提供 rev2 受信包后，rev1→rev2 已证 M1 数组重数变化，末版恢复仍记 prior_chain_changed_intermediate
        dr_in3_val = review_checks.document_receipt_inputs(dupr_root, "milestones", "docs/MILESTONES.draft.md", dr_raw3, **self._prior_args(dr_res1, author), prior_chain={2: self._chain_entry(dr_res2, author)})
        self.assertNotIn(("req_refs", "REQ-01"), dr_in3_val["inherited"])
        self.assertEqual(dr_in3_val["delta_missing"][("req_refs", "REQ-01")], "prior_chain_changed_intermediate")
        # 端到端跨字段紧凑 JSON 引文反例（R13 P1-3）：rev1 紧凑 JSON 引 "id":"M1","title":"scope"，rev2 仅确认投影，rev3 恢复 → 归 prior_evidence_unverifiable
        cf_root = self._fresh_root("delta_ms_cross_field_cite")
        cf_p1 = self._register_prd(cf_root, 1, reqs_p1, acs_p1)
        cf_a1 = self._register_arch(cf_root, 1, cf_p1, ["REQ-01", "REQ-02"])
        cf_b1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(cf_p1), "arch": self._pin_ref(cf_a1), "milestones": [{"id": "M1", "title": "scope", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]}, ms1_list[1]]}
        cf_raw1 = self._write_doc(cf_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{json.dumps(cf_b1, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        cf_in1 = review_checks.document_receipt_inputs(cf_root, "milestones", "docs/MILESTONES.draft.md", cf_raw1)
        cf_adp1, _, _ = self._doc_adapter(_ms_cite_field('"id":"M1","title":"scope"', exact_val=True))
        cf_res1 = doc_review.run_document_review(cf_in1, cf_raw1, groups, self._probe_for(groups, 0), execute=cf_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(cf_res1.ok, cf_res1.findings)
        cf_plan1 = milestones.plan_document(cf_b1)
        self._write_doc(cf_root, "docs/plan.milestones.json", json.dumps(cf_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(cf_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(cf_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(cf_plan1))}, at="2026-12-01T11:05:00+08:00")
        cf_plan2 = milestones.plan_document({**cf_b1, "milestones": [{"title": "scope", "id": "M1", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]}, {**ms1_list[1], "to_state": "m2_cf2"}]})
        self._write_doc(cf_root, "docs/plan.milestones.json", json.dumps(cf_plan2, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(cf_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 2}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(cf_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(cf_plan2))}, at="2026-12-01T11:10:00+08:00")
        cf_raw3 = self._write_doc(cf_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{json.dumps({**cf_b1, 'milestones': [cf_b1['milestones'][0], {**ms1_list[1], 'to_state': 'm2_cf3'}]}, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        cf_in3 = review_checks.document_receipt_inputs(cf_root, "milestones", "docs/MILESTONES.draft.md", cf_raw3, **self._prior_args(cf_res1, author))
        self.assertNotIn(("req_refs", "REQ-01"), cf_in3["inherited"])
        self.assertEqual(cf_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 里程碑单字段转义拼写双向反例 + 引文外转义正例（R14 P1-2 / R15 P1-2 / R15 P2-1）：
        # 1) 正向（rev1 "\u0041" 引 \u0041 → 无正文 rev2 "A" → rev3 "\u0041"）与反向（rev1 "A" 引 "A" → 无正文 rev2 "\u0041" → rev3 "A"）均归 prior_evidence_unverifiable
        esc_root = self._fresh_root("delta_ms_escape_spelling")
        esc_p1 = self._register_prd(esc_root, 1, reqs_p1, acs_p1)
        esc_a1 = self._register_arch(esc_root, 1, esc_p1, ["REQ-01", "REQ-02"])
        esc_b1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(esc_p1), "arch": self._pin_ref(esc_a1), "milestones": [{"id": "M1", "title": "A", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]}, ms1_list[1]]}
        esc_j1 = json.dumps(esc_b1, ensure_ascii=False, separators=(",", ":")).replace('"title":"A"', '"title":"\\u0041"')
        esc_raw1 = self._write_doc(esc_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{esc_j1}\n```\n")
        esc_in1 = review_checks.document_receipt_inputs(esc_root, "milestones", "docs/MILESTONES.draft.md", esc_raw1)
        esc_adp1, _, _ = self._doc_adapter(_ms_cite_field("\\u0041", exact_val=True))
        esc_res1 = doc_review.run_document_review(esc_in1, esc_raw1, groups, self._probe_for(groups, 0), execute=esc_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(esc_res1.ok, esc_res1.findings)
        esc_raw1_plain = self._write_doc(esc_root, "docs/MILESTONES.plain.md", f"# MS\n\n```codist-milestones\n{json.dumps(esc_b1, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        esc_in1_plain = review_checks.document_receipt_inputs(esc_root, "milestones", "docs/MILESTONES.plain.md", esc_raw1_plain)
        esc_adp1_plain, _, _ = self._doc_adapter(_ms_cite_field('"A"', exact_val=True))
        esc_res1_plain = doc_review.run_document_review(esc_in1_plain, esc_raw1_plain, groups, self._probe_for(groups, 0), execute=esc_adp1_plain.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:02:00+08:00")
        self.assertTrue(esc_res1_plain.ok, esc_res1_plain.findings)
        esc_plan1 = milestones.plan_document(esc_b1)
        self._write_doc(esc_root, "docs/plan.milestones.json", json.dumps(esc_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(esc_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(esc_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(esc_plan1))}, at="2026-12-01T11:05:00+08:00")
        esc_plan2 = milestones.plan_document({**esc_b1, "milestones": [esc_b1["milestones"][0], {**ms1_list[1], "to_state": "m2_esc2"}]})
        self._write_doc(esc_root, "docs/plan.milestones.json", json.dumps(esc_plan2, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(esc_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 2}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(esc_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(esc_plan2))}, at="2026-12-01T11:10:00+08:00")
        esc_j3 = json.dumps({**esc_b1, "milestones": [esc_b1["milestones"][0], {**ms1_list[1], "to_state": "m2_esc3"}]}, ensure_ascii=False, separators=(",", ":")).replace('"title":"A"', '"title":"\\u0041"')
        esc_raw3 = self._write_doc(esc_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{esc_j3}\n```\n")
        esc_in3 = review_checks.document_receipt_inputs(esc_root, "milestones", "docs/MILESTONES.draft.md", esc_raw3, **self._prior_args(esc_res1, author))
        self.assertNotIn(("req_refs", "REQ-01"), esc_in3["inherited"])
        self.assertEqual(esc_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        esc_raw3_plain = self._write_doc(esc_root, "docs/MILESTONES.plain.md", f"# MS\n\n```codist-milestones\n{json.dumps({**esc_b1, 'milestones': [esc_b1['milestones'][0], {**ms1_list[1], 'to_state': 'm2_esc3'}]}, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        esc_in3_rev = review_checks.document_receipt_inputs(esc_root, "milestones", "docs/MILESTONES.plain.md", esc_raw3_plain, **self._prior_args(esc_res1_plain, author))
        self.assertNotIn(("req_refs", "REQ-01"), esc_in3_rev["inherited"])
        self.assertEqual(esc_in3_rev["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 2) S4 改判（approval-s4.md）：prefixABC → prefix\u0041BC 引文外转义使 M1 对象原始字节改变，REQ-01 改判进 delta_current 重审
        pfx_root = self._fresh_root("delta_ms_prefix_escape")
        pfx_p1 = self._register_prd(pfx_root, 1, reqs_p1, acs_p1)
        pfx_a1 = self._register_arch(pfx_root, 1, pfx_p1, ["REQ-01", "REQ-02"])
        pfx_b1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(pfx_p1), "arch": self._pin_ref(pfx_a1), "milestones": [{"id": "M1", "title": "prefixABC", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]}, ms1_list[1]]}
        pfx_raw1 = self._write_doc(pfx_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{json.dumps(pfx_b1, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        pfx_in1 = review_checks.document_receipt_inputs(pfx_root, "milestones", "docs/MILESTONES.draft.md", pfx_raw1)
        pfx_adp1, _, _ = self._doc_adapter(_ms_cite_field("prefix", exact_val=True))
        pfx_res1 = doc_review.run_document_review(pfx_in1, pfx_raw1, groups, self._probe_for(groups, 0), execute=pfx_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(pfx_res1.ok, pfx_res1.findings)
        pfx_plan1 = milestones.plan_document(pfx_b1)
        self._write_doc(pfx_root, "docs/plan.milestones.json", json.dumps(pfx_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(pfx_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(pfx_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(pfx_plan1))}, at="2026-12-01T11:05:00+08:00")
        pfx_j2 = json.dumps({**pfx_b1, "milestones": [pfx_b1["milestones"][0], {**ms1_list[1], "to_state": "m2_pfx2"}]}, ensure_ascii=False, separators=(",", ":")).replace('"title":"prefixABC"', '"title":"prefix\\u0041BC"')
        pfx_raw2 = self._write_doc(pfx_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{pfx_j2}\n```\n")
        pfx_in2 = review_checks.document_receipt_inputs(pfx_root, "milestones", "docs/MILESTONES.draft.md", pfx_raw2, **self._prior_args(pfx_res1, author))
        self.assertTrue(pfx_in2["ok"], pfx_in2["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), pfx_in2["inherited"])
        self.assertIn(("req_refs", "REQ-01"), pfx_in2["delta_current"])
        # 3) 正文齐全时里程碑引文不得跨字段或跨 after 索引位置替代（R16 P1）：rev1 title="\u0041",from_state="A" 引 title 的 \u0041 → rev2 交换为 title="A",from_state="\u0041" → REQ-01 必进 delta_current 且不在 inherited；after 元素交换拼写同理
        sw_root = self._fresh_root("delta_ms_field_swap")
        sw_p1 = self._register_prd(sw_root, 1, reqs_p1, acs_p1)
        sw_a1 = self._register_arch(sw_root, 1, sw_p1, ["REQ-01", "REQ-02"])
        sw_b1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(sw_p1), "arch": self._pin_ref(sw_a1), "milestones": [{"id": "M1", "title": "A", "after": [], "from_state": "A", "to_state": "m1_done", "req_refs": ["REQ-01"]}, {**ms1_list[1], "after": ["M1", "M1"]}]}
        sw_j1 = json.dumps(sw_b1, ensure_ascii=False, separators=(",", ":")).replace('"title":"A"', '"title":"\\u0041"').replace('"after":["M1","M1"]', '"after":["\\u004d1","M1"]')
        sw_raw1 = self._write_doc(sw_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{sw_j1}\n```\n")
        sw_in1 = review_checks.document_receipt_inputs(sw_root, "milestones", "docs/MILESTONES.draft.md", sw_raw1)
        def _sw_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln1, _ = self._find_line(lines, "\\u0041")
            ln2, _ = self._find_line(lines, "\\u004d1")
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln1 if k == "REQ-01" else ln2, "quote": "\\u0041" if k == "REQ-01" else "\\u004d1"}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        sw_adp1, _, _ = self._doc_adapter(_sw_ans)
        sw_res1 = doc_review.run_document_review(sw_in1, sw_raw1, groups, self._probe_for(groups, 0), execute=sw_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(sw_res1.ok, sw_res1.findings)
        sw_plan1 = milestones.plan_document(sw_b1)
        self._write_doc(sw_root, "docs/plan.milestones.json", json.dumps(sw_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(sw_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(sw_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(sw_plan1))}, at="2026-12-01T11:05:00+08:00")
        sw_j2 = json.dumps(sw_b1, ensure_ascii=False, separators=(",", ":")).replace('"from_state":"A"', '"from_state":"\\u0041"').replace('"after":["M1","M1"]', '"after":["M1","\\u004d1"]')
        sw_raw2 = self._write_doc(sw_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{sw_j2}\n```\n")
        sw_in2 = review_checks.document_receipt_inputs(sw_root, "milestones", "docs/MILESTONES.draft.md", sw_raw2, **self._prior_args(sw_res1, author))
        self.assertTrue(sw_in2["ok"], sw_in2["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), sw_in2["inherited"])
        self.assertIn(("req_refs", "REQ-01"), sw_in2["delta_current"])
        self.assertNotIn(("req_refs", "REQ-02"), sw_in2["inherited"])
        self.assertIn(("req_refs", "REQ-02"), sw_in2["delta_current"])
        # 4) 分行 + 空白行 + 互换字段端到端反例与正例（R17 P1）：引文范围上扩包含空白行导致 in_slice=False 时，仍按命中词元标签逐跳锁定，不得退回行上下文
        ml_root = self._fresh_root("delta_ms_multiline_blank_swap")
        ml_p1 = self._register_prd(ml_root, 1, reqs_p1, acs_p1)
        ml_a1 = self._register_arch(ml_root, 1, ml_p1, ["REQ-01", "REQ-02"])
        ml_j1 = (
            '{\n'
            f'  "schema": {json.dumps(milestones.SCHEMA)},\n'
            f'  "prd": {json.dumps(self._pin_ref(ml_p1), ensure_ascii=False)},\n'
            f'  "arch": {json.dumps(self._pin_ref(ml_a1), ensure_ascii=False)},\n'
            '  "milestones": [\n'
            '    {\n'
            '      "id": "M1",\n'
            '      "title":\n'
            '\n'
            '\n'
            '      "\\u0041",\n'
            '      "to_state": "m1_done",\n'
            '      "from_state": "A",\n'
            '      "after": [],\n'
            '      "req_refs": ["REQ-01"]\n'
            '    },\n'
            '    {\n'
            '      "id": "M2",\n'
            '      "title": "\\u0041",\n'
            '      "from_state": "m1_done",\n'
            '      "to_state": "m2_done",\n'
            '      "after": [\n'
            '\n'
            '\n'
            '        "\\u004d1",\n'
            '        "M1"\n'
            '      ],\n'
            '      "req_refs": ["REQ-02"]\n'
            '    }\n'
            '  ]\n'
            '}'
        )
        ml_raw1 = self._write_doc(ml_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{ml_j1}\n```\n")
        ml_in1 = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw1)
        def _ml_ans(q1: str = "\\u0041"):
            def _ans(pt: str) -> dict:
                path, sha, keys, lines = self._parse_prompt_meta(pt)
                ln1, _ = self._find_line(lines, '\\u0041",')
                ln2, _ = self._find_line(lines, "\\u004d1")
                items = [
                    {
                        "key": k, "verdict": "clear", "reason": "ok",
                        "evidence": {"material": path, "line": ln1 - 1, "end_line": ln1, "quote": q1} if k == "REQ-01"
                        else {"material": path, "line": ln2 - 1, "end_line": ln2, "quote": "\\u004d1"},
                    }
                    for k in keys
                ]
                return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
            return _ans
        ml_adp1, _, _ = self._doc_adapter(_ml_ans())
        ml_res1 = doc_review.run_document_review(ml_in1, ml_raw1, groups, self._probe_for(groups, 0), execute=ml_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(ml_res1.ok, ml_res1.findings)
        ml_adp1_wide, _, _ = self._doc_adapter(_ml_ans('\n      "\\u0041",'))
        ml_res1_wide = doc_review.run_document_review(ml_in1, ml_raw1, groups, self._probe_for(groups, 0), execute=ml_adp1_wide.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:01:00+08:00")
        self.assertTrue(ml_res1_wide.ok, ml_res1_wide.findings)
        ml_plan1 = milestones.plan_document(ml_in1["block"])
        self._write_doc(ml_root, "docs/plan.milestones.json", json.dumps(ml_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(ml_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(ml_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(ml_plan1))}, at="2026-12-01T11:05:00+08:00")
        # a) 互换 M1 的 title/from_state 字段名及 M2 的 after 元素位置（且 M2 仍保留 title="\u0041" 验证跨 milestone 不替代，引文邻行完全相同）
        ml_j2_swap = (
            ml_j1.replace('      "title":\n', '      "from_state":\n', 1)
            .replace('      "from_state": "A",\n', '      "title": "A",\n', 1)
            .replace('        "\\u004d1",\n        "M1"\n', '        "M1",\n        "\\u004d1"\n', 1)
        )
        ml_raw2_swap = self._write_doc(ml_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{ml_j2_swap}\n```\n")
        ml_t1 = review_checks._text_info("milestones", ml_raw1.decode("utf-8"), "docs/MILESTONES.draft.md")
        ml_t2 = review_checks._text_info("milestones", ml_raw2_swap.decode("utf-8"), "docs/MILESTONES.draft.md")
        assert ml_t1 is not None and ml_t2 is not None
        ml_ln1 = next(i for i, l in enumerate(ml_t1[0], 1) if '\\u0041",' in l)
        ml_in2_swap = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_swap, **self._prior_args(ml_res1, author))
        self.assertTrue(ml_in2_swap["ok"], ml_in2_swap["findings"])
        self.assertIn(("req_refs", "REQ-01"), ml_in2_swap["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), ml_in2_swap["inherited"])
        self.assertIn(("req_refs", "REQ-02"), ml_in2_swap["delta_current"])
        self.assertNotIn(("req_refs", "REQ-02"), ml_in2_swap["inherited"])
        # 整行/多行带缩进与逗号引文同样不得跨字段替代
        ml_in2_wide_swap = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_swap, **self._prior_args(ml_res1_wide, author))
        self.assertTrue(ml_in2_wide_swap["ok"], ml_in2_wide_swap["findings"])
        self.assertIn(("req_refs", "REQ-01"), ml_in2_wide_swap["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), ml_in2_wide_swap["inherited"])
        # b) S4 保留正例：对象内连续宽引文（含空白行）在 M1 原文未变（仅改 M2 to_state）时仍合法继承
        ml_j2_keep = ml_j1.replace('"to_state": "m2_done"', '"to_state": "m2_v2"', 1)
        ml_raw2_keep = self._write_doc(ml_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{ml_j2_keep}\n```\n")
        ml_in2_keep = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_keep, **self._prior_args(ml_res1, author))
        self.assertTrue(ml_in2_keep["ok"], ml_in2_keep["findings"])
        self.assertIn(("req_refs", "REQ-01"), ml_in2_keep["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), ml_in2_keep["delta_current"])
        ml_in2_wide_keep = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_keep, **self._prior_args(ml_res1_wide, author))
        self.assertTrue(ml_in2_wide_keep["ok"], ml_in2_wide_keep["findings"])
        self.assertIn(("req_refs", "REQ-01"), ml_in2_wide_keep["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), ml_in2_wide_keep["delta_current"])
        # c) 申报范围跨围栏：若范围内在 M1 与 M2 均命中 \u0041 → 归属不唯一返 None；若仅在 M1 内唯一命中 m1_done → 归属 ("ms","M1")
        ml_t2_keep = review_checks._text_info("milestones", ml_raw2_keep.decode("utf-8"), "docs/MILESTONES.draft.md")
        assert ml_t2_keep is not None
        self.assertIsNone(review_checks._norm_evidence(ml_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ml_ln1 - 1, "end_line": len(ml_t1[0]), "quote": "\\u0041"}, "docs/MILESTONES.draft.md", ml_t1, {}, {}))
        ml_ev_fence = review_checks._norm_evidence(ml_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ml_ln1 - 1, "end_line": len(ml_t1[0]), "quote": '"to_state": "m1_done"'}, "docs/MILESTONES.draft.md", ml_t1, {}, {})
        assert ml_ev_fence is not None and ml_ev_fence["oid"] == ("ms", "M1")
        ml_node1 = {"rev": 1, "block": ml_in1["block"], "pin_map": {}, "upstream": {}, "tinfo": ml_t1}
        ml_node_swap = {"rev": 2, "block": ml_in2_swap["block"], "pin_map": {}, "upstream": {}, "tinfo": ml_t2}
        ml_node_keep = {"rev": 2, "block": ml_in2_keep["block"], "pin_map": {}, "upstream": {}, "tinfo": ml_t2_keep}
        self.assertEqual(doc_delta.hop_objects_status(ml_node1, ml_node_swap, ("req_refs", "REQ-01"), ml_ev_fence, {"kind": "milestones"}), "changed")
        self.assertEqual(doc_delta.hop_objects_status(ml_node1, ml_node_keep, ("req_refs", "REQ-01"), ml_ev_fence, {"kind": "milestones"}), "ok")
        # 5) R18 四例正反双向端到端回归（结构绑定 + 三态区分，全走真实入口）：
        # 5a) R18 P1-1（U+2028 变体，正反两向）：M2.to_state 含字面 U+2028，保留 M1 空白行与字段互换 → 原文切片不拆坏 JSON，互换必进 delta_current、未互换必进 inherited
        u28_root = self._fresh_root("delta_ms_r18_p1_1_u2028")
        u28_p1 = self._register_prd(u28_root, 1, reqs_p1, acs_p1)
        u28_a1 = self._register_arch(u28_root, 1, u28_p1, ["REQ-01", "REQ-02"])
        u28_j1 = ml_j1.replace('"to_state": "m2_done"', '"to_state": "m2\u2028done"', 1)
        u28_raw1 = self._write_doc(u28_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{u28_j1}\n```\n")
        u28_t1 = review_checks._text_info("milestones", u28_raw1.decode("utf-8"), "docs/MILESTONES.draft.md")
        assert u28_t1 is not None
        self.assertTrue(u28_t1[6])
        u28_in1 = review_checks.document_receipt_inputs(u28_root, "milestones", "docs/MILESTONES.draft.md", u28_raw1)
        u28_adp1, _, _ = self._doc_adapter(_ml_ans())
        u28_res1 = doc_review.run_document_review(u28_in1, u28_raw1, groups, self._probe_for(groups, 0), execute=u28_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(u28_res1.ok, u28_res1.findings)
        u28_plan1 = milestones.plan_document(u28_in1["block"])
        self._write_doc(u28_root, "docs/plan.milestones.json", json.dumps(u28_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(u28_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(u28_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(u28_plan1))}, at="2026-12-01T11:05:00+08:00")
        u28_j2_swap = ml_j2_swap.replace('"to_state": "m2_done"', '"to_state": "m2\u2028done"', 1)
        u28_raw2_swap = self._write_doc(u28_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{u28_j2_swap}\n```\n")
        u28_in2_swap = review_checks.document_receipt_inputs(u28_root, "milestones", "docs/MILESTONES.draft.md", u28_raw2_swap, **self._prior_args(u28_res1, author))
        self.assertTrue(u28_in2_swap["ok"], u28_in2_swap["findings"])
        self.assertIn(("req_refs", "REQ-01"), u28_in2_swap["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), u28_in2_swap["inherited"])
        u28_j2_keep = u28_j1.replace('"to_state": "m2\u2028done"', '"to_state": "m2\u2028v2"', 1)
        u28_raw2_keep = self._write_doc(u28_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{u28_j2_keep}\n```\n")
        u28_in2_keep = review_checks.document_receipt_inputs(u28_root, "milestones", "docs/MILESTONES.draft.md", u28_raw2_keep, **self._prior_args(u28_res1, author))
        self.assertTrue(u28_in2_keep["ok"], u28_in2_keep["findings"])
        self.assertIn(("req_refs", "REQ-01"), u28_in2_keep["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), u28_in2_keep["delta_current"])
        # 5b) S4 改判（删除重复 id 局部反证）：M2 重复 "id":"M2" 使全局索引失败（ok=False），无论源/目标哪侧重复 id，
        # 归属均不唯一，一律落 delta_missing[prior_evidence_unverifiable] 且不派本轮评审
        did_root = self._fresh_root("delta_ms_r18_p1_1_dupid")
        did_p1 = self._register_prd(did_root, 1, reqs_p1, acs_p1)
        did_a1 = self._register_arch(did_root, 1, did_p1, ["REQ-01", "REQ-02"])
        did_j1 = ml_j1.replace('      "id": "M2",\n', '      "id": "M2",\n      "id": "M2",\n', 1)
        did_raw1 = self._write_doc(did_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{did_j1}\n```\n")
        did_t1 = review_checks._text_info("milestones", did_raw1.decode("utf-8"), "docs/MILESTONES.draft.md")
        assert did_t1 is not None
        self.assertFalse(did_t1[6])
        self.assertEqual(did_t1[5], {})
        did_in1 = review_checks.document_receipt_inputs(did_root, "milestones", "docs/MILESTONES.draft.md", did_raw1)
        did_adp1, _, _ = self._doc_adapter(_ml_ans())
        did_res1 = doc_review.run_document_review(did_in1, did_raw1, groups, self._probe_for(groups, 0), execute=did_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(did_res1.ok, did_res1.findings)
        did_plan1 = milestones.plan_document(did_in1["block"])
        self._write_doc(did_root, "docs/plan.milestones.json", json.dumps(did_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(did_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(did_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(did_plan1))}, at="2026-12-01T11:05:00+08:00")
        did_j2_swap = ml_j2_swap.replace('      "id": "M2",\n', '      "id": "M2",\n      "id": "M2",\n', 1)
        did_raw2_swap = self._write_doc(did_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{did_j2_swap}\n```\n")
        did_in2_swap = review_checks.document_receipt_inputs(did_root, "milestones", "docs/MILESTONES.draft.md", did_raw2_swap, **self._prior_args(did_res1, author))
        self.assertTrue(did_in2_swap["ok"], did_in2_swap["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), did_in2_swap["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), did_in2_swap["delta_current"])
        self.assertEqual(did_in2_swap["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        self.assertEqual(did_in2_swap["delta_missing"][("req_refs", "REQ-02")], "prior_evidence_unverifiable")
        did_dispatched_swap: list[list[str]] = []
        def _capture_assigned(bucket: list[list[str]]):
            def _ans(pt: str) -> dict:
                _, _, keys, _ = self._parse_prompt_meta(pt)
                bucket.append(list(keys))
                return self._clear_items_ans({"milestone": {"delta": {"to_state": "m2_done", "drawing_advice": []}}})(pt)
            return _ans
        did_adp2_sw, _, _ = self._doc_adapter(_capture_assigned(did_dispatched_swap))
        doc_review.run_document_review(did_in2_swap, did_raw2_swap, groups, self._probe_for(groups, 0), execute=did_adp2_sw.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:10:00+08:00")
        self.assertFalse(any("REQ-01" in ks for ks in did_dispatched_swap), did_dispatched_swap)
        self.assertFalse(any("REQ-02" in ks for ks in did_dispatched_swap), did_dispatched_swap)
        did_raw2_keep = self._write_doc(did_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{did_j1.replace('m2_done', 'm2_v2', 1)}\n```\n")
        did_in2_keep = review_checks.document_receipt_inputs(did_root, "milestones", "docs/MILESTONES.draft.md", did_raw2_keep, **self._prior_args(did_res1, author))
        self.assertEqual(did_in2_keep["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        did_j2_col = ml_j2_swap.replace('      "id": "M2",\n', '      "id": "M1",\n      "id": "M2",\n', 1)
        did_raw2_col = self._write_doc(did_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{did_j2_col}\n```\n")
        did_in2_col = review_checks.document_receipt_inputs(did_root, "milestones", "docs/MILESTONES.draft.md", did_raw2_col, **self._prior_args(did_res1, author))
        self.assertEqual(did_in2_col["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        ml_j2_dup_tgt = ml_j2_keep.replace('      "id": "M2",\n', '      "id": "M2",\n      "id": "M2",\n', 1)
        ml_raw2_dup_tgt = self._write_doc(ml_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{ml_j2_dup_tgt}\n```\n")
        ml_in2_dup_tgt = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_dup_tgt, **self._prior_args(ml_res1, author))
        self.assertEqual(ml_in2_dup_tgt["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        ml_j2_dup_tgt_sw = ml_j2_swap.replace('      "id": "M2",\n', '      "id": "M2",\n      "id": "M2",\n', 1)
        ml_raw2_dup_tgt_sw = self._write_doc(ml_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{ml_j2_dup_tgt_sw}\n```\n")
        ml_in2_dup_tgt_sw = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_dup_tgt_sw, **self._prior_args(ml_res1, author))
        self.assertNotIn(("req_refs", "REQ-01"), ml_in2_dup_tgt_sw["inherited"])
        self.assertEqual(ml_in2_dup_tgt_sw["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 5c) R18 P1-2（宽引文跨 title/to_state 两处，rev2 末尾另写 title，正反两向）：完整连续引文只剩一处时必进 delta_current、不在 inherited；完整连续未变时必进 inherited
        sp2_root = self._fresh_root("delta_ms_r18_p1_2_split_wide")
        sp2_p1 = self._register_prd(sp2_root, 1, reqs_p1, acs_p1)
        sp2_a1 = self._register_arch(sp2_root, 1, sp2_p1, ["REQ-01", "REQ-02"])
        sp2_j1 = (
            '{\n'
            f'  "schema": {json.dumps(milestones.SCHEMA)},\n'
            f'  "prd": {json.dumps(self._pin_ref(sp2_p1), ensure_ascii=False)},\n'
            f'  "arch": {json.dumps(self._pin_ref(sp2_a1), ensure_ascii=False)},\n'
            '  "milestones": [\n'
            '    {\n'
            '      "id": "M1",\n'
            '      "title":\n'
            '\n'
            '      "\\u0041",\n'
            '      "to_state": "m1_done",\n'
            '      "after": [],\n'
            '      "from_state": "A",\n'
            '      "req_refs": ["REQ-01"]\n'
            '    },\n'
            '    {\n'
            '      "id": "M2",\n'
            '      "title": "second",\n'
            '      "from_state": "m1_done",\n'
            '      "to_state": "m2_done",\n'
            '      "after": ["M1"],\n'
            '      "req_refs": ["REQ-02"]\n'
            '    }\n'
            '  ]\n'
            '}'
        )
        sp2_raw1 = self._write_doc(sp2_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{sp2_j1}\n```\n")
        sp2_in1 = review_checks.document_receipt_inputs(sp2_root, "milestones", "docs/MILESTONES.draft.md", sp2_raw1)
        sp2_quote = '      "\\u0041",\n      "to_state": "m1_done",'
        def _sp2_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_v, _ = self._find_line(lines, '\\u0041",')
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_v, "end_line": ln_v + 1, "quote": sp2_quote} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        sp2_adp1, _, _ = self._doc_adapter(_sp2_ans)
        sp2_res1 = doc_review.run_document_review(sp2_in1, sp2_raw1, groups, self._probe_for(groups, 0), execute=sp2_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(sp2_res1.ok, sp2_res1.findings)
        sp2_plan1 = milestones.plan_document(sp2_in1["block"])
        self._write_doc(sp2_root, "docs/plan.milestones.json", json.dumps(sp2_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(sp2_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(sp2_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(sp2_plan1))}, at="2026-12-01T11:05:00+08:00")
        sp2_j2_split = (
            sp2_j1.replace('      "title":\n', '      "from_state":\n', 1)
            .replace('      "from_state": "A",\n', '', 1)
            .replace('      "req_refs": ["REQ-01"]\n', '      "req_refs": ["REQ-01"],\n      "title": "\\u0041"\n', 1)
        )
        sp2_raw2_split = self._write_doc(sp2_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{sp2_j2_split}\n```\n")
        sp2_t1 = review_checks._text_info("milestones", sp2_raw1.decode("utf-8"), "docs/MILESTONES.draft.md")
        sp2_t2 = review_checks._text_info("milestones", sp2_raw2_split.decode("utf-8"), "docs/MILESTONES.draft.md")
        assert sp2_t1 is not None and sp2_t2 is not None
        sp2_in2_split = review_checks.document_receipt_inputs(sp2_root, "milestones", "docs/MILESTONES.draft.md", sp2_raw2_split, **self._prior_args(sp2_res1, author))
        self.assertTrue(sp2_in2_split["ok"], sp2_in2_split["findings"])
        self.assertEqual(sp2_in2_split["item_digests"][("req_refs", "REQ-01")], sp2_in1["item_digests"][("req_refs", "REQ-01")])
        self.assertIn(("req_refs", "REQ-01"), sp2_in2_split["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), sp2_in2_split["inherited"])
        # S4 保留正例：对象内连续宽引文，M1 原文未变（仅改 M2）→ 合法继承
        sp2_raw2_keep = self._write_doc(sp2_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{sp2_j1.replace('m2_done', 'm2_v2', 1)}\n```\n")
        sp2_in2_keep = review_checks.document_receipt_inputs(sp2_root, "milestones", "docs/MILESTONES.draft.md", sp2_raw2_keep, **self._prior_args(sp2_res1, author))
        self.assertTrue(sp2_in2_keep["ok"], sp2_in2_keep["findings"])
        self.assertIn(("req_refs", "REQ-01"), sp2_in2_keep["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), sp2_in2_keep["delta_current"])
        # 5d) 跨项引文 M1.REQ-01 引用 M2.title 的 enabled：M2.title 改 no longer enabled 必进 delta_current；
        # S4 改判（approval-s4.md）：被引业务对象 M2 的无关成员 M2.to_state 变化也使 M2 原始字节改变，REQ-01 改判进 delta_current
        xi_root = self._fresh_root("delta_ms_r18_p1_3_cross_item")
        xi_p1 = self._register_prd(xi_root, 1, reqs_p1, acs_p1)
        xi_a1 = self._register_arch(xi_root, 1, xi_p1, ["REQ-01", "REQ-02"])
        xi_ms1 = [ms1_list[0], {**ms1_list[1], "title": "enabled"}]
        xi_raw1 = self._write_doc(xi_root, "docs/MILESTONES.draft.md", self._milestones_md(xi_p1, xi_a1, [], ms_list=xi_ms1))
        xi_in1 = review_checks.document_receipt_inputs(xi_root, "milestones", "docs/MILESTONES.draft.md", xi_raw1)
        xi_adp1, _, _ = self._doc_adapter(_ms_cite_field("enabled", exact_val=True))
        xi_res1 = doc_review.run_document_review(xi_in1, xi_raw1, groups, self._probe_for(groups, 0), execute=xi_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(xi_res1.ok, xi_res1.findings)
        xi_plan1 = milestones.plan_document(xi_in1["block"])
        self._write_doc(xi_root, "docs/plan.milestones.json", json.dumps(xi_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(xi_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(xi_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(xi_plan1))}, at="2026-12-01T11:05:00+08:00")
        xi_raw2_neg = self._write_doc(xi_root, "docs/MILESTONES.draft.md", self._milestones_md(xi_p1, xi_a1, [], ms_list=[ms1_list[0], {**ms1_list[1], "title": "no longer enabled"}]))
        xi_in2_neg = review_checks.document_receipt_inputs(xi_root, "milestones", "docs/MILESTONES.draft.md", xi_raw2_neg, **self._prior_args(xi_res1, author))
        self.assertTrue(xi_in2_neg["ok"], xi_in2_neg["findings"])
        self.assertEqual(xi_in2_neg["item_digests"][("req_refs", "REQ-01")], xi_in1["item_digests"][("req_refs", "REQ-01")])
        self.assertIn(("req_refs", "REQ-01"), xi_in2_neg["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), xi_in2_neg["inherited"])
        xi_raw2_pos = self._write_doc(xi_root, "docs/MILESTONES.draft.md", self._milestones_md(xi_p1, xi_a1, [], ms_list=[ms1_list[0], {**ms1_list[1], "title": "enabled", "to_state": "m2_v2"}]))
        xi_in2_pos = review_checks.document_receipt_inputs(xi_root, "milestones", "docs/MILESTONES.draft.md", xi_raw2_pos, **self._prior_args(xi_res1, author))
        self.assertTrue(xi_in2_pos["ok"], xi_in2_pos["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), xi_in2_pos["inherited"])
        self.assertIn(("req_refs", "REQ-01"), xi_in2_pos["delta_current"])
        # 5e) R18 P2（仅另一里程碑加入 U+2028，含前置 M2 致行号位移，正反两向）：M1 未变仍必 inherited；同轮改 M1 拼写仍必 delta_current
        p2_root = self._fresh_root("delta_ms_r18_p2_unrelated_u2028")
        p2_p1 = self._register_prd(p2_root, 1, reqs_p1, acs_p1)
        p2_a1 = self._register_arch(p2_root, 1, p2_p1, ["REQ-01", "REQ-02"])
        p2_b1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(p2_p1), "arch": self._pin_ref(p2_a1), "milestones": [{**ms1_list[1], "after": []}, {"id": "M1", "title": "A", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]}]}
        p2_j1 = json.dumps(p2_b1, ensure_ascii=False, indent=2).replace('"title": "A"', '"title": "\\u0041"', 1)
        p2_raw1 = self._write_doc(p2_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{p2_j1}\n```\n")
        p2_in1 = review_checks.document_receipt_inputs(p2_root, "milestones", "docs/MILESTONES.draft.md", p2_raw1)
        p2_adp1, _, _ = self._doc_adapter(_ms_cite_field("\\u0041", exact_val=True))
        p2_res1 = doc_review.run_document_review(p2_in1, p2_raw1, groups, self._probe_for(groups, 0), execute=p2_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(p2_res1.ok, p2_res1.findings)
        p2_plan1 = milestones.plan_document(p2_in1["block"])
        self._write_doc(p2_root, "docs/plan.milestones.json", json.dumps(p2_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(p2_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(p2_a1), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(p2_plan1))}, at="2026-12-01T11:05:00+08:00")
        p2_raw2_pos = self._write_doc(p2_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{p2_j1.replace('m2_done', 'm2\u2028done', 1)}\n```\n")
        p2_in2_pos = review_checks.document_receipt_inputs(p2_root, "milestones", "docs/MILESTONES.draft.md", p2_raw2_pos, **self._prior_args(p2_res1, author))
        self.assertTrue(p2_in2_pos["ok"], p2_in2_pos["findings"])
        self.assertIn(("req_refs", "REQ-01"), p2_in2_pos["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), p2_in2_pos["delta_current"])
        p2_j2_neg = p2_j1.replace("m2_done", "m2\u2028done", 1).replace('"title": "\\u0041"', '"title": "A"', 1)
        self.assertNotEqual(p2_j2_neg, p2_j1.replace("m2_done", "m2\u2028done", 1))
        p2_raw2_neg = self._write_doc(p2_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{p2_j2_neg}\n```\n")
        p2_in2_neg = review_checks.document_receipt_inputs(p2_root, "milestones", "docs/MILESTONES.draft.md", p2_raw2_neg, **self._prior_args(p2_res1, author))
        self.assertTrue(p2_in2_neg["ok"], p2_in2_neg["findings"])
        self.assertIn(("req_refs", "REQ-01"), p2_in2_neg["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), p2_in2_neg["inherited"])
        # 同时验证既有 ml_res1（含空白行多行引文）仅 rev2 M2.to_state 加 U+2028 仍可合法继承
        ml_raw2_u28 = self._write_doc(ml_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{ml_j1.replace('m2_done', 'm2\u2028done', 1)}\n```\n")
        ml_in2_u28 = review_checks.document_receipt_inputs(ml_root, "milestones", "docs/MILESTONES.draft.md", ml_raw2_u28, **self._prior_args(ml_res1, author))
        self.assertTrue(ml_in2_u28["ok"], ml_in2_u28["findings"])
        self.assertIn(("req_refs", "REQ-01"), ml_in2_u28["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), ml_in2_u28["delta_current"])
        # 5f) S4 改判（approval-s4.md）：引文前等价转义（"\u0041BCprefix" → "ABCprefix"）使 M1 原始字节改变 → changed；缺中间原文 → unverifiable
        pre_j2 = json.dumps({**pfx_b1, "milestones": [{**pfx_b1["milestones"][0], "title": "ABCprefix"}, {**ms1_list[1], "to_state": "m2_pre2"}]}, ensure_ascii=False, separators=(",", ":"))
        pre_j1 = pre_j2.replace('"title":"ABCprefix"', '"title":"\\u0041BCprefix"', 1)
        self.assertNotEqual(pre_j1, pre_j2)
        pre_t1 = review_checks._text_info("milestones", f"# MS\n\n```codist-milestones\n{pre_j1}\n```\n", "docs/MILESTONES.draft.md")
        pre_t2 = review_checks._text_info("milestones", f"# MS\n\n```codist-milestones\n{pre_j2}\n```\n", "docs/MILESTONES.draft.md")
        assert pre_t1 is not None and pre_t2 is not None
        pre_ln = next(i for i, l in enumerate(pre_t1[0], 1) if "BCprefix" in l)
        pre_ev = review_checks._norm_evidence(pfx_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": pre_ln, "end_line": pre_ln, "quote": "prefix"}, "docs/MILESTONES.draft.md", pre_t1, {}, {})
        assert pre_ev is not None and pre_ev["oid"] == ("ms", "M1")
        pre_node1 = {"rev": 1, "block": pfx_b1, "pin_map": {}, "upstream": {}, "tinfo": pre_t1}
        pre_node2 = {**pre_node1, "rev": 2, "tinfo": pre_t2}
        self.assertEqual(doc_delta.hop_objects_status(pre_node1, pre_node2, ("req_refs", "REQ-01"), pre_ev, {"kind": "milestones"}), "changed")
        self.assertEqual(doc_delta.hop_objects_status(pre_node1, {**pre_node2, "tinfo": None}, ("req_refs", "REQ-01"), pre_ev, {"kind": "milestones"}), "unverifiable")
        # 旧 R11 里程碑继承行兼容 + 惰性缓存（R12 P2-2 / R13 P2-2 / R13 P2-3）：乱序重复 req_refs=["REQ-02","REQ-01","REQ-01"]，用固定历史 R11 摘要（非待测函数生成）锁住两条同版旧继承行；回放通过且 legacy_ms=True 仅计算 1 次；新 R12 exec 仍拒旧摘要
        leg_ms_root = self._fresh_root("delta_ms_legacy_item_dig")
        reqs_p3 = [*reqs_p1, {"req_id": "REQ-03", "title": "r3", "statement": "s3", "acceptance": ["AC-03"]}]
        acs_p3 = [*acs_p1, {"ac_id": "AC-03", "verify": "v3"}]
        lm_p1 = self._register_prd(leg_ms_root, 1, reqs_p3, acs_p3)
        lm_a1 = self._register_arch(leg_ms_root, 1, lm_p1, ["REQ-01", "REQ-02", "REQ-03"])
        lm_t2 = self._make_task("T01", lm_p1, ["REQ-03"], ["AC-03"], title="cover m2")
        lm_drw2 = self._write_doc(leg_ms_root, "drawings/DRW-0001.md", self._drawing_md(1, lm_p1, lm_a1, [lm_t2]).replace('"milestone": "M1"', '"milestone": "M2"'))
        self._register_drawing(leg_ms_root, 1, lm_drw2)
        lm_m1 = {**ms1_list[0], "req_refs": ["REQ-02", "REQ-01", "REQ-01"]}
        lm_m2 = {"id": "M2", "title": "second", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_done", "req_refs": ["REQ-03"]}
        lm_raw1 = self._write_doc(leg_ms_root, "docs/MILESTONES.draft.md", self._milestones_md(lm_p1, lm_a1, [], ms_list=[lm_m1, lm_m2]))
        lm_in1 = review_checks.document_receipt_inputs(leg_ms_root, "milestones", "docs/MILESTONES.draft.md", lm_raw1)
        def _lm1_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_t, _ = self._find_line(lines, '"m1_done"')
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_t, "quote": '"m1_done"'} if k in ("REQ-01", "REQ-02") else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        lm_adp1, _, _ = self._doc_adapter(_lm1_ans)
        lm_res1 = doc_review.run_document_review(lm_in1, lm_raw1, groups, self._probe_for(groups, 0), execute=lm_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(lm_res1.ok, lm_res1.findings)
        lm_plan1 = milestones.plan_document(lm_in1["block"])
        self._write_doc(leg_ms_root, "docs/plan.milestones.json", json.dumps(lm_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(leg_ms_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(lm_a1), "milestone_count": 2, "requirement_count": 3, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(lm_plan1))}, at="2026-12-01T11:05:00+08:00")
        lm_raw2 = self._write_doc(leg_ms_root, "docs/MILESTONES.draft.md", self._milestones_md(lm_p1, lm_a1, [], ms_list=[lm_m1, {**lm_m2, "to_state": "m2_leg2"}]))
        lm_in2 = review_checks.document_receipt_inputs(leg_ms_root, "milestones", "docs/MILESTONES.draft.md", lm_raw2, **self._prior_args(lm_res1, author))
        lm_adp2, _, _ = self._doc_adapter(self._clear_items_ans({"milestone": {"delta": {"to_state": "m2_leg2", "drawing_advice": [{"drawing": "DRW-0001", "task": "T01", "action": "keep", "reason": "ok"}]}}}))
        lm_res2 = doc_review.run_document_review(lm_in2, lm_raw2, groups, self._probe_for(groups, 0), execute=lm_adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:10:00+08:00")
        self.assertTrue(lm_res2.ok, lm_res2.findings)
        lm_plan2 = milestones.plan_document(lm_in2["block"])
        self._write_doc(leg_ms_root, "docs/plan.milestones.json", json.dumps(lm_plan2, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(leg_ms_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 2}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(lm_a1), "milestone_count": 2, "requirement_count": 3, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(lm_plan2))}, at="2026-12-01T11:15:00+08:00")
        # 固定历史 R11 摘要（sorted(["REQ-02","REQ-01","REQ-01"]) == ["REQ-01","REQ-01","REQ-02"]），异于新规范摘要与未排序原始摘要
        frozen_r11_ms_dig = "1ea69cda88e0c2d921a024ec9ab0b41af095dbfc6c68d5c3b4ac5549ce847a00"
        self.assertNotEqual(frozen_r11_ms_dig, lm_in1["item_digests"][("req_refs", "REQ-01")])
        # 将 rev2 中 REQ-01 与 REQ-02 两条继承行均改写为固定 R11 历史摘要
        lm_sh_p = lm_res2.receipt["evidence_shards"][0]["path"]
        lm_sh_obj = json.loads(lm_res2.files[lm_sh_p].decode("utf-8"))
        for it in lm_sh_obj["items"]:
            if it["key"] in ("REQ-01", "REQ-02") and it.get("source") == "inherited":
                it["inherited_from"]["item_digest"] = frozen_r11_ms_dig
        lm_sh_raw = canonical.canonical_bytes(lm_sh_obj) + b"\n"
        lm_rec_p = lm_res2.report["input"]["doc_receipt"]["path"]
        lm_rec_obj = json.loads(lm_res2.files[lm_rec_p].decode("utf-8"))
        lm_rec_obj["evidence_shards"][0].update({"sha256": canonical.sha256_hex(lm_sh_raw), "bytes_len": len(lm_sh_raw)})
        lm_rec_raw = canonical.canonical_bytes(lm_rec_obj) + b"\n"
        lm_rep2_newexec = json.loads(json.dumps(lm_res2.report))
        lm_rep2_newexec["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(lm_rec_raw), "bytes_len": len(lm_rec_raw), "shards_sha256": canonical.sha256_hex(canonical.canonical_bytes([canonical.sha256_hex(lm_sh_raw)]))})
        lm_files2_newexec = {**lm_res2.files, lm_sh_p: lm_sh_raw, lm_rec_p: lm_rec_raw}
        # 模拟 R11 旧包：exec 不含 prompt_format（含 facts_sha256 与 prior_source）
        lm_ex_p = lm_rep2_newexec["input"]["doc_receipt"]["exec_path"]
        lm_ex_obj = json.loads(lm_files2_newexec[lm_ex_p].decode("utf-8"))
        lm_ex_obj.pop("prompt_format", None)
        lm_ex_leg_raw = canonical.canonical_bytes(lm_ex_obj) + b"\n"
        lm_rep2_leg = json.loads(json.dumps(lm_rep2_newexec))
        lm_rep2_leg["input"]["doc_receipt"].update({"exec_sha256": canonical.sha256_hex(lm_ex_leg_raw), "exec_bytes_len": len(lm_ex_leg_raw)})
        lm_files2_leg = {**lm_files2_newexec, lm_ex_p: lm_ex_leg_raw}
        lm_raw3 = self._write_doc(leg_ms_root, "docs/MILESTONES.draft.md", self._milestones_md(lm_p1, lm_a1, [], ms_list=[lm_m1, {**lm_m2, "to_state": "m2_leg3"}]))
        lm_in3_leg = review_checks.document_receipt_inputs(leg_ms_root, "milestones", "docs/MILESTONES.draft.md", lm_raw3, prior_report=lm_rep2_leg, prior_artifact_raw=lm_raw2, prior_file_reader=lm_files2_leg.__getitem__, prior_trusted_exec_sha256=canonical.sha256_hex(lm_ex_leg_raw), prior_author_channel=author, prior_chain={1: self._chain_entry(lm_res1, author)})
        self.assertFalse(lm_in3_leg["ok"], "@1 旧里程碑包缺 prompt_format 必须拒绝")
        self.assertEqual(lm_in3_leg["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(lm_in3_leg["inherited"], {})
        lm_in3_new = review_checks.document_receipt_inputs(leg_ms_root, "milestones", "docs/MILESTONES.draft.md", lm_raw3, prior_report=lm_rep2_newexec, prior_artifact_raw=lm_raw2, prior_file_reader=lm_files2_newexec.__getitem__, prior_trusted_exec_sha256=lm_rep2_newexec["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(lm_res1, author)})
        self.assertFalse(lm_in3_new["ok"])
        self.assertEqual(lm_in3_new["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(lm_in3_new["inherited"], {})

        # 4 代里程碑：确认 rev2、rev3（覆盖同一 plan.milestones.json），rev4 引用 rev1 并提供 rev2/rev3 证据包 → M1(REQ-01) 仍可合法继承（P2-2）
        # R51 P1-1 fail-closed 下，delta 含 inherited 项需宿主已验 doc_receipt_check 才放行（T03 接 CLI 透传；裸 confirm 应拒绝）
        orig_gates = review_checks.gates
        for rel_p, blob in ms2_res.files.items():
            dst = root / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(blob)
        self._write_doc(root, "reviews/MILESTONES.rev2.review.json", ms2_res.report_bytes.decode("utf-8"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(milestones.main(["confirm", "docs/MILESTONES.draft.md", "--root", str(root), "--now", at]), 0)
        with (patch.object(review_checks, "gates", lambda *a, **kw: orig_gates(*a, doc_receipt_check=ms2_ver, **kw))):
            self.assertEqual(milestones.main(["confirm", "docs/MILESTONES.draft.md", "--root", str(root), "--now", at]), 0)
        ms3_list = [ms1_list[0], {**ms1_list[1], "to_state": "m2_done_v3"}]
        raw_ms3 = self._write_doc(root, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin, arch_pin, [], ms_list=ms3_list))
        in_ms3 = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms3, **self._prior_args(ms2_res, author), prior_chain={1: self._chain_entry(ms1_res, author)})
        self.assertTrue(in_ms3["ok"], in_ms3["findings"])
        adp3, _, _ = self._doc_adapter(self._clear_items_ans({"milestone": {"delta": {"to_state": "m2_done_v3", "drawing_advice": [{"drawing": "DRW-0001", "task": "T01", "action": "keep", "reason": "M2 v3"}]}}}))
        ms3_res = doc_review.run_document_review(in_ms3, raw_ms3, groups, self._probe_for(groups, 0), execute=adp3.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(ms3_res.ok, ms3_res.findings)
        ms3_ver = review_checks.verify_document_receipt(ms3_res.report, in_ms3["artifact"], in_ms3["scope"], file_reader=ms3_res.files.__getitem__, raw=raw_ms3, root=root, trusted_exec_sha256=ms3_res.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author, expected_inherited=in_ms3["inherited"], expected_missing=in_ms3["delta_missing"])
        self.assertTrue(ms3_ver["ok"], ms3_ver["findings"])
        for rel_p, blob in ms3_res.files.items():
            dst = root / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(blob)
        self._write_doc(root, "reviews/MILESTONES.rev3.review.json", ms3_res.report_bytes.decode("utf-8"))
        with (patch.object(review_checks, "gates", lambda *a, **kw: orig_gates(*a, doc_receipt_check=ms3_ver, **kw))):
            self.assertEqual(milestones.main(["confirm", "docs/MILESTONES.draft.md", "--root", str(root), "--now", at]), 0)
        ms4_list = [ms1_list[0], {**ms1_list[1], "to_state": "m2_done_v4"}]
        raw_ms4 = self._write_doc(root, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin, arch_pin, [], ms_list=ms4_list))
        in_ms4 = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms4, **self._prior_args(ms1_res, author), prior_chain={2: self._chain_entry(ms2_res, author), 3: self._chain_entry(ms3_res, author)})
        self.assertTrue(in_ms4["ok"], in_ms4["findings"])
        self.assertIn(("req_refs", "REQ-01"), in_ms4["inherited"])

        # 四代中间节点 prior_chain[2] 省略作者通道 → 上送 E_REVIEW_RECORD_STALE + /input/prior/trusted_host，REQ-01 标 prior_evidence_stale（R7 P2-3）
        bad_c2 = {k: v for k, v in self._chain_entry(ms2_res, author).items() if k != "author_channel"}
        in_ms4_noauth = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms4, **self._prior_args(ms1_res, author), prior_chain={2: bad_c2, 3: self._chain_entry(ms3_res, author)})
        self.assertFalse(in_ms4_noauth["ok"])
        self.assertEqual(in_ms4_noauth["code"], "E_REVIEW_RECORD_STALE")
        self.assertTrue(any(f["path"] == "/input/prior/trusted_host" for f in in_ms4_noauth["findings"]), in_ms4_noauth["findings"])
        self.assertEqual(in_ms4_noauth["inherited"], {})
        self.assertEqual(in_ms4_noauth["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")

        # 删旧原文快照（不传与显式传 prior_artifact_raw 双对照，R27/R30 P2-1）→ 读不到不报 stale，REQ-01 逐项落 prior_evidence_unverifiable 且不派发；篡改快照字节 → 拒 E_REVIEW_RECORD_STALE 且零派发
        no_snap_files = {k: v for k, v in ms1_res.files.items() if k != ms1_res.receipt["snapshot"]["path"]}
        bad_snap_files = {**ms1_res.files, ms1_res.receipt["snapshot"]["path"]: raw_ms1 + b" "}
        for raw_arg in (None, raw_ms1):
            in_nosnap = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms4, **self._prior_args(ms1_res, author, raw=raw_arg, files=no_snap_files))
            self.assertTrue(in_nosnap["ok"], in_nosnap["findings"])
            self.assertEqual(in_nosnap["inherited"], {})
            self.assertEqual(in_nosnap["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
            self.assertNotIn(("req_refs", "REQ-01"), in_nosnap["delta_current"])
            self.assertIn(("req_refs", "REQ-02"), in_nosnap["delta_current"])
            ns_res, ns_disp, ver_ns = self._run_and_verify_delta(root, in_nosnap, raw_ms4, ms_delta_rub, author)
            self.assertFalse(ns_res.ok)
            self.assertEqual(ns_res.code, "E_FIELD_MISSING")
            self.assertNotIn("REQ-01", ns_disp)
            self.assertIn("REQ-02", ns_disp)
            ns_by_key = {it["key"]: it for sh in ns_res.shards for it in sh["items"]}
            self.assertEqual(ns_by_key["REQ-01"]["status"], "missing")
            self.assertEqual(ns_by_key["REQ-01"]["reason"], "prior_evidence_unverifiable")
            self.assertNotIn("REQ-01", ns_res.report["coverage"]["req_refs"])
            self.assertFalse(ver_ns["ok"])
            self.assertEqual(ver_ns["code"], "E_FIELD_MISSING")
            self.assertNotIn("REQ-01", ver_ns["coverage"]["req_refs"])
            in_badsnap = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", raw_ms4, **self._prior_args(ms1_res, author, raw=raw_arg, files=bad_snap_files))
            self.assertFalse(in_badsnap["ok"])
            self.assertEqual(in_badsnap["code"], "E_REVIEW_RECORD_STALE")
            self.assertEqual(in_badsnap["inherited"], {})
            self.assertEqual(in_badsnap["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
            bs_res, bs_disp, ver_bs = self._run_and_verify_delta(root, in_badsnap, raw_ms4, ms_delta_rub, author)
            self.assertFalse(bs_res.ok)
            self.assertEqual(bs_res.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual(bs_disp, [])
            self.assertNotIn("REQ-01", bs_res.report["coverage"]["req_refs"])
            self.assertFalse(ver_bs["ok"])
            self.assertEqual(ver_bs["code"], "E_REVIEW_RECORD_STALE")

        # 只改确认事件 plan_digest 或同一 PLAN/rev1 有两条相同 plan_digest 的重复确认事件 → 均拒 E_REVIEW_RECORD_STALE（P2-1）
        bad_root = self._fresh_root("delta_ms_bad_dig")
        self._register_prd(bad_root, 1, reqs1, acs1)
        self._register_arch(bad_root, 1, prd_pin, ["REQ-01", "REQ-02"])
        self._write_doc(bad_root, "docs/plan.milestones.json", plan_json_raw.decode("utf-8"))
        fixture_append(Ledger(bad_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": "0" * 64}, at="2026-12-01T11:05:00+08:00")
        in_bad_dig = review_checks.document_receipt_inputs(bad_root, "milestones", "docs/MILESTONES.draft.md", raw_ms2, **self._prior_args(ms1_res, author, raw=raw_ms1))
        self.assertFalse(in_bad_dig["ok"])
        self.assertEqual(in_bad_dig["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_bad_dig["inherited"], {})

        dup_root = self._fresh_root("delta_ms_dup_ev")
        self._register_prd(dup_root, 1, reqs1, acs1)
        self._register_arch(dup_root, 1, prd_pin, ["REQ-01", "REQ-02"])
        self._write_doc(dup_root, "docs/plan.milestones.json", plan_json_raw.decode("utf-8"))
        ok_dig = canonical.sha256_hex(canonical.canonical_bytes(milestones.plan_document(in_ms1["block"])))
        for ts in ("2026-12-01T11:05:00+08:00", "2026-12-01T11:06:00+08:00"):
            fixture_append(Ledger(dup_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": ok_dig}, at=ts)
        in_dup = review_checks.document_receipt_inputs(dup_root, "milestones", "docs/MILESTONES.draft.md", raw_ms2, **self._prior_args(ms1_res, author, raw=raw_ms1))
        self.assertFalse(in_dup["ok"])
        self.assertEqual(in_dup["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_dup["inherited"], {})

        # 无包中间版 rev2 存在两条同 plan_digest 重复确认 → rev3 跨 rev2 引用 rev1 不得继承且报 E_REVIEW_RECORD_STALE（R7 P2-1）
        mid_dup_root = self._fresh_root("delta_ms_mid_dup")
        self._register_prd(mid_dup_root, 1, reqs1, acs1)
        self._register_arch(mid_dup_root, 1, prd_pin, ["REQ-01", "REQ-02"])
        fixture_append(Ledger(mid_dup_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": ok_dig}, at="2026-12-01T11:05:00+08:00")
        plan2_doc = milestones.plan_document(in_ms2["block"])
        self._write_doc(mid_dup_root, "docs/plan.milestones.json", json.dumps(plan2_doc, ensure_ascii=False, indent=2) + "\n")
        ok_dig2 = canonical.sha256_hex(canonical.canonical_bytes(plan2_doc))
        for ts in ("2026-12-01T11:15:00+08:00", "2026-12-01T11:16:00+08:00"):
            fixture_append(Ledger(mid_dup_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 2}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": ok_dig2}, at=ts)
        in_mid_dup = review_checks.document_receipt_inputs(mid_dup_root, "milestones", "docs/MILESTONES.draft.md", raw_ms3, **self._prior_args(ms1_res, author, raw=raw_ms1))
        self.assertFalse(in_mid_dup["ok"])
        self.assertEqual(in_mid_dup["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_mid_dup["inherited"], {})
        self.assertEqual(in_mid_dup["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")

        # 四代里程碑磁盘已是 rev3、中间 rev2 无包且账本有两条重复确认 → 仍直接检出 E_REVIEW_RECORD_STALE，不吞成 prior_evidence_unverifiable（R8 P2-5）
        plan3_doc = milestones.plan_document(in_ms3["block"])
        self._write_doc(mid_dup_root, "docs/plan.milestones.json", json.dumps(plan3_doc, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(mid_dup_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 3}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan3_doc))}, at="2026-12-01T11:25:00+08:00")
        in_mid_dup4 = review_checks.document_receipt_inputs(mid_dup_root, "milestones", "docs/MILESTONES.draft.md", raw_ms4, **self._prior_args(ms1_res, author, raw=raw_ms1), prior_chain={3: self._chain_entry(ms3_res, author)})
        self.assertFalse(in_mid_dup4["ok"])
        self.assertEqual(in_mid_dup4["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_mid_dup4["inherited"], {})
        self.assertEqual(in_mid_dup4["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        # 五代里程碑：磁盘已为 rev4，无包 rev2 唯一确认但正文已被覆盖，无包 rev3 有两条确认 → rev2 不可核不得遮住 rev3 冲突，必须报 E_REVIEW_RECORD_STALE（R9 P2-4）
        dup5_root = self._fresh_root("delta_ms_mid_dup5")
        self._register_prd(dup5_root, 1, reqs1, acs1)
        self._register_arch(dup5_root, 1, prd_pin, ["REQ-01", "REQ-02"])
        fixture_append(Ledger(dup5_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": ok_dig}, at="2026-12-01T11:05:00+08:00")
        fixture_append(Ledger(dup5_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 2}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": ok_dig2}, at="2026-12-01T11:10:00+08:00")
        ok_dig3 = canonical.sha256_hex(canonical.canonical_bytes(plan3_doc))
        for ts in ("2026-12-01T11:15:00+08:00", "2026-12-01T11:16:00+08:00"):
            fixture_append(Ledger(dup5_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 3}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": ok_dig3}, at=ts)
        plan4_doc = milestones.plan_document(in_ms4["block"])
        self._write_doc(dup5_root, "docs/plan.milestones.json", json.dumps(plan4_doc, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(dup5_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 4}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan4_doc))}, at="2026-12-01T11:25:00+08:00")
        ms5_list = [ms1_list[0], {**ms1_list[1], "to_state": "m2_done_v5"}]
        raw_ms5 = self._write_doc(dup5_root, "docs/MILESTONES.draft.md", self._milestones_md(prd_pin, arch_pin, [], ms_list=ms5_list))
        in_dup5 = review_checks.document_receipt_inputs(dup5_root, "milestones", "docs/MILESTONES.draft.md", raw_ms5, **self._prior_args(ms1_res, author, raw=raw_ms1))
        self.assertFalse(in_dup5["ok"])
        self.assertEqual(in_dup5["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_dup5["inherited"], {})
        self.assertEqual(in_dup5["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        self._assert_r21_evidence_regressions()

    def _assert_r21_evidence_regressions(self) -> None:
        """R21 端到端双向回归：覆盖 R20 全部 4 P1 + 3 P2 及转义/U+2029/非 BMP 保留边界。"""
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs_p1 = [
            {"req_id": "REQ-01", "title": "r1", "statement": "s1", "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "title": "r2", "statement": "s2", "acceptance": ["AC-02"]},
        ]
        acs_p1 = [{"ac_id": "AC-01", "verify": "v1"}, {"ac_id": "AC-02", "verify": "v2"}]
        ms_base = [
            {"id": "M1", "title": "alpha", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "beta", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_done", "req_refs": ["REQ-02"]},
        ]
        def _confirm_ms(root: Path, block: dict, arch_pin: dict, rev: int, at: str) -> None:
            plan_doc = milestones.plan_document(block)
            self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan_doc, ensure_ascii=False, indent=2) + "\n")
            fixture_append(Ledger(root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": rev}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": len(block["milestones"]), "requirement_count": sum(len(m["req_refs"]) for m in block["milestones"]), "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan_doc))}, at=at)
        def _cite_ms_token(tok: str, *, line_pred: Any = None):
            def _ans(pt: str) -> dict:
                path, sha, keys, lines = self._parse_prompt_meta(pt)
                ln_hit = next(ln for ln, txt in sorted(lines.items()) if tok in txt and (line_pred is None or line_pred(ln, txt)))
                items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_hit, "quote": tok} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
                return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
            return _ans

        # ---- R20 P1-1：原散文引文移入索引失败机器块（+ 合法机器块 + 原处未动 + 混合命中 prose 绑定）----
        pr_root = self._fresh_root("r21_p1_1_prose_into_block")
        pr_p1 = self._register_prd(pr_root, 1, reqs_p1, acs_p1)
        pr_a1 = self._register_arch(pr_root, 1, pr_p1, ["REQ-01", "REQ-02"])
        pr_blk1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(pr_p1), "arch": self._pin_ref(pr_a1), "milestones": ms_base}
        pr_j1 = json.dumps(pr_blk1, ensure_ascii=False, indent=2)
        pr_raw1 = self._write_doc(pr_root, "docs/MILESTONES.draft.md", f"# MS\n\n{pr_j1}\n\n```codist-milestones\n{pr_j1}\n```\n")
        pr_in1 = review_checks.document_receipt_inputs(pr_root, "milestones", "docs/MILESTONES.draft.md", pr_raw1)
        pr_t1 = review_checks._text_info("milestones", pr_raw1.decode("utf-8"), "docs/MILESTONES.draft.md")
        assert pr_t1 is not None and pr_t1[1] is not None
        pr_fence_start = pr_t1[1][0]
        # rev1 故意引用围栏外散文 JSON 示例里的 "alpha"
        pr_adp1, _, _ = self._doc_adapter(_cite_ms_token("alpha", line_pred=lambda ln, _txt: ln < pr_fence_start))
        pr_res1 = doc_review.run_document_review(pr_in1, pr_raw1, groups, self._probe_for(groups, 0), execute=pr_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(pr_res1.ok, pr_res1.findings)
        _confirm_ms(pr_root, pr_in1["block"], pr_a1, 1, "2026-12-01T11:05:00+08:00")
        # 反例 1a/1b/1c（S4 改判）：散文区未定义，来源引文落入围栏外散文或跨散文与机器块时，一律归 delta_missing[prior_evidence_unverifiable]
        pr_j2_dup = pr_j1.replace('      "id": "M2",\n', '      "id": "M2",\n      "id": "M2",\n', 1)
        pr_raw2_dup = self._write_doc(pr_root, "docs/MILESTONES.draft.md", f"# MS\n```codist-milestones\n{pr_j2_dup}\n```\n")
        pr_in2_dup = review_checks.document_receipt_inputs(pr_root, "milestones", "docs/MILESTONES.draft.md", pr_raw2_dup, **self._prior_args(pr_res1, author))
        self.assertTrue(pr_in2_dup["ok"], pr_in2_dup["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), pr_in2_dup["inherited"])
        self.assertEqual(pr_in2_dup["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        pr_raw2_ok = self._write_doc(pr_root, "docs/MILESTONES.draft.md", f"# MS\n```codist-milestones\n{pr_j1}\n```\n")
        pr_in2_ok = review_checks.document_receipt_inputs(pr_root, "milestones", "docs/MILESTONES.draft.md", pr_raw2_ok, **self._prior_args(pr_res1, author))
        self.assertNotIn(("req_refs", "REQ-01"), pr_in2_ok["inherited"])
        self.assertEqual(pr_in2_ok["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        pr_raw2_keep = self._write_doc(pr_root, "docs/MILESTONES.draft.md", f"# MS\n\n{pr_j1}\n\n```codist-milestones\n{pr_j1.replace('m2_done', 'm2_v2', 1)}\n```\n")
        pr_in2_keep = review_checks.document_receipt_inputs(pr_root, "milestones", "docs/MILESTONES.draft.md", pr_raw2_keep, **self._prior_args(pr_res1, author))
        self.assertTrue(pr_in2_keep["ok"], pr_in2_keep["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), pr_in2_keep["inherited"])
        self.assertEqual(pr_in2_keep["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        mix_ln_p = next(i for i, l in enumerate(pr_t1[0], 1) if "alpha" in l and i < pr_fence_start)
        mix_ln_m = next(i for i, l in enumerate(pr_t1[0], 1) if "alpha" in l and i > pr_fence_start)
        # 跨散文与机器块的混合命中不能全归同一业务对象 → 归属返回 None → prior_evidence_unverifiable
        self.assertIsNone(review_checks._norm_evidence(pr_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": mix_ln_p, "end_line": mix_ln_m, "quote": "alpha"}, "docs/MILESTONES.draft.md", pr_t1, {}, {}))
        def _mix_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": mix_ln_p, "end_line": mix_ln_m, "quote": "alpha"} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        pr_adp1_mix, _, _ = self._doc_adapter(_mix_ans)
        pr_res1_mix = doc_review.run_document_review(pr_in1, pr_raw1, groups, self._probe_for(groups, 0), execute=pr_adp1_mix.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:02:00+08:00")
        self.assertTrue(pr_res1_mix.ok, pr_res1_mix.findings)
        for pr_r2 in (pr_raw2_dup, pr_raw2_ok, pr_raw2_keep):
            pr_in2_mix = review_checks.document_receipt_inputs(pr_root, "milestones", "docs/MILESTONES.draft.md", pr_r2, **self._prior_args(pr_res1_mix, author))
            self.assertNotIn(("req_refs", "REQ-01"), pr_in2_mix["inherited"])
            self.assertEqual(pr_in2_mix["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")

        # ---- R20 P1-2：上游摘录第 160 字符处截断引文不得绑定到未展示的行末逗号（正反两向真实入口：drawing → prd 切片等价升版）----
        tr_root = self._fresh_root("r21_p1_2_upstream_trunc160")
        tr_sample_reqs, tr_sample_acs = self._sample_reqs_acs()
        tr_stmt_line_prefix = '        "statement": "'
        tr_stmt_lead = "REQ-01 "
        tr_pad_len = 160 - len(tr_stmt_line_prefix) - len(tr_stmt_lead) - 1  # 第 160 字符（index 159）放 ","
        tr_stmt1 = tr_stmt_lead + ("x" * tr_pad_len) + ", rest"
        tr_req1 = {"req_id": "REQ-01", "statement": tr_stmt1, "title": "REQ-01 title", **{k: v for k, v in tr_sample_reqs[0].items() if k not in ("req_id", "statement", "title")}}
        tr_req2 = dict(tr_sample_reqs[1])
        tr_p1 = self._register_prd(tr_root, 1, [tr_req1, tr_req2], tr_sample_acs)
        tr_prd1_lines = (tr_root / "prd" / "PRD-0001.rev1.json").read_bytes().decode("utf-8").splitlines()
        tr_stmt_ln = next(i for i, l in enumerate(tr_prd1_lines, 1) if '"statement": "' in l and ", rest" in l)
        self.assertEqual(tr_prd1_lines[tr_stmt_ln - 1][159], ",")
        self.assertEqual(tr_prd1_lines[tr_stmt_ln - 1][-1], ",")
        self.assertGreater(len(tr_prd1_lines[tr_stmt_ln - 1]), 160)
        self.assertIn('"title":', tr_prd1_lines[tr_stmt_ln])
        tr_a1 = self._register_arch(tr_root, 1, tr_p1, ["REQ-01", "REQ-02"])
        tr_t1 = self._make_task("T01", tr_p1, ["REQ-01"], ["AC-01"], title="t1")
        tr_t2 = self._make_task("T02", tr_p1, ["REQ-02"], ["AC-02"], title="t2")
        tr_raw1 = self._write_doc(tr_root, "drawings/DRW-0001.md", self._drawing_md(1, tr_p1, tr_a1, [tr_t1, tr_t2]))
        tr_in1 = review_checks.document_receipt_inputs(tr_root, "drawing", "drawings/DRW-0001.md", tr_raw1)
        tr_up_rows = dict(tr_in1["upstream_excerpts"]["prd/PRD-0001.rev1.json"])
        self.assertIn(tr_stmt_ln, tr_up_rows)
        self.assertIn(tr_stmt_ln + 1, tr_up_rows)
        tr_quote = ',\n        "title":'
        self.assertIn(tr_quote, tr_up_rows[tr_stmt_ln] + "\n" + tr_up_rows[tr_stmt_ln + 1])
        def _tr_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": "prd/PRD-0001.rev1.json", "line": tr_stmt_ln, "end_line": tr_stmt_ln + 1, "quote": tr_quote} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        tr_adp1, _, _ = self._doc_adapter(_tr_ans)
        tr_res1 = doc_review.run_document_review(tr_in1, tr_raw1, groups, self._probe_for(groups, 0), execute=tr_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(tr_res1.ok, tr_res1.findings)
        self._register_drawing(tr_root, 1, tr_raw1)
        # PRD rev2：仅把第 160 字符的 "," 改写为等价转义 "\u002c"（解码值完全相同，drawing→prd 切片等价，但目标摘录不再含该跨行引文）
        tr_p2 = self._register_prd(tr_root, 2, [tr_req1, tr_req2], tr_sample_acs)
        tr_prd2_path = tr_root / "prd" / "PRD-0001.rev2.json"
        tr_prd2_path.write_bytes(tr_prd2_path.read_bytes().decode("utf-8").replace(", rest", "\\u002c rest", 1).encode("utf-8"))
        tr_t1_v2 = self._make_task("T01", tr_p2, ["REQ-01"], ["AC-01"], title="t1")
        tr_t2_v2 = self._make_task("T02", tr_p2, ["REQ-02"], ["AC-02"], title="t2_v2")
        tr_raw2 = self._write_doc(tr_root, "drawings/DRW-0001.md", self._drawing_md(2, tr_p2, tr_a1, [tr_t1_v2, tr_t2_v2]))
        tr_in2 = review_checks.document_receipt_inputs(tr_root, "drawing", "drawings/DRW-0001.md", tr_raw2, **self._prior_args(tr_res1, author))
        self.assertTrue(tr_in2["ok"], tr_in2["findings"])
        self.assertNotIn(("tasks", "T01"), tr_in2["inherited"])
        self.assertEqual(tr_in2["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        # 正例（未截断上游行 <= 160 字符）：同样跨行引文 ',\n        "title":' 在未截断时随切片等价 PRD 升版正常继承
        tr_ok_root = self._fresh_root("r21_p1_2_upstream_untrunc")
        tr_ok_req1 = {"req_id": "REQ-01", "statement": "short REQ-01 body", "title": "REQ-01 title", **{k: v for k, v in tr_sample_reqs[0].items() if k not in ("req_id", "statement", "title")}}
        tr_ok_p1 = self._register_prd(tr_ok_root, 1, [tr_ok_req1, tr_req2], tr_sample_acs)
        tr_ok_lines = (tr_ok_root / "prd" / "PRD-0001.rev1.json").read_bytes().decode("utf-8").splitlines()
        tr_ok_ln = next(i for i, l in enumerate(tr_ok_lines, 1) if "short REQ-01 body" in l)
        self.assertLessEqual(len(tr_ok_lines[tr_ok_ln - 1]), 160)
        tr_ok_a1 = self._register_arch(tr_ok_root, 1, tr_ok_p1, ["REQ-01", "REQ-02"])
        tr_ok_t1 = self._make_task("T01", tr_ok_p1, ["REQ-01"], ["AC-01"], title="t1")
        tr_ok_t2 = self._make_task("T02", tr_ok_p1, ["REQ-02"], ["AC-02"], title="t2")
        tr_ok_raw1 = self._write_doc(tr_ok_root, "drawings/DRW-0001.md", self._drawing_md(1, tr_ok_p1, tr_ok_a1, [tr_ok_t1, tr_ok_t2]))
        tr_ok_in1 = review_checks.document_receipt_inputs(tr_ok_root, "drawing", "drawings/DRW-0001.md", tr_ok_raw1)
        def _tr_ok_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": "prd/PRD-0001.rev1.json", "line": tr_ok_ln, "end_line": tr_ok_ln + 1, "quote": tr_quote} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        tr_ok_adp1, _, _ = self._doc_adapter(_tr_ok_ans)
        tr_ok_res1 = doc_review.run_document_review(tr_ok_in1, tr_ok_raw1, groups, self._probe_for(groups, 0), execute=tr_ok_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(tr_ok_res1.ok, tr_ok_res1.findings)
        self._register_drawing(tr_ok_root, 1, tr_ok_raw1)
        tr_ok_p2 = self._register_prd(tr_ok_root, 2, [tr_ok_req1, tr_req2], tr_sample_acs)
        tr_ok_raw2 = self._write_doc(tr_ok_root, "drawings/DRW-0001.md", self._drawing_md(2, tr_ok_p2, tr_ok_a1, [self._make_task("T01", tr_ok_p2, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", tr_ok_p2, ["REQ-02"], ["AC-02"], title="t2_v2")]))
        tr_ok_in2 = review_checks.document_receipt_inputs(tr_ok_root, "drawing", "drawings/DRW-0001.md", tr_ok_raw2, **self._prior_args(tr_ok_res1, author))
        self.assertTrue(tr_ok_in2["ok"], tr_ok_in2["findings"])
        self.assertIn(("tasks", "T01"), tr_ok_in2["inherited"])

        # ---- R20 P1-3：历史正文读取保留原始换行（CRLF 与裸 CR 三代图纸 obj_slice 双向 + 上游 _reg_material）----
        for eol_name, eol in (("crlf", "\r\n"), ("cr", "\r")):
            # 反例：LF → CRLF/CR → LF，三代图纸同一任务内双行 obj_slice 引文 → 中间版换行已变，不得继承（mid_changed）
            nl_neg = self._fresh_root(f"r21_p1_3_lf_{eol_name}_lf")
            nl_p1 = self._register_prd(nl_neg, 1, reqs_p1, acs_p1)
            nl_a1 = self._register_arch(nl_neg, 1, nl_p1, ["REQ-01", "REQ-02"])
            t1 = self._make_task("T01", nl_p1, ["REQ-01"], ["AC-01"], title="stable_t1")
            t2_1 = self._make_task("T02", nl_p1, ["REQ-02"], ["AC-02"], title="t2_v1")
            t2_2 = self._make_task("T02", nl_p1, ["REQ-02"], ["AC-02"], title="t2_v2")
            t2_3 = self._make_task("T02", nl_p1, ["REQ-02"], ["AC-02"], title="t2_v3")
            d1_lf = self._drawing_md(1, nl_p1, nl_a1, [t1, t2_1])
            d2_eol = self._drawing_md(2, nl_p1, nl_a1, [t1, t2_2]).replace("\n", eol)
            d3_lf = self._drawing_md(3, nl_p1, nl_a1, [t1, t2_3])
            raw_d1 = self._write_doc(nl_neg, "drawings/DRW-0001.md", d1_lf)
            in_d1 = review_checks.document_receipt_inputs(nl_neg, "drawing", "drawings/DRW-0001.md", raw_d1)
            def _drw_twoline_ans(pt: str) -> dict:
                path, sha, keys, lines = self._parse_prompt_meta(pt)
                ln_t1 = next(ln for ln, txt in sorted(lines.items()) if '"task_id": "T01"' in txt)
                two_q = lines[ln_t1] + "\n" + lines[ln_t1 + 1]
                items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_t1, "end_line": ln_t1 + 1, "quote": two_q} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
                return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
            adp_d1, _, _ = self._doc_adapter(_drw_twoline_ans)
            res_d1 = doc_review.run_document_review(in_d1, raw_d1, groups, self._probe_for(groups, 0), execute=adp_d1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
            self.assertTrue(res_d1.ok, res_d1.findings)
            self._register_drawing(nl_neg, 1, raw_d1)
            raw_d2_neg = self._write_doc(nl_neg, "drawings/DRW-0001.md", d2_eol)
            in_d2_neg = review_checks.document_receipt_inputs(nl_neg, "drawing", "drawings/DRW-0001.md", raw_d2_neg, **self._prior_args(res_d1, author))
            adp_d2_neg, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
            res_d2_neg = doc_review.run_document_review(in_d2_neg, raw_d2_neg, groups, self._probe_for(groups, 0), execute=adp_d2_neg.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:05:00+08:00")
            self.assertTrue(res_d2_neg.ok, res_d2_neg.findings)
            self._register_drawing(nl_neg, 2, raw_d2_neg)
            raw_d3 = self._write_doc(nl_neg, "drawings/DRW-0001.md", d3_lf)
            # 无 rev2 受信原文 SHA（不传 prior_chain[2]）→ 归档不索引未绑定原文，T01 落 prior_evidence_unverifiable；补 prior_chain[2] 后确证中间跳换行变化 → prior_chain_changed_intermediate
            in_d3_neg = review_checks.document_receipt_inputs(nl_neg, "drawing", "drawings/DRW-0001.md", raw_d3, **self._prior_args(res_d1, author))
            self.assertTrue(in_d3_neg["ok"], in_d3_neg["findings"])
            self.assertNotIn(("tasks", "T01"), in_d3_neg["inherited"])
            self.assertEqual(in_d3_neg["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
            in_d3_neg_ch = review_checks.document_receipt_inputs(nl_neg, "drawing", "drawings/DRW-0001.md", raw_d3, **self._prior_args(res_d1, author), prior_chain={2: self._chain_entry(res_d2_neg, author)})
            self.assertTrue(in_d3_neg_ch["ok"], in_d3_neg_ch["findings"])
            self.assertNotIn(("tasks", "T01"), in_d3_neg_ch["inherited"])
            self.assertEqual(in_d3_neg_ch["delta_missing"][("tasks", "T01")], "prior_chain_changed_intermediate")
            # 正例：三代全 CRLF/CR → 补齐 rev2 受信节点后合法继承；无 rev2 受信原文 SHA 对照必落 prior_evidence_unverifiable（R30 P1-3）
            nl_pos = self._fresh_root(f"r21_p1_3_all_{eol_name}")
            nlp_p1 = self._register_prd(nl_pos, 1, reqs_p1, acs_p1)
            nlp_a1 = self._register_arch(nl_pos, 1, nlp_p1, ["REQ-01", "REQ-02"])
            raw_p1 = self._write_doc(nl_pos, "drawings/DRW-0001.md", d1_lf.replace("\n", eol))
            in_p1 = review_checks.document_receipt_inputs(nl_pos, "drawing", "drawings/DRW-0001.md", raw_p1)
            adp_p1, _, _ = self._doc_adapter(_drw_twoline_ans)
            res_p1 = doc_review.run_document_review(in_p1, raw_p1, groups, self._probe_for(groups, 0), execute=adp_p1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
            self.assertTrue(res_p1.ok, res_p1.findings)
            self._register_drawing(nl_pos, 1, raw_p1)
            raw_p2 = self._write_doc(nl_pos, "drawings/DRW-0001.md", d2_eol)
            in_p2 = review_checks.document_receipt_inputs(nl_pos, "drawing", "drawings/DRW-0001.md", raw_p2, **self._prior_args(res_p1, author))
            self.assertTrue(in_p2["ok"], in_p2["findings"])
            adp_p2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
            res_p2 = doc_review.run_document_review(in_p2, raw_p2, groups, self._probe_for(groups, 0), execute=adp_p2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:05:00+08:00")
            self.assertTrue(res_p2.ok, res_p2.findings)
            self._register_drawing(nl_pos, 2, raw_p2)
            raw_p3 = self._write_doc(nl_pos, "drawings/DRW-0001.md", d3_lf.replace("\n", eol))
            in_p3_nowin = review_checks.document_receipt_inputs(nl_pos, "drawing", "drawings/DRW-0001.md", raw_p3, **self._prior_args(res_p1, author))
            self.assertTrue(in_p3_nowin["ok"], in_p3_nowin["findings"])
            self.assertNotIn(("tasks", "T01"), in_p3_nowin["inherited"])
            self.assertEqual(in_p3_nowin["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
            in_p3_pos = review_checks.document_receipt_inputs(nl_pos, "drawing", "drawings/DRW-0001.md", raw_p3, **self._prior_args(res_p1, author), prior_chain={2: self._chain_entry(res_p2, author)})
            self.assertTrue(in_p3_pos["ok"], in_p3_pos["findings"])
            self.assertIn(("tasks", "T01"), in_p3_pos["inherited"])
        # 上游 load_snapshot 同样保留 CRLF 原始字节，不经 read_text 折叠
        up_eol_root = self._fresh_root("r21_p1_3_up_crlf")
        up_p1 = self._register_prd(up_eol_root, 1, reqs_p1, acs_p1)
        up_prd_p = up_eol_root / "prd" / "PRD-0001.rev1.json"
        up_prd_p.write_bytes(up_prd_p.read_bytes().replace(b"\n", b"\r\n"))
        up_loaded, up_f = review_checks.load_snapshot(up_eol_root, up_p1, {"role": "registered", "pin_hash": up_p1["hash"]})
        self.assertFalse(up_f)
        assert up_loaded is not None and up_loaded.tinfo is not None
        self.assertIn("\r\n", up_loaded.tinfo[3])

        # ---- R20 P2-1：紧凑 JSON 同一物理行跨分片时只枚举展示范围内候选；同片多命中仍要求全部保留 ----
        sh_root = self._fresh_root("r21_p2_1_same_line_shards")
        sh_p1 = self._register_prd(sh_root, 1, reqs_p1, acs_p1)
        sh_a1 = self._register_arch(sh_root, 1, sh_p1, ["REQ-01", "REQ-02"])
        sh_ms1 = [
            {"id": "M1", "req_refs": ["REQ-01"], "title": "QMARK", "after": [], "from_state": "init", "to_state": "m1_" + ("a" * 180)},
            {"id": "M2", "title": "QMARK", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_" + ("b" * 120), "req_refs": ["REQ-02"]},
        ]
        sh_blk1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(sh_p1), "arch": self._pin_ref(sh_a1), "milestones": sh_ms1}
        sh_raw1 = self._write_doc(sh_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{json.dumps(sh_blk1, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        sh_in1 = review_checks.document_receipt_inputs(sh_root, "milestones", "docs/MILESTONES.draft.md", sh_raw1)
        # 计算让单行紧凑 JSON 恰好把 M1.QMARK 与 M2.QMARK 拆进不同分片的 max_prompt_bytes
        sh_min_hdr = len(doc_review.build_doc_prompt(sh_in1["artifact"], "baseline", sh_in1["axes"]["stage"], {"index": 1, "total": 1, "start_line": 1, "end_line": 1}, ["REQ-01", "REQ-02"], sh_in1["pins"], sh_in1["machine_facts"], sorted(sh_in1["materials"]), upstream_excerpts=sh_in1["upstream_excerpts"], header_only=True).encode("utf-8"))
        sh_max_prompt = sh_min_hdr + doc_review.TRANSPORT_WRAPPER_RESERVE + 480
        def _sh_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = []
            for k in keys:
                if k == "REQ-01":
                    q_lns = [ln for ln, txt in sorted(lines.items()) if "QMARK" in txt]
                    self.assertTrue(q_lns, f"REQ-01 分片展示范围未包含 QMARK: {lines!r}")
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": q_lns[0], "quote": "QMARK"}})
                else:
                    ln_k, q_k = self._find_line(lines, k)
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_k, "quote": q_k}})
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        sh_adp1, _, _ = self._doc_adapter(_sh_ans)
        sh_in1_split = review_checks.document_receipt_inputs(sh_root, "milestones", "docs/MILESTONES.draft.md", sh_raw1, max_prompt_bytes=sh_max_prompt)
        sh_res1 = doc_review.run_document_review(sh_in1_split, sh_raw1, groups, self._probe_for(groups, 0), execute=sh_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00", max_prompt_bytes=sh_max_prompt)
        self.assertTrue(sh_res1.ok, sh_res1.findings)
        self.assertGreater(len(sh_res1.receipt["content_shards"]), 1)
        # 确认 REQ-01 所在分片文本里只包含 M1 的 QMARK（不包含 M2），且 M2 的 QMARK 落在另一分片
        req1_row = next(it for sh in sh_res1.shards for it in sh["items"] if it["key"] == "REQ-01")
        req1_cs = next(cs for cs in sh_res1.receipt["content_shards"] if cs["index"] == req1_row["shard_index"])
        req1_slice_txt = sh_raw1[req1_cs["start_byte"]:req1_cs["end_byte"]].decode("utf-8")
        self.assertEqual(req1_slice_txt.count("QMARK"), 1, req1_slice_txt)
        self.assertIn('"id":"M1"', req1_slice_txt)
        self.assertNotIn('"id":"M2"', req1_slice_txt)
        self.assertTrue(any(cs["index"] != req1_cs["index"] and "QMARK" in sh_raw1[cs["start_byte"]:cs["end_byte"]].decode("utf-8") for cs in sh_res1.receipt["content_shards"]))
        _confirm_ms(sh_root, sh_in1["block"], sh_a1, 1, "2026-12-01T11:05:00+08:00")
        # 同时生成同分片（大 max_prompt_bytes）版本 rev1，该片内能同时看到两次 QMARK
        sh_adp1_full, _, _ = self._doc_adapter(_sh_ans)
        sh_res1_full = doc_review.run_document_review(sh_in1, sh_raw1, groups, self._probe_for(groups, 0), execute=sh_adp1_full.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:01:00+08:00")
        self.assertTrue(sh_res1_full.ok, sh_res1_full.findings)
        self.assertEqual(len(sh_res1_full.receipt["content_shards"]), 1)
        # rev2 仅修改 M2.title（不再含 QMARK），M1 完全未改
        sh_ms2 = [sh_ms1[0], {**sh_ms1[1], "title": "OTHER"}]
        sh_blk2 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(sh_p1), "arch": self._pin_ref(sh_a1), "milestones": sh_ms2}
        sh_raw2 = self._write_doc(sh_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{json.dumps(sh_blk2, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        # 正例（跨分片）：只看到 M1 的 QMARK → 仅改 M2 时 REQ-01 合法继承
        sh_in2_split = review_checks.document_receipt_inputs(sh_root, "milestones", "docs/MILESTONES.draft.md", sh_raw2, **self._prior_args(sh_res1, author))
        self.assertTrue(sh_in2_split["ok"], sh_in2_split["findings"])
        self.assertIn(("req_refs", "REQ-01"), sh_in2_split["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), sh_in2_split["delta_current"])
        # 反例（跨分片改 M1.title）：改掉分片内真正引用的 M1.QMARK → REQ-01 必须进 delta_current
        sh_blk2_m1 = {"schema": milestones.SCHEMA, "prd": self._pin_ref(sh_p1), "arch": self._pin_ref(sh_a1), "milestones": [{**sh_ms1[0], "title": "OTHER_M1"}, sh_ms1[1]]}
        sh_raw2_m1 = self._write_doc(sh_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{json.dumps(sh_blk2_m1, ensure_ascii=False, separators=(',', ':'))}\n```\n")
        sh_in2_split_neg = review_checks.document_receipt_inputs(sh_root, "milestones", "docs/MILESTONES.draft.md", sh_raw2_m1, **self._prior_args(sh_res1, author))
        self.assertTrue(sh_in2_split_neg["ok"], sh_in2_split_neg["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), sh_in2_split_neg["inherited"])
        self.assertIn(("req_refs", "REQ-01"), sh_in2_split_neg["delta_current"])
        # 反例（同分片多命中跨对象，S4）：同分片看到 M1 与 M2 两次 QMARK，不能全归同一业务对象 → prior_evidence_unverifiable
        sh_in2_full = review_checks.document_receipt_inputs(sh_root, "milestones", "docs/MILESTONES.draft.md", sh_raw2, **self._prior_args(sh_res1_full, author))
        self.assertTrue(sh_in2_full["ok"], sh_in2_full["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), sh_in2_full["inherited"])
        self.assertEqual(sh_in2_full["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")

        # ---- _slice_spans 校验参与索引数组元素形状，合法无标签对象仍 ok=True ----
        for bad_kind, bad_j in (
            ("prd", '{"requirements":[null,{"req_id":"REQ-01"}]}'),
            ("prd", '{"acceptance":[null,{"ac_id":"AC-01"}]}'),
            ("prd", '{"glossary":[null]}'),
            ("drawing", '{"tasks":[null,{"task_id":"T01"}]}'),
            ("drawing", '{"tasks":[{"task_id":"T01","traces":null}]}'),
            ("arch", '{"layers":[null]}'),
        ):
            self.assertEqual(doc_materials._slice_spans(bad_kind, bad_j), ({}, ({}, {}), False))
        self.assertTrue(doc_materials._slice_spans("prd", '{"requirements":[{"req_id":"REQ-01"}]}')[2])
        self.assertTrue(doc_materials._slice_spans("prd", '{"schema":"codist/prd@2"}')[2])
        self.assertTrue(doc_materials._slice_spans("drawing", '{"tasks":[{"task_id":"T01"}]}')[2])

        # ---- S4 改判表核对：prefixABC↔prefix\u0041BC、😀↔\ud83d\ude00 均改判 changed；原文相同的 U+2029 仍 ok ----
        for lbl, t_a, t_b, q_val, exp_st in (
            ("rev_prefix_esc", "prefix\\u0041BC", "prefixABC", "prefix", "changed"),
            ("u2029_line", "hello\u2029world", "hello\u2029world", "hello", "ok"),
            ("non_bmp_fwd", "\U0001f600prefix", "\\ud83d\\ude00prefix", "prefix", "changed"),
            ("non_bmp_rev", "\\ud83d\\ude00prefix", "\U0001f600prefix", "prefix", "changed"),
        ):
            j_base = json.dumps({"schema": milestones.SCHEMA, "prd": self._pin_ref(pr_p1), "arch": self._pin_ref(pr_a1), "milestones": [{**ms_base[0], "title": "PLACEHOLDER"}, ms_base[1]]}, ensure_ascii=False, separators=(",", ":"))
            ta = review_checks._text_info("milestones", f"# MS\n\n```codist-milestones\n{j_base.replace('PLACEHOLDER', t_a, 1)}\n```\n", "docs/MILESTONES.draft.md")
            tb = review_checks._text_info("milestones", f"# MS\n\n```codist-milestones\n{j_base.replace('PLACEHOLDER', t_b, 1)}\n```\n", "docs/MILESTONES.draft.md")
            assert ta is not None and tb is not None and ta[6] and tb[6], lbl
            ln_q = next(i for i, l in enumerate(ta[0], 1) if q_val in l)
            ev_q = review_checks._norm_evidence(pr_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": ln_q, "end_line": ln_q, "quote": q_val}, "docs/MILESTONES.draft.md", ta, {}, {})
            assert ev_q is not None and ev_q["oid"] == ("ms", "M1"), lbl
            node_a = {"rev": 1, "block": pr_blk1, "pin_map": {}, "upstream": {}, "tinfo": ta}
            node_b = {**node_a, "rev": 2, "tinfo": tb}
            self.assertEqual(doc_delta.hop_objects_status(node_a, node_b, ("req_refs", "REQ-01"), ev_q, {"kind": "milestones"}), exp_st, lbl)
        self._assert_r23_visible_window_regressions()

    def _assert_r23_visible_window_regressions(self) -> None:
        """R23 端到端双向回归：覆盖 R22 4 P1 + 3 P2、受信窗口分片绑定、CRLF 切口歧义与线性缩放。"""
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs_base, acs_base = self._sample_reqs_acs()
        ms_base = [
            {"id": "M1", "title": "alpha", "after": [], "from_state": "init", "to_state": "m1_done", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "beta", "after": ["M1"], "from_state": "m1_done", "to_state": "m2_done", "req_refs": ["REQ-02"]},
        ]
        def _confirm_ms(root: Path, block: dict, arch_pin: dict, rev: int, at: str) -> None:
            plan_doc = milestones.plan_document(block)
            self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan_doc, ensure_ascii=False, indent=2) + "\n")
            fixture_append(Ledger(root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": rev}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch_pin), "milestone_count": len(block["milestones"]), "requirement_count": sum(len(m["req_refs"]) for m in block["milestones"]), "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan_doc))}, at=at)
        def _capture_run(in_obj: dict, raw_b: bytes, rub: dict, *, max_prompt_bytes: int = doc_review.DEFAULT_PROMPT_BYTES) -> tuple[doc_review.DocReviewResult, list[str]]:
            dispatched: list[str] = []
            def _ans(pt: str) -> dict:
                _, _, keys, _ = self._parse_prompt_meta(pt)
                dispatched.extend(keys)
                return self._clear_items_ans(rub)(pt)
            adp, _, _ = self._doc_adapter(_ans)
            res = doc_review.run_document_review(in_obj, raw_b, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T12:00:00+08:00", max_prompt_bytes=max_prompt_bytes)
            return res, dispatched

        # ---- 1) R22 P1-1：上游 160 字符位移、挤出前 10 选行与正例（全走真实派题与收据重放）----
        u160_root = self._fresh_root("r23_p1_1_upstream160")
        u160_r1 = {**reqs_base[0], "statement": "REQ-01 QMARK"}
        u160_p1 = self._register_prd(u160_root, 1, [u160_r1, reqs_base[1]], acs_base)
        u160_a1 = self._register_arch(u160_root, 1, u160_p1, ["REQ-01", "REQ-02"])
        u160_t1 = self._make_task("T01", u160_p1, ["REQ-01"], ["AC-01"], title="t1")
        u160_t2 = self._make_task("T02", u160_p1, ["REQ-02"], ["AC-02"], title="t2")
        u160_raw1 = self._write_doc(u160_root, "drawings/DRW-0001.md", self._drawing_md(1, u160_p1, u160_a1, [u160_t1, u160_t2]))
        u160_in1 = review_checks.document_receipt_inputs(u160_root, "drawing", "drawings/DRW-0001.md", u160_raw1)
        u160_up_p1 = "prd/PRD-0001.rev1.json"
        u160_ln = next(ln for ln, txt in u160_in1["upstream_excerpts"][u160_up_p1] if "QMARK" in txt)
        def _u160_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": u160_up_p1, "line": u160_ln, "quote": "QMARK"} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        u160_adp1, _, _ = self._doc_adapter(_u160_ans)
        u160_res1 = doc_review.run_document_review(u160_in1, u160_raw1, groups, self._probe_for(groups, 0), execute=u160_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(u160_res1.ok, u160_res1.findings)
        self._register_drawing(u160_root, 1, u160_raw1)
        # 反例 1a：PRD rev2 在 statement 行前增加 161 个空格，JSON 解码值与切片摘要完全不变，但 QMARK 移出 160 字符前缀 → T01 进 delta_current 且实派重审
        u160_p2 = self._register_prd(u160_root, 2, [u160_r1, reqs_base[1]], acs_base)
        u160_prd2_path = u160_root / "prd" / "PRD-0001.rev2.json"
        u160_prd2_txt = u160_prd2_path.read_bytes().decode("utf-8").replace('"statement": "REQ-01 QMARK"', (" " * 161) + '"statement": "REQ-01 QMARK"', 1)
        u160_prd2_path.write_bytes(u160_prd2_txt.encode("utf-8"))
        u160_raw2 = self._write_doc(u160_root, "drawings/DRW-0001.md", self._drawing_md(2, u160_p2, u160_a1, [self._make_task("T01", u160_p2, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", u160_p2, ["REQ-02"], ["AC-02"], title="t2_v2")]))
        u160_in2 = review_checks.document_receipt_inputs(u160_root, "drawing", "drawings/DRW-0001.md", u160_raw2, **self._prior_args(u160_res1, author))
        self.assertTrue(u160_in2["ok"], u160_in2["findings"])
        self.assertNotIn(("tasks", "T01"), u160_in2["inherited"])
        self.assertIn(("tasks", "T01"), u160_in2["delta_current"])
        u160_res2, u160_disp2 = _capture_run(u160_in2, u160_raw2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]))
        self.assertTrue(u160_res2.ok, u160_res2.findings)
        self.assertIn("T01", u160_disp2)
        self.assertTrue(review_checks.verify_document_receipt(u160_res2.report, u160_in2["artifact"], u160_in2["scope"], file_reader=u160_res2.files.__getitem__, raw=u160_raw2, root=u160_root, expected_inherited=u160_in2["inherited"], expected_missing=u160_in2["delta_missing"], trusted_exec_sha256=u160_res2.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)["ok"])
        # S4 改判（单改选行排名不改变对象原文等价）：PRD rev3 前置 10 条填充把 REQ-01 挤出前 10 选行，但 REQ-01 对象原始字节未变 → T01 合法继承且不派发
        u160_extra_reqs = [{"req_id": f"REQ-9{i}", "statement": f"filler {i} T01", "origin": "user", "source_refs": [f"codist/x#{i}"], "acceptance": ["AC-01"]} for i in range(10)]
        u160_p3 = self._register_prd(u160_root, 3, [*u160_extra_reqs, u160_r1, reqs_base[1]], acs_base)
        u160_raw3 = self._write_doc(u160_root, "drawings/DRW-0001.md", self._drawing_md(2, u160_p3, u160_a1, [self._make_task("T01", u160_p3, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", u160_p3, ["REQ-02"], ["AC-02"], title="t2_v3")]))
        u160_in3 = review_checks.document_receipt_inputs(u160_root, "drawing", "drawings/DRW-0001.md", u160_raw3, **self._prior_args(u160_res1, author))
        self.assertTrue(u160_in3["ok"], u160_in3["findings"])
        self.assertFalse(any("QMARK" in txt for _, txt in u160_in3["upstream_excerpts"]["prd/PRD-0001.rev3.json"]))
        self.assertIn(("tasks", "T01"), u160_in3["inherited"])
        self.assertNotIn(("tasks", "T01"), u160_in3["delta_current"])
        u160_res3, u160_disp3 = _capture_run(u160_in3, u160_raw3, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]))
        self.assertTrue(u160_res3.ok, u160_res3.findings)
        self.assertNotIn("T01", u160_disp3)
        # 正例 1c：PRD rev4 仅在末尾增无关需求（QMARK 仍在选行与 160 字符内）→ T01 合法继承且不派发
        u160_p4 = self._register_prd(u160_root, 4, [u160_r1, reqs_base[1], {"req_id": "REQ-99", "statement": "tail", "origin": "user", "source_refs": ["codist/x#99"], "acceptance": ["AC-01"]}], acs_base)
        u160_raw4 = self._write_doc(u160_root, "drawings/DRW-0001.md", self._drawing_md(2, u160_p4, u160_a1, [self._make_task("T01", u160_p4, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", u160_p4, ["REQ-02"], ["AC-02"], title="t2_v4")]))
        u160_in4 = review_checks.document_receipt_inputs(u160_root, "drawing", "drawings/DRW-0001.md", u160_raw4, **self._prior_args(u160_res1, author))
        self.assertTrue(u160_in4["ok"], u160_in4["findings"])
        self.assertIn(("tasks", "T01"), u160_in4["inherited"])
        u160_res4, u160_disp4 = _capture_run(u160_in4, u160_raw4, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]))
        self.assertTrue(u160_res4.ok, u160_res4.findings)
        self.assertNotIn("T01", u160_disp4)
        self.assertTrue(review_checks.verify_document_receipt(u160_res4.report, u160_in4["artifact"], u160_in4["scope"], file_reader=u160_res4.files.__getitem__, raw=u160_raw4, root=u160_root, expected_inherited=u160_in4["inherited"], expected_missing=u160_in4["delta_missing"], trusted_exec_sha256=u160_res4.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)["ok"])

        # ---- 2) R22 P1-2：词元内分片、同片两处只改一处、预算不一致拒、REQ↔关联 AC 互换、相邻任务不可替代 ----
        it_root = self._fresh_root("r23_p1_2_intratok")
        it_p1 = self._register_prd(it_root, 1, reqs_base, acs_base)
        it_a1 = self._register_arch(it_root, 1, it_p1, ["REQ-01", "REQ-02"])
        it_title = "QMARK" + ("x" * 180) + "QMARK"
        it_t1 = self._make_task("T01", it_p1, ["REQ-01"], ["AC-01"], title=it_title)
        it_t2 = self._make_task("T02", it_p1, ["REQ-02"], ["AC-02"], title="other")
        def _compact_drw(rev: int, tasks_l: list[dict], *, extra_prefix: str = "") -> bytes:
            md = self._drawing_md(rev, it_p1, it_a1, tasks_l)
            blk_s = md.split("```codist-drawing\n", 1)[1].rsplit("\n```", 1)[0]
            blk = json.loads(blk_s)
            return f"# DRW{extra_prefix}\n\n```codist-drawing\n{json.dumps(blk, ensure_ascii=False, separators=(',', ':'))}\n```\n".encode("utf-8")
        it_raw1 = self._write_doc(it_root, "drawings/DRW-0001.md", _compact_drw(1, [it_t1, it_t2]).decode("utf-8"))
        it_in1_probe = review_checks.document_receipt_inputs(it_root, "drawing", "drawings/DRW-0001.md", it_raw1)
        it_hdr = len(doc_review.build_doc_prompt(it_in1_probe["artifact"], "baseline", it_in1_probe["axes"]["stage"], {"index": 1, "total": 1, "start_line": 1, "end_line": 1}, [k for _, k in doc_review.scope_pairs(it_in1_probe["scope"])], it_in1_probe["pins"], it_in1_probe["machine_facts"], sorted(it_in1_probe["materials"]), upstream_excerpts=it_in1_probe["upstream_excerpts"], header_only=True).encode("utf-8"))
        it_txt1 = it_raw1.decode("utf-8")
        q1_pos = it_txt1.find("QMARK")
        q2_pos = it_txt1.find("QMARK", q1_pos + 1)
        self.assertGreater(q2_pos, q1_pos + 100)
        # 找一个把两次 QMARK 切进不同分片且 T01 分片只含第一处 QMARK 的 max_prompt_bytes
        it_mpb = next(
            mpb for mpb in range(it_hdr + doc_review.TRANSPORT_WRAPPER_RESERVE + 320, it_hdr + doc_review.TRANSPORT_WRAPPER_RESERVE + 900, 12)
            if (shs := doc_review.plan_content_shards(it_in1_probe["artifact"], "baseline", it_in1_probe["axes"]["stage"], it_in1_probe["pins"], it_in1_probe["machine_facts"], it_in1_probe["upstream_excerpts"], {k: dict(v) for k, v in it_in1_probe["upstream_excerpts"].items()}, it_txt1, doc_review.scope_pairs(it_in1_probe["scope"]), max_prompt_bytes=mpb))[1].get(("tasks", "T01")) is not None
            and shs[0][shs[1][("tasks", "T01")] - 1]["text"].count("QMARK") == 1
            and shs[0][shs[1][("tasks", "T01")] - 1]["start_byte"] <= len(it_txt1[:q1_pos].encode("utf-8")) < shs[0][shs[1][("tasks", "T01")] - 1]["end_byte"]
        )
        it_in1 = review_checks.document_receipt_inputs(it_root, "drawing", "drawings/DRW-0001.md", it_raw1, max_prompt_bytes=it_mpb)
        def _it_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = []
            for k in keys:
                if k == "T01":
                    ln_q = next(ln for ln, txt in sorted(lines.items()) if "QMARK" in txt)
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_q, "quote": "QMARK"}})
                elif k in ("REQ-01", "AC-01") and any(f'["{k}"]' in txt for txt in lines.values()):
                    ln_q = next(ln for ln, txt in sorted(lines.items()) if f'["{k}"]' in txt)
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_q, "quote": f'["{k}"]'}})
                else:
                    ln_k, q_k = self._find_line(lines, k)
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_k, "quote": q_k}})
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        it_adp1, _, _ = self._doc_adapter(_it_ans)
        it_res1 = doc_review.run_document_review(it_in1, it_raw1, groups, self._probe_for(groups, 0), execute=it_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00", max_prompt_bytes=it_mpb)
        self.assertTrue(it_res1.ok, it_res1.findings)
        it_adp1_full, _, _ = self._doc_adapter(_it_ans)
        it_res1_full = doc_review.run_document_review(it_in1_probe, it_raw1, groups, self._probe_for(groups, 0), execute=it_adp1_full.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:01:00+08:00")
        self.assertTrue(it_res1_full.ok, it_res1_full.findings)
        self._register_drawing(it_root, 1, it_raw1)
        # 反例 2a：仅改片内第一处 QMARK → \u0051MARK（任务摘要不变，第二处仍为 QMARK）→ 必进 delta_current 且实派重审
        it_raw2_first = self._write_doc(it_root, "drawings/DRW-0001.md", _compact_drw(2, [it_t1, {**it_t2, "title": "other_v2"}]).decode("utf-8").replace("QMARK", "\\u0051MARK", 1))
        it_in2_first = review_checks.document_receipt_inputs(it_root, "drawing", "drawings/DRW-0001.md", it_raw2_first, **self._prior_args(it_res1, author), max_prompt_bytes=it_mpb)
        self.assertTrue(it_in2_first["ok"], it_in2_first["findings"])
        self.assertEqual(it_in2_first["item_digests"][("tasks", "T01")], it_in1["item_digests"][("tasks", "T01")])
        self.assertNotIn(("tasks", "T01"), it_in2_first["inherited"])
        self.assertIn(("tasks", "T01"), it_in2_first["delta_current"])
        it_res2_first, it_disp2_first = _capture_run(it_in2_first, it_raw2_first, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), max_prompt_bytes=it_mpb)
        self.assertTrue(it_res2_first.ok, it_res2_first.findings)
        self.assertIn("T01", it_disp2_first)
        self.assertTrue(review_checks.verify_document_receipt(it_res2_first.report, it_in2_first["artifact"], it_in2_first["scope"], file_reader=it_res2_first.files.__getitem__, raw=it_raw2_first, root=it_root, expected_inherited=it_in2_first["inherited"], expected_missing=it_in2_first["delta_missing"], trusted_exec_sha256=it_res2_first.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)["ok"])
        # S4 改判（同对象 T01 内引文外转义）：仅改同任务片外第二处 QMARK → \u0051MARK 使 T01 对象原始字节变化 → T01 改判进 delta_current 且实派
        it_s2_base = _compact_drw(2, [it_t1, {**it_t2, "title": "other_v2"}]).decode("utf-8")
        it_pos2 = it_s2_base.rfind("QMARK")
        it_raw2_second = self._write_doc(it_root, "drawings/DRW-0001.md", it_s2_base[:it_pos2] + "\\u0051MARK" + it_s2_base[it_pos2 + 5:])
        it_in2_split_pos = review_checks.document_receipt_inputs(it_root, "drawing", "drawings/DRW-0001.md", it_raw2_second, **self._prior_args(it_res1, author), max_prompt_bytes=it_mpb)
        self.assertTrue(it_in2_split_pos["ok"], it_in2_split_pos["findings"])
        self.assertNotIn(("tasks", "T01"), it_in2_split_pos["inherited"])
        self.assertIn(("tasks", "T01"), it_in2_split_pos["delta_current"])
        it_res2_sp, it_disp2_sp = _capture_run(it_in2_split_pos, it_raw2_second, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), max_prompt_bytes=it_mpb)
        self.assertTrue(it_res2_sp.ok, it_res2_sp.findings)
        self.assertIn("T01", it_disp2_sp)
        # 反例 2c：同分片两处 QMARK 只改第二处 → 一个目标命中不得抵偿两处来源命中，必进 delta_current 且实派重审
        it_in2_same_neg = review_checks.document_receipt_inputs(it_root, "drawing", "drawings/DRW-0001.md", it_raw2_second, **self._prior_args(it_res1_full, author))
        self.assertTrue(it_in2_same_neg["ok"], it_in2_same_neg["findings"])
        self.assertNotIn(("tasks", "T01"), it_in2_same_neg["inherited"])
        self.assertIn(("tasks", "T01"), it_in2_same_neg["delta_current"])
        it_res2_sn, it_disp2_sn = _capture_run(it_in2_same_neg, it_raw2_second, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]))
        self.assertTrue(it_res2_sn.ok, it_res2_sn.findings)
        self.assertIn("T01", it_disp2_sn)
        # 反例 2d：冻结计划预算与 run_document_review 传入 max_prompt_bytes 不一致 → 拒绝 E_REVIEW_RECORD_STALE
        it_in2_full_ok = review_checks.document_receipt_inputs(it_root, "drawing", "drawings/DRW-0001.md", _compact_drw(2, [it_t1, {**it_t2, "title": "other_v3"}]), **self._prior_args(it_res1_full, author))
        self.assertIn(("tasks", "T01"), it_in2_full_ok["inherited"])
        it_res2_mm, _ = _capture_run(it_in2_full_ok, _compact_drw(2, [it_t1, {**it_t2, "title": "other_v3"}]), self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), max_prompt_bytes=it_mpb)
        self.assertFalse(it_res2_mm.ok)
        self.assertEqual(it_res2_mm.code, "E_REVIEW_RECORD_STALE")
        # 反例 2e：PRD REQ-01 与关联 AC-01 互换拼写（REQ 摘要不变）→ 关联 AC 不得替代 REQ 命中，进 delta_current 并实派
        ra_root = self._fresh_root("r23_p1_2_req_ac_swap")
        ra_reqs1 = [{**reqs_base[0], "statement": "QMARK"}, reqs_base[1]]
        ra_acs1 = [{**acs_base[0], "criterion": "QMARK"}, acs_base[1]]
        ra_raw1 = self._write_doc(ra_root, "prd/PRD-0001.md", self._prd_md(1, ra_reqs1, ra_acs1).replace('"criterion": "QMARK"', '"criterion": "\\u0051MARK"', 1))
        ra_in1 = review_checks.document_receipt_inputs(ra_root, "prd", "prd/PRD-0001.md", ra_raw1)
        def _ra_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_q = next(ln for ln, txt in sorted(lines.items()) if '"statement": "QMARK"' in txt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_q, "quote": "QMARK"} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        ra_adp1, _, _ = self._doc_adapter(_ra_ans)
        ra_res1 = doc_review.run_document_review(ra_in1, ra_raw1, groups, self._probe_for(groups, 0), execute=ra_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(ra_res1.ok, ra_res1.findings)
        ra_p1 = self._register_prd(ra_root, 1, ra_reqs1, ra_acs1)
        self._register_arch(ra_root, 1, ra_p1, ["REQ-01", "REQ-02"])
        ra_raw2 = self._write_doc(ra_root, "prd/PRD-0001.md", self._prd_md(2, ra_reqs1, ra_acs1).replace('"statement": "QMARK"', '"statement": "\\u0051MARK"', 1))
        ra_in2 = review_checks.document_receipt_inputs(ra_root, "prd", "prd/PRD-0001.md", ra_raw2, **self._prior_args(ra_res1, author))
        self.assertTrue(ra_in2["ok"], ra_in2["findings"])
        self.assertEqual(ra_in2["item_digests"][("req_refs", "REQ-01")], ra_in1["item_digests"][("req_refs", "REQ-01")])
        self.assertNotIn(("req_refs", "REQ-01"), ra_in2["inherited"])
        self.assertIn(("req_refs", "REQ-01"), ra_in2["delta_current"])
        ra_res2, ra_disp2 = _capture_run(ra_in2, ra_raw2, {"delta": {"diff": {"requirements": {"changed": []}}, "level": "仅架构完成", "exits": []}})
        self.assertTrue(ra_res2.ok, ra_res2.findings)
        self.assertIn("REQ-01", ra_disp2)

        # ---- 3) R22 P1-3：重复 id 跨对象宽引文 alpha"},（四组源/目标组合 + 实派核对）----
        w_root = self._fresh_root("r23_p1_3_dupid_wide_comma")
        w_p1 = self._register_prd(w_root, 1, reqs_base, acs_base)
        w_a1 = self._register_arch(w_root, 1, w_p1, ["REQ-01", "REQ-02"])
        w_m1 = {"id": "M1", "title": "m1", "after": [], "from_state": "init", "req_refs": ["REQ-01"], "to_state": "alpha"}
        w_m2 = {"id": "M2", "title": "m2", "after": ["M1"], "from_state": "alpha", "req_refs": ["REQ-02"], "to_state": "m2_done"}
        w_j1 = json.dumps({"schema": milestones.SCHEMA, "prd": self._pin_ref(w_p1), "arch": self._pin_ref(w_a1), "milestones": [w_m1, w_m2]}, ensure_ascii=False, separators=(",", ":"))
        self.assertIn('alpha"},', w_j1)
        w_raw1_clean = self._write_doc(w_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{w_j1}\n```\n")
        w_in1_clean = review_checks.document_receipt_inputs(w_root, "milestones", "docs/MILESTONES.draft.md", w_raw1_clean)
        def _w_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_a = next(ln for ln, txt in sorted(lines.items()) if 'alpha"},' in txt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_a, "quote": 'alpha"},'} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        w_adp1, _, _ = self._doc_adapter(_w_ans)
        w_res1_clean = doc_review.run_document_review(w_in1_clean, w_raw1_clean, groups, self._probe_for(groups, 0), execute=w_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(w_res1_clean.ok, w_res1_clean.findings)
        w_raw1_dup = self._write_doc(w_root, "docs/MILESTONES.dup.md", f"# MS\n\n```codist-milestones\n{w_j1.replace('\"id\":\"M2\"', '\"id\":\"M2\",\"id\":\"M2\"', 1)}\n```\n")
        w_in1_dup = review_checks.document_receipt_inputs(w_root, "milestones", "docs/MILESTONES.dup.md", w_raw1_dup)
        w_adp1_d, _, _ = self._doc_adapter(_w_ans)
        w_res1_dup = doc_review.run_document_review(w_in1_dup, w_raw1_dup, groups, self._probe_for(groups, 0), execute=w_adp1_d.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:01:00+08:00")
        self.assertTrue(w_res1_dup.ok, w_res1_dup.findings)
        _confirm_ms(w_root, w_in1_clean["block"], w_a1, 1, "2026-12-01T11:05:00+08:00")
        # 3a) 干净源 → 重复 id 目标（M1 与尾逗号未变）→ unverifiable（delta_missing），不误送 delta_current 且不派发
        w_raw2_dup = self._write_doc(w_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{w_j1.replace('\"id\":\"M2\"', '\"id\":\"M2\",\"id\":\"M2\"', 1).replace('m2_done', 'm2_v2', 1)}\n```\n")
        w_in2_cd = review_checks.document_receipt_inputs(w_root, "milestones", "docs/MILESTONES.draft.md", w_raw2_dup, **self._prior_args(w_res1_clean, author))
        self.assertNotIn(("req_refs", "REQ-01"), w_in2_cd["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), w_in2_cd["delta_current"])
        self.assertEqual(w_in2_cd["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        _, w_disp_cd = _capture_run(w_in2_cd, w_raw2_dup, {"milestone": {"delta": {"to_state": "m2_v2", "drawing_advice": []}}})
        self.assertNotIn("REQ-01", w_disp_cd)
        # 3b) 重复 id 源 → 重复 id 目标 → 同样 unverifiable
        w_in2_dd = review_checks.document_receipt_inputs(w_root, "milestones", "docs/MILESTONES.draft.md", w_raw2_dup, **self._prior_args(w_res1_dup, author))
        self.assertNotIn(("req_refs", "REQ-01"), w_in2_dd["delta_current"])
        self.assertEqual(w_in2_dd["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 3c) S4 改判（approval-s4.md）：alpha"}, 跨对象逗号伸出 M1 边界，即便干净源 → 干净目标亦记 prior_evidence_unverifiable
        w_raw2_clean = self._write_doc(w_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{w_j1.replace('m2_done', 'm2_v2', 1)}\n```\n")
        w_in2_cc = review_checks.document_receipt_inputs(w_root, "milestones", "docs/MILESTONES.draft.md", w_raw2_clean, **self._prior_args(w_res1_clean, author))
        self.assertTrue(w_in2_cc["ok"], w_in2_cc["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), w_in2_cc["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), w_in2_cc["delta_current"])
        self.assertEqual(w_in2_cc["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")

        # ---- 4) S4 改判：栏外散文区未定义，无论 LF/CRLF 均落 delta_missing[prior_evidence_unverifiable] ----
        f4_root = self._fresh_root("r23_p1_4_cross_fence_crlf")
        f4_p1 = self._register_prd(f4_root, 1, reqs_base, acs_base)
        f4_a1 = self._register_arch(f4_root, 1, f4_p1, ["REQ-01", "REQ-02"])
        f4_t1 = self._make_task("T01", f4_p1, ["REQ-01"], ["AC-01"], title="t1")
        f4_t2 = self._make_task("T02", f4_p1, ["REQ-02"], ["AC-02"], title="t2")
        f4_body1 = self._drawing_md(1, f4_p1, f4_a1, [f4_t1, f4_t2])
        f4_fence_md1 = f4_body1[f4_body1.index("```codist-drawing"):]
        f4_raw1 = self._write_doc(f4_root, "drawings/DRW-0001.md", "first\nsecond\n" + f4_fence_md1)
        f4_in1 = review_checks.document_receipt_inputs(f4_root, "drawing", "drawings/DRW-0001.md", f4_raw1)
        def _f4_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": 1, "end_line": 3, "quote": "first\nsecond"} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        f4_adp1, _, _ = self._doc_adapter(_f4_ans)
        f4_res1 = doc_review.run_document_review(f4_in1, f4_raw1, groups, self._probe_for(groups, 0), execute=f4_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(f4_res1.ok, f4_res1.findings)
        self._register_drawing(f4_root, 1, f4_raw1)
        f4_body2 = self._drawing_md(2, f4_p1, f4_a1, [f4_t1, {**f4_t2, "title": "t2_v2"}])
        f4_fence_md2 = f4_body2[f4_body2.index("```codist-drawing"):]
        for f4_prefix in ("first\r\nsecond\n", "first\nsecond\n"):
            f4_raw2 = self._write_doc(f4_root, "drawings/DRW-0001.md", f4_prefix + f4_fence_md2)
            f4_in2 = review_checks.document_receipt_inputs(f4_root, "drawing", "drawings/DRW-0001.md", f4_raw2, **self._prior_args(f4_res1, author))
            self.assertTrue(f4_in2["ok"], f4_in2["findings"])
            self.assertNotIn(("tasks", "T01"), f4_in2["inherited"])
            self.assertEqual(f4_in2["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        p21_root = self._fresh_root("r23_p2_1_fence_boundary_outside")
        p21_p1 = self._register_prd(p21_root, 1, reqs_base, acs_base)
        p21_a1 = self._register_arch(p21_root, 1, p21_p1, ["REQ-01", "REQ-02"])
        p21_j1 = json.dumps({"schema": milestones.SCHEMA, "prd": self._pin_ref(p21_p1), "arch": self._pin_ref(p21_a1), "milestones": ms_base}, ensure_ascii=False, indent=2)
        p21_raw1 = self._write_doc(p21_root, "docs/MILESTONES.draft.md", f"# MS\n\n```example\n{p21_j1}\n```\nOUTSIDE_ONLY\n\n```codist-milestones\n{p21_j1}\n```\n")
        p21_in1 = review_checks.document_receipt_inputs(p21_root, "milestones", "docs/MILESTONES.draft.md", p21_raw1)
        p21_lines1 = p21_raw1.decode("utf-8").splitlines()
        p21_ln_out = next(i for i, l in enumerate(p21_lines1, 1) if l == "OUTSIDE_ONLY")
        def _p21_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": p21_ln_out - 1, "end_line": p21_ln_out, "quote": "OUTSIDE_ONLY"} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
        p21_adp1, _, _ = self._doc_adapter(_p21_ans)
        p21_res1 = doc_review.run_document_review(p21_in1, p21_raw1, groups, self._probe_for(groups, 0), execute=p21_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(p21_res1.ok, p21_res1.findings)
        _confirm_ms(p21_root, p21_in1["block"], p21_a1, 1, "2026-12-01T11:05:00+08:00")
        p21_raw2 = self._write_doc(p21_root, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{p21_j1.replace('m2_done', 'm2_v2', 1)}\n```\nOUTSIDE_ONLY\n\n")
        p21_in2 = review_checks.document_receipt_inputs(p21_root, "milestones", "docs/MILESTONES.draft.md", p21_raw2, **self._prior_args(p21_res1, author))
        self.assertTrue(p21_in2["ok"], p21_in2["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), p21_in2["inherited"])
        self.assertEqual(p21_in2["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")

        # ---- 5) R22 P2-2（上游超长行后从 \n 起引 + 分片从 CRLF 内起）与需求 1（受信分片清单 vs 旧包 CRLF 歧义）----
        nlq_root = self._fresh_root("r23_p2_2_leading_nl")
        nlq_r1 = {"req_id": "REQ-01", "statement": "REQ-01 " + ("x" * 180), "title": "REQ-01 title", **{k: v for k, v in reqs_base[0].items() if k not in ("req_id", "statement", "title")}}
        nlq_p1 = self._register_prd(nlq_root, 1, [nlq_r1, reqs_base[1]], acs_base)
        nlq_a1 = self._register_arch(nlq_root, 1, nlq_p1, ["REQ-01", "REQ-02"])
        nlq_t1 = self._make_task("T01", nlq_p1, ["REQ-01"], ["AC-01"], title="t1")
        nlq_t2 = self._make_task("T02", nlq_p1, ["REQ-02"], ["AC-02"], title="t2")
        nlq_raw1 = self._write_doc(nlq_root, "drawings/DRW-0001.md", self._drawing_md(1, nlq_p1, nlq_a1, [nlq_t1, nlq_t2]))
        nlq_in1 = review_checks.document_receipt_inputs(nlq_root, "drawing", "drawings/DRW-0001.md", nlq_raw1)
        nlq_prd1_lines = (nlq_root / "prd" / "PRD-0001.rev1.json").read_bytes().decode("utf-8").splitlines()
        nlq_ln = next(i for i, l in enumerate(nlq_prd1_lines, 1) if "x" * 180 in l)
        self.assertGreater(len(nlq_prd1_lines[nlq_ln - 1]), 160)
        nlq_quote = '\n        "title":'
        def _nlq_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": "prd/PRD-0001.rev1.json", "line": nlq_ln, "end_line": nlq_ln + 1, "quote": nlq_quote} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        nlq_adp1, _, _ = self._doc_adapter(_nlq_ans)
        nlq_res1 = doc_review.run_document_review(nlq_in1, nlq_raw1, groups, self._probe_for(groups, 0), execute=nlq_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(nlq_res1.ok, nlq_res1.findings)
        self._register_drawing(nlq_root, 1, nlq_raw1)
        # 正例：引文恰从 \n 开始不跨截断缺口，rev2 保持 LF → T01 合法继承
        nlq_p2 = self._register_prd(nlq_root, 2, [nlq_r1, reqs_base[1]], acs_base)
        nlq_raw2 = self._write_doc(nlq_root, "drawings/DRW-0001.md", self._drawing_md(2, nlq_p2, nlq_a1, [self._make_task("T01", nlq_p2, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", nlq_p2, ["REQ-02"], ["AC-02"], title="t2_v2")]))
        nlq_in2 = review_checks.document_receipt_inputs(nlq_root, "drawing", "drawings/DRW-0001.md", nlq_raw2, **self._prior_args(nlq_res1, author))
        self.assertTrue(nlq_in2["ok"], nlq_in2["findings"])
        self.assertIn(("tasks", "T01"), nlq_in2["inherited"])
        # 反例：rev3 将该换行改为 CRLF → T01 必进 delta_current
        nlq_p3 = self._register_prd(nlq_root, 3, [nlq_r1, reqs_base[1]], acs_base)
        nlq_p3_file = nlq_root / "prd" / "PRD-0001.rev3.json"
        nlq_p3_file.write_bytes(nlq_p3_file.read_bytes().replace(b'\n        "title":', b'\r\n        "title":', 1))
        nlq_raw3 = self._write_doc(nlq_root, "drawings/DRW-0001.md", self._drawing_md(2, nlq_p3, nlq_a1, [self._make_task("T01", nlq_p3, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", nlq_p3, ["REQ-02"], ["AC-02"], title="t2_v3")]))
        nlq_in3 = review_checks.document_receipt_inputs(nlq_root, "drawing", "drawings/DRW-0001.md", nlq_raw3, **self._prior_args(nlq_res1, author))
        self.assertNotIn(("tasks", "T01"), nlq_in3["inherited"])
        self.assertIn(("tasks", "T01"), nlq_in3["delta_current"])

        # 需求 1：两种 CRLF 切口 prompt 逐字节相同；新包 exec 绑定 content_shards 篡改拒 stale；旧包无 content_shards 时跨歧义切口落 unverifiable、无关命中仍可继承
        amb_txt = ("x" * 20) + "\r\nQ\n"
        amb_sh25 = doc_review.shard_text(amb_txt, max_bytes=25, _count_prefix=True)
        amb_sh26 = doc_review.shard_text(amb_txt, max_bytes=26, _count_prefix=True)
        self.assertEqual((amb_sh25[1]["start_byte"], amb_sh26[1]["start_byte"]), (20, 21))
        amb_art = {"kind": "drawing", "id": "DRW-0001", "rev": 1, "path": "drawings/DRW-0001.md", "sha256": canonical.sha256_hex(amb_txt.encode("utf-8")), "bytes_len": len(amb_txt.encode("utf-8"))}
        self.assertEqual(
            [doc_review.build_doc_prompt(amb_art, "baseline", "s", sh, [], [], {}, [amb_art["path"]]) for sh in amb_sh25],
            [doc_review.build_doc_prompt(amb_art, "baseline", "s", sh, [], [], {}, [amb_art["path"]]) for sh in amb_sh26],
        )
        # 端到端构造分片恰从 CRLF 的 LF 开始的图纸（含中文前缀），验证片内 \nQ 不误判跨断口 + 受信 exec 篡改拒 stale + 旧包歧义落 unverifiable
        cr_root = self._fresh_root("r23_crlf_shard_boundary")
        cr_p1 = self._register_prd(cr_root, 1, reqs_base, acs_base)
        cr_a1 = self._register_arch(cr_root, 1, cr_p1, ["REQ-01", "REQ-02"])
        cr_t1 = self._make_task("T01", cr_p1, ["REQ-01"], ["AC-01"], title="t1")
        cr_t2 = self._make_task("T02", cr_p1, ["REQ-02"], ["AC-02"], title="t2")
        cr_drw_body1 = self._drawing_md(1, cr_p1, cr_a1, [cr_t1, cr_t2])
        cr_fence1 = cr_drw_body1[cr_drw_body1.index("```codist-drawing"):]
        # 令第 1 行含中文字符并以 \r\n 结尾，第 2 行为 Q，第 3 行为 STABLE_PROSE
        cr_lead = ("汉" * 80) + "\r\nQ\nSTABLE_PROSE\n"
        cr_raw1 = self._write_doc(cr_root, "drawings/DRW-0001.md", cr_lead + cr_fence1)
        cr_in1_probe = review_checks.document_receipt_inputs(cr_root, "drawing", "drawings/DRW-0001.md", cr_raw1)
        cr_hdr = len(doc_review.build_doc_prompt(cr_in1_probe["artifact"], "baseline", cr_in1_probe["axes"]["stage"], {"index": 1, "total": 1, "start_line": 1, "end_line": 1}, [k for _, k in doc_review.scope_pairs(cr_in1_probe["scope"])], cr_in1_probe["pins"], cr_in1_probe["machine_facts"], sorted(cr_in1_probe["materials"]), upstream_excerpts=cr_in1_probe["upstream_excerpts"], header_only=True).encode("utf-8"))
        # 寻找使 shard 2 start_byte 恰好落在第 1 行 \r\n 的 \n（偏移 241）的 max_prompt_bytes
        crlf_lf_byte = len(("汉" * 80 + "\r").encode("utf-8"))
        cr_mpb = next(
            mpb for mpb in range(cr_hdr + doc_review.TRANSPORT_WRAPPER_RESERVE + 240, cr_hdr + doc_review.TRANSPORT_WRAPPER_RESERVE + 420)
            if len((pl := doc_review.plan_content_shards(cr_in1_probe["artifact"], "baseline", cr_in1_probe["axes"]["stage"], cr_in1_probe["pins"], cr_in1_probe["machine_facts"], cr_in1_probe["upstream_excerpts"], {k: dict(v) for k, v in cr_in1_probe["upstream_excerpts"].items()}, cr_raw1.decode("utf-8"), doc_review.scope_pairs(cr_in1_probe["scope"]), max_prompt_bytes=mpb))[0]) >= 2
            and pl[0][1]["start_byte"] == crlf_lf_byte
            and pl[1].get(("tasks", "T01")) == 2
        )
        cr_in1 = review_checks.document_receipt_inputs(cr_root, "drawing", "drawings/DRW-0001.md", cr_raw1, max_prompt_bytes=cr_mpb)
        self.assertEqual(cr_in1["shard_plan"]["body_shards"][1]["start_byte"], crlf_lf_byte)
        self.assertTrue(cr_in1["shard_plan"]["body_shards"][1]["text"].startswith("\nQ\n"))
        def _cr_ans(t1_quote: str, t1_ln: int, t1_eln: int):
            def _ans(pt: str) -> dict:
                path, sha, keys, lines = self._parse_prompt_meta(pt)
                items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": t1_ln, "end_line": t1_eln, "quote": t1_quote} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
                return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
            return _ans
        cr_adp1, _, _ = self._doc_adapter(_cr_ans("\nQ", 1, 2))
        cr_res1 = doc_review.run_document_review(cr_in1, cr_raw1, groups, self._probe_for(groups, 0), execute=cr_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00", max_prompt_bytes=cr_mpb)
        self.assertTrue(cr_res1.ok, cr_res1.findings)
        cr_adp1_st, _, _ = self._doc_adapter(_cr_ans("STABLE_PROSE", 3, 3))
        cr_res1_st = doc_review.run_document_review(cr_in1, cr_raw1, groups, self._probe_for(groups, 0), execute=cr_adp1_st.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:01:00+08:00", max_prompt_bytes=cr_mpb)
        self.assertTrue(cr_res1_st.ok, cr_res1_st.findings)
        self._register_drawing(cr_root, 1, cr_raw1)
        # 5b-1) 篡改收据 content_shards 将切口从 LF(241) 改成 CRLF(240)（题面逐字节相同），保留受信 exec_sha256 → verify_document_receipt 拒 stale
        cr_rec_tam = json.loads(json.dumps(cr_res1.receipt))
        cr_rec_tam["content_shards"][0]["end_byte"] = crlf_lf_byte - 1
        cr_rec_tam["content_shards"][0]["sha256"] = canonical.sha256_hex(cr_raw1[:crlf_lf_byte - 1])
        cr_rec_tam["content_shards"][1]["start_byte"] = crlf_lf_byte - 1
        cr_rec_tam["content_shards"][1]["sha256"] = canonical.sha256_hex(cr_raw1[crlf_lf_byte - 1:cr_rec_tam["content_shards"][1]["end_byte"]])
        cr_rec_tam_b = canonical.canonical_bytes(cr_rec_tam) + b"\n"
        cr_rep_tam = json.loads(json.dumps(cr_res1.report))
        cr_rpath = cr_rep_tam["input"]["doc_receipt"]["path"]
        cr_rep_tam["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(cr_rec_tam_b), "bytes_len": len(cr_rec_tam_b)})
        cr_ver_tam = review_checks.verify_document_receipt(cr_rep_tam, cr_in1["artifact"], cr_in1["scope"], file_reader={**cr_res1.files, cr_rpath: cr_rec_tam_b}.__getitem__, raw=cr_raw1, root=cr_root, trusted_exec_sha256=cr_res1.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)
        self.assertFalse(cr_ver_tam["ok"])
        self.assertEqual(cr_ver_tam["code"], "E_REVIEW_RECORD_STALE")
        # 5b-2) S4：栏外散文 \nQ 与 STABLE_PROSE 均不可归入业务对象 → prior_evidence_unverifiable；
        # 若切口落在对象内且新包 exec 绑定 content_shards，单改预算不改变 S4 继承结论（详见 test_delta_object_equivalence_is_budget_independent）
        cr_drw_body2 = self._drawing_md(2, cr_p1, cr_a1, [cr_t1, {**cr_t2, "title": "t2_v2"}])
        cr_fence2 = cr_drw_body2[cr_drw_body2.index("```codist-drawing"):]
        cr_raw2 = self._write_doc(cr_root, "drawings/DRW-0001.md", cr_lead + cr_fence2)
        for cr_prior in (cr_res1, cr_res1_st):
            cr_in2_p = review_checks.document_receipt_inputs(cr_root, "drawing", "drawings/DRW-0001.md", cr_raw2, **self._prior_args(cr_prior, author), max_prompt_bytes=cr_mpb)
            self.assertTrue(cr_in2_p["ok"], cr_in2_p["findings"])
            self.assertNotIn(("tasks", "T01"), cr_in2_p["inherited"])
            self.assertEqual(cr_in2_p["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")

        # ---- 6) S4 零词元复制与 O(1) 归属空间：256 / 512 / 1024 长重叠引文快速唯一归属 M1，无 _str_units/_kmp_find_all ----
        self.assertFalse(hasattr(review_checks, "_str_units"))
        self.assertFalse(hasattr(review_checks, "_kmp_find_all"))
        self.assertFalse(hasattr(review_checks, "_span_visible"))
        self.assertFalse(hasattr(review_checks, "_build_replay_window"))
        for n_hits in (256, 512, 1024):
            zl_blk = {"schema": milestones.SCHEMA, "prd": self._pin_ref(cr_p1), "arch": self._pin_ref(cr_a1), "milestones": [{**ms_base[0], "title": "Z" * n_hits}, ms_base[1]]}
            zl_md = f"# MS\n\n```codist-milestones\n{json.dumps(zl_blk, ensure_ascii=False, separators=(',', ':'))}\n```\n"
            zl_md_chg = zl_md.replace("Z" * n_hits, ("Z" * (n_hits - 1)) + "Y", 1)
            zt1 = review_checks._text_info("milestones", zl_md, "docs/MILESTONES.draft.md")
            zt2 = review_checks._text_info("milestones", zl_md, "docs/MILESTONES.draft.md")
            zt2_chg = review_checks._text_info("milestones", zl_md_chg, "docs/MILESTONES.draft.md")
            assert zt1 is not None and zt2 is not None and zt2_chg is not None
            zln = next(i for i, l in enumerate(zt1[0], 1) if "Z" * 16 in l)
            ev_l = review_checks._norm_evidence(cr_root, ("req_refs", "REQ-01"), {"material": "docs/MILESTONES.draft.md", "line": zln, "end_line": zln, "quote": "Z" * (n_hits // 2)}, "docs/MILESTONES.draft.md", zt1, {}, {})
            assert ev_l is not None and ev_l["oid"] == ("ms", "M1")
            z_node1 = {"rev": 1, "block": zl_blk, "pin_map": {}, "upstream": {}, "tinfo": zt1}
            z_node2 = {**z_node1, "rev": 2, "tinfo": zt2}
            self.assertEqual(doc_delta.hop_objects_status(z_node1, z_node2, ("req_refs", "REQ-01"), ev_l, {"kind": "milestones"}), "ok")
            self.assertEqual(doc_delta.hop_objects_status(z_node1, {**z_node2, "tinfo": zt2_chg}, ("req_refs", "REQ-01"), ev_l, {"kind": "milestones"}), "changed")

    def test_delta_drawing_projection_is_not_source(self) -> None:
        """图纸正式 JSON 投影与正文哈希不同：合法图纸走归档正文不误拒；拿投影当候选或删归档仅剩投影均拒。"""
        root = self._fresh_root("delta_drw_proj")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs1, acs1 = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs1, acs1)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        t1 = self._make_task("T01", prd_pin, ["REQ-01"], ["AC-01"], title="task1")
        t2 = self._make_task("T02", prd_pin, ["REQ-02"], ["AC-02"], title="task2")
        raw_d1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd_pin, arch_pin, [t1, t2]))
        in_d1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d1)
        self.assertTrue(in_d1["ok"], in_d1["findings"])
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        d1_res = doc_review.run_document_review(in_d1, raw_d1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(d1_res.ok, d1_res.findings)
        self._register_drawing(root, 1, raw_d1)

        proj_raw = (root / "drawings" / "DRW-0001.rev1.json").read_bytes()
        proj_obj = json.loads(proj_raw.decode("utf-8"))
        self.assertEqual(proj_obj["schema"], drawing_registry.ARTIFACT_SCHEMA)
        self.assertNotEqual(declarations.drawing_hash({k: v for k, v in proj_obj.items() if k != "drawing_hash"}), proj_obj["drawing_hash"])

        # 1) 直接把正式 JSON 投影当受评候选 → 拒 E_REVIEW_RECORD_STALE
        proj_as_cand = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.rev1.json", proj_raw)
        self.assertFalse(proj_as_cand["ok"])
        self.assertEqual(proj_as_cand["code"], "E_REVIEW_RECORD_STALE")

        # 2) 合法 rev2 走归档正文读取路径，即使 rev1.json 是生产投影也能正常核对并继承 T01
        raw_d2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd_pin, arch_pin, [t1, {**t2, "title": "task2 v2"}]))
        in_d2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertTrue(in_d2["ok"], in_d2["findings"])
        self.assertIn(("tasks", "T01"), in_d2["inherited"])

        # 3) 删除归档正文仅剩正式 JSON 投影（R30 P1-5 / §3）：
        # 3a) 有已验直接前驱节点 d1_res（rev1 == max(prev_revs)）→ 复用节点，T01 继承、改了标题的 T02 实派且重放通过
        (root / "drawings" / "archive" / "DRW-0001.rev1.md").unlink()
        in_no_arc = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertTrue(in_no_arc["ok"], in_no_arc["findings"])
        self.assertIn(("tasks", "T01"), in_no_arc["inherited"])
        self.assertIn(("tasks", "T02"), in_no_arc["delta_current"])
        self.assertEqual(in_no_arc["delta_missing"], {})
        na_res, na_disp, na_ver = self._run_and_verify_delta(root, in_no_arc, raw_d2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertTrue(na_res.ok and na_ver["ok"], (na_res.findings, na_ver["findings"]))
        self.assertNotIn("T01", na_disp)
        self.assertIn("T02", na_disp)
        # 3b) 无前报且无归档 → 拒 E_RUBRIC_FACTS_UNREADABLE，不拿投影替代正文，delta_current=[] 且零派发
        in_no_base_noprior = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2)
        self.assertFalse(in_no_base_noprior["ok"])
        self.assertEqual(in_no_base_noprior["code"], "E_RUBRIC_FACTS_UNREADABLE")
        self.assertEqual(in_no_base_noprior["delta_current"], [])
        self.assertEqual(in_no_base_noprior["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        self.assertEqual(in_no_base_noprior["delta_missing"][("tasks", "T02")], "prior_evidence_unverifiable")
        nb_res, nb_disp, nb_ver = self._run_and_verify_delta(root, in_no_base_noprior, raw_d2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertFalse(nb_res.ok)
        self.assertEqual(nb_disp, [])
        self.assertFalse(nb_ver["ok"])
        self.assertNotIn("T01", nb_ver["coverage"]["tasks"])
        # 3c) 正本已升版后归档同 drawing_hash 异原文（"T01" → "\u005401"）：有受信 SHA（d1_res）判 stale 零派发；无受信 SHA（rev3 跨无包 rev2）不索引归档原文，落 prior_evidence_unverifiable
        tamp_arc1 = raw_d1.decode("utf-8").replace('"task_id": "T01"', '"task_id": "\\u005401"', 1).encode("utf-8")
        (root / "drawings" / "archive" / "DRW-0001.rev1.md").write_bytes(tamp_arc1)
        in_arc_clash = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertFalse(in_arc_clash["ok"])
        self.assertEqual(in_arc_clash["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_arc_clash["inherited"], {})
        ac_res, ac_disp, ac_ver = self._run_and_verify_delta(root, in_arc_clash, raw_d2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertFalse(ac_res.ok)
        self.assertEqual(ac_res.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(ac_disp, [])
        self.assertFalse(ac_ver["ok"])
        self.assertEqual(ac_ver["code"], "E_REVIEW_RECORD_STALE")
        (root / "drawings" / "archive" / "DRW-0001.rev1.md").write_bytes(raw_d1)
        self._register_drawing(root, 2, raw_d2)
        tamp_arc2 = raw_d2.decode("utf-8").replace('"task_id": "T01"', '"task_id": "\\u005401"', 1).encode("utf-8")
        (root / "drawings" / "archive" / "DRW-0001.rev2.md").write_bytes(tamp_arc2)
        raw_d3 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(3, prd_pin, arch_pin, [t1, {**t2, "title": "task2 v3"}]))
        in_d3_untrusted_arc = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d3, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertTrue(in_d3_untrusted_arc["ok"], in_d3_untrusted_arc["findings"])
        self.assertNotIn(("tasks", "T01"), in_d3_untrusted_arc["inherited"])
        self.assertEqual(in_d3_untrusted_arc["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        self.assertIn(("tasks", "T02"), in_d3_untrusted_arc["delta_current"])

        # 4) R27 P1-4：无 schema 的旧图纸注册 JSON 投影一律按投影处理，既不能作受评候选，也不能为跨图引文提供原文区间/继承依据
        lroot = self._fresh_root("delta_legacy_drw_proj")
        lp1 = self._register_prd(lroot, 1, reqs1, acs1)
        la1 = self._register_arch(lroot, 1, lp1, ["REQ-01", "REQ-02"])
        lt1 = self._make_task("T01", lp1, ["REQ-01"], ["AC-01"], title="up-task")
        lraw1 = self._write_doc(lroot, "drawings/DRW-0001.md", self._drawing_md(1, lp1, la1, [lt1], drawing_id="DRW-0001"))
        from codist import drawing_parse
        lblk1, _ = drawing_parse.parse_document(lraw1.decode("utf-8"))
        assert lblk1 is not None
        ldig1 = declarations.drawing_hash(lblk1)
        legacy_proj = json.loads(drawing_registry.artifact_bytes(lblk1).decode("utf-8"))
        legacy_proj.pop("schema", None)
        legacy_raw = (json.dumps(legacy_proj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (lroot / "drawings" / "DRW-0001.rev1.json").write_bytes(legacy_raw)
        self._write_doc(lroot, "drawings/archive/DRW-0001.rev1.md", lraw1.decode("utf-8"))
        self._write_doc(lroot, "drawings/REGISTRY.json", json.dumps({"schema": "codist/drawing-registry@1", "entries": [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": ldig1}]}, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(lroot), "drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": "DRW-0001", "rev": 1}, {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": ldig1, "json_hash": canonical.sha256_hex(legacy_raw), "prd": self._pin_ref(lp1), "task_ids": ["T01"], "milestone": "M1"}, at="2026-12-01T10:21:00+08:00")
        leg_cand = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0001.rev1.json", legacy_raw)
        self.assertFalse(leg_cand["ok"])
        self.assertEqual(leg_cand["code"], "E_REVIEW_RECORD_STALE")
        dt_dep = {**self._make_task("T01", lp1, ["REQ-01"], ["AC-01"], title="consumer1"), "depends_on": ["DRW-0001/T01"]}
        dt_chg = self._make_task("T02", lp1, ["REQ-02"], ["AC-02"], title="consumer2")
        ld2_r1 = self._write_doc(lroot, "drawings/DRW-0002.md", self._drawing_md(1, lp1, la1, [dt_dep, dt_chg], drawing_id="DRW-0002"))
        ld2_in1 = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0002.md", ld2_r1)
        self.assertTrue(ld2_in1["ok"], ld2_in1["findings"])
        up_drw_p = "drawings/DRW-0001.rev1.json"
        up_drw_ln, up_drw_q = next((ln, txt) for ln, txt in ld2_in1["upstream_excerpts"][up_drw_p] if "T01" in txt)
        def _cite_legacy_proj(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": up_drw_p, "line": up_drw_ln, "quote": up_drw_q} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"], evidence_ref="DRW-0002/T01"), "findings": []}
        ladp1, _, _ = self._doc_adapter(_cite_legacy_proj)
        ld2_res1 = doc_review.run_document_review(ld2_in1, ld2_r1, groups, self._probe_for(groups, 0), execute=ladp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:35:00+08:00")
        self.assertTrue(ld2_res1.ok, ld2_res1.findings)
        self._register_drawing(lroot, 1, ld2_r1, drawing_id="DRW-0002")
        ld2_r2 = self._write_doc(lroot, "drawings/DRW-0002.md", self._drawing_md(2, lp1, la1, [dt_dep, {**dt_chg, "title": "consumer2 v2"}], drawing_id="DRW-0002"))
        ld2_in2 = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0002.md", ld2_r2, **self._prior_args(ld2_res1, author))
        self.assertTrue(ld2_in2["ok"], ld2_in2["findings"])
        self.assertNotIn(("tasks", "T01"), ld2_in2["inherited"])
        self.assertNotIn(("tasks", "T01"), ld2_in2["delta_current"])
        self.assertEqual(ld2_in2["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        ld2_res2, ld2_disp2, ld2_ver2 = self._run_and_verify_delta(lroot, ld2_in2, ld2_r2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"], evidence_ref="DRW-0002/T01"), author)
        self.assertFalse(ld2_res2.ok)
        self.assertNotIn("T01", ld2_disp2)
        self.assertFalse(ld2_ver2["ok"])
        self.assertNotIn("T01", ld2_ver2["coverage"]["tasks"])

    def test_delta_equivalent_repin_with_valid_task_traces(self) -> None:
        """等价换钉正例同步更新顶层 prd 与任务 traces.prd 仍可继承；漏换任务 traces.prd 则拒。"""
        root = self._fresh_root("delta_repin_traces")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        prd1 = self._register_prd(root, 1, reqs1, acs1)
        arch1 = self._register_arch(root, 1, prd1, ["REQ-01", "REQ-02"])
        t1_v1 = self._make_task("T01", prd1, ["REQ-01"], ["AC-01"], title="t1")
        t2_v1 = self._make_task("T02", prd1, ["REQ-02"], ["AC-02"], title="t2")
        raw_d1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd1, arch1, [t1_v1, t2_v1]))
        in_d1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        d1_res = doc_review.run_document_review(in_d1, raw_d1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(d1_res.ok, d1_res.findings)
        self._register_drawing(root, 1, raw_d1)

        prd2 = self._register_prd(root, 2, reqs1 + [{"req_id": "REQ-99", "statement": "无关", "origin": "user", "source_refs": ["codist/demo#99"], "acceptance": ["AC-99"]}], acs1 + [{"ac_id": "AC-99", "criterion": "无关", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}])
        t1_v2 = self._make_task("T01", prd2, ["REQ-01"], ["AC-01"], title="t1")
        t2_v2 = self._make_task("T02", prd2, ["REQ-02"], ["AC-02"], title="t2 changed")
        raw_d2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [t1_v2, t2_v2]))
        in_d2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertTrue(in_d2["ok"], in_d2["findings"])
        self.assertTrue(in_d2["prior_check"]["pins_equivalent"])
        self.assertEqual(in_d1["item_digests"][("tasks", "T01")], in_d2["item_digests"][("tasks", "T01")])
        self.assertIn(("tasks", "T01"), in_d2["inherited"])
        self.assertIn(("req_refs", "REQ-01"), in_d2["inherited"])
        self.assertIn(("ac_refs", "AC-01"), in_d2["inherited"])
        self.assertNotIn(("tasks", "T02"), in_d2["inherited"])
        adp2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        d2_res = doc_review.run_document_review(in_d2, raw_d2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(d2_res.ok, d2_res.findings)
        by_key = {it["key"]: it for sh in d2_res.shards for it in sh["items"]}
        self.assertEqual(by_key["T01"]["source"], "inherited")
        self.assertEqual(by_key["T02"]["source"], "current")

        # 漏换任务 traces.prd（仍带旧 prd1）→ 拒 E_REVIEW_RECORD_STALE
        raw_mismatch = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [t1_v1, t2_v2]))
        in_mm = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_mismatch, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertFalse(in_mm["ok"])
        self.assertEqual(in_mm["code"], "E_REVIEW_RECORD_STALE")
        self.assertTrue(any(f["path"] == "/tasks/0/traces/prd" for f in in_mm["findings"]), in_mm["findings"])

        # R27 P1-2：顶层 prd.rev 为整数 2，仅将 T01 的 traces.prd.rev 写成浮点 2.0 → 必须拒 E_REVIEW_RECORD_STALE 且不得登记排除区间
        raw_float_pin = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [t1_v2, t2_v2]).replace(f'"rev": 2,\n          "hash": "{prd2["hash"]}"', f'"rev": 2.0,\n          "hash": "{prd2["hash"]}"', 1))
        self.assertIn('"rev": 2.0', raw_float_pin.decode("utf-8"))
        self.assertNotIn(("task", "T01"), review_checks._text_info("drawing", raw_float_pin.decode("utf-8"), "drawings/DRW-0001.md")[7][1])
        in_fl = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_float_pin, **self._prior_args(d1_res, author, raw=raw_d1))
        self.assertFalse(in_fl["ok"])
        self.assertEqual(in_fl["code"], "E_REVIEW_RECORD_STALE")
        self.assertTrue(any(f["path"] == "/tasks/0/traces/prd" for f in in_fl["findings"]), in_fl["findings"])
        self.assertNotIn(("tasks", "T01"), in_fl["inherited"])

        # 上游等价换钉多跳引文（R7 P2-2）：rev1 的 T01 引文指向 prd/PRD-0001.rev1.json，rev2 等价换钉到 prd2 继承 T01，rev3 从 rev2 再继承 T01 → 仍可合法通过
        uroot = self._fresh_root("delta_repin_up_cite")
        up1 = self._register_prd(uroot, 1, reqs1, acs1)
        ua1 = self._register_arch(uroot, 1, up1, ["REQ-01", "REQ-02"])
        ut1_v1 = self._make_task("T01", up1, ["REQ-01"], ["AC-01"], title="t1")
        ut2_v1 = self._make_task("T02", up1, ["REQ-02"], ["AC-02"], title="t2")
        ud1_raw = self._write_doc(uroot, "drawings/DRW-0001.md", self._drawing_md(1, up1, ua1, [ut1_v1, ut2_v1]))
        ud1_in = review_checks.document_receipt_inputs(uroot, "drawing", "drawings/DRW-0001.md", ud1_raw)
        up_prd_path = next(p for p in ud1_in["upstream_excerpts"] if "PRD-0001.rev1" in p)
        up_ln, up_q = next((ln, txt) for ln, txt in ud1_in["upstream_excerpts"][up_prd_path] if "REQ-01" in txt)
        def _up_cite_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "up-cite", "evidence": {"material": up_prd_path, "line": up_ln, "quote": up_q} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        uadp1, _, _ = self._doc_adapter(_up_cite_ans)
        ud1_res = doc_review.run_document_review(ud1_in, ud1_raw, groups, self._probe_for(groups, 0), execute=uadp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(ud1_res.ok, ud1_res.findings)
        self._register_drawing(uroot, 1, ud1_raw)
        up2 = self._register_prd(uroot, 2, reqs1 + [{"req_id": "REQ-99", "statement": "无关", "origin": "user", "source_refs": ["codist/demo#99"], "acceptance": ["AC-99"]}], acs1 + [{"ac_id": "AC-99", "criterion": "无关", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}])
        ut1_v2 = self._make_task("T01", up2, ["REQ-01"], ["AC-01"], title="t1")
        ut2_v2 = self._make_task("T02", up2, ["REQ-02"], ["AC-02"], title="t2 v2")
        ud2_raw = self._write_doc(uroot, "drawings/DRW-0001.md", self._drawing_md(2, up2, ua1, [ut1_v2, ut2_v2]))
        ud2_in = review_checks.document_receipt_inputs(uroot, "drawing", "drawings/DRW-0001.md", ud2_raw, **self._prior_args(ud1_res, author))
        self.assertTrue(ud2_in["ok"], ud2_in["findings"])
        self.assertIn(("tasks", "T01"), ud2_in["inherited"])
        uadp2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        ud2_res = doc_review.run_document_review(ud2_in, ud2_raw, groups, self._probe_for(groups, 0), execute=uadp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:40:00+08:00")
        self.assertTrue(ud2_res.ok, ud2_res.findings)
        self._register_drawing(uroot, 2, ud2_raw)
        ud3_raw = self._write_doc(uroot, "drawings/DRW-0001.md", self._drawing_md(3, up2, ua1, [ut1_v2, {**ut2_v2, "title": "t2 v3"}]))
        ud3_in = review_checks.document_receipt_inputs(uroot, "drawing", "drawings/DRW-0001.md", ud3_raw, **self._prior_args(ud2_res, author), prior_chain={1: self._chain_entry(ud1_res, author)})
        self.assertTrue(ud3_in["ok"], ud3_in["findings"])
        self.assertIn(("tasks", "T01"), ud3_in["inherited"])

        # R27 P1-1：等价换钉时 T01 消费并引用上游 REQ-01，仅把 REQ-01 关联的 AC-01.criterion 从 A 改为 \u0041（规范化切片摘要与 REQ-01 原文均相同）→ T01 必进 delta_current 且实派重审；涉及术语原文字节变化同理
        eroot = self._fresh_root("delta_repin_up_ac_esc")
        ereqs1 = [{**reqs1[0], "statement": "consume GTERM"}, reqs1[1]]
        eacs1 = [{**acs1[0], "criterion": "A"}, acs1[1]]
        egloss1 = [{"term": "GTERM", "definition": "GDEF", "writer": "host", "when": "always", "fields": "id", "empty_state": "none", "source_refs": ["codist/demo#01"]}]
        def _reg_prd_with_gloss(r_dir: Path, rev: int, rs: list[dict], acs: list[dict], gl: list[dict], repl: tuple[str, str] | None = None) -> dict:
            blk = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": rev, "requirements": rs, "acceptance": acs, "glossary": gl, "out_of_scope": []}
            dig = canonical.prd_hash(blk)
            txt = json.dumps({"schema": "codist/prd-snapshot@1", "prd_id": "PRD-0001", "revision": rev, "prd_hash": dig, "machine": blk}, ensure_ascii=False, indent=2) + "\n"
            if repl is not None:
                self.assertIn(repl[0], txt)
                txt = txt.replace(repl[0], repl[1], 1)
            self._write_doc(r_dir, f"prd/PRD-0001.rev{rev}.json", txt)
            rp = r_dir / "prd" / "REGISTRY.json"
            es = json.loads(rp.read_text(encoding="utf-8"))["entries"] if rp.exists() else []
            es = [e for e in es if e["revision"] != rev] + [{"prd_id": "PRD-0001", "revision": rev, "prd_hash": dig}]
            self._write_doc(r_dir, "prd/REGISTRY.json", json.dumps({"schema": "codist/prd-registry@1", "entries": es}, ensure_ascii=False, indent=2) + "\n")
            ts = f"2026-12-01T10:0{rev}:00+08:00"
            fixture_append(Ledger(r_dir), "prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": rev}, {"prd_id": "PRD-0001", "revision": rev, "prd_hash": dig, "digest": dig, "title": f"PRD rev{rev}", "req_count": len(rs), "ac_count": len(acs), "confirmed_by": "operator", "confirmed_at": ts}, at=ts)
            return {"kind": "prd", "id": "PRD-0001", "rev": rev, "hash": dig}
        ep1 = _reg_prd_with_gloss(eroot, 1, ereqs1, eacs1, egloss1)
        ea1 = self._register_arch(eroot, 1, ep1, ["REQ-01", "REQ-02"])
        et1_1, et2_1 = self._make_task("T01", ep1, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", ep1, ["REQ-02"], ["AC-02"], title="t2")
        ed1_raw = self._write_doc(eroot, "drawings/DRW-0001.md", self._drawing_md(1, ep1, ea1, [et1_1, et2_1]))
        ed1_in = review_checks.document_receipt_inputs(eroot, "drawing", "drawings/DRW-0001.md", ed1_raw)
        ep_path = "prd/PRD-0001.rev1.json"
        ep_ln, ep_q = next((ln, txt) for ln, txt in ed1_in["upstream_excerpts"][ep_path] if "REQ-01" in txt)
        def _e_cite_req1(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "up-req1", "evidence": {"material": ep_path, "line": ep_ln, "quote": ep_q} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        eadp1, _, _ = self._doc_adapter(_e_cite_req1)
        ed1_res = doc_review.run_document_review(ed1_in, ed1_raw, groups, self._probe_for(groups, 0), execute=eadp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(ed1_res.ok, ed1_res.findings)
        self._register_drawing(eroot, 1, ed1_raw)
        for rev_p, repl_p in ((2, ('"criterion": "A"', '"criterion": "\\u0041"')), (3, ('"definition": "GDEF"', '"definition": "\\u0047DEF"'))):
            ep_x = _reg_prd_with_gloss(eroot, rev_p, ereqs1 + [{"req_id": f"REQ-9{rev_p}", "statement": "extra", "origin": "user", "source_refs": [f"codist/demo#9{rev_p}"], "acceptance": ["AC-01"]}], eacs1, egloss1, repl=repl_p)
            ed2_raw = self._write_doc(eroot, "drawings/DRW-0001.md", self._drawing_md(2, ep_x, ea1, [self._make_task("T01", ep_x, ["REQ-01"], ["AC-01"], title="t1"), self._make_task("T02", ep_x, ["REQ-02"], ["AC-02"], title=f"t2 v{rev_p}")]))
            ed2_in = review_checks.document_receipt_inputs(eroot, "drawing", "drawings/DRW-0001.md", ed2_raw, **self._prior_args(ed1_res, author))
            self.assertTrue(ed2_in["ok"], ed2_in["findings"])
            self.assertTrue(ed2_in["prior_check"]["pins_equivalent"])
            self.assertNotIn(("tasks", "T01"), ed2_in["inherited"])
            self.assertIn(("tasks", "T01"), ed2_in["delta_current"])
            ed2_res, ed2_disp, ed2_ver = self._run_and_verify_delta(eroot, ed2_in, ed2_raw, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
            self.assertTrue(ed2_res.ok and ed2_ver["ok"], (ed2_res.findings, ed2_ver["findings"]))
            self.assertIn("T01", ed2_disp)

    def test_delta_middle_hop_changed_slice_only(self) -> None:
        """三代图纸中 T01 业务行摘要完全相同，仅中间跳消费切片（显式 PRD pin 与未定版跨图 depends_on）变化 → 均被拦截。"""
        root = self._fresh_root("delta_mid_slice")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        prd1 = self._register_prd(root, 1, reqs1, acs1)
        arch1 = self._register_arch(root, 1, prd1, ["REQ-01", "REQ-02"])
        t1_v1 = self._make_task("T01", prd1, ["REQ-01"], ["AC-01"], title="identical-biz")
        raw_d1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd1, arch1, [t1_v1]))
        in_d1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"])))
        d1_res = doc_review.run_document_review(in_d1, raw_d1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(d1_res.ok, d1_res.findings)
        self._register_drawing(root, 1, raw_d1)

        prd2 = self._register_prd(root, 2, [{**reqs1[0], "statement": "消费切片已变化"}, reqs1[1]], acs1)
        t1_v2 = self._make_task("T01", prd2, ["REQ-01"], ["AC-01"], title="identical-biz")
        raw_d2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [t1_v2]))
        in_d2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, **self._prior_args(d1_res, author, raw=raw_d1))
        # 关键前提：剥离 traces.prd 后，T01 业务行摘要在 rev1 与 rev2 严格相等
        self.assertEqual(in_d1["item_digests"][("tasks", "T01")], in_d2["item_digests"][("tasks", "T01")])
        self.assertFalse(in_d2["prior_check"]["pins_equivalent"])

        d1_sh = d1_res.receipt["evidence_shards"][0]["sha256"]
        fake_inh = {"field": "tasks", "key": "T01", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_slice_hop", "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(d1_res.report)), "receipt_sha256": d1_res.report["input"]["doc_receipt"]["sha256"], "shard_sha256": d1_sh, "artifact_rev": 1, "artifact_sha256": in_d1["artifact"]["sha256"], "item_digest": in_d1["item_digests"][("tasks", "T01")]}}
        adp2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"])))
        d2_res = doc_review.run_document_review(in_d2, raw_d2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:40:00+08:00")
        self.assertTrue(d2_res.ok, d2_res.findings)
        d2_forged_rep, d2_forged_files = self._forge_inherited_row_bundle(d2_res, ("tasks", "T01"), fake_inh)
        self._register_drawing(root, 2, raw_d2)

        raw_d3 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(3, prd2, arch1, [t1_v2]))
        in_d3 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d3, prior_report=d2_forged_rep, prior_artifact_raw=raw_d2, prior_file_reader=d2_forged_files.__getitem__, prior_trusted_exec_sha256=d2_forged_rep["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(d1_res, author, raw=raw_d1)})
        self.assertEqual(in_d1["item_digests"][("tasks", "T01")], in_d3["item_digests"][("tasks", "T01")])
        self.assertFalse(in_d3["ok"])
        self.assertEqual(in_d3["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_d3["inherited"], {})
        self.assertEqual(in_d3["delta_missing"][("tasks", "T01")], "prior_evidence_stale")
        adp3, d3_prompts, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"]), force_keys=["T01", "REQ-01", "AC-01"]))
        d3_res = doc_review.run_document_review(in_d3, raw_d3, groups, self._probe_for(groups, 0), execute=adp3.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(d3_res.ok)
        self.assertEqual(d3_res.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(len(d3_prompts), 0)
        self.assertNotIn("T01", d3_res.report["coverage"]["tasks"])

        # 未显式定版跨图 depends_on 中间跳变化 A→B→A：不按今天最新版误判等价（P1-5）
        xroot = self._fresh_root("delta_mid_xdep")
        xp1 = self._register_prd(xroot, 1, reqs1, acs1)
        xa1 = self._register_arch(xroot, 1, xp1, ["REQ-01", "REQ-02"])
        up_a = self._make_task("T01", xp1, ["REQ-01"], ["AC-01"], title="export-A")
        up_b = {**up_a, "done_when": {"evidence": ["C-01", "C-99"], "fail": []}}
        self._register_drawing(xroot, 1, self._write_doc(xroot, "drawings/DRW-0001.md", self._drawing_md(1, xp1, xa1, [up_a])), drawing_id="DRW-0001")
        dep_t = {**up_a, "depends_on": ["DRW-0001/T01"]}
        xr1 = self._write_doc(xroot, "drawings/DRW-0002.md", self._drawing_md(1, xp1, xa1, [dep_t], drawing_id="DRW-0002"))
        xin1 = review_checks.document_receipt_inputs(xroot, "drawing", "drawings/DRW-0002.md", xr1)
        xadp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref="DRW-0002/T01")))
        xres1 = doc_review.run_document_review(xin1, xr1, groups, self._probe_for(groups, 0), execute=xadp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(xres1.ok, xres1.findings)
        self._register_drawing(xroot, 1, xr1, drawing_id="DRW-0002")
        # 目标图升到 rev2 导出 B，DRW-0002 rev2 在此时注册（消费 B）；随后目标图升到 rev3 恢复导出 A
        self._register_drawing(xroot, 2, self._write_doc(xroot, "drawings/DRW-0001.md", self._drawing_md(2, xp1, xa1, [up_b])), drawing_id="DRW-0001")
        xr2 = self._write_doc(xroot, "drawings/DRW-0002.md", self._drawing_md(2, xp1, xa1, [dep_t], drawing_id="DRW-0002"))
        self._register_drawing(xroot, 2, xr2, drawing_id="DRW-0002")
        self._register_drawing(xroot, 3, self._write_doc(xroot, "drawings/DRW-0001.md", self._drawing_md(3, xp1, xa1, [up_a])), drawing_id="DRW-0001")
        xr3 = self._write_doc(xroot, "drawings/DRW-0002.md", self._drawing_md(3, xp1, xa1, [dep_t], drawing_id="DRW-0002"))
        xin3 = review_checks.document_receipt_inputs(xroot, "drawing", "drawings/DRW-0002.md", xr3, **self._prior_args(xres1, author, raw=xr1))
        self.assertTrue(xin3["ok"], xin3["findings"])
        # rev3 相对 rev2（消费 B）已经改变，进入 delta_current，不得跳到 rev1 继承
        self.assertNotIn(("tasks", "T01"), xin3["inherited"])
        self.assertIn(("tasks", "T01"), xin3["delta_current"])

        # 历史跨图 pin 不可还原（缺少 DRW-0002 rev1 注册时的目标图事件）且无前报 → 同摘要行归 delta_missing 而非 delta_current（R7 P1-3）
        uroot = self._fresh_root("delta_unver_xpin")
        up1 = self._register_prd(uroot, 1, reqs1, acs1)
        ua1 = self._register_arch(uroot, 1, up1, ["REQ-01", "REQ-02"])
        ut1 = {**self._make_task("T01", up1, ["REQ-01"], ["AC-01"], title="same-biz"), "depends_on": ["DRW-0001/T01"]}
        ur1 = self._write_doc(uroot, "drawings/DRW-0002.md", self._drawing_md(1, up1, ua1, [ut1], drawing_id="DRW-0002"))
        # 先注册 DRW-0002 rev1 再注册 DRW-0001 rev1，使历史还原找不到 DRW-0002 rev1 注册时点之前已注册的 DRW-0001
        self._register_drawing(uroot, 1, ur1, drawing_id="DRW-0002")
        self._register_drawing(uroot, 1, self._write_doc(uroot, "drawings/DRW-0001.md", self._drawing_md(1, up1, ua1, [self._make_task("T01", up1, ["REQ-01"], ["AC-01"], title="export")])), drawing_id="DRW-0001")
        ur2 = self._write_doc(uroot, "drawings/DRW-0002.md", self._drawing_md(2, up1, ua1, [ut1], drawing_id="DRW-0002"))
        uin2 = review_checks.document_receipt_inputs(uroot, "drawing", "drawings/DRW-0002.md", ur2, prior_report=None)
        self.assertTrue(uin2["ok"], uin2["findings"])
        self.assertEqual(uin2["delta_missing"][("tasks", "T01")], "prior_pins_unverifiable")
        self.assertNotIn(("tasks", "T01"), uin2["delta_current"])
        uadp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref="DRW-0002/T01"), force_keys=["T01", "REQ-01", "AC-01"]))
        ures2 = doc_review.run_document_review(uin2, ur2, groups, self._probe_for(groups, 0), execute=uadp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(ures2.ok)
        self.assertEqual(ures2.code, "E_FIELD_MISSING")
        self.assertNotIn("T01", ures2.report["coverage"]["tasks"])

        # 历史 pin 均可定位但两版目标图都缺被订阅任务 T99（missing_subscribed_item）→ 同摘要行归 prior_pins_unverifiable 而非 delta_current（R8 P1-3）
        mroot = self._fresh_root("delta_missing_sub_xpin")
        mp1 = self._register_prd(mroot, 1, reqs1, acs1)
        ma1 = self._register_arch(mroot, 1, mp1, ["REQ-01", "REQ-02"])
        self._register_drawing(mroot, 1, self._write_doc(mroot, "drawings/DRW-0001.md", self._drawing_md(1, mp1, ma1, [self._make_task("T01", mp1, ["REQ-01"], ["AC-01"], title="v1")])), drawing_id="DRW-0001")
        mt1 = {**self._make_task("T01", mp1, ["REQ-01"], ["AC-01"], title="dep-missing"), "depends_on": ["DRW-0001/T99"]}
        mr1 = self._write_doc(mroot, "drawings/DRW-0002.md", self._drawing_md(1, mp1, ma1, [mt1], drawing_id="DRW-0002"))
        self._register_drawing(mroot, 1, mr1, drawing_id="DRW-0002")
        self._register_drawing(mroot, 2, self._write_doc(mroot, "drawings/DRW-0001.md", self._drawing_md(2, mp1, ma1, [self._make_task("T01", mp1, ["REQ-01"], ["AC-01"], title="v2")])), drawing_id="DRW-0001")
        mr2 = self._write_doc(mroot, "drawings/DRW-0002.md", self._drawing_md(2, mp1, ma1, [mt1], drawing_id="DRW-0002"))
        min2 = review_checks.document_receipt_inputs(mroot, "drawing", "drawings/DRW-0002.md", mr2, prior_report=None)
        self.assertTrue(min2["ok"], min2["findings"])
        self.assertEqual(min2["delta_missing"][("tasks", "T01")], "prior_pins_unverifiable")
        self.assertNotIn(("tasks", "T01"), min2["delta_current"])
        # 较早一跳（rev1→rev2）消费切片缺订阅项 T99，而直接前驱到候选（rev2→rev3）pin 相同且等价 → 仍归 prior_pins_unverifiable 而非 prior_evidence_unverifiable（R9 P2-1）
        min1_m = review_checks.document_receipt_inputs(mroot, "drawing", "drawings/DRW-0002.md", mr1)
        # 用未注册前生成的 mr1 基线复刻：在全新 root 走完整 rev1(有包)→rev2(无包,DRW-0001 rev2)→rev3(候选,DRW-0001 rev2)
        mroot2 = self._fresh_root("delta_early_hop_pin_unv")
        mp2 = self._register_prd(mroot2, 1, reqs1, acs1)
        ma2 = self._register_arch(mroot2, 1, mp2, ["REQ-01", "REQ-02"])
        self._register_drawing(mroot2, 1, self._write_doc(mroot2, "drawings/DRW-0001.md", self._drawing_md(1, mp2, ma2, [self._make_task("T01", mp2, ["REQ-01"], ["AC-01"], title="v1")])), drawing_id="DRW-0001")
        mt2 = {**self._make_task("T01", mp2, ["REQ-01"], ["AC-01"], title="dep-missing"), "depends_on": ["DRW-0001/T99"]}
        mr2_1 = self._write_doc(mroot2, "drawings/DRW-0002.md", self._drawing_md(1, mp2, ma2, [mt2], drawing_id="DRW-0002"))
        min2_1 = review_checks.document_receipt_inputs(mroot2, "drawing", "drawings/DRW-0002.md", mr2_1)
        madp_1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref="DRW-0002/T01")))
        mres2_1 = doc_review.run_document_review(min2_1, mr2_1, groups, self._probe_for(groups, 0), execute=madp_1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(mres2_1.ok, mres2_1.findings)
        self._register_drawing(mroot2, 1, mr2_1, drawing_id="DRW-0002")
        self._register_drawing(mroot2, 2, self._write_doc(mroot2, "drawings/DRW-0001.md", self._drawing_md(2, mp2, ma2, [self._make_task("T01", mp2, ["REQ-01"], ["AC-01"], title="v2")])), drawing_id="DRW-0001")
        mr2_2 = self._write_doc(mroot2, "drawings/DRW-0002.md", self._drawing_md(2, mp2, ma2, [mt2], drawing_id="DRW-0002"))
        self._register_drawing(mroot2, 2, mr2_2, drawing_id="DRW-0002")
        mr2_3 = self._write_doc(mroot2, "drawings/DRW-0002.md", self._drawing_md(3, mp2, ma2, [mt2], drawing_id="DRW-0002"))
        min2_3 = review_checks.document_receipt_inputs(mroot2, "drawing", "drawings/DRW-0002.md", mr2_3, **self._prior_args(mres2_1, author, raw=mr2_1))
        self.assertTrue(min2_3["ok"], min2_3["findings"])
        self.assertEqual(min2_3["delta_missing"][("tasks", "T01")], "prior_pins_unverifiable")
        self.assertNotIn(("tasks", "T01"), min2_3["inherited"])

    def test_delta_prior_replay_requires_historical_facts(self) -> None:
        """历史重放需要 facts_file 且题面序列化确定性；正文引文实质改变不得继承；缺失/退化事实与补出 rubric/lines 均拒。"""
        root = self._fresh_root("delta_hist_facts")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        raw1 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1, extra_prose="PROSE-RULE: 必须校验签名"))
        in1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw1)
        # rev1 故意让 REQ-01 的引文指向 Markdown 正文句子，测试正文反转后不得仅凭机器块不变继承（P1-4）
        def prose_cite_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = []
            for k in keys:
                if k == "REQ-01":
                    ln, q = self._find_line(lines, "PROSE-RULE: 必须校验签名")
                    items.append({"key": k, "verdict": "clear", "reason": "cited prose", "evidence": {"material": path, "line": ln, "quote": q}})
                else:
                    ln, q = self._find_line(lines, k)
                    items.append({"key": k, "verdict": "clear", "reason": f"ok {k}", "evidence": {"material": path, "line": ln, "quote": q}})
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        adp1, _, _ = self._doc_adapter(prose_cite_ans)
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        prd1 = self._register_prd(root, 1, reqs1, acs1)
        arch1 = self._register_arch(root, 1, prd1, ["REQ-01", "REQ-02"])

        # 0a) S4 改判：散文区未定义，来源引文指向 Markdown 正文句子时，绝不继承、落 delta_missing[prior_evidence_unverifiable]
        raw2_prose_chg = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs1, acs1, extra_prose="PROSE-RULE: 允许跳过签名") + "\n旧版说明：PROSE-RULE: 必须校验签名\n")
        in2_pchg = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2_prose_chg, **self._prior_args(res1, author, raw=raw1))
        self.assertTrue(in2_pchg["ok"], in2_pchg["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), in2_pchg["inherited"])
        self.assertEqual(in2_pchg["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        self.assertIn(("ac_refs", "AC-01"), in2_pchg["inherited"])
        # 同时生成一份引用机器块 REQ-01 的合法 rev1 报告，供下方 impact / facts_file 重放用例使用
        adp1_obj, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        res1_obj = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1_obj.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:02:00+08:00")
        self.assertTrue(res1_obj.ok, res1_obj.findings)

        # 0a-ext1) 非 clear 前项（pass-with-notes 中 verdict="finding"）即使改了引文正文，历史重放也与生成端一致拒绝将其算为 current（R8 P1-1）
        nc_root = self._fresh_root("delta_nonclear_hist")
        nc_raw1 = self._write_doc(nc_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1, extra_prose="PROSE-RULE: 必须校验签名"))
        nc_in1 = review_checks.document_receipt_inputs(nc_root, "prd", "prd/PRD-0001.md", nc_raw1)
        def _note_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "finding" if k == "REQ-01" else "clear", "reason": "non-blocking note" if k == "REQ-01" else "ok", "evidence": {"material": path, "line": self._find_line(lines, "PROSE-RULE: 必须校验签名" if k == "REQ-01" else k)[0], "quote": self._find_line(lines, "PROSE-RULE: 必须校验签名" if k == "REQ-01" else k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": [{"id": "F-01", "severity": "P3", "status": "open", "code": "W_DOC_NOTE", "path": "/requirements/0", "message": "non-blocking note on REQ-01", "evidence": ["REQ-01"]}]}
        nc_adp1, _, _ = self._doc_adapter(_note_ans)
        nc_res1 = doc_review.run_document_review(nc_in1, nc_raw1, groups, self._probe_for(groups, 0), execute=nc_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(nc_res1.ok, nc_res1.findings)
        self.assertEqual(nc_res1.verdict, "pass-with-notes")
        nc_p1 = self._register_prd(nc_root, 1, reqs1, acs1)
        self._register_arch(nc_root, 1, nc_p1, ["REQ-01", "REQ-02"])
        nc_raw2 = self._write_doc(nc_root, "prd/PRD-0001.md", self._prd_md(2, reqs1, acs1, extra_prose="PROSE-RULE: 允许跳过签名"))
        nc_in2 = review_checks.document_receipt_inputs(nc_root, "prd", "prd/PRD-0001.md", nc_raw2, **self._prior_args(nc_res1, author))
        self.assertTrue(nc_in2["ok"], nc_in2["findings"])
        self.assertEqual(nc_in2["delta_missing"][("req_refs", "REQ-01")], "prior_item_not_clear")
        nc_fake_in2 = {**nc_in2, "delta_missing": {}, "delta_current": [("req_refs", "REQ-01")]}
        nc_drub = {"delta": {"diff": {"requirements": {"changed": []}}, "level": "仅架构完成", "exits": []}}
        nc_adp2, _, _ = self._doc_adapter(self._clear_items_ans(nc_drub))
        nc_res2 = doc_review.run_document_review(nc_fake_in2, nc_raw2, groups, self._probe_for(groups, 0), execute=nc_adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(nc_res2.ok, nc_res2.findings)
        self._register_prd(nc_root, 2, reqs1, acs1)
        nc_raw3 = self._write_doc(nc_root, "prd/PRD-0001.md", self._prd_md(3, reqs1, acs1, extra_prose="PROSE-RULE: 允许跳过签名"))
        nc_in3 = review_checks.document_receipt_inputs(nc_root, "prd", "prd/PRD-0001.md", nc_raw3, **self._prior_args(nc_res2, author), prior_chain={1: self._chain_entry(nc_res1, author)})
        self.assertFalse(nc_in3["ok"])
        self.assertEqual(nc_in3["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(nc_in3["inherited"], {})

        # 0a-ext2) 伪造 ```codist-example 围栏不被误认机器块 + 跨项机器引文不能跳过无正文中间版 rev2（R8 P1-2）
        ex_root = self._fresh_root("delta_fence_and_xslice")
        ex_prose1 = "```codist-example\nPROSE-RULE: 必须校验签名\n```"
        ex_raw1 = self._write_doc(ex_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1, extra_prose=ex_prose1))
        ex_in1 = review_checks.document_receipt_inputs(ex_root, "prd", "prd/PRD-0001.md", ex_raw1)
        ex_adp1, _, _ = self._doc_adapter(prose_cite_ans)
        ex_res1 = doc_review.run_document_review(ex_in1, ex_raw1, groups, self._probe_for(groups, 0), execute=ex_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(ex_res1.ok, ex_res1.findings)
        ex_p1 = self._register_prd(ex_root, 1, reqs1, acs1)
        self._register_arch(ex_root, 1, ex_p1, ["REQ-01", "REQ-02"])
        ex_prose2 = "```codist-example\nPROSE-RULE: 允许跳过签名\n旧版示例: PROSE-RULE: 必须校验签名\n```"
        ex_raw2 = self._write_doc(ex_root, "prd/PRD-0001.md", self._prd_md(2, reqs1, acs1, extra_prose=ex_prose2))
        ex_in2 = review_checks.document_receipt_inputs(ex_root, "prd", "prd/PRD-0001.md", ex_raw2, **self._prior_args(ex_res1, author))
        self.assertTrue(ex_in2["ok"], ex_in2["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), ex_in2["inherited"])
        # S4 改判：伪造 ```codist-example 围栏属散文区，落 delta_missing[prior_evidence_unverifiable]
        self.assertEqual(ex_in2["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 跨切片机器引文：rev1 的 REQ-01 引用机器块内 REQ-02 的 statement；rev2 无正文且改掉 REQ-02；rev3 恢复 REQ-02 → REQ-01 不得跳过 rev2 继承
        xs_root = self._fresh_root("delta_xslice_unb")
        xs_raw1 = self._write_doc(xs_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        xs_in1 = review_checks.document_receipt_inputs(xs_root, "prd", "prd/PRD-0001.md", xs_raw1)
        def _xslice_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "cited req2" if k == "REQ-01" else "ok", "evidence": {"material": path, "line": self._find_line(lines, "可变需求二" if k == "REQ-01" else k)[0], "quote": self._find_line(lines, "可变需求二" if k == "REQ-01" else k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        xs_adp1, _, _ = self._doc_adapter(_xslice_ans)
        xs_res1 = doc_review.run_document_review(xs_in1, xs_raw1, groups, self._probe_for(groups, 0), execute=xs_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(xs_res1.ok, xs_res1.findings)
        xs_p1 = self._register_prd(xs_root, 1, reqs1, acs1)
        self._register_arch(xs_root, 1, xs_p1, ["REQ-01", "REQ-02"])
        self._register_prd(xs_root, 2, [reqs1[0], {**reqs1[1], "statement": "中间版改掉"}], acs1)
        xs_raw3 = self._write_doc(xs_root, "prd/PRD-0001.md", self._prd_md(3, reqs1, acs1))
        xs_in3 = review_checks.document_receipt_inputs(xs_root, "prd", "prd/PRD-0001.md", xs_raw3, **self._prior_args(xs_res1, author))
        self.assertTrue(xs_in3["ok"], xs_in3["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), xs_in3["inherited"])
        self.assertEqual(xs_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 重复短句跨项引文（R9 P1-1）：REQ-01 与 REQ-02 都含"必须校验签名"，rev1 的 REQ-01 明确引用 REQ-02 所在行；rev2 无正文改掉 REQ-02，rev3 恢复 → REQ-01 不得继承，保持 prior_evidence_unverifiable
        dupq_root = self._fresh_root("delta_dup_quote_xitem")
        dq_reqs1 = [{**reqs1[0], "statement": "模块甲：必须校验签名"}, {**reqs1[1], "statement": "模块乙：必须校验签名"}]
        dq_raw1 = self._write_doc(dupq_root, "prd/PRD-0001.md", self._prd_md(1, dq_reqs1, acs1))
        dq_in1 = review_checks.document_receipt_inputs(dupq_root, "prd", "prd/PRD-0001.md", dq_raw1)
        def _dq_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            hits = [ln for ln, txt in sorted(lines.items()) if "必须校验签名" in txt]
            assert len(hits) == 2, hits
            items = [{"key": k, "verdict": "clear", "reason": "cited req2 dup" if k == "REQ-01" else "ok", "evidence": {"material": path, "line": hits[1], "quote": "必须校验签名"} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        dq_adp1, _, _ = self._doc_adapter(_dq_ans)
        dq_res1 = doc_review.run_document_review(dq_in1, dq_raw1, groups, self._probe_for(groups, 0), execute=dq_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(dq_res1.ok, dq_res1.findings)
        dq_p1 = self._register_prd(dupq_root, 1, dq_reqs1, acs1)
        self._register_arch(dupq_root, 1, dq_p1, ["REQ-01", "REQ-02"])
        self._register_prd(dupq_root, 2, [dq_reqs1[0], {**dq_reqs1[1], "statement": "模块乙：临时删掉"}], acs1)
        dq_raw3 = self._write_doc(dupq_root, "prd/PRD-0001.md", self._prd_md(3, dq_reqs1, acs1))
        dq_in3 = review_checks.document_receipt_inputs(dupq_root, "prd", "prd/PRD-0001.md", dq_raw3, **self._prior_args(dq_res1, author))
        self.assertTrue(dq_in3["ok"], dq_in3["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), dq_in3["inherited"])
        self.assertEqual(dq_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 单行紧凑 JSON 同行含重复短句时位置归属不可证 → 同样保留 prior_evidence_unverifiable（R9 P1-1）
        c_root = self._fresh_root("delta_compact_dup_quote")
        c_blk1 = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "requirements": dq_reqs1, "acceptance": acs1, "glossary": [], "out_of_scope": []}
        c_raw1 = self._write_doc(c_root, "prd/PRD-0001.md", f"# PRD-0001 rev1\n\n```codist-prd\n{json.dumps(c_blk1, ensure_ascii=False)}\n```\n")
        c_in1 = review_checks.document_receipt_inputs(c_root, "prd", "prd/PRD-0001.md", c_raw1)
        def _c_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_j = next(ln for ln, txt in sorted(lines.items()) if "必须校验签名" in txt)
            return {"snapshot_sha256": sha, "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_j, "quote": "必须校验签名" if k == "REQ-01" else k}} for k in keys], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        c_adp1, _, _ = self._doc_adapter(_c_ans)
        c_res1 = doc_review.run_document_review(c_in1, c_raw1, groups, self._probe_for(groups, 0), execute=c_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(c_res1.ok, c_res1.findings)
        c_p1 = self._register_prd(c_root, 1, dq_reqs1, acs1)
        self._register_arch(c_root, 1, c_p1, ["REQ-01", "REQ-02"])
        self._register_prd(c_root, 2, [dq_reqs1[0], {**dq_reqs1[1], "statement": "改掉"}], acs1)
        c_raw3 = self._write_doc(c_root, "prd/PRD-0001.md", self._prd_md(3, dq_reqs1, acs1))
        c_in3 = review_checks.document_receipt_inputs(c_root, "prd", "prd/PRD-0001.md", c_raw3, **self._prior_args(c_res1, author))
        self.assertNotIn(("req_refs", "REQ-01"), c_in3["inherited"])
        self.assertEqual(c_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 包装 .json 候选含外层诱饵 requirements 与内层 machine.requirements（R10 P1-1）：外层诱饵短句不得获 in_slice=True 跳过无正文 rev2；同对象重复键同样保留 prior_evidence_unverifiable
        w_root = self._fresh_root("delta_wrap_and_dupkey")
        w_inner1 = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "requirements": reqs1, "acceptance": acs1, "glossary": [], "out_of_scope": []}
        w_outer_decoy = {"requirements": [{**reqs1[0], "statement": "外层诱饵独有短句"}], "machine": w_inner1}
        w_raw1 = self._write_doc(w_root, "prd/PRD-0001.json", json.dumps(w_outer_decoy, ensure_ascii=False, indent=2) + "\n")
        w_ti = review_checks._text_info("prd", w_raw1.decode("utf-8"), "prd/PRD-0001.json")
        assert w_ti is not None
        ln_decoy = next(i for i, l in enumerate(w_ti[0], 1) if "外层诱饵独有短句" in l)
        ln_real = next(i for i, l in enumerate(w_ti[0], 1) if "不变需求一" in l)
        self.assertIsNone(review_checks._norm_evidence(w_root, ("req_refs", "REQ-01"), {"material": "prd/PRD-0001.json", "line": ln_decoy, "quote": "外层诱饵独有短句"}, "prd/PRD-0001.json", w_ti, {}, {}))
        self.assertEqual(review_checks._norm_evidence(w_root, ("req_refs", "REQ-01"), {"material": "prd/PRD-0001.json", "line": ln_real, "quote": "不变需求一"}, "prd/PRD-0001.json", w_ti, {}, {})["oid"], ("req", "REQ-01"))
        w_in1 = review_checks.document_receipt_inputs(w_root, "prd", "prd/PRD-0001.json", w_raw1)
        def _w_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            return {"snapshot_sha256": sha, "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_decoy, "quote": "外层诱饵独有短句"} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        w_adp1, _, _ = self._doc_adapter(_w_ans)
        w_res1 = doc_review.run_document_review(w_in1, w_raw1, groups, self._probe_for(groups, 0), execute=w_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(w_res1.ok, w_res1.findings)
        w_p1 = self._register_prd(w_root, 1, reqs1, acs1)
        self._register_arch(w_root, 1, w_p1, ["REQ-01", "REQ-02"])
        self._register_prd(w_root, 2, [reqs1[0], {**reqs1[1], "statement": "v2"}], acs1)
        w_raw3 = self._write_doc(w_root, "prd/PRD-0001.json", json.dumps({"requirements": [{**reqs1[0], "statement": "外层诱饵独有短句"}], "machine": {**w_inner1, "revision": 3}}, ensure_ascii=False, indent=2) + "\n")
        w_in3 = review_checks.document_receipt_inputs(w_root, "prd", "prd/PRD-0001.json", w_raw3, **self._prior_args(w_res1, author, raw=w_raw1))
        self.assertNotIn(("req_refs", "REQ-01"), w_in3["inherited"])
        self.assertEqual(w_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 重复 JSON 字段（前一个 statement 已被覆盖）：_slice_spans 放弃归属，保持 prior_evidence_unverifiable（R10 P1-1）
        dk_root = self._fresh_root("delta_dupkey_obj")
        dk_json1 = '{"schema":"codist/prd@2","prd_id":"PRD-0001","revision":1,"requirements":[{"req_id":"REQ-01","statement":"被覆盖诱饵句","statement":"不变需求一","origin":"user","source_refs":["codist/demo#01"],"acceptance":["AC-01"]},{"req_id":"REQ-02","statement":"可变需求二","origin":"user","source_refs":["codist/demo#02"],"acceptance":["AC-02"]}],"acceptance":' + json.dumps(acs1, ensure_ascii=False) + ',"glossary":[],"out_of_scope":[]}'
        dk_raw1 = self._write_doc(dk_root, "prd/PRD-0001.md", f"# PRD-0001 rev1\n\n```codist-prd\n{dk_json1}\n```\n")
        dk_in1 = review_checks.document_receipt_inputs(dk_root, "prd", "prd/PRD-0001.md", dk_raw1)
        def _dk_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_dk, q_dk = self._find_line(lines, "被覆盖诱饵句")
            return {"snapshot_sha256": sha, "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_dk, "quote": q_dk} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys], "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        dk_adp1, _, _ = self._doc_adapter(_dk_ans)
        dk_res1 = doc_review.run_document_review(dk_in1, dk_raw1, groups, self._probe_for(groups, 0), execute=dk_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(dk_res1.ok, dk_res1.findings)
        dk_p1 = self._register_prd(dk_root, 1, reqs1, acs1)
        self._register_arch(dk_root, 1, dk_p1, ["REQ-01", "REQ-02"])
        self._register_prd(dk_root, 2, [reqs1[0], {**reqs1[1], "statement": "v2"}], acs1)
        dk_raw3 = self._write_doc(dk_root, "prd/PRD-0001.md", f"# PRD-0001 rev3\n\n```codist-prd\n{dk_json1.replace('\"revision\":1', '\"revision\":3')}\n```\n")
        dk_in3 = review_checks.document_receipt_inputs(dk_root, "prd", "prd/PRD-0001.md", dk_raw3, **self._prior_args(dk_res1, author, raw=dk_raw1))
        self.assertNotIn(("req_refs", "REQ-01"), dk_in3["inherited"])
        self.assertEqual(dk_in3["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        # 非法 PRD 候选（requirements[0].acceptance=1）与非法 ARCH 嵌套元素（adrs[0].components=[{}]）在首次消费前返回带路径 finding 且 _text_info 不抛 TypeError（R10 P2-2 / R11 P2-2）
        bad_prd_raw = self._prd_md(1, [{**reqs1[0], "acceptance": 1}], acs1).encode("utf-8")
        self.assertIsNotNone(review_checks._text_info("prd", bad_prd_raw.decode("utf-8"), "prd/PRD-0001.md"))
        in_bad_prd = review_checks.document_receipt_inputs(self._fresh_root("bad_prd_acc"), "prd", "prd/PRD-0001.md", bad_prd_raw)
        self.assertFalse(in_bad_prd["ok"])
        self.assertEqual(in_bad_prd["code"], "E_TYPE_MISMATCH")
        self.assertTrue(any(f["path"] == "/requirements/0/acceptance" for f in in_bad_prd["findings"]), in_bad_prd["findings"])
        bad_arch_root = self._fresh_root("bad_arch_adr")
        ba_p1 = self._register_prd(bad_arch_root, 1, reqs1, acs1)
        for bad_adrs, exp_path in (([{"id": "ADR-1", "gap": "g", "decision": "d", "req_refs": ["REQ-01"], "components": [{}]}], "/adrs/0/components"), ([{"id": "ADR-1", "gap": "g", "decision": "d", "req_refs": ["REQ-01"], "components": None}], "/adrs/0/components"), ([1], "/adrs/0")):
            ba_blk = {"schema": "codist/arch@4", "arch_id": "ARCH-0001", "revision": 1, "prd": self._pin_ref(ba_p1), "layers": [{"id": "domain", "role": "domain", "definition": "p", "depends_on": [], "rejects": ["io"]}], "components": [{"id": "C", "req_refs": ["REQ-01"], "rejects": ["ui"]}], "modules": [{"id": "m", "layer": "domain", "component": "C", "status": "existing"}], "adrs": bad_adrs, "target_state": [], "technology": [], "build_buy": []}
            ba_raw = f"# ARCH\n\n```codist-arch\n{json.dumps(ba_blk, ensure_ascii=False)}\n```\n".encode("utf-8")
            ba_ti = review_checks._text_info("arch", ba_raw.decode("utf-8"), "arch/ARCH-0001.md")
            self.assertIsNotNone(ba_ti)
            assert ba_ti is not None
            self.assertEqual(ba_ti[5], {})
            in_ba = review_checks.document_receipt_inputs(bad_arch_root, "arch", "arch/ARCH-0001.md", ba_raw)
            self.assertFalse(in_ba["ok"])
            self.assertEqual(in_ba["code"], "E_TYPE_MISMATCH")
            self.assertTrue(any(f["path"] == exp_path for f in in_ba["findings"]), in_ba["findings"])
        # 跨越对象边界的第二次命中不得归属唯一对象：末行含 "statement":"rule},next"}, 引文取 "},"，后一次命中横跨右边界 → 归属返回 None
        bnd_json = '{"requirements":[{"req_id":"REQ-01",\n"statement":"rule},next"}, {"req_id":"REQ-02","statement":"other"}],"acceptance":[]}'
        bnd_ti = review_checks._text_info("prd", bnd_json, "prd/PRD-0001.json")
        assert bnd_ti is not None
        self.assertIsNone(review_checks._norm_evidence(w_root, ("req_refs", "REQ-01"), {"material": "prd/PRD-0001.json", "line": 2, "quote": "},"}, "prd/PRD-0001.json", bnd_ti, {}, {}))

        # 0a-ext3) 生成端与历史端多跳原文变化例外一致（S4）：四版图纸 rev1(A/B 两份合法 clear 包)→rev2→rev3(T01 原始字节转义变化，用 A 派 current, exec 绑 prior_source=A)→rev4(传 A 通过；传 B 或非 clear 包均拒 E_REVIEW_RECORD_STALE)
        mh_root = self._fresh_root("delta_multihop_prose_exc")
        mhp1 = self._register_prd(mh_root, 1, reqs1, acs1)
        mha1 = self._register_arch(mh_root, 1, mhp1, ["REQ-01", "REQ-02"])
        mht1 = self._make_task("T01", mhp1, ["REQ-01"], ["AC-01"], title="t1")
        mht2_1 = self._make_task("T02", mhp1, ["REQ-02"], ["AC-02"], title="t2-v1")
        mht2_2 = self._make_task("T02", mhp1, ["REQ-02"], ["AC-02"], title="t2-v2")
        mh_raw1 = self._write_doc(mh_root, "drawings/DRW-0001.md", self._drawing_md(1, mhp1, mha1, [mht1, mht2_1]))
        mh_in1 = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw1)
        def _mh_ans(pt: str, *, t1_verdict: str = "clear", tag: str = "A") -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_p, q_p = self._find_line(lines, '"title": "t1"')
            items = [{"key": k, "verdict": t1_verdict if k == "T01" else "clear", "reason": f"obj-{tag}" if k == "T01" else f"ok-{tag}", "evidence": {"material": path, "line": ln_p, "quote": q_p} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            fs = [] if t1_verdict == "clear" else [{"id": "F-T01", "severity": "P3", "status": "open", "code": "W_DOC_NOTE", "path": "/tasks/0", "message": "non-blocking note", "evidence": ["T01"]}]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": fs}
        mh_adp1, _, _ = self._doc_adapter(lambda pt: _mh_ans(pt, t1_verdict="clear", tag="A"))
        mh_res1 = doc_review.run_document_review(mh_in1, mh_raw1, groups, self._probe_for(groups, 0), execute=mh_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(mh_res1.ok, mh_res1.findings)
        mh_adp1_b, _, _ = self._doc_adapter(lambda pt: _mh_ans(pt, t1_verdict="clear", tag="B"))
        mh_res1_b = doc_review.run_document_review(mh_in1, mh_raw1, groups, self._probe_for(groups, 0), execute=mh_adp1_b.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:05:00+08:00")
        self.assertTrue(mh_res1_b.ok, mh_res1_b.findings)
        self.assertNotEqual(mh_res1.report["input"]["doc_receipt"]["sha256"], mh_res1_b.report["input"]["doc_receipt"]["sha256"])
        self._register_drawing(mh_root, 1, mh_raw1)
        mh_raw2 = self._write_doc(mh_root, "drawings/DRW-0001.md", self._drawing_md(2, mhp1, mha1, [mht1, mht2_2]))
        mh_in2 = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw2, **self._prior_args(mh_res1, author, raw=mh_raw1))
        self.assertTrue(mh_in2["ok"], mh_in2["findings"])
        mh_adp2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        mh_res2 = doc_review.run_document_review(mh_in2, mh_raw2, groups, self._probe_for(groups, 0), execute=mh_adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:15:00+08:00")
        self.assertTrue(mh_res2.ok, mh_res2.findings)
        self._register_drawing(mh_root, 2, mh_raw2)
        mht2_3 = self._make_task("T02", mhp1, ["REQ-02"], ["AC-02"], title="t2-v3")
        mh_raw3 = self._write_doc(mh_root, "drawings/DRW-0001.md", self._drawing_md(3, mhp1, mha1, [mht1, mht2_3]).replace('"title": "t1"', '"title": "\\u00741"', 1))
        mh_in3 = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw3, **self._prior_args(mh_res1, author, raw=mh_raw1), prior_chain={2: self._chain_entry(mh_res2, author, raw=mh_raw2)})
        self.assertTrue(mh_in3["ok"], mh_in3["findings"])
        self.assertIn(("tasks", "T01"), mh_in3["delta_current"])
        self.assertNotIn(("tasks", "T01"), mh_in3["inherited"])
        mh_adp3, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        mh_res3 = doc_review.run_document_review(mh_in3, mh_raw3, groups, self._probe_for(groups, 0), execute=mh_adp3.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(mh_res3.ok, mh_res3.findings)
        self.assertEqual(mh_res3.receipt["prior_source"]["artifact_rev"], 1)
        self.assertEqual(mh_res3.receipt["prior_source"]["receipt_sha256"], mh_res1.report["input"]["doc_receipt"]["sha256"])
        self._register_drawing(mh_root, 3, mh_raw3)
        mh_raw4 = self._write_doc(mh_root, "drawings/DRW-0001.md", self._drawing_md(4, mhp1, mha1, [mht1, mht2_3]).replace('"title": "t1"', '"title": "\\u00741"', 1))
        mh_in4 = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw4, **self._prior_args(mh_res3, author, raw=mh_raw3), prior_chain={1: self._chain_entry(mh_res1, author, raw=mh_raw1), 2: self._chain_entry(mh_res2, author, raw=mh_raw2)})
        self.assertTrue(mh_in4["ok"], mh_in4["findings"])
        self.assertIn(("tasks", "T01"), mh_in4["inherited"])
        # 反例1（R10 P1-2）：用同一 rev1 的另一份合法 clear 报告 B 替代实际来源 A → 拒 E_REVIEW_RECORD_STALE 且不继承
        mh_in4_swap = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw4, **self._prior_args(mh_res3, author, raw=mh_raw3), prior_chain={1: self._chain_entry(mh_res1_b, author, raw=mh_raw1), 2: self._chain_entry(mh_res2, author, raw=mh_raw2)})
        self.assertFalse(mh_in4_swap["ok"])
        self.assertEqual(mh_in4_swap["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(mh_in4_swap["inherited"], {})
        # 反例2：若 rev1 中 T01 为非 clear（verdict=finding），rev4 重放仍拒 E_REVIEW_RECORD_STALE
        mh_adp1_nc, _, _ = self._doc_adapter(lambda pt: _mh_ans(pt, t1_verdict="finding", tag="NC"))
        mh_res1_nc = doc_review.run_document_review(mh_in1, mh_raw1, groups, self._probe_for(groups, 0), execute=mh_adp1_nc.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(mh_res1_nc.ok, mh_res1_nc.findings)
        mh_in4_nc = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw4, **self._prior_args(mh_res3, author, raw=mh_raw3), prior_chain={1: self._chain_entry(mh_res1_nc, author, raw=mh_raw1), 2: self._chain_entry(mh_res2, author, raw=mh_raw2)})
        self.assertFalse(mh_in4_nc["ok"])
        self.assertEqual(mh_in4_nc["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(mh_in4_nc["inherited"], {})
        # 反例3（R11 P1-2）：rev3 的受信 exec.prior_source 绑定 rev1 的 A，将 rev3 分片中某继承行改指链上另一合法 rev2 报告 B → rev4 重放必须拒 E_REVIEW_RECORD_STALE
        iswap_root = self._fresh_root("delta_inh_row_swap")
        is_raw1 = self._write_doc(iswap_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        is_in1 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw1)
        is_adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        is_res1 = doc_review.run_document_review(is_in1, is_raw1, groups, self._probe_for(groups, 0), execute=is_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(is_res1.ok, is_res1.findings)
        is_p1 = self._register_prd(iswap_root, 1, reqs1, acs1)
        self._register_arch(iswap_root, 1, is_p1, ["REQ-01", "REQ-02"])
        is_reqs2 = [reqs1[0], {**reqs1[1], "statement": "v2"}]
        is_raw2 = self._write_doc(iswap_root, "prd/PRD-0001.md", self._prd_md(2, is_reqs2, acs1))
        is_in2 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw2, **self._prior_args(is_res1, author, raw=is_raw1))
        is_adp2, _, _ = self._doc_adapter(self._clear_items_ans({"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}))
        is_res2 = doc_review.run_document_review(is_in2, is_raw2, groups, self._probe_for(groups, 0), execute=is_adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:15:00+08:00")
        self.assertTrue(is_res2.ok, is_res2.findings)
        self._register_prd(iswap_root, 2, is_reqs2, acs1)
        is_reqs3 = [reqs1[0], {**reqs1[1], "statement": "v3"}]
        is_raw3 = self._write_doc(iswap_root, "prd/PRD-0001.md", self._prd_md(3, is_reqs3, acs1))
        # rev3 用 rev1（A）继承 REQ-01（exec.prior_source 绑定 rev1），再篡改分片把 REQ-01 的 inherited_from 改指 rev2（B）
        is_in3 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw3, **self._prior_args(is_res1, author, raw=is_raw1), prior_chain={2: self._chain_entry(is_res2, author, raw=is_raw2)})
        self.assertTrue(is_in3["ok"], is_in3["findings"])
        is_adp3, _, _ = self._doc_adapter(self._clear_items_ans({"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}))
        is_res3 = doc_review.run_document_review(is_in3, is_raw3, groups, self._probe_for(groups, 0), execute=is_adp3.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(is_res3.ok, is_res3.findings)
        swapped_req1 = {
            "field": "req_refs", "key": "REQ-01", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "swapped_to_rev2",
            "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(is_res2.report)), "receipt_sha256": is_res2.report["input"]["doc_receipt"]["sha256"], "shard_sha256": is_res2.receipt["evidence_shards"][0]["sha256"], "artifact_rev": 2, "artifact_sha256": is_in2["artifact"]["sha256"], "item_digest": is_in2["item_digests"][("req_refs", "REQ-01")]},
        }
        sw_rep3, sw_files3 = self._forge_inherited_row_bundle(is_res3, ("req_refs", "REQ-01"), swapped_req1)
        self._register_prd(iswap_root, 3, is_reqs3, acs1)
        is_raw4 = self._write_doc(iswap_root, "prd/PRD-0001.md", self._prd_md(4, is_reqs3, acs1))
        is_in4 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw4, prior_report=sw_rep3, prior_artifact_raw=is_raw3, prior_file_reader=sw_files3.__getitem__, prior_trusted_exec_sha256=sw_rep3["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(is_res1, author, raw=is_raw1), 2: self._chain_entry(is_res2, author, raw=is_raw2)})
        self.assertFalse(is_in4["ok"])
        self.assertEqual(is_in4["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(is_in4["inherited"], {})
        # 反例4（R12/R13 P1-1 & P1-2）：无前报 delta 包（无 prior_source），保留原受信 exec 摘要，分别测试保留/删除 receipt.prompt_format、R12-pre-fix(exec 含 facts_sha256 无 prompt_format) 删 receipt.prompt_format、以及首读收据/exec 暂时失败复读成功 → 直接与历史重放均拒 E_REVIEW_RECORD_STALE
        np_in2 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw2, prior_report=None)
        np_adp2, _, _ = self._doc_adapter(self._clear_items_ans({"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}))
        np_res2 = doc_review.run_document_review(np_in2, is_raw2, groups, self._probe_for(groups, 0), execute=np_adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:16:00+08:00")
        self.assertFalse(np_res2.ok)
        self.assertIn(("req_refs", "REQ-01"), np_in2["delta_missing"])
        forged_np_req1 = {
            "field": "req_refs", "key": "REQ-01", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_drop_pf",
            "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(is_res1.report)), "receipt_sha256": is_res1.report["input"]["doc_receipt"]["sha256"], "shard_sha256": is_res1.receipt["evidence_shards"][0]["sha256"], "artifact_rev": 1, "artifact_sha256": is_in1["artifact"]["sha256"], "item_digest": is_in1["item_digests"][("req_refs", "REQ-01")]},
        }
        np_rep2_base, np_files2_base = self._forge_inherited_row_bundle(np_res2, ("req_refs", "REQ-01"), forged_np_req1)
        np_sh_p = np_res2.receipt["evidence_shards"][0]["path"]
        np_sh_obj = json.loads(np_files2_base[np_sh_p].decode("utf-8"))
        for idx_it, it in enumerate(np_sh_obj["items"]):
            if it["status"] != "covered":
                np_sh_obj["items"][idx_it] = {"field": it["field"], "key": it["key"], "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_drop_pf", "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(is_res1.report)), "receipt_sha256": is_res1.report["input"]["doc_receipt"]["sha256"], "shard_sha256": is_res1.receipt["evidence_shards"][0]["sha256"], "artifact_rev": 1, "artifact_sha256": is_in1["artifact"]["sha256"], "item_digest": is_in1["item_digests"][(it["field"], it["key"])]}}
        np_sh_raw = canonical.canonical_bytes(np_sh_obj) + b"\n"
        np_rec_p = np_rep2_base["input"]["doc_receipt"]["path"]
        orig_np_exec_sha = np_res2.report["input"]["doc_receipt"]["exec_sha256"]
        for drop_pf in (False, True):
            np_rec_obj = json.loads(np_files2_base[np_rec_p].decode("utf-8"))
            if drop_pf:
                np_rec_obj.pop("prompt_format", None)
            np_rec_obj["evidence_shards"][0].update({"sha256": canonical.sha256_hex(np_sh_raw), "bytes_len": len(np_sh_raw)})
            np_rec_obj["verdict"] = "pass"
            np_rec_obj["independence"]["declared"] = True
            np_rec_raw = canonical.canonical_bytes(np_rec_obj) + b"\n"
            np_rep2_f = json.loads(json.dumps(np_rep2_base))
            np_rep2_f["conclusion"] = "pass"
            np_rep2_f["reviewer"]["independence_declared"] = True
            np_rep2_f["coverage"] = {"anchors": [], "req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"], "tasks": []}
            np_rep2_f["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(np_rec_raw), "bytes_len": len(np_rec_raw), "shards_sha256": canonical.sha256_hex(canonical.canonical_bytes([canonical.sha256_hex(np_sh_raw)]))})
            np_files2_f = {**np_files2_base, np_sh_p: np_sh_raw, np_rec_p: np_rec_raw}
            self.assertEqual(np_rep2_f["input"]["doc_receipt"]["exec_sha256"], orig_np_exec_sha)
            ver_np_direct = review_checks.verify_document_receipt(np_rep2_f, np_in2["artifact"], np_in2["scope"], file_reader=np_files2_f.__getitem__, raw=is_raw2, root=iswap_root, trusted_exec_sha256=orig_np_exec_sha, author_channel=author, verify_inherited_src=lambda _p, _s: True)
            self.assertFalse(ver_np_direct["ok"], f"drop_pf={drop_pf}")
            self.assertEqual(ver_np_direct["code"], "E_REVIEW_RECORD_STALE")
            np_in3 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw3, prior_report=np_rep2_f, prior_artifact_raw=is_raw2, prior_file_reader=np_files2_f.__getitem__, prior_trusted_exec_sha256=orig_np_exec_sha, prior_author_channel=author, prior_chain={1: self._chain_entry(is_res1, author, raw=is_raw1)})
            self.assertFalse(np_in3["ok"], f"drop_pf={drop_pf}")
            self.assertEqual(np_in3["code"], "E_REVIEW_RECORD_STALE")
            self.assertEqual(np_in3["inherited"], {})
        # R14 P1-1: 直接重放不传 expected_inherited、仅靠 verify_inherited_src 且省略 trusted_exec_sha256 时，即使包内 exec/receipt/分片全部自洽伪造同一 prior_source，也必须拒 E_REVIEW_RECORD_STALE
        np_ex_p = np_rep2_f["input"]["doc_receipt"]["exec_path"]
        fake_psrc = {"artifact_rev": 1, "report_sha256": canonical.sha256_hex(canonical.canonical_bytes(is_res1.report)), "receipt_sha256": is_res1.report["input"]["doc_receipt"]["sha256"]}
        self_ex_obj = {**json.loads(np_files2_base[np_ex_p].decode("utf-8")), "prior_source": fake_psrc}
        self_ex_raw = canonical.canonical_bytes(self_ex_obj) + b"\n"
        self_rec_obj = {**json.loads(np_files2_base[np_rec_p].decode("utf-8")), "prior_source": fake_psrc, "verdict": "pass"}
        self_rec_obj["evidence_shards"][0].update({"sha256": canonical.sha256_hex(np_sh_raw), "bytes_len": len(np_sh_raw)})
        self_rec_obj["independence"]["declared"] = True
        self_rec_raw = canonical.canonical_bytes(self_rec_obj) + b"\n"
        self_rep2 = json.loads(json.dumps(np_rep2_f))
        self_rep2["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(self_rec_raw), "bytes_len": len(self_rec_raw), "exec_sha256": canonical.sha256_hex(self_ex_raw), "exec_bytes_len": len(self_ex_raw)})
        self_files2 = {**np_files2_f, np_rec_p: self_rec_raw, np_ex_p: self_ex_raw}
        ver_self_no_tex = review_checks.verify_document_receipt(self_rep2, np_in2["artifact"], np_in2["scope"], file_reader=self_files2.__getitem__, raw=is_raw2, root=iswap_root, author_channel=author, verify_inherited_src=lambda _p, _s: True)
        self.assertFalse(ver_self_no_tex["ok"])
        self.assertEqual(ver_self_no_tex["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("REQ-01", ver_self_no_tex["coverage"]["req_refs"])
        # R15 P1-1: 关闭执行重放（require_execution=False）且无 expected_inherited 时，仅凭回调仍必须拒 E_REVIEW_RECORD_STALE 且不把伪造继承项计入 coverage
        ver_self_no_exec = review_checks.verify_document_receipt(self_rep2, np_in2["artifact"], np_in2["scope"], file_reader=self_files2.__getitem__, raw=is_raw2, require_execution=False, root=iswap_root, author_channel=author, verify_inherited_src=lambda _p, _s: True)
        self.assertFalse(ver_self_no_exec["ok"])
        self.assertEqual(ver_self_no_exec["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("REQ-01", ver_self_no_exec["coverage"]["req_refs"])
        # R13 P1-2 Part A + R14 P3-1: 用原本通过且无继承行的基线包（exec 含 facts_sha256 无 prompt_format）单测删除 receipt.prompt_format：保留时通过、删除时拒 E_REVIEW_RECORD_STALE（无其它条件代偿）
        b1_ex_p = is_res1.report["input"]["doc_receipt"]["exec_path"]
        b1_rec_p = is_res1.report["input"]["doc_receipt"]["path"]
        b1_ex_old = json.loads(is_res1.files[b1_ex_p].decode("utf-8"))
        b1_ex_old.pop("prompt_format", None)
        b1_ex_old_raw = canonical.canonical_bytes(b1_ex_old) + b"\n"
        b1_rep_ok = json.loads(json.dumps(is_res1.report))
        b1_rep_ok["input"]["doc_receipt"].update({"exec_sha256": canonical.sha256_hex(b1_ex_old_raw), "exec_bytes_len": len(b1_ex_old_raw)})
        b1_files_ok = {**is_res1.files, b1_ex_p: b1_ex_old_raw}
        ver_b1_ok = review_checks.verify_document_receipt(b1_rep_ok, is_in1["artifact"], is_in1["scope"], file_reader=b1_files_ok.__getitem__, raw=is_raw1, root=iswap_root, trusted_exec_sha256=canonical.sha256_hex(b1_ex_old_raw), author_channel=author)
        self.assertFalse(ver_b1_ok["ok"], "@1 exec 缺 prompt_format 必须拒绝")
        self.assertEqual(ver_b1_ok["code"], "E_REVIEW_RECORD_STALE")
        b1_rec_drop = json.loads(is_res1.files[b1_rec_p].decode("utf-8"))
        b1_rec_drop.pop("prompt_format", None)
        b1_rec_drop_raw = canonical.canonical_bytes(b1_rec_drop) + b"\n"
        b1_rep_drop = json.loads(json.dumps(b1_rep_ok))
        b1_rep_drop["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(b1_rec_drop_raw), "bytes_len": len(b1_rec_drop_raw)})
        b1_files_drop = {**b1_files_ok, b1_rec_p: b1_rec_drop_raw}
        ver_b1_drop = review_checks.verify_document_receipt(b1_rep_drop, is_in1["artifact"], is_in1["scope"], file_reader=b1_files_drop.__getitem__, raw=is_raw1, root=iswap_root, trusted_exec_sha256=canonical.sha256_hex(b1_ex_old_raw), author_channel=author)
        self.assertFalse(ver_b1_drop["ok"])
        self.assertEqual(ver_b1_drop["code"], "E_REVIEW_RECORD_STALE")
        # R13 P1-2 Part B + R14 P3-1: 分别单独让收据或 exec 首读失败、复读成功 → 均立即返回 E_REVIEW_RECORD_STALE 且失败对象仅被读 1 次
        for fail_target in (is_res2.report["input"]["doc_receipt"]["path"], is_res2.report["input"]["doc_receipt"]["exec_path"]):
            flaky_seen: dict[str, int] = {}
            def _flaky_reader(p: str, _tgt: str = fail_target, _seen: dict[str, int] = flaky_seen) -> bytes:
                _seen[p] = _seen.get(p, 0) + 1
                if p == _tgt and _seen[p] == 1:
                    raise OSError("transient read error")
                return is_res2.files[p]
            flaky_in3 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw3, prior_report=is_res2.report, prior_artifact_raw=is_raw2, prior_file_reader=_flaky_reader, prior_trusted_exec_sha256=is_res2.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(is_res1, author, raw=is_raw1)})
            self.assertFalse(flaky_in3["ok"], fail_target)
            self.assertEqual(flaky_in3["code"], "E_REVIEW_RECORD_STALE")
            self.assertEqual(flaky_in3["inherited"], {})
            self.assertEqual(flaky_seen.get(fail_target), 1)
        # R14 P2-1: 提供匹配前报/受信摘要/作者通道但省略 prior_file_reader → 返回 E_REVIEW_RECORD_STALE 与空 inherited，不抛 UnboundLocalError
        no_rdr_in2 = review_checks.document_receipt_inputs(iswap_root, "prd", "prd/PRD-0001.md", is_raw2, prior_report=is_res1.report, prior_artifact_raw=is_raw1, prior_file_reader=None, prior_trusted_exec_sha256=is_res1.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author)
        self.assertFalse(no_rdr_in2["ok"])
        self.assertEqual(no_rdr_in2["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(no_rdr_in2["inherited"], {})

        # 0a2) 多跳草案路径变更（drafts/r1 -> drafts/r2 -> 正式路径）：规范化引文保留本制品稳定身份，合法多跳可继承（R7 P2-2）
        mroot = self._fresh_root("delta_multihop_path")
        mraw1 = self._write_doc(mroot, "drafts/r1/PRD-0001.md", self._prd_md(1, reqs1, acs1, extra_prose="PROSE-RULE: 必须校验签名"))
        min1 = review_checks.document_receipt_inputs(mroot, "prd", "drafts/r1/PRD-0001.md", mraw1)
        self.assertTrue(min1["ok"], min1["findings"])
        madp1, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        mres1 = doc_review.run_document_review(min1, mraw1, groups, self._probe_for(groups, 0), execute=madp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(mres1.ok, mres1.findings)
        mp1 = self._register_prd(mroot, 1, reqs1, acs1)
        self._register_arch(mroot, 1, mp1, ["REQ-01", "REQ-02"])
        mreqs2 = [reqs1[0], {**reqs1[1], "statement": "v2"}]
        mraw2 = self._write_doc(mroot, "drafts/r2/PRD-0001.md", self._prd_md(2, mreqs2, acs1, extra_prose="PROSE-RULE: 必须校验签名"))
        min2 = review_checks.document_receipt_inputs(mroot, "prd", "drafts/r2/PRD-0001.md", mraw2, **self._prior_args(mres1, author))
        self.assertTrue(min2["ok"], min2["findings"])
        self.assertIn(("req_refs", "REQ-01"), min2["inherited"])
        madp2, _, _ = self._doc_adapter(self._clear_items_ans({"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}))
        mres2 = doc_review.run_document_review(min2, mraw2, groups, self._probe_for(groups, 0), execute=madp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:20:00+08:00")
        self.assertTrue(mres2.ok, mres2.findings)
        self._register_prd(mroot, 2, mreqs2, acs1)
        mraw3 = self._write_doc(mroot, "prd/PRD-0001.md", self._prd_md(3, [reqs1[0], {**reqs1[1], "statement": "v3"}], acs1, extra_prose="PROSE-RULE: 必须校验签名"))
        min3 = review_checks.document_receipt_inputs(mroot, "prd", "prd/PRD-0001.md", mraw3, **self._prior_args(mres2, author), prior_chain={1: self._chain_entry(mres1, author)})
        self.assertTrue(min3["ok"], min3["findings"])
        self.assertIn(("req_refs", "REQ-01"), min3["inherited"])
        # 中间版无正文（unbundled rev2）且 rev1 引文在正文 → 历史位置无法确认，列 prior_evidence_unverifiable，不降级查 json.dumps(blk)（R7 P1-2）
        min3_unb = review_checks.document_receipt_inputs(mroot, "prd", "prd/PRD-0001.md", mraw3, **self._prior_args(mres1, author))
        self.assertTrue(min3_unb["ok"], min3_unb["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), min3_unb["inherited"])
        self.assertEqual(min3_unb["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")

        # 0a3) 旧题面格式兼容（无 prompt_format、无 facts_sha256、pin 按 kind,id,rev,hash 插入序）重放通过；未知 prompt_format 拒 E_REVIEW_RECORD_STALE（R7 P2-5）
        leg_root = self._fresh_root("legacy_prompt_v1")
        lp1 = self._register_prd(leg_root, 1, reqs1, acs1)
        la1 = self._register_arch(leg_root, 1, lp1, ["REQ-01", "REQ-02"])
        lt1 = self._make_task("T01", lp1, ["REQ-01"], ["AC-01"], title="leg")
        lraw = self._write_doc(leg_root, "drawings/DRW-0001.md", self._drawing_md(1, lp1, la1, [lt1]))
        lin = review_checks.document_receipt_inputs(leg_root, "drawing", "drawings/DRW-0001.md", lraw)
        ladp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"])))
        lres = doc_review.run_document_review(lin, lraw, groups, self._probe_for(groups, 0), execute=ladp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(lres.ok, lres.findings)
        lrec = json.loads(json.dumps(lres.receipt))
        lrec.pop("prompt_format", None)
        cs0 = lrec["content_shards"][0]
        slm, stxt = doc_review.shard_line_maps(lraw, lrec["content_shards"])
        lsh = {**cs0, "text": stxt[cs0["index"]], "lines": sorted(slm[cs0["index"]].items())}
        leg_prompt = doc_review.build_doc_prompt(lin["artifact"], "baseline", lin["axes"]["stage"], lsh, [k for _, k in doc_review.scope_pairs(lin["scope"])], lin["pins"], lin["machine_facts"], sorted(lin["materials"]), upstream_excerpts=lin["upstream_excerpts"], sort_keys=False)
        leg_psha = canonical.sha256_hex(leg_prompt.encode("utf-8"))
        self.assertNotEqual(leg_psha, lrec["exits"][0]["prompt_sha256"])
        lrec["exits"][0]["prompt_sha256"] = leg_psha
        lrec["independence"]["reviewers"][0]["prompt_sha256"] = leg_psha
        lrec["independence"]["reviewer"]["prompt_sha256"] = leg_psha
        lex_raw = canonical.canonical_bytes({"schema": doc_review.EXEC_SCHEMA, "artifact": lrec["artifact"], "exits": lrec["exits"], "reviewers": lrec["independence"]["reviewers"]}) + b"\n"
        lrec_b = canonical.canonical_bytes(lrec) + b"\n"
        lrep = json.loads(json.dumps(lres.report))
        lrep["reviewer"]["channel"]["prompt_sha256"] = leg_psha
        lrep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(lrec_b), "bytes_len": len(lrec_b), "exec_sha256": canonical.sha256_hex(lex_raw), "exec_bytes_len": len(lex_raw)})
        lfiles = {**lres.files, lrep["input"]["doc_receipt"]["path"]: lrec_b, lrep["input"]["doc_receipt"]["exec_path"]: lex_raw}
        self.assertFalse(review_checks.verify_document_receipt(lrep, lin["artifact"], lin["scope"], file_reader=lfiles.__getitem__, raw=lraw, root=leg_root)["ok"])
        # R7 排序旧包（无 prompt_format、无 facts_sha256，但题面已按 sort_keys=True 序列化）同样兼容通过（R8 P2-6）
        r7_rec = json.loads(json.dumps(lres.receipt))
        r7_rec.pop("prompt_format", None)
        r7_ex = canonical.canonical_bytes({"schema": doc_review.EXEC_SCHEMA, "artifact": r7_rec["artifact"], "exits": r7_rec["exits"], "reviewers": r7_rec["independence"]["reviewers"]}) + b"\n"
        r7_rec_b = canonical.canonical_bytes(r7_rec) + b"\n"
        r7_rep = json.loads(json.dumps(lres.report))
        r7_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(r7_rec_b), "bytes_len": len(r7_rec_b), "exec_sha256": canonical.sha256_hex(r7_ex), "exec_bytes_len": len(r7_ex)})
        r7_files = {**lres.files, r7_rep["input"]["doc_receipt"]["path"]: r7_rec_b, r7_rep["input"]["doc_receipt"]["exec_path"]: r7_ex}
        self.assertFalse(review_checks.verify_document_receipt(r7_rep, lin["artifact"], lin["scope"], file_reader=r7_files.__getitem__, raw=lraw, root=leg_root)["ok"])
        bad_pf_rec = {**lrec, "prompt_format": "unknown-v9"}
        bad_pf_b = canonical.canonical_bytes(bad_pf_rec) + b"\n"
        bad_pf_rep = json.loads(json.dumps(lrep))
        bad_pf_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(bad_pf_b), "bytes_len": len(bad_pf_b)})
        bad_pf_ver = review_checks.verify_document_receipt(bad_pf_rep, lin["artifact"], lin["scope"], file_reader={**lfiles, bad_pf_rep["input"]["doc_receipt"]["path"]: bad_pf_b}.__getitem__, raw=lraw, root=leg_root)
        self.assertFalse(bad_pf_ver["ok"])
        self.assertEqual(bad_pf_ver["code"], "E_REVIEW_RECORD_STALE")

        # 0b) 已确认计划下含真实多键 impact 的 PRD delta 报告落包再回读（验证题面序列化按键排序确定性，P1-2）
        plan_doc = {"schema": milestones.PLAN_SCHEMA, "prd": self._pin_ref(prd1), "arch": self._pin_ref(arch1), "milestones": [{"id": "M1", "scope": "s", "after": [], "from_state": "init", "to_state": "done"}], "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M1"}}
        self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan_doc, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(arch1), "milestone_count": 1, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan_doc))}, at="2026-12-01T10:30:00+08:00")
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, [reqs1[0], {**reqs1[1], "statement": "v2"}], acs1, extra_prose="PROSE-RULE: 必须校验签名"))
        in2_imp = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(res1_obj, author, raw=raw1))
        self.assertTrue(in2_imp["ok"], in2_imp["findings"])
        self.assertTrue(in2_imp["machine_facts"].get("impact"))
        imp_rub = {"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": in2_imp["machine_facts"]["level"], "exits": ["arch_amend", "milestone_adjust"]}}
        adp2_imp, _, _ = self._doc_adapter(self._clear_items_ans(imp_rub))
        res2_imp = doc_review.run_document_review(in2_imp, raw2, groups, self._probe_for(groups, 0), execute=adp2_imp.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(res2_imp.ok, res2_imp.findings)
        # 不传 expected_facts，直接从证据包 facts_file 回读重算 prompt_sha256 必须通过
        ver2_imp = review_checks.verify_document_receipt(res2_imp.report, in2_imp["artifact"], in2_imp["scope"], file_reader=res2_imp.files.__getitem__, raw=raw2, root=root, trusted_exec_sha256=res2_imp.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author, expected_inherited=in2_imp["inherited"], expected_missing=in2_imp["delta_missing"])
        self.assertTrue(ver2_imp["ok"], ver2_imp["findings"])

        # 更早的 PRD delta 多键 impact 旧包（无 prompt_format、无 prior_source、无 facts_sha256、impact 按原始插入序 arch/milestones/drawings/implemented_code/drawing_for_req 生成）从 canonical facts_file 回读重放通过（R8 P2-6）
        p7_rec = json.loads(json.dumps(res2_imp.receipt))
        p7_rec.pop("prompt_format", None)
        p7_rec.pop("prior_source", None)
        p7_cs0 = p7_rec["content_shards"][0]
        p7_slm, p7_stxt = doc_review.shard_line_maps(raw2, p7_rec["content_shards"])
        p7_sh = {**p7_cs0, "text": p7_stxt[p7_cs0["index"]], "lines": sorted(p7_slm[p7_cs0["index"]].items())}
        p7_prompt = doc_review.build_doc_prompt(in2_imp["artifact"], "delta", in2_imp["axes"]["stage"], p7_sh, ["REQ-02"], in2_imp["pins"], in2_imp["machine_facts"], sorted(in2_imp["materials"]), upstream_excerpts=in2_imp["upstream_excerpts"], sort_keys=False)
        p7_psha = canonical.sha256_hex(p7_prompt.encode("utf-8"))
        self.assertNotEqual(p7_psha, p7_rec["exits"][0]["prompt_sha256"])
        p7_rec["exits"][0]["prompt_sha256"] = p7_psha
        p7_rec["independence"]["reviewers"][0]["prompt_sha256"] = p7_psha
        p7_rec["independence"]["reviewer"]["prompt_sha256"] = p7_psha
        p7_ex = canonical.canonical_bytes({"schema": doc_review.EXEC_SCHEMA, "artifact": p7_rec["artifact"], "exits": p7_rec["exits"], "reviewers": p7_rec["independence"]["reviewers"]}) + b"\n"
        p7_rec_b = canonical.canonical_bytes(p7_rec) + b"\n"
        p7_rep = json.loads(json.dumps(res2_imp.report))
        p7_rep["reviewer"]["channel"]["prompt_sha256"] = p7_psha
        p7_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(p7_rec_b), "bytes_len": len(p7_rec_b), "exec_sha256": canonical.sha256_hex(p7_ex), "exec_bytes_len": len(p7_ex)})
        p7_files = {**res2_imp.files, p7_rep["input"]["doc_receipt"]["path"]: p7_rec_b, p7_rep["input"]["doc_receipt"]["exec_path"]: p7_ex}
        ver_p7_imp = review_checks.verify_document_receipt(p7_rep, in2_imp["artifact"], in2_imp["scope"], file_reader=p7_files.__getitem__, raw=raw2, root=root, expected_inherited=in2_imp["inherited"], expected_missing=in2_imp["delta_missing"])
        self.assertFalse(ver_p7_imp["ok"], "@1 旧题面格式必须拒绝")
        self.assertEqual(ver_p7_imp["code"], "E_REVIEW_RECORD_STALE")

        # 更早的无版本含非空候选集 ARCH 旧包（无 prompt_format、无 expected_facts，candidates 从 canonical facts_file 回读）与 R7 排序旧包均用固定历史摘要重放通过（R9 P2-5 / P3）
        arch_leg_root = self._fresh_root("legacy_arch_cands")
        alp1 = self._register_prd(arch_leg_root, 1, reqs1, acs1)
        al_raw = self._write_doc(arch_leg_root, "arch/ARCH-0001.md", self._arch_md(1, alp1, ["REQ-01"]))
        al_in = review_checks.document_receipt_inputs(arch_leg_root, "arch", "arch/ARCH-0001.md", al_raw)
        self.assertTrue(al_in["ok"], al_in["findings"])
        self.assertTrue(al_in["machine_facts"]["candidates"])
        al_rub_base, al_lines = self._arch_rubric_payload("REQ-01")
        al_rub = {**al_rub_base, "omissions": [{"kind": c["kind"], "subject": c["subject"], "severity": "P3", "evidence": ["REQ-01"]} for c in al_in["machine_facts"]["candidates"]]}
        al_cov = {"lines": al_lines}
        al_adp, _, _ = self._doc_adapter(self._clear_items_ans(al_rub, extra_cov=al_cov))
        al_res = doc_review.run_document_review(al_in, al_raw, groups, self._probe_for(groups, 0), execute=al_adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(al_res.ok, al_res.findings)
        # 固定已知宿主摘要（不经 build_doc_prompt 自生成）：R7 排序题面 + 更早插入序题面（含非空 ARCH candidates）
        frozen_r7_arch_sha = "9d5281b2c483d2807e12f253069b3b30bd927c86107d712a0fa98c24793a5487"
        frozen_pre_r7_arch_sha = "5c9f46016c1c226fcf03d9ce82cb9bb780287d3b44285dd4a88d03e7ba0299e1"
        self.assertEqual(al_res.receipt["exits"][0]["prompt_sha256"], frozen_r7_arch_sha)
        for frozen_sha in (frozen_r7_arch_sha, frozen_pre_r7_arch_sha):
            al_rec = json.loads(json.dumps(al_res.receipt))
            al_rec.pop("prompt_format", None)
            al_rec["exits"][0]["prompt_sha256"] = frozen_sha
            al_rec["independence"]["reviewers"][0]["prompt_sha256"] = frozen_sha
            al_rec["independence"]["reviewer"]["prompt_sha256"] = frozen_sha
            al_ex = canonical.canonical_bytes({"schema": doc_review.EXEC_SCHEMA, "artifact": al_rec["artifact"], "exits": al_rec["exits"], "reviewers": al_rec["independence"]["reviewers"]}) + b"\n"
            al_rec_b = canonical.canonical_bytes(al_rec) + b"\n"
            al_rep = json.loads(json.dumps(al_res.report))
            al_rep["reviewer"]["channel"]["prompt_sha256"] = frozen_sha
            al_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(al_rec_b), "bytes_len": len(al_rec_b), "exec_sha256": canonical.sha256_hex(al_ex), "exec_bytes_len": len(al_ex)})
            al_files = {**al_res.files, al_rep["input"]["doc_receipt"]["path"]: al_rec_b, al_rep["input"]["doc_receipt"]["exec_path"]: al_ex}
            ver_al = review_checks.verify_document_receipt(al_rep, al_in["artifact"], al_in["scope"], file_reader=al_files.__getitem__, raw=al_raw, root=arch_leg_root)
            self.assertFalse(ver_al["ok"], "@1 旧题面格式必须拒绝")
            self.assertEqual(ver_al["code"], "E_REVIEW_RECORD_STALE")

        # 项摘要每节点只计算一次（R9 P2-6 / R10 P2-3）：普通 delta（2 节点=2 次）与多跳 delta（rev3 用 rev1 前报、无包 rev2 进逐跳，3 节点按 revision 各 1 次=3 次）
        orig_idig = review_checks.item_digests
        digest_revs: list[int | None] = []
        def _counted_idig(kind, blk):
            digest_revs.append(blk.get("revision") if isinstance(blk, dict) else None)
            return orig_idig(kind, blk)
        review_checks.item_digests = _counted_idig
        try:
            in2_cnt = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(res1, author, raw=raw1))
            self.assertTrue(in2_cnt["ok"], in2_cnt["findings"])
            self.assertEqual(sorted(r for r in digest_revs if r is not None), [1, 2])
            digest_revs.clear()
            mh_cnt = review_checks.document_receipt_inputs(mh_root, "drawing", "drawings/DRW-0001.md", mh_raw3, **self._prior_args(mh_res1, author, raw=mh_raw1))
            self.assertTrue(mh_cnt["ok"], mh_cnt["findings"])
            self.assertEqual(sorted(r for r in digest_revs if r is not None), [1, 2, 3])
        finally:
            review_checks.item_digests = orig_idig

        # 1) 删除前报证据包里的 facts_file → 拒 E_REVIEW_RECORD_STALE，REQ-01 列 missing
        no_facts = {k: v for k, v in res1.files.items() if k != res1.receipt["facts_file"]["path"]}
        in_nf = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(res1, author, raw=raw1, files=no_facts))
        self.assertFalse(in_nf["ok"])
        self.assertEqual(in_nf["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_nf["inherited"], {})
        self.assertEqual(in_nf["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")

        # 2) 篡改 facts_file 为空事实并重绑 receipt（不匹配当时题面且缺 omissions）→ 拒 E_REVIEW_RECORD_STALE
        bad_f = canonical.canonical_bytes({"schema": doc_review.FACTS_SCHEMA, "artifact": res1.receipt["artifact"], "facts": {}}) + b"\n"
        rec_bf = json.loads(json.dumps(res1.receipt))
        f_path = self._rebind_bundle_blob(rec_bf["facts_file"], bad_f)
        rec_bf_b = canonical.canonical_bytes(rec_bf) + b"\n"
        rep_bf = json.loads(json.dumps(res1.report))
        bf_ref = rep_bf["input"]["doc_receipt"]
        bf_path = self._rebind_bundle_blob(bf_ref, rec_bf_b)
        bf_exec = json.loads(res1.files[bf_ref["exec_path"]])
        bf_exec["facts_sha256"] = rec_bf["facts_file"]["sha256"]
        bf_exec_raw = canonical.canonical_bytes(bf_exec) + b"\n"
        bf_exec_path = self._rebind_bundle_blob(bf_ref, bf_exec_raw, prefix="exec_")
        bf_files = {**res1.files, f_path: bad_f, bf_path: rec_bf_b, bf_exec_path: bf_exec_raw}
        in_bf = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=rep_bf, prior_artifact_raw=raw1, prior_file_reader=bf_files.__getitem__, prior_trusted_exec_sha256=canonical.sha256_hex(bf_exec_raw), prior_author_channel=author)
        self.assertFalse(in_bf["ok"])
        self.assertEqual(in_bf["code"], "E_REVIEW_RECORD_STALE")

        # 3) 原答卷没有 rubric 而主报告补出 rubric → 重放拒 E_REVIEW_RECORD_STALE
        a_entry = res1.receipt["answer_files"][0]
        a_obj = json.loads(res1.files[a_entry["path"]].decode("utf-8"))
        a_obj.pop("rubric", None)
        a_raw = canonical.canonical_bytes(a_obj) + b"\n"
        a_sha = canonical.sha256_hex(a_raw)
        rec_nr = json.loads(json.dumps(res1.receipt))
        nr_answer_path = self._rebind_bundle_blob(rec_nr["answer_files"][0], a_raw)
        rec_nr["exits"][0]["answer_sha256"] = a_sha
        s_path = rec_nr["evidence_shards"][0]["path"]
        s_obj = json.loads(res1.files[s_path].decode("utf-8"))
        for row in s_obj["items"]:
            row["answer_sha256"] = a_sha
        s_raw = canonical.canonical_bytes(s_obj) + b"\n"
        nr_shard_path = self._rebind_bundle_blob(rec_nr["evidence_shards"][0], s_raw)
        ex_obj = json.loads(res1.files[res1.report["input"]["doc_receipt"]["exec_path"]])
        ex_obj["exits"] = rec_nr["exits"]
        ex_raw = canonical.canonical_bytes(ex_obj) + b"\n"
        ex_sha = canonical.sha256_hex(ex_raw)
        rec_nr_b = canonical.canonical_bytes(rec_nr) + b"\n"
        rep_nr = json.loads(json.dumps(res1.report))
        nr_ref = rep_nr["input"]["doc_receipt"]
        nr_exec_path = self._rebind_bundle_blob(nr_ref, ex_raw, prefix="exec_")
        nr_rec_path = self._rebind_bundle_blob(nr_ref, rec_nr_b)
        nr_ref["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in rec_nr["evidence_shards"]]))
        nr_files = {**res1.files, nr_answer_path: a_raw, nr_shard_path: s_raw, nr_exec_path: ex_raw, nr_rec_path: rec_nr_b}
        in_nr = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=rep_nr, prior_artifact_raw=raw1, prior_file_reader=nr_files.__getitem__, prior_trusted_exec_sha256=ex_sha, prior_author_channel=author)
        self.assertFalse(in_nr["ok"])
        self.assertEqual(in_nr["code"], "E_REVIEW_RECORD_STALE")

        # 4) ARCH 原答卷没有 coverage.lines 而主报告补出 coverage.lines → 拒 E_REVIEW_RECORD_STALE
        raw_arch = self._write_doc(root, "arch/ARCH-0001.md", self._arch_md(2, prd1, ["REQ-01", "REQ-02", "REQ-03"]))
        in_arch = review_checks.document_receipt_inputs(root, "arch", "arch/ARCH-0001.md", raw_arch)
        arch_rub, arch_lines = self._arch_rubric_payload("REQ-01")
        adp_a, _, _ = self._doc_adapter(self._clear_items_ans(arch_rub, extra_cov={"lines": arch_lines}))
        a_res = doc_review.run_document_review(in_arch, raw_arch, groups, self._probe_for(groups, 0), execute=adp_a.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertTrue(a_res.ok, a_res.findings)
        aa_entry = a_res.receipt["answer_files"][0]
        aa_obj = json.loads(a_res.files[aa_entry["path"]].decode("utf-8"))
        aa_obj.pop("coverage", None)
        aa_raw = canonical.canonical_bytes(aa_obj) + b"\n"
        aa_sha = canonical.sha256_hex(aa_raw)
        arec = json.loads(json.dumps(a_res.receipt))
        aa_path = aa_entry["path"].replace(aa_entry["sha256"], aa_sha)
        arec["answer_files"][0].update({"path": aa_path, "sha256": aa_sha, "bytes_len": len(aa_raw)})
        arec["exits"][0]["answer_sha256"] = aa_sha
        as_path = arec["evidence_shards"][0]["path"]
        as_obj = json.loads(a_res.files[as_path].decode("utf-8"))
        for row in as_obj["items"]:
            row["answer_sha256"] = aa_sha
        as_raw = canonical.canonical_bytes(as_obj) + b"\n"
        as_sha = canonical.sha256_hex(as_raw)
        as_path = as_path.replace(arec["evidence_shards"][0]["sha256"], as_sha)
        arec["evidence_shards"][0].update({"path": as_path, "sha256": as_sha, "bytes_len": len(as_raw)})
        aex_obj = json.loads(a_res.files[a_res.report["input"]["doc_receipt"]["exec_path"]])
        aex_obj["exits"] = arec["exits"]
        aex_raw = canonical.canonical_bytes(aex_obj) + b"\n"
        aex_sha = canonical.sha256_hex(aex_raw)
        arec_b = canonical.canonical_bytes(arec) + b"\n"
        arep = json.loads(json.dumps(a_res.report))
        ar_ref = arep["input"]["doc_receipt"]
        ar_sha = canonical.sha256_hex(arec_b)
        ar_path = ar_ref["path"].replace(ar_ref["sha256"], ar_sha)
        aex_path = ar_ref["exec_path"].replace(ar_ref["exec_sha256"], aex_sha)
        ar_ref.update({"path": ar_path, "sha256": ar_sha, "bytes_len": len(arec_b), "exec_path": aex_path, "exec_sha256": aex_sha, "exec_bytes_len": len(aex_raw), "shards_sha256": canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in arec["evidence_shards"]]))})
        afiles = {**a_res.files, aa_path: aa_raw, as_path: as_raw, aex_path: aex_raw, ar_path: arec_b}
        ver_arch = review_checks.verify_document_receipt(arep, in_arch["artifact"], in_arch["scope"], file_reader=afiles.__getitem__, raw=raw_arch, root=root, trusted_exec_sha256=aex_sha, author_channel=author)
        self.assertFalse(ver_arch["ok"])
        self.assertEqual(ver_arch["code"], "E_REVIEW_RECORD_STALE")
        self.assertTrue(any(f["path"] == "/coverage/lines" for f in ver_arch["findings"]), ver_arch["findings"])

    def test_delta_rebound_bundle_needs_trusted_execution(self) -> None:
        """缺少宿主受信事实、同改所有副本、同 worker 双方自报独立均拒 E_REVIEW_RECORD_STALE 且未改行列 missing。"""
        root = self._fresh_root("delta_rebound")
        groups, author, at = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}, "2026-12-01T12:00:00+08:00"
        reqs1, acs1 = self._sample_reqs_acs()
        raw1 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        in1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        trusted_exec_sha = res1.report["input"]["doc_receipt"]["exec_sha256"]
        prd1 = self._register_prd(root, 1, reqs1, acs1)
        self._register_arch(root, 1, prd1, ["REQ-01", "REQ-02"])
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, [reqs1[0], {**reqs1[1], "statement": "v2"}], acs1))

        # 0) 省略 prior_trusted_exec_sha256 或省略 prior_author_channel → 绝不授予继承资格（P1-1）
        in_no_exec = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=res1.report, prior_artifact_raw=raw1, prior_file_reader=res1.files.__getitem__, prior_author_channel=author)
        self.assertFalse(in_no_exec["ok"])
        self.assertEqual(in_no_exec["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_no_exec["inherited"], {})
        self.assertEqual(in_no_exec["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        in_no_auth = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=res1.report, prior_artifact_raw=raw1, prior_file_reader=res1.files.__getitem__, prior_trusted_exec_sha256=trusted_exec_sha)
        self.assertFalse(in_no_auth["ok"])
        self.assertEqual(in_no_auth["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_no_auth["inherited"], {})
        self.assertEqual(in_no_auth["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")

        # 1) 全副本同时重绑（改答卷 reason + answer_sha256 + shard + exec + receipt + report），但宿主有受信 exec SHA → 拒 E_REVIEW_RECORD_STALE
        a_entry = res1.receipt["answer_files"][0]
        a_obj = json.loads(res1.files[a_entry["path"]].decode("utf-8"))
        a_obj["items"][0]["reason"] = "rebound-forged-reason"
        a_raw = canonical.canonical_bytes(a_obj) + b"\n"
        a_sha = canonical.sha256_hex(a_raw)
        rb_rec = json.loads(json.dumps(res1.receipt))
        rb_rec["answer_files"][0].update({"sha256": a_sha, "bytes_len": len(a_raw)})
        rb_rec["exits"][0]["answer_sha256"] = a_sha
        s_path = rb_rec["evidence_shards"][0]["path"]
        s_obj = json.loads(res1.files[s_path].decode("utf-8"))
        for row in s_obj["items"]:
            row["answer_sha256"] = a_sha
            if row["key"] == a_obj["items"][0]["key"]:
                row["reason"] = "rebound-forged-reason"
        s_raw = canonical.canonical_bytes(s_obj) + b"\n"
        rb_rec["evidence_shards"][0].update({"sha256": canonical.sha256_hex(s_raw), "bytes_len": len(s_raw)})
        rb_ex = canonical.canonical_bytes({"schema": doc_review.EXEC_SCHEMA, "artifact": rb_rec["artifact"], "facts_sha256": rb_rec["facts_file"]["sha256"], "exits": rb_rec["exits"], "reviewers": rb_rec["independence"]["reviewers"]}) + b"\n"
        rb_rec_b = canonical.canonical_bytes(rb_rec) + b"\n"
        rb_rep = json.loads(json.dumps(res1.report))
        r_path, e_path = rb_rep["input"]["doc_receipt"]["path"], rb_rep["input"]["doc_receipt"]["exec_path"]
        rb_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(rb_rec_b), "bytes_len": len(rb_rec_b), "exec_sha256": canonical.sha256_hex(rb_ex), "exec_bytes_len": len(rb_ex), "shards_sha256": canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in rb_rec["evidence_shards"]]))})
        rb_files = {**res1.files, a_entry["path"]: a_raw, s_path: s_raw, e_path: rb_ex, r_path: rb_rec_b}
        in_rb = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=rb_rep, prior_artifact_raw=raw1, prior_file_reader=rb_files.__getitem__, prior_trusted_exec_sha256=trusted_exec_sha, prior_author_channel=author)
        self.assertFalse(in_rb["ok"])
        self.assertEqual(in_rb["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_rb["inherited"], {})
        self.assertEqual(in_rb["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")

        # 2) 同 worker 通道跑出的前报，篡改双方 report + receipt 均自报 independence_declared=True：无论传入还是省略 author_channel 均拒
        same_author = {"provider": groups[0]["provider"], "model": groups[0]["model"]}
        adp_same, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        same_res = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp_same.execute, request=channel_adapter.ExecRequest, author_channel=same_author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(same_res.ok, same_res.findings)
        self.assertFalse(same_res.report["reviewer"]["independence_declared"])
        spoof_rec = json.loads(json.dumps(same_res.receipt))
        spoof_rec["independence"]["declared"] = True
        spoof_rec_b = canonical.canonical_bytes(spoof_rec) + b"\n"
        spoof_rep = json.loads(json.dumps(same_res.report))
        spoof_rep["reviewer"]["independence_declared"] = True
        sr_path = spoof_rep["input"]["doc_receipt"]["path"]
        spoof_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(spoof_rec_b), "bytes_len": len(spoof_rec_b)})
        spoof_files = {**same_res.files, sr_path: spoof_rec_b}
        in_same_omit = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=spoof_rep, prior_artifact_raw=raw1, prior_file_reader=spoof_files.__getitem__, prior_trusted_exec_sha256=same_res.report["input"]["doc_receipt"]["exec_sha256"])
        self.assertFalse(in_same_omit["ok"])
        self.assertEqual(in_same_omit["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_same_omit["inherited"], {})
        self.assertEqual(in_same_omit["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        in_same = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=spoof_rep, prior_artifact_raw=raw1, prior_file_reader=spoof_files.__getitem__, prior_trusted_exec_sha256=same_res.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=same_author)
        self.assertFalse(in_same["ok"])
        self.assertEqual(in_same["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_same["inherited"], {})
        self.assertEqual(in_same["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_stale")
        delta_rub = {"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}
        adp_s2, _, _ = self._doc_adapter(self._clear_items_ans(delta_rub, force_keys=["REQ-01", "REQ-02", "AC-01", "AC-02"]))
        s2_res = doc_review.run_document_review(in_same, raw2, groups, self._probe_for(groups, 0), execute=adp_s2.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(s2_res.ok)
        self.assertEqual(s2_res.code, "E_REVIEW_RECORD_STALE")
        self.assertNotIn("REQ-01", s2_res.report["coverage"]["req_refs"])

    def _run_and_verify_delta(
        self, root: Path, in_obj: dict, raw_b: bytes, rub: dict, author: dict, *,
        max_prompt_bytes: int = doc_review.DEFAULT_PROMPT_BYTES,
    ) -> tuple[doc_review.DocReviewResult, list[str], dict]:
        groups, dispatched = self._groups()[:1], []
        def _ans(pt: str) -> dict:
            _, _, keys, _ = self._parse_prompt_meta(pt)
            dispatched.extend(keys)
            return self._clear_items_ans(rub)(pt)
        adp, _, _ = self._doc_adapter(_ans)
        res = doc_review.run_document_review(in_obj, raw_b, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:00:00+08:00", max_prompt_bytes=max_prompt_bytes)
        ver = review_checks.verify_document_receipt(res.report, in_obj["artifact"], in_obj["scope"], file_reader=res.files.__getitem__, raw=raw_b, root=root, expected_inherited=in_obj["inherited"], expected_missing=in_obj["delta_missing"], trusted_exec_sha256=res.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)
        return res, dispatched, ver

    def test_delta_object_identity_and_raw_bytes(self) -> None:
        """S4 端到端：相邻 T01/T02 的 [] 不可互代、CR→CRLF 证变、上游 U+2028 继承、重复 id/外层逗号不可核、traces.prd 引文控制。"""
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs_b, acs_b = self._sample_reqs_acs()

        # 1) 相邻 T01/T02 独立行 []：rev2 交换顺序且改 T01 为 [ ] → T01 进 delta_current 且实派；仅换顺序未改 T01 → T01 继承不派
        r1 = self._fresh_root("s4_adj_empty_arr")
        p1 = self._register_prd(r1, 1, reqs_b, acs_b)
        a1 = self._register_arch(r1, 1, p1, ["REQ-01", "REQ-02"])
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="t1")
        t2 = self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="t2")
        md1 = self._drawing_md(1, p1, a1, [t1, t2]).replace('"depends_on": []', '"depends_on":\n[]')
        raw1 = self._write_doc(r1, "drawings/DRW-0001.md", md1)
        in1 = review_checks.document_receipt_inputs(r1, "drawing", "drawings/DRW-0001.md", raw1)
        def _cite_t1_arr(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_arr = next(ln for ln, txt in sorted(lines.items()) if txt.strip() == "[],")
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_arr, "quote": "[]"} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        adp1, _, _ = self._doc_adapter(_cite_t1_arr)
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:00:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(r1, 1, raw1)
        # 1a) 反例：调换 T02/T01 顺序并仅改 T01 的 [] → [ ]（摘要不变、T02 占旧行 []）
        md2_chg = self._drawing_md(2, p1, a1, [{**t2, "title": "t2_v2"}, t1]).replace('"depends_on": []', '"depends_on":\n[]')
        idx_t1_arr = md2_chg.rfind('"depends_on":\n[]')
        md2_chg = md2_chg[:idx_t1_arr] + '"depends_on":\n[ ]' + md2_chg[idx_t1_arr + len('"depends_on":\n[]'):]
        raw2_chg = self._write_doc(r1, "drawings/DRW-0001.md", md2_chg)
        in2_chg = review_checks.document_receipt_inputs(r1, "drawing", "drawings/DRW-0001.md", raw2_chg, **self._prior_args(res1, author))
        self.assertTrue(in2_chg["ok"], in2_chg["findings"])
        self.assertEqual(in2_chg["item_digests"][("tasks", "T01")], in1["item_digests"][("tasks", "T01")])
        self.assertNotIn(("tasks", "T01"), in2_chg["inherited"])
        self.assertIn(("tasks", "T01"), in2_chg["delta_current"])
        self.assertEqual(in2_chg["delta_missing"], {})
        res2_chg, disp2_chg, ver2_chg = self._run_and_verify_delta(r1, in2_chg, raw2_chg, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertTrue(res2_chg.ok and ver2_chg["ok"], (res2_chg.findings, ver2_chg["findings"]))
        self.assertIn("T01", disp2_chg)
        # 1b) 正例：调换 T02/T01 顺序但不改 T01 原始字节 → T01 合法继承且不派发
        md2_keep = self._drawing_md(2, p1, a1, [{**t2, "title": "t2_v3"}, t1]).replace('"depends_on": []', '"depends_on":\n[]')
        raw2_keep = self._write_doc(r1, "drawings/DRW-0001.md", md2_keep)
        in2_keep = review_checks.document_receipt_inputs(r1, "drawing", "drawings/DRW-0001.md", raw2_keep, **self._prior_args(res1, author))
        self.assertTrue(in2_keep["ok"], in2_keep["findings"])
        self.assertIn(("tasks", "T01"), in2_keep["inherited"])
        self.assertNotIn(("tasks", "T01"), in2_keep["delta_current"])
        res2_keep, disp2_keep, ver2_keep = self._run_and_verify_delta(r1, in2_keep, raw2_keep, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertTrue(res2_keep.ok and ver2_keep["ok"], (res2_keep.findings, ver2_keep["findings"]))
        self.assertNotIn("T01", disp2_keep)
        self.assertIn("T02", disp2_keep)

        # 2) CR → CRLF 证变（引文以换行结尾）+ 上游 U+2028 跨行引文未变合法继承
        r2 = self._fresh_root("s4_cr_crlf_u2028")
        u_req1 = {**reqs_b[0], "statement": "REQ-01-A\u2028REQ-01-B"}
        p2_1 = self._register_prd(r2, 1, [u_req1, reqs_b[1]], acs_b)
        a2_1 = self._register_arch(r2, 1, p2_1, ["REQ-01", "REQ-02"])
        dt1 = self._make_task("T01", p2_1, ["REQ-01"], ["AC-01"], title="Q")
        dt2 = self._make_task("T02", p2_1, ["REQ-02"], ["AC-02"], title="t2")
        cr_md1 = self._drawing_md(1, p2_1, a2_1, [dt1, dt2]).replace('"title": "Q",\n      "kind": "build"', '"title": "Q",\r      "kind": "build"', 1)
        cr_raw1 = self._write_doc(r2, "drawings/DRW-0001.md", cr_md1)
        cr_in1 = review_checks.document_receipt_inputs(r2, "drawing", "drawings/DRW-0001.md", cr_raw1)
        up_p1 = "prd/PRD-0001.rev1.json"
        up_ln_a = next(ln for ln, txt in cr_in1["upstream_excerpts"][up_p1] if "REQ-01-A" in txt)
        def _cr_u28_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_q = next(ln for ln, txt in sorted(lines.items()) if '"title": "Q",' in txt)
            items = []
            for k in keys:
                if k == "T01":
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_q, "end_line": ln_q + 1, "quote": 'Q",\n'}})
                elif k == "REQ-01":
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": up_p1, "line": up_ln_a, "end_line": up_ln_a + 1, "quote": "REQ-01-A\nREQ-01-B"}})
                else:
                    ln_k, q_k = self._find_line(lines, k)
                    items.append({"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_k, "quote": q_k}})
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        adp_cr1, _, _ = self._doc_adapter(_cr_u28_ans)
        res_cr1 = doc_review.run_document_review(cr_in1, cr_raw1, groups, self._probe_for(groups, 0), execute=adp_cr1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:05:00+08:00")
        self.assertTrue(res_cr1.ok, res_cr1.findings)
        self._register_drawing(r2, 1, cr_raw1)
        # 2a) CR → CRLF：T01 进 delta_current 且实派；上游 U+2028 引文（REQ-01）在仅换等价 PRD rev2 且保持 T01 裸 CR 时合法继承
        cr_md2 = self._drawing_md(2, p2_1, a2_1, [dt1, {**dt2, "title": "t2_v2"}]).replace('"title": "Q",\n      "kind": "build"', '"title": "Q",\r\n      "kind": "build"', 1)
        cr_raw2 = self._write_doc(r2, "drawings/DRW-0001.md", cr_md2)
        cr_in2 = review_checks.document_receipt_inputs(r2, "drawing", "drawings/DRW-0001.md", cr_raw2, **self._prior_args(res_cr1, author))
        self.assertTrue(cr_in2["ok"], cr_in2["findings"])
        self.assertIn(("tasks", "T01"), cr_in2["delta_current"])
        self.assertNotIn(("tasks", "T01"), cr_in2["inherited"])
        res_cr2, disp_cr2, ver_cr2 = self._run_and_verify_delta(r2, cr_in2, cr_raw2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertTrue(res_cr2.ok and ver_cr2["ok"], (res_cr2.findings, ver_cr2["findings"]))
        self.assertIn("T01", disp_cr2)
        # 2b) 保留 T01 裸 CR + 上游等价 PRD rev2（REQ-01 含 U+2028 未动）→ T01 与 REQ-01 均合法继承且不派发
        p2_2 = self._register_prd(r2, 2, [u_req1, reqs_b[1], {"req_id": "REQ-99", "statement": "tail", "origin": "user", "source_refs": ["codist/x#99"], "acceptance": ["AC-01"]}], acs_b)
        cr_md2_ok = self._drawing_md(2, p2_2, a2_1, [self._make_task("T01", p2_2, ["REQ-01"], ["AC-01"], title="Q"), self._make_task("T02", p2_2, ["REQ-02"], ["AC-02"], title="t2_v3")]).replace('"title": "Q",\n      "kind": "build"', '"title": "Q",\r      "kind": "build"', 1)
        cr_raw2_ok = self._write_doc(r2, "drawings/DRW-0001.md", cr_md2_ok)
        cr_in2_ok = review_checks.document_receipt_inputs(r2, "drawing", "drawings/DRW-0001.md", cr_raw2_ok, **self._prior_args(res_cr1, author))
        self.assertTrue(cr_in2_ok["ok"], cr_in2_ok["findings"])
        self.assertIn(("tasks", "T01"), cr_in2_ok["inherited"])
        self.assertIn(("req_refs", "REQ-01"), cr_in2_ok["inherited"])
        res_cr2_ok, disp_cr2_ok, ver_cr2_ok = self._run_and_verify_delta(r2, cr_in2_ok, cr_raw2_ok, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertTrue(res_cr2_ok.ok and ver_cr2_ok["ok"], (res_cr2_ok.findings, ver_cr2_ok["findings"]))
        self.assertNotIn("T01", disp_cr2_ok)
        self.assertNotIn("REQ-01", disp_cr2_ok)

        # 3) 重复 id 与外层逗号 alpha"},：均落 delta_missing[prior_evidence_unverifiable] 且不派发
        r3 = self._fresh_root("s4_dupid_comma")
        p3 = self._register_prd(r3, 1, reqs_b, acs_b)
        a3 = self._register_arch(r3, 1, p3, ["REQ-01", "REQ-02"])
        ms3 = [
            {"id": "M1", "title": "m1", "after": [], "from_state": "init", "req_refs": ["REQ-01"], "to_state": "alpha"},
            {"id": "M2", "title": "m2", "after": ["M1"], "from_state": "alpha", "req_refs": ["REQ-02"], "to_state": "m2_done"},
        ]
        j3 = json.dumps({"schema": milestones.SCHEMA, "prd": self._pin_ref(p3), "arch": self._pin_ref(a3), "milestones": ms3}, ensure_ascii=False, separators=(",", ":"))
        raw3_1 = self._write_doc(r3, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{j3}\n```\n")
        in3_1 = review_checks.document_receipt_inputs(r3, "milestones", "docs/MILESTONES.draft.md", raw3_1)
        def _ms_q(q_r1: str):
            def _ans(pt: str) -> dict:
                path, sha, keys, lines = self._parse_prompt_meta(pt)
                ln_h = next(ln for ln, txt in sorted(lines.items()) if q_r1 in txt)
                items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_h, "quote": q_r1} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
                return {"snapshot_sha256": sha, "items": items, "rubric": self._milestones_baseline_rubric("REQ-01"), "findings": []}
            return _ans
        adp3_c, _, _ = self._doc_adapter(_ms_q('alpha"},'))
        res3_comma = doc_review.run_document_review(in3_1, raw3_1, groups, self._probe_for(groups, 0), execute=adp3_c.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:10:00+08:00")
        self.assertTrue(res3_comma.ok, res3_comma.findings)
        adp3_ok, _, _ = self._doc_adapter(_ms_q('"alpha"'))
        res3_clean = doc_review.run_document_review(in3_1, raw3_1, groups, self._probe_for(groups, 0), execute=adp3_ok.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:11:00+08:00")
        self.assertTrue(res3_clean.ok, res3_clean.findings)
        pl3 = milestones.plan_document(in3_1["block"])
        self._write_doc(r3, "docs/plan.milestones.json", json.dumps(pl3, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(r3), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(a3), "milestone_count": 2, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(pl3))}, at="2026-12-03T15:12:00+08:00")
        raw3_2_clean = self._write_doc(r3, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{j3.replace('m2_done', 'm2_v2', 1)}\n```\n")
        in3_comma = review_checks.document_receipt_inputs(r3, "milestones", "docs/MILESTONES.draft.md", raw3_2_clean, **self._prior_args(res3_comma, author))
        self.assertEqual(in3_comma["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        self.assertNotIn(("req_refs", "REQ-01"), in3_comma["delta_current"])
        res3_cm, disp3_cm, ver3_cm = self._run_and_verify_delta(r3, in3_comma, raw3_2_clean, {"milestone": {"delta": {"to_state": "m2_v2", "drawing_advice": []}}}, author)
        self.assertFalse(res3_cm.ok)
        self.assertNotIn("REQ-01", disp3_cm)
        self.assertFalse(ver3_cm["ok"])
        self.assertEqual(ver3_cm["code"], "E_FIELD_MISSING")
        self.assertNotIn("REQ-01", ver3_cm["coverage"]["req_refs"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and "REQ-01" in f["message"] for f in ver3_cm["findings"]), ver3_cm["findings"])
        raw3_2_dup = self._write_doc(r3, "docs/MILESTONES.draft.md", f"# MS\n\n```codist-milestones\n{j3.replace('\"id\":\"M2\"', '\"id\":\"M2\",\"id\":\"M2\"', 1).replace('m2_done', 'm2_v2', 1)}\n```\n")
        in3_dup = review_checks.document_receipt_inputs(r3, "milestones", "docs/MILESTONES.draft.md", raw3_2_dup, **self._prior_args(res3_clean, author))
        self.assertEqual(in3_dup["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        res3_dp, disp3_dp, ver3_dp = self._run_and_verify_delta(r3, in3_dup, raw3_2_dup, {"milestone": {"delta": {"to_state": "m2_v2", "drawing_advice": []}}}, author)
        self.assertFalse(res3_dp.ok)
        self.assertNotIn("REQ-01", disp3_dp)
        self.assertFalse(ver3_dp["ok"])
        self.assertEqual(ver3_dp["code"], "E_FIELD_MISSING")
        self.assertNotIn("REQ-01", ver3_dp["coverage"]["req_refs"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and "REQ-01" in f["message"] for f in ver3_dp["findings"]), ver3_dp["findings"])

        # 4) traces.prd 等价换钉：未引用 traces.prd 的 T01 继承，引用了 traces.prd 的 T02 改判 delta_current 并实派
        r4 = self._fresh_root("s4_traces_prd_cite")
        p4_1 = self._register_prd(r4, 1, reqs_b, acs_b)
        a4_1 = self._register_arch(r4, 1, p4_1, ["REQ-01", "REQ-02"])
        rt1_1 = self._make_task("T01", p4_1, ["REQ-01"], ["AC-01"], title="stay1")
        rt2_1 = self._make_task("T02", p4_1, ["REQ-02"], ["AC-02"], title="stay2")
        r4_raw1 = self._write_doc(r4, "drawings/DRW-0001.md", self._drawing_md(1, p4_1, a4_1, [rt1_1, rt2_1]))
        r4_in1 = review_checks.document_receipt_inputs(r4, "drawing", "drawings/DRW-0001.md", r4_raw1)
        def _cite_pin_for_t2(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            t2_start = next(ln for ln, txt in sorted(lines.items()) if '"task_id": "T02"' in txt)
            ln_prd_hash = next(ln for ln, txt in sorted(lines.items()) if ln > t2_start and p4_1["hash"] in txt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_prd_hash, "quote": p4_1["hash"]} if k == "T02" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), "findings": []}
        adp4_1, _, _ = self._doc_adapter(_cite_pin_for_t2)
        res4_1 = doc_review.run_document_review(r4_in1, r4_raw1, groups, self._probe_for(groups, 0), execute=adp4_1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:15:00+08:00")
        self.assertTrue(res4_1.ok, res4_1.findings)
        self._register_drawing(r4, 1, r4_raw1)
        p4_2 = self._register_prd(r4, 2, [*reqs_b, {"req_id": "REQ-99", "statement": "extra", "origin": "user", "source_refs": ["codist/x#99"], "acceptance": ["AC-01"]}], acs_b)
        r4_raw2 = self._write_doc(r4, "drawings/DRW-0001.md", self._drawing_md(2, p4_2, a4_1, [self._make_task("T01", p4_2, ["REQ-01"], ["AC-01"], title="stay1"), self._make_task("T02", p4_2, ["REQ-02"], ["AC-02"], title="stay2")]))
        r4_in2 = review_checks.document_receipt_inputs(r4, "drawing", "drawings/DRW-0001.md", r4_raw2, **self._prior_args(res4_1, author))
        self.assertTrue(r4_in2["ok"], r4_in2["findings"])
        self.assertIn(("tasks", "T01"), r4_in2["inherited"])
        self.assertIn(("tasks", "T02"), r4_in2["delta_current"])
        self.assertNotIn(("tasks", "T02"), r4_in2["inherited"])
        res4_2, disp4_2, ver4_2 = self._run_and_verify_delta(r4, r4_in2, r4_raw2, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertTrue(res4_2.ok and ver4_2["ok"], (res4_2.findings, ver4_2["findings"]))
        self.assertNotIn("T01", disp4_2)
        self.assertIn("T02", disp4_2)

    def test_delta_object_chain_gap_precedes_later_difference(self) -> None:
        """S4 端到端：缺中间原文不可被 rev1/rev3 差异覆盖；中间跳变化后恢复记链缺口；篡改快照与执行 SHA 均拒 stale。"""
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs_b, acs_b = self._sample_reqs_acs()

        # 1) R24 P1-3：PRD rev1 QMARK → rev2 无原文仅注册摘要 → rev3 \u0051MARK；缺 rev2 原文必落 prior_evidence_unverifiable，补 rev2 后才进 delta_current
        root = self._fresh_root("s4_chain_gap_precedes")
        reqs1 = [{**reqs_b[0], "statement": "QMARK"}, reqs_b[1]]
        raw1 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs_b))
        in1 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw1)
        def _qmark_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            ln_q = next(ln for ln, txt in sorted(lines.items()) if "QMARK" in txt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": path, "line": ln_q, "quote": "QMARK"} if k == "REQ-01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": self._prd_baseline_rubric("REQ-01"), "findings": []}
        adp1, _, _ = self._doc_adapter(_qmark_ans)
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:20:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        p1 = self._register_prd(root, 1, reqs1, acs_b)
        self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        reqs2 = [reqs1[0], {**reqs1[1], "statement": "v2"}]
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs_b))
        in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, **self._prior_args(res1, author, raw=raw1))
        drub = {"delta": {"diff": {"requirements": {"changed": [{"id": "REQ-02"}]}}, "level": "仅架构完成", "exits": []}}
        res2, _, ver2 = self._run_and_verify_delta(root, in2, raw2, drub, author)
        self.assertTrue(res2.ok and ver2["ok"], (res2.findings, ver2["findings"]))
        self._register_prd(root, 2, reqs2, acs_b)
        reqs3 = [reqs1[0], {**reqs1[1], "statement": "v3"}]
        raw3 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs3, acs_b).replace('"statement": "QMARK"', '"statement": "\\u0051MARK"', 1))
        # 1a) 不传 prior_chain[2]：rev2 缺原文，绝不能拿 rev1(QMARK) 与 rev3(\u0051MARK) 差异覆盖 rev2 缺口
        in3_gap = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(res1, author, raw=raw1))
        self.assertTrue(in3_gap["ok"], in3_gap["findings"])
        self.assertEqual(in3_gap["item_digests"][("req_refs", "REQ-01")], in1["item_digests"][("req_refs", "REQ-01")])
        self.assertNotIn(("req_refs", "REQ-01"), in3_gap["inherited"])
        self.assertNotIn(("req_refs", "REQ-01"), in3_gap["delta_current"])
        self.assertEqual(in3_gap["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        res3_gap, disp3_gap, ver3_gap = self._run_and_verify_delta(root, in3_gap, raw3, drub, author)
        self.assertFalse(res3_gap.ok)
        self.assertNotIn("REQ-01", disp3_gap)
        self.assertNotIn("REQ-01", res3_gap.report["coverage"]["req_refs"])
        self.assertFalse(ver3_gap["ok"])
        self.assertEqual(ver3_gap["code"], "E_FIELD_MISSING")
        self.assertNotIn("REQ-01", ver3_gap["coverage"]["req_refs"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and "REQ-01" in f["message"] for f in ver3_gap["findings"]), ver3_gap["findings"])
        # 1b) 补齐 prior_chain[2]（rev2 原文仍为 QMARK）：rev1==rev2 且 rev2!=rev3 → 可独立证明当前版相对直接前驱变化 → delta_current + 实派 + 重放通过
        in3_cur = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(res1, author, raw=raw1), prior_chain={2: self._chain_entry(res2, author, raw=raw2)})
        self.assertTrue(in3_cur["ok"], in3_cur["findings"])
        self.assertIn(("req_refs", "REQ-01"), in3_cur["delta_current"])
        self.assertNotIn(("req_refs", "REQ-01"), in3_cur["inherited"])
        self.assertEqual(in3_cur["delta_missing"], {})
        res3_cur, disp3_cur, ver3_cur = self._run_and_verify_delta(root, in3_cur, raw3, drub, author)
        self.assertTrue(res3_cur.ok and ver3_cur["ok"], (res3_cur.findings, ver3_cur["findings"]))
        self.assertIn("REQ-01", disp3_cur)

        # 1c) 中间跳原文已变后末版恢复（rev1 QMARK → rev2 \u0051MARK(prior_chain) → rev3 QMARK）→ 记 prior_chain_changed_intermediate 且不派发
        m_root = self._fresh_root("s4_mid_change_revert")
        m_raw1 = self._write_doc(m_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs_b))
        m_in1 = review_checks.document_receipt_inputs(m_root, "prd", "prd/PRD-0001.md", m_raw1)
        m_adp1, _, _ = self._doc_adapter(_qmark_ans)
        m_res1 = doc_review.run_document_review(m_in1, m_raw1, groups, self._probe_for(groups, 0), execute=m_adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:21:00+08:00")
        self.assertTrue(m_res1.ok, m_res1.findings)
        m_p1 = self._register_prd(m_root, 1, reqs1, acs_b)
        self._register_arch(m_root, 1, m_p1, ["REQ-01", "REQ-02"])
        m_raw2 = self._write_doc(m_root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs_b).replace('"statement": "QMARK"', '"statement": "\\u0051MARK"', 1))
        m_in2 = review_checks.document_receipt_inputs(m_root, "prd", "prd/PRD-0001.md", m_raw2, **self._prior_args(m_res1, author, raw=m_raw1))
        self.assertIn(("req_refs", "REQ-01"), m_in2["delta_current"])
        m_res2, m_disp2, m_ver2 = self._run_and_verify_delta(m_root, m_in2, m_raw2, drub, author)
        self.assertTrue(m_res2.ok and m_ver2["ok"], (m_res2.findings, m_ver2["findings"]))
        self.assertIn("REQ-01", m_disp2)
        self._register_prd(m_root, 2, reqs2, acs_b)
        m_raw3 = self._write_doc(m_root, "prd/PRD-0001.md", self._prd_md(3, reqs3, acs_b))
        m_in3 = review_checks.document_receipt_inputs(m_root, "prd", "prd/PRD-0001.md", m_raw3, **self._prior_args(m_res1, author, raw=m_raw1), prior_chain={2: self._chain_entry(m_res2, author, raw=m_raw2)})
        self.assertTrue(m_in3["ok"], m_in3["findings"])
        self.assertEqual(m_in3["delta_missing"][("req_refs", "REQ-01")], "prior_chain_changed_intermediate")
        self.assertNotIn(("req_refs", "REQ-01"), m_in3["delta_current"])
        m_res3, m_disp3, m_ver3 = self._run_and_verify_delta(m_root, m_in3, m_raw3, drub, author)
        self.assertFalse(m_res3.ok)
        self.assertNotIn("REQ-01", m_disp3)
        self.assertFalse(m_ver3["ok"])
        self.assertEqual(m_ver3["code"], "E_FIELD_MISSING")
        self.assertNotIn("REQ-01", m_ver3["coverage"]["req_refs"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and "REQ-01" in f["message"] for f in m_ver3["findings"]), m_ver3["findings"])

        # 2) 篡改快照 SHA 与篡改执行 SHA → 均拒 E_REVIEW_RECORD_STALE、空 inherited、零派发（且断言回放收据）
        in3_bad_snap = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **self._prior_args(res1, author, raw=raw1 + b" "), prior_chain={2: self._chain_entry(res2, author, raw=raw2)})
        self.assertFalse(in3_bad_snap["ok"])
        self.assertEqual(in3_bad_snap["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_bad_snap["inherited"], {})
        res3_bs, disp3_bs, ver3_bs = self._run_and_verify_delta(root, in3_bad_snap, raw3, drub, author)
        self.assertFalse(res3_bs.ok)
        self.assertEqual(res3_bs.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(disp3_bs, [])
        self.assertFalse(ver3_bs["ok"])
        self.assertEqual(ver3_bs["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("REQ-01", ver3_bs["coverage"]["req_refs"])
        bad_exec_args = {**self._prior_args(res1, author, raw=raw1), "prior_trusted_exec_sha256": "0" * 64}
        in3_bad_exec = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, **bad_exec_args, prior_chain={2: self._chain_entry(res2, author, raw=raw2)})
        self.assertFalse(in3_bad_exec["ok"])
        self.assertEqual(in3_bad_exec["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_bad_exec["inherited"], {})
        res3_be, disp3_be, ver3_be = self._run_and_verify_delta(root, in3_bad_exec, raw3, drub, author)
        self.assertFalse(res3_be.ok)
        self.assertEqual(res3_be.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(disp3_be, [])
        self.assertFalse(ver3_be["ok"])
        self.assertEqual(ver3_be["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("REQ-01", ver3_be["coverage"]["req_refs"])

        # 3) R27 P1-3：图纸中间版正本与归档冲突/篡改 → 拒 stale 且零派发；中间版缺受信归档原文 → 落 delta_missing[prior_evidence_unverifiable]
        aroot = self._fresh_root("s4_drw_mid_archive_bind")
        ap1 = self._register_prd(aroot, 1, reqs_b, acs_b)
        aa1 = self._register_arch(aroot, 1, ap1, ["REQ-01", "REQ-02"])
        at1 = self._make_task("T01", ap1, ["REQ-01"], ["AC-01"], title="QMARK")
        at2 = self._make_task("T02", ap1, ["REQ-02"], ["AC-02"], title="t2")
        araw1 = self._write_doc(aroot, "drawings/DRW-0001.md", self._drawing_md(1, ap1, aa1, [at1, at2]))
        ain1 = review_checks.document_receipt_inputs(aroot, "drawing", "drawings/DRW-0001.md", araw1)
        aadp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        ares1 = doc_review.run_document_review(ain1, araw1, groups, self._probe_for(groups, 0), execute=aadp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:25:00+08:00")
        self.assertTrue(ares1.ok, ares1.findings)
        self._register_drawing(aroot, 1, araw1)
        araw2_esc = self._write_doc(aroot, "drawings/DRW-0001.md", self._drawing_md(2, ap1, aa1, [at1, {**at2, "title": "t2_v2"}]).replace('"title": "QMARK"', '"title": "\\u0051MARK"', 1))
        self._register_drawing(aroot, 2, araw2_esc)
        # 3a) 正本仍是 rev2（\u0051MARK），归档被错放成 rev2 的 QMARK 同哈希不同字节 → load_snapshot 直接判 stale
        araw2_plain = self._drawing_md(2, ap1, aa1, [at1, {**at2, "title": "t2_v2"}]).encode("utf-8")
        (aroot / "drawings" / "archive" / "DRW-0001.rev2.md").write_bytes(araw2_plain)
        _, clash_f = review_checks.load_snapshot(aroot, ("drawing", "DRW-0001", 2), {"role": "doc"})
        self.assertTrue(clash_f and clash_f[0]["code"] == "E_REVIEW_RECORD_STALE", clash_f)
        # 3b) rev3 恢复 QMARK，归档 rev2.md 错放成 rev1 正文（ID/rev/哈希与 rev2 绑定矛盾）→ 拒 E_REVIEW_RECORD_STALE 且零派发（P3 锁定缺键、finding 码与路径）
        (aroot / "drawings" / "archive" / "DRW-0001.rev2.md").write_bytes(araw1)
        araw3 = self._write_doc(aroot, "drawings/DRW-0001.md", self._drawing_md(3, ap1, aa1, [at1, {**at2, "title": "t2_v3"}]))
        ain3_bad = review_checks.document_receipt_inputs(aroot, "drawing", "drawings/DRW-0001.md", araw3, **self._prior_args(ares1, author))
        self.assertFalse(ain3_bad["ok"])
        self.assertEqual(ain3_bad["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(ain3_bad["inherited"], {})
        ares3_bad, adisp3_bad, aver3_bad = self._run_and_verify_delta(aroot, ain3_bad, araw3, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertFalse(ares3_bad.ok)
        self.assertEqual(adisp3_bad, [])
        self.assertFalse(aver3_bad["ok"])
        self.assertEqual(aver3_bad["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("T01", aver3_bad["coverage"]["tasks"])
        self.assertNotIn("T02", aver3_bad["coverage"]["tasks"])
        self.assertEqual(len(aver3_bad["findings"]), 1, aver3_bad["findings"])
        binding_finding, = aver3_bad["findings"]
        self.assertEqual(binding_finding["code"], "E_REVIEW_RECORD_STALE")
        self.assertTrue(binding_finding["path"].endswith("/input/doc_receipt/independence/reviewers"), binding_finding)

        reads = []

        def read_evidence(path):
            reads.append(path)
            return ares3_bad.files[path]

        with patch.object(review_checks, "seal_prior_bytes", side_effect=AssertionError("S4 3b 摘录重建不得签发凭据")):
            rebuilt = review_checks.verify_document_receipt(
                ares3_bad.report, ain3_bad["artifact"], ain3_bad["scope"],
                file_reader=read_evidence, raw=araw3, require_execution=False,
                upstream_excerpts=ain3_bad["upstream_excerpts"],
                expected_pins=ain3_bad["pins"], expected_materials=ain3_bad["materials"],
            )
        self.assertEqual([path for path in reads if path.endswith(".raw")], [])
        self.assertTrue(any(item["field"] == "tasks" and item["key"] == "T01" and item["status"] == "missing" for item in rebuilt["items"]), rebuilt)
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and f["path"] == "/coverage/tasks" and "T01" in f["message"] for f in rebuilt["findings"]), rebuilt["findings"])
        # 3c) 删掉 rev2 归档正文（仅缺受信原文，无矛盾字节）→ 落 delta_missing[prior_evidence_unverifiable] 且不派发 T01（P3 锁定缺键、finding 码与路径）
        (aroot / "drawings" / "archive" / "DRW-0001.rev2.md").unlink()
        ain3_miss = review_checks.document_receipt_inputs(aroot, "drawing", "drawings/DRW-0001.md", araw3, **self._prior_args(ares1, author))
        self.assertFalse(ain3_miss["ok"])
        self.assertEqual(ain3_miss["code"], "E_RUBRIC_FACTS_UNREADABLE")
        self.assertEqual(ain3_miss["delta_current"], [])
        self.assertEqual(ain3_miss["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        ares3_m, adisp3_m, aver3_m = self._run_and_verify_delta(aroot, ain3_miss, araw3, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]), author)
        self.assertFalse(ares3_m.ok)
        self.assertEqual(adisp3_m, [])
        self.assertFalse(aver3_m["ok"])
        self.assertEqual(aver3_m["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("T01", aver3_m["coverage"]["tasks"])
        self.assertNotIn("T02", aver3_m["coverage"]["tasks"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and f["path"] == "/coverage/tasks" and "T01" in f["message"] for f in ares3_m.findings), ares3_m.findings)
        self.assertEqual(len(aver3_m["findings"]), 1, aver3_m["findings"])
        miss_binding_finding, = aver3_m["findings"]
        self.assertEqual(miss_binding_finding["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(miss_binding_finding["path"], "/input/doc_receipt/independence/reviewers")

        miss_reads = []

        def read_miss_evidence(path):
            miss_reads.append(path)
            return ares3_m.files[path]

        with patch.object(review_checks, "seal_prior_bytes", side_effect=AssertionError("S4 3c 摘录重建不得签发凭据")):
            rebuilt_m = review_checks.verify_document_receipt(
                ares3_m.report, ain3_miss["artifact"], ain3_miss["scope"],
                file_reader=read_miss_evidence, raw=araw3, require_execution=False,
                upstream_excerpts=ain3_miss["upstream_excerpts"],
                expected_pins=ain3_miss["pins"], expected_materials=ain3_miss["materials"],
                expected_inherited=ain3_miss["inherited"], expected_missing=ain3_miss["delta_missing"],
            )
        self.assertEqual([path for path in miss_reads if path.endswith(".raw")], [])
        self.assertFalse(rebuilt_m["ok"])
        self.assertEqual(rebuilt_m["code"], "E_FIELD_MISSING")
        self.assertTrue(any(
            item["field"] == "tasks" and item["key"] == "T01"
            and item["status"] == "missing" and item["reason"] == "prior_evidence_unverifiable"
            for item in rebuilt_m["items"]
        ), rebuilt_m["items"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and f["path"] == "/coverage/tasks" and "T01" in f["message"] for f in rebuilt_m["findings"]), rebuilt_m["findings"])

    def test_delta_object_equivalence_is_budget_independent(self) -> None:
        """S4 端到端：改预算移出分片/改上游选行排名不改变继承结论；删冻结计划后换预算必拒 E_REVIEW_RECORD_STALE。"""
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs_b, acs_b = self._sample_reqs_acs()
        root = self._fresh_root("s4_budget_independent")
        r1 = {**reqs_b[0], "statement": "REQ-01 BUDGET_MARK"}
        p1 = self._register_prd(root, 1, [r1, reqs_b[1]], acs_b)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="t1_" + ("a" * 120))
        t2 = self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="t2_" + ("b" * 120))
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        probe1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        hdr1 = len(doc_review.build_doc_prompt(probe1["artifact"], "baseline", probe1["axes"]["stage"], {"index": 1, "total": 1, "start_line": 1, "end_line": 1}, [k for _, k in doc_review.scope_pairs(probe1["scope"])], probe1["pins"], probe1["machine_facts"], sorted(probe1["materials"]), upstream_excerpts=probe1["upstream_excerpts"], header_only=True).encode("utf-8"))
        mpb_small = hdr1 + doc_review.TRANSPORT_WRAPPER_RESERVE + 900
        mpb_large = doc_review.DEFAULT_PROMPT_BYTES
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1, max_prompt_bytes=mpb_small)
        self.assertGreater(len(in1["shard_plan"]["body_shards"]), 1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:30:00+08:00", max_prompt_bytes=mpb_small)
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)

        # 1) rev2 仅改 T02，且 PRD rev2 前置 10 条填充挤出上游选行；分别按 mpb_small 与 mpb_large 重算分流，分片边界变化但继承结论完全一致
        fillers = [{"req_id": f"REQ-9{i}", "statement": f"filler {i} T01", "origin": "user", "source_refs": [f"codist/x#{i}"], "acceptance": ["AC-01"]} for i in range(10)]
        p2 = self._register_prd(root, 2, [*fillers, r1, reqs_b[1]], acs_b)
        raw2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p2, a1, [self._make_task("T01", p2, ["REQ-01"], ["AC-01"], title="t1_" + ("a" * 120)), self._make_task("T02", p2, ["REQ-02"], ["AC-02"], title="t2_changed")]))
        in2_small = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, **self._prior_args(res1, author), max_prompt_bytes=mpb_small)
        in2_large = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, **self._prior_args(res1, author), max_prompt_bytes=mpb_large)
        self.assertTrue(in2_small["ok"] and in2_large["ok"], (in2_small["findings"], in2_large["findings"]))
        self.assertNotEqual(len(in2_small["shard_plan"]["body_shards"]), len(in2_large["shard_plan"]["body_shards"]))
        self.assertEqual(in2_small["inherited"], in2_large["inherited"])
        self.assertEqual(in2_small["delta_current"], in2_large["delta_current"])
        self.assertEqual(in2_small["delta_missing"], in2_large["delta_missing"])
        self.assertIn(("tasks", "T01"), in2_large["inherited"])
        self.assertIn(("tasks", "T02"), in2_large["delta_current"])
        rub2 = self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])
        for in2_x, mpb_x in ((in2_small, mpb_small), (in2_large, mpb_large)):
            res2_x, disp2_x, ver2_x = self._run_and_verify_delta(root, in2_x, raw2, rub2, author, max_prompt_bytes=mpb_x)
            self.assertTrue(res2_x.ok and ver2_x["ok"], (res2_x.findings, ver2_x["findings"]))
            self.assertNotIn("T01", disp2_x)
            self.assertIn("T02", disp2_x)

        # 2) R27 P2-2：删掉 shard_plan 后换预算执行 → 保留 S4 分流并按新预算从权威输入重建派题计划，T01 仍继承不派、T02 实派且重放通过；
        # 保留不匹配的冻结计划换预算执行 → 仅报 /input/shard_plan 错误并零派发，不把已证继承 T01 改判成证据缺失
        in2_noplan = {k: v for k, v in in2_small.items() if k != "shard_plan"}
        res2_np, disp2_np, ver2_np = self._run_and_verify_delta(root, in2_noplan, raw2, rub2, author, max_prompt_bytes=mpb_large)
        self.assertTrue(res2_np.ok and ver2_np["ok"], (res2_np.findings, ver2_np["findings"]))
        self.assertNotIn("T01", disp2_np)
        self.assertIn("T02", disp2_np)
        self.assertEqual(len(res2_np.receipt["content_shards"]), len(in2_large["shard_plan"]["body_shards"]))
        res2_mm, disp2_mm, ver2_mm = self._run_and_verify_delta(root, in2_small, raw2, rub2, author, max_prompt_bytes=mpb_large)
        self.assertFalse(res2_mm.ok)
        self.assertEqual(res2_mm.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in res2_mm.findings], ["/input/shard_plan"], res2_mm.findings)
        self.assertEqual(disp2_mm, [])
        mm_by_key = {it["key"]: it for sh in res2_mm.shards for it in sh["items"]}
        self.assertEqual(mm_by_key["T01"]["status"], "covered")
        self.assertEqual(mm_by_key["T01"]["source"], "inherited")
        self.assertFalse(ver2_mm["ok"])
        self.assertEqual(ver2_mm["code"], "E_REVIEW_RECORD_STALE")
        self.assertNotIn("T02", ver2_mm["coverage"]["tasks"])

        # 3) R27 P1-6：旧策略（exec 无 delta_policy）固定收据因上游前十选行挤出而真实重审 T01 为 current → 历史重放按旧策略通过，本轮 rev3 按 S4 合法继承 T01；若同类 exec 声明 S4 策略则必拒 stale
        lroot = self._fresh_root("s4_legacy_current_compat")
        lp1 = self._register_prd(lroot, 1, [r1, reqs_b[1]], acs_b)
        la1 = self._register_arch(lroot, 1, lp1, ["REQ-01", "REQ-02"])
        lt1_1, lt2_1 = self._make_task("T01", lp1, ["REQ-01"], ["AC-01"], title="stay1"), self._make_task("T02", lp1, ["REQ-02"], ["AC-02"], title="stay2")
        lraw1 = self._write_doc(lroot, "drawings/DRW-0001.md", self._drawing_md(1, lp1, la1, [lt1_1, lt2_1]))
        lin1 = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0001.md", lraw1)
        lup_p1 = "prd/PRD-0001.rev1.json"
        lup_ln, lup_q = next((ln, txt) for ln, txt in lin1["upstream_excerpts"][lup_p1] if "BUDGET_MARK" in txt)
        def _l1_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": lup_p1, "line": lup_ln, "quote": lup_q} if k == "T01" else {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            return {"snapshot_sha256": sha, "items": items, "rubric": rub2, "findings": []}
        ladp1, _, _ = self._doc_adapter(_l1_ans)
        lres1 = doc_review.run_document_review(lin1, lraw1, groups, self._probe_for(groups, 0), execute=ladp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:35:00+08:00")
        self.assertTrue(lres1.ok, lres1.findings)
        self._register_drawing(lroot, 1, lraw1)
        lp2 = self._register_prd(lroot, 2, [*fillers, r1, reqs_b[1]], acs_b)
        lt1_2, lt2_2 = self._make_task("T01", lp2, ["REQ-01"], ["AC-01"], title="stay1"), self._make_task("T02", lp2, ["REQ-02"], ["AC-02"], title="stay2_v2")
        lraw2 = self._write_doc(lroot, "drawings/DRW-0001.md", self._drawing_md(2, lp2, la1, [lt1_2, lt2_2]))
        lin2_s4 = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0001.md", lraw2, **self._prior_args(lres1, author))
        self.assertIn(("tasks", "T01"), lin2_s4["inherited"])
        # 模拟旧窗口策略在 rev2 真实将 T01 派为 current（因 BUDGET_MARK 被 10 条 filler 挤出上游展示）
        lin2_old = {**lin2_s4, "inherited": {k: v for k, v in lin2_s4["inherited"].items() if k != ("tasks", "T01")}, "delta_current": sorted([*lin2_s4["delta_current"], ("tasks", "T01")])}
        ladp2, _, _ = self._doc_adapter(self._clear_items_ans(rub2))
        lres2_s4exec = doc_review.run_document_review(lin2_old, lraw2, groups, self._probe_for(groups, 0), execute=ladp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T15:40:00+08:00")
        self.assertTrue(lres2_s4exec.ok, lres2_s4exec.findings)
        # 构造不含 delta_policy 的旧策略受信 exec（代表 S4 切换前的真实历史收据）
        lex_p = lres2_s4exec.report["input"]["doc_receipt"]["exec_path"]
        lex_obj = json.loads(lres2_s4exec.files[lex_p].decode("utf-8"))
        self.assertEqual(lex_obj.get("delta_policy"), doc_review.DELTA_POLICY)
        lex_obj.pop("delta_policy", None)
        lex_raw = canonical.canonical_bytes(lex_obj) + b"\n"
        lex_sha = canonical.sha256_hex(lex_raw)
        lrep2_leg = json.loads(json.dumps(lres2_s4exec.report))
        lrep2_leg["input"]["doc_receipt"].update({"exec_sha256": lex_sha, "exec_bytes_len": len(lex_raw)})
        lfiles2_leg = {**lres2_s4exec.files, lex_p: lex_raw}
        self._register_drawing(lroot, 2, lraw2)
        lraw3 = self._write_doc(lroot, "drawings/DRW-0001.md", self._drawing_md(3, lp2, la1, [lt1_2, {**lt2_2, "title": "stay2_v3"}]))
        lin3_leg = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0001.md", lraw3, prior_report=lrep2_leg, prior_artifact_raw=lraw2, prior_file_reader=lfiles2_leg.__getitem__, prior_trusted_exec_sha256=lex_sha, prior_author_channel=author, prior_chain={1: self._chain_entry(lres1, author)})
        self.assertFalse(lin3_leg["ok"])
        self.assertEqual(lin3_leg["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(lin3_leg["inherited"], {})
        self.assertTrue(any(f["path"] == "/input/prior/exec" for f in lin3_leg["findings"]), lin3_leg["findings"])
        # 负对照：S4 策略但把被强制重审的 T01 记成未变继承 → 历史重放必拒 E_REVIEW_RECORD_STALE
        lin3_s4_bad = review_checks.document_receipt_inputs(lroot, "drawing", "drawings/DRW-0001.md", lraw3, **self._prior_args(lres2_s4exec, author), prior_chain={1: self._chain_entry(lres1, author)})
        self.assertFalse(lin3_s4_bad["ok"])
        self.assertEqual(lin3_s4_bad["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(lin3_s4_bad["inherited"], {})

    def test_pin_snapshot_read_once(self) -> None:
        """R30 单读快照管线：review_store 新接口 + 上游 pin 仅读盘一次 + 读后替换不可进入展示/材料 + 矛盾绑定判 stale。"""
        from unittest import mock
        from codist import review_store

        root = self._fresh_root("r30_pin_read_once")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs1, acs1 = self._sample_reqs_acs()
        prd1 = self._register_prd(root, 1, reqs1, acs1)
        arch1 = self._register_arch(root, 1, prd1, ["REQ-01", "REQ-02"])
        t1 = self._make_task("T01", prd1, ["REQ-01"], ["AC-01"], title="t1_up")
        t2 = self._make_task("T02", prd1, ["REQ-02"], ["AC-02"], title="t2_up")
        raw_up = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd1, arch1, [t1], drawing_id="DRW-0001"))
        self._register_drawing(root, 1, raw_up, drawing_id="DRW-0001")

        # 1) review_store.read_registered_bytes / verify_registered_bytes 接口与向后兼容
        prd_bytes_res = review_store.read_registered_bytes(root, "prd", "PRD-0001", 1, verify_content=True)
        self.assertEqual(set(prd_bytes_res), {"label", "path", "sha256", "bytes_len", "raw", "content_hash"})
        self.assertEqual(prd_bytes_res["content_hash"], prd1["hash"])
        self.assertEqual(review_store.verify_registered_bytes(root, "prd", "PRD-0001", 1, prd_bytes_res["raw"], path=prd_bytes_res["path"]), prd1["hash"])
        self.assertEqual(review_store.read_registered(root, "prd", "PRD-0001", 1), {k: prd_bytes_res[k] for k in ("label", "sha256", "bytes_len", "path")})
        self.assertEqual(review_store.registered_content_hash(root, "prd", "PRD-0001", 1), prd1["hash"])
        with self.assertRaises(review_store.StoreError):
            review_store.verify_registered_bytes(root, "prd", "PRD-0001", 1, b'{"prd_hash":"' + b"0" * 64 + b'","machine":{}}')

        # 2) 单读计数：同时拦截 read_bytes / read_text / open；同一上游路径第二次读取立即报错
        dep_t1 = {**t1, "depends_on": ["DRW-0001/T01"]}
        raw_d2 = self._write_doc(root, "drawings/DRW-0002.md", self._drawing_md(1, prd1, arch1, [dep_t1, t2], drawing_id="DRW-0002"))
        watched = {
            (root / "prd" / "PRD-0001.rev1.json").resolve(),
            (root / "arch" / "ARCH-0001.rev1.md").resolve(),
            (root / "drawings" / "DRW-0001.rev1.json").resolve(),
        }
        orig_open, orig_read_bytes, orig_read_text = Path.open, Path.read_bytes, Path.read_text
        counts: dict[Path, int] = {}
        depth = [0]

        def _touch_once(p_self: Path) -> None:
            rp = p_self.resolve()
            if rp in watched:
                counts[rp] = counts.get(rp, 0) + 1
                if counts[rp] > 1:
                    raise AssertionError(f"upstream snapshot read more than once via read_bytes/read_text/open: {rp} ({counts[rp]})")

        def _open(p_self: Path, *args, **kwargs):
            mode = kwargs.get("mode", args[0] if args else "r")
            if depth[0] == 0 and mode in ("r", "rb", "rt"):
                _touch_once(p_self)
            return orig_open(p_self, *args, **kwargs)

        def _read_bytes(p_self: Path) -> bytes:
            _touch_once(p_self)
            depth[0] += 1
            try:
                return orig_read_bytes(p_self)
            finally:
                depth[0] -= 1

        def _read_text(p_self: Path, *args, **kwargs) -> str:
            _touch_once(p_self)
            depth[0] += 1
            try:
                return orig_read_text(p_self, *args, **kwargs)
            finally:
                depth[0] -= 1

        guard = mock.patch.multiple(Path, open=_open, read_bytes=_read_bytes, read_text=_read_text)
        with guard:
            in_d2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_d2)
        self.assertTrue(in_d2["ok"], in_d2["findings"])
        for wp in watched:
            self.assertEqual(counts.get(wp), 1, (wp, counts))
        self.assertEqual(in_d2["materials"]["prd/PRD-0001.rev1.json"], prd_bytes_res["sha256"])
        self.assertIsNotNone(in_d2["machine_facts"]["arch"])
        self.assertIn("prd/PRD-0001.rev1.json", in_d2["upstream_excerpts"])

        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"], evidence_ref="DRW-0002/T01")))
        res_d2 = doc_review.run_document_review(in_d2, raw_d2, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:00:00+08:00")
        self.assertTrue(res_d2.ok, res_d2.findings)

        counts.clear()
        with guard:
            ver_d2 = review_checks.verify_document_receipt(res_d2.report, in_d2["artifact"], in_d2["scope"], file_reader=res_d2.files.__getitem__, raw=raw_d2, root=root, trusted_exec_sha256=res_d2.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)
        self.assertTrue(ver_d2["ok"], ver_d2["findings"])
        for wp in watched:
            self.assertEqual(counts.get(wp), 1, (wp, counts))

        # 3) R28 P1-3 pin 替换探针：首读后磁盘 PRD 立即被换成另一份机器块 → 展示/材料仍来自首份已验字节；同身份矛盾绑定判 stale
        prd_path = (root / "prd" / "PRD-0001.rev1.json").resolve()
        orig_prd_raw = orig_read_bytes(prd_path)
        forged_prd_blk = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "requirements": [{**reqs1[0], "statement": "FORGED_AFTER_FIRST_READ"}, reqs1[1]], "acceptance": acs1, "glossary": [], "out_of_scope": []}
        forged_prd_raw = (json.dumps({"schema": "codist/prd-snapshot@1", "prd_id": "PRD-0001", "revision": 1, "prd_hash": canonical.prd_hash(forged_prd_blk), "machine": forged_prd_blk}, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        swap_calls = [0]

        def _swap_after_first(p_self: Path) -> bytes:
            data = orig_read_bytes(p_self)
            if p_self.resolve() == prd_path:
                swap_calls[0] += 1
                if swap_calls[0] == 1:
                    prd_path.write_bytes(forged_prd_raw)
            return data

        try:
            with mock.patch.object(Path, "read_bytes", _swap_after_first):
                in_swap = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_d2)
            self.assertTrue(in_swap["ok"], in_swap["findings"])
            self.assertEqual(swap_calls[0], 1)
            self.assertEqual(in_swap["materials"]["prd/PRD-0001.rev1.json"], canonical.sha256_hex(orig_prd_raw))
            self.assertFalse(any("FORGED_AFTER_FIRST_READ" in ln for _, ln in in_swap["upstream_excerpts"]["prd/PRD-0001.rev1.json"]))
            # 后续独立重放重新读盘时立即检出落盘后篡改
            ver_after_swap = review_checks.verify_document_receipt(res_d2.report, in_d2["artifact"], in_d2["scope"], file_reader=res_d2.files.__getitem__, raw=raw_d2, root=root, trusted_exec_sha256=res_d2.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author)
            self.assertFalse(ver_after_swap["ok"])
            self.assertEqual(ver_after_swap["code"], "E_REVIEW_RECORD_STALE")
        finally:
            prd_path.write_bytes(orig_prd_raw)

        # 同操作 store 下同身份矛盾 pin_hash/raw_sha256 → 必返 E_REVIEW_RECORD_STALE
        st = review_checks._SnapStore(root)
        s_ok, f_ok = review_checks.load_snapshot(root, prd1, {"role": "registered", "pin_hash": prd1["hash"]}, store=st)
        self.assertIsNotNone(s_ok)
        self.assertEqual(f_ok, [])
        s_bad_pin, f_bad_pin = review_checks.load_snapshot(root, prd1, {"role": "registered", "pin_hash": "0" * 64}, store=st)
        self.assertIsNone(s_bad_pin)
        self.assertEqual(f_bad_pin[0]["code"], "E_REVIEW_RECORD_STALE")
        s_bad_sha, f_bad_sha = review_checks.load_snapshot(root, prd1, {"role": "registered", "raw_sha256": "f" * 64}, store=st)
        self.assertIsNone(s_bad_sha)
        self.assertEqual(f_bad_sha[0]["code"], "E_REVIEW_RECORD_STALE")

        # 3b) R32 P2-3：revision 严格整数；同字节补建 tinfo，结果不依赖调用顺序
        for bad_rev in (True, 1.9, "1"):
            bad_snap, bad_findings = review_checks.load_snapshot(root, ("prd", "PRD-0001", bad_rev), {"role": "registered"})
            self.assertIsNone(bad_snap)
            self.assertEqual(bad_findings[0]["code"], "E_REVIEW_RECORD_STALE")
        order_root = self._fresh_root("r32_rev_order")
        op1 = self._register_prd(order_root, 1, reqs1, acs1)
        oa1 = self._register_arch(order_root, 1, op1, ["REQ-01"])
        oraw = self._write_doc(order_root, "drawings/DRW-0001.md", self._drawing_md(1, op1, oa1, [self._make_task("T01", op1, ["REQ-01"], ["AC-01"])]))
        self._register_drawing(order_root, 1, oraw)
        order_store = review_checks._SnapStore(order_root)
        unordered, uf = review_checks.load_snapshot(order_root, ("drawing", "DRW-0001", 1), {"role": "doc"}, store=order_store)
        self.assertIsNotNone(unordered)
        self.assertEqual(uf, [])
        self.assertIsNone(unordered.tinfo)
        ordered, of = review_checks.load_snapshot(order_root, ("drawing", "DRW-0001", 1), {"role": "doc", "raw_sha256": unordered.raw_sha256}, store=order_store)
        self.assertIsNotNone(ordered)
        self.assertEqual(of, [])
        self.assertIsNotNone(ordered.tinfo)
        self.assertTrue(ordered.raw_trusted)

        # 4) R32 P1-1：四类文档的机器事实都走同一会话；read_bytes/read_text/open 三路合计每路径至多一次
        types_root = self._fresh_root("r32_read_once_types")
        tp1 = self._register_prd(types_root, 1, reqs1, acs1)
        ta1 = self._register_arch(types_root, 1, tp1, ["REQ-01", "REQ-02"])
        tt = self._make_task("T01", tp1, ["REQ-01"], ["AC-01"], title="types")
        types_draw = self._write_doc(types_root, "drawings/DRW-0001.md", self._drawing_md(1, tp1, ta1, [tt]))
        self._register_drawing(types_root, 1, types_draw)
        plan_doc = {"schema": milestones.PLAN_SCHEMA, "prd": self._pin_ref(tp1), "arch": self._pin_ref(ta1), "milestones": [{"id": "M1", "scope": "s", "after": [], "from_state": "init", "to_state": "done"}], "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M1"}}
        self._write_doc(types_root, "docs/plan.milestones.json", json.dumps(plan_doc, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(types_root), "milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(ta1), "milestone_count": 1, "requirement_count": 2, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan_doc))}, at="2026-12-03T11:00:00+08:00")
        type_watched = {
            "prd/PRD-0001.rev1.json": types_root / "prd" / "PRD-0001.rev1.json",
            "arch/ARCH-0001.rev1.md": types_root / "arch" / "ARCH-0001.rev1.md",
            "drawings/DRW-0001.rev1.json": types_root / "drawings" / "DRW-0001.rev1.json",
            "docs/plan.milestones.json": types_root / "docs" / "plan.milestones.json",
        }
        type_cases = [
            ("prd", "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1), {"prd/PRD-0001.rev1.json", "docs/plan.milestones.json"}),
            ("prd", "prd/PRD-0001.md", self._prd_md(2, [{**reqs1[0], "statement": "v2"}, reqs1[1]], acs1), {"prd/PRD-0001.rev1.json", "arch/ARCH-0001.rev1.md", "drawings/DRW-0001.rev1.json", "docs/plan.milestones.json"}),
            ("arch", "arch/ARCH-0001.md", self._arch_md(2, tp1, ["REQ-01", "REQ-02"]), {"prd/PRD-0001.rev1.json", "arch/ARCH-0001.rev1.md", "drawings/DRW-0001.rev1.json"}),
            ("drawing", "drawings/DRW-0001.md", types_draw.decode("utf-8"), {"prd/PRD-0001.rev1.json", "arch/ARCH-0001.rev1.md"}),
            ("milestones", "docs/MILESTONES.draft.md", self._milestones_md(tp1, ta1, [], ms_list=[{"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "done2", "req_refs": ["REQ-01", "REQ-02"]}]), {"prd/PRD-0001.rev1.json", "drawings/DRW-0001.rev1.json", "docs/plan.milestones.json"}),
        ]
        for kind, rel, doc_text, expected_reads in type_cases:
            watched = {path.resolve() for path in type_watched.values()}
            counts.clear()
            with mock.patch.multiple(Path, open=_open, read_bytes=_read_bytes, read_text=_read_text):
                case_in = review_checks.document_receipt_inputs(types_root, kind, rel, doc_text.encode("utf-8"))
            self.assertTrue(case_in["ok"], (kind, case_in["findings"]))
            self.assertLessEqual(max(counts.values(), default=0), 1, (kind, counts))
            for expected in expected_reads:
                self.assertEqual(counts.get(type_watched[expected].resolve()), 1, (kind, expected, counts))

        # 5) R32 P1-1：账本 json_hash 不符的图纸投影必须被拦（只改排版、不改 drawing_hash）
        bad_root = self._fresh_root("r32_bad_projection")
        bp1 = self._register_prd(bad_root, 1, reqs1, acs1)
        ba1 = self._register_arch(bad_root, 1, bp1, ["REQ-01", "REQ-02"])
        self._register_drawing(bad_root, 1, self._write_doc(bad_root, "drawings/DRW-0001.md", self._drawing_md(1, bp1, ba1, [self._make_task("T01", bp1, ["REQ-01"], ["AC-01"])])))
        proj_path = bad_root / "drawings" / "DRW-0001.rev1.json"
        proj_obj = json.loads(proj_path.read_text(encoding="utf-8"))
        proj_path.write_text(json.dumps(proj_obj, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
        bad_in = review_checks.document_receipt_inputs(bad_root, "arch", "arch/ARCH-0001.md", self._arch_md(2, bp1, ["REQ-01", "REQ-02"]).encode("utf-8"))
        self.assertFalse(bad_in["ok"])
        self.assertTrue(any("DRW-0001.rev1.json" in f["path"] for f in bad_in["findings"]), bad_in["findings"])

    def test_exec_binds_upstream_material_raw_sha256(self) -> None:
        """R32 P1-2：同 prd_hash 的等价转义换掉上游整件字节、只改前报 materials → 必拒 stale 且零派发。"""
        root = self._fresh_root("r32_upstream_material")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1, t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="m1"), self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="m2")
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:20:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p1, a1, [t1, {**t2, "title": "m2_v2"}]))
        in2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, **self._prior_args(res1, author))
        adp2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res2 = doc_review.run_document_review(in2, raw2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:22:00+08:00")
        self.assertTrue(res2.ok, res2.findings)
        self._register_drawing(root, 2, raw2)
        # 等价转义：JSON 语义与 prd_hash 不变，原始字节 SHA 改变
        prd_path = root / "prd" / "PRD-0001.rev1.json"
        prd_obj = json.loads(prd_path.read_text(encoding="utf-8"))
        escaped_raw = (json.dumps(prd_obj, ensure_ascii=True, indent=2) + "\n").encode("utf-8")
        self.assertNotEqual(escaped_raw, prd_path.read_bytes())
        self.assertEqual(canonical.prd_hash(prd_obj["machine"]), p1["hash"])
        prd_path.write_bytes(escaped_raw)
        escaped_sha = canonical.sha256_hex(escaped_raw)
        forged = json.loads(json.dumps(res2.report))
        forged["input"]["materials"]["prd/PRD-0001.rev1.json"] = escaped_sha
        raw3 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(3, p1, a1, [t1, {**t2, "title": "m2_v3"}]))
        calls: list[object] = []
        in3 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw3, prior_report=forged, prior_artifact_raw=raw2, prior_file_reader=res2.files.__getitem__, prior_trusted_exec_sha256=res2.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author)
        self.assertFalse(in3["ok"])
        self.assertEqual(in3["code"], "E_REVIEW_RECORD_STALE")
        self.assertTrue(any("upstream_materials" in str(f.get("path", "")) or "upstream_materials" in str(f.get("message", "")) for f in in3["findings"]), in3["findings"])
        res3 = doc_review.run_document_review(in3, raw3, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:24:00+08:00")
        self.assertFalse(res3.ok)
        self.assertEqual(calls, [])
        self.assertEqual(res3.receipt["exits"], [])

    def test_missing_raw_does_not_mask_exec_conflict_or_io_error(self) -> None:
        """R32 P1-3：错版 exec + 缺 .raw 必 stale；PermissionError 必阻断；均零派发。"""
        root = self._fresh_root("r32_missing_raw")
        from unittest import mock
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1, t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="a"), self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="b")
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:30:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p1, a1, [t1, {**t2, "title": "b2"}]))
        in2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, **self._prior_args(res1, author))
        adp2, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res2 = doc_review.run_document_review(in2, raw2, groups, self._probe_for(groups, 0), execute=adp2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:31:00+08:00")
        self.assertTrue(res2.ok, res2.findings)
        self._register_drawing(root, 2, raw2)
        raw3 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(3, p1, a1, [t1, {**t2, "title": "b3"}]))
        # rev1 baseline 报告和收据合法，只有宿主绑定的 exec 属于 rev2，且 rev1 .raw 缺失。
        wrong_version = json.loads(json.dumps(res1.report))
        rev2_ref = res2.report["input"]["doc_receipt"]
        wrong_ref = wrong_version["input"]["doc_receipt"]
        wrong_ref.update({key: rev2_ref[key] for key in ("exec_path", "exec_sha256", "exec_bytes_len")})
        no_raw_files = {path: data for path, data in res1.files.items() if not path.endswith(".raw")}
        no_raw_files[wrong_ref["exec_path"]] = res2.files[rev2_ref["exec_path"]]
        reads: list[str] = []

        def read_wrong_version(path: str) -> bytes:
            reads.append(path)
            return no_raw_files[path]

        calls: list[object] = []
        conflict_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw3, prior_report=wrong_version, prior_file_reader=read_wrong_version, prior_trusted_exec_sha256=rev2_ref["exec_sha256"], prior_author_channel=author)
        self.assertFalse(conflict_in["ok"])
        self.assertEqual(conflict_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertFalse(conflict_in["prior_check"]["missing_snapshot"])
        self.assertEqual(reads, [wrong_ref["path"], wrong_ref["exec_path"]])
        self.assertEqual([finding["path"] for finding in conflict_in["findings"]], ["/input/prior/artifact"])
        conflict_res = doc_review.run_document_review(conflict_in, raw3, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:32:00+08:00")
        self.assertFalse(conflict_res.ok)
        self.assertEqual(calls, [])

        # PermissionError 读前报 .raw → 阻断 finding，不是 missing_snapshot
        class _Denied(dict):
            def __getitem__(self, key):
                if "snapshots/" in key:
                    raise PermissionError("denied")
                return super().__getitem__(key)
        perm_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw3, prior_report=res2.report, prior_file_reader=_Denied(res2.files).__getitem__, prior_trusted_exec_sha256=res2.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author)
        self.assertFalse(perm_in["ok"])
        self.assertEqual(perm_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertFalse(perm_in["prior_check"]["missing_snapshot"])
        self.assertIn("PermissionError", perm_in["findings"][0]["message"])
        perm_res = doc_review.run_document_review(perm_in, raw3, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author)
        self.assertFalse(perm_res.ok)
        self.assertEqual(calls, [])
        # SnapshotSession.read_once 的 I/O 故障：计划文件 PermissionError 直接阻断（潜伏缺陷 A）
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "plan.milestones.json").write_text("{}", encoding="utf-8")
        orig_open = Path.open
        def _deny_plan(p_self, *args, **kwargs):
            if p_self.name == "plan.milestones.json":
                raise PermissionError("denied")
            return orig_open(p_self, *args, **kwargs)
        plan_raw = self._milestones_md(p1, a1, [], ms_list=[{"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "done", "req_refs": ["REQ-01"]}]).encode("utf-8")
        with mock.patch.object(Path, "open", _deny_plan):
            io_in = review_checks.document_receipt_inputs(root, "milestones", "docs/MILESTONES.draft.md", plan_raw)
        self.assertFalse(io_in["ok"])
        self.assertEqual(io_in["code"], "E_RUBRIC_FACTS_UNREADABLE")
        (plan_finding,) = io_in["findings"]
        self.assertEqual(plan_finding["path"], "docs/plan.milestones.json")
        self.assertEqual(plan_finding["severity"], "block")
        self.assertIn("PermissionError", plan_finding["message"])
        io_res = doc_review.run_document_review(io_in, plan_raw, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author)
        self.assertFalse(io_res.ok)
        self.assertEqual(calls, [])

    def test_conflicting_same_rev_prior_bindings_rejected(self) -> None:
        """R32 P1-4：prior_report 与 prior_chain[rev] 同版绑定冲突必 stale 零派发；一致则共用节点。"""
        root = self._fresh_root("r32_same_rev_prior")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1, t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="c"), self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="d")
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:40:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p1, a1, [t1, {**t2, "title": "d2"}]))
        calls: list[object] = []
        cases = [
            {"prior_report": res1.report, "prior_trusted_exec_sha256": "0" * 64, "prior_author_channel": author},
            {"prior_report": {**json.loads(json.dumps(res1.report)), "brief": "different canonical report"}, "prior_trusted_exec_sha256": res1.report["input"]["doc_receipt"]["exec_sha256"], "prior_author_channel": author},
            {"prior_report": res1.report, "prior_trusted_exec_sha256": res1.report["input"]["doc_receipt"]["exec_sha256"], "prior_author_channel": {"provider": "other", "model": "other"}},
        ]
        for bad_args in cases:
            bad_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, prior_artifact_raw=raw1, prior_file_reader=res1.files.__getitem__, prior_chain={1: self._chain_entry(res1, author)}, **bad_args)
            self.assertFalse(bad_in["ok"], bad_in["findings"])
            self.assertEqual(bad_in["code"], "E_REVIEW_RECORD_STALE")
            res_bad = doc_review.run_document_review(bad_in, raw2, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:41:00+08:00")
            self.assertFalse(res_bad.ok)
            self.assertEqual(calls, [])
        ok_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, prior_report=res1.report, prior_artifact_raw=raw1, prior_file_reader=res1.files.__getitem__, prior_trusted_exec_sha256=res1.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(res1, author, raw=raw1)})
        self.assertTrue(ok_in["ok"], ok_in["findings"])

    def test_incomplete_shard_plan_and_fallback_error_code(self) -> None:
        """R32 P2-1/P3/P2-2：缺 pair_shard 必拒零派发；裸 CR ARCH 可解析；空 findings 的 ok=False 不抛 ValueError。"""
        root = self._fresh_root("r32_shard_plan")
        from codist import review_store
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1, t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="e"), self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="f")
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:50:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p1, a1, [t1, {**t2, "title": "f2"}]))
        in2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, **self._prior_args(res1, author))
        broken = dict(in2["shard_plan"])
        broken.pop("pair_shard", None)
        calls: list[object] = []
        res_bad = doc_review.run_document_review({**in2, "ok": True, "findings": [], "shard_plan": broken}, raw2, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:52:00+08:00")
        self.assertFalse(res_bad.ok)
        self.assertEqual(res_bad.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in res_bad.findings], ["/input/shard_plan"])
        self.assertEqual(calls, [])
        self.assertEqual(res_bad.receipt["exits"], [])

        # 裸 CR 换行的已注册 ARCH：内容哈希与上游 pin 仍可解析（review_store 归一视图）
        cr_root = self._fresh_root("r32_cr_arch")
        cp1 = self._register_prd(cr_root, 1, reqs, acs)
        ca1 = self._register_arch(cr_root, 1, cp1, ["REQ-01"])
        arch_path = cr_root / "arch" / "ARCH-0001.rev1.md"
        arch_path.write_bytes(arch_path.read_bytes().replace(b"\n", b"\r"))
        self.assertEqual(review_store.registered_content_hash(cr_root, "arch", "ARCH-0001", 1), ca1["hash"])
        self.assertEqual(review_store.registered_upstream_pins(cr_root, "arch", "ARCH-0001", 1), [{"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": cp1["hash"]}])
        cr_draw = self._write_doc(cr_root, "drawings/DRW-0001.md", self._drawing_md(1, cp1, ca1, [self._make_task("T01", cp1, ["REQ-01"], ["AC-01"])]))
        self._register_drawing(cr_root, 1, cr_draw)
        cr_in = review_checks.document_receipt_inputs(cr_root, "drawing", "drawings/DRW-0001.md", cr_draw)
        self.assertTrue(cr_in["ok"], cr_in["findings"])

        # 空 findings 的 ok=False 与未知码：入口兜底 E_FIELD_MISSING，不抛 ValueError
        for bad_code in ("", "E_RUBRIC_FACTS_UNREADABLE", "E_NOT_A_REGISTERED_CODE"):
            early = doc_review.run_document_review({"ok": False, "code": bad_code, "findings": []}, b"", groups, self._probe_for(groups, 0), execute=None, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:55:00+08:00")
            self.assertFalse(early.ok)
            self.assertEqual(early.code, "E_FIELD_MISSING")

    def test_invalid_inputs_make_zero_transport_calls(self) -> None:
        """R30 统一派题门：非法 pin+已变项、早期失败缺 artifact、空继承/非空继承冻结计划冲突均零传输调用且计划冲突只报 /input/shard_plan。"""
        root = self._fresh_root("r30_zero_transport")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs1, acs1 = self._sample_reqs_acs()
        prd1 = self._register_prd(root, 1, reqs1, acs1)
        arch1 = self._register_arch(root, 1, prd1, ["REQ-01", "REQ-02"])
        t1_1 = self._make_task("T01", prd1, ["REQ-01"], ["AC-01"], title="t1_" + ("a" * 80))
        t2_1 = self._make_task("T02", prd1, ["REQ-02"], ["AC-02"], title="t2_" + ("b" * 80))
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd1, arch1, [t1_1, t2_1]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        rub = self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(rub))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:10:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        prd2 = self._register_prd(root, 2, [*reqs1, {"req_id": "REQ-99", "statement": "extra", "origin": "user", "source_refs": ["codist/x#99"], "acceptance": ["AC-01"]}], acs1)

        def _spy_execute(calls: list[dict]) -> Any:
            adp, _, _ = self._doc_adapter(self._clear_items_ans(rub))
            def _exec(req: Any) -> Any:
                _, _, keys, _ = self._parse_prompt_meta(req.prompt)
                calls.append({"keys": list(keys)})
                return adp.execute(req)
            return _exec

        # 1) R28 P1-2：T01 traces.prd.rev=2.0 非法，同时 T02 有直接变化（pending 非空）→ 零传输调用、零尝试、零 ASSIGNED_KEYS
        t1_2 = self._make_task("T01", prd2, ["REQ-01"], ["AC-01"], title="t1_" + ("a" * 80))
        t2_2 = self._make_task("T02", prd2, ["REQ-02"], ["AC-02"], title="t2_changed")
        raw_fl = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [t1_2, t2_2]).replace(f'"rev": 2,\n          "hash": "{prd2["hash"]}"', f'"rev": 2.0,\n          "hash": "{prd2["hash"]}"', 1))
        in_fl = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_fl, **self._prior_args(res1, author, raw=raw1))
        self.assertFalse(in_fl["ok"])
        self.assertEqual(in_fl["code"], "E_REVIEW_RECORD_STALE")
        self.assertIn(("tasks", "T02"), in_fl["delta_current"])
        calls_fl: list[dict] = []
        res_fl = doc_review.run_document_review(in_fl, raw_fl, groups, self._probe_for(groups, 0), execute=_spy_execute(calls_fl), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:12:00+08:00")
        self.assertFalse(res_fl.ok)
        self.assertEqual(res_fl.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(calls_fl, [])
        self.assertEqual(res_fl.receipt["exits"], [])
        self.assertTrue(any(f["path"] == "/tasks/0/traces/prd" for f in res_fl.findings), res_fl.findings)

        # 2) 早期输入失败缺 artifact（解析失败 / 投影 JSON 候选）→ 不抛 KeyError、零传输调用、保留原始 finding
        for bad_raw, bad_path, exp_code in ((b"# no machine block\n", "drawings/DRW-0001.md", "E_BLOCK_MISSING"), ((root / "drawings" / "DRW-0001.rev1.json").read_bytes(), "drawings/DRW-0001.rev1.json", "E_REVIEW_RECORD_STALE")):
            in_early = review_checks.document_receipt_inputs(root, "drawing", bad_path, bad_raw)
            self.assertFalse(in_early["ok"])
            self.assertNotIn("artifact", in_early)
            calls_e: list[dict] = []
            res_e = doc_review.run_document_review(in_early, bad_raw, groups, self._probe_for(groups, 0), execute=_spy_execute(calls_e), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:13:00+08:00")
            self.assertFalse(res_e.ok)
            self.assertEqual(res_e.code, exp_code)
            self.assertEqual(calls_e, [])
            self.assertEqual(res_e.findings, tuple(in_early["findings"]))

        # 3) R28 P2-2：冻结计划预算冲突独立于继承数量（空继承集合 + 非空继承集合）→ 零传输调用、只报 /input/shard_plan、不追加 coverage finding
        raw2_all_chg = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [{**t1_2, "title": "t1_changed"}, t2_2]))
        in_empty_inh = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2_all_chg, **self._prior_args(res1, author, raw=raw1), max_prompt_bytes=16000)
        self.assertTrue(in_empty_inh["ok"], in_empty_inh["findings"])
        self.assertEqual(in_empty_inh["inherited"], {})
        self.assertIn(("tasks", "T02"), in_empty_inh["delta_current"])
        calls_ei: list[dict] = []
        res_ei = doc_review.run_document_review(in_empty_inh, raw2_all_chg, groups, self._probe_for(groups, 0), execute=_spy_execute(calls_ei), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:14:00+08:00", max_prompt_bytes=doc_review.DEFAULT_PROMPT_BYTES)
        self.assertFalse(res_ei.ok)
        self.assertEqual(res_ei.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(calls_ei, [])
        self.assertEqual(res_ei.receipt["exits"], [])
        self.assertEqual([f["path"] for f in res_ei.findings], ["/input/shard_plan"], res_ei.findings)

        raw2_with_inh = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd2, arch1, [t1_2, t2_2]))
        in_with_inh = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2_with_inh, **self._prior_args(res1, author, raw=raw1), max_prompt_bytes=16000)
        self.assertTrue(in_with_inh["ok"], in_with_inh["findings"])
        self.assertIn(("tasks", "T01"), in_with_inh["inherited"])
        calls_wi: list[dict] = []
        res_wi = doc_review.run_document_review(in_with_inh, raw2_with_inh, groups, self._probe_for(groups, 0), execute=_spy_execute(calls_wi), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T16:15:00+08:00", max_prompt_bytes=doc_review.DEFAULT_PROMPT_BYTES)
        self.assertFalse(res_wi.ok)
        self.assertEqual(res_wi.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(calls_wi, [])
        self.assertEqual([f["path"] for f in res_wi.findings], ["/input/shard_plan"], res_wi.findings)
        wi_by_key = {it["key"]: it for sh in res_wi.shards for it in sh["items"]}
        self.assertEqual((wi_by_key["T01"]["status"], wi_by_key["T01"]["source"]), ("covered", "inherited"))

    # ---- R33：先落红灯的五类机械规则与全路径计数 ----

    def test_document_fact_boundaries(self) -> None:
        """R33 结构边界：取数权收进会话、事实层零 I/O、归并单入口、单一重放出口、无生产环。"""
        # 1) 事实层整模块零 I/O：不得读盘、不得持能力、不得反向依赖评审/注册门。
        for module in _FACT_MODULES:
            tree = _source_tree(module)
            bad_calls = sorted(name for name in _called_names(tree) if name.split(".")[-1] in _IO_CALLS or name == "Ledger")
            self.assertEqual(bad_calls, [], f"{module} 事实层出现读盘/账本出口：{bad_calls}")
            for func in _iter_functions(tree):
                params = {arg.arg for arg in (*func.args.posonlyargs, *func.args.args, *func.args.kwonlyargs)}
                self.assertEqual(params & _CAPABILITY_PARAMS, set(), f"{module}.{func.name} 仍接收取数能力参数：{params & _CAPABILITY_PARAMS}")
            self.assertNotIn("pathlib", {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)} - {None}, f"{module} 不应持有 Path")
            edges = _module_imports(module)
            self.assertEqual(edges & {"milestones", "review_record_gate", "review_checks"}, set(), f"{module} 反向依赖：{edges}")
        self.assertNotIn("Path", {alias.name for node in ast.walk(_source_tree("doc_delta")) if isinstance(node, ast.ImportFrom) and node.module == "pathlib" for alias in node.names})

        # 2) 可达函数只经会话取数：review_checks 两个入口的闭包不得直接 open/read/exists/glob 或读盘版 store helper。
        checks = _source_tree("review_checks")
        reachable = _reachable_functions(checks, ("document_receipt_inputs", "arch_candidates"))
        self.assertTrue({"document_receipt_inputs", "arch_candidates"} <= set(reachable), reachable)
        reading_helpers = {"verify_registered_bytes", "read_registered_bytes", "registered_revisions", "registered_content_hash", "load_registry", "_ledger_registrations", "read_registered"}
        for name, func in reachable.items():
            direct = sorted(call for call in _called_names(func) if _is_disk_call(call, _IO_CALLS))
            self.assertEqual(direct, [], f"review_checks.{name} 绕过会话直接读盘：{direct}")
            store_helpers = sorted(call for call in _called_names(func) if _is_disk_call(call, reading_helpers))
            self.assertEqual(store_helpers, [], f"review_checks.{name} 仍调用读盘版注册 helper：{store_helpers}")

        # 3) 材料层：重放只有一个核验出口；.raw 只接受元数据核验后构造的凭据。
        #    扫全仓生产 Python，连模块级调用也计入；签发随单一核算函数迁移。
        construction_sites = []
        for path in sorted(_SRC_CODIST.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or _dotted(node.func).split(".")[-1] != "SealedBytes":
                    continue
                owner = parents.get(node)
                while owner is not None and not isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    owner = parents.get(owner)
                construction_sites.append((path.relative_to(_SRC_CODIST).as_posix(), getattr(owner, "name", None)))
        self.assertEqual(construction_sites, [("doc_receipt_binding.py", "seal_prior_bytes")], f"受信 .raw 凭据必须只有一个构造点：{construction_sites}")
        snapshot_tree = _source_tree("doc_snapshot")
        self.assertEqual([
            _dotted(node) for node in ast.walk(snapshot_tree)
            if isinstance(node, (ast.Name, ast.Attribute)) and _dotted(node).split(".")[-1] in {"SealedBytes", "seal_prior_bytes", "_prior_seal"}
        ] + [
            node.name for node in ast.walk(snapshot_tree) if isinstance(node, (ast.alias, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and node.name.rsplit(".", 1)[-1] in {"SealedBytes", "seal_prior_bytes", "_prior_seal"}
        ], [], "doc_snapshot 不得保留原文凭据类型引用、构造或转发工厂")
        for func in _iter_functions(checks):
            for node in ast.walk(func):
                if isinstance(node, ast.Call) and str(_dotted(node.func)).split(".")[-1] in ("reader", "file_reader") and node.args:
                    argument = ast.unparse(node.args[0]).lower()
                    if "snap" in argument:
                        self.assertEqual(func.name, "read_prior_bytes", f"{func.name} 在读 .raw 前绕过了凭据：reader({argument})")

        root = self._fresh_root("r39_material_preflight")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        path = "drawings/DRW-0001.md"
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="a")
        t2 = self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="b")
        raw1 = self._write_doc(root, path, self._drawing_md(1, p1, a1, [t1, t2]))
        inputs = review_checks.document_receipt_inputs(root, "drawing", path, raw1)
        adapter, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        result = doc_review.run_document_review(inputs, raw1, groups, self._probe_for(groups, 0), execute=adapter.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(result.ok, result.findings)
        ref = result.report["input"]["doc_receipt"]
        replay_args = {"file_reader": result.files.__getitem__, "raw": raw1, "upstream_excerpts": inputs["upstream_excerpts"], "trusted_exec_sha256": ref["exec_sha256"], "author_channel": author}
        self.assertTrue(inputs["pins"])
        self.assertTrue(inputs["upstream_excerpts"])
        intact = review_checks.verify_document_receipt(result.report, inputs["artifact"], inputs["scope"], root=root, **replay_args)
        self.assertTrue(intact["ok"], intact["findings"])
        excerpts_only = review_checks.verify_document_receipt(result.report, inputs["artifact"], inputs["scope"], **replay_args)
        self.assertFalse(excerpts_only["ok"])
        self.assertEqual(excerpts_only["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual({f["path"] for f in excerpts_only["findings"]}, {"/input/doc_receipt/exec/upstream_materials"})

        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, path, self._drawing_md(2, p1, a1, [t1, {**t2, "title": "b2"}]))
        self._receipt_binding_matrix(root, path, raw1, raw2, inputs, result, groups, author)
        forged_exec = json.loads(result.files[ref["exec_path"]])
        forged_exec["upstream_materials"][0]["rev"] += 1
        exec_raw = canonical.canonical_bytes(forged_exec) + b"\n"
        exec_sha = canonical.sha256_hex(exec_raw)
        forged_report = json.loads(json.dumps(result.report))
        ref = forged_report["input"]["doc_receipt"]
        exec_path = ref["exec_path"].replace(ref["exec_sha256"], exec_sha)
        ref.update(exec_path=exec_path, exec_sha256=exec_sha, exec_bytes_len=len(exec_raw))
        files = {key: data for key, data in result.files.items() if not key.endswith(".raw")}
        files[ref["exec_path"]] = exec_raw
        reads: list[str] = []

        def read_without_raw(label: str) -> bytes:
            reads.append(label)
            return files[label]

        bad_replay = review_checks.verify_document_receipt(forged_report, inputs["artifact"], inputs["scope"], root=root, **{**replay_args, "file_reader": read_without_raw, "trusted_exec_sha256": exec_sha})
        self.assertEqual(reads, [ref["path"], ref["exec_path"]])
        reads.clear()
        bad_prior = review_checks.document_receipt_inputs(root, "drawing", path, raw2, prior_report=forged_report, prior_file_reader=read_without_raw, prior_trusted_exec_sha256=exec_sha, prior_author_channel=author)
        self.assertEqual(reads, [ref["path"], ref["exec_path"]])
        for outcome in (bad_replay, bad_prior):
            self.assertFalse(outcome["ok"])
            self.assertEqual(outcome["code"], "E_REVIEW_RECORD_STALE")
            self.assertEqual([f["path"] for f in outcome["findings"]], ["/input/doc_receipt/exec/upstream_materials"])
        self.assertFalse(bad_prior["prior_check"]["missing_snapshot"])

        prd_path = root / "prd" / "PRD-0001.rev1.json"
        original = prd_path.read_bytes()
        escaped = original.replace(b'"REQ-01"', b'"\\u0052EQ-01"', 1)
        self.assertNotEqual(escaped, original)
        self.assertEqual(json.loads(escaped), json.loads(original))
        prd_path.write_bytes(escaped)
        changed_bytes = review_checks.verify_document_receipt(result.report, inputs["artifact"], inputs["scope"], root=root, **replay_args)
        self.assertFalse(changed_bytes["ok"])
        self.assertEqual(changed_bytes["code"], "E_REVIEW_RECORD_STALE")
        self.assertIn("/input/doc_receipt/exec/upstream_materials", [f["path"] for f in changed_bytes["findings"]])

        # 4) 归并层：原始 prior_chain 只许入站归并器枚举；节点缓存只有一个写者。
        chain_uses = [
            (func.name, node)
            for func in _iter_functions(checks) if func.name != "merge_prior_chain"
            for node in ast.walk(func) if isinstance(node, ast.Name) and node.id == "prior_chain"
        ]
        entry = reachable["document_receipt_inputs"]
        forwarded = [
            arg for node in ast.walk(entry) if isinstance(node, ast.Call) and _dotted(node.func) == "merge_prior_chain"
            for arg in node.args if isinstance(arg, ast.Name) and arg.id == "prior_chain" and isinstance(arg.ctx, ast.Load)
        ]
        self.assertEqual(len(forwarded), 1)
        self.assertEqual(chain_uses, [(entry.name, forwarded[0])], "原始 prior_chain 只可原样转交一次")
        writers: list[str] = []
        for func in _iter_functions(checks):
            for node in ast.walk(func):
                if (isinstance(node, ast.Assign) and any(isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == "node_cache" for target in node.targets)):
                    writers.append(func.name)
        self.assertEqual(sorted(set(writers)), ["_remember_node"], f"节点缓存写入者不唯一：{sorted(set(writers))}")

        # 5) I/O 层：删除 bytes|None 出口，禁止对读结果取下标、禁止先探测再读、禁止 OSError 降级为缺件。
        for module in _FACT_MODULES:
            tree = _source_tree(module)
            for func in _iter_functions(tree):
                returns_bytes_none = func.returns is not None and "bytes" in ast.unparse(func.returns) and "None" in ast.unparse(func.returns)
                self.assertFalse(returns_bytes_none, f"{module}.{func.name} 仍返回 bytes|None")
            for node in ast.walk(tree):
                if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Call) and str(_dotted(node.value.func)).split(".")[-1] == "read_once":
                    self.fail(f"{module} 对 read_once 结果取下标丢掉了三态：{ast.unparse(node)}")
                if isinstance(node, ast.ExceptHandler):
                    types = [ast.unparse(item) for item in (node.type.elts if isinstance(node.type, ast.Tuple) else [node.type] if node.type is not None else [])]
                    if "OSError" in types and not any("FileNotFoundError" in item or "KeyError" in item for item in types):
                        body = ast.unparse(node)
                        self.assertNotIn("'missing'", body, f"{module} 把 OSError 降级成缺件：{body[:120]}")
                        self.assertNotIn('"missing"', body, f"{module} 把 OSError 降级成缺件：{body[:120]}")
            for func in _iter_functions(tree):
                calls = _called_names(func)
                probes = calls & {"is_file", "exists"}
                reads = calls & {"read_bytes", "read_text", "read_once", "open"}
                self.assertFalse(probes and reads, f"{module}.{func.name} 仍先探测再读：探测 {sorted(probes)}，读取 {sorted(reads)}")

        # 6) 操作层：只有操作工厂建会话；评审路径不再自带 _SnapStore。
        snapshot_tree = _source_tree("doc_snapshot")
        factories = [func.name for func in _iter_functions(snapshot_tree) if any(isinstance(node, ast.Call) and str(_dotted(node.func)).split(".")[-1] == "SnapshotSession" for node in ast.walk(func))]
        self.assertEqual(sorted(set(factories)), ["open_operation"], f"只有操作工厂可建会话：{sorted(set(factories))}")
        for module in ("review_checks", "doc_review", "doc_facts", "doc_delta"):
            calls = _called_names(_source_tree(module))
            self.assertNotIn("SnapshotSession", calls, f"{module} 自行创建会话，绕过操作工厂")
            self.assertNotIn("_SnapStore", calls, f"{module} 仍用旧会话别名")

        # 7) 依赖方向：含局部 import 的生产图无强连通分量，且不再有指向 milestones 的评审依赖。
        modules = ("review_checks", "doc_review", "doc_delta", "doc_snapshot", "doc_facts", "milestones", "review_model", "review_store", "review_record_gate")
        graph = _production_graph(modules)
        cycles = [group for group in _strongly_connected(graph) if len(group) > 1]
        self.assertEqual(cycles, [], f"生产依赖环：{cycles}")
        for module in ("review_checks", "doc_snapshot", "doc_delta", "doc_facts"):
            self.assertNotIn("milestones", graph[module], f"{module} 仍依赖 milestones：{sorted(graph[module])}")

    def _receipt_binding_matrix(self, root, path, raw, next_raw, inputs, result, groups, author):
        """真实 baseline 包的副本，分别经过独立消费和历史前驱入口。"""
        source = result.report["input"]["doc_receipt"]
        canonical_raw = result.receipt["snapshot"]["path"]
        same_author = {key: groups[0][key] for key in ("provider", "model")}
        exec_path = "/input/doc_receipt/exec"
        receipt_path = "/input/doc_receipt"
        prior_path = "/input/prior"
        cases = (
            ("intact", "", ""),
            ("serialized report", "", ""),
            ("missing host digest", exec_path, f"{prior_path}/trusted_host"),
            ("malformed host digest", exec_path, f"{prior_path}/trusted_host"),
            ("wrong host digest", exec_path, f"{prior_path}/exec"),
            ("same author", f"{receipt_path}/independence", f"{receipt_path}/independence"),
            ("same author, missing snapshot", f"{receipt_path}/independence", f"{receipt_path}/independence"),
            ("wrong snapshot address, same bytes", f"{receipt_path}/snapshot", f"{prior_path}/artifact"),
            ("wrong receipt type", f"{receipt_path}/artifact", f"{prior_path}/artifact"),
            ("empty material declarations", f"{exec_path}/upstream_materials", f"{exec_path}/upstream_materials"),
            ("explicit material conflict", "/input/materials", None),
        )

        for label, standalone, historical in cases:
            for entry, finding in (("standalone", standalone), ("historical", historical)):
                if finding is None:
                    continue
                with self.subTest(entry=entry, contradiction=label):
                    report = json.loads(result.report_bytes if label == "serialized report" else json.dumps(result.report))
                    ref = report["input"]["doc_receipt"]
                    receipt = json.loads(result.files[source["path"]])
                    execution = json.loads(result.files[source["exec_path"]])
                    files = dict(result.files)
                    host_sha = canonical.sha256_hex(result.files[source["exec_path"]])
                    actual_author, material_args = author, {}
                    if label.startswith("same author"):
                        actual_author = same_author
                    if label == "same author, missing snapshot":
                        del files[canonical_raw]
                    if label == "wrong snapshot address, same bytes":
                        alias = canonical_raw.replace("/snapshots/", "/other-snapshots/")
                        files[alias] = files[canonical_raw]
                        receipt["snapshot"]["path"] = alias
                    if label == "wrong receipt type":
                        receipt["type"] = "prd"
                    if label == "empty material declarations":
                        report["input"].update(pins=[], materials={path: inputs["artifact"]["sha256"]})
                        receipt.update(pins=[], upstream_lines={})
                        execution["upstream_materials"] = []
                    if label == "explicit material conflict":
                        conflicting = {**inputs["materials"], path: "f" * 64}
                        material_args["expected_materials"] = conflicting

                    for role, obj, key in (("receipts", receipt, ""), ("exec", execution, "exec_")):
                        data = canonical.canonical_bytes(obj) + b"\n"
                        digest = canonical.sha256_hex(data)
                        address = f"{source[key + 'path'].rsplit('/', 2)[0]}/{role}/{digest}.json"
                        ref.update({key + "path": address, key + "sha256": digest, key + "bytes_len": len(data)})
                        files[address] = data
                        if role == "exec":
                            host_sha = digest
                    anchor = {"missing host digest": None, "malformed host digest": "bad", "wrong host digest": "f" * 64}.get(label, host_sha)
                    reads, seals, calls = [], [], []
                    original = review_checks.seal_prior_bytes

                    def read(address):
                        reads.append(address)
                        return files[address]

                    def issue(*args, **kwargs):
                        result = original(*args, **kwargs)
                        if type(result).__name__ == "SealedBytes":
                            seals.append(result.path)
                        return result

                    with patch.object(review_checks, "seal_prior_bytes", issue):
                        if entry == "standalone":
                            operation_args = {} if label == "empty material declarations" else {"root": root}
                            host_args = {} if anchor is None else {"trusted_exec_sha256": anchor}
                            outcome = review_checks.verify_document_receipt(
                                report, inputs["artifact"], inputs["scope"], file_reader=read, raw=raw,
                                author_channel=actual_author, **operation_args, **host_args, **material_args,
                            )
                        else:
                            outcome = review_checks.document_receipt_inputs(
                                root, "drawing", path, next_raw, prior_report=report, prior_file_reader=read,
                                prior_trusted_exec_sha256=anchor, prior_author_channel=actual_author,
                            )
                            answer = self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"]))
                            adapter, _, _ = self._doc_adapter(answer)

                            def execute(group, request):
                                calls.append(request)
                                return adapter.execute(group, request)

                            doc_review.run_document_review(
                                outcome, next_raw, groups, self._probe_for(groups, 0), execute=execute,
                                request=channel_adapter.ExecRequest, author_channel=author,
                            )
                    observed = (
                        len(seals), reads.count(canonical_raw), sum(key.endswith(".raw") for key in reads),
                        [item["path"] for item in outcome["findings"]], len(calls),
                        outcome.get("prior_check", {}).get("missing_snapshot", False),
                    )
                    expected = (0, 0, 0, [finding], 0, False) if finding else (1, 1, 1, [], int(entry == "historical"), False)
                    self.assertEqual(observed, expected, f"R44 {entry}: {label}: {outcome['findings'][:1]}")

        reads = []

        def read_excerpt_package(address):
            reads.append(address)
            return result.files[address]

        with patch.object(review_checks, "seal_prior_bytes", side_effect=AssertionError("摘录重建不得签发凭据")):
            rebuilt = review_checks.verify_document_receipt(
                result.report, inputs["artifact"], inputs["scope"], raw=raw, file_reader=read_excerpt_package,
                require_execution=False, upstream_excerpts=inputs["upstream_excerpts"],
                expected_pins=inputs["pins"], expected_materials=inputs["materials"],
            )
        self.assertTrue(rebuilt["ok"], rebuilt["findings"])
        self.assertEqual(rebuilt["coverage"], inputs["scope"])
        self.assertEqual([address for address in reads if address.endswith(".raw")], [])

    def test_prior_metadata_conflicts_outrank_missing_snapshot(self) -> None:
        root = self._fresh_root("r44c_prior_metadata")
        reqs, acs = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs, acs)
        path = "arch/ARCH-0001.md"
        raw = self._write_doc(root, path, self._arch_md(1, prd_pin, ["REQ-01", "REQ-02"]))
        inputs = review_checks.document_receipt_inputs(root, "arch", path, raw)
        self.assertEqual(inputs["axes"]["mode"], "baseline")
        rubric, lines = self._arch_rubric_payload()
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        for row in lines.values():
            row["focus"].sort()
        adapter, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        bundle = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups, 0), execute=adapter.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        self.assertTrue(bundle.receipt["upstream_lines"])
        self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        next_raw = self._write_doc(root, path, self._arch_md(2, prd_pin, ["REQ-01"]))
        original = review_checks.seal_prior_bytes
        raw_path = bundle.receipt["snapshot"]["path"]
        for field in (None, "upstream_lines", "shard_count", "shards_sha256"):
            with self.subTest(field=field):
                report = json.loads(bundle.report_bytes)
                ref = report["input"]["doc_receipt"]
                files = dict(bundle.files)
                if field:
                    del files[raw_path]
                if field == "upstream_lines":
                    altered = {**bundle.receipt, field: {}}
                    data = canonical.canonical_bytes(altered) + b"\n"
                    files[self._rebind_bundle_blob(ref, data)] = data
                elif field == "shard_count":
                    ref[field] += 1
                elif field == "shards_sha256":
                    ref[field] = "0" * 64
                reads, seals, calls = [], [], []

                def read(address):
                    reads.append(address)
                    return files[address]

                def issue(*args, **kwargs):
                    result = original(*args, **kwargs)
                    if isinstance(result, review_checks.SealedBytes):
                        seals.append(result.path)
                    return result

                def execute(group, request):
                    calls.append(request)
                    return adapter.execute(group, request)

                with patch.object(review_checks, "seal_prior_bytes", issue):
                    outcome = review_checks.document_receipt_inputs(
                        root, "arch", path, next_raw, prior_report=report, prior_file_reader=read,
                        prior_trusted_exec_sha256=self._exec_host(bundle, author)["trusted_exec_sha256"],
                        prior_author_channel=author,
                    )
                    doc_review.run_document_review(
                        outcome, next_raw, groups, self._probe_for(groups, 0), execute=execute,
                        request=channel_adapter.ExecRequest, author_channel=author,
                    )
                paths = [f["path"] for f in outcome["prior_check"]["findings"]]
                raw_reads = [address for address in reads if address.endswith(".raw")]
                if field is None:
                    self.assertTrue(outcome["prior_check"]["receipt_verified"], outcome["findings"])
                    self.assertEqual((seals, raw_reads, len(calls), paths), ([raw_path], [raw_path], 1, []))
                else:
                    finding = "evidence_shards" if field == "shard_count" else field
                    self.assertEqual(
                        (len(seals), len(raw_reads), len(calls), paths, outcome["prior_check"]["missing_snapshot"]),
                        (0, 0, 0, [f"/input/doc_receipt/{finding}"], False),
                    )
                    self.assertEqual(outcome["code"], "E_REVIEW_RECORD_STALE")

    def _r44c_drawing_bundle(self, name, *, cross=False):
        root = self._fresh_root(name)
        reqs, acs = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs, acs)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        task = self._make_task("T01", prd_pin, ["REQ-01"], ["AC-01"], title="review")
        drawing_id = "DRW-0001"
        if cross:
            upstream = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd_pin, arch_pin, [task]))
            self._register_drawing(root, 1, upstream)
            task = {**task, "depends_on": ["DRW-0001/T01"]}
            drawing_id = "DRW-0002"
        path = f"drawings/{drawing_id}.md"
        raw = self._write_doc(root, path, self._drawing_md(1, prd_pin, arch_pin, [task], drawing_id=drawing_id))
        inputs = review_checks.document_receipt_inputs(root, "drawing", path, raw)
        self.assertTrue(inputs["ok"], inputs["findings"])
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        rubric = self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref=f"{drawing_id}/T01")
        adapter, _, _ = self._doc_adapter(self._clear_items_ans(rubric))
        bundle = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups, 0), execute=adapter.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        return root, raw, inputs, bundle, self._exec_host(bundle, author)

    def test_replay_preserves_sealed_json_when_reader_reuses_bytearray(self) -> None:
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r44c_mutable_json")
        ref = bundle.report["input"]["doc_receipt"]
        buffers = {ref[key]: bytearray(bundle.files[ref[key]]) for key in ("path", "exec_path")}
        issued = []
        original = review_checks.seal_prior_bytes

        def issue(*args, **kwargs):
            result = original(*args, **kwargs)
            if isinstance(result, review_checks.SealedBytes):
                issued.append(result)
            return result

        def read(address):
            if address in buffers:
                return buffers[address]
            if address == bundle.receipt["snapshot"]["path"]:
                self.assertEqual(len(issued), 1)
                for buffer in buffers.values():
                    buffer[:] = b"{}"
            return bundle.files[address]

        with patch.object(review_checks, "seal_prior_bytes", issue):
            replay = review_checks.verify_document_receipt(
                bundle.report, inputs["artifact"], inputs["scope"], root=root, raw=raw, file_reader=read, **host,
            )
        self.assertTrue(replay["ok"], replay["findings"])
        self.assertEqual(list(buffers.values()), [b"{}", b"{}"])
        for field, key in (("receipt", "path"), ("execution", "exec_path")):
            sealed = getattr(issued[0], field)
            self.assertIs(type(sealed), bytes)
            self.assertEqual(sealed, bundle.files[ref[key]])

    def test_replay_rejects_pin_order_changes(self) -> None:
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r44c_pin_order")
        self.assertEqual(len(inputs["pins"]), 2)
        for source in ("intact", "report", "receipt", "expected_pins"):
            with self.subTest(source=source):
                report = json.loads(bundle.report_bytes)
                files, expected = dict(bundle.files), tuple(inputs["pins"])
                if source == "report":
                    report["input"]["pins"].reverse()
                elif source == "receipt":
                    receipt = {**bundle.receipt, "pins": list(reversed(bundle.receipt["pins"]))}
                    data = canonical.canonical_bytes(receipt) + b"\n"
                    files[self._rebind_bundle_blob(report["input"]["doc_receipt"], data)] = data
                elif source == "expected_pins":
                    expected = expected[::-1]
                replay = review_checks.verify_document_receipt(
                    report, inputs["artifact"], inputs["scope"], root=root, raw=raw,
                    file_reader=files.__getitem__, expected_pins=expected, **host,
                )
                if source == "intact":
                    self.assertTrue(replay["ok"], replay["findings"])
                else:
                    self.assertEqual(replay["code"], "E_REVIEW_RECORD_STALE")
                    self.assertEqual([f["path"] for f in replay["findings"]], ["/input/pins"])

    def test_replay_reports_unreadable_cross_drawing_registry(self) -> None:
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r44c_cross_registry", cross=True)
        replay_args = dict(root=root, raw=raw, file_reader=bundle.files.__getitem__, **host)
        intact = review_checks.verify_document_receipt(bundle.report, inputs["artifact"], inputs["scope"], **replay_args)
        self.assertTrue(intact["ok"], intact["findings"])
        self._write_doc(root, "drawings/REGISTRY.json", "{")
        stale = review_checks.verify_document_receipt(bundle.report, inputs["artifact"], inputs["scope"], **replay_args)
        self.assertEqual(stale["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in stale["findings"]], ["/registry"])
        self.assertIn("REGISTRY.json", stale["findings"][0]["message"])

    def test_binding_rejection_does_not_claim_rebuilt_coverage(self) -> None:
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r44c_unchecked_coverage")
        reads = []

        def read(address):
            reads.append(address)
            return bundle.files[address]

        report = bundle.report
        pair = doc_review.scope_pairs(inputs["scope"])[0]
        stale = review_checks.verify_document_receipt(
            report, inputs["artifact"], inputs["scope"], root=root, raw=raw, file_reader=read,
            expected_missing={pair: "missing_prior_report"}, author_channel=host["author_channel"],
        )
        ref = report["input"]["doc_receipt"]
        self.assertEqual(reads, [ref["path"], ref["exec_path"]])
        self.assertEqual(stale["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual([f["path"] for f in stale["findings"]], ["/input/doc_receipt/exec"])

    def _install_provisional_arch(self, root: Path, rev: int, prd_pin: dict, comp_reqs: list[str], provisional: list[tuple[str, str]]) -> dict:
        """注册带快照的 ARCH 并追加两条 ``arch.module.provisional``（复现真实账本 1664/1665）。"""
        from codist import arch_snapshot
        md = self._arch_md(rev, prd_pin, comp_reqs)
        block, _ = arch_schema.parse(md)
        assert block is not None
        digest = arch_schema.content_digest(block)
        snapshot = arch_snapshot.write_snapshot(root, "ARCH-0001", rev, md)
        self._write_doc(root, f"arch/ARCH-0001.rev{rev}.md", md)
        reg_path = root / "arch" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["archs"] if reg_path.exists() else []
        entries = [e for e in entries if e["revision"] != rev] + [{"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest, "prd": self._pin_ref(prd_pin)}]
        self._write_doc(root, "arch/REGISTRY.json", json.dumps({"schema": "codist/arch-registry@1", "archs": entries}, ensure_ascii=False, indent=2) + "\n")
        ledger = Ledger(root)
        fixture_append(ledger, "arch.registered", {"role": "validator", "id": "codist.arch"}, {"kind": "arch", "id": "ARCH-0001", "rev": rev}, {"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest, "prd": self._pin_ref(prd_pin), "schema": arch_schema.SNAPSHOT_EVENT_SCHEMA, "snapshot": snapshot}, at=f"2026-12-01T10:1{rev}:00+08:00")
        for module, layer in provisional:
            ledger.append("arch.module.provisional", {"role": "supervisor", "id": "codist.supervisor"}, {"kind": "arch", "id": "ARCH-0001", "rev": rev}, {"module": module, "layer": layer, "reason": "r33 fixture"}, at=f"2026-12-01T10:2{rev}:00+08:00")
        return {"kind": "arch", "id": "ARCH-0001", "rev": rev, "hash": digest}

    def test_operation_reads_with_provisional_history(self) -> None:
        """R33 P1-10：一次操作只有一份已验事件视图；材料各读一次，账本完整性读次单列并归因 ratchet_inputs。"""
        from codist import ratchet_inputs
        root = self._fresh_root("r33_provisional_reads")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._install_provisional_arch(root, 1, p1, ["REQ-01", "REQ-02"], [("prov_alpha", "domain"), ("prov_beta", "domain")])
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="prov")
        raw = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1]))
        self._register_drawing(root, 1, raw)
        integrity: list[int] = []
        original = ratchet_inputs._registered_arch_snapshot
        def _counted(inner_root, payload):
            integrity.append(payload.get("revision"))
            return original(inner_root, payload)
        with patch.object(ratchet_inputs, "_registered_arch_snapshot", _counted), _read_counter() as counts:
            out = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw)
        self.assertTrue(out["ok"], out["findings"])
        self.assertIsNotNone(out["machine_facts"]["arch"])
        arch_path = (root / "arch" / "ARCH-0001.rev1.md").resolve()
        self.assertEqual(integrity, [1, 1], "两条 provisional 事件必须各读一次 ARCH 快照（账本完整性读次）")
        self.assertEqual(counts.get(arch_path, 0) - len(integrity), 1, f"ARCH 作为评审材料必须只读一次：{counts}")
        self.assertEqual(counts.get((root / "prd" / "PRD-0001.rev1.json").resolve()), 1, counts)
        self.assertLessEqual(counts.get((root / "arch" / "REGISTRY.json").resolve(), 0), 1, f"注册表按操作只解析一次：{counts}")
        self.assertLessEqual(counts.get((root / "drawings" / "REGISTRY.json").resolve(), 0), 1, f"注册表按操作只解析一次：{counts}")
        self.assertLessEqual(max(counts.values()), 3, f"材料路径不得超过 1 次评审读 + 2 次账本完整性读：{counts}")

    def test_axes_and_registry_share_operation_view(self) -> None:
        """R33 P1-10：三轴的事件计数与 stage 来自同一份已验事件视图；注册表只解析一次。"""
        from codist import review_store
        root = self._fresh_root("r33_shared_view")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="view")
        raw = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1]))
        self._register_drawing(root, 1, raw)
        views: list[list[dict]] = []
        original = Ledger.verified_events
        def _capture(inner_self):
            events = original(inner_self)
            views.append(events)
            return events
        with patch.object(Ledger, "verified_events", _capture):
            out = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw)
        self.assertTrue(out["ok"], out["findings"])
        self.assertEqual(len(views), 1, f"一次操作只许一份已验事件视图，实际 {len(views)}")
        counts: dict[str, int] = {}
        for event in views[0]:
            counts[event["type"]] = counts.get(event["type"], 0) + 1
        self.assertEqual(out["axes"]["evidence"]["ledger_event_counts"], counts, "三轴事件计数必须来自同一份事件视图")
        self.assertEqual(out["axes"]["stage"], review_checks.review_model.stage_from_events(views[0], "drawing", "drawings/DRW-0001.md"))

    def test_verified_machine_facts_on_all_entries(self) -> None:
        """R33 P1-1：事实只消费已验视图；ARCH 核注册内容哈希；计划用首读状态；arch_candidates 无会话也核投影。"""
        root = self._fresh_root("r33_verified_facts")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        reqs2 = [reqs[0], {**reqs[1], "statement": "改动后的需求二"}]
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs))
        self._register_prd(root, 2, reqs2, acs)
        plan = {"schema": milestones.PLAN_SCHEMA, "prd": self._pin_ref(p1), "arch": self._pin_ref(a1), "milestones": [{"id": "M1", "scope": "s", "after": [], "from_state": "init", "to_state": "done"}], "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M1"}}
        self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
        in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=None)
        self.assertTrue(in2["ok"], in2["findings"])
        self.assertEqual(in2["machine_facts"]["impact"]["arch"], ["core"], in2["machine_facts"]["impact"])
        # (a) 合法围栏里删掉组件的 req_refs：ARCH 内容哈希与注册不符 → 必阻断，影响面不得缩小
        arch_path = root / "arch" / "ARCH-0001.rev1.md"
        original_arch = arch_path.read_bytes()
        block = json.loads(original_arch.decode("utf-8").split("```codist-arch", 1)[1].split("```", 1)[0])
        block["components"] = [{"id": "core", "rejects": ["ui"]}]
        # 让账本/注册表仍记原哈希：只改磁盘正文（内容哈希核验必须拦住）
        arch_path.write_text(f"# ARCH-0001 rev1\n\n```codist-arch\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8")
        tampered = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2)
        self.assertFalse(tampered["ok"], "删掉组件 req_refs 后影响面会缩小，必须按注册内容哈希阻断")
        self.assertIn(tampered["code"], ("E_REVIEW_RECORD_STALE", "E_RUBRIC_FACTS_UNREADABLE"))
        self.assertNotEqual(tampered["machine_facts"].get("impact", {}).get("arch"), [], tampered["machine_facts"])
        arch_path.write_bytes(original_arch)
        # (b) 计划只在本操作内首读：首读之后文件被移走，本操作仍用首读计划；
        #     而**新**操作不得沿用旧计划（禁止跨操作缓存 —— 那才是真缺陷）。
        from codist import doc_snapshot

        plan_path = root / "docs" / "plan.milestones.json"
        original_plan = plan_path.read_bytes()
        plan_reads: list[int] = []
        real_plan = doc_snapshot.SnapshotSession.plan

        def _plan_then_remove(inner_self: Any) -> dict[str, Any]:
            snapshot = real_plan(inner_self)
            if not plan_reads:
                plan_reads.append(1)
                plan_path.unlink(missing_ok=True)
            return snapshot

        with patch.object(doc_snapshot.SnapshotSession, "plan", _plan_then_remove):
            in_first = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2)
        self.assertTrue(in_first["ok"], in_first["findings"])
        self.assertEqual(in_first["machine_facts"]["impact"].get("milestones"), ["M1"], in_first["machine_facts"])
        self.assertTrue(plan_reads, "计划必须被读到一次")
        self.assertFalse(plan_path.exists(), "夹具必须已经移走计划文件")
        try:
            in_moved = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2)
            self.assertTrue(in_moved["ok"], in_moved["findings"])
            self.assertFalse(
                in_moved["machine_facts"]["impact"].get("milestones"),
                "新操作不得沿用上一个操作的计划：缺计划时影响面必须为空",
            )
        finally:
            plan_path.write_bytes(original_plan)
        # (c) arch_candidates 无会话入口也必须核图纸投影的 json_hash
        self._register_drawing(root, 1, self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [self._make_task("T01", p1, ["REQ-01"], ["AC-01"])])))
        proj = root / "drawings" / "DRW-0001.rev1.json"
        proj_obj = json.loads(proj.read_text(encoding="utf-8"))
        proj.write_text(json.dumps(proj_obj, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
        candidates, problems = review_checks.arch_candidates(root)
        self.assertTrue(problems, "只改投影排版也必须被 json_hash 拦住")
        self.assertTrue(any("drawings/DRW-0001.rev1.json" in item["path"] for item in problems), problems)

    def test_merged_prior_outcomes_are_cached(self) -> None:
        """R33 P1-4：先归并同版声明再验证；非法链键零派发；每版结果（含失败）只验一次。"""
        from collections.abc import Mapping

        root = self._fresh_root("r33_merged_prior")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1, t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="m"), self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="n")
        raw1 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T17:00:00+08:00")
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p1, a1, [t1, {**t2, "title": "n2"}]))
        calls: list[object] = []
        # 单侧字段：直接前报省略显式 raw，prior_chain[1] 给出与报告 SHA 冲突的 raw → 必须验链侧独有字节
        chain_conflict = self._chain_entry(res1, author, raw=b"forged-bytes")
        conflict_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, prior_report=res1.report, prior_file_reader=res1.files.__getitem__, prior_trusted_exec_sha256=res1.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: chain_conflict})
        self.assertFalse(conflict_in["ok"], "链侧独有的矛盾 raw 不得因单侧缺字段被跳过")
        self.assertEqual(conflict_in["code"], "E_REVIEW_RECORD_STALE")
        # 非法链键（含不会被遍历到的版本）在传输前拒：True / 1.0 / "1"
        for bad_key in (True, 1.0, "1", 0, -1, 3):
            bad_chain = {bad_key: self._chain_entry(res1, author, raw=raw1)}
            bad_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, prior_report=res1.report, prior_artifact_raw=raw1, prior_file_reader=res1.files.__getitem__, prior_trusted_exec_sha256=res1.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain=bad_chain)
            if bad_key == 1:
                continue
            self.assertFalse(bad_in["ok"], f"非法 prior_chain 键 {bad_key!r} 必须在验证前拒绝")
            res_bad = doc_review.run_document_review(bad_in, raw2, groups, self._probe_for(groups, 0), execute=lambda req: calls.append(req), request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T17:02:00+08:00")
            self.assertFalse(res_bad.ok)
            self.assertEqual(calls, [])
        # 每版只验一次：同名前驱节点失败结果也必须入缓存，不因未成功而重读 receipt/exec
        bad_files = dict(res1.files)
        receipt_path = res1.report["input"]["doc_receipt"]["path"]
        bad_files[receipt_path] = b"{}"
        verifications: list[str] = []
        original = review_checks.verify_node
        def _counted_node(claim, operation, replay):
            verifications.append(str(claim.get("rev") if isinstance(claim, Mapping) else claim))
            return original(claim, operation, replay)
        with patch.object(review_checks, "verify_node", _counted_node):
            first = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw2, prior_report=res1.report, prior_file_reader=bad_files.__getitem__, prior_trusted_exec_sha256=res1.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author, prior_chain={1: self._chain_entry(res1, author, files=bad_files)})
        self.assertFalse(first["ok"])
        self.assertEqual(sorted(set(verifications)), ["1"], f"同一版本不得重复核验：{verifications}")

    def test_snapshot_outcomes_and_binding_order(self) -> None:
        """R33 P1-9/P2-7：三态穷尽（缺件/目录/权限）；首读与命中同一升级路径，失败绑定不污染缓存。"""
        from unittest import mock
        root = self._fresh_root("r33_snapshot_outcomes")
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "plan.milestones.json").write_text("{}", encoding="utf-8")
        session = review_checks.open_operation(root).session
        self.assertEqual(session.read_once("docs/missing.json"), ("missing", None, ""))
        (root / "docs" / "adir").mkdir()
        status, raw, detail = session.read_once("docs/adir")
        self.assertEqual(status, "io_error", "目录不是缺件：必须是可区分的 I/O 故障")
        denied = root / "docs" / "denied.json"
        denied.write_text("{}", encoding="utf-8")
        original = Path.read_bytes
        def _deny(self, *args, **kwargs):
            if self.name == "denied.json":
                raise PermissionError("denied")
            return original(self, *args, **kwargs)
        with mock.patch.object(Path, "read_bytes", _deny):
            status, _raw, detail = session.read_once("docs/denied.json")
        self.assertEqual(status, "io_error", detail)
        # 缺件与 I/O 故障不得等价：同一路径两种状态必须是不同值
        self.assertNotEqual(session.read_once("docs/missing.json")[0], session.read_once("docs/adir")[0])

        # P2-7 / R34①：先无 SHA 加载归档，再传“正确 SHA + 错误 path”不得把缓存升成 raw_trusted=True。
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01"])
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="bind")
        raw = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1]))
        self._register_drawing(root, 1, raw)
        operation = review_checks.open_operation(root)
        first, first_findings = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc"}, store=operation.session)
        self.assertIsNotNone(first)
        self.assertEqual(first_findings, [])
        self.assertFalse(first.raw_trusted)
        bad, bad_findings = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc", "raw_sha256": first.raw_sha256, "path": "drawings/archive/DRW-0001.rev1.md"}, store=operation.session)
        self.assertIsNone(bad)
        self.assertEqual(bad_findings[0]["code"], "E_REVIEW_RECORD_STALE")
        third, third_findings = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc"}, store=operation.session)
        self.assertIsNotNone(third)
        self.assertEqual(third_findings, [])
        self.assertFalse(third.raw_trusted, "失败的绑定不得把缓存升级成 raw_trusted=True")
        self.assertIsNone(third.tinfo)
        # 正确绑定仍然升级，且只读一次
        with _read_counter() as counts:
            good, good_findings = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc", "raw_sha256": first.raw_sha256, "path": first.path}, store=operation.session)
        self.assertEqual(good_findings, [])
        self.assertTrue(good.raw_trusted)
        self.assertIsNotNone(good.tinfo)
        self.assertLessEqual(max(counts.values(), default=0), 1, counts)

    def test_document_module_budgets_and_diagnostics(self) -> None:
        """R33 P2-13/P3-6：行数硬顶、新模块零分号与正常排版；坏 JSON 诊断锁定旧 read_text 换行视图。"""
        caps = {"doc_facts": 400, "doc_materials": 400, "doc_snapshot": 400, "doc_delta": 400, "doc_review": 400, "doc_receipt_binding": 400, "review_checks": 1817, "review_store": 1202, "review_model": 616, "milestones": 948}
        for module, cap in caps.items():
            path = _SRC_CODIST / f"{module}.py"
            self.assertTrue(path.is_file(), f"缺少模块 {path}")
            lines = len(path.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(lines, cap, f"{module}.py 行数 {lines} 超过上限 {cap}")
        for module in ("doc_facts", "doc_materials", "doc_snapshot", "doc_delta", "doc_receipt_binding"):
            source = (_SRC_CODIST / f"{module}.py").read_text(encoding="utf-8")
            semicolons = [token for token in tokenize.generate_tokens(io.StringIO(source).readline) if token.type == tokenize.OP and token.string == ";"]
            self.assertEqual(semicolons, [], f"{module}.py 有语句分号（禁止压行）")
            tree = ast.parse(source)
            for func in _iter_functions(tree):
                same_line: dict[int, int] = {}
                for node in ast.walk(func):
                    if isinstance(node, ast.stmt):
                        same_line[node.lineno] = same_line.get(node.lineno, 0) + 1
                self.assertLessEqual(max(same_line.values(), default=1), 1, f"{module}.{func.name} 有多条语句挤在同一行")
                self.assertLessEqual(_ifexp_depth(func), 1, f"{module}.{func.name} 存在嵌套条件表达式")
        from codist import review_store
        root = self._fresh_root("r33_bad_json_detail")
        with self.assertRaises(review_store.StoreError) as caught:
            review_store._verify_content_bytes("prd", "PRD-0001", 1, b"{\r?", "0" * 64)
        self.assertIn("line 2 column 1", caught.exception.detail, caught.exception.detail)

    def test_failed_binding_does_not_escalate_cache(self) -> None:
        """R34 风险红灯①：失败的绑定不得升级 raw_trusted（含“正确 SHA + 错误 path”）。"""
        root = self._fresh_root("r34_binding_escalation")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01"])
        raw = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [self._make_task("T01", p1, ["REQ-01"], ["AC-01"])]))
        self._register_drawing(root, 1, raw)
        operation = review_checks.open_operation(root)
        loose, _ = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc"}, store=operation.session)
        self.assertIsNotNone(loose)
        self.assertFalse(loose.raw_trusted)
        wrong_path, findings = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc", "raw_sha256": loose.raw_sha256, "path": "drawings/DRW-0001.rev1.json"}, store=operation.session)
        self.assertIsNone(wrong_path)
        self.assertEqual(findings[0]["code"], "E_REVIEW_RECORD_STALE")
        again, _ = review_checks.load_snapshot(root, ("drawing", "DRW-0001", 1), {"role": "doc"}, store=operation.session)
        self.assertFalse(again.raw_trusted, "错误 path 的失败绑定污染了基础快照缓存")
        self.assertIsNone(again.tinfo)

    def test_standalone_replay_checks_exec_materials_before_raw(self) -> None:
        """R34 风险红灯②：独立重放先比 exec 材料清单与身份，缺材料时 .raw 读取次数为 0。"""
        root = self._fresh_root("r34_replay_order")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1, t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="o"), self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="p")
        raw = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1, t2]))
        inputs = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw)
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res = doc_review.run_document_review(inputs, raw, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-03T17:10:00+08:00")
        self.assertTrue(res.ok, res.findings)
        # 合法 baseline 报告 + 合法 receipt/mode，只把 exec.upstream_materials 清空（合法字段被删）
        rec = json.loads(json.dumps(res.receipt))
        ref = res.report["input"]["doc_receipt"]
        exec_obj = json.loads(res.files[ref["exec_path"]].decode("utf-8"))
        exec_obj.pop("upstream_materials", None)
        exec_raw = canonical.canonical_bytes(exec_obj) + b"\n"
        host_exec_sha256 = canonical.sha256_hex(exec_raw)
        exec_path = ref["exec_path"].replace(ref["exec_sha256"], host_exec_sha256)
        files = dict(res.files)
        files[exec_path] = exec_raw
        rep = json.loads(json.dumps(res.report))
        rep["input"]["doc_receipt"].update({"exec_path": exec_path, "exec_sha256": host_exec_sha256, "exec_bytes_len": len(exec_raw)})
        reads: list[str] = []
        def _reader(path: str) -> bytes:
            reads.append(path)
            return files[path]
        out = review_checks.verify_document_receipt(rep, inputs["artifact"], inputs["scope"], file_reader=_reader, raw=raw, require_execution=True, root=root, trusted_exec_sha256=host_exec_sha256, author_channel=author)
        self.assertFalse(out["ok"])
        self.assertTrue(any("upstream_materials" in str(item.get("path", "")) for item in out["findings"]), out["findings"])
        self.assertEqual([path for path in reads if "/snapshots/" in path or path.endswith(".raw")], [], "exec 材料清单缺项时不得先读 .raw")

    # ---- AC-235 门级用例：T03 接上 CLI 后在同一方法里追加 CLI 路径断言 ----

    def _ac235_case(self) -> tuple[Path, list[dict], dict, str, bytes, dict, doc_review.DocReviewResult]:
        """一份可重放的 PRD baseline 评审结果；四个 AC-235 用例共用同一形状。"""
        root = self._fresh_root("ac235")
        groups = self._groups()
        author = {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"
        reqs, acs = self._sample_reqs_acs()
        raw = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(1, reqs, acs))
        inputs = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw)
        self.assertTrue(inputs["ok"], inputs["findings"])
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        res = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups, 0), execute=adp.execute,
            request=channel_adapter.ExecRequest, author_channel=author, at=at,
        )
        self.assertTrue(res.ok, res.findings)
        return root, groups, author, at, raw, inputs, res

    def test_nonindependent_reviewer_rejected(self) -> None:
        """AC-235/c1：评审通道与作者通道相同时消费端必须拒绝，不得凭报告自报独立性放行。"""
        first = self._groups()[0]
        cases = [
            ("same", {"provider": first["provider"], "model": first["model"]}, first, 0),
            ("unknown", {}, first, 0),
            ("write", None, {**first, "read_only": False}, 0),
            ("self-report", None, first, "unbound"),
            ("fake", None, {**first, "channel": "fake"}, 0),
        ]
        for name, author, group, operation in cases:
            with self.subTest(cli=name):
                root, path, inputs = self._cli_prd(name, author=author)
                code, _, err, formal, prompts, _ = self._cli_candidate(
                    root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()),
                    groups=[group], plan=(operation,))
                self.assertNotEqual(code, 0, err)
                self.assertFalse(formal.exists())
                if name in {"write", "fake"}:
                    self.assertFalse(prompts)
                failures = self._cli_failures(root)
                failed = failures[-1]
                self.assertIsNone(failed["attempt"])
                self.assertIs(failed["reviewer"]["independence_declared"], False)
                self.assertEqual(failed["verdict"], "fail")
                self.assertIn("E_REVIEW_RECORD_STALE", {f["code"] for f in self._cli_gate(root, inputs)})
        _root, groups, author, _at, raw, inputs, res = self._ac235_case()
        same_as_author = {"provider": groups[0]["provider"], "model": groups[0]["model"]}
        exec_path = res.report["input"]["doc_receipt"]["exec_path"]
        trusted_exec_sha256 = canonical.sha256_hex(res.files[exec_path])
        out = review_checks.verify_document_receipt(
            res.report, inputs["artifact"], inputs["scope"],
            file_reader=res.files.__getitem__, raw=raw, author_channel=same_as_author, trusted_exec_sha256=trusted_exec_sha256,
        )
        self.assertFalse(out["ok"], out.get("findings"))
        self.assertEqual(out["code"], "E_REVIEW_RECORD_STALE")
        ok = review_checks.verify_document_receipt(
            res.report, inputs["artifact"], inputs["scope"],
            file_reader=res.files.__getitem__, raw=raw, author_channel=author, trusted_exec_sha256=trusted_exec_sha256,
        )
        self.assertTrue(ok["ok"], ok["findings"])

    def test_tampered_receipt_rejected(self) -> None:
        """AC-235/c2：改执行收据的退出码后，消费端独立重算哈希并拒绝，不信任报告自报。"""
        root, path, inputs = self._cli_prd("cli-tamper")
        code, output, err, formal, _, _ = self._cli_candidate(root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()))
        self.assertEqual(code, 0, (output, err))
        report, ref, _ = self._cli_receipts(root, formal)
        self.assertIn("E_REVIEW_RECORD_STALE", {f["code"] for f in self._cli_gate(root, inputs)},
                      "report digest is not an independent host pin")
        self._bind_doc(root, inputs["artifact"], digest=ref["exec_sha256"])
        self.assertEqual(self._cli_gate(root, inputs), [])
        receipt = json.loads((root / ref["path"]).read_bytes())
        mutated = {**report, "reviewer": {**report["reviewer"], "independence_declared": False}}
        for target, bad in (
            (formal, canonical.canonical_bytes(mutated)),
            (root / ref["exec_path"], None),
            (root / receipt["answer_files"][0]["path"], b"{}"),
            (root / path, (root / path).read_bytes() + b"\nchanged\n"),
        ):
            with self.subTest(target=target.name):
                original = target.read_bytes()
                if bad is None:
                    target.unlink()
                else:
                    target.write_bytes(bad)
                self.assertIn("E_REVIEW_RECORD_STALE", {f["code"] for f in self._cli_gate(root, inputs)})
                target.write_bytes(original)
        _root, _groups, author, _at, raw, inputs, res = self._ac235_case()
        rec = json.loads(json.dumps(res.receipt))
        rec["exits"][0]["exit_code"] = 1
        rb = canonical.canonical_bytes(rec) + b"\n"
        rep = json.loads(json.dumps(res.report))
        rpath = rep["input"]["doc_receipt"]["path"]
        rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(rb), "bytes_len": len(rb)})
        out = review_checks.verify_document_receipt(
            rep, inputs["artifact"], inputs["scope"],
            file_reader={**res.files, rpath: rb}.__getitem__, raw=raw, author_channel=author,
        )
        self.assertFalse(out["ok"], out.get("findings"))
        self.assertEqual(out["code"], "E_REVIEW_RECORD_STALE")

    def test_effective_point_and_probe_not_execution(self) -> None:
        """AC-235/c3：生效点只认宿主受信的 EffectivePolicy；只探针/无执行收据不得当作执行证据。"""
        root, path, inputs = self._cli_prd("cli-cutover")
        code, output, err, formal, _, _ = self._cli_candidate(root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()))
        self.assertEqual(code, 0, (output, err))
        historical = json.loads(formal.read_bytes())
        del historical["input"]["doc_receipt"]
        historical["at"] = "2026-12-01T10:59:59+08:00"
        historical_bytes = canonical.canonical_bytes(historical) + b"\n"
        formal.write_bytes(historical_bytes)
        self.assertEqual(self._cli_gate(root, inputs, now=historical["at"]), [])
        self.assertIn("E_REVIEW_RECORD_STALE", {f["code"] for f in self._cli_gate(root, inputs)})
        code, _, err, _, _, _ = self._cli_candidate(
            root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()), plan=("probe",))
        self.assertNotEqual(code, 0, err)
        self.assertEqual(formal.read_bytes(), historical_bytes)
        self.assertEqual(self._cli_failures(root)[0]["verdict"], "fail")
        _root, _groups, author, at, raw, inputs, res = self._ac235_case()
        self.assertFalse(doc_review.requires_doc_receipt(None, kind="prd", object_at=at))
        with self.assertRaises(TypeError):
            doc_review.requires_doc_receipt({"effective_at": at, "kinds": ["prd"]}, kind="prd", object_at=at)  # type: ignore[arg-type]
        policy = doc_review.EffectivePolicy(effective_at=at, kinds=frozenset({"prd"}), trusted_source="host")
        self.assertTrue(doc_review.requires_doc_receipt(policy, kind="prd", object_at=at))
        self.assertFalse(doc_review.requires_doc_receipt(policy, kind="drawing", object_at=at))
        self.assertFalse(doc_review.requires_doc_receipt(policy, kind="prd", object_at="2026-11-30T12:00:00+08:00"))
        probe_only = json.loads(json.dumps(res.report))
        probe_only["input"].pop("doc_receipt", None)
        out = review_checks.verify_document_receipt(
            probe_only, inputs["artifact"], inputs["scope"],
            file_reader=res.files.__getitem__, raw=raw, author_channel=author,
        )
        self.assertFalse(out["ok"], out.get("findings"))

    def test_failed_attempt_does_not_touch_formal_report_path(self) -> None:
        """AC-235/c4：入口输入失败只落 reviews/attempts/，正式报告路径不出现、不覆盖。"""
        for prior in (None, b'{"registered": true}\\n'):
            with self.subTest(formal_exists=prior is not None):
                root, path, inputs = self._cli_prd("cli-isolated-failure")
                formal = root / "reviews/PRD-0001.rev1.review.json"
                if prior:
                    formal.parent.mkdir()
                    formal.write_bytes(prior)
                code, _, err, _, _, requests = self._cli_candidate(
                    root, path, inputs, self._clear_items_ans(self._prd_baseline_rubric()), plan=("launch", "probe"))
                self.assertNotEqual(code, 0, err)
                self.assertEqual(formal.read_bytes() if formal.exists() else None, prior)
                *failed, overall = self._cli_failures(root)
                self.assertEqual(len(failed), 2)
                self.assertIsNone(overall["attempt"])
                self.assertTrue(all(item["verdict"] == "fail" for item in failed))
                self.assertEqual([item["attempt"]["request_hash"] for item in failed], requests)
                self.assertEqual([item["attempt"]["error"] for item in failed], ["process_launch_failed", "decode_failed"])
        _root, groups, author, at, raw, inputs, res = self._ac235_case()
        formal = f"reviews/{inputs['artifact']['id']}.rev{inputs['artifact']['rev']}.review.json"
        bad = {
            **inputs, "ok": False, "code": "E_REVIEW_RECORD_STALE",
            "findings": [review_schema.finding("E_REVIEW_RECORD_STALE", "/input", "前置输入不可核")],
        }
        out = doc_review.run_document_review(
            bad, raw, groups, self._probe_for(groups, 0), execute=None,
            request=channel_adapter.ExecRequest, author_channel=author, at=at,
        )
        self.assertFalse(out.ok)
        self.assertTrue(out.failure_path.startswith("reviews/attempts/"), out.failure_path)
        self.assertNotIn(formal, out.files)
        self.assertNotIn(formal, res.files)
        self.assertIsNotNone(out.failure_report)

    def _r46_arch_prior_fixture(self, name: str):
        """带 PRD 上游的合法 baseline ARCH 包及其后续 rev2 候选（供 R46 P1-1/P1-2 复用）。"""
        root = self._fresh_root(name)
        reqs, acs = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs, acs)
        path = "arch/ARCH-0001.md"
        raw = self._write_doc(root, path, self._arch_md(1, prd_pin, ["REQ-01", "REQ-02"]))
        inputs = review_checks.document_receipt_inputs(root, "arch", path, raw)
        self.assertEqual(inputs["axes"]["mode"], "baseline")
        rubric, lines = self._arch_rubric_payload()
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        for row in lines.values():
            row["focus"].sort()
        adapter, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        bundle = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups, 0), execute=adapter.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        self.assertTrue(bundle.receipt["upstream_lines"])
        self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        next_raw = self._write_doc(root, path, self._arch_md(2, prd_pin, ["REQ-01"]))
        return root, path, next_raw, bundle, groups, author, adapter

    def test_prior_invalid_upstream_lines_rejected_before_raw(self) -> None:
        """R46 P1-1：前驱 upstream_lines 含 [0]/[2,1]/[] 或偏离权威行号时，缺 .raw 仍零签发、零读盘、零派发。"""
        root, path, next_raw, bundle, groups, author, adapter = self._r46_arch_prior_fixture("r46_p11_upstream_lines")
        raw_path = bundle.receipt["snapshot"]["path"]
        prd_path = next(iter(bundle.receipt["upstream_lines"]))
        authoritative_lines = list(bundle.receipt["upstream_lines"][prd_path])
        wrong_authoritative = [1] if authoritative_lines != [1] else [1, 2]
        original = review_checks.seal_prior_bytes
        for label, bad_lines in (
            ("zero", [0]),
            ("non_increasing", [2, 1]),
            ("empty", []),
            ("mismatch_authoritative", wrong_authoritative),
        ):
            with self.subTest(variant=label):
                report = json.loads(bundle.report_bytes)
                ref = report["input"]["doc_receipt"]
                files = dict(bundle.files)
                del files[raw_path]
                altered = json.loads(json.dumps(bundle.receipt))
                altered["upstream_lines"][prd_path] = bad_lines
                data = canonical.canonical_bytes(altered) + b"\n"
                files[self._rebind_bundle_blob(ref, data)] = data
                reads, seals, calls = [], [], []

                def read(address):
                    reads.append(address)
                    return files[address]

                def issue(*args, **kwargs):
                    res = original(*args, **kwargs)
                    if isinstance(res, review_checks.SealedBytes):
                        seals.append(res.path)
                    return res

                def execute(group, request):
                    calls.append(request)
                    return adapter.execute(group, request)

                with patch.object(review_checks, "seal_prior_bytes", issue):
                    outcome = review_checks.document_receipt_inputs(
                        root, "arch", path, next_raw, prior_report=report, prior_file_reader=read,
                        prior_trusted_exec_sha256=self._exec_host(bundle, author)["trusted_exec_sha256"],
                        prior_author_channel=author,
                    )
                    doc_review.run_document_review(
                        outcome, next_raw, groups, self._probe_for(groups, 0), execute=execute,
                        request=channel_adapter.ExecRequest, author_channel=author,
                    )
                paths = [f["path"] for f in outcome["prior_check"]["findings"]]
                raw_reads = [addr for addr in reads if addr.endswith(".raw")]
                self.assertEqual(
                    (len(seals), len(raw_reads), len(calls), paths, outcome["prior_check"]["missing_snapshot"]),
                    (0, 0, 0, [f"/input/doc_receipt/upstream_lines/{prd_path}"], False),
                )
                self.assertEqual(outcome["code"], "E_REVIEW_RECORD_STALE")

    def test_prior_invalid_evidence_shard_entry_rejected_before_raw(self) -> None:
        """R46 P1-2：前驱 evidence_shards[0] 删 path / 改错 path / 长度非整数，缺 .raw 仍三项零并定位到分片项。"""
        root, path, next_raw, bundle, groups, author, adapter = self._r46_arch_prior_fixture("r46_p12_evidence_shards")
        raw_path = bundle.receipt["snapshot"]["path"]
        original = review_checks.seal_prior_bytes
        for label, mutate in (
            ("missing_path", lambda entry: entry.pop("path", None)),
            ("wrong_path", lambda entry: entry.update({"path": entry["path"].replace("/shards/", "/other/")})),
            ("wrong_shard_index_path", lambda entry: entry.update({"path": entry["path"].replace("shard-001.", "shard-002.")})),
            ("non_int_bytes_len", lambda entry: entry.update({"bytes_len": "12"})),
            ("bool_bytes_len", lambda entry: entry.update({"bytes_len": True})),
            ("negative_bytes_len", lambda entry: entry.update({"bytes_len": -1})),
        ):
            with self.subTest(variant=label):
                report = json.loads(bundle.report_bytes)
                ref = report["input"]["doc_receipt"]
                files = dict(bundle.files)
                del files[raw_path]
                altered = json.loads(json.dumps(bundle.receipt))
                mutate(altered["evidence_shards"][0])
                data = canonical.canonical_bytes(altered) + b"\n"
                files[self._rebind_bundle_blob(ref, data)] = data
                reads, seals, calls = [], [], []

                def read(address):
                    reads.append(address)
                    return files[address]

                def issue(*args, **kwargs):
                    res = original(*args, **kwargs)
                    if isinstance(res, review_checks.SealedBytes):
                        seals.append(res.path)
                    return res

                def execute(group, request):
                    calls.append(request)
                    return adapter.execute(group, request)

                with patch.object(review_checks, "seal_prior_bytes", issue):
                    outcome = review_checks.document_receipt_inputs(
                        root, "arch", path, next_raw, prior_report=report, prior_file_reader=read,
                        prior_trusted_exec_sha256=self._exec_host(bundle, author)["trusted_exec_sha256"],
                        prior_author_channel=author,
                    )
                    doc_review.run_document_review(
                        outcome, next_raw, groups, self._probe_for(groups, 0), execute=execute,
                        request=channel_adapter.ExecRequest, author_channel=author,
                    )
                paths = [f["path"] for f in outcome["prior_check"]["findings"]]
                raw_reads = [addr for addr in reads if addr.endswith(".raw")]
                self.assertEqual(
                    (len(seals), len(raw_reads), len(calls), paths, outcome["prior_check"]["missing_snapshot"]),
                    (0, 0, 0, ["/input/doc_receipt/evidence_shards/0"], False),
                )
                self.assertEqual(outcome["code"], "E_REVIEW_RECORD_STALE")

    def test_replay_unreadable_cross_drawing_registry_both_modes(self) -> None:
        """R46 P1-3：同一损坏图纸注册表在执行模式与非执行模式下均不外逸 StoreError，且同报 stale + /registry。"""
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r46_p13_cross_registry_both", cross=True)
        exec_args = dict(root=root, raw=raw, file_reader=bundle.files.__getitem__, require_execution=True, **host)
        no_exec_args = dict(root=root, raw=raw, file_reader=bundle.files.__getitem__, require_execution=False)
        for mode_label, kwargs in (("execution", exec_args), ("non_execution", no_exec_args)):
            with self.subTest(phase="intact", mode=mode_label):
                intact = review_checks.verify_document_receipt(bundle.report, inputs["artifact"], inputs["scope"], **kwargs)
                self.assertTrue(intact["ok"], intact["findings"])
        self._write_doc(root, "drawings/REGISTRY.json", "{")
        observed_paths: dict[str, list[str]] = {}
        for mode_label, kwargs in (("execution", exec_args), ("non_execution", no_exec_args)):
            with self.subTest(phase="corrupt_registry", mode=mode_label):
                stale = review_checks.verify_document_receipt(bundle.report, inputs["artifact"], inputs["scope"], **kwargs)
                self.assertFalse(stale["ok"])
                self.assertEqual(stale["code"], "E_REVIEW_RECORD_STALE")
                paths = [f["path"] for f in stale["findings"]]
                self.assertEqual(paths, ["/registry"])
                self.assertIn("REGISTRY.json", stale["findings"][0]["message"])
                observed_paths[mode_label] = paths
        self.assertEqual(observed_paths["execution"], observed_paths["non_execution"])

    def test_replay_rejects_mismatched_attempt_count(self) -> None:
        """R46 P2-1：主报告 attempt_count 与受信执行记录 len(exits) 矛盾或非整数（含布尔）时在签发前拒绝。"""
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r46_p21_attempt_count")
        self.assertEqual(bundle.report["input"]["doc_receipt"]["attempt_count"], 1)
        original = review_checks.seal_prior_bytes
        for label, value in (("zero", 0), ("bool_true", True), ("missing", None)):
            with self.subTest(variant=label):
                report = json.loads(bundle.report_bytes)
                ref = report["input"]["doc_receipt"]
                if value is None:
                    ref.pop("attempt_count", None)
                else:
                    ref["attempt_count"] = value
                reads, seals = [], []

                def read(address):
                    reads.append(address)
                    return bundle.files[address]

                def issue(*args, **kwargs):
                    res = original(*args, **kwargs)
                    if isinstance(res, review_checks.SealedBytes):
                        seals.append(res.path)
                    return res

                with patch.object(review_checks, "seal_prior_bytes", issue):
                    outcome = review_checks.verify_document_receipt(
                        report, inputs["artifact"], inputs["scope"], root=root, raw=raw, file_reader=read, **host,
                    )
                raw_reads = [addr for addr in reads if addr.endswith(".raw")]
                self.assertFalse(outcome["ok"])
                self.assertEqual(outcome["code"], "E_REVIEW_RECORD_STALE")
                self.assertEqual([f["path"] for f in outcome["findings"]], ["/input/doc_receipt/attempt_count"])
                self.assertEqual((len(seals), len(raw_reads)), (0, 0))

    def test_r45_single_material_derivation_and_explicit_prior_status(self) -> None:
        """R45 第 3 步：材料只派生一次、三态显式缺件映射、权威行严格比较与无残留检查。"""
        from codist import doc_delta, doc_facts, doc_materials, doc_receipt_binding, doc_snapshot
        root = self._fresh_root("r45_single_derivation")
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        path = "drawings/DRW-0001.md"
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="a")
        t2 = self._make_task("T02", p1, ["REQ-02"], ["AC-02"], title="b")
        raw1 = self._write_doc(root, path, self._drawing_md(1, p1, a1, [t1, t2]))
        in1 = review_checks.document_receipt_inputs(root, "drawing", path, raw1)
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01", "T02"])))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res1.ok, res1.findings)
        self._register_drawing(root, 1, raw1)
        raw2 = self._write_doc(root, path, self._drawing_md(2, p1, a1, [t1, {**t2, "title": "b2"}]))
        ref1 = res1.report["input"]["doc_receipt"]

        def counted(fn):
            counts = {"rm": 0, "sp": 0, "ue": 0, "nu": 0, "seal": 0, "rp": 0, "vpi": 0}
            orig = (doc_snapshot.receipt_machine, review_checks._scope_and_pins, doc_materials.upstream_material_excerpts,
                    review_checks._node_upstream, review_checks.seal_prior_bytes, review_checks.read_prior_bytes, review_checks._verify_prior_identity)
            def wrap(key, func):
                def _inner(*a, **k):
                    counts[key] += 1
                    return func(*a, **k)
                return _inner
            with patch.object(doc_snapshot, "receipt_machine", wrap("rm", orig[0])), \
                 patch.object(review_checks, "_scope_and_pins", wrap("sp", orig[1])), \
                 patch.object(doc_materials, "upstream_material_excerpts", wrap("ue", orig[2])), \
                 patch.object(review_checks, "_node_upstream", wrap("nu", orig[3])), \
                 patch.object(review_checks, "seal_prior_bytes", wrap("seal", orig[4])), \
                 patch.object(review_checks, "read_prior_bytes", wrap("rp", orig[5])), \
                 patch.object(review_checks, "_verify_prior_identity", wrap("vpi", orig[6])):
                return fn(), counts

        # 1) 独立执行重放与历史前驱（带 raw / 无 raw 走归档）均只派生一次，不重算、不重复建 upstream
        standalone, sc = counted(lambda: review_checks.verify_document_receipt(
            res1.report, in1["artifact"], in1["scope"], file_reader=res1.files.__getitem__, raw=raw1,
            root=root, trusted_exec_sha256=ref1["exec_sha256"], author_channel=author))
        self.assertTrue(standalone["ok"], standalone["findings"])
        self.assertEqual(sc, {"rm": 1, "sp": 1, "ue": 1, "nu": 0, "seal": 1, "rp": 1, "vpi": 0})
        for label, extra in (("with_raw", {"prior_artifact_raw": raw1}), ("archive_no_raw", {})):
            with self.subTest(prior_mode=label):
                out, pc = counted(lambda: review_checks.document_receipt_inputs(
                    root, "drawing", path, raw2, prior_report=res1.report, prior_file_reader=res1.files.__getitem__,
                    prior_trusted_exec_sha256=ref1["exec_sha256"], prior_author_channel=author, **extra))
                self.assertTrue(out["ok"], out["findings"])
                self.assertIn(("tasks", "T01"), out["inherited"])
                self.assertEqual(pc, {"rm": 1, "sp": 2, "ue": 2, "nu": 0, "seal": 1, "rp": 1, "vpi": 1})

        # R47 P2-1：带 prior_artifact_raw 的历史里程碑同样只解析、只派生一次材料与摘录
        ms_root = self._fresh_root("r47_p21_ms_single_derivation")
        ms_p1 = self._register_prd(ms_root, 1, reqs, acs)
        ms_a1 = self._register_arch(ms_root, 1, ms_p1, ["REQ-01", "REQ-02"])
        ms_path = "docs/milestones.md"
        ms_list1 = [
            {"id": "M1", "title": "m1", "after": [], "from_state": "s0", "to_state": "s1", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "m2", "after": ["M1"], "from_state": "s1", "to_state": "s2", "req_refs": ["REQ-02"]},
        ]
        ms_raw1 = self._write_doc(ms_root, ms_path, self._milestones_md(ms_p1, ms_a1, ["REQ-01", "REQ-02"], ms_list=ms_list1))
        ms_in1 = review_checks.document_receipt_inputs(ms_root, "milestones", ms_path, ms_raw1)
        self.assertTrue(ms_in1["ok"], ms_in1["findings"])
        ms_adp, _, _ = self._doc_adapter(self._clear_items_ans(self._milestones_baseline_rubric()))
        ms_res1 = doc_review.run_document_review(
            ms_in1, ms_raw1, groups, self._probe_for(groups, 0), execute=ms_adp.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(ms_res1.ok, ms_res1.findings)
        ms_plan1 = doc_facts.plan_projection(ms_in1["block"])
        self._write_doc(ms_root, "docs/plan.milestones.json", json.dumps(ms_plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(ms_root),
            "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
            {"kind": "milestone", "id": "PLAN", "rev": 1},
            {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(ms_a1), "milestone_count": 2, "requirement_count": 2,
             "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(ms_plan1))},
            at="2026-12-01T11:05:00+08:00",
        )
        ms_list2 = [ms_list1[0], {**ms_list1[1], "title": "m2-updated"}]
        ms_raw2 = self._write_doc(ms_root, ms_path, self._milestones_md(ms_p1, ms_a1, ["REQ-01", "REQ-02"], ms_list=ms_list2))
        ms_ref1 = ms_res1.report["input"]["doc_receipt"]
        ms_out, msc = counted(lambda: review_checks.document_receipt_inputs(
            ms_root, "milestones", ms_path, ms_raw2, prior_report=ms_res1.report, prior_artifact_raw=ms_raw1,
            prior_file_reader=ms_res1.files.__getitem__, prior_trusted_exec_sha256=ms_ref1["exec_sha256"],
            prior_author_channel=author,
        ))
        self.assertTrue(ms_out["ok"], ms_out["findings"])
        self.assertIn(("req_refs", "REQ-01"), ms_out["inherited"])
        self.assertEqual(msc, {"rm": 1, "sp": 2, "ue": 2, "nu": 0, "seal": 1, "rp": 1, "vpi": 0})

        # 2) 三种非通过前报状态显式映射：未供前报 / 前置拒绝 / 真缺件
        unsupplied = review_checks.document_receipt_inputs(root, "drawing", path, raw2)
        self.assertTrue(unsupplied["prior_check"]["ok"])
        self.assertFalse(unsupplied["prior_check"]["supplied"])
        self.assertFalse(unsupplied["prior_check"]["missing_snapshot"])
        self.assertEqual(unsupplied["delta_missing"][("tasks", "T01")], "missing_prior_report")

        no_raw_files = {k: v for k, v in res1.files.items() if not k.endswith(".raw")}
        missing_out, mc = counted(lambda: review_checks.document_receipt_inputs(
            root, "drawing", path, raw2, prior_report=res1.report, prior_file_reader=no_raw_files.__getitem__,
            prior_trusted_exec_sha256=ref1["exec_sha256"], prior_author_channel=author))
        self.assertTrue(missing_out["prior_check"]["ok"])
        self.assertTrue(missing_out["prior_check"]["missing_snapshot"])
        self.assertFalse(missing_out["prior_check"]["receipt_verified"])
        self.assertEqual(missing_out["delta_missing"][("tasks", "T01")], "prior_evidence_unverifiable")
        self.assertEqual((mc["seal"], mc["rp"]), (1, 1))

        rejected_out, rc = counted(lambda: review_checks.document_receipt_inputs(
            root, "drawing", path, raw2, prior_report=res1.report, prior_file_reader=no_raw_files.__getitem__,
            prior_trusted_exec_sha256="0" * 64, prior_author_channel=author))
        self.assertFalse(rejected_out["prior_check"]["ok"])
        self.assertFalse(rejected_out["prior_check"]["missing_snapshot"])
        self.assertEqual(rejected_out["delta_missing"][("tasks", "T01")], "prior_evidence_stale")
        self.assertEqual(rc["rp"], 0)

        # 3) 权威快照应有行严格比较（多余键拒绝）+ 必需种类唯一来源 + doc_delta 无自报字典残留
        self.assertIs(doc_receipt_binding.REQUIRED_PIN_KINDS, doc_facts.REQUIRED_PIN_KINDS)
        self.assertFalse(hasattr(doc_delta, "same_exec_artifact"))
        self.assertFalse(hasattr(doc_delta, "preflight_exec_materials"))
        extra_exec = json.loads(res1.files[ref1["exec_path"]])
        extra_exec["upstream_materials"][0]["extra_field"] = "unexpected"
        extra_exec_raw = canonical.canonical_bytes(extra_exec) + b"\n"
        extra_exec_sha = canonical.sha256_hex(extra_exec_raw)
        extra_rep = json.loads(res1.report_bytes)
        eref = extra_rep["input"]["doc_receipt"]
        eref.update(exec_path=eref["exec_path"].replace(eref["exec_sha256"], extra_exec_sha), exec_sha256=extra_exec_sha, exec_bytes_len=len(extra_exec_raw))
        extra_files = {**no_raw_files, eref["exec_path"]: extra_exec_raw}
        extra_out = review_checks.verify_document_receipt(
            extra_rep, in1["artifact"], in1["scope"], root=root, raw=raw1,
            file_reader=extra_files.__getitem__, trusted_exec_sha256=extra_exec_sha, author_channel=author)
        self.assertFalse(extra_out["ok"])
        self.assertEqual([f["path"] for f in extra_out["findings"]], ["/input/doc_receipt/exec/upstream_materials"])

    def test_r47_p11_cross_revision_arch_prior_and_missing_rev1(self) -> None:
        """R47 P1-1：已注册 rev1/rev3（rev2 未注册）时，rev3 沿 rev1 只派发 REQ-02，下一代重放 rev3 正常通过；rev1 缺失时不继承也不误判变化。"""
        root = self._fresh_root("r47_p11_arch_gap")
        reqs = [
            {"req_id": "REQ-01", "statement": "r1", "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "r2", "acceptance": ["AC-02"]},
            {"req_id": "REQ-03", "statement": "r3", "acceptance": ["AC-03"]},
        ]
        acs = [{"ac_id": f"AC-0{i}", "statement": f"ac{i}"} for i in (1, 2, 3)]
        prd_pin1 = self._register_prd(root, 1, reqs[:1], acs[:1])
        prd_pin2 = self._register_prd(root, 2, reqs[:2], acs[:2])
        prd_pin3 = self._register_prd(root, 3, reqs, acs)
        path = "arch/ARCH-0001.md"
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        rubric, lines = self._arch_rubric_payload()
        for row in lines.values():
            row["focus"].sort()

        raw1 = self._write_doc(root, path, self._arch_md(1, prd_pin1, ["REQ-01"]))
        in1 = review_checks.document_receipt_inputs(root, "arch", path, raw1)
        self.assertTrue(in1["ok"], in1["findings"])
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        res1 = doc_review.run_document_review(
            in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(res1.ok, res1.findings)
        self._register_arch(root, 1, prd_pin1, ["REQ-01"])

        # rev2 未注册；rev3 引 REQ-01 + REQ-02，基于最近已注册前版 rev1，scope 仅 REQ-02（不重复派发 REQ-01）
        raw3 = self._write_doc(root, path, self._arch_md(3, prd_pin2, ["REQ-01", "REQ-02"]))
        in3 = review_checks.document_receipt_inputs(
            root, "arch", path, raw3, prior_report=res1.report, prior_file_reader=res1.files.__getitem__,
            prior_trusted_exec_sha256=self._exec_host(res1, author)["trusted_exec_sha256"],
            prior_author_channel=author,
        )
        self.assertTrue(in3["ok"], in3["findings"])
        self.assertEqual(in3["scope"]["req_refs"], ["REQ-02"])
        self.assertEqual(in3["delta_current"], [("req_refs", "REQ-02")])
        seen_keys3: list[list[str]] = []
        adp3, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))

        def exec3(group, request):
            seen_keys3.append(self._parse_prompt_meta(request.prompt)[2])
            return adp3.execute(group, request)

        res3 = doc_review.run_document_review(
            in3, raw3, groups, self._probe_for(groups, 0), execute=exec3,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(res3.ok, res3.findings)
        self.assertEqual(seen_keys3, [["REQ-02"]])
        self._register_arch(root, 3, prd_pin2, ["REQ-01", "REQ-02"])
        no_exec3 = review_checks.verify_document_receipt(
            res3.report, in3["artifact"], in3["scope"], root=root, raw=raw3,
            file_reader=res3.files.__getitem__, require_execution=False,
        )
        self.assertTrue(no_exec3["ok"], no_exec3["findings"])

        # 下一代 rev4 引用 rev3 作为前报（含直传 raw / 无 raw / 注册文件正文微调走读后重放分支）
        raw4 = self._write_doc(root, path, self._arch_md(4, prd_pin3, ["REQ-01", "REQ-02", "REQ-03"]))
        host3 = self._exec_host(res3, author)
        for label, extra in (("with_raw", {"prior_artifact_raw": raw3}), ("no_raw", {})):
            with self.subTest(rev4_mode=label):
                in4 = review_checks.document_receipt_inputs(
                    root, "arch", path, raw4, prior_report=res3.report, prior_file_reader=res3.files.__getitem__,
                    prior_trusted_exec_sha256=host3["trusted_exec_sha256"], prior_author_channel=author, **extra,
                )
                self.assertTrue(in4["ok"], in4["findings"])
                self.assertTrue(in4["prior_check"]["ok"], in4["prior_check"]["findings"])
                self.assertTrue(in4["prior_check"]["receipt_verified"])
                self.assertEqual(in4["prior_check"]["prior_scope"]["req_refs"], ["REQ-02"])
                self.assertEqual(in4["delta_current"], [("req_refs", "REQ-03")])

        # 触发 _verify_prior_node 读后重放分支（已注册 rev3.md 正文多一空行，content_digest 相同但 raw_sha256 不同）
        rev3_file = root / "arch" / "ARCH-0001.rev3.md"
        orig_rev3_bytes = rev3_file.read_bytes()
        rev3_file.write_bytes(orig_rev3_bytes + b"\n")
        try:
            in4_fallback = review_checks.document_receipt_inputs(
                root, "arch", path, raw4, prior_report=res3.report, prior_file_reader=res3.files.__getitem__,
                prior_trusted_exec_sha256=host3["trusted_exec_sha256"], prior_author_channel=author,
            )
            self.assertTrue(in4_fallback["ok"], in4_fallback["findings"])
            self.assertTrue(in4_fallback["prior_check"]["receipt_verified"])
            self.assertEqual(in4_fallback["prior_check"]["prior_scope"]["req_refs"], ["REQ-02"])
        finally:
            rev3_file.write_bytes(orig_rev3_bytes)

        # 对照：rev1 文件缺失 → rev3/rev4 均不继承、且不把未变项误判成变化
        (root / "arch" / "ARCH-0001.rev1.md").unlink()
        in4_miss = review_checks.document_receipt_inputs(
            root, "arch", path, raw4, prior_report=res3.report, prior_file_reader=res3.files.__getitem__,
            prior_trusted_exec_sha256=host3["trusted_exec_sha256"], prior_author_channel=author,
        )
        self.assertFalse(in4_miss["prior_check"]["ok"])
        self.assertFalse(in4_miss["prior_check"]["receipt_verified"])
        self.assertEqual(in4_miss["inherited"], {})
        self.assertEqual(in4_miss["delta_current"], [("req_refs", "REQ-03")])
        self.assertEqual([f["path"] for f in in4_miss["prior_check"]["findings"]], ["/input/prior"])

        # 独立对照：仅已注册 rev1 且 rev1 正文缺失时，候选 rev3 的未变项进 delta_missing（不继承也不误判变化）
        root_miss = self._fresh_root("r47_p11_missing_rev1")
        m_prd1 = self._register_prd(root_miss, 1, reqs[:1], acs[:1])
        m_prd2 = self._register_prd(root_miss, 2, reqs[:2], acs[:2])
        self._register_arch(root_miss, 1, m_prd1, ["REQ-01"])
        (root_miss / "arch" / "ARCH-0001.rev1.md").unlink()
        raw3_m = self._write_doc(root_miss, path, self._arch_md(3, m_prd2, ["REQ-01", "REQ-02"]))
        in3_miss = review_checks.document_receipt_inputs(
            root_miss, "arch", path, raw3_m, prior_report=res1.report, prior_file_reader=res1.files.__getitem__,
            prior_trusted_exec_sha256=self._exec_host(res1, author)["trusted_exec_sha256"],
            prior_author_channel=author,
        )
        self.assertFalse(in3_miss["ok"])
        self.assertEqual(in3_miss["inherited"], {})
        self.assertEqual(in3_miss["delta_current"], [])
        self.assertEqual(in3_miss["delta_missing"][("req_refs", "REQ-01")], "prior_evidence_unverifiable")
        self.assertEqual(in3_miss["delta_missing"][("req_refs", "REQ-02")], "prior_evidence_unverifiable")

    def test_r47_p12_zero_evidence_shards_rejected_before_raw(self) -> None:
        """R47 P1-2：前报 evidence_shards=[] + shard_count=0 + 空列表摘要且缺 .raw 时，零签发、零读盘、零派发。"""
        root, path, next_raw, bundle, groups, author, adapter = self._r46_arch_prior_fixture("r47_p12_zero_shards")
        raw_path = bundle.receipt["snapshot"]["path"]
        report = json.loads(bundle.report_bytes)
        ref = report["input"]["doc_receipt"]
        files = dict(bundle.files)
        del files[raw_path]
        altered = json.loads(json.dumps(bundle.receipt))
        altered["evidence_shards"] = []
        data = canonical.canonical_bytes(altered) + b"\n"
        files[self._rebind_bundle_blob(ref, data)] = data
        ref["shard_count"] = 0
        ref["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([]))
        reads, seals, calls = [], [], []
        original = review_checks.seal_prior_bytes

        def read(address):
            reads.append(address)
            return files[address]

        def issue(*args, **kwargs):
            res = original(*args, **kwargs)
            if isinstance(res, review_checks.SealedBytes):
                seals.append(res.path)
            return res

        def execute(group, request):
            calls.append(request)
            return adapter.execute(group, request)

        with patch.object(review_checks, "seal_prior_bytes", issue):
            outcome = review_checks.document_receipt_inputs(
                root, "arch", path, next_raw, prior_report=report, prior_file_reader=read,
                prior_trusted_exec_sha256=self._exec_host(bundle, author)["trusted_exec_sha256"],
                prior_author_channel=author,
            )
            doc_review.run_document_review(
                outcome, next_raw, groups, self._probe_for(groups, 0), execute=execute,
                request=channel_adapter.ExecRequest, author_channel=author,
            )
        raw_reads = [addr for addr in reads if addr.endswith(".raw")]
        paths = [f["path"] for f in outcome["prior_check"]["findings"]]
        self.assertEqual(outcome["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(
            (len(seals), len(raw_reads), len(calls), paths, outcome["prior_check"]["missing_snapshot"]),
            (0, 0, 0, ["/input/doc_receipt/evidence_shards"], False),
        )

    def test_r47_p13_non_execution_rejects_bool_str_float_upstream_lines(self) -> None:
        """R47 P1-3：非执行重建（会话分支与仅摘录分支）拒绝 [true] / ["1"] / [1.0] 并命中目标路径。"""
        root = self._fresh_root("r47_p13_upstream_types")
        reqs, acs = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs, acs)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        # 让已注册 ARCH 第 1 行包含 REQ-01（不影响机器块 content_digest），使权威摘录包含第 1 行
        arch_file = root / "arch" / "ARCH-0001.rev1.md"
        arch_file.write_text("# ARCH-0001 rev1 REQ-01\n" + arch_file.read_text(encoding="utf-8").split("\n", 1)[1], encoding="utf-8")
        task = self._make_task("T01", prd_pin, ["REQ-01"], ["AC-01"], title="review")
        path = "drawings/DRW-0001.md"
        raw = self._write_doc(root, path, self._drawing_md(1, prd_pin, arch_pin, [task]))
        inputs = review_checks.document_receipt_inputs(root, "drawing", path, raw)
        self.assertTrue(inputs["ok"], inputs["findings"])
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"])))
        bundle = doc_review.run_document_review(
            inputs, raw, groups, self._probe_for(groups, 0), execute=adp.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        mat_path, auth_lines = next(
            (p, list(lns)) for p, lns in bundle.receipt["upstream_lines"].items() if 1 in lns
        )
        self.assertIn(1, auth_lines)
        rest = [ln for ln in auth_lines if ln != 1]
        for label, bad_first in (("bool_true", True), ("str_one", "1"), ("float_one", 1.0)):
            altered = json.loads(json.dumps(bundle.receipt))
            altered["upstream_lines"][mat_path] = [bad_first, *rest]
            report = json.loads(bundle.report_bytes)
            files = dict(bundle.files)
            rec_bytes = canonical.canonical_bytes(altered) + b"\n"
            files[self._rebind_bundle_blob(report["input"]["doc_receipt"], rec_bytes)] = rec_bytes
            for branch, kwargs in (
                ("session", {"root": root, "raw": raw}),
                ("excerpts_only", {"upstream_excerpts": inputs["upstream_excerpts"]}),
            ):
                with self.subTest(variant=label, branch=branch):
                    out = review_checks.verify_document_receipt(
                        report, inputs["artifact"], inputs["scope"],
                        file_reader=files.__getitem__, require_execution=False, **kwargs,
                    )
                    self.assertFalse(out["ok"], f"{label}/{branch} 不应通过")
                    self.assertEqual(out["code"], "E_REVIEW_RECORD_STALE")
                    self.assertEqual([f["path"] for f in out["findings"]], [f"/input/doc_receipt/upstream_lines/{mat_path}"])

    def test_r47_p22_cross_drawing_store_error_preserves_path_and_detail(self) -> None:
        """R47 P2-2：显式版本与已选版本跨图取证遇注册事实损坏时，保留 exc.path/exc.detail，不吞错也不降级最新版。"""
        root = self._fresh_root("r47_p22_cross_explicit")
        reqs, acs = self._sample_reqs_acs()
        prd_pin = self._register_prd(root, 1, reqs, acs)
        arch_pin = self._register_arch(root, 1, prd_pin, ["REQ-01", "REQ-02"])
        task = self._make_task("T01", prd_pin, ["REQ-01"], ["AC-01"], title="review")
        up_raw = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, prd_pin, arch_pin, [task]))
        self._register_drawing(root, 1, up_raw)
        md2 = self._drawing_md(1, prd_pin, arch_pin, [task], drawing_id="DRW-0002")
        head, body = md2.split("```codist-drawing\n", 1)
        json_part, tail = body.split("\n```", 1)
        doc2 = json.loads(json_part)
        doc2["architecture"]["entrypoints"].append({
            "id": "EP-02", "kind": "test", "auth": "none",
            "limits": {"timeout_s": 60}, "resolution_by": [],
            "e2e": {"cmd": "{python} -m unittest", "expect_exit": 0},
            "ref": {"drawing_id": "DRW-0001", "revision": 1, "entrypoint": "EP-01"},
        })
        raw2 = self._write_doc(root, "drawings/DRW-0002.md", f"{head}```codist-drawing\n{json.dumps(doc2, ensure_ascii=False, indent=2)}\n```{tail}")
        in2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw2)
        self.assertTrue(in2["ok"], in2["findings"])
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref="DRW-0002/T01")))
        bundle = doc_review.run_document_review(
            in2, raw2, groups, self._probe_for(groups, 0), execute=adp.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        host = self._exec_host(bundle, author)

        # 1) 显式版本依赖：损坏 drawings/REGISTRY.json → 执行与非执行均同报 /registry + REGISTRY.json 详情
        self._write_doc(root, "drawings/REGISTRY.json", "{")
        for mode_label, kwargs in (
            ("execution", {"require_execution": True, **host}),
            ("non_execution", {"require_execution": False}),
        ):
            with self.subTest(case="explicit_corrupt_registry", mode=mode_label):
                out = review_checks.verify_document_receipt(
                    bundle.report, in2["artifact"], in2["scope"], root=root, raw=raw2,
                    file_reader=bundle.files.__getitem__, **kwargs,
                )
                self.assertFalse(out["ok"])
                self.assertEqual(out["code"], "E_REVIEW_RECORD_STALE")
                self.assertEqual([f["path"] for f in out["findings"]], ["/registry"])
                self.assertIn("REGISTRY.json", out["findings"][0]["message"])

        # 2) 无版本跨图依赖已声明 rev1，rev2 也已注册，但 rev1 在注册表与账本哈希矛盾：不得吞错改试最新版 rev2，且非执行重建保留故障详情
        root2 = self._fresh_root("r47_p22_cross_declared_conflict")
        p2 = self._register_prd(root2, 1, reqs, acs)
        a2 = self._register_arch(root2, 1, p2, ["REQ-01", "REQ-02"])
        t_v1 = self._make_task("T01", p2, ["REQ-01"], ["AC-01"], title="v1")
        t_v2 = self._make_task("T01", p2, ["REQ-01"], ["AC-01"], title="v2")
        up1_pin = self._register_drawing(root2, 1, self._write_doc(root2, "drawings/DRW-0001.md", self._drawing_md(1, p2, a2, [t_v1])))
        d2_task = {**t_v1, "depends_on": ["DRW-0001/T01"]}
        d2_raw = self._write_doc(root2, "drawings/DRW-0002.md", self._drawing_md(1, p2, a2, [d2_task], drawing_id="DRW-0002"))
        d2_in = review_checks.document_receipt_inputs(root2, "drawing", "drawings/DRW-0002.md", d2_raw)
        self.assertTrue(d2_in["ok"], d2_in["findings"])
        d2_adp, _, _ = self._doc_adapter(self._clear_items_ans(self._drawing_rubric_payload(["AC-01"], ["T01"], evidence_ref="DRW-0002/T01")))
        d2_bundle = doc_review.run_document_review(
            d2_in, d2_raw, groups, self._probe_for(groups, 0), execute=d2_adp.execute,
            request=channel_adapter.ExecRequest, author_channel=author,
        )
        self.assertTrue(d2_bundle.ok, d2_bundle.findings)
        self._register_drawing(root2, 2, self._write_doc(root2, "drawings/DRW-0001.md", self._drawing_md(2, p2, a2, [t_v2])))
        reg_p = root2 / "drawings" / "REGISTRY.json"
        reg_d = json.loads(reg_p.read_text(encoding="utf-8"))
        for entry in reg_d["entries"]:
            if entry["drawing_id"] == "DRW-0001" and entry["revision"] == 1:
                entry["drawing_hash"] = "0" * 64
        reg_p.write_text(json.dumps(reg_d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        from codist import doc_receipt_binding, doc_snapshot
        conflict_findings: list[dict[str, str]] = []
        resolved = doc_receipt_binding.resolve_cross_drawing_pins(
            doc_snapshot.open_operation(root2), [("DRW-0001", None)], [up1_pin], conflict_findings,
        )
        self.assertEqual(resolved, [])
        self.assertEqual(len(conflict_findings), 1, conflict_findings)
        self.assertEqual(conflict_findings[0]["code"], "E_REVIEW_RECORD_STALE")
        self.assertIn("注册事实矛盾", conflict_findings[0]["message"])
        d2_no_exec = review_checks.verify_document_receipt(
            d2_bundle.report, d2_in["artifact"], d2_in["scope"], root=root2, raw=d2_raw,
            file_reader=d2_bundle.files.__getitem__, require_execution=False,
        )
        self.assertFalse(d2_no_exec["ok"])
        self.assertEqual([f["path"] for f in d2_no_exec["findings"]], ["/input/pins"])
        self.assertIn("注册事实矛盾", d2_no_exec["findings"][0]["message"])

    def test_r47_p23_no_single_line_multi_statement_in_replay_upstream_lines(self) -> None:
        """R47 P2-3：_replay_upstream_lines 不得出现一行多语句（如条件 + 追加 finding + return 同行）。"""
        tree = _source_tree("review_checks")
        fn = next(node for node in _iter_functions(tree) if node.name == "_replay_upstream_lines")
        multi_line_stmts = []
        for node in ast.walk(fn):
            for field in ("body", "orelse"):
                block = getattr(node, field, None)
                if isinstance(block, list) and len(block) > 1:
                    lines = [stmt.lineno for stmt in block]
                    if len(lines) != len(set(lines)):
                        multi_line_stmts.append((node.lineno, lines))
        self.assertEqual(multi_line_stmts, [], f"_replay_upstream_lines 含一行多语句: {multi_line_stmts}")

    def _r49_rebind(self, bundle: doc_review.DocReviewResult, *, mutate_receipt=None, mutate_exec=None, mutate_report=None, drop_raw: bool = True):
        report = json.loads(bundle.report_bytes)
        ref = report["input"]["doc_receipt"]
        receipt = json.loads(json.dumps(bundle.receipt))
        execution = json.loads(bundle.files[ref["exec_path"]].decode("utf-8"))
        files = dict(bundle.files)
        if drop_raw:
            files.pop(bundle.receipt["snapshot"]["path"], None)
        if mutate_receipt is not None:
            mutate_receipt(receipt)
        if mutate_exec is not None:
            mutate_exec(execution)
        rec_bytes = canonical.canonical_bytes(receipt) + b"\n"
        ex_bytes = canonical.canonical_bytes(execution) + b"\n"
        files[self._rebind_bundle_blob(ref, rec_bytes)] = rec_bytes
        files[self._rebind_bundle_blob(ref, ex_bytes, prefix="exec_")] = ex_bytes
        if mutate_report is not None:
            mutate_report(report)
        return report, files, canonical.sha256_hex(ex_bytes)

    def test_r49_r47_02_unversioned_cross_drawing_uses_events_union(self) -> None:
        """R47 #2 (F8)：无版本与显式跨图选版共用（投影 ∪ 已验账本事件），声明 rev1 仅在投影外时仍选中 rev1。"""
        root = self._fresh_root("r49_02_cross_events_union")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        t1 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="v1")
        t2 = self._make_task("T01", p1, ["REQ-01"], ["AC-01"], title="v2")
        up1 = self._register_drawing(root, 1, self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(1, p1, a1, [t1])))
        up2 = self._register_drawing(root, 2, self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, p1, a1, [t2])))
        # 投影只保留 rev2，账本已验事件仍含 rev1 + rev2
        reg_p = root / "drawings" / "REGISTRY.json"
        reg_d = json.loads(reg_p.read_text(encoding="utf-8"))
        reg_d["entries"] = [e for e in reg_d["entries"] if not (e["drawing_id"] == "DRW-0001" and e["revision"] == 1)]
        reg_p.write_text(json.dumps(reg_d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        from codist import doc_receipt_binding, doc_snapshot
        sess = doc_snapshot.open_operation(root)
        f_exp, f_unv, f_fallback, f_miss = [], [], [], []
        pin_exp = doc_receipt_binding.resolve_cross_drawing_pins(sess, [("DRW-0001", 1)], [up1], f_exp)
        pin_unv = doc_receipt_binding.resolve_cross_drawing_pins(sess, [("DRW-0001", None)], [up1], f_unv)
        self.assertEqual(f_exp, [])
        self.assertEqual(f_unv, [])
        self.assertEqual(pin_exp, [up1])
        self.assertEqual(pin_unv, [up1], "无版本跨图依赖不得跳过仅在已验账本事件中的声明 rev1")
        # 声明不存在的版本 rev99 → 确证不在已登记集合后才选最新版 rev2
        bad_decl = {**up1, "rev": 99}
        pin_fb = doc_receipt_binding.resolve_cross_drawing_pins(sess, [("DRW-0001", None)], [bad_decl], f_fallback)
        self.assertEqual(f_fallback, [])
        self.assertEqual(pin_fb, [up2])
        # 显式指定未注册版本 rev99 → 拒 /input/pins
        pin_miss = doc_receipt_binding.resolve_cross_drawing_pins(sess, [("DRW-0001", 99)], [bad_decl], f_miss)
        self.assertEqual(pin_miss, [])
        self.assertEqual([f["path"] for f in f_miss], ["/input/pins"])

    def test_r49_r47_03_read_prior_bytes_single_freeze_bytearray(self) -> None:
        """R47 #3 (F10)：read_prior_bytes 单次冻结 bytearray，哈希后改写原缓冲区不改变返回值；坏输入报 /input/prior/artifact。"""
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r49_03_single_freeze", cross=False)
        author = host["author_channel"]
        ref = bundle.report["input"]["doc_receipt"]
        op = review_checks.open_operation(root)
        from codist import doc_snapshot
        block = doc_snapshot.receipt_machine("drawing", inputs["artifact"]["path"], raw)
        mats = review_checks._binding_materials(op, "drawing", block, expected_scope=inputs["scope"], raw_sha256=canonical.sha256_hex(raw))
        sealed = review_checks._load_binding(
            bundle.report, bundle.files.__getitem__,
            review_checks.HostBinding(inputs["artifact"], ref["exec_sha256"], author, raw), mats,
        )
        self.assertIsInstance(sealed, review_checks.SealedBytes)
        shared = bytearray(raw)
        real_sha = review_checks.sha256_hex

        def mutating_sha(data: bytes) -> str:
            digest = real_sha(data)
            shared[0] ^= 0x20
            return digest

        with patch.object(review_checks, "sha256_hex", side_effect=mutating_sha):
            status, got, errs = review_checks.read_prior_bytes(lambda _p: shared, sealed)
        self.assertEqual(status, "ok")
        self.assertEqual(errs, [])
        self.assertIs(type(got), bytes)
        self.assertEqual(real_sha(got), sealed.sha256, "单次冻结后返回值 SHA 必须等于 sealed.sha256")
        self.assertEqual(got, raw)
        # 反例：长度/摘要失配或 reader 抛非缺件异常 → error + /input/prior/artifact
        bad_st, bad_raw, bad_errs = review_checks.read_prior_bytes(lambda _p: bytearray(b"X" * len(raw)), sealed)
        self.assertEqual((bad_st, bad_raw, [f["path"] for f in bad_errs]), ("error", None, ["/input/prior/artifact"]))
        err_st, err_raw, err_errs = review_checks.read_prior_bytes(lambda _p: (_ for _ in ()).throw(RuntimeError("boom")), sealed)
        self.assertEqual((err_st, err_raw, [f["path"] for f in err_errs]), ("error", None, ["/input/prior/artifact"]))

    def test_r49_r47_04_prior_source_validated_before_seal(self) -> None:
        """R47 #4 (F4)：prior_source 自引用/越界/非成员/坏摘要/baseline 夹带均在签发前拒且定位具体字段。"""
        root = self._fresh_root("r49_04_prior_source_presign")
        reqs = [
            {"req_id": "REQ-01", "statement": "r1", "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "r2", "acceptance": ["AC-02"]},
            {"req_id": "REQ-03", "statement": "r3", "acceptance": ["AC-03"]},
        ]
        acs = [{"ac_id": f"AC-0{i}", "statement": f"ac{i}"} for i in (1, 2, 3)]
        p1, p2, p3 = (self._register_prd(root, i, reqs[:i], acs[:i]) for i in (1, 2, 3))
        path = "arch/ARCH-0001.md"
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        rubric, lines = self._arch_rubric_payload()
        for row in lines.values():
            row["focus"].sort()
        raw1 = self._write_doc(root, path, self._arch_md(1, p1, ["REQ-01"]))
        in1 = review_checks.document_receipt_inputs(root, "arch", path, raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res1.ok, res1.findings)
        self._register_arch(root, 1, p1, ["REQ-01"])
        # rev2 未注册，rev3 为 delta（prior_source 指向 rev1）
        raw3 = self._write_doc(root, path, self._arch_md(3, p2, ["REQ-01", "REQ-02"]))
        in3 = review_checks.document_receipt_inputs(
            root, "arch", path, raw3, prior_report=res1.report, prior_file_reader=res1.files.__getitem__,
            prior_trusted_exec_sha256=self._exec_host(res1, author)["trusted_exec_sha256"], prior_author_channel=author,
        )
        adp3, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        res3 = doc_review.run_document_review(in3, raw3, groups, self._probe_for(groups, 0), execute=adp3.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res3.ok, res3.findings)
        self._register_arch(root, 3, p2, ["REQ-01", "REQ-02"])
        raw4 = self._write_doc(root, path, self._arch_md(4, p3, ["REQ-01", "REQ-02", "REQ-03"]))
        valid_psrc = dict(res3.receipt["prior_source"])
        cases = (
            ("self_ref_rev3", {**valid_psrc, "artifact_rev": 3}, "/input/prior/prior_source/artifact_rev"),
            ("unregistered_rev2", {**valid_psrc, "artifact_rev": 2}, "/input/prior/prior_source/artifact_rev"),
            ("bad_report_sha", {**valid_psrc, "report_sha256": "xyz"}, "/input/prior/prior_source/report_sha256"),
            ("bad_receipt_sha", {**valid_psrc, "receipt_sha256": "123"}, "/input/prior/prior_source/receipt_sha256"),
            ("missing_psrc", None, "/input/prior/prior_source"),
        )
        orig_seal = review_checks.seal_prior_bytes
        for label, bad_psrc, expected_path in cases:
            with self.subTest(case=label):
                def _set_psrc(obj, v=bad_psrc):
                    if v is None:
                        obj.pop("prior_source", None)
                    else:
                        obj["prior_source"] = v
                rep, files, exec_sha = self._r49_rebind(res3, mutate_receipt=_set_psrc, mutate_exec=_set_psrc, drop_raw=True)
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.document_receipt_inputs(
                        root, "arch", path, raw4, prior_report=rep, prior_file_reader=_reader,
                        prior_trusted_exec_sha256=exec_sha, prior_author_channel=author,
                    )
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")], out["prior_check"]["missing_snapshot"]), (0, [], False))
                self.assertEqual([f["path"] for f in out["prior_check"]["findings"]], [expected_path])
        # 当前入口 delta 也拦截自引用 prior_source → /input/doc_receipt/prior_source/artifact_rev
        rep_cur, files_cur, exec_cur = self._r49_rebind(
            res3,
            mutate_receipt=lambda r: r.update(prior_source={**valid_psrc, "artifact_rev": 3}),
            mutate_exec=lambda e: e.update(prior_source={**valid_psrc, "artifact_rev": 3}),
            drop_raw=False,
        )
        cur_out = review_checks.verify_document_receipt(
            rep_cur, in3["artifact"], in3["scope"], file_reader=files_cur.__getitem__, raw=raw3,
            root=root, trusted_exec_sha256=exec_cur, author_channel=author,
        )
        self.assertFalse(cur_out["ok"])
        self.assertEqual([f["path"] for f in cur_out["findings"]], ["/input/doc_receipt/prior_source/artifact_rev"])
        # baseline 夹带 prior_source → /input/prior/prior_source
        rep_b, files_b, exec_b = self._r49_rebind(
            res1,
            mutate_receipt=lambda r: r.update(prior_source=valid_psrc),
            mutate_exec=lambda e: e.update(prior_source=valid_psrc),
            drop_raw=True,
        )
        b_out = review_checks.document_receipt_inputs(
            root, "arch", path, raw3, prior_report=rep_b, prior_file_reader=files_b.__getitem__,
            prior_trusted_exec_sha256=exec_b, prior_author_channel=author,
        )
        self.assertFalse(b_out["prior_check"]["ok"])
        self.assertEqual([f["path"] for f in b_out["prior_check"]["findings"]], ["/input/prior/prior_source"])

    def test_r49_r47_05_content_shards_single_sha_and_line_range(self) -> None:
        """R47 #5 (F6)：单片整件 sha 必等于制品 sha；行区间 1 <= start_line <= end_line；签发器与非执行重放共用。"""
        root, path, next_raw, bundle, _groups, author, _adapter = self._r46_arch_prior_fixture("r49_05_content_shards")
        self.assertEqual(len(bundle.receipt["content_shards"]), 1)
        alt_sha = "b" * 64 if bundle.receipt["artifact"]["sha256"] != "b" * 64 else "c" * 64
        orig_seal = review_checks.seal_prior_bytes
        for label, mutate, expected_path in (
            ("single_shard_wrong_sha", lambda cs: cs[0].update(sha256=alt_sha), "/input/doc_receipt/content_shards/0/sha256"),
            ("inverted_lines_7_1", lambda cs: cs[0].update(start_line=7, end_line=1), "/input/doc_receipt/content_shards/0/start_line"),
            ("zero_start_line", lambda cs: cs[0].update(start_line=0), "/input/doc_receipt/content_shards/0/start_line"),
        ):
            with self.subTest(case=label):
                rep, files, exec_sha = self._r49_rebind(
                    bundle,
                    mutate_receipt=lambda r, m=mutate: m(r["content_shards"]),
                    mutate_exec=lambda e, m=mutate: m(e["content_shards"]),
                    drop_raw=True,
                )
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.document_receipt_inputs(
                        root, "arch", path, next_raw, prior_report=rep, prior_file_reader=_reader,
                        prior_trusted_exec_sha256=exec_sha, prior_author_channel=author,
                    )
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")], out["prior_check"]["missing_snapshot"]), (0, [], False))
                self.assertEqual([f["path"] for f in out["prior_check"]["findings"]], [expected_path])
        # 非执行重建对 start_line=7, end_line=1 也必须拒且指向 /input/doc_receipt/content_shards/0/start_line
        raw1 = bundle.files[bundle.receipt["snapshot"]["path"]]
        rep_ne, files_ne, _ = self._r49_rebind(
            bundle,
            mutate_receipt=lambda r: r["content_shards"][0].update(start_line=7, end_line=1),
            drop_raw=False,
        )
        ne_out = review_checks.verify_document_receipt(
            rep_ne, bundle.report["input"]["artifact"], {"req_refs": ["REQ-01", "REQ-02"]},
            file_reader=files_ne.__getitem__, raw=raw1, root=root, require_execution=False,
        )
        self.assertFalse(ne_out["ok"])
        self.assertEqual([f["path"] for f in ne_out["findings"]], ["/input/doc_receipt/content_shards/0/start_line"])

    def test_r49_r47_06_evidence_shards_fields_and_summary_cross_check(self) -> None:
        """R47 #6 (F9)：证据分片 index/shard_id/total/bytes_len>=2/计数和与 summary/doc_receipt 交叉核对，签发前即拒。"""
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r49_06_evidence_shards", cross=False)
        author = host["author_channel"]
        orig_seal = review_checks.seal_prior_bytes
        cases = (
            ("bad_index_9", lambda r: r["evidence_shards"][0].update(index=9), None, "/input/doc_receipt/evidence_shards/0"),
            ("bad_shard_id", lambda r: r["evidence_shards"][0].update(shard_id="shard-099"), None, "/input/doc_receipt/evidence_shards/0"),
            ("bad_total", lambda r: r["evidence_shards"][0].update(total=2), None, "/input/doc_receipt/evidence_shards/0"),
            ("zero_bytes_len", lambda r: r["evidence_shards"][0].update(bytes_len=0), None, "/input/doc_receipt/evidence_shards/0"),
            ("bad_item_sum", lambda r: r["evidence_shards"][0].update(item_count=99), None, "/input/doc_receipt/evidence_shards/0"),
            ("bad_summary_cov", lambda r: r["summary"].update(covered_count=99), None, "/input/doc_receipt/summary"),
            ("bad_report_cov_99", None, lambda rep: rep["input"]["doc_receipt"].update(covered_count=99), "/input/doc_receipt/covered_count"),
            ("bad_report_miss_99", None, lambda rep: rep["input"]["doc_receipt"].update(missing_count=99), "/input/doc_receipt/missing_count"),
        )
        for label, m_rec, m_rep, expected_path in cases:
            with self.subTest(case=label):
                rep, files, exec_sha = self._r49_rebind(bundle, mutate_receipt=m_rec, mutate_report=m_rep, drop_raw=False)
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.verify_document_receipt(
                        rep, inputs["artifact"], inputs["scope"], file_reader=_reader, raw=raw,
                        root=root, trusted_exec_sha256=exec_sha, author_channel=author,
                    )
                self.assertFalse(out["ok"], f"{label} 不应返回 ok=True")
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")]), (0, []))
                self.assertEqual([f["path"] for f in out["findings"]], [expected_path])

    def test_r49_r47_07_exact_evidence_root_and_strict_types(self) -> None:
        """R47 #7 (F5+F7)：答卷/事实路径必须落本版 evidence_root；exits.ok 严格布尔；reviewer.channel 用 canonical_bytes 比较。"""
        root, raw, inputs, bundle, host = self._r44c_drawing_bundle("r49_07_root_and_types", cross=False)
        author = host["author_channel"]
        orig_seal = review_checks.seal_prior_bytes
        ans0_path = bundle.receipt["answer_files"][0]["path"]
        cross_ans_path = ans0_path.replace(".rev1.", ".rev2.")
        facts_path = bundle.receipt["facts_file"]["path"]
        cross_facts_path = facts_path.replace(".rev1.", ".rev2.")
        cases = (
            ("answer_cross_rev_dir", lambda r: r["answer_files"][0].update(path=cross_ans_path), None, None, "/input/doc_receipt/answers/1"),
            ("facts_cross_rev_dir", lambda r: r["facts_file"].update(path=cross_facts_path), None, None, "/input/doc_receipt/facts_file"),
            ("reviewer_channel_bool_1", None, None, lambda rep: rep["reviewer"]["channel"].update(shard_index=True), "/reviewer/channel"),
            ("exec_exit_ok_int_1", None, lambda e: e["exits"][0].update(ok=1), None, "/input/doc_receipt/exec"),
            ("both_exit_ok_int_1", lambda r: r["exits"][0].update(ok=1), lambda e: e["exits"][0].update(ok=1), None, "/input/doc_receipt/exits/0"),
        )
        for label, m_rec, m_ex, m_rep, expected_path in cases:
            with self.subTest(case=label):
                rep, files, exec_sha = self._r49_rebind(bundle, mutate_receipt=m_rec, mutate_exec=m_ex, mutate_report=m_rep, drop_raw=False)
                files[cross_ans_path] = bundle.files[ans0_path]
                files[cross_facts_path] = bundle.files[facts_path]
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.verify_document_receipt(
                        rep, inputs["artifact"], inputs["scope"], file_reader=_reader, raw=raw,
                        root=root, trusted_exec_sha256=exec_sha, author_channel=author,
                    )
                self.assertFalse(out["ok"], f"{label} 不应返回 ok=True")
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")]), (0, []))
                self.assertEqual([f["path"] for f in out["findings"]], [expected_path])

    def test_r49_r47_08_report_schema_conclusion_and_rubric_before_seal(self) -> None:
        """R47 #8 (F1+F3)：签发前调 validate_report；双入口均核 conclusion==verdict 与 input.rubric==RUBRIC。"""
        root, path, next_raw, bundle, _groups, author, _adapter = self._r46_arch_prior_fixture("r49_08_report_schema")
        raw1 = bundle.files[bundle.receipt["snapshot"]["path"]]
        orig_seal = review_checks.seal_prior_bytes
        # 1) 历史入口：coverage.req_refs=True、conclusion=fail vs verdict=pass、input.rubric 版本不同 → 零签发、零读 .raw
        for label, m_rep, expected_path in (
            ("cov_req_refs_bool", lambda rep: rep["coverage"].update(req_refs=True), "/coverage/req_refs"),
            ("conclusion_fail_vs_pass", lambda rep: rep.update(conclusion="fail"), "/conclusion"),
            ("bad_input_rubric", lambda rep: rep["input"].update(rubric="codist/review-rubric@99"), "/input/rubric"),
        ):
            with self.subTest(entry="historical", case=label):
                rep, files, exec_sha = self._r49_rebind(bundle, mutate_report=m_rep, drop_raw=True)
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.document_receipt_inputs(
                        root, "arch", path, next_raw, prior_report=rep, prior_file_reader=_reader,
                        prior_trusted_exec_sha256=exec_sha, prior_author_channel=author,
                    )
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")], out["prior_check"]["missing_snapshot"]), (0, [], False))
                self.assertEqual([f["path"] for f in out["prior_check"]["findings"]], [expected_path])
        # 2) 当前执行入口：三项同样零签发、零读 .raw、绝不 ok=True
        for label, m_rep, expected_path in (
            ("cov_req_refs_bool", lambda rep: rep["coverage"].update(req_refs=True), "/coverage/req_refs"),
            ("conclusion_fail_vs_pass", lambda rep: rep.update(conclusion="fail"), "/conclusion"),
            ("bad_input_rubric", lambda rep: rep["input"].update(rubric="codist/review-rubric@99"), "/input/rubric"),
        ):
            with self.subTest(entry="current", case=label):
                rep, files, exec_sha = self._r49_rebind(bundle, mutate_report=m_rep, drop_raw=False)
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.verify_document_receipt(
                        rep, bundle.report["input"]["artifact"], {"req_refs": ["REQ-01", "REQ-02"]},
                        file_reader=_reader, raw=raw1, root=root, trusted_exec_sha256=exec_sha, author_channel=author,
                    )
                self.assertFalse(out["ok"], f"{label} 当前入口不应返回 ok=True")
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")]), (0, []))
                self.assertEqual([f["path"] for f in out["findings"]], [expected_path])

    def test_r49_r47_09_explicit_unparseable_prior_raw_rejected_no_fallback(self) -> None:
        """R47 #9 (F3)：显式传不可解析 prior_artifact_raw 立即拒 /input/prior/artifact 不回退事件；读回非 UTF-8 不抛异常。"""
        root = self._fresh_root("r49_09_unparseable_prior_raw")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        ms_path = "docs/milestones.md"
        ms_list1 = [
            {"id": "M1", "title": "m1", "after": [], "from_state": "s0", "to_state": "s1", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "m2", "after": ["M1"], "from_state": "s1", "to_state": "s2", "req_refs": ["REQ-02"]},
        ]
        ms_raw1 = self._write_doc(root, ms_path, self._milestones_md(p1, a1, ["REQ-01", "REQ-02"], ms_list=ms_list1))
        ms_in1 = review_checks.document_receipt_inputs(root, "milestones", ms_path, ms_raw1)
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._milestones_baseline_rubric()))
        res1 = doc_review.run_document_review(ms_in1, ms_raw1, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res1.ok, res1.findings)
        plan1 = doc_facts.plan_projection(ms_in1["block"])
        self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(root),
            "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
            {"kind": "milestone", "id": "PLAN", "rev": 1},
            {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(a1), "milestone_count": 2, "requirement_count": 2,
             "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan1))},
            at="2026-12-01T11:05:00+08:00",
        )
        ms_raw2 = self._write_doc(root, ms_path, self._milestones_md(p1, a1, ["REQ-01", "REQ-02"], ms_list=[ms_list1[0], {**ms_list1[1], "title": "m2-v2"}]))
        bad_raw = b"\xff\xfe\x00not-utf8"
        bad_sha = canonical.sha256_hex(bad_raw)
        bad_art = {**res1.receipt["artifact"], "sha256": bad_sha, "bytes_len": len(bad_raw)}
        bad_root = doc_review.evidence_root(bad_art)
        old_root = doc_review.evidence_root(res1.receipt["artifact"])
        bad_snap = doc_review.snapshot_key(bad_art)
        # 构造全套自洽但指向非 UTF-8 字节的伪造包
        files = {k.replace(old_root, bad_root): v for k, v in res1.files.items()}
        rec = json.loads(json.dumps(res1.receipt))
        rec["artifact"] = dict(bad_art)
        rec["snapshot"] = {"path": bad_snap, "sha256": bad_sha, "bytes_len": len(bad_raw)}
        rec["content_shards"] = [{"index": 1, "total": 1, "start_line": 1, "end_line": 1, "start_byte": 0, "end_byte": len(bad_raw), "sha256": bad_sha}]
        rec["facts_file"]["path"] = rec["facts_file"]["path"].replace(old_root, bad_root)
        for row in (*rec["answer_files"], *rec["evidence_shards"]):
            row["path"] = row["path"].replace(old_root, bad_root)
        ex = json.loads(res1.files[res1.report["input"]["doc_receipt"]["exec_path"]].decode("utf-8"))
        ex["artifact"] = dict(bad_art)
        ex["content_shards"] = list(rec["content_shards"])
        rec_bytes = canonical.canonical_bytes(rec) + b"\n"
        ex_bytes = canonical.canonical_bytes(ex) + b"\n"
        rep = json.loads(res1.report_bytes)
        rep["input"]["artifact"] = {**rep["input"]["artifact"], "sha256": bad_sha, "bytes_len": len(bad_raw)}
        rep["input"]["materials"][ms_path] = bad_sha
        ref = rep["input"]["doc_receipt"]
        ref["path"] = ref["path"].replace(old_root, bad_root)
        ref["exec_path"] = ref["exec_path"].replace(old_root, bad_root)
        files[self._rebind_bundle_blob(ref, rec_bytes)] = rec_bytes
        files[self._rebind_bundle_blob(ref, ex_bytes, prefix="exec_")] = ex_bytes
        exec_sha = canonical.sha256_hex(ex_bytes)

        # (a) 显式传 prior_artifact_raw=bad_raw 且缺 .raw → 零签发、零读 .raw、missing_snapshot=False、/input/prior/artifact
        no_raw_files = {k: v for k, v in files.items() if not k.endswith(".raw")}
        reads, seals = [], []
        orig_seal = review_checks.seal_prior_bytes
        def _reader_a(addr):
            reads.append(addr)
            return no_raw_files[addr]
        def _issue(*a, **k):
            out = orig_seal(*a, **k)
            if isinstance(out, review_checks.SealedBytes):
                seals.append(out.path)
            return out
        with patch.object(review_checks, "seal_prior_bytes", _issue):
            out_a = review_checks.document_receipt_inputs(
                root, "milestones", ms_path, ms_raw2, prior_report=rep, prior_artifact_raw=bad_raw,
                prior_file_reader=_reader_a, prior_trusted_exec_sha256=exec_sha, prior_author_channel=author,
            )
        self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")], out_a["prior_check"]["missing_snapshot"]), (0, [], False))
        self.assertEqual([f["path"] for f in out_a["prior_check"]["findings"]], ["/input/prior/artifact"])

        # (b) 不传 prior_artifact_raw，reader 返回非 UTF-8 bad_raw → 不抛 UnicodeDecodeError，干净拒 /input/prior/artifact
        with_raw_files = {**no_raw_files, bad_snap: bad_raw}
        out_b = review_checks.document_receipt_inputs(
            root, "milestones", ms_path, ms_raw2, prior_report=rep,
            prior_file_reader=with_raw_files.__getitem__, prior_trusted_exec_sha256=exec_sha, prior_author_channel=author,
        )
        self.assertFalse(out_b["prior_check"]["ok"])
        self.assertEqual([f["path"] for f in out_b["prior_check"]["findings"]], ["/input/prior/artifact"])

    def test_r49_r47_10_ast_budget_modules_no_multi_statement(self) -> None:
        """R47 #10：doc_receipt_binding 全模块与 review_checks 本轮改动函数/分支不得含分号或一行多语句。"""
        # 1) doc_receipt_binding 全模块零分号 + 单行单语句 + 无嵌套三元
        binding_src = (_SRC_CODIST / "doc_receipt_binding.py").read_text(encoding="utf-8")
        binding_semis = [t.start for t in tokenize.generate_tokens(io.StringIO(binding_src).readline) if t.type == tokenize.OP and t.string == ";"]
        self.assertEqual(binding_semis, [], f"doc_receipt_binding 含分号: {binding_semis}")
        binding_tree = ast.parse(binding_src)
        for fn in _iter_functions(binding_tree):
            same: dict[int, int] = {}
            for node in ast.walk(fn):
                if isinstance(node, ast.stmt):
                    same[node.lineno] = same.get(node.lineno, 0) + 1
            self.assertLessEqual(max(same.values(), default=1), 1, f"doc_receipt_binding.{fn.name} 含一行多语句")
            self.assertLessEqual(_ifexp_depth(fn), 1, f"doc_receipt_binding.{fn.name} 含嵌套三元")
        # 2) review_checks 本轮涉及的纯函数零分号 + 单行单语句；_verify_prior_node 的 prev_node is None 分支展开为多行
        checks_src = (_SRC_CODIST / "review_checks.py").read_text(encoding="utf-8")
        checks_tree = ast.parse(checks_src)
        clean_funcs = {"_prev_revision", "read_prior_bytes", "_load_binding", "_binding_materials", "_history_materials", "verify_document_receipt"}
        for fn in _iter_functions(checks_tree):
            if fn.name in clean_funcs:
                same = {}
                for node in ast.walk(fn):
                    if isinstance(node, ast.stmt):
                        same[node.lineno] = same.get(node.lineno, 0) + 1
                self.assertLessEqual(max(same.values(), default=1), 1, f"review_checks.{fn.name} 含一行多语句: {same}")
            if fn.name == "_verify_prior_node":
                prev_ifs = [
                    node for node in ast.walk(fn)
                    if isinstance(node, ast.If) and ast.unparse(node.test) == "prev_node is None"
                ]
                self.assertEqual(len(prev_ifs), 1, "未找到 _verify_prior_node 中的 if prev_node is None 分支")
                branch = prev_ifs[0]
                lines = [branch.lineno, *(stmt.lineno for stmt in branch.body)]
                self.assertEqual(len(lines), len(set(lines)), f"_verify_prior_node 的 if prev_node is None 仍挤在同一行: {lines}")

    def test_r50_p11_f4_current_prior_source_membership_rejected_before_seal(self) -> None:
        """R50 P1-1 (F4)：当前执行入口必须把已核前版集合传入 HostBinding，未注册 prior_source 在签发前被拒且零 .raw 读。"""
        root = self._fresh_root("r50_p11_f4_current_prior_source")
        reqs = [
            {"req_id": "REQ-01", "statement": "r1", "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "r2", "acceptance": ["AC-02"]},
            {"req_id": "REQ-03", "statement": "r3", "acceptance": ["AC-03"]},
        ]
        acs = [{"ac_id": f"AC-0{i}", "statement": f"ac{i}"} for i in (1, 2, 3)]
        p1, p2 = self._register_prd(root, 1, reqs[:1], acs[:1]), self._register_prd(root, 2, reqs[:2], acs[:2])
        path = "arch/ARCH-0001.md"
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        rubric, lines = self._arch_rubric_payload()
        for row in lines.values():
            row["focus"].sort()
        raw1 = self._write_doc(root, path, self._arch_md(1, p1, ["REQ-01"]))
        in1 = review_checks.document_receipt_inputs(root, "arch", path, raw1)
        adp1, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        res1 = doc_review.run_document_review(in1, raw1, groups, self._probe_for(groups, 0), execute=adp1.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res1.ok, res1.findings)
        self._register_arch(root, 1, p1, ["REQ-01"])
        # 已注册前版仅 {1}；当前 rev3 为 delta（合法 prior_source 指向 rev1）
        raw3 = self._write_doc(root, path, self._arch_md(3, p2, ["REQ-01", "REQ-02"]))
        in3 = review_checks.document_receipt_inputs(
            root, "arch", path, raw3, prior_report=res1.report, prior_file_reader=res1.files.__getitem__,
            prior_trusted_exec_sha256=self._exec_host(res1, author)["trusted_exec_sha256"], prior_author_channel=author,
        )
        adp3, _, _ = self._doc_adapter(self._clear_items_ans(rubric, extra_cov={"lines": lines}))
        res3 = doc_review.run_document_review(in3, raw3, groups, self._probe_for(groups, 0), execute=adp3.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res3.ok, res3.findings)
        # 1) 合法对照：rev3 声明已注册来源 rev1 → 通过
        ok_out = review_checks.verify_document_receipt(
            res3.report, in3["artifact"], in3["scope"], file_reader=res3.files.__getitem__, raw=raw3,
            root=root, trusted_exec_sha256=res3.report["input"]["doc_receipt"]["exec_sha256"], author_channel=author,
        )
        self.assertTrue(ok_out["ok"], ok_out["findings"])
        # 2) 反例：receipt 与 exec 一致声明未注册来源 rev2（双合法 hex64），缺 .raw → 0 签发、0 读 .raw、/input/doc_receipt/prior_source/artifact_rev
        bad_psrc = {**res3.receipt["prior_source"], "artifact_rev": 2}
        rep, files, exec_sha = self._r49_rebind(
            res3,
            mutate_receipt=lambda r: r.update(prior_source=dict(bad_psrc)),
            mutate_exec=lambda e: e.update(prior_source=dict(bad_psrc)),
            drop_raw=True,
        )
        orig_seal = review_checks.seal_prior_bytes
        for label, extra_kw in (("with_root_only_rev1", {"root": root}), ("without_store_empty_prev_revs", {})):
            with self.subTest(case=label):
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.verify_document_receipt(
                        rep, in3["artifact"], in3["scope"], file_reader=_reader, raw=raw3,
                        trusted_exec_sha256=exec_sha, author_channel=author, **extra_kw,
                    )
                self.assertFalse(out["ok"])
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")]), (0, []))
                self.assertEqual([f["path"] for f in out["findings"]], ["/input/doc_receipt/prior_source/artifact_rev"])

    def test_r50_p12_f8_historical_milestones_upstream_lines_exact_before_seal(self) -> None:
        """R50 P1-2 (F8)：删掉 derive_lines=False 捷径；历史里程碑签发前按受信 scope 精确推导 upstream_lines，不可确证即材料拒绝。"""
        root = self._fresh_root("r50_p12_f8_hist_ms_upstream_lines")
        reqs, acs = self._sample_reqs_acs()
        p1 = self._register_prd(root, 1, reqs, acs)
        a1 = self._register_arch(root, 1, p1, ["REQ-01", "REQ-02"])
        ms_path = "docs/milestones.md"
        ms_list1 = [
            {"id": "M1", "title": "m1", "after": [], "from_state": "s0", "to_state": "s1", "req_refs": ["REQ-01"]},
            {"id": "M2", "title": "m2", "after": ["M1"], "from_state": "s1", "to_state": "s2", "req_refs": ["REQ-02"]},
        ]
        ms_raw1 = self._write_doc(root, ms_path, self._milestones_md(p1, a1, ["REQ-01", "REQ-02"], ms_list=ms_list1))
        ms_in1 = review_checks.document_receipt_inputs(root, "milestones", ms_path, ms_raw1)
        self.assertTrue(ms_in1["ok"], ms_in1["findings"])
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._milestones_baseline_rubric()))
        res1 = doc_review.run_document_review(ms_in1, ms_raw1, groups, self._probe_for(groups, 0), execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author)
        self.assertTrue(res1.ok, res1.findings)
        plan1 = doc_facts.plan_projection(ms_in1["block"])
        self._write_doc(root, "docs/plan.milestones.json", json.dumps(plan1, ensure_ascii=False, indent=2) + "\n")
        fixture_append(Ledger(root),
            "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
            {"kind": "milestone", "id": "PLAN", "rev": 1},
            {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(a1), "milestone_count": 2, "requirement_count": 2,
             "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan1))},
            at="2026-12-01T11:05:00+08:00",
        )
        ms_raw2 = self._write_doc(root, ms_path, self._milestones_md(p1, a1, ["REQ-01", "REQ-02"], ms_list=[ms_list1[0], {**ms_list1[1], "title": "m2-v2"}]))
        prd_mat = next(p for p in res1.receipt["upstream_lines"] if p.startswith("prd/"))
        auth_lines = list(res1.receipt["upstream_lines"][prd_mat])
        prd_total = len((root / prd_mat).read_text(encoding="utf-8").splitlines())
        self.assertGreaterEqual(prd_total, 11)
        eleven_lines = list(range(1, 12))
        self.assertNotEqual(auth_lines, eleven_lines)
        wrong_short = [1] if auth_lines != [1] else [2]
        orig_seal = review_checks.seal_prior_bytes
        # 1) 反例：收据 upstream_lines 改为 [1..11]（11 行合法递增）及短错行 [1]，不传 prior_artifact_raw 且删 .raw → 0 签发、0 读 .raw、missing_snapshot=False
        for label, bad_lines in (("eleven_lines_1_to_11", eleven_lines), ("wrong_short_line", wrong_short)):
            with self.subTest(case=label):
                rep, files, exec_sha = self._r49_rebind(
                    res1,
                    mutate_receipt=lambda r, bl=bad_lines: r["upstream_lines"].update({prd_mat: bl}),
                    drop_raw=True,
                )
                reads, seals = [], []
                def _reader(addr, f=files):
                    reads.append(addr)
                    return f[addr]
                def _issue(*a, **k):
                    out = orig_seal(*a, **k)
                    if isinstance(out, review_checks.SealedBytes):
                        seals.append(out.path)
                    return out
                with patch.object(review_checks, "seal_prior_bytes", _issue):
                    out = review_checks.document_receipt_inputs(
                        root, "milestones", ms_path, ms_raw2, prior_report=rep, prior_file_reader=_reader,
                        prior_trusted_exec_sha256=exec_sha, prior_author_channel=author,
                    )
                self.assertFalse(out["prior_check"]["ok"])
                self.assertEqual((len(seals), [a for a in reads if a.endswith(".raw")], out["prior_check"]["missing_snapshot"]), (0, [], False))
                self.assertEqual([f["path"] for f in out["prior_check"]["findings"]], [f"/input/doc_receipt/upstream_lines/{prd_mat}"])
        # 2) 无法确证 scope（plan.milestones.json 已覆写且确认事件 requirement_count 与 PRD 不等、缺显式 raw）→ 0 签发、0 读 .raw、/input/prior/upstream_lines
        root_unp = self._fresh_root("r50_p12_f8_unprovable_ms_scope")
        p1u = self._register_prd(root_unp, 1, reqs, acs)
        a1u = self._register_arch(root_unp, 1, p1u, ["REQ-01", "REQ-02"])
        self._write_doc(root_unp, ms_path, ms_raw1.decode("utf-8"))
        fixture_append(Ledger(root_unp),
            "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
            {"kind": "milestone", "id": "PLAN", "rev": 1},
            {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self._pin_ref(a1u), "milestone_count": 2, "requirement_count": 1,
             "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(plan1))},
            at="2026-12-01T11:05:00+08:00",
        )
        no_raw = {k: v for k, v in res1.files.items() if not k.endswith(".raw")}
        reads_u, seals_u = [], []
        def _reader_u(addr):
            reads_u.append(addr)
            return no_raw[addr]
        def _issue_u(*a, **k):
            out = orig_seal(*a, **k)
            if isinstance(out, review_checks.SealedBytes):
                seals_u.append(out.path)
            return out
        with patch.object(review_checks, "seal_prior_bytes", _issue_u):
            out_u = review_checks.document_receipt_inputs(
                root_unp, "milestones", ms_path, ms_raw2, prior_report=res1.report, prior_file_reader=_reader_u,
                prior_trusted_exec_sha256=res1.report["input"]["doc_receipt"]["exec_sha256"], prior_author_channel=author,
            )
        self.assertFalse(out_u["prior_check"]["ok"])
        self.assertEqual((len(seals_u), [a for a in reads_u if a.endswith(".raw")], out_u["prior_check"]["missing_snapshot"]), (0, [], False))
        self.assertEqual([f["path"] for f in out_u["prior_check"]["findings"]], ["/input/prior/upstream_lines"])
        self.assertNotIn("derive_lines", inspect.signature(review_checks._binding_materials).parameters)

    def test_r50_p13_derived_fields_tamper_rejected_in_verify_and_gates(self) -> None:
        """R50 P1-3：brief、independence.note、summary.inherited_count 篡改在重放与 gates()['registration'] 均被拒。"""
        root = self._fresh_root("r50_p13_derived_fields")
        reqs, acs = self._sample_reqs_acs()
        prd_path = "prd/PRD-0001.md"
        raw_prd = self._write_doc(root, prd_path, self._prd_md(1, reqs, acs))
        inputs = review_checks.document_receipt_inputs(root, "prd", prd_path, raw_prd)
        self.assertTrue(inputs["ok"], inputs["findings"])
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        bundle = doc_review.run_document_review(
            inputs, raw_prd, groups, self._probe_for(groups, 0),
            execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        self.assertIn("covered=4/4", bundle.report["brief"])
        self.assertEqual(bundle.receipt["summary"]["inherited_count"], 0)
        gate_art = {**inputs["artifact"], "scope": inputs["scope"]}
        orig_exec_sha = bundle.report["input"]["doc_receipt"]["exec_sha256"]
        # 1) 正常对照：重放 ok=True
        clean_ver = review_checks.verify_document_receipt(
            bundle.report, inputs["artifact"], inputs["scope"], file_reader=bundle.files.__getitem__, raw=raw_prd,
            root=root, trusted_exec_sha256=orig_exec_sha, author_channel=author,
        )
        self.assertTrue(clean_ver["ok"], clean_ver["findings"])
        # 2) 三类独立篡改（后两例仅重绑收据、宿主 exec 摘要不变）→ verify 拒 E_REVIEW_RECORD_STALE + 精确路径，gates()['registration'] 全 fail
        cases = (
            ("brief_covered_0_of_4", None, lambda rep: rep.update(brief=rep["brief"].replace("covered=4/4", "covered=0/4")), "/brief"),
            ("independence_note_same", lambda r: r["independence"].update(note="作者与评审相同"), None, "/input/doc_receipt/independence/note"),
            ("summary_inherited_count_1", lambda r: r["summary"].update(inherited_count=1), None, "/input/doc_receipt/summary/inherited_count"),
        )
        for label, m_rec, m_rep, expected_path in cases:
            with self.subTest(case=label):
                rep, files, exec_sha = self._r49_rebind(bundle, mutate_receipt=m_rec, mutate_report=m_rep, drop_raw=False)
                self.assertEqual(exec_sha, orig_exec_sha)
                ver = review_checks.verify_document_receipt(
                    rep, inputs["artifact"], inputs["scope"], file_reader=files.__getitem__, raw=raw_prd,
                    root=root, trusted_exec_sha256=orig_exec_sha, author_channel=author,
                )
                self.assertFalse(ver["ok"], f"{label} 重放不应 ok=True")
                self.assertEqual(ver["code"], "E_REVIEW_RECORD_STALE")
                self.assertIn(expected_path, [f["path"] for f in ver["findings"]], ver["findings"])
                disk_root = self._fresh_root(f"r50_p13_disk_{label}")
                self._write_doc(disk_root, prd_path, raw_prd.decode("utf-8"))
                for rel_p, blob in files.items():
                    dst = disk_root / rel_p
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(blob)
                reg_disk = review_checks.gates(disk_root, report=rep, artifact=gate_art, required_pins=[], now=at)["registration"]
                self.assertEqual(reg_disk["verdict"], "fail", f"{label} 落盘证据注册门应拒绝")
                self.assertIn(expected_path, [f["path"] for f in reg_disk["findings"]], reg_disk["findings"])
                reg_chk = review_checks.gates(root, report=rep, artifact=gate_art, required_pins=[], now=at, doc_receipt_check=ver)["registration"]
                self.assertEqual(reg_chk["verdict"], "fail", f"{label} 传 doc_receipt_check 注册门应拒绝")
                self.assertIn(expected_path, [f["path"] for f in reg_chk["findings"]], reg_chk["findings"])
                reg_rdr = review_checks.gates(root, report=rep, artifact=gate_art, required_pins=[], now=at, file_reader=files.__getitem__, trusted_exec_sha256=orig_exec_sha, author_channel=author)["registration"]
                self.assertEqual(reg_rdr["verdict"], "fail", f"{label} 传 file_reader 注册门应拒绝")
                self.assertIn(expected_path, [f["path"] for f in reg_rdr["findings"]], reg_rdr["findings"])
        # 3) 正常对照在注册门 doc_receipt_check / file_reader / 落盘证据三种入口均 pass
        self.assertEqual(review_checks.gates(root, report=bundle.report, artifact=gate_art, required_pins=[], now=at, doc_receipt_check=clean_ver)["registration"]["verdict"], "pass")
        self.assertEqual(review_checks.gates(root, report=bundle.report, artifact=gate_art, required_pins=[], now=at, file_reader=bundle.files.__getitem__, trusted_exec_sha256=orig_exec_sha, author_channel=author)["registration"]["verdict"], "pass")
        # 4) 盘上无证据目录、未传额外参数时，默认注册门按 R51 P1-1 fail-closed 拒绝于 /input/doc_receipt
        rep_b, _, _ = self._r49_rebind(bundle, mutate_report=lambda rep: rep.update(brief=rep["brief"].replace("covered=4/4", "covered=0/4")), drop_raw=False)
        reg_bare = review_checks.gates(root, report=rep_b, artifact=gate_art, required_pins=[], now=at)["registration"]
        self.assertEqual(reg_bare["verdict"], "fail")
        self.assertIn("/input/doc_receipt", [f["path"] for f in reg_bare["findings"]])

    def test_r50_p14_check_evidence_shards_unpacked_assignments(self) -> None:
        """R50 P1-4：doc_receipt_binding.check_evidence_shards 中不得把多项赋值合并为元组解包赋值。"""
        src = (_SRC_CODIST / "doc_receipt_binding.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        fn = next(node for node in _iter_functions(tree) if node.name == "check_evidence_shards")
        packed = [
            node.lineno for node in ast.walk(fn)
            if isinstance(node, ast.Assign) and any(isinstance(t, (ast.Tuple, ast.List)) for t in node.targets)
        ]
        self.assertEqual(packed, [], f"check_evidence_shards 含合并元组赋值行: {packed}")

    def _r51_clean_prd_bundle(self, tag: str):
        """构造真实 4/4、inherited_count=0 的 PRD 对照包供 R51 注册门正反例复用。"""
        root = self._fresh_root(tag)
        reqs, acs = self._sample_reqs_acs()
        prd_path = "prd/PRD-0001.md"
        raw_prd = self._write_doc(root, prd_path, self._prd_md(1, reqs, acs))
        inputs = review_checks.document_receipt_inputs(root, "prd", prd_path, raw_prd)
        self.assertTrue(inputs["ok"], inputs["findings"])
        groups, author = self._groups()[:1], {"provider": "worker-vendor", "model": "worker-model"}
        at = "2026-12-01T12:00:00+08:00"
        adp, _, _ = self._doc_adapter(self._clear_items_ans(self._prd_baseline_rubric("REQ-01")))
        bundle = doc_review.run_document_review(
            inputs, raw_prd, groups, self._probe_for(groups, 0),
            execute=adp.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at,
        )
        self.assertTrue(bundle.ok, bundle.findings)
        self.assertIn("covered=4/4", bundle.report["brief"])
        self.assertEqual(bundle.receipt["summary"]["inherited_count"], 0)
        gate_art = {**inputs["artifact"], "scope": inputs["scope"]}
        return root, prd_path, raw_prd, inputs, bundle, gate_art, author, at

    def test_r51_p11_default_gate_fail_closed_when_receipt_or_exec_unreadable(self) -> None:
        """R51 P1-1：报告声明 doc_receipt 但收据或 exec 不可读时，默认注册入口必须 fail-closed 落 /input/doc_receipt。"""
        root, prd_path, raw_prd, inputs, bundle, gate_art, _author, at = self._r51_clean_prd_bundle("r51_p11_missing_receipt")
        orig_exec_sha = bundle.report["input"]["doc_receipt"]["exec_sha256"]
        tamper_cases = (
            ("independence_note_same", lambda r: r["independence"].update(note="作者与评审相同")),
            ("summary_inherited_count_1", lambda r: r["summary"].update(inherited_count=1)),
            ("clean_report_missing_receipt", None),
        )
        for label, m_rec in tamper_cases:
            with self.subTest(case=label):
                rep, files, exec_sha = self._r49_rebind(bundle, mutate_receipt=m_rec, drop_raw=False) if m_rec else (json.loads(bundle.report_bytes), dict(bundle.files), orig_exec_sha)
                self.assertEqual(exec_sha, orig_exec_sha)
                miss_root = self._fresh_root(f"r51_p11_{label}")
                self._write_doc(miss_root, prd_path, raw_prd.decode("utf-8"))
                # 只读得到制品，故意不落所引用的收据文件
                reg = review_checks.gates(miss_root, report=rep, artifact=gate_art, required_pins=[], now=at)["registration"]
                self.assertEqual(reg["verdict"], "fail", f"{label} 收据不可读时默认注册门不应放行")
                self.assertTrue(any(f["path"] == "/input/doc_receipt" and f["severity"] == "block" for f in reg["findings"]), reg["findings"])
                rep_path = review_placeholder.review_path(miss_root, "PRD-0001", 1)
                rep_path.parent.mkdir(parents=True, exist_ok=True)
                rep_path.write_bytes(canonical.canonical_bytes(rep) + b"\n")
                gate_findings = review_record_gate.gate(
                    miss_root, kind="prd", artifact_id="PRD-0001", revision=1,
                    path=miss_root / prd_path, pins=[], scope=inputs["scope"], now=at,
                )
                self.assertTrue(any(f["path"] == "/input/doc_receipt" and f["severity"] == "block" for f in gate_findings), gate_findings)
        # 收据与分片可读但 exec 不可读 → 同样 fail-closed 落 /input/doc_receipt
        exec_miss_root = self._fresh_root("r51_p11_missing_exec")
        self._write_doc(exec_miss_root, prd_path, raw_prd.decode("utf-8"))
        exec_path = bundle.report["input"]["doc_receipt"]["exec_path"]
        for rel_p, blob in bundle.files.items():
            if rel_p == exec_path:
                continue
            dst = exec_miss_root / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(blob)
        reg_ex = review_checks.gates(exec_miss_root, report=bundle.report, artifact=gate_art, required_pins=[], now=at)["registration"]
        self.assertEqual(reg_ex["verdict"], "fail", "exec 不可读时默认注册门不应放行")
        self.assertTrue(any(f["path"] == "/input/doc_receipt" and f["severity"] == "block" for f in reg_ex["findings"]), reg_ex["findings"])

    def test_r51_p12_explicit_doc_receipt_check_bound_to_report_digest_and_verified_counts(self) -> None:
        """R51 P1-2：显式 doc_receipt_check 绑定已复核主报告摘要；改过主报告计数与 brief 时不得复用旧成功结果。"""
        root, _prd_path, raw_prd, inputs, bundle, gate_art, author, at = self._r51_clean_prd_bundle("r51_p12_reuse_check")
        orig_exec_sha = bundle.report["input"]["doc_receipt"]["exec_sha256"]
        clean_ver = review_checks.verify_document_receipt(
            bundle.report, inputs["artifact"], inputs["scope"], file_reader=bundle.files.__getitem__, raw=raw_prd,
            root=root, trusted_exec_sha256=orig_exec_sha, author_channel=author,
        )
        self.assertTrue(clean_ver["ok"], clean_ver["findings"])
        mut_rep = json.loads(bundle.report_bytes)
        mut_rep["input"]["doc_receipt"]["covered_count"] = 0
        mut_rep["input"]["doc_receipt"]["missing_count"] = 4
        mut_rep["brief"] = mut_rep["brief"].replace("covered=4/4", "covered=0/4")
        # 1) 重新复核在 /input/doc_receipt/covered_count 拒绝
        re_ver = review_checks.verify_document_receipt(
            mut_rep, inputs["artifact"], inputs["scope"], file_reader=bundle.files.__getitem__, raw=raw_prd,
            root=root, trusted_exec_sha256=orig_exec_sha, author_channel=author,
        )
        self.assertFalse(re_ver["ok"])
        self.assertIn("/input/doc_receipt/covered_count", [f["path"] for f in re_ver["findings"]], re_ver["findings"])
        # 2) 把原先真实的成功结果传给 gates → 必须因主报告摘要不一致而拒于 /input/doc_receipt
        with self.subTest(step="reuse_old_clean_ver"):
            reg = review_checks.gates(root, report=mut_rep, artifact=gate_art, required_pins=[], now=at, doc_receipt_check=clean_ver)["registration"]
            self.assertEqual(reg["verdict"], "fail", "改过主报告后复用旧成功复核结果不得放行")
            self.assertTrue(
                any(f["path"] == "/input/doc_receipt" and f["severity"] == "block" and "复核结果与当前报告不一致" in f["message"] for f in reg["findings"]),
                reg["findings"],
            )
        # 3) 成功复核结果必须携带已复核主报告 canonical bytes 的 sha256
        with self.subTest(step="report_sha256_bound"):
            self.assertEqual(clean_ver.get("report_sha256"), canonical.sha256_hex(canonical.canonical_bytes(bundle.report)))
        # 4) 即使伪造匹配新主报告摘要的 doc_receipt_check，计数与 brief 复算仍取已验收据/重建行而非主报告自报
        with self.subTest(step="forged_report_sha_still_uses_verified_counts"):
            forged_ver = {**clean_ver, "report_sha256": canonical.sha256_hex(canonical.canonical_bytes(mut_rep))}
            reg_forged = review_checks.gates(root, report=mut_rep, artifact=gate_art, required_pins=[], now=at, doc_receipt_check=forged_ver)["registration"]
            self.assertEqual(reg_forged["verdict"], "fail", "伪造报告摘要的 doc_receipt_check 仍不得用主报告自报计数复算 brief")
            forged_paths = [f["path"] for f in reg_forged["findings"]]
            self.assertIn("/brief", forged_paths, reg_forged["findings"])
            self.assertIn("/input/doc_receipt/covered_count", forged_paths, reg_forged["findings"])

    def test_r51_positive_default_gate_passes_when_receipt_and_exec_readable_and_consistent(self) -> None:
        """R51 正向用例：报告声明 doc_receipt 且盘上收据/exec/分片完整一致时，默认注册入口仍放行 pass。"""
        _root, prd_path, raw_prd, inputs, bundle, gate_art, _author, at = self._r51_clean_prd_bundle("r51_pos_disk")
        disk_root = self._fresh_root("r51_pos_disk_ok")
        self._write_doc(disk_root, prd_path, raw_prd.decode("utf-8"))
        for rel_p, blob in bundle.files.items():
            dst = disk_root / rel_p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(blob)
        reg = review_checks.gates(disk_root, report=bundle.report, artifact=gate_art, required_pins=[], now=at)["registration"]
        self.assertEqual(reg["verdict"], "pass", reg["findings"])
        self.assertEqual(reg["findings"], [])
        rep_path = review_placeholder.review_path(disk_root, "PRD-0001", 1)
        rep_path.parent.mkdir(parents=True, exist_ok=True)
        rep_path.write_bytes(bundle.report_bytes)
        gate_findings = review_record_gate.gate(
            disk_root, kind="prd", artifact_id="PRD-0001", revision=1,
            path=disk_root / prd_path, pins=[], scope=inputs["scope"], now=at,
        )
        self.assertEqual(gate_findings, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
