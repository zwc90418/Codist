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
import unittest
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest.mock import patch

from codist import (
    arch_schema, canonical, channel_adapter, declarations, doc_review,
    milestones, review_channel, review_checks, review_lenses, review_model,
    review_rubric, review_schema, review_transport,
)
from codist.ledger_store import Ledger
from tests.review_fakes import baseline_answer


def _extract_request_hash(prompt_file: Path) -> str:
    match = re.search(r'"request_hash":"([a-f0-9]{64})"', prompt_file.read_text(encoding="utf-8"))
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


class DocReviewRun(unittest.TestCase):
    """DRW-0056/T01 共享只读传输接缝测试（传输前置，端到端由 T03 验证）。"""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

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

    def test_four_document_types_execute_then_register(self) -> None:
        """C-01（传输前置，端到端由 T03 验证）：四类文档中性题面与既有 code 包装器共用只读传输与候选字节预算。"""
        # 边界核对：公开入口不接受外部 plan 绕过只读校验；review_transport 不导入 channel_adapter/review_channel
        self.assertNotIn("plan", inspect.signature(review_channel.readonly_transport).parameters)
        self.assertNotIn("plan", inspect.signature(review_transport.run_readonly).parameters)
        # 自校验 AST 检查器能同时识别 `from . import X` 与 `from .X import Y`
        self.assertIn("channel_adapter", _imported_modules("from . import channel_adapter\n"))
        self.assertIn("channel_adapter", _imported_modules("from .channel_adapter import ExecRequest\n"))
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
                    text = prompt_file.read_text(encoding="utf-8")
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
                self.assertNotIn("完整三栏 JSON", seen_prompts[0])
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
            text = prompt_file.read_text(encoding="utf-8")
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

    def _arch_md(self, rev: int, prd_pin: dict, comp_reqs: list[str]) -> str:
        block = {
            "schema": "codist/arch@4", "arch_id": "ARCH-0001", "revision": rev, "prd": prd_pin,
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
            "prd": prd_pin, "scope": {"req_refs": req_refs, "ac_refs": ac_refs}, "tasks": tasks,
            "architecture": {
                "arch": {"arch_id": arch_pin["id"], "revision": arch_pin["rev"], "hash": arch_pin["hash"]},
                "modules": [{"id": "m_core", "layer": "domain", "component": "core"}],
                "entrypoints": [{"id": "EP-01", "kind": "test", "created_by": tasks[0]["task_id"], "invoke": "{python} -m unittest", "auth": "none", "limits": {"timeout_s": 60}, "resolution_by": [], "e2e": {"cmd": "{python} -m unittest", "expect_exit": 0}}],
                "wiring": [],
            },
        }
        return f"# {drawing_id} rev{rev}\n\nDRW-MARKER-{drawing_id}-REV{rev}\n```codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"

    def _milestones_md(self, prd_pin: dict, arch_pin: dict, reqs: list[str]) -> str:
        block = {
            "schema": "codist/milestones@2", "prd": prd_pin, "arch": arch_pin,
            "milestones": [{"id": "M1", "title": "base", "after": [], "from_state": "init", "to_state": "done", "req_refs": reqs}],
        }
        return f"# MILESTONES\n\nMS-MARKER-001\n```codist-milestones\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"

    def _register_prd(self, root: Path, rev: int, reqs: list[dict], acs: list[dict]) -> dict:
        block = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": rev, "requirements": reqs, "acceptance": acs, "glossary": [], "out_of_scope": []}
        digest = canonical.prd_hash(block)
        snap = {"schema": "codist/prd-snapshot@1", "prd_id": "PRD-0001", "revision": rev, "prd_hash": digest, "machine": block}
        self._write_doc(root, f"prd/PRD-0001.rev{rev}.json", json.dumps(snap, ensure_ascii=False, indent=2) + "\n")
        reg_path = root / "prd" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["entries"] if reg_path.exists() else []
        entries = [e for e in entries if e["revision"] != rev] + [{"prd_id": "PRD-0001", "revision": rev, "prd_hash": digest}]
        self._write_doc(root, "prd/REGISTRY.json", json.dumps({"schema": "codist/prd-registry@1", "entries": entries}, ensure_ascii=False, indent=2) + "\n")
        ts = f"2026-12-01T10:0{rev}:00+08:00"
        Ledger(root).append("prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": rev}, {"prd_id": "PRD-0001", "revision": rev, "prd_hash": digest, "digest": digest, "title": f"PRD rev{rev}", "req_count": len(reqs), "ac_count": len(acs), "confirmed_by": "operator", "confirmed_at": ts}, at=ts)
        return {"kind": "prd", "id": "PRD-0001", "rev": rev, "hash": digest}

    def _register_arch(self, root: Path, rev: int, prd_pin: dict, comp_reqs: list[str]) -> dict:
        md = self._arch_md(rev, prd_pin, comp_reqs)
        block, _ = arch_schema.parse(md)
        assert block is not None
        digest = arch_schema.content_digest(block)
        self._write_doc(root, f"arch/ARCH-0001.rev{rev}.md", md)
        reg_path = root / "arch" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["archs"] if reg_path.exists() else []
        entries = [e for e in entries if e["revision"] != rev] + [{"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest, "prd": {k: prd_pin[k] for k in ("id", "rev", "hash")}}]
        self._write_doc(root, "arch/REGISTRY.json", json.dumps({"schema": "codist/arch-registry@1", "archs": entries}, ensure_ascii=False, indent=2) + "\n")
        Ledger(root).append("arch.registered", {"role": "validator", "id": "codist.arch"}, {"kind": "arch", "id": "ARCH-0001", "rev": rev}, {"arch_id": "ARCH-0001", "revision": rev, "arch_hash": digest, "prd": {k: prd_pin[k] for k in ("id", "rev", "hash")}}, at=f"2026-12-01T10:1{rev}:00+08:00")
        return {"kind": "arch", "id": "ARCH-0001", "rev": rev, "hash": digest}

    def _register_drawing(self, root: Path, rev: int, raw_md: bytes, *, drawing_id: str = "DRW-0001") -> dict:
        from codist import drawing_parse
        block, _ = drawing_parse.parse_document(raw_md.decode("utf-8"))
        assert block is not None
        digest = declarations.drawing_hash(block)
        snap = {**block, "drawing_hash": digest}
        snap_raw = self._write_doc(root, f"drawings/{drawing_id}.rev{rev}.json", json.dumps(snap, ensure_ascii=False, indent=2) + "\n")
        self._write_doc(root, f"drawings/archive/{drawing_id}.rev{rev}.md", raw_md.decode("utf-8"))
        reg_path = root / "drawings" / "REGISTRY.json"
        entries = json.loads(reg_path.read_text(encoding="utf-8"))["entries"] if reg_path.exists() else []
        entries = [e for e in entries if not (e["drawing_id"] == drawing_id and e["revision"] == rev)] + [{"drawing_id": drawing_id, "revision": rev, "drawing_hash": digest}]
        self._write_doc(root, "drawings/REGISTRY.json", json.dumps({"schema": "codist/drawing-registry@1", "entries": entries}, ensure_ascii=False, indent=2) + "\n")
        Ledger(root).append("drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": drawing_id, "rev": rev}, {"drawing_id": drawing_id, "revision": rev, "drawing_hash": digest, "json_hash": canonical.sha256_hex(snap_raw), "prd": {k: block["prd"][k] for k in ("id", "rev", "hash")}, "task_ids": [t["task_id"] for t in block["tasks"]], "milestone": block["milestone"]}, at=f"2026-12-01T10:2{rev}:00+08:00")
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
                lines[int(lm.group(1))] = lm.group(2)
        return m_path.group(1), m_sha.group(1), json.loads(m_keys.group(1)), lines

    def _find_line(self, lines: dict[int, str], token: str) -> tuple[int, str]:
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
            text = prompt_file.read_text(encoding="utf-8")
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
        self.assertIn("prd-baseline#1", prompts[0])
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
        Ledger(root).append("milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1}, at="2026-12-01T11:00:00+08:00")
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
        self.assertTrue(review_checks.verify_document_receipt(ok_r1.report, inputs["artifact"], inputs["scope"], file_reader=combined_files.__getitem__, raw=raw_prd)["ok"])
        self.assertTrue(review_checks.verify_document_receipt(ok_r2.report, inputs["artifact"], inputs["scope"], file_reader=combined_files.__getitem__, raw=raw_prd)["ok"])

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
            ("prd", "prd/PRD-0002.md", raw_prd_c, root_clean, self._prd_baseline_rubric("REQ-01"), None, "prd-baseline#1"),
            ("arch", "arch/ARCH-0001.md", raw_arch_c, root_clean, arch_rub, {"lines": arch_lines}, "ARCH 双线"),
            ("drawing", "drawings/DRW-0001.md", raw_drw_c, root_clean, self._drawing_rubric_payload(["AC-01", "AC-02"], ["T01"]), None, "drawing-four#1"),
            ("milestones", "docs/MILESTONES.draft.md", raw_ms_c, root_clean, self._milestones_baseline_rubric("REQ-01"), None, "milestone-pattern#1"),
        ]
        for dtype, rpath, rbytes, rroot, rub_obj, extra_cov, expected_prompt_tok in cases:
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
                self.assertIn(expected_prompt_tok, seen_p[0])
                self.assertTrue(r.report["reviewer"]["independence_declared"])
                self.assertEqual(r.receipt["exits"][0]["exit_code"], 0)
                if dtype == "drawing":
                    # 题面交付适用上游材料，支持引用上游已展示行并可重放；未展示行拒绝（P1-5）
                    self.assertIn("UPSTREAM[arch/ARCH-0001.rev1.md]:", seen_p[0])
                    arch_mat = "arch/ARCH-0001.rev1.md"
                    shown_ln, shown_txt = d_in["upstream_excerpts"][arch_mat][0]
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
                    rep_up = review_checks.verify_document_receipt(r_up.report, d_in["artifact"], d_in["scope"], file_reader=r_up.files.__getitem__, raw=rbytes, root=rroot)
                    self.assertTrue(rep_up["ok"], rep_up["findings"])
                    # 篡改收据 upstream_lines 加入未展示行 → 重放重算展示清单并拒绝 E_REVIEW_RECORD_STALE（R3 P1-5）
                    t_rec = json.loads(json.dumps(r_up.receipt))
                    t_rec["upstream_lines"][arch_mat] = sorted(set(t_rec["upstream_lines"][arch_mat]) | {99})
                    t_rb = canonical.canonical_bytes(t_rec) + b"\n"
                    t_rep = json.loads(json.dumps(r_up.report))
                    t_rpath = t_rep["input"]["doc_receipt"]["path"]
                    t_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(t_rb), "bytes_len": len(t_rb)})
                    t_files = {**r_up.files, t_rpath: t_rb}
                    self.assertEqual(review_checks.verify_document_receipt(t_rep, d_in["artifact"], d_in["scope"], file_reader=t_files.__getitem__, raw=rbytes, root=rroot)["code"], "E_REVIEW_RECORD_STALE")
                    # 清空收据 pins/upstream_lines（即使逐项引文都在候选正文）→ root 重放以候选权威 pins 拒绝；upstream_excerpts 路径删材料哈希同拒（R4 P1-5）
                    clr_rec = json.loads(json.dumps(r.receipt))
                    clr_rec["pins"] = []
                    clr_rec["upstream_lines"] = {}
                    clr_rb = canonical.canonical_bytes(clr_rec) + b"\n"
                    clr_rep = json.loads(json.dumps(r.report))
                    clr_rpath = clr_rep["input"]["doc_receipt"]["path"]
                    clr_rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(clr_rb), "bytes_len": len(clr_rb)})
                    self.assertEqual(review_checks.verify_document_receipt(clr_rep, d_in["artifact"], d_in["scope"], file_reader={**r.files, clr_rpath: clr_rb}.__getitem__, raw=rbytes, root=rroot)["code"], "E_REVIEW_RECORD_STALE")
                    no_mat_rep = json.loads(json.dumps(r_up.report))
                    no_mat_rep["input"]["materials"].pop(arch_mat, None)
                    self.assertEqual(review_checks.verify_document_receipt(no_mat_rep, d_in["artifact"], d_in["scope"], file_reader=r_up.files.__getitem__, raw=rbytes, upstream_excerpts=d_in["upstream_excerpts"])["code"], "E_REVIEW_RECORD_STALE")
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
        long_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_long)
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
            text = prompt_file.read_text(encoding="utf-8")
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
        in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=prior_res.report, prior_artifact_raw=raw1, prior_file_reader=prior_res.files.__getitem__)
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
        self.assertTrue(review_checks.verify_document_receipt(delta_res.report, in2["artifact"], in2["scope"], file_reader=delta_res.files.__getitem__, raw=raw2, expected_inherited=in2["inherited"])["ok"])
        self.assertEqual(review_checks.verify_document_receipt(delta_res.report, in2["artifact"], in2["scope"], file_reader=delta_res.files.__getitem__, raw=raw2)["code"], "E_REVIEW_RECORD_STALE")

        # 1a) 三代继承（rev1 -> rev2 -> rev3）：区分注册内容摘要与原文字节摘要，缺祖先三件套或篡改祖先均拒，完整可回读则通过（R3 P1-3）
        self._register_prd(root, 2, reqs2, acs2)
        reqs3 = [reqs1[0], {**reqs2[1], "statement": "第三版需求二（再次修改）"}]
        raw3 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs3, acs2))
        # 无 prior_chain（读不到 rev1 报告/收据/分片/原始答卷）→ 拒绝 E_REVIEW_RECORD_STALE
        in3_nochain = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, prior_report=delta_res.report, prior_artifact_raw=raw2, prior_file_reader=delta_res.files.__getitem__)
        self.assertFalse(in3_nochain["ok"])
        self.assertEqual(in3_nochain["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in3_nochain["inherited"], {})
        # 提供完整可回读的 rev1 祖先三件套 → 三代继承通过且保留 REQ-01/AC-01
        chain_ok = {1: {"report": prior_res.report, "raw": raw1, "file_reader": prior_res.files.__getitem__}}
        in3_ok = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, prior_report=delta_res.report, prior_artifact_raw=raw2, prior_file_reader=delta_res.files.__getitem__, prior_chain=chain_ok)
        self.assertTrue(in3_ok["ok"], in3_ok["findings"])
        self.assertIn(("req_refs", "REQ-01"), in3_ok["inherited"])
        self.assertIn(("ac_refs", "AC-01"), in3_ok["inherited"])
        self.assertNotIn(("req_refs", "REQ-02"), in3_ok["inherited"])
        # 篡改祖先 rev1 报告 → 三代继承失败 E_REVIEW_RECORD_STALE
        bad_anc_rep = json.loads(json.dumps(prior_res.report))
        bad_anc_rep["brief"] = "tampered ancestor brief"
        in3_badanc = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3, prior_report=delta_res.report, prior_artifact_raw=raw2, prior_file_reader=delta_res.files.__getitem__, prior_chain={1: {"report": bad_anc_rep, "raw": raw1, "file_reader": prior_res.files.__getitem__}})
        self.assertFalse(in3_badanc["ok"])
        self.assertEqual(in3_badanc["code"], "E_REVIEW_RECORD_STALE")
        # rev3 将 REQ-02 改回 rev1 并传入合法 rev1 前报 → delta 事实基线仍为最新注册版 rev2，不被 rev1 覆盖（R3 P1-4）
        raw3_revert = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(3, reqs1, acs1))
        in3_rev = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw3_revert, prior_report=prior_res.report, prior_artifact_raw=raw1, prior_file_reader=prior_res.files.__getitem__)
        self.assertTrue(in3_rev["ok"], in3_rev["findings"])
        self.assertNotEqual(in3_rev["previous_item_digests"][("req_refs", "REQ-02")], in3_rev["item_digests"][("req_refs", "REQ-02")])
        self.assertEqual(in3_rev["previous_item_digests"][("req_refs", "REQ-02")], in2["item_digests"][("req_refs", "REQ-02")])
        # 回到 rev2 语义继续后续子用例（清理临时注册的 rev2 需要独立子根，故这里用独立子根测试改 AC-01）
        root_sub = self.tmp / "c03_sub"
        root_sub.mkdir()
        self._register_prd(root_sub, 1, reqs1, acs1)
        self._register_arch(root_sub, 1, prd_pin1, ["REQ-01", "REQ-02"])
        raw_ac1_chg = self._write_doc(root_sub, "prd/PRD-0001.md", self._prd_md(2, reqs1, [{**acs1[0], "criterion": "被修改后的 AC-01 判据"}, acs1[1]]))
        in_ac1_chg = review_checks.document_receipt_inputs(root_sub, "prd", "prd/PRD-0001.md", raw_ac1_chg, prior_report=prior_res.report, prior_artifact_raw=raw1, prior_file_reader=prior_res.files.__getitem__)
        self.assertTrue(in_ac1_chg["ok"], in_ac1_chg["findings"])
        self.assertNotIn(("req_refs", "REQ-01"), in_ac1_chg["inherited"])
        self.assertNotIn(("ac_refs", "AC-01"), in_ac1_chg["inherited"])
        self.assertIn(("req_refs", "REQ-02"), in_ac1_chg["inherited"])
        root = root_sub
        raw2 = self._write_doc(root, "prd/PRD-0001.md", self._prd_md(2, reqs2, acs2))

        # 2) 反例：篡改前报分片字节 / 改外层结论冒充通过独立 / 前报快照失真 → 不继承并拒绝 E_REVIEW_RECORD_STALE（P1-3）
        tampered_files = dict(prior_res.files)
        first_shard_path = prior_res.receipt["evidence_shards"][0]["path"]
        tampered_files[first_shard_path] = tampered_files[first_shard_path] + b" "
        tamp_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=prior_res.report, prior_artifact_raw=raw1, prior_file_reader=tampered_files.__getitem__)
        self.assertFalse(tamp_in["ok"])
        self.assertEqual(tamp_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(tamp_in["inherited"], {})
        adp_t, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": in2["artifact"]["sha256"], "items": [], "rubric": delta_rubric, "findings": []})
        tampered_res = doc_review.run_document_review(tamp_in, raw2, groups, self._probe_for(groups, 0), execute=adp_t.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at)
        self.assertFalse(tampered_res.ok)
        self.assertEqual(tampered_res.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual(tampered_res.receipt["summary"]["inherited_count"], 0)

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
        spoof_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=spoofed_outer, prior_artifact_raw=raw1, prior_file_reader=fail_prior_res.files.__getitem__)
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
        scrub_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=scrub_rep, prior_artifact_raw=raw1, prior_file_reader=scrub_files.__getitem__)
        self.assertFalse(scrub_in["ok"])
        self.assertEqual(scrub_in["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(scrub_in["inherited"], {})

        bad_snap_in = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=prior_res.report, prior_artifact_raw=raw1 + b"\n", prior_file_reader=prior_res.files.__getitem__)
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
        unreg_in2 = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw2, prior_report=unreg_prior.report, prior_artifact_raw=raw_unreg1, prior_file_reader=unreg_prior.files.__getitem__)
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

        # 注册 PRD rev2：REQ-01/REQ-02/AC-01/AC-02 全等价，仅新增无关 REQ-99/AC-99
        reqs_eq = reqs1 + [{"req_id": "REQ-99", "statement": "无关新增需求", "origin": "user", "source_refs": ["codist/demo#99"], "acceptance": ["AC-99"]}]
        acs_eq = acs1 + [{"ac_id": "AC-99", "criterion": "无关验收", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}]
        prd_pin_eq = self._register_prd(root, 2, reqs_eq, acs_eq)
        t2_v2 = {**t2_v1, "title": "task2 v2 changed"}
        raw_d2 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd_pin_eq, arch_pin1, [t1, t2_v2]))
        in_d2 = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, prior_report=d1_res.report, prior_artifact_raw=raw_d1, prior_file_reader=d1_res.files.__getitem__)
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
        raw_d2_chg = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(2, prd_pin_chg, arch_pin1, [t1, t2_v2]))
        in_d2_chg = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2_chg, prior_report=d1_res.report, prior_artifact_raw=raw_d1, prior_file_reader=d1_res.files.__getitem__)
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
        forged_pin_in = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0001.md", raw_d2, prior_report=forged_pin_prior, prior_artifact_raw=raw_d1, prior_file_reader=d1_res.files.__getitem__)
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
        self._register_drawing(root, 2, raw_d2)  # DRW-0001 rev2 only changed T02; T01 slice unchanged!
        raw_x2 = self._write_doc(root, "drawings/DRW-0002.md", self._drawing_md(2, prd_pin1, arch_pin1, [t_dep], drawing_id="DRW-0002"))
        in_x2_eq = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_x2, prior_report=x1_res.report, prior_artifact_raw=raw_x1, prior_file_reader=x1_res.files.__getitem__)
        self.assertTrue(in_x2_eq["ok"], in_x2_eq["findings"])
        self.assertTrue(in_x2_eq["prior_check"]["pins_equivalent"])
        self.assertIn(("tasks", "T01"), in_x2_eq["inherited"])
        t1_chg = {**t1, "done_when": {"evidence": ["C-01", "C-99"], "fail": []}}
        raw_d3 = self._write_doc(root, "drawings/DRW-0001.md", self._drawing_md(3, prd_pin1, arch_pin1, [t1_chg, t2_v2]))
        self._register_drawing(root, 3, raw_d3)  # DRW-0001 rev3 changed T01!
        in_x2_chg = review_checks.document_receipt_inputs(root, "drawing", "drawings/DRW-0002.md", raw_x2, prior_report=x1_res.report, prior_artifact_raw=raw_x1, prior_file_reader=x1_res.files.__getitem__)
        self.assertTrue(in_x2_chg["ok"], in_x2_chg["findings"])
        self.assertFalse(in_x2_chg["prior_check"]["pins_equivalent"])
        self.assertEqual(in_x2_chg["inherited"], {})

        # 5) 真实已确认里程碑 rev1 -> rev2 正反例（保留候选 ID=MILESTONES，账本查 object.PLAN.rev1 的 plan_digest）+ 多跳逐跳差异反例（R4 P1-1, P1-2）
        ms_root = self.tmp / "c03_ms"
        ms_root.mkdir()
        ms_prd_pin = self._register_prd(ms_root, 1, reqs1, acs1)
        ms_arch_pin = self._register_arch(ms_root, 1, ms_prd_pin, ["REQ-01", "REQ-02"])
        raw_ms1 = self._write_doc(ms_root, "docs/MILESTONES.draft.md", self._milestones_md(ms_prd_pin, ms_arch_pin, ["REQ-01"]))
        in_ms1 = review_checks.document_receipt_inputs(ms_root, "milestones", "docs/MILESTONES.draft.md", raw_ms1)
        self.assertTrue(in_ms1["ok"], in_ms1["findings"])
        self.assertEqual(in_ms1["artifact"]["id"], "MILESTONES")
        ms1_rub = {"milestone": {"patterns": {p.id: {"hit": False, "evidence": ["REQ-01"]} for p in review_rubric.MILESTONE_PATTERNS}}}
        adp_ms1, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": ms1_rub, "findings": []})
        ms1_res = doc_review.run_document_review(in_ms1, raw_ms1, groups, self._probe_for(groups, 0), execute=adp_ms1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T11:00:00+08:00")
        self.assertTrue(ms1_res.ok, ms1_res.findings)
        ms1_plan = milestones.plan_document(in_ms1["block"])
        self._write_doc(ms_root, "docs/plan.milestones.json", json.dumps(ms1_plan, ensure_ascii=False, indent=2) + "\n")
        Ledger(ms_root).append("milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1, "plan_digest": canonical.sha256_hex(canonical.canonical_bytes(ms1_plan))}, at="2026-12-01T11:05:00+08:00")
        # rev2 保留 M1(REQ-01) 不变，新增 M2(REQ-02)：真实已确认 rev1 前报（id=MILESTONES）允许继承 REQ-01
        ms2_body = self._milestones_md(ms_prd_pin, ms_arch_pin, ["REQ-01"]).replace('"M1",\n      "title": "base",\n      "after": [],\n      "from_state": "init",\n      "to_state": "done",\n      "req_refs": [\n        "REQ-01"\n      ]\n    }', '"M1",\n      "title": "base",\n      "after": [],\n      "from_state": "init",\n      "to_state": "done",\n      "req_refs": [\n        "REQ-01"\n      ]\n    },\n    {\n      "id": "M2",\n      "title": "more",\n      "after": ["M1"],\n      "from_state": "done",\n      "to_state": "done2",\n      "req_refs": [\n        "REQ-02"\n      ]\n    }')
        raw_ms2_ok = self._write_doc(ms_root, "docs/MILESTONES.draft.md", ms2_body)
        in_ms2_ok = review_checks.document_receipt_inputs(ms_root, "milestones", "docs/MILESTONES.draft.md", raw_ms2_ok, prior_report=ms1_res.report, prior_artifact_raw=raw_ms1, prior_file_reader=ms1_res.files.__getitem__)
        self.assertTrue(in_ms2_ok["ok"], in_ms2_ok["findings"])
        self.assertEqual(in_ms2_ok["axes"]["mode"], "delta")
        self.assertIn(("req_refs", "REQ-01"), in_ms2_ok["inherited"])
        self.assertNotIn(("req_refs", "REQ-02"), in_ms2_ok["inherited"])
        # 仅 plan_digest 不匹配（账本确认了不同计划内容）→ 同份真实 MILESTONES 前报被拒 E_REVIEW_RECORD_STALE
        ms_bad_root = self.tmp / "c03_ms_bad"
        ms_bad_root.mkdir()
        self._register_prd(ms_bad_root, 1, reqs1, acs1)
        self._register_arch(ms_bad_root, 1, ms_prd_pin, ["REQ-01", "REQ-02"])
        self._write_doc(ms_bad_root, "docs/plan.milestones.json", json.dumps(ms1_plan, ensure_ascii=False, indent=2) + "\n")
        Ledger(ms_bad_root).append("milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1}, {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1, "plan_digest": "0" * 64}, at="2026-12-01T11:05:00+08:00")
        raw_ms2_bad = self._write_doc(ms_bad_root, "docs/MILESTONES.draft.md", ms2_body)
        in_ms2_bad = review_checks.document_receipt_inputs(ms_bad_root, "milestones", "docs/MILESTONES.draft.md", raw_ms2_bad, prior_report=ms1_res.report, prior_artifact_raw=raw_ms1, prior_file_reader=ms1_res.files.__getitem__)
        self.assertFalse(in_ms2_bad["ok"])
        self.assertEqual(in_ms2_bad["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(in_ms2_bad["inherited"], {})

        # 5b) 三代继承中间跳篡改反例（R4 P1-2）：rev1 项为 A(clear)，rev2 改为 B 却伪称继承 rev1，rev3 保持 B → 即使 rev1 全真也拒 E_REVIEW_RECORD_STALE
        hop_root = self.tmp / "c03_hop"
        hop_root.mkdir()
        h_prd1 = self._register_prd(hop_root, 1, reqs1, acs1)
        h_arch1 = self._register_arch(hop_root, 1, h_prd1, ["REQ-01", "REQ-02"])
        h_raw1 = self._write_doc(hop_root, "prd/PRD-0001.md", self._prd_md(1, reqs1, acs1))
        h_in1 = review_checks.document_receipt_inputs(hop_root, "prd", "prd/PRD-0001.md", h_raw1)
        adp_h1, _, _ = self._doc_adapter(full_prd_ans)
        h_res1 = doc_review.run_document_review(h_in1, h_raw1, groups, self._probe_for(groups, 0), execute=adp_h1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:00:00+08:00")
        self.assertTrue(h_res1.ok, h_res1.findings)
        reqs_b = [{**reqs1[0], "statement": "中间跳被改成 B"}, reqs1[1]]
        h_raw2 = self._write_doc(hop_root, "prd/PRD-0001.md", self._prd_md(2, reqs_b, acs1))
        h_in2_real = review_checks.document_receipt_inputs(hop_root, "prd", "prd/PRD-0001.md", h_raw2, prior_report=h_res1.report, prior_artifact_raw=h_raw1, prior_file_reader=h_res1.files.__getitem__)
        # 构造一个伪造把 REQ-01(B) 标成继承自 rev1(A) 的 rev2 报告并注册 rev2
        h1_rec_sha = h_res1.report["input"]["doc_receipt"]["sha256"]
        h1_sh_sha = h_res1.receipt["evidence_shards"][0]["sha256"]
        fake_inh_req1 = {"field": "req_refs", "key": "REQ-01", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_mid_hop", "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(h_res1.report)), "receipt_sha256": h1_rec_sha, "shard_sha256": h1_sh_sha, "artifact_rev": 1, "artifact_sha256": h_in1["artifact"]["sha256"], "item_digest": h_in1["item_digests"][("req_refs", "REQ-01")]}}
        h_in2_forged = {**h_in2_real, "inherited": {**h_in2_real["inherited"], ("req_refs", "REQ-01"): fake_inh_req1}}
        adp_h2, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": delta_rubric, "findings": []})
        h_res2 = doc_review.run_document_review(h_in2_forged, h_raw2, groups, self._probe_for(groups, 0), execute=adp_h2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:20:00+08:00")
        self.assertTrue(h_res2.ok, h_res2.findings)
        h_prd2_pin = self._register_prd(hop_root, 2, reqs_b, acs1)
        h_raw3 = self._write_doc(hop_root, "prd/PRD-0001.md", self._prd_md(3, reqs_b, acs1))
        h_in3 = review_checks.document_receipt_inputs(hop_root, "prd", "prd/PRD-0001.md", h_raw3, prior_report=h_res2.report, prior_artifact_raw=h_raw2, prior_file_reader=h_res2.files.__getitem__, prior_chain={1: {"report": h_res1.report, "raw": h_raw1, "file_reader": h_res1.files.__getitem__}})
        self.assertFalse(h_in3["ok"])
        self.assertEqual(h_in3["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(h_in3["inherited"], {})

        # 5c) 图纸三代中间跳上游切片改变反例（R4 P1-2）：rev1 钉 PRD rev1，rev2 钉改过 REQ-01 的 PRD rev2 却伪称继承 T01 → rev3 拒 E_REVIEW_RECORD_STALE
        t_h1 = {**t1, "task_id": "T01", "traces": {"prd": {k: h_prd1[k] for k in ("id", "rev", "hash")}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}
        hd_raw1 = self._write_doc(hop_root, "drawings/DRW-0001.md", self._drawing_md(1, h_prd1, h_arch1, [t_h1]))
        hd_in1 = review_checks.document_receipt_inputs(hop_root, "drawing", "drawings/DRW-0001.md", hd_raw1)
        adp_hd1, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._drawing_rubric_payload(["AC-01"], ["T01"]), "findings": []})
        hd_res1 = doc_review.run_document_review(hd_in1, hd_raw1, groups, self._probe_for(groups, 0), execute=adp_hd1.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:30:00+08:00")
        self.assertTrue(hd_res1.ok, hd_res1.findings)
        self._register_drawing(hop_root, 1, hd_raw1)
        t_h1_v2 = {**t_h1, "traces": {"prd": {k: h_prd2_pin[k] for k in ("id", "rev", "hash")}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}
        hd_raw2 = self._write_doc(hop_root, "drawings/DRW-0001.md", self._drawing_md(2, h_prd2_pin, h_arch1, [t_h1_v2]))
        hd_in2_real = review_checks.document_receipt_inputs(hop_root, "drawing", "drawings/DRW-0001.md", hd_raw2, prior_report=hd_res1.report, prior_artifact_raw=hd_raw1, prior_file_reader=hd_res1.files.__getitem__)
        self.assertFalse(hd_in2_real["prior_check"]["pins_equivalent"])
        hd1_sh_sha = hd_res1.receipt["evidence_shards"][0]["sha256"]
        fake_inh_t1 = {"field": "tasks", "key": "T01", "status": "covered", "source": "inherited", "verdict": "clear", "reason": "forged_pin_hop", "inherited_from": {"report_sha256": canonical.sha256_hex(canonical.canonical_bytes(hd_res1.report)), "receipt_sha256": hd_res1.report["input"]["doc_receipt"]["sha256"], "shard_sha256": hd1_sh_sha, "artifact_rev": 1, "artifact_sha256": hd_in1["artifact"]["sha256"], "item_digest": hd_in1["item_digests"][("tasks", "T01")]}}
        hd_in2_forged = {**hd_in2_real, "inherited": {("tasks", "T01"): fake_inh_t1}}
        adp_hd2, _, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._drawing_rubric_payload(["AC-01"], ["T01"]), "findings": []})
        hd_res2 = doc_review.run_document_review(hd_in2_forged, hd_raw2, groups, self._probe_for(groups, 0), execute=adp_hd2.execute, request=channel_adapter.ExecRequest, author_channel=author, at="2026-12-01T10:40:00+08:00")
        self.assertTrue(hd_res2.ok, hd_res2.findings)
        self._register_drawing(hop_root, 2, hd_raw2)
        hd_raw3 = self._write_doc(hop_root, "drawings/DRW-0001.md", self._drawing_md(3, h_prd2_pin, h_arch1, [t_h1_v2]))
        hd_in3 = review_checks.document_receipt_inputs(hop_root, "drawing", "drawings/DRW-0001.md", hd_raw3, prior_report=hd_res2.report, prior_artifact_raw=hd_raw2, prior_file_reader=hd_res2.files.__getitem__, prior_chain={1: {"report": hd_res1.report, "raw": hd_raw1, "file_reader": hd_res1.files.__getitem__}})
        self.assertFalse(hd_in3["ok"])
        self.assertEqual(hd_in3["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(hd_in3["inherited"], {})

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

        inputs = review_checks.document_receipt_inputs(root, "prd", "prd/PRD-0001.md", raw_big)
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
        self.assertGreater(len(res1.receipt["content_shards"]), 4)
        self.assertGreater(len(res1.receipt["evidence_shards"]), 2)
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

        rebuilt = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=raw_big)
        self.assertTrue(rebuilt["ok"], rebuilt["findings"])
        self.assertEqual(rebuilt["coverage"], inputs["scope"])

        # 缺一片证据 → 失败 E_REVIEW_RECORD_STALE
        missing_files = dict(res1.files)
        missing_files.pop(res1.receipt["evidence_shards"][1]["path"])
        miss_check = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=missing_files.__getitem__, raw=raw_big)
        self.assertFalse(miss_check["ok"])
        self.assertEqual(miss_check["code"], "E_REVIEW_RECORD_STALE")

        # 删一份原始答卷文件 → 失败 E_REVIEW_RECORD_STALE（P1-2）
        no_ans_files = dict(res1.files)
        no_ans_files.pop(res1.receipt["answer_files"][1]["path"])
        no_ans_check = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=no_ans_files.__getitem__, raw=raw_big)
        self.assertFalse(no_ans_check["ok"])
        self.assertEqual(no_ans_check["code"], "E_REVIEW_RECORD_STALE")

        # 改分片哈希（篡改 1 字节）→ 失败 E_REVIEW_RECORD_STALE
        bad_hash_files = dict(res1.files)
        p0 = res1.receipt["evidence_shards"][0]["path"]
        bad_hash_files[p0] = bad_hash_files[p0][:-1] + b" \n"
        hash_check = review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=bad_hash_files.__getitem__, raw=raw_big)
        self.assertFalse(hash_check["ok"])
        self.assertEqual(hash_check["code"], "E_REVIEW_RECORD_STALE")

        def _rebind_receipt(mod_rec: dict, extra_files: dict[str, bytes] | None = None) -> tuple[dict, dict[str, bytes]]:
            rb = canonical.canonical_bytes(mod_rec) + b"\n"
            rpath = res1.report["input"]["doc_receipt"]["path"]
            rep = json.loads(json.dumps(res1.report))
            rep["input"]["doc_receipt"].update({"sha256": canonical.sha256_hex(rb), "bytes_len": len(rb)})
            return rep, {**res1.files, **(extra_files or {}), rpath: rb}

        # 截断正文分片 / 篡改正文分片 SHA / 缺少中间分片执行 / 空正文清单 → 均拒 E_REVIEW_RECORD_STALE（P1-2）
        trunc_rec = json.loads(json.dumps(res1.receipt))
        trunc_rec["content_shards"] = trunc_rec["content_shards"][:-1]
        for idx, cs in enumerate(trunc_rec["content_shards"], 1):
            cs["index"], cs["total"] = idx, len(trunc_rec["content_shards"])
        rep_t, files_t = _rebind_receipt(trunc_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_t, inputs["artifact"], inputs["scope"], file_reader=files_t.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        bad_cs_rec = json.loads(json.dumps(res1.receipt))
        bad_cs_rec["content_shards"][0]["sha256"] = "0" * 64
        rep_cs, files_cs = _rebind_receipt(bad_cs_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_cs, inputs["artifact"], inputs["scope"], file_reader=files_cs.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        miss_mid_rec = json.loads(json.dumps(res1.receipt))
        miss_mid_rec["exits"] = [ex for ex in miss_mid_rec["exits"] if ex.get("shard_index") != 2]
        rep_mid, files_mid = _rebind_receipt(miss_mid_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_mid, inputs["artifact"], inputs["scope"], file_reader=files_mid.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        empty_cs_rec = json.loads(json.dumps(res1.receipt))
        empty_cs_rec["content_shards"] = []
        rep_ecs, files_ecs = _rebind_receipt(empty_cs_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_ecs, inputs["artifact"], inputs["scope"], file_reader=files_ecs.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        # 证据分片夹带 scope 外额外项 → 拒 E_REVIEW_RECORD_STALE（P1-2）
        s0_obj = json.loads(res1.files[p0].decode("utf-8"))
        s0_obj["items"].append({"field": "ac_refs", "key": "AC-999", "status": "missing", "source": "current", "reason": "injected"})
        s0_raw = canonical.canonical_bytes(s0_obj) + b"\n"
        extra_rec = json.loads(json.dumps(res1.receipt))
        extra_rec["evidence_shards"][0].update({"sha256": canonical.sha256_hex(s0_raw), "bytes_len": len(s0_raw)})
        rep_ex, files_ex = _rebind_receipt(extra_rec, {p0: s0_raw})
        rep_ex["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in extra_rec["evidence_shards"]]))
        self.assertEqual(review_checks.verify_document_receipt(rep_ex, inputs["artifact"], inputs["scope"], file_reader=files_ex.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        # 篡改分片项 reason / quote / 未知 source / artifact_rev=0 → 均拒 E_REVIEW_RECORD_STALE（R2 P1-1/P1-3）
        def _mut_shard0(mutator) -> str:
            obj = json.loads(res1.files[p0].decode("utf-8"))
            mutator(obj["items"][0])
            raw_m = canonical.canonical_bytes(obj) + b"\n"
            rec_m = json.loads(json.dumps(res1.receipt))
            rec_m["evidence_shards"][0].update({"sha256": canonical.sha256_hex(raw_m), "bytes_len": len(raw_m)})
            rep_m, files_m = _rebind_receipt(rec_m, {p0: raw_m})
            rep_m["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in rec_m["evidence_shards"]]))
            return review_checks.verify_document_receipt(rep_m, inputs["artifact"], inputs["scope"], file_reader=files_m.__getitem__, raw=raw_big)["code"]

        self.assertEqual(_mut_shard0(lambda it: it.update({"reason": "tampered reason"})), "E_REVIEW_RECORD_STALE")
        self.assertEqual(_mut_shard0(lambda it: it["evidence"].update({"quote": "tampered"})), "E_REVIEW_RECORD_STALE")
        self.assertEqual(_mut_shard0(lambda it: it.update({"source": "unknown_magic"})), "E_REVIEW_RECORD_STALE")
        self.assertEqual(_mut_shard0(lambda it: it.update({"source": "inherited", "inherited_from": {k: "a" * 64 for k in doc_review.INHERIT_SHAS} | {"artifact_rev": 0}})), "E_REVIEW_RECORD_STALE")

        # 矛盾退出 / 重复成功尝试 / 越界 shard_index / 非列表 content_shards 不抛异常均拒 E_REVIEW_RECORD_STALE（R2 P1-2/P2-1）
        contra_rec = json.loads(json.dumps(res1.receipt))
        contra_rec["exits"][0]["terminal"] = "exec_failed"
        rep_ct, files_ct = _rebind_receipt(contra_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_ct, inputs["artifact"], inputs["scope"], file_reader=files_ct.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        dup_win_rec = json.loads(json.dumps(res1.receipt))
        dup_win_rec["exits"].append(dict(dup_win_rec["exits"][0]))
        rep_dw, files_dw = _rebind_receipt(dup_win_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_dw, inputs["artifact"], inputs["scope"], file_reader=files_dw.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        oor_rec = json.loads(json.dumps(res1.receipt))
        oor_rec["exits"].append({**oor_rec["exits"][0], "shard_index": 99, "ok": False, "terminal": "exec_failed"})
        rep_oor, files_oor = _rebind_receipt(oor_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_oor, inputs["artifact"], inputs["scope"], file_reader=files_oor.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        int_cs_rec = json.loads(json.dumps(res1.receipt))
        int_cs_rec["content_shards"] = 5
        rep_ics, files_ics = _rebind_receipt(int_cs_rec)
        self.assertEqual(review_checks.verify_document_receipt(rep_ics, inputs["artifact"], inputs["scope"], file_reader=files_ics.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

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
        rep_ea["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in extra_ans_rec["evidence_shards"]]))
        self.assertEqual(review_checks.verify_document_receipt(rep_ea, inputs["artifact"], inputs["scope"], file_reader=files_ea.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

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
            self.assertEqual(review_checks.verify_document_receipt(mrep, inputs["artifact"], inputs["scope"], file_reader=mfiles.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        # 带 expected_facts 时重算每片 prompt_sha256：真收据通过；即使同改 receipt+exec+reviewers 的 prompt_sha256 仍被重算拒绝（R4 P1-4）
        self.assertTrue(review_checks.verify_document_receipt(res1.report, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=raw_big, expected_facts=inputs["machine_facts"])["ok"])
        ps_rec = json.loads(json.dumps(res1.receipt))
        ps_rec["exits"][0]["prompt_sha256"] = "d" * 64
        ps_rec["independence"]["reviewers"][0]["prompt_sha256"] = "d" * 64
        ps_exec = {"schema": doc_review.EXEC_SCHEMA, "artifact": ps_rec["artifact"], "exits": ps_rec["exits"], "reviewers": ps_rec["independence"]["reviewers"]}
        ps_exec_raw = canonical.canonical_bytes(ps_exec) + b"\n"
        ps_epath = res1.report["input"]["doc_receipt"]["exec_path"]
        ps_rep, ps_files = _rebind_receipt(ps_rec, {ps_epath: ps_exec_raw})
        ps_rep["input"]["doc_receipt"].update({"exec_sha256": canonical.sha256_hex(ps_exec_raw), "exec_bytes_len": len(ps_exec_raw)})
        self.assertEqual(review_checks.verify_document_receipt(ps_rep, inputs["artifact"], inputs["scope"], file_reader=ps_files.__getitem__, raw=raw_big, expected_facts=inputs["machine_facts"])["code"], "E_REVIEW_RECORD_STALE")

        # 不可哈希结构（channel=[]、read_only={}、start_byte=0.0）与坏结构（artifact=[1]、coverage.req_refs=5）均返回带路径的 E_REVIEW_RECORD_STALE 无未捕异常（R3/R4 P2-1）
        for bad_mut in (
            lambda r: r["exits"][0].update({"channel": []}),
            lambda r: r["exits"][0].update({"read_only": {}}),
            lambda r: r["content_shards"][0].update({"start_byte": 0.0}),
        ):
            brec = json.loads(json.dumps(res1.receipt))
            bad_mut(brec)
            brep, bfiles = _rebind_receipt(brec)
            bres = review_checks.verify_document_receipt(brep, inputs["artifact"], inputs["scope"], file_reader=bfiles.__getitem__, raw=raw_big)
            self.assertEqual(bres["code"], "E_REVIEW_RECORD_STALE")
            self.assertTrue(all(f.get("path") for f in bres["findings"]))
        bad_art_obj = json.loads(res1.files[p0].decode("utf-8"))
        bad_art_obj["artifact"] = [1]
        bad_art_raw = canonical.canonical_bytes(bad_art_obj) + b"\n"
        bad_art_rec = json.loads(json.dumps(res1.receipt))
        bad_art_rec["evidence_shards"][0].update({"sha256": canonical.sha256_hex(bad_art_raw), "bytes_len": len(bad_art_raw)})
        rep_ba, files_ba = _rebind_receipt(bad_art_rec, {p0: bad_art_raw})
        rep_ba["input"]["doc_receipt"]["shards_sha256"] = canonical.sha256_hex(canonical.canonical_bytes([s["sha256"] for s in bad_art_rec["evidence_shards"]]))
        self.assertEqual(review_checks.verify_document_receipt(rep_ba, inputs["artifact"], inputs["scope"], file_reader=files_ba.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        bad_cov_rep = json.loads(json.dumps(res1.report))
        bad_cov_rep["coverage"]["req_refs"] = 5
        self.assertEqual(review_checks.verify_document_receipt(bad_cov_rep, inputs["artifact"], inputs["scope"], file_reader=res1.files.__getitem__, raw=raw_big)["code"], "E_REVIEW_RECORD_STALE")

        # 全局键列表超过预算、但分桶后每片均可放下时应正常分片完成（R3 P2-2）
        adp_tight, tight_prompts, _ = self._doc_adapter(shard_ans)
        # 100 个键 JSON 约 1000+ 字节，配小预算 2400 字节仍能按局部键正常分片执行并通过
        tight_res = doc_review.run_document_review(inputs, raw_big, groups, self._probe_for(groups, 0), execute=adp_tight.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=2400, max_shard_bytes=4096)
        self.assertTrue(tight_res.ok, tight_res.findings)
        self.assertGreater(len(tight_res.receipt["content_shards"]), 10)
        for pt in tight_prompts:
            self.assertLessEqual(len(pt.encode("utf-8")), 2400)
        self.assertTrue(review_checks.verify_document_receipt(tight_res.report, inputs["artifact"], inputs["scope"], file_reader=tight_res.files.__getitem__, raw=raw_big)["ok"])
        # 最小题头余量 < 64 字节（但 > 16 字节）时仍能按真实封装上限拆分并完成（R4 P2-2）
        tiny_root = self.tmp / "c04_tiny"
        tiny_root.mkdir()
        t_reqs = [{"req_id": "REQ-01", "statement": "短", "origin": "user", "source_refs": ["codist/t#01"], "acceptance": ["AC-01"]}]
        t_acs = [{"ac_id": "AC-01", "criterion": "短", "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}}]
        raw_tiny = self._write_doc(tiny_root, "prd/PRD-0001.md", self._prd_md(1, t_reqs, t_acs))
        tiny_in = review_checks.document_receipt_inputs(tiny_root, "prd", "prd/PRD-0001.md", raw_tiny)
        min_sh = {"index": 1, "total": 1, "start_line": 1, "end_line": 1}
        min_hdr = len(doc_review.build_doc_prompt(tiny_in["artifact"], "baseline", tiny_in["axes"]["stage"], min_sh, (), [], tiny_in["machine_facts"], [tiny_in["artifact"]["path"]], header_only=True).encode("utf-8"))
        # 故意设 max_prompt_bytes 让 (max_prompt_bytes - 256) - min_hdr == 56 (< 64)
        tight_cap = min_hdr + doc_review.TRANSPORT_WRAPPER_RESERVE + 56
        adp_sub64, sub64_prompts, _ = self._doc_adapter(lambda pt: {"snapshot_sha256": self._parse_prompt_meta(pt)[1], "items": [{"key": k, "verdict": "clear", "reason": "ok", "evidence": {"material": self._parse_prompt_meta(pt)[0], "line": self._find_line(self._parse_prompt_meta(pt)[3], k)[0], "quote": self._find_line(self._parse_prompt_meta(pt)[3], k)[1]}} for k in self._parse_prompt_meta(pt)[2]], "rubric": self._prd_baseline_rubric("REQ-01") if "shard=1/" in pt else {}, "findings": []})
        sub64_res = doc_review.run_document_review(tiny_in, raw_tiny, groups, self._probe_for(groups, 0), execute=adp_sub64.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=tight_cap, max_shard_bytes=4096)
        self.assertTrue(sub64_res.ok, sub64_res.findings)
        for pt in sub64_prompts:
            self.assertLessEqual(len(pt.encode("utf-8")), tight_cap)

        # 单独 CR（\r）换行的跨片文档在生产与重放端行号完全一致（R3 P2-4）
        cr_root = self.tmp / "c04_cr"
        cr_root.mkdir()
        cr_reqs = [{"req_id": f"REQ-{i:02d}", "statement": f"CR 需求 {i:02d} " + ("细节" * 40), "origin": "user", "source_refs": [f"codist/cr#{i:02d}"], "acceptance": [f"AC-{i:02d}"]} for i in range(1, 7)]
        cr_acs = [{"ac_id": f"AC-{i:02d}", "criterion": f"CR 验收 {i:02d} " + ("判据" * 40), "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0}} for i in range(1, 7)]
        raw_cr = self._prd_md(1, cr_reqs, cr_acs, extra_prose="CR-LINE\n" * 60).replace("\r\n", "\n").replace("\n", "\r").encode("utf-8")
        (cr_root / "prd").mkdir(parents=True, exist_ok=True)
        (cr_root / "prd" / "PRD-0001.md").write_bytes(raw_cr)
        cr_in = review_checks.document_receipt_inputs(cr_root, "prd", "prd/PRD-0001.md", raw_cr)
        self.assertTrue(cr_in["ok"], cr_in["findings"])
        def cr_ans(pt: str) -> dict:
            path, sha, keys, lines = self._parse_prompt_meta(pt)
            items = [{"key": k, "verdict": "clear", "reason": f"cr {k}", "evidence": {"material": path, "line": self._find_line(lines, k)[0], "quote": self._find_line(lines, k)[1]}} for k in keys]
            rub = self._prd_baseline_rubric("REQ-01") if "shard=1/" in pt else {}
            return {"snapshot_sha256": sha, "items": items, "rubric": rub, "findings": []}
        adp_cr, _, _ = self._doc_adapter(cr_ans)
        cr_res = doc_review.run_document_review(cr_in, raw_cr, groups, self._probe_for(groups, 0), execute=adp_cr.execute, request=channel_adapter.ExecRequest, author_channel=author, at=at, max_prompt_bytes=3600, max_shard_bytes=4096)
        self.assertTrue(cr_res.ok, cr_res.findings)
        self.assertGreater(len(cr_res.receipt["content_shards"]), 2)
        cr_replay = review_checks.verify_document_receipt(cr_res.report, cr_in["artifact"], cr_in["scope"], file_reader=cr_res.files.__getitem__, raw=raw_cr)
        self.assertTrue(cr_replay["ok"], cr_replay["findings"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
