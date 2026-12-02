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

from codist import channel_adapter, review_channel, review_lenses, review_transport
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
