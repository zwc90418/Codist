# M9-REVIEW-PATH 收据（receipt）

- 任务：`M9-REVIEW-PATH`（修缺口 D-CH7，stage=`build`，write=`src/codist/review.py,src/codist/review_channel.py,tests/test_review_run_path.py`）
- 状态：`done`

## 修改与新建文件

1. `src/codist/review.py`（总行数 `2101`，棘轮上限 `2102`）
   - `L829-L833`：`type=="code"` 时按 `review_channel.legacy_config_present(args.root)` 选择 `("reuse", "probe")` 或 `("probe",)`。
   - `L843-L844`：`channel["probe"]`/`channel["reuse"]` 摘要一致性比对增加 `"reuse" in channel` 保护。
2. `src/codist/review_channel.py`（总行数 `1401`，棘轮上限 `1415`）
   - `L1-L21`：精简模块 docstring 以维持 R1 规模棘轮不增长。
   - `L462-L471`：`_prompt_digest` 在默认提示词且 cwd 缺失时回落读取包内 `prompts/review.md`，输出仍保持相对 POSIX 路径。
   - `L509-L524`：`default_transport` 支持 `_agent_group`（`local` 直接返回 `ok=True`，其余通道经 `channel_adapter.probe(group)`）。
   - `L929-L985`：新增 `legacy_config_present(root)` 与 `_agents_probe_data(root, type_value)`；`probe()` 在 `type=="code"` 且无旧 `reviewers.json` 时从 `agents.json` 取组并复用探针/退避/失败记录主路径；`reuse()` 未改动。
3. `tests/test_review_run_path.py`（新建，`232` 行）
   - `test_a_agents_only_code_review_runs_and_binds_bundle`
   - `test_b_legacy_reviewers_json_still_runs_reuse_and_probe`
   - `test_c_agents_group_probe_mismatch_still_rejected`

## 验收日志与 SHA-256（来自 `dispatch/M9/REVIEW-PATH/gates.log`）

```text
M9-REVIEW-PATH | 2026-11-25T13:01:43+08:00 | py -X utf8 -m unittest tests.test_review_run_path | exit=0 | out=run/01-unittest-review-run-path.out | sha256=06679ca6f8c5712014e35c38a8ba131b3e68a4c28fc892c56d7f44daaed737b9
M9-REVIEW-PATH | 2026-11-25T13:02:00+08:00 | py -X utf8 -m unittest tests.test_review_channel tests.test_review_report tests.test_review_lenses | exit=0 | out=run/02-unittest-review-channel-report-lenses.out | sha256=d52b247f2b99d39a38c767734e77fc614533dde33844a519c0658cb5ea66a0f6
M9-REVIEW-PATH | 2026-11-25T13:02:06+08:00 | py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy tests.test_review_gate_roots | exit=0 | out=run/03-unittest-review-record-policy-roots.out | sha256=ccf7b38a542aaa1ff96fe8acaa63766d411f0529cd969f7c94d561929665f1f9
M9-REVIEW-PATH | 2026-11-25T13:02:30+08:00 | py -X utf8 -m unittest tests.test_m6_review tests.test_code_bundle tests.test_submit_review_report | exit=0 | out=run/04-unittest-review-adjacent.out | sha256=e4b10a8f6ee91e64e0b77f31afb19445ed06937f71c0baa86acc701a94b84ca0
M9-REVIEW-PATH | 2026-11-25T13:02:32+08:00 | py -X utf8 -m codist.arch check arch/ARCH-0001.md | exit=0 | out=run/05-arch-check.out | sha256=4100474c170deac022558f6e204885cbed92b0461715a2e948ea4eae128a95eb
```

## 未触碰范围

- `docs/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**`、`reviewers.json`（未创建）、`tests/test_agents_config.py`、Git 写操作、账本事件：均未触碰。
