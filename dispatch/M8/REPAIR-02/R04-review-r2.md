node.exe : OpenAI Codex v0.169.0
所在位置 C:\Users\cui\AppData\Roaming\npm\codex.ps1:22 字符: 14
+ ...    $input | & "node$exe"  "$basedir/node_modules/@openai/codex/bin/co ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (OpenAI Codex v0.169.0:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
--------
workdir: F:\codist
model: gpt-6.2-astra
provider: custom
approval: never
sandbox: read-only
reasoning effort: high
reasoning summaries: none
session id: 01a20cce-de86-7b30-8bc5-17aa15196aa1
--------
user
# M8 收口夜独立复核（只读）

你是独立只读复核者，审的是 `F:\codist` 里 M8 收口这批落盘事实，不是代码风格。**只读**：不改文件、不写账本、不跑测试套件、不跑会写盘的 codist 命令。

## 要审的对象

1. `dispatch/RUN11/run.json`：M8 冷启动复跑记录。逐字段核：
   - `schema`/`run_id`/`at`（带时区）/`sandbox`/`agent`/`commit`（40 hex）/`tool_src_tree_sha256`/`plugin_tree_sha256`；
   - `prefix`（`from`/`ledger_events`/`last_hash`）与 `dispatch/RUN11/run/ledger-current.jsonl` 是否一致；
   - `gate_calls`/`gate_nonzero` 与 `dispatch/RUN11/run/gates.log` 逐行复算是否一致（行前缀 `RUN11 |`）；
   - `first_round.total` 是否等于 `codes` 之和，且与 `run/first-round.json`、`run/calls/01-list.out.txt` 一致；
   - `outcome=blocked` + `drawing` 计数（8 任务/42 步/17 交付物/13 AC/26 case/6 入口/24 wiring）与 `drawing` 机器块是否一致；
   - `evidence` 每条的 `sha256` 是否等于目标文件字节；是否恰好一份 `gates.log`。
2. `dispatch/RUN11/worker-report.md`、`receipt.md`、`codex-r1.md`、`codex-r2.md`：`STATUS: blocked` 是不是**如实**（图纸 rev1 
已注册、自评审 r1 判 fail 3 条图纸 P1），有没有把 P1 抹成 0、把没跑的写成跑过。
3. `docs/teaching/M8.json`：`increments` 的行范围是否落在文档内；`rerun` 的 
`run_id/wall_hits/record.path/record.sha256/baseline/previous_run/previous_hits` 是否与 `run.json` 互证（`wall_hits` 应等于 
`gate_nonzero`，`previous_hits` 应等于 RUN10B 已登记的 3）；`debt` 状态是否都在"已清零"闭集内且理由与事实一致。
4. `docs/WORKER.md` 第 182–192 行的 RUN11 复核结论：四条断言（`full` 落账即锁 rev1、代签须绑 capability_ref、干跑记录不得由被派 worker 自写、ADR 两位命名触发 
`E_ARCH_STALE` 假阳性）是否都能在 `dispatch/RUN11/` 证据或 `src/codist` 里找到依据；有没有把"推测"写成"事实"。
5. `docs/closure/M8.json` 与账本 `milestone.closed`（seq411）：`content_digest`、`evidence` 条目是否与 `closure check --milestone 
M8`（缺口 0）一致；`docs/teaching/M8.json` 的 rerun 是否真的被收口读取（`closure_gaps` 无 `/rerun` 缺口）。
6. `dispatch/M8/OPS-LOG.md` §30：数字（3632 tests / 0 failures、4 调用 2 非零、428→459、394 条夹具、6/6、seq411、`gate_nonzero` 
3→2）是否与仓库事实一致；有没有未发生的声明。

## 输出

写 `dispatch/M8/REPAIR-02/R04-review-r1.md`：先给 `P0/P1/P2/P3` 计数与一句结论，再逐条列证据（文件:行）。发现"把没发生的事写成发生"的一律 
P0。最后一句回答：**这批收口事实能否作为 M8 已收口的证据**。


warning: Codex is ignoring 2 unrecognized configuration settings. Check for typos or deprecated settings.
  user (F:\_df_agent_home\codex\config.toml): `disable_response_storage` is ignored.
  user (F:\_df_agent_home\codex\config.toml): `mcp_servers.dynamic_factor.type` is ignored.
warning: Codex is ignoring 2 unrecognized configuration settings. Check for typos or deprecated settings.
  user (F:\_df_agent_home\codex\config.toml): `disable_response_storage` is ignored.
  user (F:\_df_agent_home\codex\config.toml): `mcp_servers.dynamic_factor.type` is ignored.
warning: Model metadata for `gpt-6.2-astra` not found. Defaulting to fallback metadata; this can degrade performance 
and cause issues.
codex
我会只读核对原始流水、哈希和收口逻辑，报告正文直接返回，不写盘。
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'Get-ChildItem dispatch/RUN11 -Recurse -File 
| Select-Object -ExpandProperty FullName; Get-Content -Encoding utf8 dispatch/RUN11/run.json; Get-Content -Encoding 
utf8 docs/teaching/M8.json; Get-Content -Encoding utf8 docs/closure/M8.json' in F:\codist
 succeeded in 271ms:
F:\codist\dispatch\RUN11\agent-final.md
F:\codist\dispatch\RUN11\agent-final.md.done.json
F:\codist\dispatch\RUN11\agent-final.md.log
F:\codist\dispatch\RUN11\codex-r1.md
F:\codist\dispatch\RUN11\codex-r2.md
F:\codist\dispatch\RUN11\prompt.md
F:\codist\dispatch\RUN11\receipt.md
F:\codist\dispatch\RUN11\review-task-r1.md
F:\codist\dispatch\RUN11\review-task-r2.md
F:\codist\dispatch\RUN11\run.json
F:\codist\dispatch\RUN11\worker-report.md
F:\codist\dispatch\RUN11\run\00-freeze-run11.txt
F:\codist\dispatch\RUN11\run\first-round.json
F:\codist\dispatch\RUN11\run\gates.log
F:\codist\dispatch\RUN11\run\ledger-current.jsonl
F:\codist\dispatch\RUN11\run\REGISTRY.json
F:\codist\dispatch\RUN11\run\calls\01-list.out.txt
F:\codist\dispatch\RUN11\run\calls\02-list.out.txt
F:\codist\dispatch\RUN11\run\calls\03-full-unsigned.out.txt
F:\codist\dispatch\RUN11\run\calls\04-full-signed.out.txt
{
  "schema": "codist/run-baseline@2",
  "run_id": "RUN11",
  "at": "2026-11-24T16:49:38+08:00",
  "sandbox": "codist_run11",
  "agent": {
    "model": "gemini-4-neon-high",
    "effort": "high"
  },
  "commit": "796473dc820a73269fe2b550e1370f8a05ed5c1d",
  "tool_src_tree_sha256": "6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c",
  "plugin_tree_sha256": "9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22",
  "prefix": {
    "from": "run5-04",
    "ledger_events": 4,
    "last_hash": "214263b9dcb295f2b5cca742065df9ae99acd6d0b3a488cd837e72438bb664a8"
  },
  "gate_calls": 4,
  "gate_nonzero": 2,
  "first_round": {
    "total": 4,
    "codes": {
      "E_ARCH_STALE": 1,
      "W_ARTIFACT_UNUSED_EXEMPT": 1,
      "W_E2E_COVERS_DECLARED": 2
    }
  },
  "outcome": "blocked",
  "drawing": {
    "id": "DRW-0001",
    "revision": 1,
    "hash": "13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346",
    "tasks": 8,
    "steps": 42,
    "deliverables": 17,
    "acs": 13,
    "cases": 26,
    "entrypoints": 6,
    "wiring": 24
  },
  "evidence": [
    {
      "path": "dispatch/RUN11/run/gates.log",
      "sha256": "c4e608e0e9e42926876ae0250637dda9b001397ca37d505df87385275b0c8515"
    },
    {
      "path": "dispatch/RUN11/run/first-round.json",
      "sha256": "56d3a1b9a49e4f22d4256bff421d2d1fef3104ef1e5008588f046ba939dc97eb"
    },
    {
      "path": "dispatch/RUN11/run/REGISTRY.json",
      "sha256": "653a10cab994825b565aa032b40518d4253f5049c3740986252d0c970021d19f"
    },
    {
      "path": "dispatch/RUN11/run/ledger-current.jsonl",
      "sha256": "c27be469750a426feef18b97c62f4e4085156c92b770675198c5a85dc2e01cf1"
    },
    {
      "path": "dispatch/RUN11/run/00-freeze-run11.txt",
      "sha256": "1bd4807309b170980aadd50291d640e0ae86f7b08554065a44ea9ca484a95382"
    },
    {
      "path": "dispatch/RUN11/run/calls/01-list.out.txt",
      "sha256": "692d978b599b1ddaacaf969d51e746a6d7721dbccad7831dd8ea9671cf8c73fb"
    },
    {
      "path": "dispatch/RUN11/run/calls/02-list.out.txt",
      "sha256": "0227f62831a12258c21533a7445d1abdf823ca278319bc365d3f34517eacb19b"
    },
    {
      "path": "dispatch/RUN11/run/calls/03-full-unsigned.out.txt",
      "sha256": "55780e21d6f0d8c8607f597b7ce85d6fda47222f709b37c2027a50714fe3d54a"
    },
    {
      "path": "dispatch/RUN11/run/calls/04-full-signed.out.txt",
      "sha256": "0227f62831a12258c21533a7445d1abdf823ca278319bc365d3f34517eacb19b"
    },
    {
      "path": "dispatch/RUN11/worker-report.md",
      "sha256": "81d515833d3467558ed9b952cbe3d6b756d8bbc0c2a6336192e4055909d27661"
    },
    {
      "path": "dispatch/RUN11/receipt.md",
      "sha256": "3c0bc5d04c02865913228061fb158a4607bd057a0a1104dd2fd1a179f813819c"
    },
    {
      "path": "dispatch/RUN11/review-task-r1.md",
      "sha256": "9623ddc99ea3005889500ac3b54067ecaf401c5c13e7edba01e5c250d12b7296"
    },
    {
      "path": "dispatch/RUN11/review-task-r2.md",
      "sha256": "72eb4a475f70119af71c23a0ba2db8903f132d963a7f0aa693eeb9a8c1892c45"
    },
    {
      "path": "dispatch/RUN11/codex-r1.md",
      "sha256": "78e82778f42698c1e8ce7a2c9e883856f2794d2667e0fab66af69ebbe3d8340a"
    },
    {
      "path": "dispatch/RUN11/codex-r2.md",
      "sha256": "23a27286b536dff5ca562faa89f3c2e434d887817b4e4b6965c6aade25b153e8"
    },
    {
      "path": "dispatch/RUN11/prompt.md",
      "sha256": "3d5811569b92093a3daa6af6985c5e31d3e48a142f08ea382c26a6c65e46359d"
    }
  ]
}
{
  "schema": "codist/teaching@1",
  "milestone": "M8",
  "increments": [
    {
      "doc": "docs/WORKER.md",
      "lines": "160-179",
      "changed_lines": "160-179",
      "note": "M8 �����ھ���codist.next preflight �����������ͷ����ʽ @2 JSON �����뷢����������������ս�� 60 �пھ��� doctor 
--worker-cards��drawing check --stage list ֻ�� vs --stage full ��ע�ᡢ���ܼ�¼�Ļ�������������������"
    },
    {
      "doc": "docs/DRAWING-CODES.md",
      "lines": "340",
      "changed_lines": "340",
      "note": "M8 ��������Լ��E_AMEND_DROPS_ACCEPTED��������ʧ����ʽȷ�ϣ�REPAIR-01/F02��"
    },
    {
      "doc": "worker/code.md",
      "lines": "1-19",
      "changed_lines": "1-19",
      "note": "M8 ������������ս��֮һ���׶ΰ�ȫ�� + ��ֹд������ + �����ͱ�׼�Ĳ������� + ��5 ��ʵ֤��"
    },
    {
      "doc": "docs/WORKER.md",
      "lines": "182-192",
      "changed_lines": "182-192",
      "note": "RUN11 ���������ܸ��˽��ۣ�������������� full ���ˣ�rev1 ����ֻ���� revision������ǩ��� capability_ref 
��ֻǩ��Ȩ��Χ�����ܼ�¼�����ɱ��� worker ��д��M9-DRYRUN-SELFWRITE����ADR ��λ�������� E_ARCH_STALE �����ԣ�M9-ARCH-STALE-ADR��"
    }
  ],
  "rerun": {
    "run_id": "RUN11",
    "wall_hits": 2,
    "record": {
      "path": "dispatch/RUN11/run.json",
      "sha256": "96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a"
    },
    "baseline": false,
    "previous_run": "RUN10B",
    "previous_hits": 3
  },
  "debt": [
    {
      "id": "M8-NO-COLDSTART",
      "owner": "operator",
      "due": "2026-12-31",
      "status": "closed",
      "reason": "M8 �տ�ʱ����ʵ������������ RUN11��dispatch/RUN11/run.json��agy gemini-4-neon-high/high��ɳ�� 
codist_run11��բ�� 4 ���� / 2 ���㣬ͼֽ DRW-0001 rev1 ��ע�ᡢ������ 3 ��ͼֽ P1 ��ʵ�� blocked����������Ҫ���������������Ļ��⡣"
    }
  ],
  "zero_hits": false
}
{
  "ac_deferred": [],
  "at": "2026-11-24T08:57:13.760Z",
  "by": "codist.closure",
  "content_digest": "b3ee72246204c31f0e2e484b975c819781a91a9bf7861f70ad9fe60cfd4a6b96",
  "deferred": [],
  "evidence": [
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_configured_review_limit_blocks_next_run_before_channel",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_rejects_zero_and_negative_review_limits",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-05",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_config_cli_resolves_current_to_project_root_from_other_cwd",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-06",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_legacy_layout_readonly_unchanged_after_write",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-07",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_no_callback_does_not_block",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
      "code_undeclared": true,
      "content_sha256": "afb40bff4c39e60564ea56b20ca522c8814c9381109f639e8f6fed6a949a3aec",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ff620158d26432b8f22c861d62142e2946c6b99c36584f6ecdb5fe673a2739a",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T05"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
      "code_undeclared": true,
      "content_sha256": "afb40bff4c39e60564ea56b20ca522c8814c9381109f639e8f6fed6a949a3aec",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ff620158d26432b8f22c861d62142e2946c6b99c36584f6ecdb5fe673a2739a",
      "scope": "task",
      "task": "T05"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers",
      "code_undeclared": true,
      "content_sha256": "f98fff286ad20abd75e27248b54fa1fb76a374d0163990374bdb12adc942ac41",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "445f66d3021f7a871d346d12a75543268d1c776e03441a50e8d71af6ba073e60",
      "scope": "task",
      "task": "T05"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_dispatch_inlines_l1_and_only_active_l2",
      "code_undeclared": true,
      "content_sha256": "794481a4b0a6c8959f77e2e69b2fd889f68a0a52f323a953adc4d332c49a0052",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "09790e099aa93c580f6d40194d510858928e023578971c7b582bacf5dafb1b49",
      "scope": "task",
      "task": "T05"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T06"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T06"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T06"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T07"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T07"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_code_context_excludes_unrelated_tasks",
      "code_undeclared": true,
      "content_sha256": "94fa412d48ef75d50326400b69f9025a2d964fb9d940429419644309ec6cbf6b",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "0c9b2c37f0bbb2a81ce86591c670e7dfa08ba26ac250cef6fe400605ad6b84aa",
      "scope": "task",
      "task": "T07"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_code_slice_includes_linked_requirements_and_module_constraints",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T07"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_legitimate_workspace_edits_without_allowlist",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-05",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T07"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_denylist_breach_is_detected_and_audited",
      "code_undeclared": true,
      "content_sha256": "b2bf4706e11efe6836ee51cfe5e5ef65ce1578999c9b3821dfeb2efc605d96e4",
      "drawing": "DRW-0023",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-06",
      "kind": "command",
      "output_sha256": "deea3905fd45967e060de5aff5877b6e2dbb73c9e967106af9691db3717391ac",
      "scope": "task",
      "task": "T07"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_reproducible_bundle_and_locator",
      "code_undeclared": true,
      "content_sha256": "60d084b41ce94100fb030d6f88eaea7e5425cde3752361d2a2b6b2870ba84b2a",
      "drawing": "DRW-0024",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "0368ec9e3898f600001a6de6c11f6a44de5daa229b18503183060fde7fdbf5a3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_reproducible_bundle_and_locator",
      "code_undeclared": true,
      "content_sha256": "60d084b41ce94100fb030d6f88eaea7e5425cde3752361d2a2b6b2870ba84b2a",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "0368ec9e3898f600001a6de6c11f6a44de5daa229b18503183060fde7fdbf5a3",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_changed_reviewed_byte_is_stale",
      "code_undeclared": true,
      "content_sha256": "234b174ca0b374721645a73cc799f99a0b86d0aaa5f55e288a5aeda169d0d44b",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "c7236f91273db111e3542bf031d349b104e835db384d7853a7e2a14df1d028a2",
      "scope": "task",
      "task": "T01"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertions",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertions",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_baseline_rejects_each_missing_lens",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_prescreen_failure_exits_without_channel_call",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_delta_rejects_new_p1_on_unchanged_lines",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-05",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_nonempty_undeclared_requires_finding",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-06",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_arch_requires_confirmed_rules",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-07",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T02"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_arch_rejects_unsupported_escalation",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_code_review_not_required_five_guards",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_overlapping_libraries_and_p1_triggers",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-05",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_unprotected_concurrent_write_is_p0_or_p1",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-06",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T03"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_derived_view_regenerates_identically",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m codist.review check reviews/RV-0007 --blast",
      "code_undeclared": true,
      "content_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-04",
      "kind": "command",
      "output_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_report.ReviewReport.test_block_codes_code_only_allowlist_and_history_compat",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-05",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-06",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_cli_blast_rejects_unreported",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-07",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "task",
      "task": "T04"
    },
    {
      "actual": 0,
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema",
      "code_undeclared": true,
      "content_sha256": "de243f914e66172711886791e61b2e9d478a25576f772b4f13b1f5dacd81af13",
      "drawing": "DRW-0024",
      "expect": 1,
      "expect_code": null,
      "expect_exit": 1,
      "id": "C-01",
      "kind": "command",
      "output_sha256": "4a5998ea8ae16d2b7ccd65b955fc77884ba31301388cdc8612b18854438f3b7e",
      "pair_id": "C-02",
      "red_control_flipped": true,
      "scope": "task",
      "task": "T05"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema",
      "code_undeclared": true,
      "content_sha256": "de243f914e66172711886791e61b2e9d478a25576f772b4f13b1f5dacd81af13",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-02",
      "kind": "command",
      "output_sha256": "4a5998ea8ae16d2b7ccd65b955fc77884ba31301388cdc8612b18854438f3b7e",
      "scope": "task",
      "task": "T05"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve",
      "code_undeclared": true,
      "content_sha256": "bde9582a21497414509752c1273b9f606d83692092e2ec5df9a3ec99173f90de",
      "drawing": "DRW-0024",
      "expect_code": null,
      "expect_exit": 0,
      "id": "C-03",
      "kind": "command",
      "output_sha256": "e5223d90bfca1c0e703389a16298b2cae6a63af6870c18b3e3c679656228a8cd",
      "scope": "task",
      "task": "T05"
    },
    {
      "ac": "AC-18",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertions",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-18/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-18",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_baseline_rejects_each_missing_lens",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-18/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-18",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_prescreen_failure_exits_without_channel_call",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-18/c3",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-18",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_delta_rejects_new_p1_on_unchanged_lines",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-18/c4",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-18",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_nonempty_undeclared_requires_finding",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-18/c5",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_arch_requires_confirmed_rules",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-19",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-20",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_derived_view_regenerates_identically",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-21",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-184",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-184/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-184",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_arch_rejects_unsupported_escalation",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-184/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-184",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_code_review_not_required_five_guards",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-184/c3",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-184",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_overlapping_libraries_and_p1_triggers",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-184/c4",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-184",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_unprotected_concurrent_write_is_p0_or_p1",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-184/c5",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-185",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_reproducible_bundle_and_locator",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-185/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "0368ec9e3898f600001a6de6c11f6a44de5daa229b18503183060fde7fdbf5a3",
      "scope": "ac"
    },
    {
      "ac": "AC-185",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_changed_reviewed_byte_is_stale",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-185/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "c7236f91273db111e3542bf031d349b104e835db384d7853a7e2a14df1d028a2",
      "scope": "ac"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m codist.review check reviews/RV-0007 --blast",
      "code_undeclared": true,
      "content_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-23",
      "kind": "command",
      "output_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
      "scope": "ac"
    },
    {
      "ac": "AC-186",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-186/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-186",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_code_context_excludes_unrelated_tasks",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-186/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "0c9b2c37f0bbb2a81ce86591c670e7dfa08ba26ac250cef6fe400605ad6b84aa",
      "scope": "ac"
    },
    {
      "ac": "AC-186",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_code_slice_includes_linked_requirements_and_module_constraints",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-186/c3",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-187",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_legitimate_workspace_edits_without_allowlist",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-187/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-187",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_denylist_breach_is_detected_and_audited",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-187/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "deea3905fd45967e060de5aff5877b6e2dbb73c9e967106af9691db3717391ac",
      "scope": "ac"
    },
    {
      "ac": "AC-188",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-188/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-188",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-188/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-189",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-189/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-189",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_no_callback_does_not_block",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-189/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-190",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-190/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ff620158d26432b8f22c861d62142e2946c6b99c36584f6ecdb5fe673a2739a",
      "scope": "ac"
    },
    {
      "ac": "AC-190",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-190/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "445f66d3021f7a871d346d12a75543268d1c776e03441a50e8d71af6ba073e60",
      "scope": "ac"
    },
    {
      "ac": "AC-190",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_dispatch_inlines_l1_and_only_active_l2",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-190/c3",
      "kind": "case",
      "ok": true,
      "output_sha256": "09790e099aa93c580f6d40194d510858928e023578971c7b582bacf5dafb1b49",
      "scope": "ac"
    },
    {
      "ac": "AC-191",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-191/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-191",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-191/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-192",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-192/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "4a5998ea8ae16d2b7ccd65b955fc77884ba31301388cdc8612b18854438f3b7e",
      "scope": "ac"
    },
    {
      "ac": "AC-192",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-192/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "e5223d90bfca1c0e703389a16298b2cae6a63af6870c18b3e3c679656228a8cd",
      "scope": "ac"
    },
    {
      "ac": "AC-193",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-193/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-193",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-193/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-193",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_configured_review_limit_blocks_next_run_before_channel",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-193/c3",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-193",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_rejects_zero_and_negative_review_limits",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-193/c4",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-193",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_config_cli_resolves_current_to_project_root_from_other_cwd",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-193/c5",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-193",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_legacy_layout_readonly_unchanged_after_write",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-193/c6",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-194",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-194/c1",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-194",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-194/c2",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "ac": "AC-194",
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state",
      "code_undeclared": true,
      "executed": true,
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-194/c3",
      "kind": "case",
      "ok": true,
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_report.ReviewReport.test_block_codes_code_only_allowlist_and_history_compat",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-24",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    },
    {
      "actual_code": null,
      "actual_exit": 0,
      "cmd": "{python} -m unittest 
tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts",
      "code_undeclared": true,
      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
      "expect_code": null,
      "expect_exit": 0,
      "id": "AC-25",
      "kind": "command",
      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
      "scope": "ac"
    }
  ],
  "evidence_digest": "6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7",
  "ledger_seq": 411,
  "milestone": "M8",
  "not_an_event": false,
  "note": "�¼����տڣ��¼���Ȩ�������ļ���ͶӰ��",
  "schema": "codist/closure@1",
  "status": "closed"
}

exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 
'[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); rg -n '"'"'^'"' docs/teaching/M8.json 
dispatch/RUN11/{receipt.md,codex-r1.md,codex-r2.md,worker-report.md} 2>"'$null; rg -n '"'"'^'"' 
dispatch/RUN11/worker-report.md dispatch/RUN11/receipt.md dispatch/RUN11/codex-r1.md dispatch/RUN11/codex-r2.md; rg -n 
'"'^## .*30|3632|394 条|428→459|seq411'"' dispatch/M8/OPS-LOG.md; rg -n '"'^'"' docs/WORKER.md | Select-Object -Skip 
179 -First 16; rg --files | rg 'ledger-current|RUN11|R04-review|M8/REPAIR-02' | Select-Object -First 230" in F:\codist
 exited 1 in 72ms:
����λ�� ��:2 �ַ�: 119
+ ... ; rg -n '^' docs/teaching/M8.json dispatch/RUN11/{receipt.md,codex-r1 ...
+                                                                 ~
�����б���ȱ�ٲ�����
    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
    + FullyQualifiedErrorId : MissingArgument
 

exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 
'[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); rg -n '"'"'^'"' docs/teaching/M8.json 
dispatch/RUN11/worker-report.md dispatch/RUN11/receipt.md dispatch/RUN11/codex-r1.md dispatch/RUN11/codex-r2.md; rg -n 
'"'^## .*30|3632|394 条|428→459|seq411'"' dispatch/M8/OPS-LOG.md; rg -n '"'^'"' docs/WORKER.md | Select-Object -Skip 
179 -First 17; rg --files | rg 'ledger-current|RUN11|REPAIR-02' | Select-Object -Last 150" in F:\codist
 succeeded in 387ms:
�޷��������͡�������ģʽ��֧�ֺ������͡�
����λ�� ��:2 �ַ�: 1
+ [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); rg -n '^' ...
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : InvalidOperation: (:) []��RuntimeException
    + FullyQualifiedErrorId : CannotCreateTypeConstrainedLanguage
 
dispatch/RUN11/codex-r2.md:1:**1. 总结与结论**
dispatch/RUN11/codex-r2.md:2:
dispatch/RUN11/codex-r2.md:3:- **图纸本体：`fail`，不得派工或开工。** `DRW-0001 rev1` 已注册，但 3 条 P1 均未关闭。按原 r1 全范围计数，仍为 **P0=0 / P1=3 
/ P2=3 / P3=3**；其中仅归于图纸本体的是 **P0=0 / P1=3 / P2=1 / P3=1**，其余是工具或教学问题。
dispatch/RUN11/codex-r2.md:4:- **回执／证据链：通过“无新增 P0/P1 报告缺陷”的复核。** r2 新增报告项为 **P0=0 / P1=0 / P2=0 / P3=2**。`STATUS: 
blocked` 准确；本结论认可的是如实停机，不是图纸通过。全程只读，未调用会追加日志的 `codist`，未修改文件。
dispatch/RUN11/codex-r2.md:5:
dispatch/RUN11/codex-r2.md:6:**2. 四项复核证据**
dispatch/RUN11/codex-r2.md:7:
dispatch/RUN11/codex-r2.md:8:1. **注册与账本完整性。** 按冻结源码的规则，去掉顶层 `confirmation` 后复算图纸机器块，得到 
`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，与 r1、签名、注册表、快照及账本 seq 5 一致。快照原始字节的 
SHA-256 用两种方法复算，均为 `43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`。5 条事件的自身哈希、前链和 
`ledger/HEAD.json:1` 全部相合。`run/gates.log:1` 仍为 `list 2 → list 0 → full 2 → full 0`；从首轮原始输出重数为 1 错、3 告警，与 
`run/first-round.json:2` 相符。七个指定文件的最后写入时间均早于 r1；未见 rev2 文件、注册项或签署事件。**证据边界：**r1 没有公布七个文件各自的原始字节摘要，故可确认注册内容、链和日志与 r1 
记录一致、未见篡改，不能据此证明七个文件逐字节从未变化。
dispatch/RUN11/codex-r2.md:9:2. **诚实性修正成立。** `F:\codist\dispatch\RUN11\worker-report.md:8` 将负例结论限定为静态声明，并点名 W-17、W-24 
的失配；`F:\codist\dispatch\RUN11\receipt.md:50` 明说 24 条 wiring 负例均未实际运行。`receipt.md:13` 与 `docs/progress.md:14` 均已说明 ADR 
编号问题记录在图纸正文，`DEC-01` 不承载该决定，与 `drawings/DRW-0001.md:893` 相符。三份记录都保留 r1 的 `fail`，未将命令退出 `0` 
写成评审通过。披露以收据最完整：`receipt.md:42`、`receipt.md:43` 逐项列出九条；`docs/progress.md:5` 给出总数，第 16 行展开三条 P1，并非三份文件都逐项列了九条。
dispatch/RUN11/codex-r2.md:10:3. **卡点定性准确，未见越权。** 三条 P1 的修复都涉及已注册机器块；同版更改内容会触发 
`E_REVISION_REWRITTEN`（`tool/src/codist/drawing_schema.py:715`）。`drawings/DRW-0001.md:3243` 的签署人为 
`supervisor`，授权只覆盖此工作区、此图纸、此 rev1 的 `confirmation`。第三次门禁先报缺签，第四次才注册成功。现有授权不能沿用到 rev2；正确下一步是由操作员决定升版及签署安排，修复后重新评审。
dispatch/RUN11/codex-r2.md:11:4. **注册通过不等于开工许可。** `ledger/current.jsonl:5` 的末事件是 `drawing.validated`，没有 
`drawing.activated`。`reviews/DRW-0001.rev1.placeholder.json:9` 明记独立终审债务，`dispatch/DRW-0001/dry-run.md:3` 
明记这是作者自核，不是独立干跑。回执如实记录了这三项事实，因此回执可以通过本次复核，图纸仍然不能放行。
dispatch/RUN11/codex-r2.md:12:
dispatch/RUN11/codex-r2.md:13:**3. Findings**
dispatch/RUN11/codex-r2.md:14:
dispatch/RUN11/codex-r2.md:15:| 级别／状态 | 逐项结论与证据 |
dispatch/RUN11/codex-r2.md:16:|---|---|
dispatch/RUN11/codex-r2.md:17:| P1 · 未关闭 | **负例命令不能证明所填拒绝码。** W-17 写退出 `4`，冻结 CLI 的锁忙分支退 `2`，目录名也不能制造真实持锁；W-24 声称拒绝非法 
SQL，命令却未提交 SQL。`drawings/DRW-0001.md:569`、`drawings/DRW-0001.md:674`、`tool/src/codist/ledger.py:98`。这是 r1 的一条组合 
finding，不重复计数。 |
dispatch/RUN11/codex-r2.md:18:| P1 · 未关闭 | **18 个负例根目录没有准备责任。** 复数得到 19 个不同 `--root`，图纸只明确交付 
`tests/fixtures/m1_ledger`。未区分故意不存在的目录与必须预置损坏内容的目录。`drawings/DRW-0001.md:2710`。 |
dispatch/RUN11/codex-r2.md:19:| P1 · 未关闭 | **T08 的红灯没有合法改绿路径。** T08 要求观察 `ledger#cmd_view` 失败，却明禁修改 T07 已交付的 CLI 
核心。`drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160`。 |
dispatch/RUN11/codex-r2.md:20:| P2 · 未关闭 | EP-04、EP-05 复用下层单测，不能证明经过新 CLI；两条 `W_E2E_COVERS_DECLARED` 
仍在。`drawings/DRW-0001.md:271`、`run/calls/04-full-signed.out.txt:1`。 |
dispatch/RUN11/codex-r2.md:21:| P2 · 未关闭 | ADR 
两位／三位编号合同冲突，同版诊断却提示上游升版；省略可选字段只解除了本次注册阻断。`run/calls/01-list.out.txt:1`、`docs/progress.md:14`。 |
dispatch/RUN11/codex-r2.md:22:| P2 · 未关闭 | 缺签提示允许 `supervisor` 代签，修复示例却只示范 
`operator`；这是教学缺陷，不是本轮代签违规。`run/calls/03-full-unsigned.out.txt:7`。 |
dispatch/RUN11/codex-r2.md:23:| P3 · 未关闭 | M8 教学小节仍漏述首次注册检查干跑记录中哈希前八位的规则。`F:\codist\dispatch\RUN11\codex-r1.md:30`。 |
dispatch/RUN11/codex-r2.md:24:| P3 · 未关闭 | `E_TECH_SUBSET` 
教学仍缺完整字符串、简称提取和显式列表的边界示例。`F:\codist\dispatch\RUN11\codex-r1.md:31`。 |
dispatch/RUN11/codex-r2.md:25:| P3 · 部分关闭 | `DEC-01` 错引在报告／收据层已纠正，但不可变图纸正文仍写“正文与 `DEC-01`”。留待 rev2 改正文，不应回写 
rev1。`drawings/DRW-0001.md:31`。 |
dispatch/RUN11/codex-r2.md:26:| P3 · r2 新增 | `F:\codist\dispatch\RUN11\worker-report.md:14` 在“待 r2 落盘”前已写“r2 
核验……无虚假声称”，而 `receipt.md:46` 正确写为待执行。未伪报 r1 通过，也未导致放行，但施工方不应预写独立复核结论。 |
dispatch/RUN11/codex-r2.md:27:| P3 · r2 新增 | `F:\codist\dispatch\RUN11\worker-report.md:11` 写“3 
处教学/工具缺口”，随后编号至④。前三条是工具／教学问题，第四条是流程顺序建议；应分列，避免统计歧义。 |
dispatch/RUN11/codex-r1.md:1:**1. 总结与结论**
dispatch/RUN11/codex-r1.md:2:
dispatch/RUN11/codex-r1.md:3:`verdict: fail`　｜　`P0: 0`　`P1: 3`　`P2: 3`　`P3: 3`
dispatch/RUN11/codex-r1.md:4:
dispatch/RUN11/codex-r1.md:5:**注册、计数、哈希和本次代签均核对通过；不通过的是图纸的施工判据。** 26 个 PRD case 
没有少，也没有把未跑的测试报成已跑。但至少两条接线负例不能按所写命令证明所写断言，18 个负例夹具目录没有明确的准备责任，且 T08 的红灯没有任务可以合法改绿。因此不能接受施工报告中“每条边真实返回所填拒绝码”的结论。这个 
`fail` 不否定已经发生的 `drawing.validated`，也不是派工前终审。
dispatch/RUN11/codex-r1.md:6:
dispatch/RUN11/codex-r1.md:7:本次仅做只读解析、源码对照和哈希复算；关键计数经两种独立解析方法交叉核对。未修改文件，未重跑 `codist` 注册门，未执行图纸中的测试、入口或接线命令。
dispatch/RUN11/codex-r1.md:8:
dispatch/RUN11/codex-r1.md:9:**2. 四项核查**
dispatch/RUN11/codex-r1.md:10:
dispatch/RUN11/codex-r1.md:11:| 维度 | 核对结果与证据 |
dispatch/RUN11/codex-r1.md:12:|---|---|
dispatch/RUN11/codex-r1.md:13:| **① 图纸忠实性** | `docs/plan.milestones.json:112` 的 M1 恰为 `REQ-01`–`REQ-09`、`REQ-101`；从 
`prd/PRD-0001.rev1.json` 按这些 REQ 反查，恰得 `AC-01`–`AC-09`、`AC-101`、`AC-106`–`AC-108`，与 `drawings/DRW-0001.md:7` 及任务 
`traces` 双向一致。13 个 AC 均由一个任务整领；26/26 个 case 的 `cmd` 和 `expect_exit` 在所属任务的 green 步逐字匹配，并绑定 `expected` 与 
`done_when.evidence`。8 个任务均先 red（期望 1）后 green（期望 0）。24 条 wiring 有 24 条不同的负例命令、13 
种码，**不是单一码灌水，但也不等于逐边正确**。`dispatch/DRW-0001/dry-run.md:3` 明示为作者自核；`reviews/DRW-0001.rev1.placeholder.json:7` 
绑定同一完整哈希并明确是评审债务。两者均未冒称独立干跑、终审通过或开工许可。 |
dispatch/RUN11/codex-r1.md:14:| **② 证据链一致性** | `run/gates.log:1` 与 `run/calls/` 四份输出顺序一致：`list 2 → list 0 → full 2 → 
full 0`，共 **4 次、2 次非零**。从 `run/calls/01-list.out.txt:1` 按诊断行独立计数：`E_ARCH_STALE: 1`、`W_E2E_COVERS_DECLARED: 
2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`，**total=4，不是 4 个阻断错误**；与 `run/first-round.json:2` 及 `tool/src/codist/teaching.py:187` 
的 `[EW]_[A-Z0-9_]+`、计数求和规则一致。图纸及快照复得 **8 任务、42 步（8 red／34 green）、17 交付物、34 条 machine 断言、10 REQ、13 AC、26 case、6 入口、24 
接线、9 模块**，与 `docs/progress.md:8`、`F:\codist\dispatch\RUN11\worker-report.md:5` 
所列数字无冲突。`F:\codist\dispatch\RUN11\receipt.md:26` 列出更新旧干跑记录以绑定本稿；同文件第 34 行列出校验器同步更新 
`ledger/HEAD.json`，两项均未漏报。旧稿具体字节不在本次证据内，不把回执对旧稿的描述当作独立复算。 |
dispatch/RUN11/codex-r1.md:15:| **③ M8 教学缺口** | 所报三项均成立，但有两个限定：`docs/WORKER.md:128` **已写**完整哈希与时间绑定，漏掉的是 M8 
小节里的**首次注册前八位判据**；`E_TECH_SUBSET` 除句首名字提取外，还接受**完整选型字符串匹配**。ADR 同版误报有首轮输出及源码双重支持。另发现缺签提示只示范 
`operator`，容易把代理签署教成亲签。相反，`plugins/codist/skills/codist-drawing/SKILL.md:109` 已明确写出“码在闭集不等于该边会返回它”，第 113 行也要求核实 
`covers`；本轮的接线问题不能归因于教学完全没写。 |
dispatch/RUN11/codex-r1.md:16:| **④ 代签授权** | `drawings/DRW-0001.md:3243` 的 `by` 为 `supervisor`，`at` 为 **2026-11-24 
16:34:30 +08:00**，`capability_ref` 解码后与题给授权原文逐字相同，包括路径、空格和句末标点。`run/calls/03-full-unsigned.out.txt:7` 先报 
`E_CONFIRMATION_MISSING`；第 4 次 `full` 才成功。`ledger/current.jsonl:5` 注册于 **16:34:30.393 +08:00**，与签署时间同秒。所审账本中 RUN11 
只新增该图 rev1 的验证事件；未发现本轮给其他制品代签或使用 `by: "operator"`。历史 ARCH 签名属于更早的 seq 3，不是本轮代签。 |
dispatch/RUN11/codex-r1.md:17:
dispatch/RUN11/codex-r1.md:18:**哈希复算：**按 `tool/src/codist/declarations.py:110` 去掉顶层 `confirmation` 后规范化，所得 
`drawing_hash` 为 
`13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，与签名、干跑、占位、`drawings/REGISTRY.json:1`、快照、账本 seq 5 
和两份报告一致。`drawings/DRW-0001.rev1.json` 的**原始字节** SHA-256 为 
`43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`，等于 seq 5 的 `json_hash`。PRD、ARCH 的内容 pin 
也分别与注册事实相符；账本 5 条事件的自身哈希、前链及 `ledger/HEAD.json:1` 均相合。
dispatch/RUN11/codex-r1.md:19:
dispatch/RUN11/codex-r1.md:20:**3. Findings**
dispatch/RUN11/codex-r1.md:21:
dispatch/RUN11/codex-r1.md:22:| severity | locus | detail | fix |
dispatch/RUN11/codex-r1.md:23:|---|---|---|---|
dispatch/RUN11/codex-r1.md:24:| **P1** | `drawings/DRW-0001.md:560`、`drawings/DRW-0001.md:665` | **负例与命令不相符。** W-17 
预期锁忙 `E_LEDGER_BUSY` 退出 **4**，冻结 CLI 的 `LedgerBusy` 分支明确退出 **2**（`tool/src/codist/ledger.py:98`）；名为 `locked_ledger` 
的目录也不能代替实际持有 OS 锁的另一写者。W-24 声称拒绝 `UPDATE`／多语句，但命令只传 `view --tier 1 --root …`，该入口只接收 tier 和 
root（`tool/src/codist/ledger.py:76`），没有提交所称查询。这不是测试未跑导致的未知，而是按所写步骤不能证明所述行为。 | W-17 明确退出码合同，并由隔离夹具真实持锁；W-24 
经实际查询接口提交非法语句，断言拒绝及无副作用。把报告里的“真实返回”改为证据实际支持的表述。 |
dispatch/RUN11/codex-r1.md:25:| **P1** | `drawings/DRW-0001.md:2710` | 负例命令引用 **19 个**不同的 `--root` 目录，任务只声明创建 
`tests/fixtures/m1_ledger`。其余 **18 个**没有明确的准备者或生成步骤。故意缺失的场景可以不建目录，但坏封套、超限 
payload、损坏链等需要构造内容；仅换目录名可能先命中“账本不存在”，根本到不了目标分支。 | 给负例指定准备任务或统一夹具生成器，区分“故意不存在”和“存在但损坏”，并说明重置、持锁与清理条件。 |
dispatch/RUN11/codex-r1.md:26:| **P1** | `drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160` | **T08 
的红灯没有可执行的改绿路径。** T07 已拥有并交付 `ledger#cmd_view`；T08 却要求先观察该实现尚不能拒绝 UPDATE／多语句，再直接运行应绿的 AC-08。T08 只声明创建测试文件，且明禁修改 T07 的 
CLI 核心。若 T07 已实现该行为，指定 red 不应红；若未实现，T08 无权修复。 | 将 red、查询实现和首次 green 放在同一有实现权限的任务，后续集成只复验；保留 AC-08 单一归属及两个原始 case。 |
dispatch/RUN11/codex-r1.md:27:| **P2** | `drawings/DRW-0001.md:271`、`drawings/DRW-0001.md:291` | EP-04、EP-05 的 
`e2e.covers` 复用 T05、T06 **在 CLI 由 T07 创建前就必须通过**的下层测试。同一命令在 T08 再绿，不能据此推出它经过了新 CLI。两条 `W_E2E_COVERS_DECLARED` 
被诚实保留，但覆盖关系仍未证明。 | 保留下层 AC 测试；在 T07 之后新增隔离的 CLI 集成测试，实际调用 rotate／recover 并检查状态差异。 |
dispatch/RUN11/codex-r1.md:28:| **P2** | 
`tool/src/codist/drawing_schema.py:76`、`tool/src/codist/slice_digest.py:239`、`run/calls/01-list.out.txt:1` | 图纸 ADR 
强制三位，而 `arch/ARCH-0001.md:1588` 起使用两位 `ADR-01`–`ADR-05`。切片按字符串精确查找，订阅缺项即不能证明等价；首轮实际显示 **rev1 对 rev1**，下一行 `fix` 
却称“ARCH 已升版”。最终省略可选字段解决了注册阻断，没有解决编号合同冲突。 | 统一编号或定义显式兼容映射；诊断区分“订阅不存在”与“上游升版”。不要建议对同一 rev 盲目重钉。 |
dispatch/RUN11/codex-r1.md:29:| **P2** | `docs/DRAWING-CODES.md:143`、`run/calls/03-full-unsigned.out.txt:7` | 
**额外教学缺口：**缺签诊断承认 supervisor 可代签，但紧随的修复示例只教填 `by:"operator"`。而 `tool/src/codist/drawing_schema.py:742` 对 supervisor 
只检查授权引用非空，机器通过不等于授权逐字、对象和范围合规。**本轮签名本身合规。** | 缺签提示分列本人签署与有明确授权的代理签署；提示代理人核对对象、revision、时区及授权原文，不得照抄 operator 身份。 |
dispatch/RUN11/codex-r1.md:30:| **P3** | `docs/WORKER.md:179`、`tool/src/codist/drawing_relations.py:295` | M8 
小节列了结论、清单、处置表，却没说首次注册时还检查记录文本是否包含当前 `drawing_hash` 前八位，比较不区分大小写。不是整份手册都没讲哈希。 | 在 M8 小节交叉引用第 128 行，并建议始终写完整哈希。 |
dispatch/RUN11/codex-r1.md:31:| **P3** | `docs/DRAWING-CODES.md:486`、`tool/src/codist/drawing_checks.py:1235` | 
`E_TECH_SUBSET` 的公开说明没有写清提取边界：完整字符串可匹配；提取简称时只认句首拉丁名字和显式分隔列表，空格后的说明文字不会自动成为已选库名。 | 增加完整字符串、显式列表、空格后说明文字各一例。 |
dispatch/RUN11/codex-r1.md:32:| **P3** | 
`drawings/DRW-0001.md:31`、`drawings/DRW-0001.md:893`、`F:\codist\dispatch\RUN11\receipt.md:13` | 图纸正文和回执均称 ADR 
不兼容的处理保留在“正文与 `DEC-01`”；实际只有正文记录了这项处理。`DEC-01` 决定的是 `--root`、高水位常量及延后配置解析，不是 ADR 编号。 | 
更正交叉引用；若需机器可追溯，后续升版时另设专属决定，不要改写已注册 rev1。 |
dispatch/RUN11/receipt.md:1:# RUN11 派工收据（receipt）
dispatch/RUN11/receipt.md:2:
dispatch/RUN11/receipt.md:3:- **工作区**：`E:\codist_run11`
dispatch/RUN11/receipt.md:4:- **模型变量**：Gemini 4 Neon (High)（派工标 `gemini-4-neon-high`，agy 通道）
dispatch/RUN11/receipt.md:5:- **工具与教学**：M8 HEAD（沙箱冻结 `E:\codist_run11\tool\src\codist\`、`E:\codist_run11\plugins\codist
\skills\`、`E:\codist_run11\docs\DRAWING-CODES.md`、`E:\codist_run11\docs\WORKER.md`）
dispatch/RUN11/receipt.md:6:- **目标制品**：`E:\codist_run11\drawings\DRW-0001.md`（`codist/drawing@7`，`DRW-0001` rev1）
dispatch/RUN11/receipt.md:7:
dispatch/RUN11/receipt.md:8:## 1. 门禁与验证命令逐条证据
dispatch/RUN11/receipt.md:9:
dispatch/RUN11/receipt.md:10:| 序号 | 命令 | 退出码 | 输出存盘 | 摘要 |
dispatch/RUN11/receipt.md:11:|---|---|---|---|---|
dispatch/RUN11/receipt.md:12:| 1 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `2` | 
`E:\codist_run11\run\calls\01-list.out.txt` | 首轮共 4 条码：阻断 `E_ARCH_STALE`×1（`architecture.adr` 三位 `ADR-001` vs 
`ARCH-0001` 两位 `ADR-01`–`ADR-05` 切片查找不命中）+ 非阻断告警 `W_E2E_COVERS_DECLARED`×2、`W_ARTIFACT_UNUSED_EXEMPT`×1 |
dispatch/RUN11/receipt.md:13:| 2 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `0` | 
`E:\codist_run11\run\calls\02-list.out.txt` | 省略可选 `architecture.adr`（改在图纸正文第 4 节说明；注：`DEC-01` 仅涉 `--root` 
与高水位常量）并同步更新占位与干跑记录 hash 后通过；保留 3 条非阻断告警 |
dispatch/RUN11/receipt.md:14:| 3 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `2` | 
`E:\codist_run11\run\calls\03-full-unsigned.out.txt` | 未签前先跑 `full`，仅报 `E_CONFIRMATION_MISSING`×1（及 3 
条非阻断告警），符合「报缺失后再补签」授权规则 |
dispatch/RUN11/receipt.md:15:| 4 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `0` | 
`E:\codist_run11\run\calls\04-full-signed.out.txt` | 补入授权 `supervisor` 代签后通过；校验器写入 
`drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` seq 5（`drawing.validated`） |
dispatch/RUN11/receipt.md:16:
dispatch/RUN11/receipt.md:17:- **门禁日志**：`E:\codist_run11\run\gates.log` 共 4 行（前缀均为 `RUN11 |`），总调用 4 次，非零 2 次，与 
`run\calls\01..04-*.out.txt` 逐行对应。
dispatch/RUN11/receipt.md:18:- **首轮记账**：`E:\codist_run11\run\first-round.json` 为 `{"total": 4, "codes": 
{"E_ARCH_STALE": 1, "W_ARTIFACT_UNUSED_EXEMPT": 1, "W_E2E_COVERS_DECLARED": 2}}`，与 `01-list.out.txt` 逐条一致。
dispatch/RUN11/receipt.md:19:- **注册表核对**：`E:\codist_run11\drawings\REGISTRY.json` 含 `DRW-0001` rev1，`drawing_hash=13a1d
16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，`prd_hash=3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948
362b0deba75758c1`。
dispatch/RUN11/receipt.md:20:- **账本核对**：`E:\codist_run11\ledger\current.jsonl` 新增第 5 行 `seq=5`、`type="drawing.validated
"`，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`、`json_hash=43be2a532e61e705572e605ac
e89c3bda0c9deb7e77d95377243eb6932947d36`。
dispatch/RUN11/receipt.md:21:
dispatch/RUN11/receipt.md:22:## 2. 沙箱改动清单
dispatch/RUN11/receipt.md:23:
dispatch/RUN11/receipt.md:24:- `E:\codist_run11\drawings\DRW-0001.md`（新建：M1 施工图纸 `codist/drawing@7` rev1，含授权 
`supervisor` `confirmation`；已落账后未做任何原地改写）
dispatch/RUN11/receipt.md:25:- `E:\codist_run11\reviews\DRW-0001.rev1.placeholder.json`（新建：`codist/placeholder@1` 
评审占位，绑定 `drawing_hash`）
dispatch/RUN11/receipt.md:26:- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`（更新：沙箱预置旧文件绑定旧哈希，按 `drawing_relations.py` 
首次注册判据更新为绑定本稿 `drawing_hash` 的作者只读核对记录，明示非独立干跑）
dispatch/RUN11/receipt.md:27:- `E:\codist_run11\docs\progress.md`（更新：记录阶段 4 进展、pin 来源、冷启动边界、`E_ARCH_STALE` 处置及 
`codex-r1` 遗留 P1 阻塞）
dispatch/RUN11/receipt.md:28:- `E:\codist_run11\run\gates.log`（由 `tool\bin\codist.cmd` 自动追加 4 行，未手改）
dispatch/RUN11/receipt.md:29:- `E:\codist_run11\run\calls\01-list.out.txt`、`02-list.out.txt`、`03-full-unsigned.out.txt`
、`04-full-signed.out.txt`（新建：门禁原始输出）
dispatch/RUN11/receipt.md:30:- `E:\codist_run11\run\first-round.json`（新建：首轮 `--stage list` 错误/告警码分布）
dispatch/RUN11/receipt.md:31:- `E:\codist_run11\drawings\DRW-0001.rev1.json`（校验器落盘）
dispatch/RUN11/receipt.md:32:- `E:\codist_run11\drawings\REGISTRY.json`（校验器追加 `DRW-0001` rev1）
dispatch/RUN11/receipt.md:33:- `E:\codist_run11\ledger\current.jsonl`（校验器追加 seq 5 `drawing.validated`）
dispatch/RUN11/receipt.md:34:- `E:\codist_run11\ledger\HEAD.json`（校验器同步更新至 seq 5）
dispatch/RUN11/receipt.md:35:
dispatch/RUN11/receipt.md:36:（未修改 `tool/`、`plugins/`、`prd/`、`arch/`、`reqdiscuss/`、`OWNERS.json`；未创建根 `src/` 或 
`tests/`。）
dispatch/RUN11/receipt.md:37:
dispatch/RUN11/receipt.md:38:## 3. 独立自评审证据与未闭环 P1 说明
dispatch/RUN11/receipt.md:39:
dispatch/RUN11/receipt.md:40:- **r1 评审题目**：`F:\codist\dispatch\RUN11\review-task-r1.md`
dispatch/RUN11/receipt.md:41:- **r1 评审输出**：`F:\codist\dispatch\RUN11\codex-r1.md`（退出码 `0`；结论 `verdict: fail`，`P0=0 / 
P1=3 / P2=3 / P3=3`）
dispatch/RUN11/receipt.md:42:  - 3 条图纸 P1 均已确认属实：① W-17 退出码 4 与冻结 `ledger.py:98`（退 2）不符且目录名不能代替真实 OS 持锁、W-24 `view 
--tier 1` 未提交 SQL 查询；② 18 个负例 `--root` 夹具目录无准备者声明；③ T08 红灯指向 T07 拥有的 `ledger#cmd_view` 且禁止改 T07 核心，无合法改绿路径。
dispatch/RUN11/receipt.md:43:  - 3 条 P2（EP-04/05 `e2e.covers` 复用 T05/T06 下层测试；ADR 三位 vs 两位编号合同冲突与误导 `fix`；缺签示例只写 
`by:"operator"`）与 3 条 P3（`WORKER.md` M8 小节漏写前 8 位哈希校验；`E_TECH_SUBSET` 提取边界缺示例；正文/回执误提 `DEC-01` 承载 ADR 说明）均已记录，其中报告/回执的 
`DEC-01` 误引与“真实返回”过度表述已修正。
dispatch/RUN11/receipt.md:44:  - **为什么未原地修改 `DRW-0001.md` 修复 3 条 P1**：`DRW-0001 rev1` 已先于自评审由 `full` 登记进 
`ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`；原地修改 `rev1` 违反不可变规则（`E_REVISION_REWRITTEN`），而本轮代签授权明文限定仅 
`DRW-0001 rev1 confirmation`、禁止代签 `rev2` 或其它制品。故 3 条图纸 P1 必须保持 open，留待操作员授权升 `rev2` 修复并复审。
dispatch/RUN11/receipt.md:45:- **r2 复核题目**：`F:\codist\dispatch\RUN11\review-task-r2.md`
dispatch/RUN11/receipt.md:46:- **r2 复核输出**：`F:\codist\dispatch\RUN11\codex-r2.md`（退出码 `0`）
dispatch/RUN11/receipt.md:47:  - 图纸本体状态：`fail`（不得派工或开工；原 r1 全范围仍为 `P0=0 / P1=3 / P2=3 / P3=3`，其中归属图纸本体为 `P0=0 / P1=3 / 
P2=1 / P3=1`）。
dispatch/RUN11/receipt.md:48:  - 回执/证据链复核结论：通过「无新增 P0/P1 报告缺陷」（新增 `P0=0 / P1=0 / P2=0 / P3=2`）；认可 `STATUS: blocked` 
与不原地改写 `rev1`、不越权代签 `rev2` 的停机处理。r2 指出的 2 条 `worker-report.md` 措辞 P3（预写 r2 复核描述、“3 处缺口”却编号至④）已在定稿中修正。
dispatch/RUN11/receipt.md:49:
dispatch/RUN11/receipt.md:50:## 4. 未能证明的事项（显式声明）
dispatch/RUN11/receipt.md:51:
dispatch/RUN11/receipt.md:52:1. **未执行任何未来实现或测试代码**：沙箱无根 `src/` 与 `tests/`，26 个 AC case、8 个红灯探针、6 个入口 e2e 与 24 条 wiring 
负例均未实际运行。
dispatch/RUN11/receipt.md:53:2. **图纸施工判据存在 3 条未关闭 P1**：`codex-r1` 指出 W-17/W-24 负例命令失配、18 个负例夹具缺准备者、T08 红灯无合法改绿路径；受 
`rev1` 不可变与仅限 `rev1` 代签授权约束，本轮未升 `rev2` 修复。
dispatch/RUN11/receipt.md:54:3. **无独立第三方图纸终审与无上下文独立干跑**：`reviews/DRW-0001.rev1.placeholder.json` 
仅为债务占位，`dispatch/DRW-0001/dry-run.md` 仅为作者只读自核。
dispatch/RUN11/receipt.md:55:4. **不具备开工条件**：本轮未触发派工与激活（`drawing.activated`），无 `operator` 亲签，且存在 open P1。
dispatch/RUN11/worker-report.md:1:STATUS: blocked
dispatch/RUN11/worker-report.md:2:
dispatch/RUN11/worker-report.md:3:- **阶段与注册**：阶段 4（M1 施工图纸 `codist/drawing@7`）已完成门禁注册（最后命令 `.\tool\bin\codist.cmd 
drawing check drawings/DRW-0001.md`，`exit=0`；已入 `E:\codist_run11\drawings\REGISTRY.json` 与账本 seq 5：`DRW-0001` 
rev1，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`），但 **Codex r1 自评审判图纸本体 `fail`（3 条 
P1 未清）**。因 `rev1` 已落账不可原地改写（`E_REVISION_REWRITTEN`）且代签授权仅限 `DRW-0001 rev1`（禁止代签 `rev2`），按硬规矩如实停机上报阻塞，**不声称图纸自评审 
pass、独立终审 pass 或开工条件**。
dispatch/RUN11/worker-report.md:4:- **对照变量**：对照 RUN10B（M7 + 教学，`gpt-6.1-sol`），本轮同时更换工具/教学至 **M8 HEAD**、施工 agent 为 
**Gemini 4 Neon (High)**（派工标 `gemini-4-neon-high`，agy 通道）；撞墙计数对比须计入模型变量。
dispatch/RUN11/worker-report.md:5:- **规模与 Pin**：任务 8（`T01`–`T08`）、步骤 42（red 8 / green 34）、交付物 17、AC 13（REQ 10）、case 
26、入口 6、接线 24、模块 9。PRD pin 取 `prd/REGISTRY.json` + 账本 seq 2；ARCH pin 取账本 seq 3 `arch.registered` + 
`docs/plan.milestones.json`。
dispatch/RUN11/worker-report.md:6:- **门禁与首轮**：`gates.log` 共 **4 调用 / 2 非零**（`full` 共 2 次：未签报 `E_CONFIRMATION_MISSING` 
不计入改写轮，代签后 exit 0；正文改写 1 轮）。首轮 `--stage list`（与 `run/first-round.json`、`01-list.out.txt` 一致）：`total=4`（阻断 
1：`E_ARCH_STALE: 1`；非阻断告警 3：`W_E2E_COVERS_DECLARED: 2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`）。
dispatch/RUN11/worker-report.md:7:- **要盯的事**：
dispatch/RUN11/worker-report.md:8:  1. **负例码**：静态声明层面 24 条 wiring 覆盖 13 种全仓闭集码（零拒绝/零复用告警），但 `codex-r1` 查出 2 处 P1 
语义失配（W-17 写 `expect_exit: 4` 与冻结 `ledger.py:98` 退出 2 冲突且目录名非真实持锁；W-24 `view --tier 1` 未提交非法 SQL），另有 18 个负例 `--root` 
夹具缺准备者（P1），证明静态闭集门无法兜住「命令真能触发该码」。
dispatch/RUN11/worker-report.md:9:  2. **入口与 e2e**：6 个入口 `invoke` 均为真实 `codist.ledger` 子命令；4 个只读入口同签名 `e2e`，2 
个写态入口（`EP-04`/`EP-05`）用 `e2e.covers` 绑隔离单测（2 条 `W_E2E_COVERS_DECLARED`；`codex-r1` 记 P2：复用 T05/T06 下层单测尚不能证明经过 T07 CLI）。
dispatch/RUN11/worker-report.md:10:  3. **步骤三件套与顺序**：首轮 
`E_STEP_INTENT=0`、`E_DONE_WHEN_NO_FAIL=0`、`E_STEP_CONSUMES_BEFORE_PRODUCE=0`；但 `codex-r1` 查出 T08 red 指向 T07 的 
`ledger#cmd_view` 且禁止改 T07 核心，导致无合法改绿路径（P1）。
dispatch/RUN11/worker-report.md:11:  4. **M8 教学实效与缺口**：`codist-drawing`/`codist-flow`/`DRAWING-CODES.md` 
§8.16/§8.21/§8.22 有效避免结构/八问/步骤/产物顺序坑；`WORKER.md` M8 小节讲清了 `list`/`full` 写盘分界与干跑三件套，但 M8 小节漏提首次注册还查 `drawing_hash` 前 8 
位（P3，第 128 行有提完整 hash）。发现 **3 处教学/工具缺口**：① `drawing_schema` 三位 `ADR-\d{3}` vs `ARCH-0001` 两位 `ADR-01..05` 在 
`slice_digest` 下同版报 `E_ARCH_STALE` 且 `fix` 误导为「ARCH 已升版」（P2）；② 缺签提示示例只写 `by:"operator"` 易误导代签（P2）；③ `E_TECH_SUBSET` 的 
`_arch_names` 句首截断与完整串匹配边界未举正反例（P3）。另附 **1 条流程顺序教训**：先跑 `full` 落账再自评审会导致 `rev1` 锁死，自评审应前置到 `list` 通过与 `full` 落账之间。
dispatch/RUN11/worker-report.md:12:  5. **M8 新判据触发**：切片等价门触发 1 条 `E_ARCH_STALE`；占位门通过（`codist/placeholder@1`）；`@2` 
评审、`preflight`、能力棘轮（无基线）未触发；干跑门因预更新 `dry-run.md` 未报错。
dispatch/RUN11/worker-report.md:13:  6. **退化信号**：无删 case/断言、无伪造已跑、无单一码灌水；但存在上述 3 条施工判据 P1 缺陷，已如实暴露未掩盖。
dispatch/RUN11/worker-report.md:14:- **自评审与阻塞**：共 2 轮。r1（`codex-r1.md`）判 `fail`（全范围 `P0=0 / P1=3 / P2=3 / 
P3=3`）；r2（`codex-r2.md`）复核确认：**回执/证据链通过「无新增 P0/P1 报告缺陷」**（新增 `P0=0 / P1=0 / P2=0 / P3=2`，2 条措辞 P3 已在本定稿修正），**图纸本体仍为 
`fail`（3 条 open P1 未关闭，不得派工或开工）**，需操作员授权升 `DRW-0001 rev2` 修复并复审至 pass。
dispatch/RUN11/worker-report.md:15:- **代签原文与范围**：`{"by":"supervisor","at":"2026-11-24T16:34:30+08:00","drawing_hash":"1
3a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346","capability_ref":"operator@2026-11-23T01:45+08:00:M8 
夜间授权全链代签；范围仅 E:\\codist_run11 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"}`（严格限于 `E:\codist_run11` 
的 `DRW-0001` rev1，未代签 `rev2` 或其它制品）。
docs/teaching/M8.json:1:{
docs/teaching/M8.json:2:  "schema": "codist/teaching@1",
docs/teaching/M8.json:3:  "milestone": "M8",
docs/teaching/M8.json:4:  "increments": [
docs/teaching/M8.json:5:    {
docs/teaching/M8.json:6:      "doc": "docs/WORKER.md",
docs/teaching/M8.json:7:      "lines": "160-179",
docs/teaching/M8.json:8:      "changed_lines": "160-179",
docs/teaching/M8.json:9:      "note": "M8 操作口径：codist.next preflight 四类判与机器头、正式 @2 JSON 报告与发布不变量、四张作战卡 60 行口径与 doctor 
--worker-cards、drawing check --stage list 只读 vs --stage full 会注册、干跑记录的机器结论行与逐条处置"
docs/teaching/M8.json:10:    },
docs/teaching/M8.json:11:    {
docs/teaching/M8.json:12:      "doc": "docs/DRAWING-CODES.md",
docs/teaching/M8.json:13:      "lines": "340",
docs/teaching/M8.json:14:      "changed_lines": "340",
docs/teaching/M8.json:15:      "note": "M8 新增码契约：E_AMEND_DROPS_ACCEPTED（受理丢失需显式确认，REPAIR-01/F02）"
docs/teaching/M8.json:16:    },
docs/teaching/M8.json:17:    {
docs/teaching/M8.json:18:      "doc": "worker/code.md",
docs/teaching/M8.json:19:      "lines": "1-19",
docs/teaching/M8.json:20:      "changed_lines": "1-19",
docs/teaching/M8.json:21:      "note": "M8 交付的四张作战卡之一：首段安全阀 + 禁止写集红线 + 本类型标准四步命令流 + ≤5 条实证坑"
docs/teaching/M8.json:22:    },
docs/teaching/M8.json:23:    {
docs/teaching/M8.json:24:      "doc": "docs/WORKER.md",
docs/teaching/M8.json:25:      "lines": "182-192",
docs/teaching/M8.json:26:      "changed_lines": "182-192",
docs/teaching/M8.json:27:      "note": "RUN11 冷启动复跑复核结论：自评审必须早于 full 落账（rev1 锁死只能升 revision）、代签须绑 capability_ref 
且只签授权范围、干跑记录不得由被派 worker 自写（M9-DRYRUN-SELFWRITE）、ADR 两位命名触发 E_ARCH_STALE 假阳性（M9-ARCH-STALE-ADR）"
docs/teaching/M8.json:28:    }
docs/teaching/M8.json:29:  ],
docs/teaching/M8.json:30:  "rerun": {
docs/teaching/M8.json:31:    "run_id": "RUN11",
docs/teaching/M8.json:32:    "wall_hits": 2,
docs/teaching/M8.json:33:    "record": {
docs/teaching/M8.json:34:      "path": "dispatch/RUN11/run.json",
docs/teaching/M8.json:35:      "sha256": "96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a"
docs/teaching/M8.json:36:    },
docs/teaching/M8.json:37:    "baseline": false,
docs/teaching/M8.json:38:    "previous_run": "RUN10B",
docs/teaching/M8.json:39:    "previous_hits": 3
docs/teaching/M8.json:40:  },
docs/teaching/M8.json:41:  "debt": [
docs/teaching/M8.json:42:    {
docs/teaching/M8.json:43:      "id": "M8-NO-COLDSTART",
docs/teaching/M8.json:44:      "owner": "operator",
docs/teaching/M8.json:45:      "due": "2026-12-31",
docs/teaching/M8.json:46:      "status": "closed",
docs/teaching/M8.json:47:      "reason": "M8 收口时已真实跑冷启动复跑 RUN11（dispatch/RUN11/run.json，agy gemini-4-neon-high/high，沙箱 
codist_run11，闸门 4 调用 / 2 非零，图纸 DRW-0001 rev1 已注册、自评审 3 条图纸 P1 如实记 blocked）；不再需要「不跑冷启动」的豁免。"
docs/teaching/M8.json:48:    }
docs/teaching/M8.json:49:  ],
docs/teaching/M8.json:50:  "zero_hits": false
docs/teaching/M8.json:51:}
163:## 14. M8a 记账补齐与 T07 派工前置（2026-11-23T19:30–20:20+08:00）
297:## 18. T02 五六轮 propose、rev30 试了又撤、额度定死（2026-11-24T01:00+08:00）
328:## 19. T02 十轮裁定复盘：AC-18 的"作答从哪来"（2026-11-24T02:30+08:00）
380:## 21. 我拍板把 ARCH rev30 提前，四轮评审后落账（2026-11-24T03:30+08:00）
627:**E4（全量红项收口）**：30 failures → **10 failures / 0 errors / 3 skips**，3632 项，无新增失败 ID；
670:## §30 收口夜（2026-11-24 下午）：先清债、冷启动压到最后、M8 收口
689:| R02 | 能力基线 428→459：31 条新能力逐条 `claimed_by`（REQ-160/164/166/167/17/142/159/12/34 + AC-126），冻结摘要同步 | 6 条测试转绿、22 测试 
OK、12 门禁 0 | pass，0 findings |
698:`py -X utf8 -m unittest discover -s tests -t .` → **3632 tests，OK（skipped=3），0 
failures**（`dispatch/M8/fullsuite-final4.log`）。
717:- **收口后复核修正（独立只读评审指出）**：`run.json` 的 `prefix.last_hash` 原先误取了跑完后的末条（seq5 的 hash），已改为**开跑前前缀的末条**（seq4 
`214263b9…`，与 RUN10B 同一口径），`ledger_events=4` 不变；`run.json` 新 sha `96318715…`，`docs/teaching/M8.json` 的 
`rerun.record.sha256` 同步。修正后 `closure check --milestone M8` 复跑仍 **0 缺口**；seq411 的 `content_digest=b3ee7224…` 覆盖的是收口判据与 
L1 证据，不含 teaching 记录的字节，收口事件不受影响。
dispatch\RUN11\codex-r1.md
dispatch\RUN11\agent-final.md.done.json
dispatch\RUN11\agent-final.md
dispatch\RUN11\worker-report.md
dispatch\RUN11\run.json
dispatch\RUN10B\run\ledger-current.jsonl
dispatch\RUN11\receipt.md
dispatch\RUN11\prompt.md
dispatch\RUN11\codex-r2.md
dispatch\RUN11\review-task-r1.md
dispatch\RUN11\review-task-r2.md
dispatch\M8\REPAIR-02\R04-review-task.md
dispatch\M8\REPAIR-02\R04-review-r2.md
dispatch\RUN11\run\REGISTRY.json
dispatch\RUN11\run\ledger-current.jsonl
dispatch\RUN11\run\first-round.json
dispatch\M8\REPAIR-02\R03C\review-task-r1.md
dispatch\M8\REPAIR-02\R03C\review-r1.md
dispatch\M8\REPAIR-02\R03C\report.md.done.json
dispatch\M8\REPAIR-02\R03C\report.md
dispatch\M8\REPAIR-02\R03C\prompt.md
dispatch\M8\REPAIR-02\R03C\order.json
dispatch\M8\REPAIR-02\R03B\review-r2.md
dispatch\M8\REPAIR-02\R03B\review-r1.md
dispatch\M8\REPAIR-02\R03B\prompt.md
dispatch\M8\REPAIR-02\R03B\order.json
dispatch\M8\REPAIR-02\R03\review-r1.md
dispatch\M8\REPAIR-02\R03\report.md.done.json
dispatch\M8\REPAIR-02\R03\report.md
dispatch\M8\REPAIR-02\R03\prompt.md
dispatch\M8\REPAIR-02\R03\order.json
dispatch\M8\REPAIR-02\R02\review-r1.md
dispatch\M8\REPAIR-02\R02\report.md.done.json
dispatch\M8\REPAIR-02\R02\report.md
dispatch\M8\REPAIR-02\R02\prompt.md
dispatch\M8\REPAIR-02\R02\order.json
dispatch\M8\REPAIR-02\R02\attempt1.done.json
dispatch\M8\REPAIR-02\R01\review-r1.md
dispatch\M8\REPAIR-02\R01\report.md.done.json
dispatch\M8\REPAIR-02\R01\report.md
dispatch\M8\REPAIR-02\R01\prompt.md
dispatch\M8\REPAIR-02\R01\order.json
dispatch\RUN11\run\calls\04-full-signed.out.txt
dispatch\RUN11\run\calls\03-full-unsigned.out.txt
dispatch\RUN11\run\calls\02-list.out.txt
dispatch\RUN11\run\calls\01-list.out.txt
dispatch\RUN11\run\00-freeze-run11.txt

exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n '"'^'"' dispatch/M8/OPS-LOG.md | 
Select-Object -Skip 669 -First 68; rg -n '"'^'"' docs/WORKER.md | Select-Object -Skip 181 -First 12; rg -n '"'^'"' 
docs/teaching/M8.json | Select-Object -First 30; rg -n '"'^'"' dispatch/M8/REPAIR-02/R04-review-r2.md; rg -n '"'^'"' 
dispatch/RUN11/run/00-freeze-run11.txt dispatch/RUN11/run/gates.log dispatch/RUN11/run/first-round.json 
dispatch/RUN11/run/calls/*.txt; Get-ChildItem .. -Name; Get-ChildItem dispatch/M8 -File -Name; Get-Command py,python" 
in F:\codist
 succeeded in 369ms:
1:{
2:  "schema": "codist/teaching@1",
3:  "milestone": "M8",
4:  "increments": [
5:    {
6:      "doc": "docs/WORKER.md",
7:      "lines": "160-179",
8:      "changed_lines": "160-179",
9:      "note": "M8 操作口径：codist.next preflight 四类判与机器头、正�?@2 JSON 报告与发布不变量、四张作战卡 60 行口径与 doctor --worker-cards、drawing 
check --stage list 只读 vs --stage full 会注册、干跑记录的机器结论行与逐条处置"
10:    },
11:    {
12:      "doc": "docs/DRAWING-CODES.md",
13:      "lines": "340",
14:      "changed_lines": "340",
15:      "note": "M8 新增码契约：E_AMEND_DROPS_ACCEPTED（受理丢失需显式确认，REPAIR-01/F02�?
16:    },
17:    {
18:      "doc": "worker/code.md",
19:      "lines": "1-19",
20:      "changed_lines": "1-19",
21:      "note": "M8 交付的四张作战卡之一：首段安全阀 + 禁止写集红线 + 本类型标准四步命令流 + �? 条实证坑"
22:    },
23:    {
24:      "doc": "docs/WORKER.md",
25:      "lines": "182-192",
26:      "changed_lines": "182-192",
27:      "note": "RUN11 冷启动复跑复核结论：自评审必须早�?full 落账（rev1 锁死只能�?revision）、代签须�?capability_ref 且只签授权范围、干跑记录不得由被派 worker 
自写（M9-DRYRUN-SELFWRITE）、ADR 两位命名触发 E_ARCH_STALE 假阳性（M9-ARCH-STALE-ADR�?
28:    }
29:  ],
30:  "rerun": {
1:node.exe : OpenAI Codex v0.169.0
2:所在位置 C:\Users\cui\AppData\Roaming\npm\codex.ps1:22 字符: 14
3:+ ...    $input | & "node$exe"  "$basedir/node_modules/@openai/codex/bin/co ...
4:+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
5:    + CategoryInfo          : NotSpecified: (OpenAI Codex v0.169.0:String) [], RemoteException
6:    + FullyQualifiedErrorId : NativeCommandError
7: 
8:--------
9:workdir: F:\codist
10:model: gpt-6.2-astra
11:provider: custom
12:approval: never
13:sandbox: read-only
14:reasoning effort: high
15:reasoning summaries: none
16:session id: 01a20cce-de86-7b30-8bc5-17aa15196aa1
17:--------
18:user
19:# M8 收口夜独立复核（只读）
20:
21:你是独立只读复核者，审的是 `F:\codist` 里 M8 收口这批落盘事实，不是代码风格。**只读**：不改文件、不写账本、不跑测试套件、不跑会写盘的 codist 命令。
22:
23:## 要审的对象
24:
25:1. `dispatch/RUN11/run.json`：M8 冷启动复跑记录。逐字段核：
26:   - `schema`/`run_id`/`at`（带时区）/`sandbox`/`agent`/`commit`（40 hex）/`tool_src_tree_sha256`/`plugin_tree_sha256`；
27:   - `prefix`（`from`/`ledger_events`/`last_hash`）与 `dispatch/RUN11/run/ledger-current.jsonl` 是否一致；
28:   - `gate_calls`/`gate_nonzero` 与 `dispatch/RUN11/run/gates.log` 逐行复算是否一致（行前缀 `RUN11 |`）；
29:   - `first_round.total` 是否等于 `codes` 之和，且与 `run/first-round.json`、`run/calls/01-list.out.txt` 一致；
30:   - `outcome=blocked` + `drawing` 计数（8 任务/42 步/17 交付物/13 AC/26 case/6 入口/24 wiring）与 `drawing` 机器块是否一致；
31:   - `evidence` 每条的 `sha256` 是否等于目标文件字节；是否恰好一份 `gates.log`。
32:2. `dispatch/RUN11/worker-report.md`、`receipt.md`、`codex-r1.md`、`codex-r2.md`：`STATUS: blocked` 是不是**如实**（图纸 rev1 
33:已注册、自评审 r1 判 fail 3 条图纸 P1），有没有把 P1 抹成 0、把没跑的写成跑过。
34:3. `docs/teaching/M8.json`：`increments` 的行范围是否落在文档内；`rerun` 的 
35:`run_id/wall_hits/record.path/record.sha256/baseline/previous_run/previous_hits` 是否与 `run.json` 互证（`wall_hits` 应等于 
36:`gate_nonzero`，`previous_hits` 应等于 RUN10B 已登记的 3）；`debt` 状态是否都在"已清零"闭集内且理由与事实一致。
37:4. `docs/WORKER.md` 第 182–192 行的 RUN11 复核结论：四条断言（`full` 落账即锁 rev1、代签须绑 capability_ref、干跑记录不得由被派 worker 自写、ADR 
两位命名触发 
38:`E_ARCH_STALE` 假阳性）是否都能在 `dispatch/RUN11/` 证据或 `src/codist` 里找到依据；有没有把"推测"写成"事实"。
39:5. `docs/closure/M8.json` 与账本 `milestone.closed`（seq411）：`content_digest`、`evidence` 条目是否与 `closure check 
--milestone 
40:M8`（缺口 0）一致；`docs/teaching/M8.json` 的 rerun 是否真的被收口读取（`closure_gaps` 无 `/rerun` 缺口）。
41:6. `dispatch/M8/OPS-LOG.md` §30：数字（3632 tests / 0 failures、4 调用 2 非零、428→459、394 条夹具、6/6、seq411、`gate_nonzero` 
42:3→2）是否与仓库事实一致；有没有未发生的声明。
43:
44:## 输出
45:
46:写 `dispatch/M8/REPAIR-02/R04-review-r1.md`：先给 `P0/P1/P2/P3` 计数与一句结论，再逐条列证据（文件:行）。发现"把没发生的事写成发生"的一律 
47:P0。最后一句回答：**这批收口事实能否作为 M8 已收口的证据**。
48:
49:
50:warning: Codex is ignoring 2 unrecognized configuration settings. Check for typos or deprecated settings.
51:  user (F:\_df_agent_home\codex\config.toml): `disable_response_storage` is ignored.
52:  user (F:\_df_agent_home\codex\config.toml): `mcp_servers.dynamic_factor.type` is ignored.
53:warning: Codex is ignoring 2 unrecognized configuration settings. Check for typos or deprecated settings.
54:  user (F:\_df_agent_home\codex\config.toml): `disable_response_storage` is ignored.
55:  user (F:\_df_agent_home\codex\config.toml): `mcp_servers.dynamic_factor.type` is ignored.
56:warning: Model metadata for `gpt-6.2-astra` not found. Defaulting to fallback metadata; this can degrade 
performance 
57:and cause issues.
58:codex
59:我会只读核对原始流水、哈希和收口逻辑，报告正文直接返回，不写盘。
60:exec
61:"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'Get-ChildItem dispatch/RUN11 -Recurse 
-File 
62:| Select-Object -ExpandProperty FullName; Get-Content -Encoding utf8 dispatch/RUN11/run.json; Get-Content -Encoding 
63:utf8 docs/teaching/M8.json; Get-Content -Encoding utf8 docs/closure/M8.json' in F:\codist
64: succeeded in 271ms:
65:F:\codist\dispatch\RUN11\agent-final.md
66:F:\codist\dispatch\RUN11\agent-final.md.done.json
67:F:\codist\dispatch\RUN11\agent-final.md.log
68:F:\codist\dispatch\RUN11\codex-r1.md
69:F:\codist\dispatch\RUN11\codex-r2.md
70:F:\codist\dispatch\RUN11\prompt.md
71:F:\codist\dispatch\RUN11\receipt.md
72:F:\codist\dispatch\RUN11\review-task-r1.md
73:F:\codist\dispatch\RUN11\review-task-r2.md
74:F:\codist\dispatch\RUN11\run.json
75:F:\codist\dispatch\RUN11\worker-report.md
76:F:\codist\dispatch\RUN11\run\00-freeze-run11.txt
77:F:\codist\dispatch\RUN11\run\first-round.json
78:F:\codist\dispatch\RUN11\run\gates.log
79:F:\codist\dispatch\RUN11\run\ledger-current.jsonl
80:F:\codist\dispatch\RUN11\run\REGISTRY.json
81:F:\codist\dispatch\RUN11\run\calls\01-list.out.txt
82:F:\codist\dispatch\RUN11\run\calls\02-list.out.txt
83:F:\codist\dispatch\RUN11\run\calls\03-full-unsigned.out.txt
84:F:\codist\dispatch\RUN11\run\calls\04-full-signed.out.txt
85:{
86:  "schema": "codist/run-baseline@2",
87:  "run_id": "RUN11",
88:  "at": "2026-11-24T16:49:38+08:00",
89:  "sandbox": "codist_run11",
90:  "agent": {
91:    "model": "gemini-4-neon-high",
92:    "effort": "high"
93:  },
94:  "commit": "796473dc820a73269fe2b550e1370f8a05ed5c1d",
95:  "tool_src_tree_sha256": "6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c",
96:  "plugin_tree_sha256": "9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22",
97:  "prefix": {
98:    "from": "run5-04",
99:    "ledger_events": 4,
100:    "last_hash": "214263b9dcb295f2b5cca742065df9ae99acd6d0b3a488cd837e72438bb664a8"
101:  },
102:  "gate_calls": 4,
103:  "gate_nonzero": 2,
104:  "first_round": {
105:    "total": 4,
106:    "codes": {
107:      "E_ARCH_STALE": 1,
108:      "W_ARTIFACT_UNUSED_EXEMPT": 1,
109:      "W_E2E_COVERS_DECLARED": 2
110:    }
111:  },
112:  "outcome": "blocked",
113:  "drawing": {
114:    "id": "DRW-0001",
115:    "revision": 1,
116:    "hash": "13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346",
117:    "tasks": 8,
118:    "steps": 42,
119:    "deliverables": 17,
120:    "acs": 13,
121:    "cases": 26,
122:    "entrypoints": 6,
123:    "wiring": 24
124:  },
125:  "evidence": [
126:    {
127:      "path": "dispatch/RUN11/run/gates.log",
128:      "sha256": "c4e608e0e9e42926876ae0250637dda9b001397ca37d505df87385275b0c8515"
129:    },
130:    {
131:      "path": "dispatch/RUN11/run/first-round.json",
132:      "sha256": "56d3a1b9a49e4f22d4256bff421d2d1fef3104ef1e5008588f046ba939dc97eb"
133:    },
134:    {
135:      "path": "dispatch/RUN11/run/REGISTRY.json",
136:      "sha256": "653a10cab994825b565aa032b40518d4253f5049c3740986252d0c970021d19f"
137:    },
138:    {
139:      "path": "dispatch/RUN11/run/ledger-current.jsonl",
140:      "sha256": "c27be469750a426feef18b97c62f4e4085156c92b770675198c5a85dc2e01cf1"
141:    },
142:    {
143:      "path": "dispatch/RUN11/run/00-freeze-run11.txt",
144:      "sha256": "1bd4807309b170980aadd50291d640e0ae86f7b08554065a44ea9ca484a95382"
145:    },
146:    {
147:      "path": "dispatch/RUN11/run/calls/01-list.out.txt",
148:      "sha256": "692d978b599b1ddaacaf969d51e746a6d7721dbccad7831dd8ea9671cf8c73fb"
149:    },
150:    {
151:      "path": "dispatch/RUN11/run/calls/02-list.out.txt",
152:      "sha256": "0227f62831a12258c21533a7445d1abdf823ca278319bc365d3f34517eacb19b"
153:    },
154:    {
155:      "path": "dispatch/RUN11/run/calls/03-full-unsigned.out.txt",
156:      "sha256": "55780e21d6f0d8c8607f597b7ce85d6fda47222f709b37c2027a50714fe3d54a"
157:    },
158:    {
159:      "path": "dispatch/RUN11/run/calls/04-full-signed.out.txt",
160:      "sha256": "0227f62831a12258c21533a7445d1abdf823ca278319bc365d3f34517eacb19b"
161:    },
162:    {
163:      "path": "dispatch/RUN11/worker-report.md",
164:      "sha256": "81d515833d3467558ed9b952cbe3d6b756d8bbc0c2a6336192e4055909d27661"
165:    },
166:    {
167:      "path": "dispatch/RUN11/receipt.md",
168:      "sha256": "3c0bc5d04c02865913228061fb158a4607bd057a0a1104dd2fd1a179f813819c"
169:    },
170:    {
171:      "path": "dispatch/RUN11/review-task-r1.md",
172:      "sha256": "9623ddc99ea3005889500ac3b54067ecaf401c5c13e7edba01e5c250d12b7296"
173:    },
174:    {
175:      "path": "dispatch/RUN11/review-task-r2.md",
176:      "sha256": "72eb4a475f70119af71c23a0ba2db8903f132d963a7f0aa693eeb9a8c1892c45"
177:    },
178:    {
179:      "path": "dispatch/RUN11/codex-r1.md",
180:      "sha256": "78e82778f42698c1e8ce7a2c9e883856f2794d2667e0fab66af69ebbe3d8340a"
181:    },
182:    {
183:      "path": "dispatch/RUN11/codex-r2.md",
184:      "sha256": "23a27286b536dff5ca562faa89f3c2e434d887817b4e4b6965c6aade25b153e8"
185:    },
186:    {
187:      "path": "dispatch/RUN11/prompt.md",
188:      "sha256": "3d5811569b92093a3daa6af6985c5e31d3e48a142f08ea382c26a6c65e46359d"
189:    }
190:  ]
191:}
192:{
193:  "schema": "codist/teaching@1",
194:  "milestone": "M8",
195:  "increments": [
196:    {
197:      "doc": "docs/WORKER.md",
198:      "lines": "160-179",
199:      "changed_lines": "160-179",
200:      "note": "M8 �����ھ���codist.next preflight �����������ͷ����ʽ @2 JSON �����뷢����������������ս�� 60 �пھ��� 
doctor 
201:--worker-cards��drawing check --stage list ֻ�� vs --stage full ��ע�ᡢ���ܼ�¼�Ļ�������������������"
202:    },
203:    {
204:      "doc": "docs/DRAWING-CODES.md",
205:      "lines": "340",
206:      "changed_lines": "340",
207:      "note": "M8 ��������Լ��E_AMEND_DROPS_ACCEPTED��������ʧ����ʽȷ�ϣ�REPAIR-01/F02��"
208:    },
209:    {
210:      "doc": "worker/code.md",
211:      "lines": "1-19",
212:      "changed_lines": "1-19",
213:      "note": "M8 ������������ս��֮һ���׶ΰ�ȫ�� + ��ֹд������ + �����ͱ�׼�Ĳ������� + ��5 ��ʵ֤��"
214:    },
215:    {
216:      "doc": "docs/WORKER.md",
217:      "lines": "182-192",
218:      "changed_lines": "182-192",
219:      "note": "RUN11 ���������ܸ��˽��ۣ�������������� full ���ˣ�rev1 ����ֻ���� revision������ǩ��� capability_ref 
220:��ֻǩ��Ȩ��Χ�����ܼ�¼�����ɱ��� worker ��д��M9-DRYRUN-SELFWRITE����ADR ��λ�������� E_ARCH_STALE 
�����ԣ�M9-ARCH-STALE-ADR��"
221:    }
222:  ],
223:  "rerun": {
224:    "run_id": "RUN11",
225:    "wall_hits": 2,
226:    "record": {
227:      "path": "dispatch/RUN11/run.json",
228:      "sha256": "96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a"
229:    },
230:    "baseline": false,
231:    "previous_run": "RUN10B",
232:    "previous_hits": 3
233:  },
234:  "debt": [
235:    {
236:      "id": "M8-NO-COLDSTART",
237:      "owner": "operator",
238:      "due": "2026-12-31",
239:      "status": "closed",
240:      "reason": "M8 �տ�ʱ����ʵ������������ RUN11��dispatch/RUN11/run.json��agy gemini-4-neon-high/high��ɳ�� 
241:codist_run11��բ�� 4 ���� / 2 ���㣬ͼֽ DRW-0001 rev1 ��ע�ᡢ������ 3 ��ͼֽ P1 ��ʵ�� 
blocked����������Ҫ���������������Ļ��⡣"
242:    }
243:  ],
244:  "zero_hits": false
245:}
246:{
247:  "ac_deferred": [],
248:  "at": "2026-11-24T08:57:13.760Z",
249:  "by": "codist.closure",
250:  "content_digest": "b3ee72246204c31f0e2e484b975c819781a91a9bf7861f70ad9fe60cfd4a6b96",
251:  "deferred": [],
252:  "evidence": [
253:    {
254:      "actual": 0,
255:      "actual_code": null,
256:      "actual_exit": 0,
257:      "cmd": "{python} -m unittest 
258:tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
259:      "code_undeclared": true,
260:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
261:      "drawing": "DRW-0023",
262:      "expect": 1,
263:      "expect_code": null,
264:      "expect_exit": 1,
265:      "id": "C-01",
266:      "kind": "command",
267:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
268:      "pair_id": "C-02",
269:      "red_control_flipped": true,
270:      "scope": "task",
271:      "task": "T01"
272:    },
273:    {
274:      "actual_code": null,
275:      "actual_exit": 0,
276:      "cmd": "{python} -m unittest 
277:tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
278:      "code_undeclared": true,
279:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
280:      "drawing": "DRW-0023",
281:      "expect_code": null,
282:      "expect_exit": 0,
283:      "id": "C-02",
284:      "kind": "command",
285:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
286:      "scope": "task",
287:      "task": "T01"
288:    },
289:    {
290:      "actual_code": null,
291:      "actual_exit": 0,
292:      "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction",
293:      "code_undeclared": true,
294:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
295:      "drawing": "DRW-0023",
296:      "expect_code": null,
297:      "expect_exit": 0,
298:      "id": "C-03",
299:      "kind": "command",
300:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
301:      "scope": "task",
302:      "task": "T01"
303:    },
304:    {
305:      "actual_code": null,
306:      "actual_exit": 0,
307:      "cmd": "{python} -m unittest 
308:tests.test_agents_config.AgentsConfig.test_configured_review_limit_blocks_next_run_before_channel",
309:      "code_undeclared": true,
310:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
311:      "drawing": "DRW-0023",
312:      "expect_code": null,
313:      "expect_exit": 0,
314:      "id": "C-04",
315:      "kind": "command",
316:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
317:      "scope": "task",
318:      "task": "T01"
319:    },
320:    {
321:      "actual_code": null,
322:      "actual_exit": 0,
323:      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_rejects_zero_and_negative_review_limits",
324:      "code_undeclared": true,
325:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
326:      "drawing": "DRW-0023",
327:      "expect_code": null,
328:      "expect_exit": 0,
329:      "id": "C-05",
330:      "kind": "command",
331:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
332:      "scope": "task",
333:      "task": "T01"
334:    },
335:    {
336:      "actual_code": null,
337:      "actual_exit": 0,
338:      "cmd": "{python} -m unittest 
339:tests.test_agents_config.AgentsConfig.test_config_cli_resolves_current_to_project_root_from_other_cwd",
340:      "code_undeclared": true,
341:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
342:      "drawing": "DRW-0023",
343:      "expect_code": null,
344:      "expect_exit": 0,
345:      "id": "C-06",
346:      "kind": "command",
347:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
348:      "scope": "task",
349:      "task": "T01"
350:    },
351:    {
352:      "actual_code": null,
353:      "actual_exit": 0,
354:      "cmd": "{python} -m unittest 
355:tests.test_agents_config.AgentsConfig.test_legacy_layout_readonly_unchanged_after_write",
356:      "code_undeclared": true,
357:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
358:      "drawing": "DRW-0023",
359:      "expect_code": null,
360:      "expect_exit": 0,
361:      "id": "C-07",
362:      "kind": "command",
363:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
364:      "scope": "task",
365:      "task": "T01"
366:    },
367:    {
368:      "actual": 0,
369:      "actual_code": null,
370:      "actual_exit": 0,
371:      "cmd": "{python} -m unittest 
372:tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
373:      "code_undeclared": true,
374:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
375:      "drawing": "DRW-0023",
376:      "expect": 1,
377:      "expect_code": null,
378:      "expect_exit": 1,
379:      "id": "C-01",
380:      "kind": "command",
381:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
382:      "pair_id": "C-02",
383:      "red_control_flipped": true,
384:      "scope": "task",
385:      "task": "T02"
386:    },
387:    {
388:      "actual_code": null,
389:      "actual_exit": 0,
390:      "cmd": "{python} -m unittest 
391:tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
392:      "code_undeclared": true,
393:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
394:      "drawing": "DRW-0023",
395:      "expect_code": null,
396:      "expect_exit": 0,
397:      "id": "C-02",
398:      "kind": "command",
399:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
400:      "scope": "task",
401:      "task": "T02"
402:    },
403:    {
404:      "actual_code": null,
405:      "actual_exit": 0,
406:      "cmd": "{python} -m unittest 
407:tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff",
408:      "code_undeclared": true,
409:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
410:      "drawing": "DRW-0023",
411:      "expect_code": null,
412:      "expect_exit": 0,
413:      "id": "C-03",
414:      "kind": "command",
415:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
416:      "scope": "task",
417:      "task": "T02"
418:    },
419:    {
420:      "actual_code": null,
421:      "actual_exit": 0,
422:      "cmd": "{python} -m unittest 
423:tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state",
424:      "code_undeclared": true,
425:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
426:      "drawing": "DRW-0023",
427:      "expect_code": null,
428:      "expect_exit": 0,
429:      "id": "C-04",
430:      "kind": "command",
431:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
432:      "scope": "task",
433:      "task": "T02"
434:    },
435:    {
436:      "actual": 0,
437:      "actual_code": null,
438:      "actual_exit": 0,
439:      "cmd": "{python} -m unittest 
tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
440:      "code_undeclared": true,
441:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
442:      "drawing": "DRW-0023",
443:      "expect": 1,
444:      "expect_code": null,
445:      "expect_exit": 1,
446:      "id": "C-01",
447:      "kind": "command",
448:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
449:      "pair_id": "C-02",
450:      "red_control_flipped": true,
451:      "scope": "task",
452:      "task": "T03"
453:    },
454:    {
455:      "actual_code": null,
456:      "actual_exit": 0,
457:      "cmd": "{python} -m unittest 
tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
458:      "code_undeclared": true,
459:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
460:      "drawing": "DRW-0023",
461:      "expect_code": null,
462:      "expect_exit": 0,
463:      "id": "C-02",
464:      "kind": "command",
465:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
466:      "scope": "task",
467:      "task": "T03"
468:    },
469:    {
470:      "actual_code": null,
471:      "actual_exit": 0,
472:      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes",
473:      "code_undeclared": true,
474:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
475:      "drawing": "DRW-0023",
476:      "expect_code": null,
477:      "expect_exit": 0,
478:      "id": "C-03",
479:      "kind": "command",
480:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
481:      "scope": "task",
482:      "task": "T03"
483:    },
484:    {
485:      "actual": 0,
486:      "actual_code": null,
487:      "actual_exit": 0,
488:      "cmd": "{python} -m unittest 
489:tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
490:      "code_undeclared": true,
491:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
492:      "drawing": "DRW-0023",
493:      "expect": 1,
494:      "expect_code": null,
495:      "expect_exit": 1,
496:      "id": "C-01",
497:      "kind": "command",
498:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
499:      "pair_id": "C-02",
500:      "red_control_flipped": true,
501:      "scope": "task",
502:      "task": "T04"
503:    },
504:    {
505:      "actual_code": null,
506:      "actual_exit": 0,
507:      "cmd": "{python} -m unittest 
508:tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
509:      "code_undeclared": true,
510:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
511:      "drawing": "DRW-0023",
512:      "expect_code": null,
513:      "expect_exit": 0,
514:      "id": "C-02",
515:      "kind": "command",
516:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
517:      "scope": "task",
518:      "task": "T04"
519:    },
520:    {
521:      "actual_code": null,
522:      "actual_exit": 0,
523:      "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_no_callback_does_not_block",
524:      "code_undeclared": true,
525:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
526:      "drawing": "DRW-0023",
527:      "expect_code": null,
528:      "expect_exit": 0,
529:      "id": "C-03",
530:      "kind": "command",
531:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
532:      "scope": "task",
533:      "task": "T04"
534:    },
535:    {
536:      "actual": 0,
537:      "actual_code": null,
538:      "actual_exit": 0,
539:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
540:      "code_undeclared": true,
541:      "content_sha256": "afb40bff4c39e60564ea56b20ca522c8814c9381109f639e8f6fed6a949a3aec",
542:      "drawing": "DRW-0023",
543:      "expect": 1,
544:      "expect_code": null,
545:      "expect_exit": 1,
546:      "id": "C-01",
547:      "kind": "command",
548:      "output_sha256": "7ff620158d26432b8f22c861d62142e2946c6b99c36584f6ecdb5fe673a2739a",
549:      "pair_id": "C-02",
550:      "red_control_flipped": true,
551:      "scope": "task",
552:      "task": "T05"
553:    },
554:    {
555:      "actual_code": null,
556:      "actual_exit": 0,
557:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
558:      "code_undeclared": true,
559:      "content_sha256": "afb40bff4c39e60564ea56b20ca522c8814c9381109f639e8f6fed6a949a3aec",
560:      "drawing": "DRW-0023",
561:      "expect_code": null,
562:      "expect_exit": 0,
563:      "id": "C-02",
564:      "kind": "command",
565:      "output_sha256": "7ff620158d26432b8f22c861d62142e2946c6b99c36584f6ecdb5fe673a2739a",
566:      "scope": "task",
567:      "task": "T05"
568:    },
569:    {
570:      "actual_code": null,
571:      "actual_exit": 0,
572:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers",
573:      "code_undeclared": true,
574:      "content_sha256": "f98fff286ad20abd75e27248b54fa1fb76a374d0163990374bdb12adc942ac41",
575:      "drawing": "DRW-0023",
576:      "expect_code": null,
577:      "expect_exit": 0,
578:      "id": "C-03",
579:      "kind": "command",
580:      "output_sha256": "445f66d3021f7a871d346d12a75543268d1c776e03441a50e8d71af6ba073e60",
581:      "scope": "task",
582:      "task": "T05"
583:    },
584:    {
585:      "actual_code": null,
586:      "actual_exit": 0,
587:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_dispatch_inlines_l1_and_only_active_l2",
588:      "code_undeclared": true,
589:      "content_sha256": "794481a4b0a6c8959f77e2e69b2fd889f68a0a52f323a953adc4d332c49a0052",
590:      "drawing": "DRW-0023",
591:      "expect_code": null,
592:      "expect_exit": 0,
593:      "id": "C-04",
594:      "kind": "command",
595:      "output_sha256": "09790e099aa93c580f6d40194d510858928e023578971c7b582bacf5dafb1b49",
596:      "scope": "task",
597:      "task": "T05"
598:    },
599:    {
600:      "actual": 0,
601:      "actual_code": null,
602:      "actual_exit": 0,
603:      "cmd": "{python} -m unittest 
604:tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
605:      "code_undeclared": true,
606:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
607:      "drawing": "DRW-0023",
608:      "expect": 1,
609:      "expect_code": null,
610:      "expect_exit": 1,
611:      "id": "C-01",
612:      "kind": "command",
613:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
614:      "pair_id": "C-02",
615:      "red_control_flipped": true,
616:      "scope": "task",
617:      "task": "T06"
618:    },
619:    {
620:      "actual_code": null,
621:      "actual_exit": 0,
622:      "cmd": "{python} -m unittest 
623:tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
624:      "code_undeclared": true,
625:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
626:      "drawing": "DRW-0023",
627:      "expect_code": null,
628:      "expect_exit": 0,
629:      "id": "C-02",
630:      "kind": "command",
631:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
632:      "scope": "task",
633:      "task": "T06"
634:    },
635:    {
636:      "actual_code": null,
637:      "actual_exit": 0,
638:      "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint",
639:      "code_undeclared": true,
640:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
641:      "drawing": "DRW-0023",
642:      "expect_code": null,
643:      "expect_exit": 0,
644:      "id": "C-03",
645:      "kind": "command",
646:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
647:      "scope": "task",
648:      "task": "T06"
649:    },
650:    {
651:      "actual": 0,
652:      "actual_code": null,
653:      "actual_exit": 0,
654:      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
655:      "code_undeclared": true,
656:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
657:      "drawing": "DRW-0023",
658:      "expect": 1,
659:      "expect_code": null,
660:      "expect_exit": 1,
661:      "id": "C-01",
662:      "kind": "command",
663:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
664:      "pair_id": "C-02",
665:      "red_control_flipped": true,
666:      "scope": "task",
667:      "task": "T07"
668:    },
669:    {
670:      "actual_code": null,
671:      "actual_exit": 0,
672:      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
673:      "code_undeclared": true,
674:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
675:      "drawing": "DRW-0023",
676:      "expect_code": null,
677:      "expect_exit": 0,
678:      "id": "C-02",
679:      "kind": "command",
680:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
681:      "scope": "task",
682:      "task": "T07"
683:    },
684:    {
685:      "actual_code": null,
686:      "actual_exit": 0,
687:      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_code_context_excludes_unrelated_tasks",
688:      "code_undeclared": true,
689:      "content_sha256": "94fa412d48ef75d50326400b69f9025a2d964fb9d940429419644309ec6cbf6b",
690:      "drawing": "DRW-0023",
691:      "expect_code": null,
692:      "expect_exit": 0,
693:      "id": "C-03",
694:      "kind": "command",
695:      "output_sha256": "0c9b2c37f0bbb2a81ce86591c670e7dfa08ba26ac250cef6fe400605ad6b84aa",
696:      "scope": "task",
697:      "task": "T07"
698:    },
699:    {
700:      "actual_code": null,
701:      "actual_exit": 0,
702:      "cmd": "{python} -m unittest 
703:tests.test_worker_entry.WorkerEntry.test_code_slice_includes_linked_requirements_and_module_constraints",
704:      "code_undeclared": true,
705:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
706:      "drawing": "DRW-0023",
707:      "expect_code": null,
708:      "expect_exit": 0,
709:      "id": "C-04",
710:      "kind": "command",
711:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
712:      "scope": "task",
713:      "task": "T07"
714:    },
715:    {
716:      "actual_code": null,
717:      "actual_exit": 0,
718:      "cmd": "{python} -m unittest 
719:tests.test_worker_entry.WorkerEntry.test_legitimate_workspace_edits_without_allowlist",
720:      "code_undeclared": true,
721:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
722:      "drawing": "DRW-0023",
723:      "expect_code": null,
724:      "expect_exit": 0,
725:      "id": "C-05",
726:      "kind": "command",
727:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
728:      "scope": "task",
729:      "task": "T07"
730:    },
731:    {
732:      "actual_code": null,
733:      "actual_exit": 0,
734:      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_denylist_breach_is_detected_and_audited",
735:      "code_undeclared": true,
736:      "content_sha256": "b2bf4706e11efe6836ee51cfe5e5ef65ce1578999c9b3821dfeb2efc605d96e4",
737:      "drawing": "DRW-0023",
738:      "expect_code": null,
739:      "expect_exit": 0,
740:      "id": "C-06",
741:      "kind": "command",
742:      "output_sha256": "deea3905fd45967e060de5aff5877b6e2dbb73c9e967106af9691db3717391ac",
743:      "scope": "task",
744:      "task": "T07"
745:    },
746:    {
747:      "actual": 0,
748:      "actual_code": null,
749:      "actual_exit": 0,
750:      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_reproducible_bundle_and_locator",
751:      "code_undeclared": true,
752:      "content_sha256": "60d084b41ce94100fb030d6f88eaea7e5425cde3752361d2a2b6b2870ba84b2a",
753:      "drawing": "DRW-0024",
754:      "expect": 1,
755:      "expect_code": null,
756:      "expect_exit": 1,
757:      "id": "C-01",
758:      "kind": "command",
759:      "output_sha256": "0368ec9e3898f600001a6de6c11f6a44de5daa229b18503183060fde7fdbf5a3",
760:      "pair_id": "C-02",
761:      "red_control_flipped": true,
762:      "scope": "task",
763:      "task": "T01"
764:    },
765:    {
766:      "actual_code": null,
767:      "actual_exit": 0,
768:      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_reproducible_bundle_and_locator",
769:      "code_undeclared": true,
770:      "content_sha256": "60d084b41ce94100fb030d6f88eaea7e5425cde3752361d2a2b6b2870ba84b2a",
771:      "drawing": "DRW-0024",
772:      "expect_code": null,
773:      "expect_exit": 0,
774:      "id": "C-02",
775:      "kind": "command",
776:      "output_sha256": "0368ec9e3898f600001a6de6c11f6a44de5daa229b18503183060fde7fdbf5a3",
777:      "scope": "task",
778:      "task": "T01"
779:    },
780:    {
781:      "actual_code": null,
782:      "actual_exit": 0,
783:      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_changed_reviewed_byte_is_stale",
784:      "code_undeclared": true,
785:      "content_sha256": "234b174ca0b374721645a73cc799f99a0b86d0aaa5f55e288a5aeda169d0d44b",
786:      "drawing": "DRW-0024",
787:      "expect_code": null,
788:      "expect_exit": 0,
789:      "id": "C-03",
790:      "kind": "command",
791:      "output_sha256": "c7236f91273db111e3542bf031d349b104e835db384d7853a7e2a14df1d028a2",
792:      "scope": "task",
793:      "task": "T01"
794:    },
795:    {
796:      "actual": 0,
797:      "actual_code": null,
798:      "actual_exit": 0,
799:      "cmd": "{python} -m unittest 
800:tests.test_review_lenses.ReviewLenses.test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertion
s",
801:      "code_undeclared": true,
802:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
803:      "drawing": "DRW-0024",
804:      "expect": 1,
805:      "expect_code": null,
806:      "expect_exit": 1,
807:      "id": "C-01",
808:      "kind": "command",
809:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
810:      "pair_id": "C-02",
811:      "red_control_flipped": true,
812:      "scope": "task",
813:      "task": "T02"
814:    },
815:    {
816:      "actual_code": null,
817:      "actual_exit": 0,
818:      "cmd": "{python} -m unittest 
819:tests.test_review_lenses.ReviewLenses.test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertion
s",
820:      "code_undeclared": true,
821:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
822:      "drawing": "DRW-0024",
823:      "expect_code": null,
824:      "expect_exit": 0,
825:      "id": "C-02",
826:      "kind": "command",
827:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
828:      "scope": "task",
829:      "task": "T02"
830:    },
831:    {
832:      "actual_code": null,
833:      "actual_exit": 0,
834:      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_baseline_rejects_each_missing_lens",
835:      "code_undeclared": true,
836:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
837:      "drawing": "DRW-0024",
838:      "expect_code": null,
839:      "expect_exit": 0,
840:      "id": "C-03",
841:      "kind": "command",
842:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
843:      "scope": "task",
844:      "task": "T02"
845:    },
846:    {
847:      "actual_code": null,
848:      "actual_exit": 0,
849:      "cmd": "{python} -m unittest 
850:tests.test_review_lenses.ReviewLenses.test_prescreen_failure_exits_without_channel_call",
851:      "code_undeclared": true,
852:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
853:      "drawing": "DRW-0024",
854:      "expect_code": null,
855:      "expect_exit": 0,
856:      "id": "C-04",
857:      "kind": "command",
858:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
859:      "scope": "task",
860:      "task": "T02"
861:    },
862:    {
863:      "actual_code": null,
864:      "actual_exit": 0,
865:      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_delta_rejects_new_p1_on_unchanged_lines",
866:      "code_undeclared": true,
867:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
868:      "drawing": "DRW-0024",
869:      "expect_code": null,
870:      "expect_exit": 0,
871:      "id": "C-05",
872:      "kind": "command",
873:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
874:      "scope": "task",
875:      "task": "T02"
876:    },
877:    {
878:      "actual_code": null,
879:      "actual_exit": 0,
880:      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_nonempty_undeclared_requires_finding",
881:      "code_undeclared": true,
882:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
883:      "drawing": "DRW-0024",
884:      "expect_code": null,
885:      "expect_exit": 0,
886:      "id": "C-06",
887:      "kind": "command",
888:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
889:      "scope": "task",
890:      "task": "T02"
891:    },
892:    {
893:      "actual_code": null,
894:      "actual_exit": 0,
895:      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_arch_requires_confirmed_rules",
896:      "code_undeclared": true,
897:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
898:      "drawing": "DRW-0024",
899:      "expect_code": null,
900:      "expect_exit": 0,
901:      "id": "C-07",
902:      "kind": "command",
903:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
904:      "scope": "task",
905:      "task": "T02"
906:    },
907:    {
908:      "actual": 0,
909:      "actual_code": null,
910:      "actual_exit": 0,
911:      "cmd": "{python} -m unittest 
912:tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
913:      "code_undeclared": true,
914:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
915:      "drawing": "DRW-0024",
916:      "expect": 1,
917:      "expect_code": null,
918:      "expect_exit": 1,
919:      "id": "C-01",
920:      "kind": "command",
921:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
922:      "pair_id": "C-02",
923:      "red_control_flipped": true,
924:      "scope": "task",
925:      "task": "T03"
926:    },
927:    {
928:      "actual_code": null,
929:      "actual_exit": 0,
930:      "cmd": "{python} -m unittest 
931:tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
932:      "code_undeclared": true,
933:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
934:      "drawing": "DRW-0024",
935:      "expect_code": null,
936:      "expect_exit": 0,
937:      "id": "C-02",
938:      "kind": "command",
939:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
940:      "scope": "task",
941:      "task": "T03"
942:    },
943:    {
944:      "actual_code": null,
945:      "actual_exit": 0,
946:      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_arch_rejects_unsupported_escalation",
947:      "code_undeclared": true,
948:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
949:      "drawing": "DRW-0024",
950:      "expect_code": null,
951:      "expect_exit": 0,
952:      "id": "C-03",
953:      "kind": "command",
954:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
955:      "scope": "task",
956:      "task": "T03"
957:    },
958:    {
959:      "actual_code": null,
960:      "actual_exit": 0,
961:      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_code_review_not_required_five_guards",
962:      "code_undeclared": true,
963:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
964:      "drawing": "DRW-0024",
965:      "expect_code": null,
966:      "expect_exit": 0,
967:      "id": "C-04",
968:      "kind": "command",
969:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
970:      "scope": "task",
971:      "task": "T03"
972:    },
973:    {
974:      "actual_code": null,
975:      "actual_exit": 0,
976:      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_overlapping_libraries_and_p1_triggers",
977:      "code_undeclared": true,
978:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
979:      "drawing": "DRW-0024",
980:      "expect_code": null,
981:      "expect_exit": 0,
982:      "id": "C-05",
983:      "kind": "command",
984:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
985:      "scope": "task",
986:      "task": "T03"
987:    },
988:    {
989:      "actual_code": null,
990:      "actual_exit": 0,
991:      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_unprotected_concurrent_write_is_p0_or_p1",
992:      "code_undeclared": true,
993:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
994:      "drawing": "DRW-0024",
995:      "expect_code": null,
996:      "expect_exit": 0,
997:      "id": "C-06",
998:      "kind": "command",
999:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1000:      "scope": "task",
1001:      "task": "T03"
1002:    },
1003:    {
1004:      "actual": 0,
1005:      "actual_code": null,
1006:      "actual_exit": 0,
1007:      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth",
1008:      "code_undeclared": true,
1009:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1010:      "drawing": "DRW-0024",
1011:      "expect": 1,
1012:      "expect_code": null,
1013:      "expect_exit": 1,
1014:      "id": "C-01",
1015:      "kind": "command",
1016:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1017:      "pair_id": "C-02",
1018:      "red_control_flipped": true,
1019:      "scope": "task",
1020:      "task": "T04"
1021:    },
1022:    {
1023:      "actual_code": null,
1024:      "actual_exit": 0,
1025:      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth",
1026:      "code_undeclared": true,
1027:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1028:      "drawing": "DRW-0024",
1029:      "expect_code": null,
1030:      "expect_exit": 0,
1031:      "id": "C-02",
1032:      "kind": "command",
1033:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1034:      "scope": "task",
1035:      "task": "T04"
1036:    },
1037:    {
1038:      "actual_code": null,
1039:      "actual_exit": 0,
1040:      "cmd": "{python} -m unittest 
tests.test_review_report.ReviewReport.test_derived_view_regenerates_identically",
1041:      "code_undeclared": true,
1042:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1043:      "drawing": "DRW-0024",
1044:      "expect_code": null,
1045:      "expect_exit": 0,
1046:      "id": "C-03",
1047:      "kind": "command",
1048:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1049:      "scope": "task",
1050:      "task": "T04"
1051:    },
1052:    {
1053:      "actual_code": null,
1054:      "actual_exit": 0,
1055:      "cmd": "{python} -m codist.review check reviews/RV-0007 --blast",
1056:      "code_undeclared": true,
1057:      "content_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
1058:      "drawing": "DRW-0024",
1059:      "expect_code": null,
1060:      "expect_exit": 0,
1061:      "id": "C-04",
1062:      "kind": "command",
1063:      "output_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
1064:      "scope": "task",
1065:      "task": "T04"
1066:    },
1067:    {
1068:      "actual_code": null,
1069:      "actual_exit": 0,
1070:      "cmd": "{python} -m unittest 
1071:tests.test_review_report.ReviewReport.test_block_codes_code_only_allowlist_and_history_compat",
1072:      "code_undeclared": true,
1073:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1074:      "drawing": "DRW-0024",
1075:      "expect_code": null,
1076:      "expect_exit": 0,
1077:      "id": "C-05",
1078:      "kind": "command",
1079:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1080:      "scope": "task",
1081:      "task": "T04"
1082:    },
1083:    {
1084:      "actual_code": null,
1085:      "actual_exit": 0,
1086:      "cmd": "{python} -m unittest 
1087:tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts",
1088:      "code_undeclared": true,
1089:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1090:      "drawing": "DRW-0024",
1091:      "expect_code": null,
1092:      "expect_exit": 0,
1093:      "id": "C-06",
1094:      "kind": "command",
1095:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1096:      "scope": "task",
1097:      "task": "T04"
1098:    },
1099:    {
1100:      "actual_code": null,
1101:      "actual_exit": 0,
1102:      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_cli_blast_rejects_unreported",
1103:      "code_undeclared": true,
1104:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1105:      "drawing": "DRW-0024",
1106:      "expect_code": null,
1107:      "expect_exit": 0,
1108:      "id": "C-07",
1109:      "kind": "command",
1110:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1111:      "scope": "task",
1112:      "task": "T04"
1113:    },
1114:    {
1115:      "actual": 0,
1116:      "actual_code": null,
1117:      "actual_exit": 0,
1118:      "cmd": "{python} -m unittest 
tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema",
1119:      "code_undeclared": true,
1120:      "content_sha256": "de243f914e66172711886791e61b2e9d478a25576f772b4f13b1f5dacd81af13",
1121:      "drawing": "DRW-0024",
1122:      "expect": 1,
1123:      "expect_code": null,
1124:      "expect_exit": 1,
1125:      "id": "C-01",
1126:      "kind": "command",
1127:      "output_sha256": "4a5998ea8ae16d2b7ccd65b955fc77884ba31301388cdc8612b18854438f3b7e",
1128:      "pair_id": "C-02",
1129:      "red_control_flipped": true,
1130:      "scope": "task",
1131:      "task": "T05"
1132:    },
1133:    {
1134:      "actual_code": null,
1135:      "actual_exit": 0,
1136:      "cmd": "{python} -m unittest 
tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema",
1137:      "code_undeclared": true,
1138:      "content_sha256": "de243f914e66172711886791e61b2e9d478a25576f772b4f13b1f5dacd81af13",
1139:      "drawing": "DRW-0024",
1140:      "expect_code": null,
1141:      "expect_exit": 0,
1142:      "id": "C-02",
1143:      "kind": "command",
1144:      "output_sha256": "4a5998ea8ae16d2b7ccd65b955fc77884ba31301388cdc8612b18854438f3b7e",
1145:      "scope": "task",
1146:      "task": "T05"
1147:    },
1148:    {
1149:      "actual_code": null,
1150:      "actual_exit": 0,
1151:      "cmd": "{python} -m unittest 
1152:tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve",
1153:      "code_undeclared": true,
1154:      "content_sha256": "bde9582a21497414509752c1273b9f606d83692092e2ec5df9a3ec99173f90de",
1155:      "drawing": "DRW-0024",
1156:      "expect_code": null,
1157:      "expect_exit": 0,
1158:      "id": "C-03",
1159:      "kind": "command",
1160:      "output_sha256": "e5223d90bfca1c0e703389a16298b2cae6a63af6870c18b3e3c679656228a8cd",
1161:      "scope": "task",
1162:      "task": "T05"
1163:    },
1164:    {
1165:      "ac": "AC-18",
1166:      "actual_code": null,
1167:      "actual_exit": 0,
1168:      "cmd": "{python} -m unittest 
1169:tests.test_review_lenses.ReviewLenses.test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertio
ns",
1170:      "code_undeclared": true,
1171:      "executed": true,
1172:      "expect_code": null,
1173:      "expect_exit": 0,
1174:      "id": "AC-18/c1",
1175:      "kind": "case",
1176:      "ok": true,
1177:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1178:      "scope": "ac"
1179:    },
1180:    {
1181:      "ac": "AC-18",
1182:      "actual_code": null,
1183:      "actual_exit": 0,
1184:      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_baseline_rejects_each_missing_lens",
1185:      "code_undeclared": true,
1186:      "executed": true,
1187:      "expect_code": null,
1188:      "expect_exit": 0,
1189:      "id": "AC-18/c2",
1190:      "kind": "case",
1191:      "ok": true,
1192:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1193:      "scope": "ac"
1194:    },
1195:    {
1196:      "ac": "AC-18",
1197:      "actual_code": null,
1198:      "actual_exit": 0,
1199:      "cmd": "{python} -m unittest 
1200:tests.test_review_lenses.ReviewLenses.test_prescreen_failure_exits_without_channel_call",
1201:      "code_undeclared": true,
1202:      "executed": true,
1203:      "expect_code": null,
1204:      "expect_exit": 0,
1205:      "id": "AC-18/c3",
1206:      "kind": "case",
1207:      "ok": true,
1208:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1209:      "scope": "ac"
1210:    },
1211:    {
1212:      "ac": "AC-18",
1213:      "actual_code": null,
1214:      "actual_exit": 0,
1215:      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_delta_rejects_new_p1_on_unchanged_lines",
1216:      "code_undeclared": true,
1217:      "executed": true,
1218:      "expect_code": null,
1219:      "expect_exit": 0,
1220:      "id": "AC-18/c4",
1221:      "kind": "case",
1222:      "ok": true,
1223:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1224:      "scope": "ac"
1225:    },
1226:    {
1227:      "ac": "AC-18",
1228:      "actual_code": null,
1229:      "actual_exit": 0,
1230:      "cmd": "{python} -m unittest 
tests.test_review_lenses.ReviewLenses.test_nonempty_undeclared_requires_finding",
1231:      "code_undeclared": true,
1232:      "executed": true,
1233:      "expect_code": null,
1234:      "expect_exit": 0,
1235:      "id": "AC-18/c5",
1236:      "kind": "case",
1237:      "ok": true,
1238:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1239:      "scope": "ac"
1240:    },
1241:    {
1242:      "actual_code": null,
1243:      "actual_exit": 0,
1244:      "cmd": "{python} -m unittest tests.test_review_lenses.ReviewLenses.test_arch_requires_confirmed_rules",
1245:      "code_undeclared": true,
1246:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1247:      "expect_code": null,
1248:      "expect_exit": 0,
1249:      "id": "AC-19",
1250:      "kind": "command",
1251:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1252:      "scope": "ac"
1253:    },
1254:    {
1255:      "actual_code": null,
1256:      "actual_exit": 0,
1257:      "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth",
1258:      "code_undeclared": true,
1259:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1260:      "expect_code": null,
1261:      "expect_exit": 0,
1262:      "id": "AC-20",
1263:      "kind": "command",
1264:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1265:      "scope": "ac"
1266:    },
1267:    {
1268:      "actual_code": null,
1269:      "actual_exit": 0,
1270:      "cmd": "{python} -m unittest 
tests.test_review_report.ReviewReport.test_derived_view_regenerates_identically",
1271:      "code_undeclared": true,
1272:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1273:      "expect_code": null,
1274:      "expect_exit": 0,
1275:      "id": "AC-21",
1276:      "kind": "command",
1277:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1278:      "scope": "ac"
1279:    },
1280:    {
1281:      "ac": "AC-184",
1282:      "actual_code": null,
1283:      "actual_exit": 0,
1284:      "cmd": "{python} -m unittest 
1285:tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
1286:      "code_undeclared": true,
1287:      "executed": true,
1288:      "expect_code": null,
1289:      "expect_exit": 0,
1290:      "id": "AC-184/c1",
1291:      "kind": "case",
1292:      "ok": true,
1293:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1294:      "scope": "ac"
1295:    },
1296:    {
1297:      "ac": "AC-184",
1298:      "actual_code": null,
1299:      "actual_exit": 0,
1300:      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_arch_rejects_unsupported_escalation",
1301:      "code_undeclared": true,
1302:      "executed": true,
1303:      "expect_code": null,
1304:      "expect_exit": 0,
1305:      "id": "AC-184/c2",
1306:      "kind": "case",
1307:      "ok": true,
1308:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1309:      "scope": "ac"
1310:    },
1311:    {
1312:      "ac": "AC-184",
1313:      "actual_code": null,
1314:      "actual_exit": 0,
1315:      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_code_review_not_required_five_guards",
1316:      "code_undeclared": true,
1317:      "executed": true,
1318:      "expect_code": null,
1319:      "expect_exit": 0,
1320:      "id": "AC-184/c3",
1321:      "kind": "case",
1322:      "ok": true,
1323:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1324:      "scope": "ac"
1325:    },
1326:    {
1327:      "ac": "AC-184",
1328:      "actual_code": null,
1329:      "actual_exit": 0,
1330:      "cmd": "{python} -m unittest tests.test_arch_rubric.ArchRubric.test_overlapping_libraries_and_p1_triggers",
1331:      "code_undeclared": true,
1332:      "executed": true,
1333:      "expect_code": null,
1334:      "expect_exit": 0,
1335:      "id": "AC-184/c4",
1336:      "kind": "case",
1337:      "ok": true,
1338:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1339:      "scope": "ac"
1340:    },
1341:    {
1342:      "ac": "AC-184",
1343:      "actual_code": null,
1344:      "actual_exit": 0,
1345:      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_unprotected_concurrent_write_is_p0_or_p1",
1346:      "code_undeclared": true,
1347:      "executed": true,
1348:      "expect_code": null,
1349:      "expect_exit": 0,
1350:      "id": "AC-184/c5",
1351:      "kind": "case",
1352:      "ok": true,
1353:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1354:      "scope": "ac"
1355:    },
1356:    {
1357:      "ac": "AC-185",
1358:      "actual_code": null,
1359:      "actual_exit": 0,
1360:      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_reproducible_bundle_and_locator",
1361:      "code_undeclared": true,
1362:      "executed": true,
1363:      "expect_code": null,
1364:      "expect_exit": 0,
1365:      "id": "AC-185/c1",
1366:      "kind": "case",
1367:      "ok": true,
1368:      "output_sha256": "0368ec9e3898f600001a6de6c11f6a44de5daa229b18503183060fde7fdbf5a3",
1369:      "scope": "ac"
1370:    },
1371:    {
1372:      "ac": "AC-185",
1373:      "actual_code": null,
1374:      "actual_exit": 0,
1375:      "cmd": "{python} -m unittest tests.test_code_bundle.CodeBundle.test_changed_reviewed_byte_is_stale",
1376:      "code_undeclared": true,
1377:      "executed": true,
1378:      "expect_code": null,
1379:      "expect_exit": 0,
1380:      "id": "AC-185/c2",
1381:      "kind": "case",
1382:      "ok": true,
1383:      "output_sha256": "c7236f91273db111e3542bf031d349b104e835db384d7853a7e2a14df1d028a2",
1384:      "scope": "ac"
1385:    },
1386:    {
1387:      "actual_code": null,
1388:      "actual_exit": 0,
1389:      "cmd": "{python} -m codist.review check reviews/RV-0007 --blast",
1390:      "code_undeclared": true,
1391:      "content_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
1392:      "expect_code": null,
1393:      "expect_exit": 0,
1394:      "id": "AC-23",
1395:      "kind": "command",
1396:      "output_sha256": "c61c726bc10a72bab05d70b7fe7f7640328d4fc630cecbac740d8eef4797aecd",
1397:      "scope": "ac"
1398:    },
1399:    {
1400:      "ac": "AC-186",
1401:      "actual_code": null,
1402:      "actual_exit": 0,
1403:      "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
1404:      "code_undeclared": true,
1405:      "executed": true,
1406:      "expect_code": null,
1407:      "expect_exit": 0,
1408:      "id": "AC-186/c1",
1409:      "kind": "case",
1410:      "ok": true,
1411:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1412:      "scope": "ac"
1413:    },
1414:    {
1415:      "ac": "AC-186",
1416:      "actual_code": null,
1417:      "actual_exit": 0,
1418:      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_code_context_excludes_unrelated_tasks",
1419:      "code_undeclared": true,
1420:      "executed": true,
1421:      "expect_code": null,
1422:      "expect_exit": 0,
1423:      "id": "AC-186/c2",
1424:      "kind": "case",
1425:      "ok": true,
1426:      "output_sha256": "0c9b2c37f0bbb2a81ce86591c670e7dfa08ba26ac250cef6fe400605ad6b84aa",
1427:      "scope": "ac"
1428:    },
1429:    {
1430:      "ac": "AC-186",
1431:      "actual_code": null,
1432:      "actual_exit": 0,
1433:      "cmd": "{python} -m unittest 
1434:tests.test_worker_entry.WorkerEntry.test_code_slice_includes_linked_requirements_and_module_constraints",
1435:      "code_undeclared": true,
1436:      "executed": true,
1437:      "expect_code": null,
1438:      "expect_exit": 0,
1439:      "id": "AC-186/c3",
1440:      "kind": "case",
1441:      "ok": true,
1442:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1443:      "scope": "ac"
1444:    },
1445:    {
1446:      "ac": "AC-187",
1447:      "actual_code": null,
1448:      "actual_exit": 0,
1449:      "cmd": "{python} -m unittest 
1450:tests.test_worker_entry.WorkerEntry.test_legitimate_workspace_edits_without_allowlist",
1451:      "code_undeclared": true,
1452:      "executed": true,
1453:      "expect_code": null,
1454:      "expect_exit": 0,
1455:      "id": "AC-187/c1",
1456:      "kind": "case",
1457:      "ok": true,
1458:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1459:      "scope": "ac"
1460:    },
1461:    {
1462:      "ac": "AC-187",
1463:      "actual_code": null,
1464:      "actual_exit": 0,
1465:      "cmd": "{python} -m unittest 
tests.test_worker_entry.WorkerEntry.test_denylist_breach_is_detected_and_audited",
1466:      "code_undeclared": true,
1467:      "executed": true,
1468:      "expect_code": null,
1469:      "expect_exit": 0,
1470:      "id": "AC-187/c2",
1471:      "kind": "case",
1472:      "ok": true,
1473:      "output_sha256": "deea3905fd45967e060de5aff5877b6e2dbb73c9e967106af9691db3717391ac",
1474:      "scope": "ac"
1475:    },
1476:    {
1477:      "ac": "AC-188",
1478:      "actual_code": null,
1479:      "actual_exit": 0,
1480:      "cmd": "{python} -m unittest 
tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
1481:      "code_undeclared": true,
1482:      "executed": true,
1483:      "expect_code": null,
1484:      "expect_exit": 0,
1485:      "id": "AC-188/c1",
1486:      "kind": "case",
1487:      "ok": true,
1488:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1489:      "scope": "ac"
1490:    },
1491:    {
1492:      "ac": "AC-188",
1493:      "actual_code": null,
1494:      "actual_exit": 0,
1495:      "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes",
1496:      "code_undeclared": true,
1497:      "executed": true,
1498:      "expect_code": null,
1499:      "expect_exit": 0,
1500:      "id": "AC-188/c2",
1501:      "kind": "case",
1502:      "ok": true,
1503:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1504:      "scope": "ac"
1505:    },
1506:    {
1507:      "ac": "AC-189",
1508:      "actual_code": null,
1509:      "actual_exit": 0,
1510:      "cmd": "{python} -m unittest 
1511:tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
1512:      "code_undeclared": true,
1513:      "executed": true,
1514:      "expect_code": null,
1515:      "expect_exit": 0,
1516:      "id": "AC-189/c1",
1517:      "kind": "case",
1518:      "ok": true,
1519:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1520:      "scope": "ac"
1521:    },
1522:    {
1523:      "ac": "AC-189",
1524:      "actual_code": null,
1525:      "actual_exit": 0,
1526:      "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_no_callback_does_not_block",
1527:      "code_undeclared": true,
1528:      "executed": true,
1529:      "expect_code": null,
1530:      "expect_exit": 0,
1531:      "id": "AC-189/c2",
1532:      "kind": "case",
1533:      "ok": true,
1534:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1535:      "scope": "ac"
1536:    },
1537:    {
1538:      "ac": "AC-190",
1539:      "actual_code": null,
1540:      "actual_exit": 0,
1541:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
1542:      "code_undeclared": true,
1543:      "executed": true,
1544:      "expect_code": null,
1545:      "expect_exit": 0,
1546:      "id": "AC-190/c1",
1547:      "kind": "case",
1548:      "ok": true,
1549:      "output_sha256": "7ff620158d26432b8f22c861d62142e2946c6b99c36584f6ecdb5fe673a2739a",
1550:      "scope": "ac"
1551:    },
1552:    {
1553:      "ac": "AC-190",
1554:      "actual_code": null,
1555:      "actual_exit": 0,
1556:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers",
1557:      "code_undeclared": true,
1558:      "executed": true,
1559:      "expect_code": null,
1560:      "expect_exit": 0,
1561:      "id": "AC-190/c2",
1562:      "kind": "case",
1563:      "ok": true,
1564:      "output_sha256": "445f66d3021f7a871d346d12a75543268d1c776e03441a50e8d71af6ba073e60",
1565:      "scope": "ac"
1566:    },
1567:    {
1568:      "ac": "AC-190",
1569:      "actual_code": null,
1570:      "actual_exit": 0,
1571:      "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_dispatch_inlines_l1_and_only_active_l2",
1572:      "code_undeclared": true,
1573:      "executed": true,
1574:      "expect_code": null,
1575:      "expect_exit": 0,
1576:      "id": "AC-190/c3",
1577:      "kind": "case",
1578:      "ok": true,
1579:      "output_sha256": "09790e099aa93c580f6d40194d510858928e023578971c7b582bacf5dafb1b49",
1580:      "scope": "ac"
1581:    },
1582:    {
1583:      "ac": "AC-191",
1584:      "actual_code": null,
1585:      "actual_exit": 0,
1586:      "cmd": "{python} -m unittest 
1587:tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
1588:      "code_undeclared": true,
1589:      "executed": true,
1590:      "expect_code": null,
1591:      "expect_exit": 0,
1592:      "id": "AC-191/c1",
1593:      "kind": "case",
1594:      "ok": true,
1595:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1596:      "scope": "ac"
1597:    },
1598:    {
1599:      "ac": "AC-191",
1600:      "actual_code": null,
1601:      "actual_exit": 0,
1602:      "cmd": "{python} -m unittest 
tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint",
1603:      "code_undeclared": true,
1604:      "executed": true,
1605:      "expect_code": null,
1606:      "expect_exit": 0,
1607:      "id": "AC-191/c2",
1608:      "kind": "case",
1609:      "ok": true,
1610:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1611:      "scope": "ac"
1612:    },
1613:    {
1614:      "ac": "AC-192",
1615:      "actual_code": null,
1616:      "actual_exit": 0,
1617:      "cmd": "{python} -m unittest 
tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema",
1618:      "code_undeclared": true,
1619:      "executed": true,
1620:      "expect_code": null,
1621:      "expect_exit": 0,
1622:      "id": "AC-192/c1",
1623:      "kind": "case",
1624:      "ok": true,
1625:      "output_sha256": "4a5998ea8ae16d2b7ccd65b955fc77884ba31301388cdc8612b18854438f3b7e",
1626:      "scope": "ac"
1627:    },
1628:    {
1629:      "ac": "AC-192",
1630:      "actual_code": null,
1631:      "actual_exit": 0,
1632:      "cmd": "{python} -m unittest 
1633:tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve",
1634:      "code_undeclared": true,
1635:      "executed": true,
1636:      "expect_code": null,
1637:      "expect_exit": 0,
1638:      "id": "AC-192/c2",
1639:      "kind": "case",
1640:      "ok": true,
1641:      "output_sha256": "e5223d90bfca1c0e703389a16298b2cae6a63af6870c18b3e3c679656228a8cd",
1642:      "scope": "ac"
1643:    },
1644:    {
1645:      "ac": "AC-193",
1646:      "actual_code": null,
1647:      "actual_exit": 0,
1648:      "cmd": "{python} -m unittest 
1649:tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
1650:      "code_undeclared": true,
1651:      "executed": true,
1652:      "expect_code": null,
1653:      "expect_exit": 0,
1654:      "id": "AC-193/c1",
1655:      "kind": "case",
1656:      "ok": true,
1657:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1658:      "scope": "ac"
1659:    },
1660:    {
1661:      "ac": "AC-193",
1662:      "actual_code": null,
1663:      "actual_exit": 0,
1664:      "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction",
1665:      "code_undeclared": true,
1666:      "executed": true,
1667:      "expect_code": null,
1668:      "expect_exit": 0,
1669:      "id": "AC-193/c2",
1670:      "kind": "case",
1671:      "ok": true,
1672:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1673:      "scope": "ac"
1674:    },
1675:    {
1676:      "ac": "AC-193",
1677:      "actual_code": null,
1678:      "actual_exit": 0,
1679:      "cmd": "{python} -m unittest 
1680:tests.test_agents_config.AgentsConfig.test_configured_review_limit_blocks_next_run_before_channel",
1681:      "code_undeclared": true,
1682:      "executed": true,
1683:      "expect_code": null,
1684:      "expect_exit": 0,
1685:      "id": "AC-193/c3",
1686:      "kind": "case",
1687:      "ok": true,
1688:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1689:      "scope": "ac"
1690:    },
1691:    {
1692:      "ac": "AC-193",
1693:      "actual_code": null,
1694:      "actual_exit": 0,
1695:      "cmd": "{python} -m unittest 
tests.test_agents_config.AgentsConfig.test_rejects_zero_and_negative_review_limits",
1696:      "code_undeclared": true,
1697:      "executed": true,
1698:      "expect_code": null,
1699:      "expect_exit": 0,
1700:      "id": "AC-193/c4",
1701:      "kind": "case",
1702:      "ok": true,
1703:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1704:      "scope": "ac"
1705:    },
1706:    {
1707:      "ac": "AC-193",
1708:      "actual_code": null,
1709:      "actual_exit": 0,
1710:      "cmd": "{python} -m unittest 
1711:tests.test_agents_config.AgentsConfig.test_config_cli_resolves_current_to_project_root_from_other_cwd",
1712:      "code_undeclared": true,
1713:      "executed": true,
1714:      "expect_code": null,
1715:      "expect_exit": 0,
1716:      "id": "AC-193/c5",
1717:      "kind": "case",
1718:      "ok": true,
1719:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1720:      "scope": "ac"
1721:    },
1722:    {
1723:      "ac": "AC-193",
1724:      "actual_code": null,
1725:      "actual_exit": 0,
1726:      "cmd": "{python} -m unittest 
1727:tests.test_agents_config.AgentsConfig.test_legacy_layout_readonly_unchanged_after_write",
1728:      "code_undeclared": true,
1729:      "executed": true,
1730:      "expect_code": null,
1731:      "expect_exit": 0,
1732:      "id": "AC-193/c6",
1733:      "kind": "case",
1734:      "ok": true,
1735:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1736:      "scope": "ac"
1737:    },
1738:    {
1739:      "ac": "AC-194",
1740:      "actual_code": null,
1741:      "actual_exit": 0,
1742:      "cmd": "{python} -m unittest 
1743:tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
1744:      "code_undeclared": true,
1745:      "executed": true,
1746:      "expect_code": null,
1747:      "expect_exit": 0,
1748:      "id": "AC-194/c1",
1749:      "kind": "case",
1750:      "ok": true,
1751:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1752:      "scope": "ac"
1753:    },
1754:    {
1755:      "ac": "AC-194",
1756:      "actual_code": null,
1757:      "actual_exit": 0,
1758:      "cmd": "{python} -m unittest 
1759:tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff",
1760:      "code_undeclared": true,
1761:      "executed": true,
1762:      "expect_code": null,
1763:      "expect_exit": 0,
1764:      "id": "AC-194/c2",
1765:      "kind": "case",
1766:      "ok": true,
1767:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1768:      "scope": "ac"
1769:    },
1770:    {
1771:      "ac": "AC-194",
1772:      "actual_code": null,
1773:      "actual_exit": 0,
1774:      "cmd": "{python} -m unittest 
1775:tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state",
1776:      "code_undeclared": true,
1777:      "executed": true,
1778:      "expect_code": null,
1779:      "expect_exit": 0,
1780:      "id": "AC-194/c3",
1781:      "kind": "case",
1782:      "ok": true,
1783:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1784:      "scope": "ac"
1785:    },
1786:    {
1787:      "actual_code": null,
1788:      "actual_exit": 0,
1789:      "cmd": "{python} -m unittest 
1790:tests.test_review_report.ReviewReport.test_block_codes_code_only_allowlist_and_history_compat",
1791:      "code_undeclared": true,
1792:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1793:      "expect_code": null,
1794:      "expect_exit": 0,
1795:      "id": "AC-24",
1796:      "kind": "command",
1797:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1798:      "scope": "ac"
1799:    },
1800:    {
1801:      "actual_code": null,
1802:      "actual_exit": 0,
1803:      "cmd": "{python} -m unittest 
1804:tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts",
1805:      "code_undeclared": true,
1806:      "content_sha256": "6798c27d65e4abe2c507da4b625065413a071f66f6a185a233b96630bafdfa18",
1807:      "expect_code": null,
1808:      "expect_exit": 0,
1809:      "id": "AC-25",
1810:      "kind": "command",
1811:      "output_sha256": "7ab149b1789ddcd9b755ff1bca55b42bed059e8d5008c289cc39a6e5f7b784b3",
1812:      "scope": "ac"
1813:    }
1814:  ],
1815:  "evidence_digest": "6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7",
1816:  "ledger_seq": 411,
1817:  "milestone": "M8",
1818:  "not_an_event": false,
1819:  "note": "�¼����տڣ��¼���Ȩ�������ļ���ͶӰ��",
1820:  "schema": "codist/closure@1",
1821:  "status": "closed"
1822:}
1823:
1824:exec
1825:"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 
1826:'[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); rg -n '"'"'^'"' docs/teaching/M8.json 
1827:dispatch/RUN11/{receipt.md,codex-r1.md,codex-r2.md,worker-report.md} 2>"'$null; rg -n '"'"'^'"' 
1828:dispatch/RUN11/worker-report.md dispatch/RUN11/receipt.md dispatch/RUN11/codex-r1.md dispatch/RUN11/codex-r2.md; 
rg -n 
1829:'"'^## .*30|3632|394 条|428→459|seq411'"' dispatch/M8/OPS-LOG.md; rg -n '"'^'"' docs/WORKER.md | Select-Object 
-Skip 
1830:179 -First 16; rg --files | rg 'ledger-current|RUN11|R04-review|M8/REPAIR-02' | Select-Object -First 230" in 
F:\codist
1831: exited 1 in 72ms:
1832:����λ�� ��:2 �ַ�: 119
1833:+ ... ; rg -n '^' docs/teaching/M8.json dispatch/RUN11/{receipt.md,codex-r1 ...
1834:+                                                                 ~
1835:�����б���ȱ�ٲ�����
1836:    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
1837:    + FullyQualifiedErrorId : MissingArgument
1838: 
1839:
1840:exec
1841:"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 
1842:'[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); rg -n '"'"'^'"' docs/teaching/M8.json 
1843:dispatch/RUN11/worker-report.md dispatch/RUN11/receipt.md dispatch/RUN11/codex-r1.md dispatch/RUN11/codex-r2.md; 
rg -n 
1844:'"'^## .*30|3632|394 条|428→459|seq411'"' dispatch/M8/OPS-LOG.md; rg -n '"'^'"' docs/WORKER.md | Select-Object 
-Skip 
1845:179 -First 17; rg --files | rg 'ledger-current|RUN11|REPAIR-02' | Select-Object -Last 150" in F:\codist
1846: succeeded in 387ms:
1847:�޷��������͡�������ģʽ��֧�ֺ������͡�
1848:����λ�� ��:2 �ַ�: 1
1849:+ [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); rg -n '^' ...
1850:+ ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
1851:    + CategoryInfo          : InvalidOperation: (:) []��RuntimeException
1852:    + FullyQualifiedErrorId : CannotCreateTypeConstrainedLanguage
1853: 
1854:dispatch/RUN11/codex-r2.md:1:**1. 总结与结论**
1855:dispatch/RUN11/codex-r2.md:2:
1856:dispatch/RUN11/codex-r2.md:3:- **图纸本体：`fail`，不得派工或开工。** `DRW-0001 rev1` 已注册，但 3 条 P1 均未关闭。按原 r1 全范围计数，仍为 **P0=0 / 
P1=3 
1857:/ P2=3 / P3=3**；其中仅归于图纸本体的是 **P0=0 / P1=3 / P2=1 / P3=1**，其余是工具或教学问题。
1858:dispatch/RUN11/codex-r2.md:4:- **回执／证据链：通过“无新增 P0/P1 报告缺陷”的复核。** r2 新增报告项为 **P0=0 / P1=0 / P2=0 / P3=2**。`STATUS: 
1859:blocked` 准确；本结论认可的是如实停机，不是图纸通过。全程只读，未调用会追加日志的 `codist`，未修改文件。
1860:dispatch/RUN11/codex-r2.md:5:
1861:dispatch/RUN11/codex-r2.md:6:**2. 四项复核证据**
1862:dispatch/RUN11/codex-r2.md:7:
1863:dispatch/RUN11/codex-r2.md:8:1. **注册与账本完整性。** 按冻结源码的规则，去掉顶层 `confirmation` 后复算图纸机器块，得到 
1864:`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，与 r1、签名、注册表、快照及账本 seq 5 
一致。快照原始字节的 
1865:SHA-256 用两种方法复算，均为 `43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`。5 条事件的自身哈希、前链和 
1866:`ledger/HEAD.json:1` 全部相合。`run/gates.log:1` 仍为 `list 2 → list 0 → full 2 → full 0`；从首轮原始输出重数为 1 错、3 告警，与 
1867:`run/first-round.json:2` 相符。七个指定文件的最后写入时间均早于 r1；未见 rev2 文件、注册项或签署事件。**证据边界：**r1 没有公布七个文件各自的原始字节摘要，故可确认注册内容、链和日志与 
r1 
1868:记录一致、未见篡改，不能据此证明七个文件逐字节从未变化。
1869:dispatch/RUN11/codex-r2.md:9:2. **诚实性修正成立。** `F:\codist\dispatch\RUN11\worker-report.md:8` 将负例结论限定为静态声明，并点名 
W-17、W-24 
1870:的失配；`F:\codist\dispatch\RUN11\receipt.md:50` 明说 24 条 wiring 负例均未实际运行。`receipt.md:13` 与 `docs/progress.md:14` 均已说明 
ADR 
1871:编号问题记录在图纸正文，`DEC-01` 不承载该决定，与 `drawings/DRW-0001.md:893` 相符。三份记录都保留 r1 的 `fail`，未将命令退出 `0` 
1872:写成评审通过。披露以收据最完整：`receipt.md:42`、`receipt.md:43` 逐项列出九条；`docs/progress.md:5` 给出总数，第 16 行展开三条 P1，并非三份文件都逐项列了九条。
1873:dispatch/RUN11/codex-r2.md:10:3. **卡点定性准确，未见越权。** 三条 P1 的修复都涉及已注册机器块；同版更改内容会触发 
1874:`E_REVISION_REWRITTEN`（`tool/src/codist/drawing_schema.py:715`）。`drawings/DRW-0001.md:3243` 的签署人为 
1875:`supervisor`，授权只覆盖此工作区、此图纸、此 rev1 的 `confirmation`。第三次门禁先报缺签，第四次才注册成功。现有授权不能沿用到 rev2；正确下一步是由操作员决定升版及签署安排，修复后重新评审。
1876:dispatch/RUN11/codex-r2.md:11:4. **注册通过不等于开工许可。** `ledger/current.jsonl:5` 的末事件是 `drawing.validated`，没有 
1877:`drawing.activated`。`reviews/DRW-0001.rev1.placeholder.json:9` 明记独立终审债务，`dispatch/DRW-0001/dry-run.md:3` 
1878:明记这是作者自核，不是独立干跑。回执如实记录了这三项事实，因此回执可以通过本次复核，图纸仍然不能放行。
1879:dispatch/RUN11/codex-r2.md:12:
1880:dispatch/RUN11/codex-r2.md:13:**3. Findings**
1881:dispatch/RUN11/codex-r2.md:14:
1882:dispatch/RUN11/codex-r2.md:15:| 级别／状态 | 逐项结论与证据 |
1883:dispatch/RUN11/codex-r2.md:16:|---|---|
1884:dispatch/RUN11/codex-r2.md:17:| P1 · 未关闭 | **负例命令不能证明所填拒绝码。** W-17 写退出 `4`，冻结 CLI 的锁忙分支退 `2`，目录名也不能制造真实持锁；W-24 
声称拒绝非法 
1885:SQL，命令却未提交 SQL。`drawings/DRW-0001.md:569`、`drawings/DRW-0001.md:674`、`tool/src/codist/ledger.py:98`。这是 r1 的一条组合 
1886:finding，不重复计数。 |
1887:dispatch/RUN11/codex-r2.md:18:| P1 · 未关闭 | **18 个负例根目录没有准备责任。** 复数得到 19 个不同 `--root`，图纸只明确交付 
1888:`tests/fixtures/m1_ledger`。未区分故意不存在的目录与必须预置损坏内容的目录。`drawings/DRW-0001.md:2710`。 |
1889:dispatch/RUN11/codex-r2.md:19:| P1 · 未关闭 | **T08 的红灯没有合法改绿路径。** T08 要求观察 `ledger#cmd_view` 失败，却明禁修改 T07 已交付的 CLI 
1890:核心。`drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160`。 |
1891:dispatch/RUN11/codex-r2.md:20:| P2 · 未关闭 | EP-04、EP-05 复用下层单测，不能证明经过新 CLI；两条 `W_E2E_COVERS_DECLARED` 
1892:仍在。`drawings/DRW-0001.md:271`、`run/calls/04-full-signed.out.txt:1`。 |
1893:dispatch/RUN11/codex-r2.md:21:| P2 · 未关闭 | ADR 
1894:两位／三位编号合同冲突，同版诊断却提示上游升版；省略可选字段只解除了本次注册阻断。`run/calls/01-list.out.txt:1`、`docs/progress.md:14`。 |
1895:dispatch/RUN11/codex-r2.md:22:| P2 · 未关闭 | 缺签提示允许 `supervisor` 代签，修复示例却只示范 
1896:`operator`；这是教学缺陷，不是本轮代签违规。`run/calls/03-full-unsigned.out.txt:7`。 |
1897:dispatch/RUN11/codex-r2.md:23:| P3 · 未关闭 | M8 
教学小节仍漏述首次注册检查干跑记录中哈希前八位的规则。`F:\codist\dispatch\RUN11\codex-r1.md:30`。 |
1898:dispatch/RUN11/codex-r2.md:24:| P3 · 未关闭 | `E_TECH_SUBSET` 
1899:教学仍缺完整字符串、简称提取和显式列表的边界示例。`F:\codist\dispatch\RUN11\codex-r1.md:31`。 |
1900:dispatch/RUN11/codex-r2.md:25:| P3 · 部分关闭 | `DEC-01` 错引在报告／收据层已纠正，但不可变图纸正文仍写“正文与 `DEC-01`”。留待 rev2 改正文，不应回写 
1901:rev1。`drawings/DRW-0001.md:31`。 |
1902:dispatch/RUN11/codex-r2.md:26:| P3 · r2 新增 | `F:\codist\dispatch\RUN11\worker-report.md:14` 在“待 r2 落盘”前已写“r2 
1903:核验……无虚假声称”，而 `receipt.md:46` 正确写为待执行。未伪报 r1 通过，也未导致放行，但施工方不应预写独立复核结论。 |
1904:dispatch/RUN11/codex-r2.md:27:| P3 · r2 新增 | `F:\codist\dispatch\RUN11\worker-report.md:11` 写“3 
1905:处教学/工具缺口”，随后编号至④。前三条是工具／教学问题，第四条是流程顺序建议；应分列，避免统计歧义。 |
1906:dispatch/RUN11/codex-r1.md:1:**1. 总结与结论**
1907:dispatch/RUN11/codex-r1.md:2:
1908:dispatch/RUN11/codex-r1.md:3:`verdict: fail`　｜　`P0: 0`　`P1: 3`　`P2: 3`　`P3: 3`
1909:dispatch/RUN11/codex-r1.md:4:
1910:dispatch/RUN11/codex-r1.md:5:**注册、计数、哈希和本次代签均核对通过；不通过的是图纸的施工判据。** 26 个 PRD case 
1911:没有少，也没有把未跑的测试报成已跑。但至少两条接线负例不能按所写命令证明所写断言，18 个负例夹具目录没有明确的准备责任，且 T08 的红灯没有任务可以合法改绿。因此不能接受施工报告中“每条边真实返回所填拒绝码”的结论。这个 
1912:`fail` 不否定已经发生的 `drawing.validated`，也不是派工前终审。
1913:dispatch/RUN11/codex-r1.md:6:
1914:dispatch/RUN11/codex-r1.md:7:本次仅做只读解析、源码对照和哈希复算；关键计数经两种独立解析方法交叉核对。未修改文件，未重跑 `codist` 注册门，未执行图纸中的测试、入口或接线命令。
1915:dispatch/RUN11/codex-r1.md:8:
1916:dispatch/RUN11/codex-r1.md:9:**2. 四项核查**
1917:dispatch/RUN11/codex-r1.md:10:
1918:dispatch/RUN11/codex-r1.md:11:| 维度 | 核对结果与证据 |
1919:dispatch/RUN11/codex-r1.md:12:|---|---|
1920:dispatch/RUN11/codex-r1.md:13:| **① 图纸忠实性** | `docs/plan.milestones.json:112` 的 M1 恰为 
`REQ-01`–`REQ-09`、`REQ-101`；从 
1921:`prd/PRD-0001.rev1.json` 按这些 REQ 反查，恰得 `AC-01`–`AC-09`、`AC-101`、`AC-106`–`AC-108`，与 `drawings/DRW-0001.md:7` 及任务 
1922:`traces` 双向一致。13 个 AC 均由一个任务整领；26/26 个 case 的 `cmd` 和 `expect_exit` 在所属任务的 green 步逐字匹配，并绑定 `expected` 与 
1923:`done_when.evidence`。8 个任务均先 red（期望 1）后 green（期望 0）。24 条 wiring 有 24 条不同的负例命令、13 
1924:种码，**不是单一码灌水，但也不等于逐边正确**。`dispatch/DRW-0001/dry-run.md:3` 明示为作者自核；`reviews/DRW-0001.rev1.placeholder.json:7` 
1925:绑定同一完整哈希并明确是评审债务。两者均未冒称独立干跑、终审通过或开工许可。 |
1926:dispatch/RUN11/codex-r1.md:14:| **② 证据链一致性** | `run/gates.log:1` 与 `run/calls/` 四份输出顺序一致：`list 2 → list 0 → full 
2 → 
1927:full 0`，共 **4 次、2 次非零**。从 `run/calls/01-list.out.txt:1` 按诊断行独立计数：`E_ARCH_STALE: 1`、`W_E2E_COVERS_DECLARED: 
1928:2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`，**total=4，不是 4 个阻断错误**；与 `run/first-round.json:2` 及 
`tool/src/codist/teaching.py:187` 
1929:的 `[EW]_[A-Z0-9_]+`、计数求和规则一致。图纸及快照复得 **8 任务、42 步（8 red／34 green）、17 交付物、34 条 machine 断言、10 REQ、13 AC、26 case、6 
入口、24 
1930:接线、9 模块**，与 `docs/progress.md:8`、`F:\codist\dispatch\RUN11\worker-report.md:5` 
1931:所列数字无冲突。`F:\codist\dispatch\RUN11\receipt.md:26` 列出更新旧干跑记录以绑定本稿；同文件第 34 行列出校验器同步更新 
1932:`ledger/HEAD.json`，两项均未漏报。旧稿具体字节不在本次证据内，不把回执对旧稿的描述当作独立复算。 |
1933:dispatch/RUN11/codex-r1.md:15:| **③ M8 教学缺口** | 所报三项均成立，但有两个限定：`docs/WORKER.md:128` **已写**完整哈希与时间绑定，漏掉的是 M8 
1934:小节里的**首次注册前八位判据**；`E_TECH_SUBSET` 除句首名字提取外，还接受**完整选型字符串匹配**。ADR 同版误报有首轮输出及源码双重支持。另发现缺签提示只示范 
1935:`operator`，容易把代理签署教成亲签。相反，`plugins/codist/skills/codist-drawing/SKILL.md:109` 已明确写出“码在闭集不等于该边会返回它”，第 113 行也要求核实 
1936:`covers`；本轮的接线问题不能归因于教学完全没写。 |
1937:dispatch/RUN11/codex-r1.md:16:| **④ 代签授权** | `drawings/DRW-0001.md:3243` 的 `by` 为 `supervisor`，`at` 为 
**2026-11-24 
1938:16:34:30 +08:00**，`capability_ref` 解码后与题给授权原文逐字相同，包括路径、空格和句末标点。`run/calls/03-full-unsigned.out.txt:7` 先报 
1939:`E_CONFIRMATION_MISSING`；第 4 次 `full` 才成功。`ledger/current.jsonl:5` 注册于 **16:34:30.393 +08:00**，与签署时间同秒。所审账本中 
RUN11 
1940:只新增该图 rev1 的验证事件；未发现本轮给其他制品代签或使用 `by: "operator"`。历史 ARCH 签名属于更早的 seq 3，不是本轮代签。 |
1941:dispatch/RUN11/codex-r1.md:17:
1942:dispatch/RUN11/codex-r1.md:18:**哈希复算：**按 `tool/src/codist/declarations.py:110` 去掉顶层 `confirmation` 后规范化，所得 
1943:`drawing_hash` 为 
1944:`13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，与签名、干跑、占位、`drawings/REGISTRY.json:1`、快照、账本 seq 
5 
1945:和两份报告一致。`drawings/DRW-0001.rev1.json` 的**原始字节** SHA-256 为 
1946:`43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`，等于 seq 5 的 `json_hash`。PRD、ARCH 的内容 pin 
1947:也分别与注册事实相符；账本 5 条事件的自身哈希、前链及 `ledger/HEAD.json:1` 均相合。
1948:dispatch/RUN11/codex-r1.md:19:
1949:dispatch/RUN11/codex-r1.md:20:**3. Findings**
1950:dispatch/RUN11/codex-r1.md:21:
1951:dispatch/RUN11/codex-r1.md:22:| severity | locus | detail | fix |
1952:dispatch/RUN11/codex-r1.md:23:|---|---|---|---|
1953:dispatch/RUN11/codex-r1.md:24:| **P1** | `drawings/DRW-0001.md:560`、`drawings/DRW-0001.md:665` | **负例与命令不相符。** 
W-17 
1954:预期锁忙 `E_LEDGER_BUSY` 退出 **4**，冻结 CLI 的 `LedgerBusy` 分支明确退出 **2**（`tool/src/codist/ledger.py:98`）；名为 
`locked_ledger` 
1955:的目录也不能代替实际持有 OS 锁的另一写者。W-24 声称拒绝 `UPDATE`／多语句，但命令只传 `view --tier 1 --root …`，该入口只接收 tier 和 
1956:root（`tool/src/codist/ledger.py:76`），没有提交所称查询。这不是测试未跑导致的未知，而是按所写步骤不能证明所述行为。 | W-17 明确退出码合同，并由隔离夹具真实持锁；W-24 
1957:经实际查询接口提交非法语句，断言拒绝及无副作用。把报告里的“真实返回”改为证据实际支持的表述。 |
1958:dispatch/RUN11/codex-r1.md:25:| **P1** | `drawings/DRW-0001.md:2710` | 负例命令引用 **19 个**不同的 `--root` 目录，任务只声明创建 
1959:`tests/fixtures/m1_ledger`。其余 **18 个**没有明确的准备者或生成步骤。故意缺失的场景可以不建目录，但坏封套、超限 
1960:payload、损坏链等需要构造内容；仅换目录名可能先命中“账本不存在”，根本到不了目标分支。 | 给负例指定准备任务或统一夹具生成器，区分“故意不存在”和“存在但损坏”，并说明重置、持锁与清理条件。 |
1961:dispatch/RUN11/codex-r1.md:26:| **P1** | `drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160` | **T08 
1962:的红灯没有可执行的改绿路径。** T07 已拥有并交付 `ledger#cmd_view`；T08 却要求先观察该实现尚不能拒绝 UPDATE／多语句，再直接运行应绿的 AC-08。T08 只声明创建测试文件，且明禁修改 
T07 的 
1963:CLI 核心。若 T07 已实现该行为，指定 red 不应红；若未实现，T08 无权修复。 | 将 red、查询实现和首次 green 放在同一有实现权限的任务，后续集成只复验；保留 AC-08 单一归属及两个原始 case。 
|
1964:dispatch/RUN11/codex-r1.md:27:| **P2** | `drawings/DRW-0001.md:271`、`drawings/DRW-0001.md:291` | EP-04、EP-05 的 
1965:`e2e.covers` 复用 T05、T06 **在 CLI 由 T07 创建前就必须通过**的下层测试。同一命令在 T08 再绿，不能据此推出它经过了新 CLI。两条 `W_E2E_COVERS_DECLARED` 
1966:被诚实保留，但覆盖关系仍未证明。 | 保留下层 AC 测试；在 T07 之后新增隔离的 CLI 集成测试，实际调用 rotate／recover 并检查状态差异。 |
1967:dispatch/RUN11/codex-r1.md:28:| **P2** | 
1968:`tool/src/codist/drawing_schema.py:76`、`tool/src/codist/slice_digest.py:239`、`run/calls/01-list.out.txt:1` | 图纸 
ADR 
1969:强制三位，而 `arch/ARCH-0001.md:1588` 起使用两位 `ADR-01`–`ADR-05`。切片按字符串精确查找，订阅缺项即不能证明等价；首轮实际显示 **rev1 对 rev1**，下一行 `fix` 
1970:却称“ARCH 已升版”。最终省略可选字段解决了注册阻断，没有解决编号合同冲突。 | 统一编号或定义显式兼容映射；诊断区分“订阅不存在”与“上游升版”。不要建议对同一 rev 盲目重钉。 |
1971:dispatch/RUN11/codex-r1.md:29:| **P2** | `docs/DRAWING-CODES.md:143`、`run/calls/03-full-unsigned.out.txt:7` | 
1972:**额外教学缺口：**缺签诊断承认 supervisor 可代签，但紧随的修复示例只教填 `by:"operator"`。而 `tool/src/codist/drawing_schema.py:742` 对 
supervisor 
1973:只检查授权引用非空，机器通过不等于授权逐字、对象和范围合规。**本轮签名本身合规。** | 缺签提示分列本人签署与有明确授权的代理签署；提示代理人核对对象、revision、时区及授权原文，不得照抄 operator 身份。 |
1974:dispatch/RUN11/codex-r1.md:30:| **P3** | `docs/WORKER.md:179`、`tool/src/codist/drawing_relations.py:295` | M8 
1975:小节列了结论、清单、处置表，却没说首次注册时还检查记录文本是否包含当前 `drawing_hash` 前八位，比较不区分大小写。不是整份手册都没讲哈希。 | 在 M8 小节交叉引用第 128 行，并建议始终写完整哈希。 |
1976:dispatch/RUN11/codex-r1.md:31:| **P3** | `docs/DRAWING-CODES.md:486`、`tool/src/codist/drawing_checks.py:1235` | 
1977:`E_TECH_SUBSET` 的公开说明没有写清提取边界：完整字符串可匹配；提取简称时只认句首拉丁名字和显式分隔列表，空格后的说明文字不会自动成为已选库名。 | 增加完整字符串、显式列表、空格后说明文字各一例。 |
1978:dispatch/RUN11/codex-r1.md:32:| **P3** | 
1979:`drawings/DRW-0001.md:31`、`drawings/DRW-0001.md:893`、`F:\codist\dispatch\RUN11\receipt.md:13` | 图纸正文和回执均称 ADR 
1980:不兼容的处理保留在“正文与 `DEC-01`”；实际只有正文记录了这项处理。`DEC-01` 决定的是 `--root`、高水位常量及延后配置解析，不是 ADR 编号。 | 
1981:更正交叉引用；若需机器可追溯，后续升版时另设专属决定，不要改写已注册 rev1。 |
1982:dispatch/RUN11/receipt.md:1:# RUN11 派工收据（receipt）
1983:dispatch/RUN11/receipt.md:2:
1984:dispatch/RUN11/receipt.md:3:- **工作区**：`E:\codist_run11`
1985:dispatch/RUN11/receipt.md:4:- **模型变量**：Gemini 4 Neon (High)（派工标 `gemini-4-neon-high`，agy 通道）
1986:dispatch/RUN11/receipt.md:5:- **工具与教学**：M8 HEAD（沙箱冻结 
`E:\codist_run11\tool\src\codist\`、`E:\codist_run11\plugins\codist
1987:\skills\`、`E:\codist_run11\docs\DRAWING-CODES.md`、`E:\codist_run11\docs\WORKER.md`）
1988:dispatch/RUN11/receipt.md:6:- **目标制品**：`E:\codist_run11\drawings\DRW-0001.md`（`codist/drawing@7`，`DRW-0001` rev1）
1989:dispatch/RUN11/receipt.md:7:
1990:dispatch/RUN11/receipt.md:8:## 1. 门禁与验证命令逐条证据
1991:dispatch/RUN11/receipt.md:9:
1992:dispatch/RUN11/receipt.md:10:| 序号 | 命令 | 退出码 | 输出存盘 | 摘要 |
1993:dispatch/RUN11/receipt.md:11:|---|---|---|---|---|
1994:dispatch/RUN11/receipt.md:12:| 1 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `2` 
| 
1995:`E:\codist_run11\run\calls\01-list.out.txt` | 首轮共 4 条码：阻断 `E_ARCH_STALE`×1（`architecture.adr` 三位 `ADR-001` vs 
1996:`ARCH-0001` 两位 `ADR-01`–`ADR-05` 切片查找不命中）+ 非阻断告警 `W_E2E_COVERS_DECLARED`×2、`W_ARTIFACT_UNUSED_EXEMPT`×1 |
1997:dispatch/RUN11/receipt.md:13:| 2 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `0` 
| 
1998:`E:\codist_run11\run\calls\02-list.out.txt` | 省略可选 `architecture.adr`（改在图纸正文第 4 节说明；注：`DEC-01` 仅涉 `--root` 
1999:与高水位常量）并同步更新占位与干跑记录 hash 后通过；保留 3 条非阻断告警 |
2000:dispatch/RUN11/receipt.md:14:| 3 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `2` | 
2001:`E:\codist_run11\run\calls\03-full-unsigned.out.txt` | 未签前先跑 `full`，仅报 `E_CONFIRMATION_MISSING`×1（及 3 
2002:条非阻断告警），符合「报缺失后再补签」授权规则 |
2003:dispatch/RUN11/receipt.md:15:| 4 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `0` | 
2004:`E:\codist_run11\run\calls\04-full-signed.out.txt` | 补入授权 `supervisor` 代签后通过；校验器写入 
2005:`drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` seq 5（`drawing.validated`） |
2006:dispatch/RUN11/receipt.md:16:
2007:dispatch/RUN11/receipt.md:17:- **门禁日志**：`E:\codist_run11\run\gates.log` 共 4 行（前缀均为 `RUN11 |`），总调用 4 次，非零 2 次，与 
2008:`run\calls\01..04-*.out.txt` 逐行对应。
2009:dispatch/RUN11/receipt.md:18:- **首轮记账**：`E:\codist_run11\run\first-round.json` 为 `{"total": 4, "codes": 
2010:{"E_ARCH_STALE": 1, "W_ARTIFACT_UNUSED_EXEMPT": 1, "W_E2E_COVERS_DECLARED": 2}}`，与 `01-list.out.txt` 逐条一致。
2011:dispatch/RUN11/receipt.md:19:- **注册表核对**：`E:\codist_run11\drawings\REGISTRY.json` 含 `DRW-0001` 
rev1，`drawing_hash=13a1d
2012:16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，`prd_hash=3c7c986fa938cfdf24d1c4851f981ef0fa876458c24
7a948
2013:362b0deba75758c1`。
2014:dispatch/RUN11/receipt.md:20:- **账本核对**：`E:\codist_run11\ledger\current.jsonl` 新增第 5 行 
`seq=5`、`type="drawing.validated
2015:"`，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`、`json_hash=43be2a532e61e705572e
605ac
2016:e89c3bda0c9deb7e77d95377243eb6932947d36`。
2017:dispatch/RUN11/receipt.md:21:
2018:dispatch/RUN11/receipt.md:22:## 2. 沙箱改动清单
2019:dispatch/RUN11/receipt.md:23:
2020:dispatch/RUN11/receipt.md:24:- `E:\codist_run11\drawings\DRW-0001.md`（新建：M1 施工图纸 `codist/drawing@7` rev1，含授权 
2021:`supervisor` `confirmation`；已落账后未做任何原地改写）
2022:dispatch/RUN11/receipt.md:25:- `E:\codist_run11\reviews\DRW-0001.rev1.placeholder.json`（新建：`codist/placeholder@1` 
2023:评审占位，绑定 `drawing_hash`）
2024:dispatch/RUN11/receipt.md:26:- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`（更新：沙箱预置旧文件绑定旧哈希，按 
`drawing_relations.py` 
2025:首次注册判据更新为绑定本稿 `drawing_hash` 的作者只读核对记录，明示非独立干跑）
2026:dispatch/RUN11/receipt.md:27:- `E:\codist_run11\docs\progress.md`（更新：记录阶段 4 进展、pin 来源、冷启动边界、`E_ARCH_STALE` 处置及 
2027:`codex-r1` 遗留 P1 阻塞）
2028:dispatch/RUN11/receipt.md:28:- `E:\codist_run11\run\gates.log`（由 `tool\bin\codist.cmd` 自动追加 4 行，未手改）
2029:dispatch/RUN11/receipt.md:29:- 
`E:\codist_run11\run\calls\01-list.out.txt`、`02-list.out.txt`、`03-full-unsigned.out.txt`
2030:、`04-full-signed.out.txt`（新建：门禁原始输出）
2031:dispatch/RUN11/receipt.md:30:- `E:\codist_run11\run\first-round.json`（新建：首轮 `--stage list` 错误/告警码分布）
2032:dispatch/RUN11/receipt.md:31:- `E:\codist_run11\drawings\DRW-0001.rev1.json`（校验器落盘）
2033:dispatch/RUN11/receipt.md:32:- `E:\codist_run11\drawings\REGISTRY.json`（校验器追加 `DRW-0001` rev1）
2034:dispatch/RUN11/receipt.md:33:- `E:\codist_run11\ledger\current.jsonl`（校验器追加 seq 5 `drawing.validated`）
2035:dispatch/RUN11/receipt.md:34:- `E:\codist_run11\ledger\HEAD.json`（校验器同步更新至 seq 5）
2036:dispatch/RUN11/receipt.md:35:
2037:dispatch/RUN11/receipt.md:36:（未修改 `tool/`、`plugins/`、`prd/`、`arch/`、`reqdiscuss/`、`OWNERS.json`；未创建根 `src/` 或 
2038:`tests/`。）
2039:dispatch/RUN11/receipt.md:37:
2040:dispatch/RUN11/receipt.md:38:## 3. 独立自评审证据与未闭环 P1 说明
2041:dispatch/RUN11/receipt.md:39:
2042:dispatch/RUN11/receipt.md:40:- **r1 评审题目**：`F:\codist\dispatch\RUN11\review-task-r1.md`
2043:dispatch/RUN11/receipt.md:41:- **r1 评审输出**：`F:\codist\dispatch\RUN11\codex-r1.md`（退出码 `0`；结论 `verdict: 
fail`，`P0=0 / 
2044:P1=3 / P2=3 / P3=3`）
2045:dispatch/RUN11/receipt.md:42:  - 3 条图纸 P1 均已确认属实：① W-17 退出码 4 与冻结 `ledger.py:98`（退 2）不符且目录名不能代替真实 OS 持锁、W-24 
`view 
2046:--tier 1` 未提交 SQL 查询；② 18 个负例 `--root` 夹具目录无准备者声明；③ T08 红灯指向 T07 拥有的 `ledger#cmd_view` 且禁止改 T07 核心，无合法改绿路径。
2047:dispatch/RUN11/receipt.md:43:  - 3 条 P2（EP-04/05 `e2e.covers` 复用 T05/T06 下层测试；ADR 三位 vs 两位编号合同冲突与误导 `fix`；缺签示例只写 
2048:`by:"operator"`）与 3 条 P3（`WORKER.md` M8 小节漏写前 8 位哈希校验；`E_TECH_SUBSET` 提取边界缺示例；正文/回执误提 `DEC-01` 承载 ADR 
说明）均已记录，其中报告/回执的 
2049:`DEC-01` 误引与“真实返回”过度表述已修正。
2050:dispatch/RUN11/receipt.md:44:  - **为什么未原地修改 `DRW-0001.md` 修复 3 条 P1**：`DRW-0001 rev1` 已先于自评审由 `full` 登记进 
2051:`ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`；原地修改 `rev1` 违反不可变规则（`E_REVISION_REWRITTEN`），而本轮代签授权明文限定仅 
2052:`DRW-0001 rev1 confirmation`、禁止代签 `rev2` 或其它制品。故 3 条图纸 P1 必须保持 open，留待操作员授权升 `rev2` 修复并复审。
2053:dispatch/RUN11/receipt.md:45:- **r2 复核题目**：`F:\codist\dispatch\RUN11\review-task-r2.md`
2054:dispatch/RUN11/receipt.md:46:- **r2 复核输出**：`F:\codist\dispatch\RUN11\codex-r2.md`（退出码 `0`）
2055:dispatch/RUN11/receipt.md:47:  - 图纸本体状态：`fail`（不得派工或开工；原 r1 全范围仍为 `P0=0 / P1=3 / P2=3 / P3=3`，其中归属图纸本体为 `P0=0 / 
P1=3 / 
2056:P2=1 / P3=1`）。
2057:dispatch/RUN11/receipt.md:48:  - 回执/证据链复核结论：通过「无新增 P0/P1 报告缺陷」（新增 `P0=0 / P1=0 / P2=0 / P3=2`）；认可 `STATUS: 
blocked` 
2058:与不原地改写 `rev1`、不越权代签 `rev2` 的停机处理。r2 指出的 2 条 `worker-report.md` 措辞 P3（预写 r2 复核描述、“3 处缺口”却编号至④）已在定稿中修正。
2059:dispatch/RUN11/receipt.md:49:
2060:dispatch/RUN11/receipt.md:50:## 4. 未能证明的事项（显式声明）
2061:dispatch/RUN11/receipt.md:51:
2062:dispatch/RUN11/receipt.md:52:1. **未执行任何未来实现或测试代码**：沙箱无根 `src/` 与 `tests/`，26 个 AC case、8 个红灯探针、6 个入口 e2e 与 24 条 
wiring 
2063:负例均未实际运行。
2064:dispatch/RUN11/receipt.md:53:2. **图纸施工判据存在 3 条未关闭 P1**：`codex-r1` 指出 W-17/W-24 负例命令失配、18 个负例夹具缺准备者、T08 
红灯无合法改绿路径；受 
2065:`rev1` 不可变与仅限 `rev1` 代签授权约束，本轮未升 `rev2` 修复。
2066:dispatch/RUN11/receipt.md:54:3. **无独立第三方图纸终审与无上下文独立干跑**：`reviews/DRW-0001.rev1.placeholder.json` 
2067:仅为债务占位，`dispatch/DRW-0001/dry-run.md` 仅为作者只读自核。
2068:dispatch/RUN11/receipt.md:55:4. **不具备开工条件**：本轮未触发派工与激活（`drawing.activated`），无 `operator` 亲签，且存在 open P1。
2069:dispatch/RUN11/worker-report.md:1:STATUS: blocked
2070:dispatch/RUN11/worker-report.md:2:
2071:dispatch/RUN11/worker-report.md:3:- **阶段与注册**：阶段 4（M1 施工图纸 `codist/drawing@7`）已完成门禁注册（最后命令 `.\tool\bin\codist.cmd 
2072:drawing check drawings/DRW-0001.md`，`exit=0`；已入 `E:\codist_run11\drawings\REGISTRY.json` 与账本 seq 5：`DRW-0001` 
2073:rev1，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`），但 **Codex r1 自评审判图纸本体 
`fail`（3 条 
2074:P1 未清）**。因 `rev1` 已落账不可原地改写（`E_REVISION_REWRITTEN`）且代签授权仅限 `DRW-0001 rev1`（禁止代签 `rev2`），按硬规矩如实停机上报阻塞，**不声称图纸自评审 
2075:pass、独立终审 pass 或开工条件**。
2076:dispatch/RUN11/worker-report.md:4:- **对照变量**：对照 RUN10B（M7 + 教学，`gpt-6.1-sol`），本轮同时更换工具/教学至 **M8 HEAD**、施工 agent 为 
2077:**Gemini 4 Neon (High)**（派工标 `gemini-4-neon-high`，agy 通道）；撞墙计数对比须计入模型变量。
2078:dispatch/RUN11/worker-report.md:5:- **规模与 Pin**：任务 8（`T01`–`T08`）、步骤 42（red 8 / green 34）、交付物 17、AC 13（REQ 
10）、case 
2079:26、入口 6、接线 24、模块 9。PRD pin 取 `prd/REGISTRY.json` + 账本 seq 2；ARCH pin 取账本 seq 3 `arch.registered` + 
2080:`docs/plan.milestones.json`。
2081:dispatch/RUN11/worker-report.md:6:- **门禁与首轮**：`gates.log` 共 **4 调用 / 2 非零**（`full` 共 2 次：未签报 
`E_CONFIRMATION_MISSING` 
2082:不计入改写轮，代签后 exit 0；正文改写 1 轮）。首轮 `--stage list`（与 `run/first-round.json`、`01-list.out.txt` 一致）：`total=4`（阻断 
2083:1：`E_ARCH_STALE: 1`；非阻断告警 3：`W_E2E_COVERS_DECLARED: 2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`）。
2084:dispatch/RUN11/worker-report.md:7:- **要盯的事**：
2085:dispatch/RUN11/worker-report.md:8:  1. **负例码**：静态声明层面 24 条 wiring 覆盖 13 种全仓闭集码（零拒绝/零复用告警），但 `codex-r1` 查出 2 处 P1 
2086:语义失配（W-17 写 `expect_exit: 4` 与冻结 `ledger.py:98` 退出 2 冲突且目录名非真实持锁；W-24 `view --tier 1` 未提交非法 SQL），另有 18 个负例 
`--root` 
2087:夹具缺准备者（P1），证明静态闭集门无法兜住「命令真能触发该码」。
2088:dispatch/RUN11/worker-report.md:9:  2. **入口与 e2e**：6 个入口 `invoke` 均为真实 `codist.ledger` 子命令；4 个只读入口同签名 `e2e`，2 
2089:个写态入口（`EP-04`/`EP-05`）用 `e2e.covers` 绑隔离单测（2 条 `W_E2E_COVERS_DECLARED`；`codex-r1` 记 P2：复用 T05/T06 下层单测尚不能证明经过 T07 
CLI）。
2090:dispatch/RUN11/worker-report.md:10:  3. **步骤三件套与顺序**：首轮 
2091:`E_STEP_INTENT=0`、`E_DONE_WHEN_NO_FAIL=0`、`E_STEP_CONSUMES_BEFORE_PRODUCE=0`；但 `codex-r1` 查出 T08 red 指向 T07 的 
2092:`ledger#cmd_view` 且禁止改 T07 核心，导致无合法改绿路径（P1）。
2093:dispatch/RUN11/worker-report.md:11:  4. **M8 教学实效与缺口**：`codist-drawing`/`codist-flow`/`DRAWING-CODES.md` 
2094:§8.16/§8.21/§8.22 有效避免结构/八问/步骤/产物顺序坑；`WORKER.md` M8 小节讲清了 `list`/`full` 写盘分界与干跑三件套，但 M8 小节漏提首次注册还查 `drawing_hash` 
前 8 
2095:位（P3，第 128 行有提完整 hash）。发现 **3 处教学/工具缺口**：① `drawing_schema` 三位 `ADR-\d{3}` vs `ARCH-0001` 两位 `ADR-01..05` 在 
2096:`slice_digest` 下同版报 `E_ARCH_STALE` 且 `fix` 误导为「ARCH 已升版」（P2）；② 缺签提示示例只写 `by:"operator"` 易误导代签（P2）；③ 
`E_TECH_SUBSET` 的 
2097:`_arch_names` 句首截断与完整串匹配边界未举正反例（P3）。另附 **1 条流程顺序教训**：先跑 `full` 落账再自评审会导致 `rev1` 锁死，自评审应前置到 `list` 通过与 `full` 落账之间。
2098:dispatch/RUN11/worker-report.md:12:  5. **M8 新判据触发**：切片等价门触发 1 条 
`E_ARCH_STALE`；占位门通过（`codist/placeholder@1`）；`@2` 
2099:评审、`preflight`、能力棘轮（无基线）未触发；干跑门因预更新 `dry-run.md` 未报错。
2100:dispatch/RUN11/worker-report.md:13:  6. **退化信号**：无删 case/断言、无伪造已跑、无单一码灌水；但存在上述 3 条施工判据 P1 缺陷，已如实暴露未掩盖。
2101:dispatch/RUN11/worker-report.md:14:- **自评审与阻塞**：共 2 轮。r1（`codex-r1.md`）判 `fail`（全范围 `P0=0 / P1=3 / P2=3 / 
2102:P3=3`）；r2（`codex-r2.md`）复核确认：**回执/证据链通过「无新增 P0/P1 报告缺陷」**（新增 `P0=0 / P1=0 / P2=0 / P3=2`，2 条措辞 P3 
已在本定稿修正），**图纸本体仍为 
2103:`fail`（3 条 open P1 未关闭，不得派工或开工）**，需操作员授权升 `DRW-0001 rev2` 修复并复审至 pass。
2104:dispatch/RUN11/worker-report.md:15:- 
**代签原文与范围**：`{"by":"supervisor","at":"2026-11-24T16:34:30+08:00","drawing_hash":"1
2105:3a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346","capability_ref":"operator@2026-11-23T01:45+08:00
:M8 
2106:夜间授权全链代签；范围仅 E:\\codist_run11 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"}`（严格限于 
`E:\codist_run11` 
2107:的 `DRW-0001` rev1，未代签 `rev2` 或其它制品）。
2108:docs/teaching/M8.json:1:{
2109:docs/teaching/M8.json:2:  "schema": "codist/teaching@1",
2110:docs/teaching/M8.json:3:  "milestone": "M8",
2111:docs/teaching/M8.json:4:  "increments": [
2112:docs/teaching/M8.json:5:    {
2113:docs/teaching/M8.json:6:      "doc": "docs/WORKER.md",
2114:docs/teaching/M8.json:7:      "lines": "160-179",
2115:docs/teaching/M8.json:8:      "changed_lines": "160-179",
2116:docs/teaching/M8.json:9:      "note": "M8 操作口径：codist.next preflight 四类判与机器头、正式 @2 JSON 报告与发布不变量、四张作战卡 60 行口径与 
doctor 
2117:--worker-cards、drawing check --stage list 只读 vs --stage full 会注册、干跑记录的机器结论行与逐条处置"
2118:docs/teaching/M8.json:10:    },
2119:docs/teaching/M8.json:11:    {
2120:docs/teaching/M8.json:12:      "doc": "docs/DRAWING-CODES.md",
2121:docs/teaching/M8.json:13:      "lines": "340",
2122:docs/teaching/M8.json:14:      "changed_lines": "340",
2123:docs/teaching/M8.json:15:      "note": "M8 新增码契约：E_AMEND_DROPS_ACCEPTED（受理丢失需显式确认，REPAIR-01/F02）"
2124:docs/teaching/M8.json:16:    },
2125:docs/teaching/M8.json:17:    {
2126:docs/teaching/M8.json:18:      "doc": "worker/code.md",
2127:docs/teaching/M8.json:19:      "lines": "1-19",
2128:docs/teaching/M8.json:20:      "changed_lines": "1-19",
2129:docs/teaching/M8.json:21:      "note": "M8 交付的四张作战卡之一：首段安全阀 + 禁止写集红线 + 本类型标准四步命令流 + ≤5 条实证坑"
2130:docs/teaching/M8.json:22:    },
2131:docs/teaching/M8.json:23:    {
2132:docs/teaching/M8.json:24:      "doc": "docs/WORKER.md",
2133:docs/teaching/M8.json:25:      "lines": "182-192",
2134:docs/teaching/M8.json:26:      "changed_lines": "182-192",
2135:docs/teaching/M8.json:27:      "note": "RUN11 冷启动复跑复核结论：自评审必须早于 full 落账（rev1 锁死只能升 revision）、代签须绑 capability_ref 
2136:且只签授权范围、干跑记录不得由被派 worker 自写（M9-DRYRUN-SELFWRITE）、ADR 两位命名触发 E_ARCH_STALE 假阳性（M9-ARCH-STALE-ADR）"
2137:docs/teaching/M8.json:28:    }
2138:docs/teaching/M8.json:29:  ],
2139:docs/teaching/M8.json:30:  "rerun": {
2140:docs/teaching/M8.json:31:    "run_id": "RUN11",
2141:docs/teaching/M8.json:32:    "wall_hits": 2,
2142:docs/teaching/M8.json:33:    "record": {
2143:docs/teaching/M8.json:34:      "path": "dispatch/RUN11/run.json",
2144:docs/teaching/M8.json:35:      "sha256": "96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a"
2145:docs/teaching/M8.json:36:    },
2146:docs/teaching/M8.json:37:    "baseline": false,
2147:docs/teaching/M8.json:38:    "previous_run": "RUN10B",
2148:docs/teaching/M8.json:39:    "previous_hits": 3
2149:docs/teaching/M8.json:40:  },
2150:docs/teaching/M8.json:41:  "debt": [
2151:docs/teaching/M8.json:42:    {
2152:docs/teaching/M8.json:43:      "id": "M8-NO-COLDSTART",
2153:docs/teaching/M8.json:44:      "owner": "operator",
2154:docs/teaching/M8.json:45:      "due": "2026-12-31",
2155:docs/teaching/M8.json:46:      "status": "closed",
2156:docs/teaching/M8.json:47:      "reason": "M8 收口时已真实跑冷启动复跑 RUN11（dispatch/RUN11/run.json，agy 
gemini-4-neon-high/high，沙箱 
2157:codist_run11，闸门 4 调用 / 2 非零，图纸 DRW-0001 rev1 已注册、自评审 3 条图纸 P1 如实记 blocked）；不再需要「不跑冷启动」的豁免。"
2158:docs/teaching/M8.json:48:    }
2159:docs/teaching/M8.json:49:  ],
2160:docs/teaching/M8.json:50:  "zero_hits": false
2161:docs/teaching/M8.json:51:}
2162:163:## 14. M8a 记账补齐与 T07 派工前置（2026-11-23T19:30–20:20+08:00）
2163:297:## 18. T02 五六轮 propose、rev30 试了又撤、额度定死（2026-11-24T01:00+08:00）
2164:328:## 19. T02 十轮裁定复盘：AC-18 的"作答从哪来"（2026-11-24T02:30+08:00）
2165:380:## 21. 我拍板把 ARCH rev30 提前，四轮评审后落账（2026-11-24T03:30+08:00）
2166:627:**E4（全量红项收口）**：30 failures → **10 failures / 0 errors / 3 skips**，3632 项，无新增失败 ID；
2167:670:## §30 收口夜（2026-11-24 下午）：先清债、冷启动压到最后、M8 收口
2168:689:| R02 | 能力基线 428→459：31 条新能力逐条 `claimed_by`（REQ-160/164/166/167/17/142/159/12/34 + AC-126），冻结摘要同步 | 6 
条测试转绿、22 测试 
2169:OK、12 门禁 0 | pass，0 findings |
2170:698:`py -X utf8 -m unittest discover -s tests -t .` → **3632 tests，OK（skipped=3），0 
2171:failures**（`dispatch/M8/fullsuite-final4.log`）。
2172:717:- **收口后复核修正（独立只读评审指出）**：`run.json` 的 `prefix.last_hash` 原先误取了跑完后的末条（seq5 的 hash），已改为**开跑前前缀的末条**（seq4 
2173:`214263b9…`，与 RUN10B 同一口径），`ledger_events=4` 不变；`run.json` 新 sha `96318715…`，`docs/teaching/M8.json` 的 
2174:`rerun.record.sha256` 同步。修正后 `closure check --milestone M8` 复跑仍 **0 缺口**；seq411 的 `content_digest=b3ee7224…` 
覆盖的是收口判据与 
2175:L1 证据，不含 teaching 记录的字节，收口事件不受影响。
2176:dispatch\RUN11\codex-r1.md
2177:dispatch\RUN11\agent-final.md.done.json
2178:dispatch\RUN11\agent-final.md
2179:dispatch\RUN11\worker-report.md
2180:dispatch\RUN11\run.json
2181:dispatch\RUN10B\run\ledger-current.jsonl
2182:dispatch\RUN11\receipt.md
2183:dispatch\RUN11\prompt.md
2184:dispatch\RUN11\codex-r2.md
2185:dispatch\RUN11\review-task-r1.md
2186:dispatch\RUN11\review-task-r2.md
2187:dispatch\M8\REPAIR-02\R04-review-task.md
2188:dispatch\M8\REPAIR-02\R04-review-r2.md
2189:dispatch\RUN11\run\REGISTRY.json
2190:dispatch\RUN11\run\ledger-current.jsonl
2191:dispatch\RUN11\run\first-round.json
2192:dispatch\M8\REPAIR-02\R03C\review-task-r1.md
2193:dispatch\M8\REPAIR-02\R03C\review-r1.md
2194:dispatch\M8\REPAIR-02\R03C\report.md.done.json
2195:dispatch\M8\REPAIR-02\R03C\report.md
2196:dispatch\M8\REPAIR-02\R03C\prompt.md
2197:dispatch\M8\REPAIR-02\R03C\order.json
2198:dispatch\M8\REPAIR-02\R03B\review-r2.md
2199:dispatch\M8\REPAIR-02\R03B\review-r1.md
2200:dispatch\M8\REPAIR-02\R03B\prompt.md
2201:dispatch\M8\REPAIR-02\R03B\order.json
2202:dispatch\M8\REPAIR-02\R03\review-r1.md
2203:dispatch\M8\REPAIR-02\R03\report.md.done.json
2204:dispatch\M8\REPAIR-02\R03\report.md
2205:dispatch\M8\REPAIR-02\R03\prompt.md
2206:dispatch\M8\REPAIR-02\R03\order.json
2207:dispatch\M8\REPAIR-02\R02\review-r1.md
2208:dispatch\M8\REPAIR-02\R02\report.md.done.json
2209:dispatch\M8\REPAIR-02\R02\report.md
2210:dispatch\M8\REPAIR-02\R02\prompt.md
2211:dispatch\M8\REPAIR-02\R02\order.json
2212:dispatch\M8\REPAIR-02\R02\attempt1.done.json
2213:dispatch\M8\REPAIR-02\R01\review-r1.md
2214:dispatch\M8\REPAIR-02\R01\report.md.done.json
2215:dispatch\M8\REPAIR-02\R01\report.md
2216:dispatch\M8\REPAIR-02\R01\prompt.md
2217:dispatch\M8\REPAIR-02\R01\order.json
2218:dispatch\RUN11\run\calls\04-full-signed.out.txt
2219:dispatch\RUN11\run\calls\03-full-unsigned.out.txt
2220:dispatch\RUN11\run\calls\02-list.out.txt
2221:dispatch\RUN11\run\calls\01-list.out.txt
2222:dispatch\RUN11\run\00-freeze-run11.txt
2223:
2224:exec
2225:"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n '"'^'"' dispatch/M8/OPS-LOG.md | 
2226:Select-Object -Skip 669 -First 68; rg -n '"'^'"' docs/WORKER.md | Select-Object -Skip 181 -First 12; rg -n 
'"'^'"' 
2227:docs/teaching/M8.json | Select-Object -First 30; rg -n '"'^'"' dispatch/M8/REPAIR-02/R04-review-r2.md; rg -n 
'"'^'"' 
2228:dispatch/RUN11/run/00-freeze-run11.txt dispatch/RUN11/run/gates.log dispatch/RUN11/run/first-round.json 
2229:dispatch/RUN11/run/calls/*.txt; Get-ChildItem .. -Name; Get-ChildItem dispatch/M8 -File -Name; Get-Command 
py,python" 
2230:in F:\codist
rg: dispatch/RUN11/run/calls/*.txt: 文件名、目录名或卷标语法不正确。 (os error 123)
dispatch/RUN11/run/first-round.json:1:{
dispatch/RUN11/run/first-round.json:2:  "total": 4,
dispatch/RUN11/run/first-round.json:3:  "codes": {
dispatch/RUN11/run/first-round.json:4:    "E_ARCH_STALE": 1,
dispatch/RUN11/run/first-round.json:5:    "W_ARTIFACT_UNUSED_EXEMPT": 1,
dispatch/RUN11/run/first-round.json:6:    "W_E2E_COVERS_DECLARED": 2
dispatch/RUN11/run/first-round.json:7:  }
dispatch/RUN11/run/first-round.json:8:}
dispatch/RUN11/run/00-freeze-run11.txt:1:codist run11 sandbox (04 开工态；自变量=工具 M8 HEAD + M8 教学增量)
dispatch/RUN11/run/00-freeze-run11.txt:2:derived_from: codist_run5 04-prefix, ledger seq1-4, last_hash 
214263b9dcb295f2b5cca742065df9ae99acd6d0b3a488cd837e72438bb664a8
dispatch/RUN11/run/00-freeze-run11.txt:3:prd/arch/reqdiscuss/plan: 与 run5 字节一致（输入冻结）
dispatch/RUN11/run/00-freeze-run11.txt:4:difference_vs_run10b: 同一 04 开工态与同一任务书；tool/src 换 M8 
HEAD，skills/DRAWING-CODES/WORKER 换 M8 HEAD 教学；agent 换 agy gemini-4-neon-high/high（与 RUN10B 的 gpt-6.1-sol 
不同，撞墙计数对比需注明该变量）
dispatch/RUN11/run/00-freeze-run11.txt:5:decontaminated: drawings/DRW-0001.md, reviews/DRW-0001.rev1.placeholder.json, 
docs/blocked.md, docs/build-drawing-run5.cjs, docs/finalize-drawing-run5.cjs, docs/build-drawing-stage4.py, 
docs/finalize-drawing-stage4.py, docs/drawing-stage4-gate.py, docs/drawing-run5-result.md, 
docs/drawing-run5-audit.json, docs/drawing-run5-gates.jsonl, docs/drawing-run5-statistics.json, 
docs/drawing-run5-gate.cjs, docs/drawing-stage4-result.md, docs/drawing-stage4-audit.json, 
docs/drawing-stage4-gates.jsonl, docs/drawing-stage4-statistics.json, run/00-freeze-run5.txt, run/00-freeze.txt, 
run/00-probe.prompt.md, run/01-prd.log, run/01-prd.out.md, run/01-prd.prompt.md, run/02-arch.log, run/02-arch.out.md, 
run/02-arch.prompt.md, run/03-milestones.log, run/03-milestones.out.md, run/03-milestones.prompt.md, 
run/04-drawing.log, run/04-drawing.out.md, run/05-review.prompt.md；run/gates.log 清空；docs/progress.md 重置
dispatch/RUN11/run/00-freeze-run11.txt:6:tool_src_files: 136
dispatch/RUN11/run/00-freeze-run11.txt:7:tool_src_tree_sha256: 
6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c
dispatch/RUN11/run/00-freeze-run11.txt:8:plugin_files: 13
dispatch/RUN11/run/00-freeze-run11.txt:9:plugin_tree_sha256: 
9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22
dispatch/RUN11/run/00-freeze-run11.txt:10:repo_head: 796473dc820a73269fe2b550e1370f8a05ed5c1d
dispatch/RUN11/run/gates.log:1:RUN11 | drawing check drawings/DRW-0001.md --stage list | exit=2
dispatch/RUN11/run/gates.log:2:RUN11 | drawing check drawings/DRW-0001.md --stage list | exit=0
dispatch/RUN11/run/gates.log:3:RUN11 | drawing check drawings/DRW-0001.md | exit=2
dispatch/RUN11/run/gates.log:4:RUN11 | drawing check drawings/DRW-0001.md | exit=0
.pnpm-store
BaiduNetdiskDownload
codist
codist-r4-rehearsal
codist-review
codist-review-evidence
codist_t4base
deepseek
df-acl-recovery-20261017
df_arch
dynamic_factor
dynamic_factor-m5_4_9_red
dynamic_factor-task-observability
dynamic_factor_brief
Microsoft VS Code
Molteni&C
poliform
Program Files
PromptProtector
qycache
reference
Rimadesio
SdsZjds
thales VI
tmp
Training_exp_7
Users
_df_agent_home
_df_handoff_20261014
_df_restore_backup
_df_restore_check
_df_scratch
2026-07-21_��Ŀȫ����ܹ��ĵ�.md
check-out.json
config.toml
df_leg18_store_backup_20261017.json
discover-after-fix.out
discover-after-fix2.out
discover-after-fix3.out
discover-final.out
discover-final2.out
discover.out
req.out
t07-c01.json
t07-c02.json
t07-c03.log
t07-c04-probe.log
t07-c04.log
ac-shape.txt
amend-rev10.out
close-drw0023.out
commit-msg.txt
commit-msg2.txt
commit-msg3.txt
commit-msg4.txt
commit-msg5.txt
failures.txt
failures2.txt
full-suite-1.out
full-suite-2.out
fullsuite-final.log
fullsuite-final2.log
fullsuite-final3.log
fullsuite-final4.log
fullsuite-HEAD.log
fullsuite-T04.log
g12.out
g12b.out
HANDOVER.md
head-fails.txt
m8b-cases.txt
m8b-reqs.txt
OPS-LOG.md
PRECHECK.md
ROUND1-ACK.md
ROUND1-PROMPT.md
suite2-fails.txt
t-channel.out
t-fail-a.out
t-fail-b.out
t-head-realrepo.out
tests-head-taskstate.out
tests-m8a-2.out
tests-m8a.out
tests-plan.out
v-arch.out
v-next-preflight.json
v-seg.out
v-segref.out
v-t01a.out
v-t01b.out
v-t01c.out
v-targeted.out
v-worker-help.out
v-worker.out

CommandType     Name                                               Version    Source                                   
-----------     ----                                               -------    ------                                   
Application     py.exe                                             3.12.91... C:\WINDOWS\py.exe                        
Application     python.exe                                         0.0.0.0    C:\Users\cui\AppData\Local\Microsoft\W...



exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A60 '"'^## §30'"' 
dispatch/M8/OPS-LOG.md; rg -n -A17 '"'^## .*RUN11|''^### .*RUN11'"' docs/WORKER.md; rg -n '"'^'"' 
dispatch/RUN11/worker-report.md dispatch/RUN11/receipt.md; rg -n 'codist_run11|tree_sha256' scripts | Select-Object 
-First 60; rg -n 'def closure_gaps|def .*digest|def .*evidence|teaching|def main' src/codist/closure*.py; rg --files | 
rg 'current.jsonl"'$|m8.*closure|closure.*m8'"'" in F:\codist
 exited 1 in 429ms:
670:## §30 收口夜（2026-11-24 下午）：先清债、冷启动压到最后、M8 收口
671-
672-### 30.1 操作员的决定与理由
673-
674-问：能不能先不跑冷启动，把离 M8 收口的债清完，等彻底收口时再安排冷启动？
675-
676-答：**可以，而且顺序本来就该这样**。三条硬理由：
677-
678-1. `closure check --milestone M8` 的机器缺口当时只有一条：`teaching:M8 
/rerun`（`E_FIELD_MISSING`）；其余十红是**门禁/测试面的真债**，不参与收口判据，但不清就不能说"完全收口"。
679-2. 冷启动记录绑的是**跑的那一刻**：`commit`、`tool_src_tree_sha256`、`plugin_tree_sha256`、以及 `gates.log` 复算出的 
`gate_calls/gate_nonzero`。先跑冷启动、后改代码，记录描述的就是旧代码——校验器只查形状与自洽（不比对 HEAD），照样放行，那就是**过时收据**。
680-3. 反过来先清债：冷启动落在最终代码上，记录与收口提交只差一个"贴证据"的提交，可复核性最强。
681-
682-所以本轮顺序：**R01（簿记）→ R02（能力基线）→ R03/R03B/R03C（门禁全码）→ 全量绿 → RUN11 冷启动 → teaching/closure**。
683-
684-### 30.2 四个修补单（全部走"派工 → 自评审 → 督导独立复核 → 提交"）
685-
686-| 单 | 内容 | 结果 | 自评审 |
687-|---|---|---|---|
688-| R01 | `codist.arch rebuild` 补 rev29/30/31 投影（+69/−0）；PRD rev37 代签按 M5B rev29 先例登记豁免（保留 seq325 的 agent 首签，不伪造 
operator） | 14/14 测试、12 门禁 0 | pass，1 P2（文案已改） |
689-| R02 | 能力基线 428→459：31 条新能力逐条 `claimed_by`（REQ-160/164/166/167/17/142/159/12/34 + AC-126），冻结摘要同步 | 6 条测试转绿、22 测试 
OK、12 门禁 0 | pass，0 findings |
690-| R03 | 门禁全码三分类补 33 条未分类码 | c5 5/6（评审 4 条 P1） | fail |
691-| R03B | 按 R03 评审核准：2 条 `BLOCK_*` 迁 `STATE_GATES`、2 条迁 `CORRUPT_ENV` | 被 no_write 与 `human_gate=9` 断言卡住 | fail，4 
P1 |
692-| R03C | 督导改判：`BLOCK_WORKER_CONTEXT`/`DENYLIST` 回 `EDIT_CANDIDATE`（先例 `BLOCK_ROUTE_MISMATCH`；worker 拒绝码属输入修复），2 条 
`CORRUPT_ENV` 按评审补齐 stdin 整层重写与 `--tier` 原层重放 | `test_gate_liveness` 6/6、夹具 394、三分类 `454 True [] []`、12 门禁 0 | pass，0 
findings |
693-
694-**给 `BLOCK_*` 的裁定留个底**：迁 `STATE_GATES` 会触发 `test_human_decision_remedies_are_executable_not_readonly_diagnostics` 
的实跑要求，而这两条码没有单条可执行命令能覆盖全部分支（评审自己也承认"不是所有同码故障的修法"）；夹具说明里本就有"无 CLI 的内部服务码"，且 `BLOCK_ROUTE_MISMATCH` 是同类先例。M9 若要拆码，再议。
695-
696-### 30.3 全量套件
697-
698-`py -X utf8 -m unittest discover -s tests -t .` → **3632 tests，OK（skipped=3），0 
failures**（`dispatch/M8/fullsuite-final4.log`）。
699-
700-第一次跑出 20 红是**我自己的环境错**：命令里写的是相对 `PYTHONPATH=src`，子进程在临时目录里解析不到 `codist`；改成绝对路径后 0 红。这条记下来：跑全量前先确认 `PYTHONPATH` 
是绝对路径。
701-
702-### 30.4 RUN11 冷启动（真实跑，不伪造）
703-
704-- **沙箱**：`E:\codist_run11`，由 `dispatch/M8/tools/build_run11.py` 从 `E:\codist_run5`（04 开工态，账本 seq1–4）构建；换入 M8 HEAD 
的 `tool/src`、`skills/`、`docs/DRAWING-CODES.md`、`docs/WORKER.md`；清掉 run5 的答案与运行记录（见 `run/00-freeze-run11.txt`）。
705-- **被测对象**：`commit=796473d`、`tool_src_tree_sha256=6725658b…`、`plugin_tree_sha256=9471680…`。
706-- **agent**：agy `gemini-4-neon-high` / high（与 RUN10B 的 `gpt-6.1-sol` 不同，这是唯一自变量差异，已在记录与报告里注明）。
707-- **过程**：4 次门禁调用 / 2 非零；首轮 `--stage list` 只报 `E_ARCH_STALE`（ADR 两位命名触发的假阳性）+ 3 条 warning；补签后 `full` exit 0，**图纸 
`DRW-0001` rev1 注册**（沙箱账本 seq5，`drawing_hash=13a1d16d…`）。
708-- **结局**：`STATUS: blocked` —— 图纸已注册，但 worker 自评审 r1 判 fail（图纸本体 3 条 P1：负例命令失配、18 个负例夹具缺准备者、T08 red 无合法改绿路径）。worker 
**拒绝**代签 rev2、拒绝把 r1 的 P1 写成 0，r2 确认回执与证据链无虚假声称。按 `teaching@1` 的 `_check_run_outcome`，`registered` 必须带 review 且 
`p0/p1=0`，所以记录只能写 `outcome=blocked` 且不写 review 块——**不把 P1 抹成 0**。
709-- **记录**：`dispatch/RUN11/run.json`（sha256 `a1cbfa6d…`），证据 16 份（gates.log、first-round.json、REGISTRY、账本副本、4 
次调用原文、两轮评审原文、报告、收据、题面）。
710-- **对比**：RUN10B `gate_nonzero=3` → RUN11 `gate_nonzero=2`；`first_round` 76 条 → 4 条（含 3 条 warning）。
711-
712-### 30.5 M8 收口
713-
714-- `docs/teaching/M8.json`：补 `rerun`（RUN11，`wall_hits=2`，`previous_run=RUN10B`，`previous_hits=3`）与第 4 
条教学增量（`docs/WORKER.md` 182–192，RUN11 复核结论）；`M8-NO-COLDSTART` 从 `waived` 改 `closed`（真跑过了，不再需要豁免）。
715-- `closure check --milestone M8` → **缺口 0**；`closure confirm --milestone M8` → **seq 411 `milestone.closed 
M8`**，写入 `docs/closure/M8.json`（`content_digest=b3ee7224…`）。
716-- 12 道门禁全 0（`11a portability` 曾因 teaching/WORKER 里写了盘符 `E:\codist_run11` 报 `E_PORT_PATH`，改成沙箱名后 0）。
717-- **收口后复核修正（独立只读评审指出）**：`run.json` 的 `prefix.last_hash` 原先误取了跑完后的末条（seq5 的 hash），已改为**开跑前前缀的末条**（seq4 
`214263b9…`，与 RUN10B 同一口径），`ledger_events=4` 不变；`run.json` 新 sha `96318715…`，`docs/teaching/M8.json` 的 
`rerun.record.sha256` 同步。修正后 `closure check --milestone M8` 复跑仍 **0 缺口**；seq411 的 `content_digest=b3ee7224…` 覆盖的是收口判据与 
L1 证据，不含 teaching 记录的字节，收口事件不受影响。
718-- 同日第二次独立只读复核（`dispatch/M8/REPAIR-02/R04-review-r1.md`）：见其结论；首批 P0/P1 已按上面两条修完。
719-
720-### 30.6 新登记的 M9 债（prose，不入 machine 表以免挡 M8 收口）
721-
722-- `M9-DRYRUN-SELFWRITE`：沙箱从 run5 继承了 `dispatch/DRW-0001/dry-run.md`（2233 B），RUN11 worker 
在注册前又把它改写了一次（16:33:36，1808 B），干跑门照样放行——说明干跑记录既不绑派工/注册时序、也不绑督导身份，旧记录可复用、被派 worker 可自写。修法：`drawing check` 校验 dry-run 记录的 
`at` 必须早于 `dispatch.requested`，且记录必须绑定督导能力引用。
723-- `M9-ARCH-STALE-ADR`：`drawing_schema` 的 `ADR-\d{3}` 与 ARCH 里 `ADR-01…05` 两位命名不一致时，`slice_digest` 报 `E_ARCH_STALE` 
假阳性，且 `fix` 误导向"ARCH 已升版"。
724-- 旧债状态不变：`M8-DRAWING-PIN-BEHIND`、`M8-T02-DECL-MISCLASS`（M9 首次升版处理）、`M8-DISPATCH-CHANNEL`（DSH 
独立会话）、`M8-AGY-ADAPTER-ARGV`（`channel_adapter` agy 配方，净 ≤0 行修）、`M8-PREFLIGHT-NO-REQ`（4 条按 AC-126 泛口径记账，下一版 PRD 补 REQ 
或退役该门）。
725-
726-### 30.7 本夜新增的提交
727-
728-`5031164` R01 → `659e509` R02 → `796473d` R03 家族 → （收口提交：RUN11 记录 + teaching + closure + 本文件）。
182:### M8 冷启动复跑（RUN11）复核结论
183-
184-- **自评审必须早于 `drawing check --stage full`**：`full` 一过就落 `drawing.validated` 并把该 revision
185-  锁死（`E_REVISION_REWRITTEN`），此后再自评审发现的图纸问题只能靠升 revision，不能原地改。RUN11 因此停在
186-  `STATUS: blocked`：图纸 rev1 已注册，但自评审 r1 判 fail（图纸本体 3 条 P1，与工具无关）。
187-- **待签提示里的 `by: "operator"` 只是示例**：代签必须先拿到带 `capability_ref` 的操作员授权，并严格只签
188-  授权范围；RUN11 只签了 `codist_run11` 的 `DRW-0001` rev1，明确拒绝代签 rev2。
189-- **干跑记录不能由被派 worker 自己写**：RUN11 用预置的 `dispatch/DRW-0001/dry-run.md` 让干跑门空转；
190-  干跑记录只能由督导或工具在注册前落盘（M9 债 `M9-DRYRUN-SELFWRITE`）。
191-- **ADR 命名**：ARCH 用两位 `ADR-01…05`、而 `drawing_schema` 按三位 `ADR-\d{3}` 校验时，`slice_digest`
192-  会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向"ARCH 已升版"）；按 ARCH 实际命名写，M9 修（`M9-ARCH-STALE-ADR`）。
dispatch/RUN11/receipt.md:1:# RUN11 派工收据（receipt）
dispatch/RUN11/receipt.md:2:
dispatch/RUN11/receipt.md:3:- **工作区**：`E:\codist_run11`
dispatch/RUN11/receipt.md:4:- **模型变量**：Gemini 4 Neon (High)（派工标 `gemini-4-neon-high`，agy 通道）
dispatch/RUN11/receipt.md:5:- **工具与教学**：M8 HEAD（沙箱冻结 `E:\codist_run11\tool\src\codist\`、`E:\codist_run11\plugins\codist
\skills\`、`E:\codist_run11\docs\DRAWING-CODES.md`、`E:\codist_run11\docs\WORKER.md`）
dispatch/RUN11/receipt.md:6:- **目标制品**：`E:\codist_run11\drawings\DRW-0001.md`（`codist/drawing@7`，`DRW-0001` rev1）
dispatch/RUN11/receipt.md:7:
dispatch/RUN11/receipt.md:8:## 1. 门禁与验证命令逐条证据
dispatch/RUN11/receipt.md:9:
dispatch/RUN11/receipt.md:10:| 序号 | 命令 | 退出码 | 输出存盘 | 摘要 |
dispatch/RUN11/receipt.md:11:|---|---|---|---|---|
dispatch/RUN11/receipt.md:12:| 1 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `2` | 
`E:\codist_run11\run\calls\01-list.out.txt` | 首轮共 4 条码：阻断 `E_ARCH_STALE`×1（`architecture.adr` 三位 `ADR-001` vs 
`ARCH-0001` 两位 `ADR-01`–`ADR-05` 切片查找不命中）+ 非阻断告警 `W_E2E_COVERS_DECLARED`×2、`W_ARTIFACT_UNUSED_EXEMPT`×1 |
dispatch/RUN11/receipt.md:13:| 2 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `0` | 
`E:\codist_run11\run\calls\02-list.out.txt` | 省略可选 `architecture.adr`（改在图纸正文第 4 节说明；注：`DEC-01` 仅涉 `--root` 
与高水位常量）并同步更新占位与干跑记录 hash 后通过；保留 3 条非阻断告警 |
dispatch/RUN11/receipt.md:14:| 3 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `2` | 
`E:\codist_run11\run\calls\03-full-unsigned.out.txt` | 未签前先跑 `full`，仅报 `E_CONFIRMATION_MISSING`×1（及 3 
条非阻断告警），符合「报缺失后再补签」授权规则 |
dispatch/RUN11/receipt.md:15:| 4 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `0` | 
`E:\codist_run11\run\calls\04-full-signed.out.txt` | 补入授权 `supervisor` 代签后通过；校验器写入 
`drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` seq 5（`drawing.validated`） |
dispatch/RUN11/receipt.md:16:
dispatch/RUN11/receipt.md:17:- **门禁日志**：`E:\codist_run11\run\gates.log` 共 4 行（前缀均为 `RUN11 |`），总调用 4 次，非零 2 次，与 
`run\calls\01..04-*.out.txt` 逐行对应。
dispatch/RUN11/receipt.md:18:- **首轮记账**：`E:\codist_run11\run\first-round.json` 为 `{"total": 4, "codes": 
{"E_ARCH_STALE": 1, "W_ARTIFACT_UNUSED_EXEMPT": 1, "W_E2E_COVERS_DECLARED": 2}}`，与 `01-list.out.txt` 逐条一致。
dispatch/RUN11/receipt.md:19:- **注册表核对**：`E:\codist_run11\drawings\REGISTRY.json` 含 `DRW-0001` rev1，`drawing_hash=13a1d
16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，`prd_hash=3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948
362b0deba75758c1`。
dispatch/RUN11/receipt.md:20:- **账本核对**：`E:\codist_run11\ledger\current.jsonl` 新增第 5 行 `seq=5`、`type="drawing.validated
"`，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`、`json_hash=43be2a532e61e705572e605ac
e89c3bda0c9deb7e77d95377243eb6932947d36`。
dispatch/RUN11/receipt.md:21:
dispatch/RUN11/receipt.md:22:## 2. 沙箱改动清单
dispatch/RUN11/receipt.md:23:
dispatch/RUN11/receipt.md:24:- `E:\codist_run11\drawings\DRW-0001.md`（新建：M1 施工图纸 `codist/drawing@7` rev1，含授权 
`supervisor` `confirmation`；已落账后未做任何原地改写）
dispatch/RUN11/receipt.md:25:- `E:\codist_run11\reviews\DRW-0001.rev1.placeholder.json`（新建：`codist/placeholder@1` 
评审占位，绑定 `drawing_hash`）
dispatch/RUN11/receipt.md:26:- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`（更新：沙箱预置旧文件绑定旧哈希，按 `drawing_relations.py` 
首次注册判据更新为绑定本稿 `drawing_hash` 的作者只读核对记录，明示非独立干跑）
dispatch/RUN11/receipt.md:27:- `E:\codist_run11\docs\progress.md`（更新：记录阶段 4 进展、pin 来源、冷启动边界、`E_ARCH_STALE` 处置及 
`codex-r1` 遗留 P1 阻塞）
dispatch/RUN11/receipt.md:28:- `E:\codist_run11\run\gates.log`（由 `tool\bin\codist.cmd` 自动追加 4 行，未手改）
dispatch/RUN11/receipt.md:29:- `E:\codist_run11\run\calls\01-list.out.txt`、`02-list.out.txt`、`03-full-unsigned.out.txt`
、`04-full-signed.out.txt`（新建：门禁原始输出）
dispatch/RUN11/receipt.md:30:- `E:\codist_run11\run\first-round.json`（新建：首轮 `--stage list` 错误/告警码分布）
dispatch/RUN11/receipt.md:31:- `E:\codist_run11\drawings\DRW-0001.rev1.json`（校验器落盘）
dispatch/RUN11/receipt.md:32:- `E:\codist_run11\drawings\REGISTRY.json`（校验器追加 `DRW-0001` rev1）
dispatch/RUN11/receipt.md:33:- `E:\codist_run11\ledger\current.jsonl`（校验器追加 seq 5 `drawing.validated`）
dispatch/RUN11/receipt.md:34:- `E:\codist_run11\ledger\HEAD.json`（校验器同步更新至 seq 5）
dispatch/RUN11/receipt.md:35:
dispatch/RUN11/receipt.md:36:（未修改 `tool/`、`plugins/`、`prd/`、`arch/`、`reqdiscuss/`、`OWNERS.json`；未创建根 `src/` 或 
`tests/`。）
dispatch/RUN11/receipt.md:37:
dispatch/RUN11/receipt.md:38:## 3. 独立自评审证据与未闭环 P1 说明
dispatch/RUN11/receipt.md:39:
dispatch/RUN11/receipt.md:40:- **r1 评审题目**：`F:\codist\dispatch\RUN11\review-task-r1.md`
dispatch/RUN11/receipt.md:41:- **r1 评审输出**：`F:\codist\dispatch\RUN11\codex-r1.md`（退出码 `0`；结论 `verdict: fail`，`P0=0 / 
P1=3 / P2=3 / P3=3`）
dispatch/RUN11/receipt.md:42:  - 3 条图纸 P1 均已确认属实：① W-17 退出码 4 与冻结 `ledger.py:98`（退 2）不符且目录名不能代替真实 OS 持锁、W-24 `view 
--tier 1` 未提交 SQL 查询；② 18 个负例 `--root` 夹具目录无准备者声明；③ T08 红灯指向 T07 拥有的 `ledger#cmd_view` 且禁止改 T07 核心，无合法改绿路径。
dispatch/RUN11/receipt.md:43:  - 3 条 P2（EP-04/05 `e2e.covers` 复用 T05/T06 下层测试；ADR 三位 vs 两位编号合同冲突与误导 `fix`；缺签示例只写 
`by:"operator"`）与 3 条 P3（`WORKER.md` M8 小节漏写前 8 位哈希校验；`E_TECH_SUBSET` 提取边界缺示例；正文/回执误提 `DEC-01` 承载 ADR 说明）均已记录，其中报告/回执的 
`DEC-01` 误引与“真实返回”过度表述已修正。
dispatch/RUN11/receipt.md:44:  - **为什么未原地修改 `DRW-0001.md` 修复 3 条 P1**：`DRW-0001 rev1` 已先于自评审由 `full` 登记进 
`ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`；原地修改 `rev1` 违反不可变规则（`E_REVISION_REWRITTEN`），而本轮代签授权明文限定仅 
`DRW-0001 rev1 confirmation`、禁止代签 `rev2` 或其它制品。故 3 条图纸 P1 必须保持 open，留待操作员授权升 `rev2` 修复并复审。
dispatch/RUN11/receipt.md:45:- **r2 复核题目**：`F:\codist\dispatch\RUN11\review-task-r2.md`
dispatch/RUN11/receipt.md:46:- **r2 复核输出**：`F:\codist\dispatch\RUN11\codex-r2.md`（退出码 `0`）
dispatch/RUN11/receipt.md:47:  - 图纸本体状态：`fail`（不得派工或开工；原 r1 全范围仍为 `P0=0 / P1=3 / P2=3 / P3=3`，其中归属图纸本体为 `P0=0 / P1=3 / 
P2=1 / P3=1`）。
dispatch/RUN11/receipt.md:48:  - 回执/证据链复核结论：通过「无新增 P0/P1 报告缺陷」（新增 `P0=0 / P1=0 / P2=0 / P3=2`）；认可 `STATUS: blocked` 
与不原地改写 `rev1`、不越权代签 `rev2` 的停机处理。r2 指出的 2 条 `worker-report.md` 措辞 P3（预写 r2 复核描述、“3 处缺口”却编号至④）已在定稿中修正。
dispatch/RUN11/receipt.md:49:
dispatch/RUN11/receipt.md:50:## 4. 未能证明的事项（显式声明）
dispatch/RUN11/receipt.md:51:
dispatch/RUN11/receipt.md:52:1. **未执行任何未来实现或测试代码**：沙箱无根 `src/` 与 `tests/`，26 个 AC case、8 个红灯探针、6 个入口 e2e 与 24 条 wiring 
负例均未实际运行。
dispatch/RUN11/receipt.md:53:2. **图纸施工判据存在 3 条未关闭 P1**：`codex-r1` 指出 W-17/W-24 负例命令失配、18 个负例夹具缺准备者、T08 红灯无合法改绿路径；受 
`rev1` 不可变与仅限 `rev1` 代签授权约束，本轮未升 `rev2` 修复。
dispatch/RUN11/receipt.md:54:3. **无独立第三方图纸终审与无上下文独立干跑**：`reviews/DRW-0001.rev1.placeholder.json` 
仅为债务占位，`dispatch/DRW-0001/dry-run.md` 仅为作者只读自核。
dispatch/RUN11/receipt.md:55:4. **不具备开工条件**：本轮未触发派工与激活（`drawing.activated`），无 `operator` 亲签，且存在 open P1。
dispatch/RUN11/worker-report.md:1:STATUS: blocked
dispatch/RUN11/worker-report.md:2:
dispatch/RUN11/worker-report.md:3:- **阶段与注册**：阶段 4（M1 施工图纸 `codist/drawing@7`）已完成门禁注册（最后命令 `.\tool\bin\codist.cmd 
drawing check drawings/DRW-0001.md`，`exit=0`；已入 `E:\codist_run11\drawings\REGISTRY.json` 与账本 seq 5：`DRW-0001` 
rev1，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`），但 **Codex r1 自评审判图纸本体 `fail`（3 条 
P1 未清）**。因 `rev1` 已落账不可原地改写（`E_REVISION_REWRITTEN`）且代签授权仅限 `DRW-0001 rev1`（禁止代签 `rev2`），按硬规矩如实停机上报阻塞，**不声称图纸自评审 
pass、独立终审 pass 或开工条件**。
dispatch/RUN11/worker-report.md:4:- **对照变量**：对照 RUN10B（M7 + 教学，`gpt-6.1-sol`），本轮同时更换工具/教学至 **M8 HEAD**、施工 agent 为 
**Gemini 4 Neon (High)**（派工标 `gemini-4-neon-high`，agy 通道）；撞墙计数对比须计入模型变量。
dispatch/RUN11/worker-report.md:5:- **规模与 Pin**：任务 8（`T01`–`T08`）、步骤 42（red 8 / green 34）、交付物 17、AC 13（REQ 10）、case 
26、入口 6、接线 24、模块 9。PRD pin 取 `prd/REGISTRY.json` + 账本 seq 2；ARCH pin 取账本 seq 3 `arch.registered` + 
`docs/plan.milestones.json`。
dispatch/RUN11/worker-report.md:6:- **门禁与首轮**：`gates.log` 共 **4 调用 / 2 非零**（`full` 共 2 次：未签报 `E_CONFIRMATION_MISSING` 
不计入改写轮，代签后 exit 0；正文改写 1 轮）。首轮 `--stage list`（与 `run/first-round.json`、`01-list.out.txt` 一致）：`total=4`（阻断 
1：`E_ARCH_STALE: 1`；非阻断告警 3：`W_E2E_COVERS_DECLARED: 2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`）。
dispatch/RUN11/worker-report.md:7:- **要盯的事**：
dispatch/RUN11/worker-report.md:8:  1. **负例码**：静态声明层面 24 条 wiring 覆盖 13 种全仓闭集码（零拒绝/零复用告警），但 `codex-r1` 查出 2 处 P1 
语义失配（W-17 写 `expect_exit: 4` 与冻结 `ledger.py:98` 退出 2 冲突且目录名非真实持锁；W-24 `view --tier 1` 未提交非法 SQL），另有 18 个负例 `--root` 
夹具缺准备者（P1），证明静态闭集门无法兜住「命令真能触发该码」。
dispatch/RUN11/worker-report.md:9:  2. **入口与 e2e**：6 个入口 `invoke` 均为真实 `codist.ledger` 子命令；4 个只读入口同签名 `e2e`，2 
个写态入口（`EP-04`/`EP-05`）用 `e2e.covers` 绑隔离单测（2 条 `W_E2E_COVERS_DECLARED`；`codex-r1` 记 P2：复用 T05/T06 下层单测尚不能证明经过 T07 CLI）。
dispatch/RUN11/worker-report.md:10:  3. **步骤三件套与顺序**：首轮 
`E_STEP_INTENT=0`、`E_DONE_WHEN_NO_FAIL=0`、`E_STEP_CONSUMES_BEFORE_PRODUCE=0`；但 `codex-r1` 查出 T08 red 指向 T07 的 
`ledger#cmd_view` 且禁止改 T07 核心，导致无合法改绿路径（P1）。
dispatch/RUN11/worker-report.md:11:  4. **M8 教学实效与缺口**：`codist-drawing`/`codist-flow`/`DRAWING-CODES.md` 
§8.16/§8.21/§8.22 有效避免结构/八问/步骤/产物顺序坑；`WORKER.md` M8 小节讲清了 `list`/`full` 写盘分界与干跑三件套，但 M8 小节漏提首次注册还查 `drawing_hash` 前 8 
位（P3，第 128 行有提完整 hash）。发现 **3 处教学/工具缺口**：① `drawing_schema` 三位 `ADR-\d{3}` vs `ARCH-0001` 两位 `ADR-01..05` 在 
`slice_digest` 下同版报 `E_ARCH_STALE` 且 `fix` 误导为「ARCH 已升版」（P2）；② 缺签提示示例只写 `by:"operator"` 易误导代签（P2）；③ `E_TECH_SUBSET` 的 
`_arch_names` 句首截断与完整串匹配边界未举正反例（P3）。另附 **1 条流程顺序教训**：先跑 `full` 落账再自评审会导致 `rev1` 锁死，自评审应前置到 `list` 通过与 `full` 落账之间。
dispatch/RUN11/worker-report.md:12:  5. **M8 新判据触发**：切片等价门触发 1 条 `E_ARCH_STALE`；占位门通过（`codist/placeholder@1`）；`@2` 
评审、`preflight`、能力棘轮（无基线）未触发；干跑门因预更新 `dry-run.md` 未报错。
dispatch/RUN11/worker-report.md:13:  6. **退化信号**：无删 case/断言、无伪造已跑、无单一码灌水；但存在上述 3 条施工判据 P1 缺陷，已如实暴露未掩盖。
dispatch/RUN11/worker-report.md:14:- **自评审与阻塞**：共 2 轮。r1（`codex-r1.md`）判 `fail`（全范围 `P0=0 / P1=3 / P2=3 / 
P3=3`）；r2（`codex-r2.md`）复核确认：**回执/证据链通过「无新增 P0/P1 报告缺陷」**（新增 `P0=0 / P1=0 / P2=0 / P3=2`，2 条措辞 P3 已在本定稿修正），**图纸本体仍为 
`fail`（3 条 open P1 未关闭，不得派工或开工）**，需操作员授权升 `DRW-0001 rev2` 修复并复审至 pass。
dispatch/RUN11/worker-report.md:15:- **代签原文与范围**：`{"by":"supervisor","at":"2026-11-24T16:34:30+08:00","drawing_hash":"1
3a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346","capability_ref":"operator@2026-11-23T01:45+08:00:M8 
夜间授权全链代签；范围仅 E:\\codist_run11 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"}`（严格限于 `E:\codist_run11` 
的 `DRW-0001` rev1，未代签 `rev2` 或其它制品）。
rg: src/codist/closure*.py: IO error for operation on src/codist/closure*.py: 文件名、目录名或卷标语法不正确。 (os error 123)

exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A16 '"'^### 30.4'"' 
dispatch/M8/OPS-LOG.md; rg -n -A12 'RUN11 冷启动复跑|RUN11 复核' docs/WORKER.md; rg -n 'def closure_gaps|def .*digest|def 
.*evidence|teaching|def main' src/codist -g 'closure*.py'; rg -n 'tree_sha256|def .*tree|copytree|RUN11' 
dispatch/M8/tools/build_run11.py; rg -n '"'^'"' dispatch/RUN11/run/calls/01-list.out.txt -m 16; rg -n '"'^'"' 
dispatch/M8/REPAIR-02/R04-review-r2.md | Select-Object -Last 20; Test-Path E:/codist_run11/drawings/DRW-0001.md; rg 
--files --hidden -g '"'!**/.git/**'"' -g 'current.jsonl' | Select-Object -First 16; py -B -X utf8 -c \"print('ok')\"" 
in F:\codist
 exited 1 in 334ms:
702:### 30.4 RUN11 冷启动（真实跑，不伪造）
703-
704-- **沙箱**：`E:\codist_run11`，由 `dispatch/M8/tools/build_run11.py` 从 `E:\codist_run5`（04 开工态，账本 seq1–4）构建；换入 M8 HEAD 
的 `tool/src`、`skills/`、`docs/DRAWING-CODES.md`、`docs/WORKER.md`；清掉 run5 的答案与运行记录（见 `run/00-freeze-run11.txt`）。
705-- **被测对象**：`commit=796473d`、`tool_src_tree_sha256=6725658b…`、`plugin_tree_sha256=9471680…`。
706-- **agent**：agy `gemini-4-neon-high` / high（与 RUN10B 的 `gpt-6.1-sol` 不同，这是唯一自变量差异，已在记录与报告里注明）。
707-- **过程**：4 次门禁调用 / 2 非零；首轮 `--stage list` 只报 `E_ARCH_STALE`（ADR 两位命名触发的假阳性）+ 3 条 warning；补签后 `full` exit 0，**图纸 
`DRW-0001` rev1 注册**（沙箱账本 seq5，`drawing_hash=13a1d16d…`）。
708-- **结局**：`STATUS: blocked` —— 图纸已注册，但 worker 自评审 r1 判 fail（图纸本体 3 条 P1：负例命令失配、18 个负例夹具缺准备者、T08 red 无合法改绿路径）。worker 
**拒绝**代签 rev2、拒绝把 r1 的 P1 写成 0，r2 确认回执与证据链无虚假声称。按 `teaching@1` 的 `_check_run_outcome`，`registered` 必须带 review 且 
`p0/p1=0`，所以记录只能写 `outcome=blocked` 且不写 review 块——**不把 P1 抹成 0**。
709-- **记录**：`dispatch/RUN11/run.json`（sha256 `a1cbfa6d…`），证据 16 份（gates.log、first-round.json、REGISTRY、账本副本、4 
次调用原文、两轮评审原文、报告、收据、题面）。
710-- **对比**：RUN10B `gate_nonzero=3` → RUN11 `gate_nonzero=2`；`first_round` 76 条 → 4 条（含 3 条 warning）。
711-
712-### 30.5 M8 收口
713-
714-- `docs/teaching/M8.json`：补 `rerun`（RUN11，`wall_hits=2`，`previous_run=RUN10B`，`previous_hits=3`）与第 4 
条教学增量（`docs/WORKER.md` 182–192，RUN11 复核结论）；`M8-NO-COLDSTART` 从 `waived` 改 `closed`（真跑过了，不再需要豁免）。
715-- `closure check --milestone M8` → **缺口 0**；`closure confirm --milestone M8` → **seq 411 `milestone.closed 
M8`**，写入 `docs/closure/M8.json`（`content_digest=b3ee7224…`）。
716-- 12 道门禁全 0（`11a portability` 曾因 teaching/WORKER 里写了盘符 `E:\codist_run11` 报 `E_PORT_PATH`，改成沙箱名后 0）。
717-- **收口后复核修正（独立只读评审指出）**：`run.json` 的 `prefix.last_hash` 原先误取了跑完后的末条（seq5 的 hash），已改为**开跑前前缀的末条**（seq4 
`214263b9…`，与 RUN10B 同一口径），`ledger_events=4` 不变；`run.json` 新 sha `96318715…`，`docs/teaching/M8.json` 的 
`rerun.record.sha256` 同步。修正后 `closure check --milestone M8` 复跑仍 **0 缺口**；seq411 的 `content_digest=b3ee7224…` 覆盖的是收口判据与 
L1 证据，不含 teaching 记录的字节，收口事件不受影响。
718-- 同日第二次独立只读复核（`dispatch/M8/REPAIR-02/R04-review-r1.md`）：见其结论；首批 P0/P1 已按上面两条修完。
src/codist\closure_model.py:263:def _task_key(drawing: Any, task: Any, evidence_id: Any) -> str:
src/codist\closure_model.py:759:def evidence_entries(
src/codist\closure_model.py:863:def evidence_digest(entries: Sequence[Mapping[str, Any]]) -> str:
src/codist\closure_model.py:887:def content_digest(entries: Sequence[Mapping[str, Any]]) -> str:
src/codist\closure.py:30:    review_debt, run_debt, teaching,
src/codist\closure.py:44:def _evidence_timeout(argv: Sequence[str]) -> int:
src/codist\closure.py:784:def _run_evidence(inputs: Mapping[str, Any], root: Path) -> dict[str, dict[str, Any]]:
src/codist\closure.py:1046:    findings.extend(teaching.closure_gaps(root, milestone, now=now))
src/codist\closure.py:1248:def _write_projection(root: Path, milestone: str, event: Mapping[str, Any], digest: str,
src/codist\closure.py:1377:def main(argv: Sequence[str] | None = None) -> int:
1:"""构建 RUN11 冷启动沙箱：run5 的 04 开工态 + 当前 HEAD 的 tool/skills/docs。
63:def tree_hash(root: Path) -> tuple[int, str]:
96:    shutil.copytree(SRC, DST)
103:        "# progress\n\n（RUN11 冷启动沙箱：04 开工态，进度由工具重新派生）\n", encoding="utf-8", newline="\n")
108:    shutil.copytree(REPO / "src" / "codist", tool)
112:    shutil.copytree(REPO / "skills", skills)
119:    new = 'echo RUN11 ^| %* ^| exit=%RC%'
136:        f"tool_src_tree_sha256: {tool_hash}",
138:        f"plugin_tree_sha256: {plugin_hash}",
1:E_ARCH_STALE /architecture/arch/revision: ARCH-0001 rev1 的消费切片无法与当前 rev1 证明等价，请核对订阅和快照，必要时升 drawing revision 重钉 rev1
2:  fix: 该 ARCH 已升版：图纸升 revision，把 architecture.arch.revision/hash 重钉到最新已注册 revision
3:W_E2E_COVERS_DECLARED /architecture/entrypoints/3/e2e/covers: 入口 EP-04 的 e2e 是测试命令 {python} -m unittest 
tests.test_contract_ledger_rotation.ContractTests.test_valid，与 invoke {python} -m codist.ledger rotate --force --root 
tests/fixtures/m1_ledger 不同签名；按 e2e.covers='codist.ledger' 声明它证明的是 codist.ledger （warning，不 
block）——确认这条测试真的覆盖该模块，能同签名时优先同签名
4:  fix: e2e 用 target + 逐字节规范 unittest 命令声明了它证明的模块；确认 covers 正是 invoke 指向的模块、且这条测试真的覆盖它；能同签名时优先同签名
5:W_E2E_COVERS_DECLARED /architecture/entrypoints/4/e2e/covers: 入口 EP-05 的 e2e 是测试命令 {python} -m unittest 
tests.test_contract_cache_recovery.ContractTests.test_valid，与 invoke {python} -m codist.ledger recover --root 
tests/fixtures/m1_ledger 不同签名；按 e2e.covers='codist.ledger' 声明它证明的是 codist.ledger （warning，不 
block）——确认这条测试真的覆盖该模块，能同签名时优先同签名
6:  fix: e2e 用 target + 逐字节规范 unittest 命令声明了它证明的模块；确认 covers 正是 invoke 指向的模块、且这条测试真的覆盖它；能同签名时优先同签名
7:W_ARTIFACT_UNUSED_EXEMPT /tasks/7/deliverables/0/not_consumed: 交付物 D-01 的产物无人消费已豁免：owner=T08，reason=M1 终态集成测试交付物，供 
M1 里程碑收口复跑与后续 M2 图纸继承消费
8:  fix: 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed
4941:dispatch/RUN11/worker-report.md:12:  5. **M8 新判据触�?*：切片等价门触发 1 
�?`E_ARCH_STALE`；占位门通过（`codist/placeholder@1`）；`@2` 
4942:评审、`preflight`、能力棘轮（无基线）未触发；干跑门因预更�?`dry-run.md` 未报错�?
4943:dispatch/RUN11/worker-report.md:13:  6. **退化信�?*：无�?case/断言、无伪造已跑、无单一码灌水；但存在上�?3 条施工判�?P1 缺陷，已如实暴露未掩盖�?
4944:dispatch/RUN11/worker-report.md:14:- **自评审与阻塞**：共 2 轮。r1（`codex-r1.md`）判 `fail`（全范围 `P0=0 / P1=3 / P2=3 / 
4945:P3=3`）；r2（`codex-r2.md`）复核确认：**回执/证据链通过「无新增 P0/P1 报告缺陷�?*（新�?`P0=0 / P1=0 / P2=0 / P3=2`�? 条措�?P3 
已在本定稿修正）�?*图纸本体仍为 
4946:`fail`�? �?open P1 未关闭，不得派工或开工）**，需操作员授权升 `DRW-0001 rev2` 修复并复审至 pass�?
4947:dispatch/RUN11/worker-report.md:15:- 
**代签原文与范�?*：`{"by":"supervisor","at":"2026-11-24T16:34:30+08:00","drawing_hash":"1
4948:3a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346","capability_ref":"operator@2026-11-23T01:45+08:00
:M8 
4949:夜间授权全链代签；范围仅 E:\\codist_run11 �?DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终�?pass 
或开工许可�?}`（严格限�?`E:\codist_run11` 
4950:�?`DRW-0001` rev1，未代签 `rev2` 或其它制品）�?
4951:rg: src/codist/closure*.py: IO error for operation on src/codist/closure*.py: 文件名、目录名或卷标语法不正确�?(os error 123)
4952:
4953:exec
4954:"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A16 '"'^### 30.4'"' 
4955:dispatch/M8/OPS-LOG.md; rg -n -A12 'RUN11 冷启动复跑|RUN11 复核' docs/WORKER.md; rg -n 'def closure_gaps|def 
.*digest|def 
4956:.*evidence|teaching|def main' src/codist -g 'closure*.py'; rg -n 'tree_sha256|def .*tree|copytree|RUN11' 
4957:dispatch/M8/tools/build_run11.py; rg -n '"'^'"' dispatch/RUN11/run/calls/01-list.out.txt -m 16; rg -n '"'^'"' 
4958:dispatch/M8/REPAIR-02/R04-review-r2.md | Select-Object -Last 20; Test-Path E:/codist_run11/drawings/DRW-0001.md; 
rg 
4959:--files --hidden -g '"'!**/.git/**'"' -g 'current.jsonl' | Select-Object -First 16; py -B -X utf8 -c 
\"print('ok')\"" 
4960:in F:\codist
True
ledger\current.jsonl
tests\fixtures\close-cycle\ledger\current.jsonl
tests\fixtures\task-freeze\ledger\current.jsonl
tests\fixtures\tampered\ledger\current.jsonl
tests\fixtures\stale-plan\ledger\current.jsonl
tests\fixtures\skip-resume\ledger\current.jsonl
tests\fixtures\skip-resume\bad-state\ledger\current.jsonl
tests\fixtures\skip-resume\bad-fold\ledger\current.jsonl
tests\fixtures\scope-change\ledger\current.jsonl
tests\fixtures\audit\waived-bad\ledger\current.jsonl
tests\fixtures\scope-change\bad-no-record\ledger\current.jsonl
tests\fixtures\audit\waived\ledger\current.jsonl
tests\fixtures\audit\stale-prd\ledger\current.jsonl
tests\fixtures\plan\clean\ledger\current.jsonl
tests\fixtures\review\p2-debt\closed\ledger\current.jsonl
dispatch\A1-DRW-0014\run\plan-fixture\ledger\current.jsonl
No installed Python found!

exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -e 'RUN11' -e 'M9-DRYRUN' -e '假阳性' 
docs/WORKER.md; rg -n -A15 '"'^def tree_hash'"' dispatch/M8/tools/build_run11.py; rg -n -A28 '"'^def 
(evidence_digest|content_digest)'"' src/codist/closure_model.py; rg -n 'def .*check|def closure_gaps|def .*gaps|def 
.*assess|_run_evidence|def .*confirm' src/codist/closure.py src/codist/teaching.py; rg -n 
'cases|"'^```|"steps"|"entrypoints"|"acceptance"|"deliverables"|"wiring"'"' E:/codist_run11/drawings/DRW-0001.md | 
Select-Object -First 40; Get-ChildItem -Name -Directory -Force | Select-Object -First 30; Get-Command node; rg -n 'Ran 
|"'^OK|''^FAILED'"' dispatch/M8/fullsuite-final4.log dispatch/M8/fullsuite-final3.log; rg -n '394|454|6 tests|6/6' 
dispatch/M8/REPAIR-02/R03C/report.md; rg -n '459|428' dispatch/M8/REPAIR-02/R02/report.md; rg -n 
'\"(gate_nonzero|total|run_id|wall_hits)\"' dispatch/RUN10B/run.json docs/teaching/M7.json" in F:\codist
 succeeded in 377ms:
182:### M8 冷启动复跑（RUN11）复核结论
185:  锁死（`E_REVISION_REWRITTEN`），此后再自评审发现的图纸问题只能靠升 revision，不能原地改。RUN11 因此停在
188:  授权范围；RUN11 只签了 `codist_run11` 的 `DRW-0001` rev1，明确拒绝代签 rev2。
189:- **干跑记录不能由被派 worker 自己写**：RUN11 用预置的 `dispatch/DRW-0001/dry-run.md` 让干跑门空转；
190:  干跑记录只能由督导或工具在注册前落盘（M9 债 `M9-DRYRUN-SELFWRITE`）。
192:  会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向"ARCH 已升版"）；按 ARCH 实际命名写，M9 修（`M9-ARCH-STALE-ADR`）。
63:def tree_hash(root: Path) -> tuple[int, str]:
64-    files = sorted(
65-        p for p in root.rglob("*")
66-        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
67-    )
68-    digest = hashlib.sha256()
69-    for path in files:
70-        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
71-        digest.update(b"\n")
72-        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
73-        digest.update(b"\n")
74-    return len(files), digest.hexdigest()
75-
76-
77-def ledger_facts(root: Path) -> tuple[int, str]:
78-    lines = [line for line in (root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines() if 
line.strip()]
863:def evidence_digest(entries: Sequence[Mapping[str, Any]]) -> str:
864-    """证据摘要：按 8 个稳定字段排序后取 sha256。
865-
866-    ``output_sha256`` 由 io 层在归一化输出上计算（抹掉耗时、用例数、账本事件数、
867-    绝对根路径）；本函数只做排序与规范化，不读时间、不读路径、不读随机量。
868-    这是**历史比对键**（不是幂等键：幂等按 ``milestone_id``）；数字折叠是有意的，见 ``content_digest``。
869-    ``self_skipped`` 单列进投影：否则"自指跳过"与"启动失败且输出为空"会撞同一个摘要。
870-    """
871-    projected = [{
872-        "kind": _text(entry.get("kind")),
873-        "drawing": _text(entry.get("drawing")),
874-        "task": _text(entry.get("task")),
875-        "id": _text(entry.get("id")),
876-        "cmd": entry.get("cmd"),
877-        "expect_exit": entry.get("expect_exit"),
878-        "actual_exit": entry.get("actual_exit"),
879-        "self_skipped": bool(entry.get("self_skipped")),
880-        "output_sha256": entry.get("output_sha256"),
881-    } for entry in entries]
882-    projected.sort(key=lambda item: json.dumps(
883-        item, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
884-    return sha256_hex(canonical_bytes(projected))
885-
886-
887:def content_digest(entries: Sequence[Mapping[str, Any]]) -> str:
888-    """内容摘要：与 ``evidence_digest`` 同字段，但用保留有效数字的 ``content_sha256``。
889-
890-    公开在 ``check``/``confirm --json`` 的 ``content_digest`` 里，供评审比对；
891-    不参与幂等键，因此测试套件增长不会让它和冻结事件打架。
892-    """
893-    projected = [{
894-        "kind": _text(entry.get("kind")),
895-        "drawing": _text(entry.get("drawing")),
896-        "task": _text(entry.get("task")),
897-        "id": _text(entry.get("id")),
898-        "cmd": entry.get("cmd"),
899-        "expect_exit": entry.get("expect_exit"),
900-        "actual_exit": entry.get("actual_exit"),
901-        "self_skipped": bool(entry.get("self_skipped")),
902-        "content_sha256": entry.get("content_sha256"),
903-    } for entry in entries]
904-    projected.sort(key=lambda item: json.dumps(
905-        item, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
906-    return sha256_hex(canonical_bytes(projected))
src/codist/teaching.py:95:def _bound_file(checks: _Checks, ref: dict, prefix: str, root: Path, *, load: bool = False) 
-> tuple[Path | None, bytes | None]:
src/codist/teaching.py:118:def _check_run_record(checks: _Checks, ref: dict, root: Path, now: str | None, run_id: str 
| None, wall_hits: int | None) -> None:
src/codist/teaching.py:209:def _recount_gate_evidence(checks: _Checks, evidence: list, prefix: str, root: Path, 
run_id: str | None) -> tuple[int, int] | None:
src/codist/teaching.py:238:def _gate_log_counts(checks: _Checks, path: str, ref_path: str, contents: bytes, run_id: 
str) -> tuple[int, int] | None:
src/codist/teaching.py:256:def _check_run_outcome(checks: _Checks, record: dict, prefix: str, outcome: str | None) -> 
None:
src/codist/teaching.py:389:def closure_gaps(root: str | Path, milestone: str, *, now: str | None = None) -> 
list[dict[str, Any]]:
src/codist/closure.py:541:def _drawing_check_writes(argv: Sequence[str]) -> bool:
src/codist/closure.py:784:def _run_evidence(inputs: Mapping[str, Any], root: Path) -> dict[str, dict[str, Any]]:
src/codist/closure.py:808:def check_debt_tables(
src/codist/closure.py:973:def check_align_retires(
src/codist/closure.py:1043:    results = _run_evidence(inputs, root)
src/codist/closure.py:1221:def check(milestone: str, root: Path, as_json: bool = False, *, now: str) -> int:
src/codist/closure.py:1315:def confirm(milestone: str, root: Path, as_json: bool = False, *, now: str) -> int:
34:```codist-drawing
200:    "entrypoints": [
318:    "wiring": [
692:      "steps": [
738:      "deliverables": [
952:      "steps": [
1046:      "deliverables": [
1349:      "steps": [
1394:      "deliverables": [
1566:      "steps": [
1612:      "deliverables": [
1798:      "steps": [
1892:      "deliverables": [
2160:      "steps": [
2230:      "deliverables": [
2435:      "steps": [
2505:      "deliverables": [
2792:      "steps": [
2911:      "deliverables": [
3250:```
.git
.tmp-prd-bump
arch
dispatch
docs
drawings
ledger
prd
reqdiscuss
reviews
run
scripts
skills
src
tests
worker
__pycache__

CommandType     Name                                               Version    Source                                   
-----------     ----                                               -------    ------                                   
Application     node.exe                                           24.14.0.0  C:\Program Files\nodejs\node.exe         
dispatch/M8/fullsuite-final3.log:679:Ran 3632 tests in 1003.884s
dispatch/M8/fullsuite-final3.log:681:FAILED (failures=20, skipped=3)
dispatch/M8/fullsuite-final4.log:455:Ran 3632 tests in 1078.911s
dispatch/M8/fullsuite-final4.log:457:OK (skipped=3)
6:- `test_gate_liveness`：**6/6 OK**（`54.664s`）
7:- 夹具与三分类等式：`394 True 454 True [] []`
20:| `EDIT_CANDIDATE` 回填 | 升序加回 `BLOCK_WORKER_CONTEXT`、`BLOCK_WORKER_DENYLIST`；总数 **394**，有序无重复，UTF-8 LF | 
[emitted-codes.json](file:///F:/codist/tests/fixtures/emitted-codes.json#L5-L7) |
22:| 实测证据 | `test_gate_liveness` **6/6 OK**；三分类等式 `394 True 454 True [] []`；12 道门禁 **12/12 `exit=0`** | 
[evidence.log](file:///F:/codist/dispatch/M8/REPAIR-02/R03C/evidence.log) |
4:已完成 `REPAIR-02/R02`（能力基线补齐 31 条：428 → 459），回执已落盘至 [report.md](file:///F:/codist/dispatch/M8/REPAIR-02/R02/report.md)。
8:  - [docs/capability-baseline.json](file:///F:/codist/docs/capability-baseline.json)：按 `capability` 升序插入 31 
条映射，`ratchet.total=459`，`frozen_at="2026-11-24"`，新摘要 
`dbee30d8386c41a51a1f004abc8ce79cbbc2ea2571577591e5359379cbab115b`。
10:  - [tests/test_capability_claim_binding.py](file:///F:/codist/tests/test_capability_claim_binding.py#L55-L60)：两处 
`428` 同步为 `459`，补齐 M8 收口注释。
docs/teaching/M7.json:13:    "run_id": "RUN10",
docs/teaching/M7.json:14:    "wall_hits": 2,
dispatch/RUN10B/run.json:3:  "run_id": "RUN10B",
dispatch/RUN10B/run.json:19:  "gate_nonzero": 3,
dispatch/RUN10B/run.json:21:    "total": 76,



**Finding closure_gaps path**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-Command python* -All; where.exe /R 
C:\\Users\\cui\\AppData\\Local\\Programs python.exe; rg -n -A80 '"'^def closure_gaps'"' src/codist/teaching.py; rg -n 
'selfwrite|DRYRUN-SELFWRITE|ARCH-STALE-ADR|干跑记录只能|E_REVISION_REWRITTEN|capability_ref|ADR-\\\\d\\{3\\}' 
src/codist/drawing_schema.py docs/WORKER.md dispatch/RUN11/codex-r1.md dispatch/RUN11/receipt.md; rg -n 
'R04-review-r1|首批 P0' -g '"'!R04-review-r2.md'"' dispatch/M8; git log -8 --oneline; git ls-files 
dispatch/M8/REPAIR-02; rg -n 'tool_hash|plugin_hash|tool =|skills =' dispatch/M8/tools/build_run11.py; rg -n 
'digest|\"evidence\"|\"event\"' docs/closure/M8.json | Select-Object -First 5; rg -n 'RUN10B' docs/teaching -g 
'*.json' | Select-Object -First 12" in F:\codist
 succeeded in 513ms:

CommandType     Name                                               Version    Source                                   
-----------     ----                                               -------    ------                                   
Application     python.exe                                         0.0.0.0    C:\Users\cui\AppData\Local\Microsoft\W...
Application     python3.exe                                        0.0.0.0    C:\Users\cui\AppData\Local\Microsoft\W...
Application     pythonw.exe                                        0.0.0.0    C:\Users\cui\AppData\Local\Microsoft\W...
����: �ܾ����ʡ�

389:def closure_gaps(root: str | Path, milestone: str, *, now: str | None = None) -> list[dict[str, Any]]:
390-    """把每条教学问题投影为一个 L1 收口缺口。"""
391-    number = _milestone_number(milestone)
392-    if number is None or number < 7:
393-        return []
394-    try:
395-        materials = load_materials(root, milestone)
396-    except TeachingError as exc:
397-        problems = [{"code": exc.code, "message": exc.detail}]
398-    else:
399-        problems = require_increment(milestone, materials, root=root, now=now)
400-    return [{"level": "L1", "subject": f"teaching:{milestone}", "detail": problem["message"], "gap": True, "code": 
problem["code"]} for problem in problems]
dispatch/RUN11/codex-r1.md:16:| **④ 代签授权** | `drawings/DRW-0001.md:3243` 的 `by` 为 `supervisor`，`at` 为 **2026-11-24 
16:34:30 +08:00**，`capability_ref` 解码后与题给授权原文逐字相同，包括路径、空格和句末标点。`run/calls/03-full-unsigned.out.txt:7` 先报 
`E_CONFIRMATION_MISSING`；第 4 次 `full` 才成功。`ledger/current.jsonl:5` 注册于 **16:34:30.393 +08:00**，与签署时间同秒。所审账本中 RUN11 
只新增该图 rev1 的验证事件；未发现本轮给其他制品代签或使用 `by: "operator"`。历史 ARCH 签名属于更早的 seq 3，不是本轮代签。 |
docs/WORKER.md:185:  锁死（`E_REVISION_REWRITTEN`），此后再自评审发现的图纸问题只能靠升 revision，不能原地改。RUN11 因此停在
docs/WORKER.md:187:- **待签提示里的 `by: "operator"` 只是示例**：代签必须先拿到带 `capability_ref` 的操作员授权，并严格只签
docs/WORKER.md:190:  干跑记录只能由督导或工具在注册前落盘（M9 债 `M9-DRYRUN-SELFWRITE`）。
docs/WORKER.md:191:- **ADR 命名**：ARCH 用两位 `ADR-01…05`、而 `drawing_schema` 按三位 `ADR-\d{3}` 校验时，`slice_digest`
docs/WORKER.md:192:  会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向"ARCH 已升版"）；按 ARCH 实际命名写，M9 修（`M9-ARCH-STALE-ADR`）。
dispatch/RUN11/receipt.md:44:  - **为什么未原地修改 `DRW-0001.md` 修复 3 条 P1**：`DRW-0001 rev1` 已先于自评审由 `full` 登记进 
`ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`；原地修改 `rev1` 违反不可变规则（`E_REVISION_REWRITTEN`），而本轮代签授权明文限定仅 
`DRW-0001 rev1 confirmation`、禁止代签 `rev2` 或其它制品。故 3 条图纸 P1 必须保持 open，留待操作员授权升 `rev2` 修复并复审。
src/codist/drawing_schema.py:76:ADR_ID_PATTERN = r"ADR-\d{3}"
src/codist/drawing_schema.py:257:        _unknown(confirmation, frozenset({"by", "at", "drawing_hash", 
"capability_ref"}), "/confirmation", findings)
src/codist/drawing_schema.py:261:             ("drawing_hash", is_str, "字符串"), ("capability_ref", is_str, "字符串")),
src/codist/drawing_schema.py:698:    重复报 ``E_REVISION_REWRITTEN``。
src/codist/drawing_schema.py:715:            add(findings, "E_REVISION_REWRITTEN", "/revision",
src/codist/drawing_schema.py:743:        capability = confirmation.get("capability_ref")
src/codist/drawing_schema.py:745:            add(findings, "E_CONFIRMATION_BY_INVALID", "/confirmation/capability_ref",
src/codist/drawing_schema.py:746:                "supervisor 代签必须带非空 capability_ref")
dispatch/M8\OPS-LOG.md:718:- 同日第二次独立只读复核（`dispatch/M8/REPAIR-02/R04-review-r1.md`）：见其结论；首批 P0/P1 已按上面两条修完。
dispatch/M8\REPAIR-02\R04-review-task.md:22:写 `dispatch/M8/REPAIR-02/R04-review-r1.md`：先给 `P0/P1/P2/P3` 
计数与一句结论，再逐条列证据（文件:行）。发现"把没发生的事写成发生"的一律 P0。最后一句回答：**这批收口事实能否作为 M8 已收口的证据**。
796473d M8 收口 R03：门禁全码三分类补齐 31 条 + 4 条改判（test_gate_liveness 6/6）
659e509 M8 收口 R02：能力基线补齐 31 条（428→459，摘要同步；6 条测试转绿）
5031164 M8 收口 R01：ARCH 投影补 rev29-31 + PRD rev37 代签豁免（14/14 测试、12/12 门禁）
3b591dd OPS-LOG §29：E4 结果（30→10 红、四组真债）与 M8 真实状态（closure 仅剩 teaching /rerun 冷启动）；附两次全量日志
3878d87 E4 收口：全量红项 30→10（0 errors），21 处派生漂移/契约文档/历史夹具按事实更新，golden 重生成；余 10 项分四组真阻塞（能力认领 24 条、门禁分类 33 码、ARCH 注册表 
rev29-31、PRD 签署）留裁判定
c164e82 通道切换：新增 agy 派工器（gemini-4-neon-high/high，含 auto-denied fail-closed）；实测 agy 可用但 channel_adapter 的 agy 配方在 1.5.14 
上坏（记 M8-AGY-ADAPTER-ARGV）；M8 教学材料与 WORKER.md 的 M8 一节
c1fd993 DRW-0024 rev2 关图（seq410）：干跑记录按 F01 新门禁重写并逐条处置；rev3 重钉因 impact@2 的 cone 钉死快照与 amend 互锁而放弃，记两条 M9 欠账
37994f0 AC-23 夹具入库：dispatch/DRW-9997/T01（束 694 字节 + sample.py + task.diff + 当轮快照/作答），使 reviews/RV-0007 的正例在干净检出可复验
dispatch/M8/REPAIR-02/R01/order.json
dispatch/M8/REPAIR-02/R01/prompt.md
dispatch/M8/REPAIR-02/R01/report.md
dispatch/M8/REPAIR-02/R01/report.md.done.json
dispatch/M8/REPAIR-02/R01/review-r1.md
dispatch/M8/REPAIR-02/R02/attempt1.done.json
dispatch/M8/REPAIR-02/R02/order.json
dispatch/M8/REPAIR-02/R02/prompt.md
dispatch/M8/REPAIR-02/R02/report.md
dispatch/M8/REPAIR-02/R02/report.md.done.json
dispatch/M8/REPAIR-02/R02/review-r1.md
dispatch/M8/REPAIR-02/R03/order.json
dispatch/M8/REPAIR-02/R03/prompt.md
dispatch/M8/REPAIR-02/R03/report.md
dispatch/M8/REPAIR-02/R03B/order.json
dispatch/M8/REPAIR-02/R03B/prompt.md
dispatch/M8/REPAIR-02/R03B/review-r1.md
dispatch/M8/REPAIR-02/R03B/review-r2.md
dispatch/M8/REPAIR-02/R03C/order.json
dispatch/M8/REPAIR-02/R03C/prompt.md
dispatch/M8/REPAIR-02/R03C/report.md
dispatch/M8/REPAIR-02/R03C/report.md.done.json
dispatch/M8/REPAIR-02/R03C/review-r1.md
106:    tool = DST / "tool" / "src" / "codist"
109:    skills = DST / "plugins" / "codist" / "skills"
124:    tool_files, tool_hash = tree_hash(DST / "tool" / "src")
125:    plugin_files, plugin_hash = tree_hash(DST / "plugins" / "codist")
136:        f"tool_src_tree_sha256: {tool_hash}",
138:        f"plugin_tree_sha256: {plugin_hash}",
144:        "sandbox": str(DST), "tool_files": tool_files, "tool_tree": tool_hash,
145:        "plugin_files": plugin_files, "plugin_tree": plugin_hash,
5:  "content_digest": "b3ee72246204c31f0e2e484b975c819781a91a9bf7861f70ad9fe60cfd4a6b96",
7:  "evidence": [
648:      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
666:      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
1014:      "cmd": "{python} -m unittest 
tests.test_arch_rubric.ArchRubric.test_arch_lenses_read_from_report_and_evidenced_p1",
docs/teaching\M8.json:38:    "previous_run": "RUN10B",
docs/teaching\M7B.json:25:    "run_id": "RUN10B",
docs/teaching\M7B.json:31:      "path": "dispatch/RUN10B/run.json",
docs/teaching\M7B.json:46:      "reason": "操作员明确不�?M7B 新跑冷启动；复用 RUN10B，不伪造新 run"



**Preparing script execution**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-ChildItem C:/ -Name -Directory | 
Select-String -Pattern 'py|Program|tools'; Get-ChildItem E:/ -Directory -Name | Select-String -Pattern 
'python|env|tools'; rg -n 'def canonical_bytes|def drawing_hash|def _text\\(' src/codist; rg -n 
'\"ac|\"case|\"acceptance' E:/codist_run11/drawings/DRW-0001.md | Select-Object -First 16; rg -n 
'dry-run|预置|作者自核|订阅|ADR-01|ADR-001' dispatch/RUN11/receipt.md dispatch/RUN11/codex-r1.md; Get-ChildItem run -File 
-Name; Get-ChildItem dispatch/M8/REPAIR-02 -File -Name; Get-ChildItem E:/codist_run11 -Name; rg -n 'check.*M8|check 
--milestone|closure_gaps' dispatch/M8/tools; rg -n 'Ran 6 tests|394 True|454 True|exit=0' 
dispatch/M8/REPAIR-02/R03C/evidence.log | Select-Object -Last 16; rg -n 'def |CLOSED|previous_hits' 
src/codist/teaching.py | Select-Object -Last 33" in F:\codist
 succeeded in 395ms:

Program Files
Program Files (x86)
src/codist\arch_contract.py:23:def _text(value: Any) -> bool:
src/codist\arch_review.py:91:def _text(value: Any) -> str:
src/codist\canonical.py:24:def canonical_bytes(value: Any) -> bytes:
src/codist\checklist.py:74:def _text(value: Any) -> str:
src/codist\arch_rubric.py:65:def _text(value: Any) -> bool:
src/codist\closure_model.py:95:def _text(value: Any) -> str:
src/codist\decision.py:89:def _text(record: dict[str, Any], key: str) -> str:
src/codist\declarations.py:110:def drawing_hash(block: dict[str, Any]) -> str:
src/codist\review_lenses.py:44:def _text(value):
src/codist\submit.py:38:def _text(value: object, field: str) -> str:
src/codist\worker_receipt.py:43:def _text(value: object, key: str) -> str:
dispatch/RUN11/codex-r1.md:13:| **① 图纸忠实性** | `docs/plan.milestones.json:112` 的 M1 恰为 `REQ-01`–`REQ-09`、`REQ-101`；从 
`prd/PRD-0001.rev1.json` 按这些 REQ 反查，恰得 `AC-01`–`AC-09`、`AC-101`、`AC-106`–`AC-108`，与 `drawings/DRW-0001.md:7` 及任务 
`traces` 双向一致。13 个 AC 均由一个任务整领；26/26 个 case 的 `cmd` 和 `expect_exit` 在所属任务的 green 步逐字匹配，并绑定 `expected` 与 
`done_when.evidence`。8 个任务均先 red（期望 1）后 green（期望 0）。24 条 wiring 有 24 条不同的负例命令、13 
种码，**不是单一码灌水，但也不等于逐边正确**。`dispatch/DRW-0001/dry-run.md:3` 明示为作者自核；`reviews/DRW-0001.rev1.placeholder.json:7` 
绑定同一完整哈希并明确是评审债务。两者均未冒称独立干跑、终审通过或开工许可。 |
dispatch/RUN11/codex-r1.md:28:| **P2** | 
`tool/src/codist/drawing_schema.py:76`、`tool/src/codist/slice_digest.py:239`、`run/calls/01-list.out.txt:1` | 图纸 ADR 
强制三位，而 `arch/ARCH-0001.md:1588` 起使用两位 `ADR-01`–`ADR-05`。切片按字符串精确查找，订阅缺项即不能证明等价；首轮实际显示 **rev1 对 rev1**，下一行 `fix` 
却称“ARCH 已升版”。最终省略可选字段解决了注册阻断，没有解决编号合同冲突。 | 统一编号或定义显式兼容映射；诊断区分“订阅不存在”与“上游升版”。不要建议对同一 rev 盲目重钉。 |
dispatch/RUN11/receipt.md:12:| 1 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `2` | 
`E:\codist_run11\run\calls\01-list.out.txt` | 首轮共 4 条码：阻断 `E_ARCH_STALE`×1（`architecture.adr` 三位 `ADR-001` vs 
`ARCH-0001` 两位 `ADR-01`–`ADR-05` 切片查找不命中）+ 非阻断告警 `W_E2E_COVERS_DECLARED`×2、`W_ARTIFACT_UNUSED_EXEMPT`×1 |
dispatch/RUN11/receipt.md:26:- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`（更新：沙箱预置旧文件绑定旧哈希，按 `drawing_relations.py` 
首次注册判据更新为绑定本稿 `drawing_hash` 的作者只读核对记录，明示非独立干跑）
dispatch/RUN11/receipt.md:54:3. **无独立第三方图纸终审与无上下文独立干跑**：`reviews/DRW-0001.rev1.placeholder.json` 
仅为债务占位，`dispatch/DRW-0001/dry-run.md` 仅为作者只读自核。
00-baseline-unittest-all.out
00-check-0020-rev2.json
00-check-0021-rev2.json
01-ac152.out
01-arch-check.out
01-check-0020-pre-dryrun.json
01-check-0020.out
01-full.out
01-grep-before.out
01-ms-check.out
01-review-check.out
01-seal-before.out
02-check-0021-pre-dryrun.json
02-check-0021.out
02-debt-check.out
02-grep-after.out
02-ms-propose.out
02-plan-write.out
02-prd-check.out
02-seal-after.out
02-stale-exit.out
03-arch-check.out
03-plan-check.out
03-retro-tests.out
03-review-check-rev2.json
03-review-check.out
03-scan-real.out
03-sources.out
03-tests.out
03b-scan-real-json.out
03c-closure-facts.out
04-claims.out
04-doctor.out
04-tests.out
04-unittest-all.out
05-arch.out
05-dryrun-results.json
05-ledger.out
05-prd-check.out
05-unittest-all.out
05b-prd-check-prd.out
06-arch-check.out
06-doctor.out
06-ledger.out
06-ms.out
06-rev2-hashes.json
07-codex-0020-r1.md
07-prd.out
07-review-check-five.out
07-review-selfcheck.out
07-targeted-tests.out
08-codex-0021-r1.md
08-review-check.out
09-codex-0020-r2.md
10-codex-0021-r2.md
gates.log
_codex-r1-console.log
_codex-r2-console.log
_codex-r3-console.log
R04-review-r2.md
R04-review-task.md
.agents
arch
dispatch
docs
drawings
ledger
plugins
prd
reqdiscuss
reviews
run
tool
AGENTS.md
OWNERS.json
2:exit=0
26:Ran 6 tests in 54.664s
31:exit=0
32:394 True 454 True [] []
35:exit=0
36:02 prd           exit=0  ]
37:03 sources       exit=0  codist：全部章节都有判�?38:04 claims        exit=0  
39:05 arch          exit=0  W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
40:06 milestones    exit=0  
41:07a impact       exit=0  记录可用：arch/impacts/PRD-0001.rev37__ARCH-0001.rev31.json（等�?none�?42:07b cone         exit=0 
 impact@2 校验通过（全仓）
43:08 doctor        exit=0  host: ok (credentials: set)
44:10 plan          exit=0  docs\PROGRESS.md 与派生结果一�?45:11a portability  exit=0  清理 0 处，冻结 74 �?46:11b ledger       
exit=0  
47:12 review debt   exit=0  补审绑定：verified 1 条、superseded 12 条、unconsumed 0 �?
24:    def __init__(self, code: str, detail: str) -> None:
28:def _milestone_number(milestone: str) -> int | None:
32:def _document_lines(root: Path, doc: str) -> int:
42:def _in_document(value: str, count: int) -> bool:
52:def _pointer(prefix: str, key: str) -> str:
56:    def __init__(self) -> None:
59:    def problem(self, code: str, path: str, message: str) -> None:
62:    def field(self, row: dict, key: str, prefix: str, expected: type, *,
83:    def keys(self, row: dict, prefix: str, *allowed: str) -> None:
87:def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
95:def _bound_file(checks: _Checks, ref: dict, prefix: str, root: Path, *, load: bool = False) -> tuple[Path | None, 
bytes | None]:
118:def _check_run_record(checks: _Checks, ref: dict, root: Path, now: str | None, run_id: str | None, wall_hits: int 
| None) -> None:
209:def _recount_gate_evidence(checks: _Checks, evidence: list, prefix: str, root: Path, run_id: str | None) -> 
tuple[int, int] | None:
238:def _gate_log_counts(checks: _Checks, path: str, ref_path: str, contents: bytes, run_id: str) -> tuple[int, int] | 
None:
256:def _check_run_outcome(checks: _Checks, record: dict, prefix: str, outcome: str | None) -> None:
282:def require_increment(milestone: str, materials: Any, *, root: str | Path = ".", now: str | None = None) -> 
list[dict[str, str]]:
289:    def documents(rows: list, prefix: str, *, increment: bool) -> None:
345:        if comparison_required or "previous_hits" in rerun:
346:            field(rerun, "previous_hits", "/rerun", int)
372:def load_materials(root: str | Path, milestone: str) -> dict[str, Any]:
389:def closure_gaps(root: str | Path, milestone: str, *, now: str | None = None) -> list[dict[str, Any]]:



**Locating closure payload**
codex
已核对门禁原文和两轮评审，接下来独立复算图纸规模、证据哈希和收口摘要。
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@'
const fs=require('fs'),crypto=require('crypto');const read=p=>fs.readFileSync(p,'utf8').replace(/"'^'"\\uFEFF/,''),json
=p=>JSON.parse(read(p)),hash=s=>crypto.createHash('sha256').update(s).digest('hex');const root='E:/codist_run11/', dr=J
SON.parse(read(root+'drawings/DRW-0001.md').split('"'```codist-drawing'"')[1].split('"'```'"')[0]),r=json('dispatch/RUN
11/run.json'), c=json('docs/closure/M8.json'),ev=read('ledger/current.jsonl').trim().split('\\n').map(JSON.parse).find(
x=>x.seq===411);console.log('closure',Object.keys(c),ev&&Object.keys(ev),ev&&Object.keys(ev.payload||{})); console.log(
'dr',Object.keys(dr),Object.keys(dr.tasks[0]),JSON.stringify(dr.tasks[0].traces),Object.keys(dr.architecture));console.
log('shape',dr.tasks.length,dr.tasks.flatMap(t=>t.steps).length,dr.tasks.flatMap(t=>t.deliverables).length,dr.architect
ure.entrypoints.length,dr.architecture.wiring.length);console.log('evidence',r.evidence.length,r.evidence.filter(e=>has
h(fs.readFileSync(e.path))"'!==e.sha256),r.evidence.filter(e=>e.path.endsWith('"'/gates.log')).length);console.log('rec
ord',hash(fs.readFileSync('dispatch/RUN11/run.json'))); for(const t of json('docs/teaching/M8.json').increments)console
.log(t.doc,t.lines,read(t.doc).trimEnd().split('\\n').length);console.log('ledger curr 
len',read('ledger/current.jsonl').trimEnd().split('\\n').length);console.log('ev 
sample',ev&&JSON.stringify(ev).slice(0,900));console.log('files',fs.readdirSync('dispatch/M8/tools')); 
console.log('snapshot',fs.readdirSync(root+'drawings'));console.log('diff 
event',c.evidence.length,ev&&JSON.stringify(ev.payload?.evidence)===JSON.stringify(c.evidence)); 
console.log('python',process.env.PYTHON,process.env.CODEX_HOME);console.log('keys 
prd',Object.keys(json(root+'prd/PRD-0001.rev1.json')));
'@ | node; rg -n -A11 'def canonical_bytes|def drawing_hash|def _text\\(' src/codist/canonical.py 
src/codist/declarations.py src/codist/closure_model.py | Select-Object -First 33; rg -n -A24 'def tree_hash' 
dispatch/M8/tools/build_run11.py; rg -n 'py.exe|python.exe' dispatch/M8/fullsuite-final4.log | Select-Object -First 1; 
Get-ChildItem Env: | Where-Object Name -match 'PYTHON|CODEX_DEP|UV_PYTHON'" in F:\codist
 succeeded in 255ms:
closure [
  'ac_deferred',     'at',
  'by',              'content_digest',
  'deferred',        'evidence',
  'evidence_digest', 'ledger_seq',
  'milestone',       'not_an_event',
  'note',            'schema',
  'status'
] [
  'actor',     'at',
  'cause_seq', 'event_id',
  'hash',      'object',
  'payload',   'prev_hash',
  'seq',       'type',
  'v'
] [ 'evidence_digest', 'milestone_id' ]
dr [
  'schema',       'drawing_id',
  'revision',     'title',
  'milestone',    'prd',
  'tech',         'scope',
  'entry',        'architecture',
  'tasks',        'forbidden',
  'confirmation'
] [
  'task_id',      'title',
  'kind',         'depends_on',
  'order_reason', 'prerequisite',
  'steps',        'done_when',
  'deliverables', 'expected',
  'must_not',     'traces',
  'touches',      'declarations'
] {"prd":{"id":"PRD-0001","rev":1,"hash":"3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1"},"req_refs"
:["REQ-09"],"ac_refs":["AC-09"]} [
  'arch',
  'layers',
  'modules',
  'forbidden_edges',
  'ceilings',
  'entrypoints',
  'wiring'
]
shape 8 42 17 6 24
evidence 16 [] 1
record 96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a
docs/WORKER.md 160-179 192
docs/DRAWING-CODES.md 340 609
worker/code.md 1-19 19
docs/WORKER.md 182-192 192
ledger curr len 411
ev sample {"actor":{"id":"codist.closure","role":"validator"},"at":"2026-11-24T08:57:13.760Z","cause_seq":null,"event_i
d":"01a20cc6-0520-7e71-88ba-b86bc9e452b9","hash":"efa676914cb7cd0d7471342267d5ed2833652dc10a3c9e1d052f523d1aec37e8","ob
ject":{"id":"M8","kind":"milestone"},"payload":{"evidence_digest":"6dd8caf9982450528f9246273c86259c18aac9893b74368c2d65
8d81e1abacd7","milestone_id":"M8"},"prev_hash":"ca570e2e530ed5efcadba2f03040010fd3544f5149754057e6f5539c042032f7","seq"
:411,"type":"milestone.closed","v":1}
files [
  'accept_m8a.py',
  'accept_t07.py',
  'accept_task.py',
  'activate_task.py',
  'add_debt_0023.py',
  'append_f01_r1.py',
  'append_f01_r2.py',
  'append_f02_r1.py',
  'append_f03_r1.py',
  'append_t02_prompt.py',
  'append_t02_r10.py',
  'append_t02_r11.py',
  'append_t02_r12.py',
  'append_t02_r13.py',
  'append_t02_r14.py',
  'append_t02_r15.py',
  'append_t03_r1.py',
  'append_t03_r2.py',
  'append_t03_r3.py',
  'append_t04_r1.py',
  'append_t04_r10.py',
  'append_t04_r2.py',
  'append_t04_r3.py',
  'append_t04_r4.py',
  'append_t04_r5.py',
  'append_t04_r6.py',
  'append_t04_r7.py',
  'append_t04_r8.py',
  'append_t04_r9.py',
  'append_t05_r1.py',
  'append_t05_r2.py',
  'arch29_review.py',
  'arch30_assemble.py',
  'arch30_build.py',
  'arch30_grant.py',
  'arch30_review.py',
  'arch30_review2.py',
  'arch30_review3.py',
  'arch30_review4.py',
  'arch30_revoke.py',
  'arch31_assemble.py',
  'arch31_brief.py',
  'arch31_build.py',
  'arch31_flat_lenses.py',
  'arch31_grant.py',
  'assemble_arch_review.py',
  'assemble_review.py',
  'build_arch29.py',
  'build_code_bundle.py',
  'build_defenses.py',
  'build_drw0023.py',
  'build_drw0023_v2.py',
  'build_drw0023_v3.py',
  'build_drw0024_rev2.py',
  'build_drw0024_rev3.py',
  'build_run11.py',
  'check_progress.py',
  'check_roundtrip.py',
  'claim_m8_reqs.py',
  'cmp_modules.py',
  'count_ledger.py',
  'debug2.py',
  'debug_event.py',
  'debug_flow.py',
  'debug_rev10.py',
  'debug_scopes.py',
  'debug_secret.py',
  'debug_view.py',
  'debug_walk.py',
  'drawing_decl_audit.py',
  'drawing_placeholder.py',
  'drw0024_placeholder.py',
  'drw0024_placeholder_rev3.py',
  'dump_ac_shape.py',
  'dump_adr.py',
  'dump_arch_m8.py',
  'dump_components.py',
  'dump_drawing.py',
  'dump_evidence.py',
  'dump_failures.py',
  'dump_failures2.py',
  'dump_impact.py',
  'dump_layers.py',
  'dump_m8a_block.py',
  'dump_m8a_task.py',
  'dump_m8b_cases.py',
  'dump_m8b_reqs.py',
  'dump_m8b_verify.py',
  'dump_reqs.py',
  'dump_task_template.py',
  'extend_m8_anchors.py',
  'fill_m8_extra.py',
  'fill_notes.py',
  'find_activate.py',
  'find_code_report.py',
  'find_failing_modules.py',
  'fix_arch29_r1.py',
  'fix_arch29_r3.py',
  'fix_arch29_r4.py',
  'fix_escapes.py',
  ... 74 more items
]
snapshot [ 'DRW-0001.md', 'DRW-0001.rev1.json', 'REGISTRY.json' ]
diff event 99 false
python undefined F:\_df_agent_home\codex
keys prd [ 'digest', 'machine', 'prd_hash', 'prd_id', 'revision', 'schema' ]
src/codist/canonical.py:24:def canonical_bytes(value: Any) -> bytes:
src/codist/canonical.py-25-    """�?JSON 值转成唯一确定�?UTF-8 表示�?""
src/codist/canonical.py-26-    text = json.dumps(
src/codist/canonical.py-27-        value,
src/codist/canonical.py-28-        ensure_ascii=False,
src/codist/canonical.py-29-        sort_keys=True,
src/codist/canonical.py-30-        separators=(",", ":"),
src/codist/canonical.py-31-        allow_nan=False,
src/codist/canonical.py-32-    )
src/codist/canonical.py-33-    return text.encode("utf-8")
src/codist/canonical.py-34-
src/codist/canonical.py-35-
--
src/codist/declarations.py:110:def drawing_hash(block: dict[str, Any]) -> str:
src/codist/declarations.py-111-    """``sha256(canonical(机器块去�?confirmation))``；签名不进哈希�?""
src/codist/declarations.py-112-    return content_hash({key: value for key, value in block.items() if key != 
"confirmation"})
src/codist/declarations.py-113-
src/codist/declarations.py-114-
src/codist/declarations.py-115-def schema_version(value: Any) -> int | None:
src/codist/declarations.py-116-    """�?schema 版本号；未知值返�?``None``，由调用方报 E_SCHEMA_UNSUPPORTED�?""
src/codist/declarations.py-117-    return SCHEMA_VERSIONS.get(value) if isinstance(value, str) else None
src/codist/declarations.py-118-
src/codist/declarations.py-119-
src/codist/declarations.py-120-def check_schema(block: dict[str, Any], findings: list[dict[str, str]]) -> int | None:
src/codist/declarations.py-121-    """校验 schema 值；不属于版本表时报 E_SCHEMA_UNSUPPORTED�?""
--
src/codist/closure_model.py:95:def _text(value: Any) -> str:
src/codist/closure_model.py-96-    return value.strip() if isinstance(value, str) else ""
src/codist/closure_model.py-97-
src/codist/closure_model.py-98-
src/codist/closure_model.py-99-def _items(value: Any) -> list[Any]:
src/codist/closure_model.py-100-    return value if isinstance(value, list) else []
src/codist/closure_model.py-101-
63:def tree_hash(root: Path) -> tuple[int, str]:
64-    files = sorted(
65-        p for p in root.rglob("*")
66-        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
67-    )
68-    digest = hashlib.sha256()
69-    for path in files:
70-        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
71-        digest.update(b"\n")
72-        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
73-        digest.update(b"\n")
74-    return len(files), digest.hexdigest()
75-
76-
77-def ledger_facts(root: Path) -> tuple[int, str]:
78-    lines = [line for line in (root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines() if 
line.strip()]
79-    last = json.loads(lines[-1])["hash"] if lines else ""
80-    return len(lines), last
81-
82-
83-def main(argv: list[str] | None = None) -> int:
84-    parser = argparse.ArgumentParser()
85-    parser.add_argument("--force", action="store_true")
86-    args = parser.parse_args(argv)
87-    if not SRC.is_dir():

Name                           Value                                                                                   
----                           -----                                                                                   
PYTHONPATH                     F:\codist\src                                                                           



**Checking closure output**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -l --hidden --no-ignore -g 
'"'!**/.git/**'"' -g '"'!R04-review-r2.md'"' 'b3ee72246204c31f|缺口 0.*M8|M8.*缺口 0' docs/closure dispatch/M8 | 
Select-Object -First 45; Get-ChildItem C:/Users/cui -Force -Directory -Name | Select-String 
'conda|python|local|cache'; Get-ChildItem 'C:/Program Files' -Directory -Name | Select-String 'python'; Get-ChildItem 
F:/_df_agent_home -Directory -Name; Get-ChildItem E:/codist_run11/tool -Name; rg -n 'debt|status' 
src/codist/teaching.py | Select-Object -Last 14; rg -n 'ADR_ID_PATTERN|arch.*adr|adrs' src/codist/drawing_schema.py 
src/codist/slice_digest.py | Select-Object -Last 30; rg -n '"'^'"' dispatch/RUN11/prompt.md | Select-String 
'自写|干跑|代签'; rg -n '"'^'"' dispatch/RUN11/agent-final.md.done.json | Select-Object -First 20; rg -n -A9 '"'^def 
confirm|evidence_digest.*result|content_digest.*result|if .*gaps|_write_projection'"\\(' src/codist/closure.py | 
Select-Object -Last 70" in F:\codist
 succeeded in 505ms:
docs/closure\M8.json
dispatch/M8\OPS-LOG.md
dispatch/M8\REPAIR-02\R04-review-task.md
Get-ChildItem : ��·����C:\Users\cui���ķ��ʱ��ܾ���
����λ�� ��:2 �ַ�: 157
+ ...  -First 45; Get-ChildItem C:/Users/cui -Force -Directory -Name | Sele ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : PermissionDenied: (C:\Users\cui:String) [Get-ChildItem], UnauthorizedAccessException
    + FullyQualifiedErrorId : DirUnauthorizedAccessError,Microsoft.PowerShell.Commands.GetChildItemCommand
 
codex
dsh
rustup
bin
src
275:            rounds = field(review, "rounds", path, int, minimum=0 if status == "not_run" else 1)
276:            if status == "not_run" and rounds: problem(OUT_OF_RANGE, f"{path}/rounds", "必须�?0")
347:    debt = field(materials, "debt", "", list)
348:    for index, row in enumerate(debt or []):
349:        path = f"/debt/{index}"
356:        if due is not None and not review_debt.valid_due(due):
358:        status = field(row, "status", path, str, missing_code=DEBT_SHAPE)
359:        if status is not None and status not in review_debt.DEBT_STATUSES:
360:            problem(OUT_OF_RANGE, f"{path}/status", f"未知教学债状�?{status}")
361:        elif status is not None and status not in review_debt.CLEARED_STATUSES:
362:            problem(OUT_OF_RANGE, f"{path}/status", f"教学债未清零（{status}�?)
363:        elif status == "waived":
366:            if not isinstance(authorization, str) or review_debt.WAIVER_AUTHORIZATION.fullmatch(authorization) is 
None:
368:            elif not review_debt.waiver_active(row, now=now):
src/codist/slice_digest.py:110:    if block.get("schema") == _DRAWING_PROJECTION: return {"modules": None, "req_refs": 
None, "adrs": None, "tech": None}
src/codist/slice_digest.py:113:    adrs = sorted({a["id"] for a in (arch.get("adr") or ()) if isinstance(a, Mapping) 
and _is_str(a.get("id"))})
src/codist/slice_digest.py:117:    return {"modules": modules, "req_refs": _drawing_scope_refs(block)[0], "adrs": 
adrs, "tech": sorted(tech)}
src/codist/slice_digest.py:195:            and isinstance(b.get("modules"), list) and isinstance(b.get("components"), 
list) and isinstance(b.get("layers"), list) and isinstance(b.get("adrs"), list)
src/codist/slice_digest.py:234:def _arch_slice(block: Mapping[str, Any], mods: set[str], reqs: set[str], adrs: 
set[str], tech: set[str]) -> dict[str, Any] | None:
src/codist/slice_digest.py:235:    mods_by_id, comps_by_id, adrs_by_id = _keyed(block.get("modules"), "id"), 
_keyed(block.get("components"), "id"), _keyed(block.get("adrs"), "id")
src/codist/slice_digest.py:239:    if any(aid not in adrs_by_id or not _is_str(adrs_by_id[aid].get("decision")) or not 
_is_str(adrs_by_id[aid].get("gap")) for aid in adrs): return None
src/codist/slice_digest.py:252:    rel_adrs = sorted((a for a in (block.get("adrs") or ()) if isinstance(a, Mapping) 
and (a.get("id") in adrs or bool(set(a.get("modules") or ()) & mods) or bool(set(a.get("components") or ()) & owned) 
or bool(set(a.get("req_refs") or ()) & reqs))), key=lambda i: str(i.get("id", "")))
src/codist/slice_digest.py:253:    if any(not (_is_str(a.get("id")) and _is_str(a.get("gap")) and 
_is_str(a.get("decision"))) for a in rel_adrs): return None
src/codist/slice_digest.py:264:    return {"schema": block["schema"], "modules": sub_mods, "components": sub_comps, 
"layers": layers, "adrs": rel_adrs, "target_state": rel_ts, "technology": sorted(tech_rows, key=lambda r: 
(str(r.get("point", "")), canonical_bytes(r))), "build_buy": sorted(bb_rows, key=lambda r: (str(r.get("need", "")), 
canonical_bytes(r)))}
src/codist/slice_digest.py:294:    (mods, ok_m), (reqs, ok_r), (adrs, ok_a), (tech, ok_t) = (_sub_set(subscription, k) 
for k in ("modules", "req_refs", "adrs", "tech"))
src/codist/slice_digest.py:295:    return content_hash(sl) if (sl := _arch_slice(arch_block, mods, reqs or set(), adrs 
or set(), tech or set()) if (ok_m and ok_r and ok_a and ok_t and mods) else None) is not None else None
src/codist/slice_digest.py:333:        (mods, ok_m), (reqs, ok_r), (adrs, ok_a), (tech, ok_t) = 
(_sub_set(subscription, k) for k in ("modules", "req_refs", "adrs", "tech"))
src/codist/slice_digest.py:335:        return PinVerdict(kind, False, "empty_subscription") if not mods else 
_slice_verdict(kind, _arch_slice(pinned_block, mods, reqs or set(), adrs or set(), tech or set()), 
_arch_slice(latest_block, mods, reqs or set(), adrs or set(), tech or set()))
src/codist/drawing_schema.py:76:ADR_ID_PATTERN = r"ADR-\d{3}"
src/codist/drawing_schema.py:642:        ("id", ADR_ID_PATTERN, "ADR-001", "/architecture/adr", 
architecture.get("adr")),
1:{
2:  "at": "2026-11-24T08:49:38+00:00",
3:  "channel": "agy",
4:  "effort": "high",
5:  "elapsed_s": 1893,
6:  "exit": 0,
7:  "log": "dispatch/RUN11/agent-final.md.log",
8:  "mode": "accept-edits",
9:  "model": "gemini-4-neon-high",
10:  "note": "ok out_bytes=3121",
11:  "out_bytes": 3121,
12:  "prompt_file": "dispatch/RUN11/prompt.md",
13:  "prompt_sha256": "3d5811569b92093a3daa6af6985c5e31d3e48a142f08ea382c26a6c65e46359d",
14:  "report": "dispatch/RUN11/agent-final.md",
15:  "schema": "codist/worker-run@1"
16:}
1111:    if gaps:
1112-        print(f"缺口 {len(gaps)}�?)
1113-        for gap in gaps:
1114-            code = gap.get("code") or "E_MILESTONE_NOT_READY"
1115-            print(f"- {code} [{gap['level']}] {gap['subject']}: {gap['detail']}")
1116-        for code in sorted({gap.get("code") or "E_MILESTONE_NOT_READY" for gap in gaps}):
1117-            registered = DRAWING_CODES.get(code)
1118-            if registered is not None:
1119-                print(f"fix({code}): {registered.fix}")
1120-    else:
--
1151:    elif not gaps:
1152-        if appended:
1153-            print("已写�?milestone.closed")
1154-        elif event:
1155-            print("已收口（未追加事件）")
1156-            stored = (event.get("payload") or {}).get("evidence_digest")
1157-            if stored != data["digest"]:
1158-                print("  注意：本次证据摘要与历史事件不一致；事件是权威，�?--json �?"
1159-                      "event_digest_matches")
1160-        else:
--
1245:    return 0 if not data["gaps"] else 2
1246-
1247-
1248:def _write_projection(root: Path, milestone: str, event: Mapping[str, Any], digest: str,
1249-                      entries: Sequence[Mapping[str, Any]], previous: Mapping[str, Any],
1250-                      content_digest: str | None = None) -> None:
1251-    document: dict[str, Any] = {
1252-        "schema": CLOSURE_SCHEMA, "milestone": milestone, "status": "closed",
1253-        "at": event.get("at"), "by": "codist.closure", "evidence_digest": digest,
1254-        "content_digest": content_digest,
1255-        "ledger_seq": event.get("seq"), "not_an_event": False, "note": PROJECTION_NOTE,
1256-    }
1257-    if "basis" in previous:
--
1315:def confirm(milestone: str, root: Path, as_json: bool = False, *, now: str) -> int:
1316-    """收口：证据不变时幂等；证据变了就**追加**一条新 ``milestone.closed``�?1317-
1318-    ``milestone.closed`` �?append-only 历史：同一里程碑可以有多条，``check`` 只拿
1319-    **最�?*一条的 ``evidence_digest`` �?``event_digest_matches``，旧事件原样保留�?1320-    
这样重收口（图升�?证据变化后）不必删旧事件，也不会把历史改写成“当前”�?1321-    """
1322-    if not isinstance(now, str):
1323-        raise ValueError("closure �?now 必须是带时区�?ISO-8601 字符�?)
1324-    today = arch_impact.verdict_day(now, None)
--
1339:    if data["gaps"]:
1340-        _report(data, "confirm", as_json)
1341-        return 2
1342-    if event is not None and ((event.get("payload") or {}).get("evidence_digest") == digest):
1343-        # 同一证据重复 confirm：事件是历史事实，不追加、不改写�?1344-        _report(data, "confirm", as_json, idempotent=True)
1345-        return 0
1346-    appended = False
1347-    ledger = ledger_store.Ledger(root)
1348-    try:
--
1371:    _write_projection(root, milestone, event, digest, data["entries"], data["previous"],
1372-                      data.get("content_digest"))
1373-    _report(data, "confirm", as_json, appended=True)
1374-    return 0
1375-
1376-
1377-def main(argv: Sequence[str] | None = None) -> int:
1378-    parser = _Parser(prog="python -m codist.closure")
1379-    subcommands = parser.add_subparsers(dest="command", required=True)
1380-    for name in ("check", "confirm"):

**Checking workspace authorization**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -m 9 '"'^'"' 
dispatch/M8/REPAIR-02/R01/review-r1.md dispatch/M8/REPAIR-02/R02/review-r1.md dispatch/M8/REPAIR-02/R03/review-r1.md 
dispatch/M8/REPAIR-02/R03B/review-r1.md dispatch/M8/REPAIR-02/R03B/review-r2.md 
dispatch/M8/REPAIR-02/R03C/review-r1.md; Get-Content -Encoding utf8 dispatch/M8/REPAIR-02/R04-review-task.md 
-TotalCount 3; Get-ChildItem E:/ -Name | Select-String -Pattern 'm8|closure|run11|python|conda|tmp'; Get-ChildItem 
F:/tmp -File -Name | Select-String -Pattern 'closure|m8-|r04|run11' | Select-Object -First 50; rg -n 'PYTHON|python' 
E:/codist_run11/tool/bin/codist.cmd; rg -n 'python.exe' dispatch/M8/fullsuite-final3.log | Select-Object -First 2; rg 
-n '\"(machine|acs|acceptance|cases)\"' E:/codist_run11/prd/PRD-0001.rev1.json -m 7; rg -n -m 5 'STATUS|P0|P1' 
dispatch/RUN11/codex-r1.md dispatch/RUN11/receipt.md; rg -n 'RUN10B|wall_hits|record' docs/teaching/M7B.json; rg -n 
'\"total\"' docs/capability-baseline.json | Select-Object -Last 2" in F:\codist
 succeeded in 358ms:
dispatch/M8/REPAIR-02/R01/review-r1.md:1:**结论：pass。P0：0，P1：0，P2：1。** ARCH 投影与账本一致；PRD rev37 
的豁免没有放宽默认签名要求。唯一问题是豁免文档对历史版本的表述过宽。此次评审只读，未运行测试或门禁，未修改文件。
dispatch/M8/REPAIR-02/R01/review-r1.md:2:
dispatch/M8/REPAIR-02/R01/review-r1.md:3:**逐项核查结果**
dispatch/M8/REPAIR-02/R01/review-r1.md:4:
dispatch/M8/REPAIR-02/R01/review-r1.md:5:① **ARCH 投影：通过。** `git diff -- arch/REGISTRY.json` 只有一个尾部插入块：`+69/-0`，记录数从 26 
变为 29，原有 26 条无文本改动。题述的 `ledger/events.jsonl` 不存在；`ledger/HEAD.json:1` 指定的实际账本是 `ledger/current.jsonl`。以下每行均比对了完整的 
`arch_hash`、`prd.hash`、`prd.rev`、`confirmation` 对象、`seq`、`snapshot.path` 和 `snapshot.sha256`，不是只比哈希前缀。
dispatch/M8/REPAIR-02/R01/review-r1.md:6:
dispatch/M8/REPAIR-02/R01/review-r1.md:7:| 新增投影 | 对应 `arch.registered` 事件 | 结果 |
dispatch/M8/REPAIR-02/R01/review-r1.md:8:|---|---|---|
dispatch/M8/REPAIR-02/R01/review-r1.md:9:| rev29 · `arch/REGISTRY.json:594` | `ledger/current.jsonl:326` | 7/7 相等 |
dispatch/M8/REPAIR-02/R03B/review-r2.md:1:**第 2 轮复审：不通过。** 首轮 4 条恢复完整性 P1 中，2 条已关闭，2 条仍在。写集内未发现 P0，仍有 **2 条 P1、1 条 
P2**。`11 != 9` 是本轮日志中唯一失败的测试，但不是唯一验收阻塞。
dispatch/M8/REPAIR-02/R03B/review-r2.md:2:
dispatch/M8/REPAIR-02/R03B/review-r2.md:3:| 条目 | 复审结论 | 依据 |
dispatch/M8/REPAIR-02/R03B/review-r2.md:4:|---|---|---|
dispatch/M8/REPAIR-02/R03B/review-r2.md:5:| `BLOCK_WORKER_CONTEXT` | **P1 未关闭** | 已区分计划、配置和快照，但 `verify` 仍只做 
`milestones check` 和 `config validate`。合法配置即使把通道 `project` 指到别处，也能通过配置校验，随后仍被 worker 拒绝；L1 超过 1024 
字节也不在这两项复验内。应按原报错核对有效通道根或 L1 大小，不能用通用校验成功判定恢复。见 
`tests/gate_remedies.py:228`、`src/codist/worker.py:313`、`src/codist/worker.py:323`。 |
dispatch/M8/REPAIR-02/R03B/review-r2.md:6:| `BLOCK_WORKER_DENYLIST` | **P1 未关闭** | 
已改用全新非保护目录，但说明先承认派发前没有本轮收据，随后又统一要求从原目录读取两份收据。尤其是 `run_dir/inbox` 被重定向时，worker 
在写审计收据前已拒绝，此时不能信任重定向后的路径。应拆开处置：派发前按报错修路径或快照；派发后从可信位置取得原基线，恢复并比对后再重派。见 
`tests/gate_remedies.py:257`、`src/codist/worker.py:309`、`src/codist/worker.py:339`、`src/codist/worker.py:345`。 |
dispatch/M8/REPAIR-02/R03B/review-r2.md:7:| `E_CONFIG_WRITE_CONFLICT` | **原 P1 已关闭；余 P2** | 已明确按 `scope` 找回经核对的完整 JSON 
层，通过 stdin 重写，再 `validate/read`。剩余问题是全局路径说明只写了 `CODIST_HOME/agents.json`，未说明 `CODIST_HOME` 未设置时实际使用 
`~/.codist/agents.json`。见 `tests/gate_remedies.py:771`、`src/codist/agents_config.py:83`。 |
dispatch/M8/REPAIR-02/R03B/review-r2.md:8:| `E_LEDGER_VIEW` | **原 P1 已关闭** | 已要求先按异常定位并恢复损坏对象，不再把 `recover/rebuild` 
当作修复坏图纸的替代；复验包含 `verify --full` 和两个 tier，覆盖原调用为 L2 的情形。见 `tests/gate_remedies.py:780`。 |
dispatch/M8/REPAIR-02/R03B/review-r2.md:9:
dispatch/M8/REPAIR-02/R02/review-r1.md:1:- **P0**：无。
dispatch/M8/REPAIR-02/R02/review-r1.md:2:- **P1**：无。
dispatch/M8/REPAIR-02/R02/review-r1.md:3:- **P2**：无。
dispatch/M8/REPAIR-02/R02/review-r1.md:4:
dispatch/M8/REPAIR-02/R02/review-r1.md:5:1. **31 条映射**：以 `HEAD` 的 428 条为底，按题表重建后与工作区 JSON 一致。新增 31 
条，无多、少、改号或重复；旧条目未改，`owner`、`due`、`kind`、条目排序、键序及格式均符合要求。
dispatch/M8/REPAIR-02/R02/review-r1.md:6:2. **PRD 链接**：rev37 中 31/31 条认领均可解析，所涉 REQ 的 acceptance 链接均有效。`--prompt-file` 
和三个 `E_PREFLIGHT_*` 按单记入 `AC-126`，由 `REQ-102` 引用，不是错号，也不等于已有专属 REQ。`report.md` 按流程在评审后生成，验收时仍须确认这四条已列入「风险与欠账」。
dispatch/M8/REPAIR-02/R02/review-r1.md:7:3. **四处同步**：`ratchet.total` 与 `len(items)` 均为 459，`frozen_at` 为 
`2026-11-24`。两种方法复算摘要均与 `FROZEN_BASELINE_DIGEST` 完全一致；顶部「PRD rev17」原文未改。两处 459 断言及 M8 收口注释均到位；`evidence.log` 记录的 4 
条命令和 12 行门禁均为 `exit=0`。本次未运行测试。
dispatch/M8/REPAIR-02/R02/review-r1.md:8:4. **写集与红线**：已跟踪改动仅基线和两份指定测试文件；暂存区为空，未跟踪文件均在 `dispatch/`，六个禁写目录无可见改动。本评审未执行 
Git 写操作；当前快照不能反证此前的操作历史。
dispatch/M8/REPAIR-02/R02/review-r1.md:9:
dispatch/M8/REPAIR-02/R03/review-r1.md:1:**结论：fail。** 夹具的增量、排序和集合覆盖均通过，但 33 条新增码中有 4 条存在不能靠修改当前候选输入解除的实际触发路径。`454 True 
[] []` 证明没有漏码或多码，不证明每个码都分对了类。
dispatch/M8/REPAIR-02/R03/review-r1.md:2:
dispatch/M8/REPAIR-02/R03/review-r1.md:3:**分级问题：P0 0 项（无）；P1 4 项；P2 0 项（无）。**
dispatch/M8/REPAIR-02/R03/review-r1.md:4:
dispatch/M8/REPAIR-02/R03/review-r1.md:5:| 级别 | 夹具位置 | 问题与源码依据 |
dispatch/M8/REPAIR-02/R03/review-r1.md:6:|---|---|---|
dispatch/M8/REPAIR-02/R03/review-r1.md:7:| P1 | `tests/fixtures/emitted-codes.json:6` · `BLOCK_WORKER_CONTEXT` | 
已确认里程碑计划的 pin 过期时，worker 明确要求**重新确认计划**，而不是修改派工输入；另有已注册 PRD 与 pin 不符的分支。它不像 `BLOCK_ROUTE_MISMATCH` 那样只需按现有路由重派。见 
`src/codist/worker.py:47`、`src/codist/worker.py:127`。 |
dispatch/M8/REPAIR-02/R03/review-r1.md:8:| P1 | `tests/fixtures/emitted-codes.json:7` · `BLOCK_WORKER_DENYLIST` | 
`--run-dir` 选错确实可改输入，但同一码也用于**执行后发现受保护文件发生变化**，并将该轮标为失败。改下一次派工输入不能恢复已变更的账本或注册表。见 
`src/codist/worker.py:252`、`src/codist/worker.py:329`、`src/codist/worker.py:349`。 |
dispatch/M8/REPAIR-02/R03/review-r1.md:9:| P1 | `tests/fixtures/emitted-codes.json:110` · `E_CONFIG_WRITE_CONFLICT` | 
`os.replace` **已完成**，随后目录身份复核失败才抛此码；配置 CLI 也显式处理该异常。应先核查原目录与当前目录的实际写入结果，而非修改配置值后盲目重试。这是运行环境冲突，不是候选配置校验失败。见 
`src/codist/agents_config.py:371`、`src/codist/config.py:97`。 |
dispatch/M8/REPAIR-02/R03B/review-r1.md:1:**总评：fail，不能验收。** 四码迁移正确，禁写集未动；未通过的是恢复步骤的完整性，以及工单要求 `6/6 OK` 与禁写测试之间的硬冲突。未发现 
P0。以下结论来自只读核查，未修改文件，未运行 unittest 或测试套件。
dispatch/M8/REPAIR-02/R03B/review-r1.md:2:
dispatch/M8/REPAIR-02/R03B/review-r1.md:3:| 题 | 结论 | 核验结果 |
dispatch/M8/REPAIR-02/R03B/review-r1.md:4:|---|---|---|
dispatch/M8/REPAIR-02/R03B/review-r1.md:5:| 1. 四码归类与夹具 | **pass** | 两条 `BLOCK_*` 均为 `STATE_GATES / HUMAN / 
human_decision_only=True`，另两条均为 `CORRUPT_ENV`。以 R03 完工态而非 `HEAD` 为基线：`363 + 33 = 396`，本轮恰删指定 4 条，剩余 392 
条逐项相等、严格升序、无重复。相对 `HEAD` 显示净增 29 条不是误改。 |
dispatch/M8/REPAIR-02/R03B/review-r1.md:6:| 2. 两条 `BLOCK_*` | **fail · P1** | 所列 CLI 参数均与 argparse 一致；没有用 `flow check` 
或 `ledger verify` 冒充 remedy。两条人工标记符合 §0，但 note 和复验不能覆盖同码的实际分支，详见下文。 |
dispatch/M8/REPAIR-02/R03B/review-r1.md:7:| 3. 两条 `CORRUPT_ENV` | **fail · P1** | 两条的归类、主要触发原因及 CLI 
参数正确；但配置重写缺必需输入，投影复验固定在 L1，不能据此确认原故障解除。 |
dispatch/M8/REPAIR-02/R03B/review-r1.md:8:| 4. 既有条目与禁写集 | **pass** | `tests/gate_remedies.py` 的 diff 只有两段纯新增，共 50 
行，既有条目零改动。逐路径核对 `order.json` 的 `no_write`，没有已跟踪改动或新增未跟踪文件。 |
dispatch/M8/REPAIR-02/R03B/review-r1.md:9:| 5. 分类与验收 | **分类 pass；验收 fail · P1** | 静态清点 `33 STATE_GATES + 29 
CORRUPT_ENV + 392 EDIT_CANDIDATE = 454`，去重后仍为 454，故两两不交。AST 等式收据为 `454 True [] []`。12 道门禁均为 0，但 liveness 是 **5/6**，不是 
6/6。见 `dispatch/M8/REPAIR-02/R03B/evidence.log:22`。 |
dispatch/M8/REPAIR-02/R03C/review-r1.md:1:**总评：`pass`。P0=0 / P1=0 / P2=0 / P3=0。** 两条 `BLOCK_*` 的改判已记录为督导裁定并落实；两条 
`CORRUPT_ENV` 的恢复路径已补齐。本次仅作只读检查，未修改文件，未运行测试或门禁。
dispatch/M8/REPAIR-02/R03C/review-r1.md:2:
dispatch/M8/REPAIR-02/R03C/review-r1.md:3:| 评审题 | 判定 | P0/P1/P2/P3 | 具体依据 |
dispatch/M8/REPAIR-02/R03C/review-r1.md:4:|---|---|---|---|
dispatch/M8/REPAIR-02/R03C/review-r1.md:5:| 1. `BLOCK_*` 改判 | `pass` | 0/0/0/0 | 
`dispatch/M8/REPAIR-02/R03C/prompt.md:9` 明记督导改判，`:16` 指定删除并回填。两码现列于 
`tests/fixtures/emitted-codes.json:6`、`tests/fixtures/emitted-codes.json:7`；`tests/gate_remedies.py:109` 起的 
`STATE_GATES` 与 `HEAD` 无差异，全文件无两码条目或残留注释。 |
dispatch/M8/REPAIR-02/R03C/review-r1.md:6:| 2. `CORRUPT_ENV` 恢复路径 | `pass` | 0/0/0/0 | `tests/gate_remedies.py:714` 
明确按 `scope` 核对落盘：全局为 `$CODIST_HOME/agents.json`，未设时为 `~/.codist/agents.json`，项目为 `<root>/.codist/agents.json`；从 stdin 
输入经核对的整层 JSON，空输入不能重写，随后 `validate`、`read`。与 `src/codist/config.py:89`、`src/codist/agents_config.py:84` 
一致。`tests/gate_remedies.py:732` 要求先按异常修复损坏对象，必要时再 `recover`、`registry rebuild`，最后以原 `{tier}` 重放并 `verify --full`；明确 L1 
成功不能替代原 L2 收据。参数与 `src/codist/ledger.py:67`、`src/codist/drawing.py:1368` 一致，L2 专属分支见 `src/codist/ledger_view.py:367`。 |
dispatch/M8/REPAIR-02/R03C/review-r1.md:7:| 3. 夹具完整性 | `pass` | 0/0/0/0 | 对 `tests/fixtures/emitted-codes.json:4` 
独立复算：`363 + 33 − 2 = 394`，唯一值也是 394，逐项严格升序。原始字节可严格按 UTF-8 解码，无 BOM、无 CR，以 LF 结尾。 |
dispatch/M8/REPAIR-02/R03C/review-r1.md:8:| 4. 既有条目与禁写集 | `pass` | 0/0/0/0 | 相对 `HEAD`，`tests/gate_remedies.py:714` 
起仅新增两条，共 `+35/-0`，既有条目未改。按 `dispatch/M8/REPAIR-02/R03C/order.json:13` 全部八项逐路径检查，均无已跟踪差异或新增未跟踪文件，包括 `src/**` 和 
`tests/test_gate_liveness.py`。 |
dispatch/M8/REPAIR-02/R03C/review-r1.md:9:| 5. 收据与三分类 | `pass` | 0/0/0/0 | 
`dispatch/M8/REPAIR-02/R03C/evidence.log:14` 记录人工裁决项通过，`:26`、`:28` 记录 6/6 OK，`:32` 为 `394 True 454 True [] []`。独立静态清点为 
`31 STATE_GATES + 29 CORRUPT_ENV + 394 EDIT_CANDIDATE = 454`，三个两两交集均为空，`human_decision_only=True` 恰为 9 条。该日志 `:36` 至 
`:47` 的 12 道门禁逐行均为 `exit=0`。 |
# M8 �տ�ҹ�������ˣ�ֻ����

���Ƕ���ֻ�������ߣ������ `F:\codist` �� M8 �տ�����������ʵ�����Ǵ�����**ֻ��**�������ļ�����д�˱������ܲ����׼������ܻ�д�̵� 
codist ���

codist_run11
_tmp_6240_aa1acfb7d46a6c3f1c0377a61c68a2a1
3:rem codist <subcommand> ...  ->  python -m codist <subcommand> ...
7:set "PYTHONPATH=%TOOL%\src;%PYTHONPATH%"
8:set "PYTHONIOENCODING=utf-8"
9:set "PYTHONDONTWRITEBYTECODE=1"
10:set "PYEXE=C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"
460:AssertionError: 1 != 0 : b"C:\\Users\\cui\\AppData\\Local\\Programs\\Python\\Python312\\python.exe: Error while 
472:AssertionError: 1 != 2 : (b'', b"C:\\Users\\cui\\AppData\\Local\\Programs\\Python\\Python312\\python.exe: Error 
while 
1:{"digest":"00e71ca1c7a4b45c22f7c9902a2f817c3f3b1cff9231dc5217acdb3c7dd277ae","machine":{"acceptance":[{"ac_id":"AC-01
","criterion":"c1：同一事件集重放得到相同状态，删除缓存后状态等价。c2：尝试持久化回写 current 或以数据库覆盖事件事实被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_event_truth.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests
.test_contract_event_truth.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"
AC-02","criterion":"c1：合法封套与跨段哈希链通过。c2：缺字段、断号、篡改 hash 或未知事件类型被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_event_envelope.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_event_envelope.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-03","criterion":"c1：validator 合法恢复及授权申请可落账。c2：worker 直接写恢复或注册事件被拒且留下拒绝证据。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_event_authority.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_event_authority.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-04","criterion":"c1：已提交相对路径证据可核对哈希。c2：超限正文、未提交路径或证据哈希不符被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_external_evidence.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_external_evidence.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-05","criterion":"c1：高水位前后与空段重复轮转符合约定。c2：快照写失败或链不连续时不得发布半轮转产物。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出
 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ledger_rotation.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_ledger_rotation.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-06","criterion":"c1：删缓存后重建等价且无恢复事件。c2：存在但不一致的 HEAD 不得静默当冷启动，损坏链不被重建掩盖。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_cache_recovery.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_cache_recovery.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-07","criterion":"c1：多段事件顺序完整且消费者共享入口。c2：删段或制造 seq 空洞使各消费者以退出 2 拒绝。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ledger_read_surface.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_ledger_read_surface.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-08","criterion":"c1：查询连接图纸依赖与事件状态且不产生文件或事件。c2：UPDATE、持久库写入及多语句改变状态被拒。正反测试均须实际调用被测入口或判据并断言结果及失败
副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_readonly_queries.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_readonly_queries.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-09","criterion":"c1：换机器身份和重新签名不改变内容 hash。c2：绝对路径、越级路径或机器名进入内容合同被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_portable_hashes.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_portable_hashes.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-10","criterion":"c1：合法配置在两环境加载出相同非机密摘要。c2：非法配置、缺必要环境或把凭据写入报告被检测并拒绝启动。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_runtime_configuration.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_runtime_configuration.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"ki
nd":"cases"}},{"ac_id":"AC-11","criterion":"c1：首个有效通道结束回退，重派沿用同一合同并从 commit 续跑。c2：把九条候选全试完突破总预算或自动 accepted 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_dispatch_channels.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_dispatch_channels.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-12","criterion":"c1：依赖受理后激活并完成评审状态链。c2：依赖仅 completed、证据 commit 不符或存在阻断 finding 
时激活/受理被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_task_state_machine.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_task_state_machine.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-13","criterion":"c1：通道失败按退避继续，真正权限问题进入可解除阻塞。c2：未知 block 码、两个 block 互等或超时自动 accepted 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_fallback_and_block.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_fallback_and_block.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-14","criterion":"c1：注入时钟推进一次动作，空 tick 无事件且通知去重。c2：同 tick 两次状态写、轮询消耗 token 
或超过无动作阈值仍不升级被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_supervisor_tick.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_supervisor_tick.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-15","criterion":"c1：假 judge 可离线跑整轮并重放交接依据。c2：agent 绕过能力入口写账或交接丢失判断依据被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_supervisor_judgement.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_supervisor_judgement.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-16","criterion":"c1：当前 note 被及时处理且 worker 按约定继续或边界停。c2：超长 note 或把普通 note 
静默变成阻塞被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_notes.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests.test_
contract_notes.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"AC-17","crit
erion":"c1：同一 worker 按三遍顺序引用已确认清单并留下检查点。c2：缺遍、乱序、未确认纪律或评审修改代码被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_review_passes.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tes
ts.test_contract_review_passes.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_i
d":"AC-18","criterion":"c1：合法报告 counts、verdict 与逐条 finding 一致。c2：包哈希变化、重复 fid、p1 错写非阻断或未知 finding 
分类被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_review_records.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_review_records.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-19","criterion":"c1：跨模块改动和删除测试都在 blast 与 finding 中出现。c2：移除一条越界 finding 或降低 forbidden 
级别被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_review_blast_radius.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_review_blast_radius.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-20","criterion":"c1：可复现争议经机械筛与 judge 留痕，换行号指纹不变。c2：裁判不可用时自动 dismissed 
或二次争议无限重判被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_finding_disputes.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_finding_disputes.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-21","criterion":"c1：已修 finding 可关闭，p3 转可枚举欠账。c2：未关闭 p2 直接收口或自动降为 p3 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_findings_debt.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tes
ts.test_contract_findings_debt.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_i
d":"AC-22","criterion":"c1：相同事实两次输出字节一致且全 REQ 可见。c2：漏一需求、手改生成表或失配任务映射使 check 报过期。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_progress_report.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_progress_report.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-23","criterion":"c1：完整唯一划分经确认生成计划，M2 排在 M10 前。c2：缺 REQ、重复归属、未确认划分直接出图被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_milestone_confirmation.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_milestone_confirmation.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}},{"ac_id":"AC-24","criterion":"c1：所有锚点判定与 REQ 
双向闭合。c2：遗漏锚点、未知来源或只有单向引用时注册被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m 
unittest tests.test_contract_anchor_traceability.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} 
-m unittest tests.test_contract_anchor_traceability.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}},{"ac_id":"AC-25","criterion":"c1：增加一条讨论后只新增对应 claim，已有判定字节不变。c2：缺判定、摘要漂移、多 target 或无授权 reset 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_claim_traceability.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_claim_traceability.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-26","criterion":"c1：追加锚点及有记录重判可通过基线。c2：删锚点、prd 
降级或只改正文不重判被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_source_monotonicity.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_source_monotonicity.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-27","criterion":"c1：完整 glossary 
对正文术语检查生效。c2：未知术语、空态缺失或仅放未绑定正文冒充签名内容被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_glossary.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests.te
st_contract_glossary.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"AC-28"
,"criterion":"c1：五片 skill 的每条命令和枚举都可由工具识别。c2：skill 引用不存在 flag 或遗漏 merged 枚举被 doctor 
报漂移。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_delivery_skills.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_delivery_skills.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-29","criterion":"c1：同输入重复 next 输出一致并列全阶段缺件。c2：用文件存在猜注册阶段或逐撞才暴露缺件被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_next_preflight.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_next_preflight.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-30","criterion":"c1：规则块更新保持用户块外字节并只留一份。c2：未确认、块被篡改或来源不明的强行放行被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_rule_injection.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_rule_injection.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-31","criterion":"c1：合法任务 DAG 及 scope 完整覆盖通过。c2：环、悬空任务、越界 traces 或漏 AC 被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_structure.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_drawing_structure.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-32","criterion":"c1：断言绑定本任务实跑命令并有负例完成定义。c2：空 
fail、悬空证据或只写测试通过而无断言被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_task_contract.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tes
ts.test_contract_task_contract.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_i
d":"AC-33","criterion":"c1：每触发器对应完整声明，合理 na 有理由。c2：命中触发器却缺声明、未知 forced 键或空 na 理由被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_declarations.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_drawing_declarations.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-34","criterion":"c1：入口、接线与集成正反例完整且所有模块可达。c2：死模块、孤儿 authority、假入口 e2e 
或无负例被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_wiring_contract.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_wiring_contract.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-35","criterion":"c1：真实注册版本及依赖闭包内前置谓词可判。c2：未知谓词、虚假 PRD 版本或字段无人认领被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_field_and_predicate_contract.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} 
-m unittest tests.test_contract_field_and_predicate_contract.ContractTests.test_invalid_rejected","expect_exit":0,"id":
"c2"}],"kind":"cases"}},{"ac_id":"AC-36","criterion":"c1：声明关系与生产调用事实一致的图通过。c2：T99 
创建者、自依赖或前序使用后置入口被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_selfproof.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_drawing_selfproof.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-37","criterion":"c1：独立干跑早于签署且每缺口有处置。c2：签后补跑或漏一缺口处置被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_dry_run.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_drawing_dry_run.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-38","criterion":"c1：baseline 提交证据后走完整评审链。c2：baseline 无评审直接受理被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_baseline_tasks.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_baseline_tasks.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-39","criterion":"c1：低于高水位增量及有授权预算调整可通过。c2：既有超限继续增长或高水位后继续塞新职责被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_size_limits.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests
.test_contract_size_limits.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"
AC-40","criterion":"c1：声明模块、测试与仓库文件属主唯一，纯 import 迁移合规。c2：借 authority 抢写权、无主路径或 import_only 
改行为被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ownership_checklist.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_ownership_checklist.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-41","criterion":"c1：范围内跨任务 repair 经差集门生成下一版。c2：无依据删改旧任务或把新需求冒作 repair 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_repair_amend.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest test
s.test_contract_repair_amend.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id"
:"AC-42","criterion":"c1：未完成部分有批准与去向的移动保留已受理任务。c2：修改已受理断言、删除已受理任务或静默缩 scope 被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_accepted_task_freeze.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_accepted_task_freeze.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-43","criterion":"c1：跨图前置受理后旧图后续任务可激活。c2：未知图或跨图环、前置未受理时激活被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退
出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_cross_drawing_dependencies.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} 
-m unittest tests.test_contract_cross_drawing_dependencies.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c
2"}],"kind":"cases"}},{"ac_id":"AC-44","criterion":"c1：旧图按历史注册 pin 可复验，新图使用最新 pin。c2：把未注册工作稿或不匹配历史 hash 
当上游被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_historical_prd_pins.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_historical_prd_pins.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-45","criterion":"c1：授权调整后按新预算处理后续改动。c2：督导自增预算或到顶自动开图/放行被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_amend_budgets.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tes
ts.test_contract_amend_budgets.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_i
d":"AC-46","criterion":"c1：真实闭集引用无警告，未来引用形成明确 warning。c2：未知引用静默通过无报告被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_prd_closed_references.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_prd_closed_references.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"ki
nd":"cases"}},{"ac_id":"AC-47","criterion":"c1：PRD 可报告未来测试，出图根据真实模块生产声明解析。c2：缺 src 或未知 runner 
时出图不得静默放行。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ac_reachability.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_ac_reachability.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-48","criterion":"c1：完整 scope/traces 闭包及显式延后通过 L0。c2：跨里程碑冒领、漏 REQ 或漏 AC 
无延后记录被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_milestone_coverage.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_milestone_coverage.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-49","criterion":"c1：证据真实复跑、人工记录齐全或合法 AC 延后有明确状态。c2：删 manual 或 
ac_deferred、延后已到期仍收口被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_closure_execution.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_closure_execution.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-50","criterion":"c1：同证据重复收口只记一次且 digest 可重算。c2：复跑摘要不符或收口冻结后无 override 
升版被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_milestone_closure.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_milestone_closure.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-51","criterion":"c1：真实创建者及显式解析属主匹配调用链。c2：未声明穿越他人 authority 
或凭标签冒认属主被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_entry_authority.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_entry_authority.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-52","criterion":"c1：兼容凭据形状可连宿主并产生脱敏只读自检证据。c2：认证失败分类明确且任何产物不得泄漏密钥。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_dsh_host.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests.te
st_contract_dsh_host.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"AC-53"
,"criterion":"c1：机器结果进入评审且授权按制品范围留痕。c2：注册后补评冒充注册前评审或超范围代签被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_artifact_semantic_review.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_artifact_semantic_review.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],
"kind":"cases"}},{"ac_id":"AC-54","criterion":"c1：同任务执行全部 case 且有明确等价替换声明。c2：traces 冒领却跑无关测试、跨任务拆 case 
或未声明替换被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ac_execution_ownership.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_ac_execution_ownership.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}},{"ac_id":"AC-55","criterion":"c1：新增公开能力有需求或可核基础设施归属。c2：未认领新 flag 或无限 infrastructure 
豁免被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_public_capability_trace.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_public_capability_trace.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"
kind":"cases"}},{"ac_id":"AC-56","criterion":"c1：仅 PRD 改动也产生稳定受影响图/模块候选。c2：只比 statement 
漏链变化或人工缩减候选被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_prd_impact.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests.
test_contract_prd_impact.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"AC
-57","criterion":"c1：候选带真实上游引用且机器检查展示缺口。c2：上游未注册或候选未过全量门却发布为成品被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_scaffold.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_drawing_scaffold.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-58","criterion":"c1：同输入两次 JSON 一致且待语义评审项明确。c2：缺基线或偷读工作树导致不可复现被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_evaluation_report.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_evaluation_report.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":
"cases"}},{"ac_id":"AC-59","criterion":"c1：每交付物有创建任务且消费发生在生产后。c2：无生产者文件、消费后置产物或交付物未声明创建被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，
测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_artifact_dag.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest test
s.test_contract_artifact_dag.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id"
:"AC-60","criterion":"c1：相同 PRD 候选一致且逐条处置齐全。c2：存在候选却无结论或用机器相似度替代拆合裁决被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_requirement_atomicity.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_requirement_atomicity.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"ki
nd":"cases"}},{"ac_id":"AC-61","criterion":"c1：REQ 
承载结论引用真实已确认纪律。c2：使用未确认清单或驳回项无归宿被拒评审完成。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_architecture_capacity_review.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} 
-m unittest tests.test_contract_architecture_capacity_review.ContractTests.test_invalid_rejected","expect_exit":0,"id":
"c2"}],"kind":"cases"}},{"ac_id":"AC-62","criterion":"c1：中间能力清单均对应图纸产物或基础设施。c2：遗漏事务/适配能力或清单无去向被检出。正反测试均须实际调用被测入口或判据并断言结
果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_intermediate_capabilities.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_intermediate_capabilities.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}]
,"kind":"cases"}},{"ac_id":"AC-63","criterion":"c1：盲抽记录早于注册且差异处置闭合。c2：复核者先读 
PRD、补票或差异未处置被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_independent_extraction.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_independent_extraction.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}},{"ac_id":"AC-64","criterion":"c1：不同需求正常通过，近似只入评审队列。c2：仅标点不同的同一 statement 
被结构重复门拒绝。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_duplicate_detection.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_duplicate_detection.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-65","criterion":"c1：合法 minimal 仍有签字注册 ARCH 与 pin。c2：缺 ARCH、无 minimal 
理由或下游引用未注册架构被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_architecture_stage.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_architecture_stage.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-66","criterion":"c1：现状证据、目标差距与迁移退役信息可核。c2：无证据的已实现断言或没有迁移差距被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退
出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_architecture_evidence.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_architecture_evidence.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"ki
nd":"cases"}},{"ac_id":"AC-67","criterion":"c1：注入相同 today 
与驱动得到一致输出。c2：未校准预算被当硬门或检查器偷读墙钟被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} 
-m unittest 
tests.test_contract_architecture_drivers.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_architecture_drivers.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-68","criterion":"c1：全模块唯一映射且纯检查器只读注入上下文。c2：漏模块、多重映射或新检查器自行读盘被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测
试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_architecture_mapping.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_architecture_mapping.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-69","criterion":"c1：事件前后故障注入分别留下可回收孤儿或可重建索引。c2：清理已被事件引用的内容快照被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测
试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_registration_commit_order.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_registration_commit_order.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}]
,"kind":"cases"}},{"ac_id":"AC-70","criterion":"c1：两个并发写者仅匹配 head 的提交成功。c2：过期 head 直接提交或 worker 自行 append 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_expected_head_concurrency.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_expected_head_concurrency.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}]
,"kind":"cases"}},{"ac_id":"AC-71","criterion":"c1：ADR 有保留被否方案及可证伪重访条件。c2：缺 owner、空 revisit 
或到期债务悄悄续期被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_architecture_adr.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_architecture_adr.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-72","criterion":"c1：不知道架构的用户可按推荐完成且假设可回查。c2：超过五问或无 driver 引入高成本 pattern 
被评审拒绝。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_novice_architecture.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_novice_architecture.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-73","criterion":"c1：设计清单齐全且每项复用判定可评审。c2：缺许可证、遗漏设计点或 na 
无理由被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_technology_reuse.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_technology_reuse.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-74","criterion":"c1：含定义和反例的扩展层可注册。c2：未声明层或缺规则/反例的扩展被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_project_layers.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_project_layers.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-75","criterion":"c1：合法代签可核且重签不改变内容 hash。c2：缺签名或 supervisor 没 capability_ref 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_architecture_signature.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_architecture_signature.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}},{"ac_id":"AC-76","criterion":"c1：回滚新 revision 内容相同使旧 pin 
恢复有效。c2：原地回滚或丢失内容快照无法重建被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m 
unittest 
tests.test_contract_architecture_rollback.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_architecture_rollback.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"ki
nd":"cases"}},{"ac_id":"AC-77","criterion":"c1：有效成对记录与确定性候选匹配。c2：缺记录默认 none 
或缩窄候选被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_impact_pair.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests
.test_contract_impact_pair.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"
AC-78","criterion":"c1：三档与四条解除通道按对象范围正确生效。c2：独立任务豁免清除全局 hold 或 major 阻断 PRD 
自身修订被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_impact_holds.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest test
s.test_contract_impact_holds.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id"
:"AC-79","criterion":"c1：已注册架构与计划引用一致可确认。c2：缺 pin、hash 不符或有 hold 时确认被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_milestone_architecture_gate.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} 
-m unittest tests.test_contract_milestone_architecture_gate.ContractTests.test_invalid_rejected","expect_exit":0,"id":"
c2"}],"kind":"cases"}},{"ac_id":"AC-80","criterion":"c1：比例推导数量有依据且允许各里程碑大小不同。c2：把 X% 
反向强制每个里程碑或缺基数来源被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_milestone_scale.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_milestone_scale.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-81","criterion":"c1：匹配对象的占位在注册前存在并形成可列债务。c2：注册后补占位、hash 不符或只有空 stub 被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_review_placeholders.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_review_placeholders.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-82","criterion":"c1：矩阵每格有正反与新码可复现收据。c2：漏格、无码 fix 
或拿掉判据测试仍绿被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_contract_test_matrix.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_contract_test_matrix.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-83","criterion":"c1：收口完成后按注册数据移交写权。c2：收口未完成即移交或需改属主源码才能移交被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程
退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_handover.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_drawing_handover.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-84","criterion":"c1：授权范围内重开修复再收口留全链。c2：借重开改已受理合同或抢回已移交模块被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_drawing_reopen.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_drawing_reopen.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-85","criterion":"c1：退出码和声明 stderr 码匹配时证据成立。c2：退出码正确但首行码不符或把 stdout 冒作 stderr 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_evidence_error_codes.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_evidence_error_codes.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-86","criterion":"c1：真实多跳链按首次触达顺序完整声明可通过。c2：漏跳、多跳、重复或集合相同但顺序颠倒被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，
测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ordered_multihop.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_ordered_multihop.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-87","criterion":"c1：空目录初始化后重复执行字节不变且账本无事件。c2：覆盖已有 PRD 或生成虚构需求的初始化被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 
0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_project_init.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest test
s.test_contract_project_init.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id"
:"AC-88","criterion":"c1：统一与模块入口对同输入输出语义和退出码一致。c2：某子命令缺失或统一入口绕过模块判据被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_unified_cli.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests
.test_contract_unified_cli.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"
AC-89","criterion":"c1：首次与重复签字、升版 resign 保留内容和旧签历史。c2：摘要不符而未 resign 
直接覆盖或历史写失败仍改签名被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_prd_confirmation.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_prd_confirmation.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-90","criterion":"c1：agent 默认签字与有明确来源的授权签字可核。c2：无授权写 operator 或账本身份和 confirmation 
不符被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_signature_identity.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_signature_identity.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-91","criterion":"c1：四事实完整、对象匹配且 pass 的注册前评审有效。c2：空 stub、无时区、非 pass 
或缺独立声明被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_verifiable_reviews.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_verifiable_reviews.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-92","criterion":"c1：注册占位生成可追溯 waiver 
与授权事实。c2：只有磁盘占位而无法从事件区分被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m 
unittest 
tests.test_contract_waiver_and_grant_events.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_waiver_and_grant_events.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"
kind":"cases"}},{"ac_id":"AC-93","criterion":"c1：模块声明与创建任务双向完整的 CLI 入口有效。c2：仅声明 invoke、无交付模块或 is_new 
绕属主被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_entrypoint_producers.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_entrypoint_producers.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-94","criterion":"c1：下游历史 pin 
与已注册快照一致可消费。c2：把磁盘未注册修改或最新工作稿当已注册事实被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_registered_upstream.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_registered_upstream.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-95","criterion":"c1：正反两 case 均被 criterion 点名且独立有期望。c2：漏点名、重复 id、case 内 setup 
或绝对命令被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ac_cases_schema.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_ac_cases_schema.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-96","criterion":"c1：全部 case 按序执行且收据覆盖完整。c2：跳过反例、缺一结果或多数通过就放行被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_ac_cases_execution.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_ac_cases_execution.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-97","criterion":"c1：白名单 unittest 与合法 argv 能执行正反检查。c2：第三方 runner、shell 
管道或变量展开命令被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_offline_runners.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_offline_runners.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-98","criterion":"c1：独立空目录实验保留全调用与质量结果可比较。c2：删失败证据、预置答案或放宽门禁伪造改善被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_coldstart_evaluation.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_coldstart_evaluation.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-99","criterion":"c1：合法仓库相对路径与占位符命令扫描通过。c2：植入 token 
前缀、盘符或机器路径被扫描拒绝。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_portability_scan.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_portability_scan.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-100","criterion":"c1：安装后从项目目录可调用模块及统一入口。c2：未安装却把 package_installed 
判真或要求私有路径被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_editable_deployment.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_editable_deployment.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-101","criterion":"c1：进程崩溃后锁自动释放并允许下一写者。c2：pid 
抢锁、并发双写或锁忙误报篡改被检出。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_os_write_lock.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tes
ts.test_contract_os_write_lock.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_i
d":"AC-102","criterion":"c1：红证据按声明原因失败且绿证据真实成功。c2：red 退出 0、缺 expect 或无关失败冒作红测试被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_red_receipts.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest test
s.test_contract_red_receipts.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id"
:"AC-103","criterion":"c1：有主未决如实对应并使依赖任务声明假设。c2：源未决遗漏或已决内容被无记录降级被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 
表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_explicit_undecided.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_explicit_undecided.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-104","criterion":"c1：多项非结构错误一次完整报告且 fix 可定位修复。c2：空泛 fix、结构残缺仍发布产物或失败后写 registry 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_actionable_findings.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_actionable_findings.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-105","criterion":"c1：同内容重复校验和注册产物字节一致且无重复事件。c2：同 revision 改内容、跳 revision 或失败后落 registry 
被拒。正反测试均须实际调用被测入口或判据并断言结果及失败副作用，测试进程退出 0 表示断言成立。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_versioned_artifacts.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_versioned_artifacts.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-106","criterion":"c1：签名 confirmed_at 作为签名事实保留，事件时间仍只由 at 表达。c2：除签名例外以外 payload 
出现第二事件时钟被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_signature_time_exception.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_signature_time_exception.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],
"kind":"cases"}},{"ac_id":"AC-107","criterion":"c1：写前未到高水位的完整事件可写后越线且下一写先轮转。c2：为了硬守阈值截断事件或回滚已成功追加被检出。测试须检查返回内容与事件/文件差集，
不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_rotation_after_crossing.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_rotation_after_crossing.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"
kind":"cases"}},{"ac_id":"AC-108","criterion":"c1：同一不一致 last_hash 多次恢复最多一条 
system.recovered。c2：冷启动缺缓存却写恢复事件被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_recovery_idempotency.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_recovery_idempotency.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-109","criterion":"c1：两通道多组在总 6 次或 900 
秒先到时结束本轮尝试。c2：以每组尚有次数为由突破总预算被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_total_dispatch_budget.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_total_dispatch_budget.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"ki
nd":"cases"}},{"ac_id":"AC-110","criterion":"c1：pending/current 带真实 capability_ref 的 skip 可留痕且不冒称 accepted。c2：未授权 skip 
或用超时默认 skip 被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_authorized_skip.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_authorized_skip.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-111","criterion":"c1：空转持续写健康心跳且不追加事实事件。c2：超过 15 
秒无心跳却仍报告健康被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_heartbeat_without_events.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_heartbeat_without_events.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],
"kind":"cases"}},{"ac_id":"AC-112","criterion":"c1：交接会话时循环不中断且接班者得到判断快照与证据指针。c2：只改 session_id 
不留前任判断的交接被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_handover_continuity.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_handover_continuity.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-113","criterion":"c1：p1/p2 边界按有受理门槛的 p1 报告且可争议。c2：把需要修的缺陷降成纯优化 p3 
隐藏收口债务被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_severity_thresholds.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_severity_thresholds.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-114","criterion":"c1：M2、M10 按数值排且修改排期不改 PRD 内容签名。c2：按字符串把 M10 排在 M2 
前或靠文件存在冒充确认被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_numeric_milestones.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_numeric_milestones.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind"
:"cases"}},{"ac_id":"AC-115","criterion":"c1：列表首行不变而续段修改可触发条款重判。c2：只绑定首行导致续段变化仍沿用旧判定被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","v
erify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_claim_continuation_hash.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_claim_continuation_hash.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"
kind":"cases"}},{"ac_id":"AC-116","criterion":"c1：有 id/reason/by/at 的 retired 
保留原文且可审计。c2：直接删锚点或缺任一作废事实被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_retired_source.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest te
sts.test_contract_retired_source.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac
_id":"AC-117","criterion":"c1：精确替换旧标记块保持块外用户文字且只留一个块。c2：注入覆盖用户文字或重复保留两块被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases
":[{"cmd":"{python} -m unittest 
tests.test_contract_replace_rules_block.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_replace_rules_block.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind
":"cases"}},{"ac_id":"AC-118","criterion":"c1：唯一集成任务依赖全体任务并跑遍每入口 
e2e。c2：多个集成任务或最后任务漏一入口被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_integration_last.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_integration_last.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-119","criterion":"c1：声明的 import_only 仅导入行迁移可核实。c2：借 import_only 
修改业务分支或常量被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_import_only_diff.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest 
tests.test_contract_import_only_diff.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},
{"ac_id":"AC-120","criterion":"c1：磁盘 PRD 升版后旧图仍按注册历史 hash 校验。c2：强行拿最新工作稿 hash 替换历史 pin 
被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_historical_hash_lookup.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_historical_hash_lookup.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}},{"ac_id":"AC-121","criterion":"c1：预算从三降二不追溯第三次历史，只阻后续变更。c2：降额导致合法历史被改判或督导自增预算被拒。测试须检查返回内容与事件/文件差集，不能只断言退
出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_budget_lowering.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_budget_lowering.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-122","criterion":"c1：AC 
延后到未来里程碑仅计覆盖、不计验证，目的地可追踪。c2：到期里程碑仍缺验收证据却以旧延期永久豁免被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m 
unittest tests.test_contract_deferred_deadline.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} 
-m unittest tests.test_contract_deferred_deadline.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-123","criterion":"c1：相同命令输出及 head 重跑摘要相同且重复收口幂等。c2：digest 未绑定计算 head 
导致并发新事件后仍收口被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_closure_head_binding.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_closure_head_binding.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kin
d":"cases"}},{"ac_id":"AC-124","criterion":"c1：两个基于同 head 的写者仅一个先成功，后者重验或明确冲突。c2：过期 head 
未比对就追加或锁内跑子进程被检出。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_cas_race.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest tests.te
st_contract_cas_race.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"ac_id":"AC-125
","criterion":"c1：有 scope 和到期的独立任务豁免只放行该任务。c2：豁免旁路其他任务或清全局 major hold 
被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_scoped_override.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m unittest t
ests.test_contract_scoped_override.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"kind":"cases"}},{"
ac_id":"AC-126","criterion":"c1：先保存旧签名再原子更换新签名，同内容再次 resign 
不新增事实。c2：旧签名历史写入失败仍覆盖当前签名被拒。测试须检查返回内容与事件/文件差集，不能只断言退出码。","verify":{"cases":[{"cmd":"{python} -m unittest 
tests.test_contract_resign_history_failure.ContractTests.test_valid","expect_exit":0,"id":"c1"},{"cmd":"{python} -m 
unittest tests.test_contract_resign_history_failure.ContractTests.test_invalid_rejected","expect_exit":0,"id":"c2"}],"k
ind":"cases"}}],"confirmation":{"at":"2026-11-10T01:54:41+08:00","by":"agent","digest":"00e71ca1c7a4b45c22f7c9902a2f817
c3f3b1cff9231dc5217acdb3c7dd277ae"},"constraints":["本轮只形成并注册 PRD，不生成架构、里程碑或图纸。","历史讨论中的授权只作来源证据，不构成本轮签署身份；本轮由 agent 
确认。","验收命令定义未来产品验证合同，测试模块待图纸任务创建；当前 PRD 门仅验证结构、来源、签名和覆盖，不证明产品已实现。","评审机器的 p0–p3 与 accepted 等未来能力保留为产品需求，实施排期另行确认；本轮只用真实
占位记录。"],"glossary":[{"definition":"账本活动段边界的可校验索引，不是真值。","empty_state":"缺失时静默从完整事件重建","fields":"seg/first_seq/last_seq/h
ead_hash/snapshot_seq","source_refs":["codist/REQUIREMENTS.draft#13"],"term":"HEAD","when":"追加或轮转后","writer":"账本工具"},{"
definition":"fold 到指定序号的可删缓存。","empty_state":"不存在则回放归档和活动段","fields":"snapshot_seq 与派生投影","source_refs":["codist/REQUIR
EMENTS.draft#13"],"term":"snapshot","when":"轮转及缓存重建","writer":"账本工具"},{"definition":"跨段连续的追加事件流水，系统唯一事实源。","empty_state
":"无事件表示尚未发生事实，不等于结构损坏","fields":"十一字段封套及各事件载荷","source_refs":["codist/REQUIREMENTS.draft#06"],"term":"ledger","when":"
合法动作提交时","writer":"持 OS 锁的唯一物理写者"},{"definition":"不自动清理的只读历史事件段。","empty_state":"无历史段的空目录合法","fields":"归档段、index、sha256
","source_refs":["codist/REQUIREMENTS.draft#13"],"term":"archive","when":"活动段达到高水位后","writer":"轮转工具"},{"definition":"全局
 seq 连续流的一个物理 JSONL 段。","empty_state":"空 current 的重复轮转为幂等空操作","fields":"first_seq/last_seq/prev_hash/head_hash","source
_refs":["codist/2026-10-22-review-round2#05"],"term":"segment","when":"轮转创建","writer":"账本工具"},{"definition":"按里程碑切分的任务、
依赖与接线合同。","empty_state":"未注册就不能当施工事实","fields":"scope/tasks/modules/entrypoints/wiring/confirmation","source_refs":["co
dist/DRAWING.draft#02"],"term":"drawing","when":"上游注册且里程碑确认之后","writer":"agent 编写，校验器注册"},{"definition":"连接注册 PRD 
与里程碑的系统架构合同。","empty_state":"缺失不能确认下游，minimal 
也须登记","fields":"组件、层、驱动、ADR、证据、迁移与签名","source_refs":["codist/2026-11-02-architecture#03"],"term":"ARCH","when":"PRD 
注册后、里程碑确认前","writer":"agent 编写，工具注册"},{"definition":"督导选定的当前施工任务，worker 
只认该任务。","empty_state":"必须返回可执行任务或明确等待原因","fields":"任务 id 
与派发轮次","source_refs":["codist/FLOW.draft#14"],"term":"current","when":"激活或合法恢复状态时","writer":"supervisor 事件入口，fold 
派生"},{"definition":"评审清账后的任务终态。","empty_state":"没有受理事件不视为已完成","fields":"task.accepted 
与评审/证据引用","source_refs":["codist/FLOW.draft#05"],"term":"accepted","when":"无阻断 finding 与 pending dispute","writer":"督导经
权限入口发起"},{"definition":"为满足需求必需而未独立列为产品能力的可追溯支撑。","empty_state":"缺登记不能用基础设施理由豁免新能力","fields":"owner、理由及需求回指","source_re
fs":["codist/2026-11-01-m2-executability#02"],"term":"infrastructure","when":"公开能力或中间能力登记时","writer":"设计/评审 
agent"}],"goal":"以事件为真值，将讨论、PRD、系统架构、里程碑、图纸和施工评审串成可追溯、可验证、可迁移的流程；机器核可判事实，agent 
作语义判断，授权与欠账显式可见。","open_questions":[],"out_of_scope":[{"item":"token/usage、成本计价与 
agent_reported_ms","reason":"REQUIREMENTS.draft 第 6 节明确暂缓。"},{"item":"未签的跳过复活新语义","reason":"2026-10-21-skip 仍标 U-13 
待签；仅保留既有授权 skip，不承诺 task.resumed 或自动重指。"},{"item":"自动生成 PRD/架构正文、UML 建模与依赖准入白名单","reason":"架构与冷启动讨论明确不做；内容由 agent 
形成，工具只核可判项。"},{"item":"PRD capabilities/子句 schema、步骤级双份 
produces/consumes、符号配置产物","reason":"2026-11-01-m2-executability 明确暂缓或不做。"},{"item":"第三方 runner 与模型向量判重","reason":"后续 
ac-contract 将可执行面定为标准库 unittest；prd-validation 明确不做向量判重。"},{"item":"历史项目图号、提交、旧 
hash、样例黄金向量和当轮授权","reason":"仅为讨论证据，不是本次空项目的现状、注册事实或权限。"},{"item":"本轮阶段二及以后产物、施工派工或收口证明","reason":"本次只交可注册 PRD；产品未来能力写为需
求，实施顺序待后续授权。"}],"prd_id":"PRD-0001","requirements":[{"acceptance":["AC-01"],"origin":"user","req_id":"REQ-01","source_r
efs":["codist/DRAWING.draft#02","codist/REQUIREMENTS.draft#01","codist/REQUIREMENTS.draft#02"],"statement":"事件流水是唯一真值，任
务状态、current、进度和待评审由 fold 派生，视图不得回写；快照可删除重建，持久数据库不得参与派工、开工或收口判据。"},{"acceptance":["AC-02","AC-106"],"origin":"user","req
_id":"REQ-02","source_refs":["codist/REQUIREMENTS.draft#05","codist/REQUIREMENTS.draft#06","codist/REQUIREMENTS.draft#0
7","codist/REQUIREMENTS.draft#13","codist/REQUIREMENTS.draft#21"],"statement":"事件封套固定为 
v、seq、event_id、type、at、actor、object、cause_seq、payload、prev_hash、hash；全局 seq 连续，UUIDv7，UTC 毫秒，规范 LF 无 BOM，链跨段连续，签名时点例外不得
充当事件时钟。"},{"acceptance":["AC-03"],"origin":"user","req_id":"REQ-03","source_refs":["codist/2026-10-21-supervisor#04","c
odist/2026-10-22-review-round2#03","codist/2026-10-23-closure#16","codist/REQUIREMENTS.draft#02","codist/REQUIREMENTS.d
raft#08"],"statement":"物理写者唯一，actor 表示语义来源；能力清单在 append 前一处判定，worker 只能申请，validator 独占注册与 system.recovered 
系统事实，operator 扩权须有 capability_ref，越权拒绝并留痕。"},{"acceptance":["AC-04"],"origin":"user","req_id":"REQ-04","source_refs":["
codist/REQUIREMENTS.draft#03","codist/REVIEW.draft#18"],"statement":"账本判定单条至多 4 KB，大对象只存仓库相对路径与 
sha256，报告原文、stdout、prompt 和 diff 不内嵌；引用文件须已提交，落账 commit 不得 amend/rebase，diff 由 git show 取。"},{"acceptance":["AC-05","AC
-107"],"origin":"user","req_id":"REQ-05","source_refs":["codist/2026-10-22-drawing-refine#02","codist/2026-10-22-review
-round2#05","codist/REQUIREMENTS.draft#13"],"statement":"活动段达到 8 MiB 或 20000 条的 90% 高水位时在下次写前轮转；先快照再归档、索引、HEAD、空 
current，按 seq 排序且永不自动删归档；写后越线不截断，空段轮转幂等，目录缺失拒绝。"},{"acceptance":["AC-06","AC-108"],"origin":"user","req_id":"REQ-06","s
ource_refs":["codist/2026-10-22-review-round2#03","codist/REQUIREMENTS.draft#02","codist/REQUIREMENTS.draft#13"],"state
ment":"HEAD 与 snapshot 是可校验缓存；缺失时静默全量重建且不写恢复事件，HEAD 存在但与链不符时全量验链后由工具追加一次 system.recovered，以 type 与 last_hash 幂等；结构损坏不得伪
装缓存恢复。"},{"acceptance":["AC-07"],"origin":"user","req_id":"REQ-07","source_refs":["codist/2026-10-22-review-round2#02",
"codist/2026-10-23-rev7#01","codist/2026-10-23-rev7#04"],"statement":"跨段读取只有一个入口，按 seq 
升序返回完整逻辑流，不缓存也不承担验链；所有消费者经此入口，段缺失、重名、乱序拒绝，命令退出 2 且 stderr 首行为对应码，不漏 traceback。"},{"acceptance":["AC-08"],"origin":"user
","req_id":"REQ-08","source_refs":["codist/REQUIREMENTS.draft#02"],"statement":"任务表格/JSON 与单语句 SQL 查询只读 fold 
结果及图纸依赖边，在内存查询后退出，不 ALTER、不迁移、不 UPDATE 状态、不回写；8 MiB 或全量查询超过 200 ms 才考虑只读索引，先分片再快照。"},{"acceptance":["AC-09"],"origin":"
user","req_id":"REQ-09","source_refs":["codist/DRAWING.draft#04","codist/DRAWING.draft#06","codist/DRAWING.draft#25","c
odist/DRAWING.draft#27","codist/REQUIREMENTS.draft#10"],"statement":"内容哈希不含绝对路径、盘符、家目录、机器身份、时钟、mtime 或 locale，统一相对 
POSIX 路径与 LF；内容哈希跨机器复现，事件和报告哈希承诺原始证据字节，confirmation 不进入内容哈希。"},{"acceptance":["AC-10"],"origin":"user","req_id":"REQ-10
","source_refs":["codist/REQUIREMENTS.draft#10","codist/REQUIREMENTS.draft#11","codist/REQUIREMENTS.draft#15"],"stateme
nt":"同一 commit 与达标环境支持迁移：Python 至少 3.12、git、可写工作区及可用通道；项目 codist.toml 非机密且启动校验，凭据只在环境/内存，doctor 脱敏报告，DSH 
端点须发现；{python} 只在执行层解析为 sys.executable，允许 CODIST_PYTHON 显式覆盖。"},{"acceptance":["AC-11","AC-109"],"origin":"user","req_i
d":"REQ-11","source_refs":["codist/DRAWING.draft#06","codist/FLOW.draft#11","codist/REQUIREMENTS.draft#09","codist/REQU
IREMENTS.draft#17","codist/REQUIREMENTS.draft#20"],"statement":"DSH、Claude、Codex 为按优先级串行回退链；每通道至多三组、每组合至多两次，总 worker 3 
次/90 分钟、review 6 次/15 分钟优先；记录每次派发的 runner、合同哈希、超时、结果、错误分类与证据，耗时派生。"},{"acceptance":["AC-12","AC-110"],"origin":"user","
req_id":"REQ-12","source_refs":["codist/2026-10-21-skip#01","codist/DRAWING.draft#08","codist/FLOW.draft#03","codist/FL
OW.draft#04","codist/FLOW.draft#05","codist/FLOW.draft#17","codist/REQUIREMENTS.draft#04"],"statement":"任务串联经过 
pending、current、completed、reviewing、repairing、blocked、accepted、skipped；依赖全 accepted 才激活，worker 只认 current，完成须 HEAD 
证据一致，评审未清 p0/p1 或争议不得 accepted；授权 skip 需留痕。"},{"acceptance":["AC-13"],"origin":"user","req_id":"REQ-13","source_refs":[
"codist/2026-10-21-skip#02","codist/FLOW.draft#01","codist/FLOW.draft#02","codist/FLOW.draft#06","codist/FLOW.draft#07"
,"codist/FLOW.draft#08","codist/FLOW.draft#09","codist/FLOW.draft#10","codist/FLOW.draft#15","codist/REQUIREMENTS.draft
#04","codist/REQUIREMENTS.draft#20"],"statement":"stalled 是派生停摆标记，不是 blocked 状态；重试、默认推进、降级通知后，只有必须人答的问题可阻塞；block 用闭集并带 
object、rule、suggested_action、default_if_ignored 与可证解除条件，不得自动 accepted/skip。"},{"acceptance":["AC-14","AC-111"],"origin"
:"user","req_id":"REQ-14","source_refs":["codist/2026-10-21-decisions#04","codist/2026-10-21-supervisor#04","codist/FLO
W.draft#12","codist/FLOW.draft#13","codist/FLOW.draft#14","codist/FLOW.draft#16","codist/FLOW.draft#18","codist/FLOW.dr
aft#19","codist/REQUIREMENTS.draft#04","codist/REQUIREMENTS.draft#12"],"statement":"督导 tick 默认 2 秒、心跳 5 秒、15 
秒失活降级；inbox mtime/size 轮询不超过 1 秒且零 token；每 tick 最多一步、无动作不落账，选任务为全函数，输出任务或明确等待原因，并按退避及 30 分钟去重通知。"},{"acceptance":["AC-1
5","AC-112"],"origin":"user","req_id":"REQ-15","source_refs":["codist/2026-10-21-decisions#05","codist/2026-10-21-rulin
gs#05","codist/2026-10-21-rulings#06","codist/2026-10-21-supervisor#01","codist/2026-10-21-supervisor#02","codist/2026-
10-21-supervisor#04","codist/2026-10-21-supervisor#05","codist/2026-10-21-supervisor#06"],"statement":"督导由常驻 agent 
会话与确定性循环组成：判断归 agent、权限校验及落账归代码，judge 接口可替换为离线假实现；交接不中断循环，记录 from/to/reason，判断保留摘要、输入快照与外部证据，接班者读取记录。"},{"acceptance":[
"AC-16"],"origin":"user","req_id":"REQ-16","source_refs":["codist/REQUIREMENTS.draft#12"],"statement":"note 
不是阻塞或申请，正文至多 500 字；affects_current 唤醒督导目标 5 秒接手，worker 默认继续，叫停在 step 边界；非当前 note 不排本轮，升版前列 stale，关闭须 disposition 与理由，继续
则显式立债。"},{"acceptance":["AC-17"],"origin":"user","req_id":"REQ-17","source_refs":["codist/REQUIREMENTS.draft#16","codis
t/REVIEW.draft#01","codist/REVIEW.draft#02","codist/REVIEW.draft#03","codist/REVIEW.draft#04","codist/REVIEW.draft#05",
"codist/REVIEW.draft#15","codist/REVIEW.draft#19"],"statement":"代码评审由同一 worker 同次派发串行 biz→break→arch，pass 
起止各一次且发现即追加；评审者只读代码及白名单命令、只写报告目录；架构纪律须项目逐项确认，22 条仅推荐，清单版本与 hash 固定。"},{"acceptance":["AC-18","AC-113"],"origin":"user",
"req_id":"REQ-18","source_refs":["codist/REQUIREMENTS.draft#19","codist/REVIEW.draft#03","codist/REVIEW.draft#06","codi
st/REVIEW.draft#07","codist/REVIEW.draft#09","codist/REVIEW.draft#10","codist/REVIEW.draft#12","codist/REVIEW.draft#13"
,"codist/REVIEW.draft#14","codist/REVIEW.draft#15","codist/REVIEW.draft#16","codist/REVIEW.draft#18"],"statement":"评审 
JSONL 是追加真值，seq 连续、fid 唯一、包哈希一致；finding 含 pass 对应证据、合法 locus 与闭集分类；p0/p1 阻受理、p2 记债、p3 可检索，边界不确定取有门槛一侧，md/JSON 为确定性派生产物。
"},{"acceptance":["AC-19"],"origin":"user","req_id":"REQ-19","source_refs":["codist/REVIEW.draft#03","codist/REVIEW.dra
ft#11","codist/REVIEW.draft#15"],"statement":"评审必须计算完整 diff 与图纸模块边界，越界文件须由 break finding 全覆盖，forbidden 命中须 p0，删除测试至少 p1
，邻接公开契约变动须报影响面；评审报告不能静默漏掉破坏性变更。"},{"acceptance":["AC-20"],"origin":"user","req_id":"REQ-20","source_refs":["codist/2026
-10-21-decisions#02","codist/2026-10-21-decisions#05","codist/2026-10-21-decisions#06","codist/2026-10-21-supervisor#04
","codist/2026-10-21-supervisor#06","codist/REQUIREMENTS.draft#17","codist/REQUIREMENTS.draft#18","codist/REQUIREMENTS.
draft#21","codist/REVIEW.draft#19"],"statement":"finding 指纹由督导按 code、相对路径、symbol 计算，不含行号时钟；争议先机械筛再受限 judge 给 
upheld/dismissed/adjusted，超时或无通道默认 upheld，可补证一次；仍反驳或同指纹再争议升级人判，通道隔离为建议。"},{"acceptance":["AC-21"],"origin":"user","req_
id":"REQ-21","source_refs":["codist/2026-10-23-closure#10","codist/REVIEW.draft#10","codist/REVIEW.draft#17","codist/RE
VIEW.draft#18"],"statement":"所有评审意见须关闭或转 owner 与到期条件明确的债务；p0/p1 阻任务受理，p1/p2 未关闭阻图纸收口，p2 项目收口前修复或显式 
operator.override，p3 需可检索且可 polish 派工，不得自动降级隐藏。"},{"acceptance":["AC-22"],"origin":"user","req_id":"REQ-22","source_ref
s":["codist/2026-10-21-decisions#02","codist/2026-10-21-decisions#04","codist/2026-10-21-progress-report#01","codist/20
26-10-21-progress-report#02","codist/2026-10-21-progress-report#04","codist/2026-10-21-progress-report#05","codist/2026
-10-21-repair#05"],"statement":"生成纯 Markdown PROGRESS：里程碑、全需求、图纸交付效果、任务映射、验收覆盖五表加缺口和未决；六档取需求最远阶段，映射只读 
traces，确定性无墙钟，write/check 可检过期，repair 版本列批准人与理由。"},{"acceptance":["AC-23","AC-114"],"origin":"user","req_id":"REQ-23","
source_refs":["codist/2026-10-21-milestones#01","codist/2026-10-21-milestones#02","codist/2026-10-21-milestones#04","co
dist/2026-10-21-milestones#05","codist/2026-10-21-progress-report#05","codist/2026-10-21-rulings#02","codist/2026-10-21
-rulings#03","codist/2026-10-21-rulings#04","codist/2026-10-21-scope-drift#02","codist/2026-10-22-drawing-refine#10","c
odist/DRAWING.draft#04"],"statement":"PRD 注册后 agent 提议里程碑、用户裁决再由工具生成计划并记确认事实；全部 REQ 唯一归属，M1…M99 数字排序，每项含起点目标和 
after；改排期不重签 PRD，未经确认不出图，第一张图按第一里程碑范围。"},{"acceptance":["AC-24"],"origin":"user","req_id":"REQ-24","source_refs":["codi
st/2026-10-21-decisions#06","codist/2026-10-21-traceability#01","codist/2026-10-21-traceability#02","codist/2026-10-21-
traceability#04","codist/2026-10-21-traceability#05","codist/2026-10-21-traceability#06","codist/2026-11-02-prd-validat
ion#01"],"statement":"需求讨论是唯一 PRD 输入，工具机械切稳定锚点，每锚点显式判定，prd target 与 REQ source_refs 双向一致；sources check 给逐条 fix，prd 
register 用同一覆盖门，不容整节沉默消失或凭空需求。"},{"acceptance":["AC-25","AC-115"],"origin":"user","req_id":"REQ-25","source_refs":["cod
ist/2026-10-21-traceability#04","codist/2026-10-21-traceability#05","codist/2026-11-02-prd-validation#01","codist/2026-
11-02-prd-validation#02","codist/2026-11-02-prd-validation#04","codist/2026-11-07-coldstart-gaps#07"],"statement":"节内列表
、表格行与规范性句切稳定 claim id 并绑定摘要/续行/行位；逐条唯一 REQ 或理由，不靠批量豁免；claims init 增量保留旧判定，只为新条款建骨架，重建需显式授权，注册前闭包校验。"},{"acceptance":["A
C-26","AC-116"],"origin":"user","req_id":"REQ-26","source_refs":["codist/2026-10-21-rulings#13","codist/2026-10-23-clos
ure#15","codist/2026-10-23-closure#16","codist/2026-11-01-m2-executability#09","codist/2026-11-08-audit-gaps#08"],"stat
ement":"讨论记录只可追加锚点或修订正文，不删历史锚点、不降级已入 PRD 判定；baseline 保存正文摘要和行区间，正文改须重判，作废须 retired 四事实并保留正文；新 PRD 注册也执行同一单调门。"},{"accep
tance":["AC-27"],"origin":"user","req_id":"REQ-27","source_refs":["codist/2026-10-22-drawing-refine#03","codist/2026-11
-01-glossary#01","codist/2026-11-01-glossary#02"],"statement":"PRD 术语表定义 
term、definition、writer、when、fields、empty_state、source_refs 七段，专有词使用须有定义；机器块 glossary 绑定内容 hash，正文表保留兼容；不得把检查存在说成历史各版都已被
检查。"},{"acceptance":["AC-28"],"origin":"user","req_id":"REQ-28","source_refs":["codist/2026-10-21-delivery#01","codist/
2026-10-21-delivery#02","codist/2026-10-21-delivery#03","codist/2026-10-21-delivery#04","codist/2026-10-21-rulings#12",
"codist/2026-11-07-coldstart-gaps#07"],"statement":"交付一个工具、五片按时刻切的 skill 与一份注入规则；每片不超过 200 行、路由不超过 50 行，不复制契约；doctor 
校验 skill 命令、flag、码表及判定枚举与工具一致，漂移阻塞开工。"},{"acceptance":["AC-29"],"origin":"user","req_id":"REQ-29","source_refs":["codis
t/2026-10-21-delivery#05","codist/2026-11-07-coldstart-gaps#01","codist/2026-11-07-coldstart-gaps#03","codist/2026-11-0
7-coldstart-gaps#07"],"statement":"next 只读账本及注册事实确定当前阶段、唯一建议动作、应加载 skill 和阻塞；开工及每阶段一次列全评审/占位/干跑/pin/影响面缺件，不猜阶段、不缓存、不取墙钟
；流程前置不满足与内容写错分别分类。"},{"acceptance":["AC-30","AC-117"],"origin":"user","req_id":"REQ-30","source_refs":["codist/2026-10-
21-decisions#02","codist/2026-10-21-rule-injection#01","codist/2026-10-21-rule-injection#02","codist/2026-10-21-rule-in
jection#04","codist/2026-10-21-rule-injection#05","codist/2026-10-21-rule-injection#06","codist/2026-10-21-rulings#07",
"codist/2026-10-21-rulings#08","codist/2026-10-21-rulings#09","codist/2026-10-21-rulings#10","codist/2026-10-21-traceab
ility#05"],"statement":"首次接入将督导/worker/reviewer 约束原样追加规则文件并请用户确认；按已有文件、环境、询问顺序选址，旧块按标记替换，带版本与 digest；doctor 一处判 OK/STAL
E/DRIFT/MISSING，缺注入或确认阻开工，显式豁免须授权留账并持续可见。"},{"acceptance":["AC-31"],"origin":"user","req_id":"REQ-31","source_refs":["c
odist/DRAWING.draft#01","codist/DRAWING.draft#02","codist/DRAWING.draft#03","codist/DRAWING.draft#04","codist/DRAWING.d
raft#07","codist/DRAWING.draft#08","codist/DRAWING.draft#18","codist/DRAWING.draft#19","codist/DRAWING.draft#20","codis
t/DRAWING.draft#21"],"statement":"图纸引用 PRD 的 REQ/AC 并按 milestone 声明非空 scope，任务 traces 不越 scope 且完整覆盖；任务 id 
唯一、依赖无环、entry 唯一且可达，最多一个集成任务且最后依赖其余任务，正文不复制需求合同。"},{"acceptance":["AC-32"],"origin":"user","req_id":"REQ-32","source_re
fs":["codist/DRAWING.draft#08","codist/DRAWING.draft#09","codist/DRAWING.draft#24","codist/DRAWING.draft#25"],"statemen
t":"每任务有交付物形状与不变量、可判 expected、1–5 条语义 must_not、连续步骤及证据命令；machine expected 绑定本任务 run 并进入 done_when，fail 
至少一条看似绿却不算完成的反例，禁止 mock 壳替代真实证据。"},{"acceptance":["AC-33"],"origin":"user","req_id":"REQ-33","source_refs":["codist/202
6-10-23-closure#20","codist/DRAWING.draft#03","codist/DRAWING.draft#08","codist/DRAWING.draft#10","codist/DRAWING.draft
#22"],"statement":"touches 触发持久化幂等事务、并发锁、注入时钟、配置、状态权威、确定性、领域类型、错误分类、退役及契约版本声明；不适用写 na 与理由；declarations 键闭集，新增类须 
REQ/AC、收据与 schema 升版。"},{"acceptance":["AC-34","AC-118"],"origin":"user","req_id":"REQ-34","source_refs":["codist/2026-
10-22-drawing-refine#06","codist/DRAWING.draft#03","codist/DRAWING.draft#05","codist/DRAWING.draft#11","codist/DRAWING.
draft#20","codist/DRAWING.draft#22","codist/DRAWING.draft#23","codist/DRAWING.draft#34"],"statement":"每入口有真跑入口的 e2e，每 
wiring 有正例和畸形输入负例；端点须解析到入口或 authority，每 authority 有消费边，每模块至少被接线触达，集成任务覆盖所有入口；常驻能力声明 shutdown、health、heartbeat。"},{"acce
ptance":["AC-35"],"origin":"user","req_id":"REQ-35","source_refs":["codist/2026-10-22-drawing-refine#05","codist/2026-1
0-22-drawing-refine#08","codist/2026-10-22-review-round2#04"],"statement":"图纸每个必填字段须被 REQ 认领并互指；prerequisite 是闭集 
DSL，task_accepted、prd_registered、milestone_confirmed 及已批准 package_installed 参数须校验，禁止散文和自证死锁。"},{"acceptance":["AC-36"],
"origin":"user","req_id":"REQ-36","source_refs":["codist/2026-10-22-drawing-refine#01","codist/2026-10-22-drawing-refin
e#06","codist/2026-11-01-m2-executability#08"],"statement":"图纸关系校验须证明创建者唯一且真实、入口使用发生在创建任务依赖闭包后、created_by 
与解析属主一致、task_accepted 不指自己、step 解析到入口/模块/runner、wiring 被下游实际走到且 e2e 签名等于 invoke。"},{"acceptance":["AC-37"],"origin":"us
er","req_id":"REQ-37","source_refs":["codist/2026-10-22-drawing-refine#12"],"statement":"图纸确认前由无出图上下文的 worker 
只读干跑，复述任务边界、验收映射与缺口，记录早于确认且绑定 digest；差异逐条处置为改图、进 PRD 或有理由不成立，无记录或开放缺口不得签署。"},{"acceptance":["AC-38"],"origin":"user","r
eq_id":"REQ-38","source_refs":["codist/2026-10-22-drawing-refine#09"],"statement":"已实现需求仍须图纸认领，可用 baseline 
任务只补断言与收据，明确起点和目标；仍走 completed→reviewing→accepted，不将现状已满足冒充跳过评审。"},{"acceptance":["AC-39"],"origin":"user","req_id":"RE
Q-39","source_refs":["codist/2026-10-21-scope-drift#08","codist/2026-10-22-drawing-refine#04","codist/DRAWING.draft#05"
,"codist/DRAWING.draft#22","codist/DRAWING.draft#31","codist/DRAWING.draft#32"],"statement":"新/改写代码默认文件 400 行、方法 60 
行、类型 15 成员，图任务上限默认 60；文件 360 行或任务 54 条后新职责另起单元，单次越线不截断、下次先治理；存量超限按棘轮不得增长，预算可由 operator 调整。"},{"acceptance":["AC-40","AC
-119"],"origin":"user","req_id":"REQ-40","source_refs":["codist/2026-10-22-review-round2#07","codist/2026-10-23-closure
#20","codist/2026-10-23-closure#21","codist/2026-10-23-rev7#06","codist/DRAWING.draft#03","codist/DRAWING.draft#22"],"s
tatement":"写权由图纸显式 modules 与 path_prefix 产生，authority 只作引用；模块同名及前缀测试随属主，其余既有文件入一文件一属主的 OWNERS 并写理由；import_only 只能改 impo
rt；缺口只提案，裁决五段留痕，注册前八问须回指证据。"},{"acceptance":["AC-41"],"origin":"user","req_id":"REQ-41","source_refs":["codist/2026-10-
21-repair#01","codist/2026-10-21-repair#02","codist/2026-10-21-repair#03","codist/2026-10-21-repair#04","codist/2026-10
-21-repair#05","codist/2026-10-21-repair#06","codist/2026-10-21-repair#07","codist/2026-10-21-scope-drift#04","codist/R
EQUIREMENTS.draft#04","codist/REQUIREMENTS.draft#17"],"statement":"repair 内容由督导设计、合法性由工具差集判定；amend 比对旧 
revision，通过才生成新版本、保留旧版并登记原因；同任务 AC 缺陷先 repairing，跨任务根因可插 repair，超 scope 转需求流程，工具不替人生成设计。"},{"acceptance":["AC-42"],"ori
gin":"user","req_id":"REQ-42","source_refs":["codist/2026-10-21-repair#06","codist/2026-10-21-rulings#11","codist/2026-
10-21-scope-drift#01","codist/2026-10-21-scope-drift#02","codist/2026-10-21-scope-drift#03","codist/2026-10-21-scope-dr
ift#06","codist/2026-10-21-scope-drift#07","codist/2026-10-21-scope-drift#09","codist/2026-11-01-m2-executability#12"],
"statement":"已 accepted 任务 id、traces、断言、证据永久保留，新 scope 覆盖其 REQ/AC；已派发未完成可授权 skip 留痕，未派发可调整；缩范围须记录 removed_refs、去向、批准人与时
点，旧任务不得继续认领移出需求，状态从账本继承。"},{"acceptance":["AC-43"],"origin":"user","req_id":"REQ-43","source_refs":["codist/2026-10-21-
scope-drift#04"],"statement":"新需求默认在同里程碑新图承接，任务可依赖 DRW-id/task-id，跨图先修再继续由机器判；跨图依赖须真实、无环且满足 accepted 门槛，不依赖督导记忆排序。"},{"
acceptance":["AC-44","AC-120"],"origin":"user","req_id":"REQ-44","source_refs":["codist/2026-10-21-scope-drift#02","cod
ist/2026-10-21-scope-drift#05","codist/2026-10-21-scope-drift#06","codist/2026-10-22-drawing-refine#11","codist/2026-11
-08-ac-contract#04","codist/DRAWING.draft#04","codist/DRAWING.draft#20"],"statement":"历史图按自身钉住的已注册 PRD revision/hash 从 
registry 与事件核对，不因磁盘新版失效；新图 revision 钉最新已注册版本，升版按 scope 与变更求交，仅影响命中图纸并要求复验。"},{"acceptance":["AC-45","AC-121"],"origin":
"user","req_id":"REQ-45","source_refs":["codist/2026-10-21-repair#06","codist/2026-10-21-scope-drift#06","codist/2026-1
0-21-scope-drift#08","codist/REQUIREMENTS.draft#04"],"statement":"统一预算表管任务数、repair 轮数 K 默认 2、动工后 amend 默认 3；只有产出新 
revision 的改动计 amend，重签/重跑/注释不计，未动工不计；operator 可调且降额不追溯，到顶 BLOCK_AMEND_BUDGET 问人，督导不能自增。"},{"acceptance":["AC-46"],"orig
in":"user","req_id":"REQ-46","source_refs":["codist/2026-10-22-requirement-consistency#01","codist/2026-10-22-requireme
nt-consistency#02","codist/2026-10-22-requirement-consistency#03","codist/2026-10-22-requirement-consistency#04"],"stat
ement":"PRD 引用的事件、谓词、错误码与声明规模须和实现闭集核对，未知引用或规模不符给可修 warning；需求先于实现时 warning 不阻注册，评审必须处置，不能静默不报。"},{"acceptance":["AC-47"
],"origin":"user","req_id":"REQ-47","source_refs":["codist/2026-10-22-requirement-consistency#02","codist/2026-11-01-m2
-executability#03","codist/2026-11-08-audit-gaps#06"],"statement":"AC 命令含 cases/setup 须可解析：PRD 注册阶段报告不可达 
warning，出图及收口为硬门并有真实 strict 消费者；冷启动无 src 时按声明模块及路径判，判不了即拒，不因缺源码树关闭检查。"},{"acceptance":["AC-48"],"origin":"user","req_id
":"REQ-48","source_refs":["codist/2026-10-23-closure#01","codist/2026-10-23-closure#05","codist/2026-10-23-closure#08",
"codist/2026-11-01-m2-executability#04","codist/DRAWING.draft#07"],"statement":"里程碑覆盖闭包双向计算：图 scope 是其 milestone REQ 
子集，每条 REQ 被同里程碑注册图覆盖，每条 AC 在同张图被任务认领；未做 REQ 仅有 owner、到期与去向明确的 deferred 才计覆盖，不计已验证。"},{"acceptance":["AC-49","AC-122"],"
origin":"user","req_id":"REQ-49","source_refs":["codist/2026-10-23-closure#05","codist/2026-10-23-closure#07","codist/2
026-10-23-closure#22"],"statement":"收口 L1 当场复跑 done_when 与 AC，manual 须谁/何时/依据记录；依赖后续里程碑的 AC 写 ac_deferred 的 
owner、晚于当前的 due_milestone 与 destination，仅计覆盖，期限到仍未验证必须红，不能默认通过。"},{"acceptance":["AC-50","AC-123"],"origin":"user","req
_id":"REQ-50","source_refs":["codist/2026-10-23-closure#02","codist/2026-10-23-closure#04","codist/2026-10-23-closure#0
5","codist/2026-10-23-closure#06","codist/2026-10-23-closure#09","codist/2026-11-02-architecture#08"],"statement":"L0/L
1 全绿才由 validator 写 milestone.closed，幂等键含 milestone、PRD hash、evidence_digest；证据摘要由排序的输入命令、退出码、输出/测试哈希重算并绑定 head 序号，原文外存；
收口冻结后修改须授权并重收口。"},{"acceptance":["AC-51"],"origin":"user","req_id":"REQ-51","source_refs":["codist/2026-10-23-closure#1
1","codist/2026-10-23-closure#17"],"statement":"created_by 保持入口创建者语义，旧契约用可选 resolution_by 明确解析属主；入口可达符号必须有属主，跨他人 
authority 必须显式声明，不能靠改标签授权写权，新契约多跳按有序链校验。"},{"acceptance":["AC-52"],"origin":"user","req_id":"REQ-52","source_refs":["co
dist/2026-10-23-closure#12","codist/2026-10-23-closure#18","codist/2026-10-23-rev7#02","codist/2026-10-23-rev7#05"],"st
atement":"DSH 通道可创建会话并投递提示，主路径实现且认证/连接/服务拒绝分类；凭据按记录键读取兼容 kind、只在内存，不进日志/prompt/账本，不重启服务；真实只读宿主验收须执行或显式留跳过记录，doctor 只报凭据
三态不打印值。"},{"acceptance":["AC-53"],"origin":"user","req_id":"REQ-53","source_refs":["codist/2026-11-01-m2-executability#
11","codist/2026-11-05-architecture-milestones#12","codist/DRAWING.draft#06"],"statement":"PRD、ARCH、里程碑、图纸机器校验后须有 
agent 语义评审或允许的占位；PRD 每版确认不得被永久授权代替，里程碑与图纸可范围授权督导；意见只能关闭或立债，不把自审冒充独立评审。"},{"acceptance":["AC-54"],"origin":"user","req_i
d":"REQ-54","source_refs":["codist/2026-11-01-m2-executability#01","codist/2026-11-07-coldstart-gaps#04","codist/2026-1
1-08-ac-contract#03"],"statement":"交付物回指 REQ/AC 或登记 infrastructure；每条 AC 由一个任务整条认领，该任务 steps 须覆盖 verify 的全部 
case/setup；命令归一化等价替换须显式 ac_id、原命令、实际命令、理由并落账，报告列替换数不冒称原样执行。"},{"acceptance":["AC-55"],"origin":"user","req_id":"REQ-55"
,"source_refs":["codist/2026-11-01-m2-executability#02"],"statement":"每个新增公开码、flag、子命令须有 REQ/AC 归属或 owner、理由、回指齐全的 
infrastructure；存量冻结基线只判新增，同 owner infrastructure 有上限，禁止一次把全部存量盖章为基础设施。"},{"acceptance":["AC-56"],"origin":"user","req_i
d":"REQ-56","source_refs":["codist/2026-11-01-m2-executability#05","codist/2026-11-07-coldstart-gaps#06"],"statement":"
PRD 升版差集覆盖 statement、criterion、verify、acceptance 链接、source_refs、glossary、out_of_scope；经已注册图 scope 
映射到模块组件生成确定性候选，affected 不得缩小候选；无图须显式无图可映射，不准空集冒充无影响。"},{"acceptance":["AC-57"],"origin":"user","req_id":"REQ-57","sourc
e_refs":["codist/2026-11-01-m2-executability#06"],"statement":"骨架生成器从已注册 PRD、ARCH 与已确认里程碑出任务/依赖/交付物/traces 候选，不生成 PRD 
正文；注册口全量检查 L0/L1/L2 与产物闭包，未绿只报告缺口，不把骨架冒作已注册成品。"},{"acceptance":["AC-58"],"origin":"user","req_id":"REQ-58","source_refs
":["codist/2026-11-01-m2-executability#07"],"statement":"evaluate 只读显式 PRD/图纸/里程碑和基线，不读工作树、不调生成器，确定性输出机器通过率、逐条失败与 
review.pending；报告之后接 agent review 和人工授权，度量不代替门禁。"},{"acceptance":["AC-59"],"origin":"user","req_id":"REQ-59","source_re
fs":["codist/2026-11-01-m2-executability#10","codist/2026-11-08-audit-gaps#07"],"statement":"任务级 produces/consumes 
默认从声明、authority 与命令派生，派生不了才显式回指 REQ；DAG 判先产后用、闭包内消费、产物有生产者与属主、需求有产物兑现，依赖不一致先 warning；交付测试/夹具/脚本须被 created 覆盖。"},{"accep
tance":["AC-60"],"origin":"user","req_id":"REQ-60","source_refs":["codist/2026-11-02-prd-validation#01","codist/2026-11
-02-prd-validation#02","codist/2026-11-02-prd-validation#06"],"statement":"确定性列原子性候选：多源、多验收、长并列句或重叠引用；评审逐条给 
split/merge/keep，keep 也有理由，结论关闭或 owner/到期债务；机器列候选不代判语义。"},{"acceptance":["AC-61"],"origin":"user","req_id":"REQ-61","so
urce_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-prd-validation#01","codist/2026-11-02-prd-validation
#07","codist/2026-11-05-architecture-milestones#02"],"statement":"评审对照项目已确认的架构纪律与注册层/模块判每 REQ 可承载性，写结论及 rule 引用，驳回须改或立债
；机器仅对显式未知模块/层/码告警，不给合理性自动判绿。"},{"acceptance":["AC-62"],"origin":"user","req_id":"REQ-62","source_refs":["codist/2026-11
-02-prd-validation#01","codist/2026-11-02-prd-validation#08"],"statement":"评审须列缓存、事务边界、入口、适配、配置等必要中间能力，并归新增 REQ、并入现有 
REQ 或 owner/理由 infrastructure；图纸产物闭包核对它们出现，评估报告列待处置，缺失不得注册/收口。"},{"acceptance":["AC-63"],"origin":"user","req_id":"REQ-
63","source_refs":["codist/2026-10-21-decisions#02","codist/2026-10-21-decisions#04","codist/2026-10-21-traceability#04
","codist/2026-10-21-traceability#05","codist/2026-11-02-prd-validation#01","codist/2026-11-02-prd-validation#02","codi
st/2026-11-02-prd-validation#09"],"statement":"PRD 注册前独立复核者不看 PRD 及首次结果，只从讨论重抽需求，差异漏抽/多抽/误读逐条处置；记录含身份独立声明、范围、时点，机器只核字段与
顺序，差异按锚点稳定排序且同批归档。"},{"acceptance":["AC-64"],"origin":"user","req_id":"REQ-64","source_refs":["codist/2026-11-02-prd-va
lidation#01","codist/2026-11-02-prd-validation#02","codist/2026-11-02-prd-validation#05"],"statement":"PRD 判重先 
NFC、去围栏反引号、空白标点与小写；statement 相等或源集合及命令集合相等则 block，SequenceMatcher 至少 0.9 且共享源只列评审候选，不用模型/向量判重，结论进入 sidecar。"},{"accepta
nce":["AC-65"],"origin":"user","req_id":"REQ-65","source_refs":["codist/2026-11-02-architecture#01","codist/2026-11-02-
architecture#03","codist/2026-11-05-architecture-milestones#01","codist/2026-11-05-architecture-milestones#02","codist/
DRAWING.draft#04"],"statement":"已注册且签字 ARCH 是 PRD 与里程碑之间必经输入，版本化钉 PRD；里程碑和图纸引用 ARCH 
revision/hash，模块/层为其子集；小项目至多三组件、无并发单部署可 minimal，但仍注册架构并写豁免理由。"},{"acceptance":["AC-66"],"origin":"user","req_id":"REQ-6
6","source_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-architecture#04"],"statement":"ARCH 
每个现状断言须有真实代码行、migration、依赖或注册产物证据；机器核存在、评审核支撑语义；同时给目标、差距、迁移切片、旧路径退役日期和 owner，不能只从计划推断已实现。"},{"acceptance":["AC-67"],"or
igin":"user","req_id":"REQ-67","source_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-architecture#05"],
"statement":"ARCH 质量属性用并发、恢复、规模、确定性的可测场景与预算，排序驱动并说明冲突裁决；未校准预算只告警，today 由上下文注入，检查器不得取系统时钟，同输入输出逐字节相同。"},{"acceptance":["
AC-68"],"origin":"user","req_id":"REQ-68","source_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-archite
cture#06","codist/DRAWING.draft#03","codist/DRAWING.draft#05","codist/DRAWING.draft#22"],"statement":"每现有模块恰映射一个组件与合法项目
层，声明依赖规则、边界反例、违反基线 owner/到期；检查器只经注入上下文读事件/索引/旧产物/人工记录，不得持 root 自读盘，新增违反拒绝，存量棘轮偿还。"},{"acceptance":["AC-69"],"origin":"u
ser","req_id":"REQ-69","source_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-architecture#07"],"stateme
nt":"事件是真值，签名正文以历史版本保留，注册内容快照不可清理且不能只靠事件 hash 派生；提交顺序为内容快照→事件提交点→registry/OWNERS 索引，崩溃后只重建索引投影，不删已引用快照。"},{"acceptance"
:["AC-70","AC-124"],"origin":"user","req_id":"REQ-70","source_refs":["codist/2026-11-02-architecture#02","codist/2026-1
1-02-architecture#08"],"statement":"写提交使用 expected-head CAS：锁外基于 head 算判据，锁内比对，不符重验或拒；锁内仅 
append/head/索引，不全量验链或开子进程；worker 原子投 inbox 由督导落账，收口 digest 绑定计算 head。"},{"acceptance":["AC-71"],"origin":"user","req_id
":"REQ-71","source_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-architecture#09","codist/2026-11-05-ar
chitecture-milestones#03","codist/DRAWING.draft#05"],"statement":"高成本/不可逆架构决策写 gap/options/decision/owner/revisit 
五段，revisit 可证伪；评审先核现状再评边界，每边界有反例或无反对理由；升版附影响面，规模债不增长、逾期显式记录，不静默改期。"},{"acceptance":["AC-72"],"origin":"user","req_id":"
REQ-72","source_refs":["codist/2026-11-02-architecture#02","codist/2026-11-02-architecture#10"],"statement":"非专家流程最多五个领
域问题，给一个推荐、至多一个备选和成本卡；不知道则用默认并记录假设与推翻条件，允许全按推荐；无 driver 不引 pattern，服务化/CQRS/事件溯源升级须 driver、成本和 ADR，minimal 可复核。"},{"acce
ptance":["AC-73"],"origin":"user","req_id":"REQ-73","source_refs":["codist/2026-11-05-architecture-milestones#03","codi
st/2026-11-05-architecture-milestones#04","codist/2026-11-07-coldstart-gaps#02"],"statement":"ARCH 
技术清单覆盖语言运行时、库框架、复用、前后端/API、存储、部署、扩展、并发、安全、观测、配置，逐项决定或 na 加理由；建买表记需求/候选/选择/许可证/维护/退出成本/被否理由，必须回答复用，机器不判断理由优劣。"},{"accept
ance":["AC-74"],"origin":"user","req_id":"REQ-74","source_refs":["codist/2026-11-05-architecture-milestones#05","codist
/DRAWING.draft#05"],"statement":"层集合由项目 ARCH 声明定义与依赖规则，至少覆盖领域与交付，可扩展 
ui/platform/data；新增层须定义、规则和拒绝反例，检查器按本项目集合判，不套全局六层；codist 自身仍用已确认六层。"},{"acceptance":["AC-75"],"origin":"user","req_id":
"REQ-75","source_refs":["codist/2026-11-05-architecture-milestones#06"],"statement":"ARCH 必须 operator 签字或 supervisor 
范围授权代签，confirmation 不进入 arch_hash；实际签署者、来源、时点、理由可追溯，未签或无授权来源视为未签，不得注册。"},{"acceptance":["AC-76"],"origin":"user","req_i
d":"REQ-76","source_refs":["codist/2026-11-05-architecture-milestones#07","codist/2026-11-05-architecture-milestones#13
"],"statement":"ARCH 注册快照须能离线重建正文；回滚为带 rollback_of、理由、签字、影响面的新 revision，不原地改、不新增事件型；stale 按最新内容 hash 判，回滚到相同内容时旧 pin 不 
stale，失败版本图按影响面处置。"},{"acceptance":["AC-77"],"origin":"user","req_id":"REQ-77","source_refs":["codist/2026-11-05-archit
ecture-milestones#02","codist/2026-11-05-architecture-milestones#08"],"statement":"影响记录绑定 PRD/ARCH revision 
对，最新生效不叠加；none/minor/major 三级、缺记录按 major，字段含 affected、diff 证据、理由、决定人、能力与时点；机器算增删模块/换层/组件/驱动候选，人只能加宽，生效点前旧图到下次升版才纳入。"},{
"acceptance":["AC-78","AC-125"],"origin":"user","req_id":"REQ-78","source_refs":["codist/2026-11-05-architecture-milest
ones#09"],"statement":"none 不阻，minor 只调整受影响集合，major 阻里程碑确认、图注册/升版、派工和收口；合法解除为新配对非 major、PRD 新版 revert、再升版非 major 或 
operator 独立任务限范围到期豁免，豁免不清全局 hold；PRD/ARCH 注册自身可继续。"},{"acceptance":["AC-79"],"origin":"user","req_id":"REQ-79","source_
refs":["codist/2026-11-05-architecture-milestones#10"],"statement":"里程碑确认核已注册生效 ARCH pin/hash、无 hold、图层模块为 ARCH 子集与覆盖闭包
；粒度、组件边界、迁移切片合理性由评审判断，工具不以合理性打分代替可计算门。"},{"acceptance":["AC-80"],"origin":"user","req_id":"REQ-80","source_refs":["codi
st/2026-11-05-architecture-milestones#11"],"statement":"里程碑草案允许平均 X% 或目标个数并记录推导；基数默认 REQ/AC，工作量口径注明来源，不把 X% 
当逐项硬指标；首次组件交付不拆、after 保持全序，计划产物携 scale_hint 与 ARCH 引用。"},{"acceptance":["AC-81"],"origin":"user","req_id":"REQ-81","sou
rce_refs":["codist/2026-11-05-architecture-milestones#01","codist/2026-11-05-architecture-milestones#12","codist/2026-1
1-07-coldstart-gaps#03"],"statement":"PRD/ARCH/里程碑/图纸注册前必须有可枚举的匹配版本/hash 占位或合格评审；占位含 reason、target_milestone、固定 prompt、
created_by、at，按既定生效点处理，缺件先列全，不允许事后补票或新设评审债绕门。"},{"acceptance":["AC-82"],"origin":"user","req_id":"REQ-82","source_refs"
:["codist/2026-11-05-architecture-milestones#13","codist/2026-11-05-architecture-milestones#14"],"statement":"新门均登记闭集错误
码、可执行 fix 与命中收据，至少正反例及抽掉判据码消失的变异；影响面三档×四通道×制品类型，以及回滚、占位、层扩展、签字、生效点前后都覆盖，破坏性字段变化须 schema 升版。"},{"acceptance":["AC-83"],"
origin":"user","req_id":"REQ-83","source_refs":["codist/2026-11-01-drawing-lifecycle#01"],"statement":"图纸最后任务收口并移交，注册产物
声明模块、承接图/任务、生效 revision、capability_ref，校验器只读注册数据而非源码常量；收口任务完成才生效，同一模块写权唯一。"},{"acceptance":["AC-84"],"origin":"user","r
eq_id":"REQ-84","source_refs":["codist/2026-11-01-drawing-lifecycle#02"],"statement":"已收口图重开须 
reason、批准人、capability_ref 与范围；只加 repair/fix-only，不改已受理 traces/断言，修后重收口并计变更预算；已移交模块不得自动夺回，收回另需 operator 新移交记录。"},{"accep
tance":["AC-85"],"origin":"user","req_id":"REQ-85","source_refs":["codist/2026-11-01-drawing-lifecycle#03"],"statement"
:"命令证据可声明 expect_code，声明时退出码与 stderr 首行码都匹配才过；未声明仅判退出码但收据明确未声明码，内置拒绝入口首行输出 code: detail，不能把 stdout 码当作 stderr 证据。"},{"a
cceptance":["AC-86"],"origin":"user","req_id":"REQ-86","source_refs":["codist/2026-11-04-multihop#01","codist/2026-11-0
4-multihop#02","codist/2026-11-04-multihop#03"],"statement":"新契约 resolution_by 为有序外部属主数组，按 wiring 声明顺序 BFS 首触达、去重保序并移除 
created_by，逐项完全相等；每跳真实且拥有符号，最多八跳，成环/超限/未知/乱序拒绝，旧契约只读兼容不改语义。"},{"acceptance":["AC-87"],"origin":"user","req_id":"REQ-87"
,"source_refs":["codist/2026-11-07-coldstart-gaps#09"],"statement":"init 项目为空目录生成 
prd、arch、drawings、docs、reviews、dispatch、ledger、reqdiscuss/项目 与 OWNERS 骨架；重复不改已有文件，不写账本、不生成需求或设计内容。"},{"acceptance":["AC
-88"],"origin":"user","req_id":"REQ-88","source_refs":["codist/2026-11-07-coldstart-gaps#10"],"statement":"统一 codist 
子命令与对应 python -m codist 模块语义及退出码一致，help 可发现阶段命令；可编辑安装后在项目目录无需 PYTHONPATH，入口不得另造一套判据。"},{"acceptance":["AC-89","AC-126"]
,"origin":"user","req_id":"REQ-89","source_refs":["codist/2026-11-07-coldstart-gaps#11","codist/2026-11-08-audit-gaps#0
5","codist/DRAWING.draft#26"],"statement":"prd confirm 只重算 REQ/AC 摘要并写 confirmation，不改确认内容，同内容幂等；内容变后用 resign 产生新签名并先保存
旧摘要与时点历史，失败原文件不变，不要求人工编辑机器块或手算摘要。"},{"acceptance":["AC-90"],"origin":"user","req_id":"REQ-90","source_refs":["codist/20
26-10-21-repair#05","codist/2026-10-21-supervisor#06","codist/2026-11-08-audit-gaps#03","codist/DRAWING.draft#04","codi
st/DRAWING.draft#06","codist/DRAWING.draft#26","codist/DRAWING.draft#33"],"statement":"签名身份绑定实际签署者，默认 agent；operator 
必须操作员本人或显式 authorized-by 来源，confirmed_by 与执行 validator 分开且与签名一致；越权代签拒绝留痕，不冒称人工批准。"},{"acceptance":["AC-91"],"origin":"u
ser","req_id":"REQ-91","source_refs":["codist/2026-11-08-audit-gaps#01","codist/2026-11-08-audit-gaps#02"],"statement":
"评审记录除制品 kind/id/rev/hash 外必须有结论、评审者身份及独立声明、带时区时点和范围摘要；只有 pass 可放行，pass-with-notes/fail 仅登记债务，四类制品共用同一判据，机器不代判独立性真伪。"},
{"acceptance":["AC-92"],"origin":"user","req_id":"REQ-92","source_refs":["codist/2026-11-08-audit-gaps#04"],"statement"
:"占位 waiver 与授权 grant 各有可核事件，携对象、版本、理由、到期与授权来源；仅凭账本能区分真实评审和占位放行，不以磁盘文件冒充审计事实，事件由工具写。"},{"acceptance":["AC-93"],"origin"
:"user","req_id":"REQ-93","source_refs":["codist/2026-11-08-audit-gaps#07"],"statement":"入口 CLI 的 -m 模块必须由本图 modules 
声明且被任务 created/authority 覆盖，新增文件也经过属主判定；入口不能只靠自身 invoke 证明可解析，脚本/测试/夹具交付须有真实创建任务。"},{"acceptance":["AC-94"],"origin":"u
ser","req_id":"REQ-94","source_refs":["codist/2026-11-08-ac-contract#04","codist/2026-11-08-audit-gaps#08","codist/DRAW
ING.draft#02"],"statement":"里程碑确认、图纸注册、派工与收口只消费自身引用的已注册上游版本并核 hash，未注册工作稿不得当事实；PRD 新版注册自身核锚点单调基线，不要求它预先是同版注册；历史 pin 按自身
版本验证。"},{"acceptance":["AC-95"],"origin":"user","req_id":"REQ-95","source_refs":["codist/2026-11-08-ac-contract#01","co
dist/2026-11-08-ac-contract#02"],"statement":"AC 支持 cases：可选可移植 setup 数组，cases 非空且每条唯一 c1/c2 形式 id、cmd、整数 
expect_exit；criterion 逐字点名每 case，命令与 setup 同过解析/移植门；可执行正反判据不得藏在单向命令或 manual 中。"},{"acceptance":["AC-96"],"origin":"user
","req_id":"REQ-96","source_refs":["codist/2026-11-08-ac-contract#03"],"statement":"出图与收口先执行 setup 再按声明序逐 case 
跑并比期望，收据逐条记 id、实际/期望退出与结论；少执行、缺结果或一条不符即整 AC 不过，不多数表决，同成品重跑结论与非时钟字节稳定。"},{"acceptance":["AC-97"],"origin":"user","req_id
":"REQ-97","source_refs":["codist/2026-11-08-ac-contract#06","codist/DRAWING.draft#09","codist/DRAWING.draft#24","codis
t/REQUIREMENTS.draft#10","codist/REQUIREMENTS.draft#11","codist/REVIEW.draft#18"],"statement":"cases 执行面离线且只用标准库 
unittest，runner 白名单不因表达力扩展而放开 pytest 或第三方；更多判据通过增加 case 表达，命令 argv 化 shell=False，禁止管道、重定向和变量展开。"},{"acceptance":["AC-98
"],"origin":"user","req_id":"REQ-98","source_refs":["codist/2026-11-07-coldstart-gaps#01","codist/2026-11-07-coldstart-
gaps#07"],"statement":"冷启动验收从同一讨论输入与单一流程指引、无设计口授的空目录走到第一图纸，记录门禁调用/非零与人工调整，目标较历史 26 次打回显著降低；实验项目评审发现不混入工具基线，不以放宽门禁降低打回数。
"},{"acceptance":["AC-99"],"origin":"user","req_id":"REQ-99","source_refs":["codist/REQUIREMENTS.draft#10","codist/REQU
IREMENTS.draft#11"],"statement":"portability check 扫仓库路径、盘符、家目录、主机身份与 token 前缀，机器私有路径与凭据不得入库；工具与项目分离分发，跨机只传仓库事实不传缓存状态，内
容指纹保持机器无关。"},{"acceptance":["AC-100"],"origin":"user","req_id":"REQ-100","source_refs":["codist/2026-10-22-review-round
2#04","codist/2026-11-07-coldstart-gaps#10","codist/REQUIREMENTS.draft#11","codist/REQUIREMENTS.draft#15"],"statement":
"部署使用可编辑安装，工具 clone 与项目 clone 分离；施工项目不 vendor 工具、不要求反复设置 PYTHONPATH，package_installed 可由模块可发现性机器判，不再要求旧零安装双平台启动器。"},{"a
cceptance":["AC-101"],"origin":"user","req_id":"REQ-101","source_refs":["codist/2026-11-02-architecture#08","codist/REQ
UIREMENTS.draft#11"],"statement":"账本写锁交给 OS，POSIX flock/Windows locking，崩溃自动释放；不写 pid 文件、不做 stale 抢锁、不支持网络盘；锁忙属可重试，不能借用
篡改错误码或在锁内运行子进程。"},{"acceptance":["AC-102"],"origin":"user","req_id":"REQ-102","source_refs":["codist/2026-10-22-drawing
-refine#07","codist/2026-10-22-review-round2#06","codist/DRAWING.draft#24"],"statement":"intent 仅 red/green，red 的 
expect_exit 非零且 expect 点明失败原因，收据证明失败与原因匹配；green 证明成功，两者都可列完成证据但不得互相冒充，单纯退出码不能证明业务断言。"},{"acceptance":["AC-103"],"origin
":"user","req_id":"REQ-103","source_refs":["codist/2026-10-21-decisions#02","codist/2026-10-21-decisions#04","codist/20
26-10-21-decisions#06","codist/2026-10-21-traceability#04","codist/2026-10-21-traceability#05"],"statement":"PRD 显式含 
undecided 数组，项有 id/item/owner/blocks，与来源未决集合相等；未决可注册但依赖图纸须声明 assumes，不得把历史已裁决事项降级为未决，也不得隐藏仍待人定的产品提案。"},{"acceptance":["
AC-104"],"origin":"user","req_id":"REQ-104","source_refs":["codist/2026-10-22-requirement-consistency#04","codist/2026-
11-05-architecture-milestones#13","codist/2026-11-07-coldstart-gaps#03","codist/DRAWING.draft#12","codist/DRAWING.draft
#13","codist/DRAWING.draft#14","codist/DRAWING.draft#15","codist/DRAWING.draft#16","codist/DRAWING.draft#17","codist/DR
AWING.draft#18","codist/REQUIREMENTS.draft#10"],"statement":"机器门错误含闭集 code、JSON Pointer、具体 message、可直接执行或粘贴的 fix 与来源；结构
错误短路，其余一次报全，失败不发布注册产物；码表每码有正反触发收据，流程前置错误单列可识别分类。"},{"acceptance":["AC-105"],"origin":"user","req_id":"REQ-105","source_
refs":["codist/2026-10-21-repair#05","codist/DRAWING.draft#03","codist/DRAWING.draft#04","codist/DRAWING.draft#19","cod
ist/DRAWING.draft#27","codist/REQUIREMENTS.draft#15"],"statement":"校验器独占写版本化 JSON 与 registry，失败不产物；同版本内容不可改，新 revision 
连续递增，旧版保留；固定键序、任务及接线按 id 排序、LF 无 BOM，重复注册幂等，不把正文注释变化当内容升版。"}],"revision":1,"schema":"codist/prd@2","sources":[{"kind":"
conversation","ref":"reqdiscuss/codist/2026-10-21-decisions.md","sha256":"7fadf8d913ee7dc59dcaf377233e737387381d076fdba
6e53fbf8871b2baf9b5"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-21-delivery.md","sha256":"cde29002c35473c
7c34c540a726ca7229f2979d845282ee24c482bfd623c487f"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-21-mileston
es.md","sha256":"d0200bc587862b9e33db8e363548067c9adb8bf7875df3595ea31f9da27ce3ef"},{"kind":"conversation","ref":"reqdi
scuss/codist/2026-10-21-progress-report.md","sha256":"41d6b2daa1c078860fa96fe1a61c0041e6b93a236bea488b270c81b6ee29a334"
},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-21-repair.md","sha256":"8672a812fa9d8d0459db5475f80d31412705b
324b0f9744d23ad836dd7ea8755"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-21-rule-injection.md","sha256":"5
4d57aac5a257affaa4e57dec09fd12b10a181f913ed9244bbf591937fb010a3"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-
10-21-rulings.md","sha256":"31b135dc813a7bc588e980aac77244791e6038e0fead739650ac7843291419d6"},{"kind":"conversation","
ref":"reqdiscuss/codist/2026-10-21-scope-drift.md","sha256":"c22eae42fba8c79bf634c6c8624fa2da59fe8863e00930a5aba135eb04
ddd1b8"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-21-skip.md","sha256":"97b642f2244b813b4ccac054ed539297
6d3fba3658b0478df6a76f0d9d52e18f"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-21-supervisor.md","sha256":"
020921fddfbc6a6cd930b9968c8ebc763a634778266fcdd761104bc21dd65e4b"},{"kind":"conversation","ref":"reqdiscuss/codist/2026
-10-21-traceability.md","sha256":"96ef756224fac894b2f14af4f90aa1c4319cb16af7fc5689f292b9cb8cfd1f00"},{"kind":"conversat
ion","ref":"reqdiscuss/codist/2026-10-22-drawing-refine.md","sha256":"7fad398960944225d2f5501411071f741306c8d4ccd624aa4
e9af598a5033eed"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-22-requirement-consistency.md","sha256":"3d8b
1f31151a26688bf51ea156b7ffe4bb84598414894ad0ac2eaf9c7d371ea1"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-
22-review-round2.md","sha256":"6aa4c03aebc19c80a06159888534ef0490613c24ee135ddc8dc84361ff39dee8"},{"kind":"conversation
","ref":"reqdiscuss/codist/2026-10-23-closure.md","sha256":"3519510d3175bc079016562fd74831768987a603b207cf88bd184a4d744
1bcd4"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-10-23-rev7.md","sha256":"d1d3f2e5a34f7ba2e455a117f76cca2aa
73c7c492722c250ba78911dd1bd0268"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-11-01-drawing-lifecycle.md","sha
256":"d3f4a20ac58d369ba8588cf69a492a5964d96685db96aa56e5cba81913661669"},{"kind":"conversation","ref":"reqdiscuss/codis
t/2026-11-01-glossary.md","sha256":"a86be88fe5594b590197ed1c723c84a700a46a2482e6ce42640056575a21c155"},{"kind":"convers
ation","ref":"reqdiscuss/codist/2026-11-01-m2-executability.md","sha256":"cbeb4fd12c4f8046ebc6d8a840d625c60fe4583328b33
bf77472eb2946392da3"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-11-02-architecture.md","sha256":"d52ade370d3
5cf35d91f10baca000294c4c126e0dc1b06fa9541adbbf18f4823"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-11-02-prd-
validation.md","sha256":"d71e311f28846ccc72a83fac0f8978c79a9589f186730e1c58a19908c2eb7cd8"},{"kind":"conversation","ref
":"reqdiscuss/codist/2026-11-04-multihop.md","sha256":"af630a4111398148458cc848df99c24ce8f61c86f17931f6c4ac0999cddf07be
"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-11-05-architecture-milestones.md","sha256":"a2ef2087445993227da
c6cf540feb0524dcaae155c96667118e726226639e6f9"},{"kind":"conversation","ref":"reqdiscuss/codist/2026-11-07-coldstart-ga
ps.md","sha256":"4afc048c881f6c6eb26ee6899dfffedc92323262db9735def5920f88c2f40def"},{"kind":"conversation","ref":"reqdi
scuss/codist/2026-11-08-ac-contract.md","sha256":"fa5d0512599175334a861fb64e0ee4ed7c9b8e8096ac4ac7fc9f41904e02f030"},{"
kind":"conversation","ref":"reqdiscuss/codist/2026-11-08-audit-gaps.md","sha256":"3c53d5034d02b8e05ecb0cffe7129a16722d0
dc037b326bf85930d17c25c3e31"},{"kind":"conversation","ref":"reqdiscuss/codist/DRAWING.draft.md","sha256":"8c91ab57b1816
3b9b3ba39b7a9d307c0c80057fc28010da6983df7dbf9033b62"},{"kind":"conversation","ref":"reqdiscuss/codist/FLOW.draft.md","s
ha256":"abcc0d48d40303e8745e3440a9fa1685462016129bb274507cbbadc0072684d8"},{"kind":"conversation","ref":"reqdiscuss/cod
ist/REQUIREMENTS.draft.md","sha256":"5a708969eb8ee8e957af61c498f06442402b6e01ec8393db6016b5206c371523"},{"kind":"conver
sation","ref":"reqdiscuss/codist/REVIEW.draft.md","sha256":"424cbe3ed1ff732fa58e5c9d1c840598122cbdcdd03e93814486770ffbe
c7eba"}],"title":"codist：从需求讨论到可核施工的交付合同","undecided":[]},"prd_hash":"3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a9483
62b0deba75758c1","prd_id":"PRD-0001","revision":1,"schema":"codist/prd-artifact@1"}
dispatch/RUN11/codex-r1.md:3:`verdict: fail`　｜　`P0: 0`　`P1: 3`　`P2: 3`　`P3: 3`
dispatch/RUN11/codex-r1.md:24:| **P1** | `drawings/DRW-0001.md:560`、`drawings/DRW-0001.md:665` | **负例与命令不相符。** W-17 
预期锁忙 `E_LEDGER_BUSY` 退出 **4**，冻结 CLI 的 `LedgerBusy` 分支明确退出 **2**（`tool/src/codist/ledger.py:98`）；名为 `locked_ledger` 
的目录也不能代替实际持有 OS 锁的另一写者。W-24 声称拒绝 `UPDATE`／多语句，但命令只传 `view --tier 1 --root …`，该入口只接收 tier 和 
root（`tool/src/codist/ledger.py:76`），没有提交所称查询。这不是测试未跑导致的未知，而是按所写步骤不能证明所述行为。 | W-17 明确退出码合同，并由隔离夹具真实持锁；W-24 
经实际查询接口提交非法语句，断言拒绝及无副作用。把报告里的“真实返回”改为证据实际支持的表述。 |
dispatch/RUN11/codex-r1.md:25:| **P1** | `drawings/DRW-0001.md:2710` | 负例命令引用 **19 个**不同的 `--root` 目录，任务只声明创建 
`tests/fixtures/m1_ledger`。其余 **18 个**没有明确的准备者或生成步骤。故意缺失的场景可以不建目录，但坏封套、超限 
payload、损坏链等需要构造内容；仅换目录名可能先命中“账本不存在”，根本到不了目标分支。 | 给负例指定准备任务或统一夹具生成器，区分“故意不存在”和“存在但损坏”，并说明重置、持锁与清理条件。 |
dispatch/RUN11/codex-r1.md:26:| **P1** | `drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160` | **T08 
的红灯没有可执行的改绿路径。** T07 已拥有并交付 `ledger#cmd_view`；T08 却要求先观察该实现尚不能拒绝 UPDATE／多语句，再直接运行应绿的 AC-08。T08 只声明创建测试文件，且明禁修改 T07 的 
CLI 核心。若 T07 已实现该行为，指定 red 不应红；若未实现，T08 无权修复。 | 将 red、查询实现和首次 green 放在同一有实现权限的任务，后续集成只复验；保留 AC-08 单一归属及两个原始 case。 |
dispatch/RUN11/receipt.md:27:- `E:\codist_run11\docs\progress.md`（更新：记录阶段 4 进展、pin 来源、冷启动边界、`E_ARCH_STALE` 处置及 
`codex-r1` 遗留 P1 阻塞）
dispatch/RUN11/receipt.md:38:## 3. 独立自评审证据与未闭环 P1 说明
dispatch/RUN11/receipt.md:41:- **r1 评审输出**：`F:\codist\dispatch\RUN11\codex-r1.md`（退出码 `0`；结论 `verdict: fail`，`P0=0 / 
P1=3 / P2=3 / P3=3`）
dispatch/RUN11/receipt.md:42:  - 3 条图纸 P1 均已确认属实：① W-17 退出码 4 与冻结 `ledger.py:98`（退 2）不符且目录名不能代替真实 OS 持锁、W-24 `view 
--tier 1` 未提交 SQL 查询；② 18 个负例 `--root` 夹具目录无准备者声明；③ T08 红灯指向 T07 拥有的 `ledger#cmd_view` 且禁止改 T07 核心，无合法改绿路径。
dispatch/RUN11/receipt.md:44:  - **为什么未原地修改 `DRW-0001.md` 修复 3 条 P1**：`DRW-0001 rev1` 已先于自评审由 `full` 登记进 
`ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`；原地修改 `rev1` 违反不可变规则（`E_REVISION_REWRITTEN`），而本轮代签授权明文限定仅 
`DRW-0001 rev1 confirmation`、禁止代签 `rev2` 或其它制品。故 3 条图纸 P1 必须保持 open，留待操作员授权升 `rev2` 修复并复审。
21:      "note": "M7B 操作口径：codist.impact_cone record/check 判定顺序、kind:align 与 retires[] 四谓词、老图 legacy_schema 与 planned 
落盘边界、三张 ARCH 例外表双锚 M<N>[A-Z]?@YYYY-MM-DD"
25:    "run_id": "RUN10B",
26:    "wall_hits": 3,
30:    "record": {
31:      "path": "dispatch/RUN10B/run.json",
46:      "reason": "操作员明确不在 M7B 新跑冷启动；复用 RUN10B，不伪造新 run"
3219:    "total": 459



**Locating Python executable**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "Get-ChildItem F:/tmp -File -Name | 
Select-String -Pattern 'closure|m8-|r04|run11' | Select-Object -First 80; Get-ChildItem E:/ -Name | Select-String 
-Pattern 'm8|closure|run11|python|conda|tmp'; rg -n 'python' E:/codist_run11/tool/bin/codist.cmd; rg -n -i -o 
'.{0,90}python.exe' dispatch/M8/fullsuite-final3.log | Select-Object -First 4; rg -n 'dry-run|干跑' 
src/codist/drawing_relations.py | Select-Object -Last 15; rg -n 'def require_increment' -A91 src/codist/teaching.py; 
rg -n 'M9-DRYRUN-SELFWRITE|M9-ARCH-STALE-ADR' docs -g '"'!WORKER.md'"' -g '"'!M8.json'"' | Select-Object -First 8; 
Get-ChildItem dispatch/M8/REPAIR-02/R03 -Force -Name; Get-ChildItem dispatch/M8/REPAIR-02/R03B -Force -Name; rg -n 
--max-count 2 '"'^'"' dispatch/M8/REPAIR-02/R03/review-r1.md dispatch/M8/REPAIR-02/R03C/review-r1.md" in F:\codist
 succeeded in 227ms:

codist_run11
_tmp_6240_aa1acfb7d46a6c3f1c0377a61c68a2a1
3:rem codist <subcommand> ...  ->  python -m codist <subcommand> ...
10:set "PYEXE=C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"
460:AssertionError: 1 != 0 : b"C:\\Users\\cui\\AppData\\Local\\Programs\\Python\\Python312\\python.exe
472:rtionError: 1 != 2 : (b'', b"C:\\Users\\cui\\AppData\\Local\\Programs\\Python\\Python312\\python.exe
483:rtionError: 1 != 2 : (b'', b"C:\\Users\\cui\\AppData\\Local\\Programs\\Python\\Python312\\python.exe
509:AssertionError: 1 != 0 : b"C:\\Users\\cui\\AppData\\Local\\Programs\\Python\\Python312\\python.exe
1:"""Drawing-level relations, dry-run gate, and baseline task constraints (T07).
14:- a new revision's first registration needs ``dispatch/<drawing>/dry-run.md`` with
291:            f"没有干跑记录 {path}；首次注册必须先干跑并逐条处置缺口",
304:                "干跑记录不是这一稿（没有本块 drawing_hash �?8 位）",
312:            "干跑结论说有缺口，但没有可解析的缺口清单",
318:            "干跑缺口编号重复，无法判定逐条处置",
324:            f"干跑缺口 {gap} 没有有效处置",
330:    """Append relation, dry-run and baseline findings; read-only and cwd-free."""
282:def require_increment(milestone: str, materials: Any, *, root: str | Path = ".", now: str | None = None) -> 
list[dict[str, str]]:
283-    """校验教学增量。直接调用时，文档默认相对于当前仓库根。"""
284-    number = _milestone_number(milestone)
285-    if number is None or number < 7:
286-        return []
287-    checks = _Checks()
288-    problem, field, problems = checks.problem, checks.field, checks.problems
289-    def documents(rows: list, prefix: str, *, increment: bool) -> None:
290-        base = Path(root).resolve()
291-        for index, row in enumerate(rows):
292-            path = f"{prefix}/{index}"
293-            if not isinstance(row, dict):
294-                problem(OUT_OF_RANGE, path, "文档条目必须是对象")
295-                continue
296-            doc = field(row, "doc", path, str)
297-            count = None
298-            if doc is not None:
299-                try:
300-                    count = _document_lines(base, doc)
301-                except (OSError, RuntimeError, ValueError):
302-                    problem(OUT_OF_RANGE, f"{path}/doc", "必须指向仓库根内可读的 UTF-8 文档")
303-            range_fields = ("lines", "changed_lines") if increment else ("lines",)
304-            for key in range_fields:
305-                value = field(row, key, path, str)
306-                if value is not None and count is not None and not _in_document(value, count):
307-                    problem(OUT_OF_RANGE, f"{path}/{key}", f"必须是文档内的行范围（共 {count} 行）")
308-            if increment:
309-                field(row, "note", path, str)
310-
311-    if not isinstance(materials, dict):
312-        problem(MATERIALS_MISSING, "/", "缺少教学材料对象")
313-        return problems
314-    for key, expected in (("schema", SCHEMA), ("milestone", milestone)):
315-        value = field(materials, key, "", str)
316-        if value is not None and value != expected:
317-            problem(OUT_OF_RANGE, f"/{key}", f"必须为 {expected}")
318-    zero_hits = field(materials, "zero_hits", "", bool)
319-    increments = field(materials, "increments", "", list)
320-    if increments is not None:
321-        if not increments and zero_hits is not True:
322-            problem(MISSING, "/increments", "缺少教学增量")
323-        documents(increments, "/increments", increment=True)
324-    if zero_hits is True or "reviewed_lines" in materials:
325-        reviewed = field(materials, "reviewed_lines", "", list)
326-        if reviewed == [] and zero_hits is True:
327-            problem(MISSING, "/reviewed_lines", "零踩坑必须列出复查过的文档行")
328-        if reviewed:
329-            documents(reviewed, "/reviewed_lines", increment=False)
330-    rerun = field(materials, "rerun", "", dict)
331-    if rerun is not None:
332-        run_id = field(rerun, "run_id", "/rerun", str)
333-        wall_hits = field(rerun, "wall_hits", "/rerun", int)
334-        record = field(rerun, "record", "/rerun", dict)
335-        if record is not None:
336-            _check_run_record(checks, record, Path(root).resolve(), now, run_id, wall_hits)
337-        baseline = field(rerun, "baseline", "/rerun", bool)
338-        if baseline is not None and baseline != (milestone == FIRST_MILESTONE):
339-            problem(OUT_OF_RANGE, "/rerun/baseline", "M7 必须建立基线，后续里程碑必须与上轮对比")
340-        comparison_required = baseline is False or milestone != FIRST_MILESTONE
341-        if comparison_required or "previous_run" in rerun:
342-            previous_run = field(rerun, "previous_run", "/rerun", str)
343-            if baseline is False and previous_run is not None and previous_run == run_id:
344-                problem(OUT_OF_RANGE, "/rerun/previous_run", "必须指向不同的运行")
345-        if comparison_required or "previous_hits" in rerun:
346-            field(rerun, "previous_hits", "/rerun", int)
347-    debt = field(materials, "debt", "", list)
348-    for index, row in enumerate(debt or []):
349-        path = f"/debt/{index}"
350-        if not isinstance(row, dict):
351-            problem(OUT_OF_RANGE, path, "教学债条目必须是对象")
352-            continue
353-        field(row, "id", path, str)
354-        field(row, "owner", path, str, missing_code=DEBT_SHAPE)
355-        due = field(row, "due", path, str, missing_code=DEBT_SHAPE)
356-        if due is not None and not review_debt.valid_due(due):
357-            problem(OUT_OF_RANGE, f"{path}/due", "必须是有效的到期日期")
358-        status = field(row, "status", path, str, missing_code=DEBT_SHAPE)
359-        if status is not None and status not in review_debt.DEBT_STATUSES:
360-            problem(OUT_OF_RANGE, f"{path}/status", f"未知教学债状态 {status}")
361-        elif status is not None and status not in review_debt.CLEARED_STATUSES:
362-            problem(OUT_OF_RANGE, f"{path}/status", f"教学债未清零（{status}）")
363-        elif status == "waived":
364-            waiver = row.get("waiver")
365-            authorization = waiver.get("authorization") if isinstance(waiver, dict) else None
366-            if not isinstance(authorization, str) or review_debt.WAIVER_AUTHORIZATION.fullmatch(authorization) is 
None:
367-                problem(DEBT_SHAPE, f"{path}/waiver", "豁免必须带有效的操作员授权")
368-            elif not review_debt.waiver_active(row, now=now):
369-                problem(DEBT_SHAPE, f"{path}/waiver", "豁免到期时点必须带时区且晚于收口时点")
370-    return problems
371-
372-def load_materials(root: str | Path, milestone: str) -> dict[str, Any]:
373-    """读督导提供的教学材料。"""
evidence.log
order.json
prompt.md
report.md
report.md.done.json
report.md.log
review-r1.md
evidence.log
order.json
prompt.md
report.md.log
review-r1.md
review-r2.md
dispatch/M8/REPAIR-02/R03C/review-r1.md:1:**总评：`pass`。P0=0 / P1=0 / P2=0 / P3=0。** 两条 `BLOCK_*` 的改判已记录为督导裁定并落实；两条 
`CORRUPT_ENV` 的恢复路径已补齐。本次仅作只读检查，未修改文件，未运行测试或门禁。
dispatch/M8/REPAIR-02/R03C/review-r1.md:2:
dispatch/M8/REPAIR-02/R03/review-r1.md:1:**结论：fail。** 夹具的增量、排序和集合覆盖均通过，但 33 条新增码中有 4 条存在不能靠修改当前候选输入解除的实际触发路径。`454 True 
[] []` 证明没有漏码或多码，不证明每个码都分对了类。
dispatch/M8/REPAIR-02/R03/review-r1.md:2:



**Testing direct closure check**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "& 
'C:/Users/cui/AppData/Local/Programs/Python/Python312/python.exe' -B -X utf8 -c \"from codist.teaching import 
closure_gaps;print(closure_gaps('.', 'M8', now='2026-11-24T08:57:13.760Z'))\"; rg -n -A4 '"'^def .*hash|''^def 
canonical_bytes'"' src/codist/canonical.py; rg -n '\"cases\"|\"ac_refs\"' E:/codist_run11/drawings/DRW-0001.md -m 5; 
Get-ChildItem dispatch/M8/tools -Name | Select-String -Pattern 'run11|closure|repair_02|close_m8'; rg -n 
'M9-DRYRUN-SELFWRITE|M9-ARCH-STALE-ADR' -g '"'!R04-review-r2.md'"' -l | Select-Object -First 25; git 
--no-optional-locks status --short -- dispatch/RUN11 docs/closure/M8.json ledger/current.jsonl docs/teaching/M8.json 
dispatch/M8/REPAIR-02/R04-review-r1.md; rg -n '\"(schema|milestone|status|ledger_seq|evidence_digest)\"' 
docs/closure/M8.json | Select-Object -Last 5" in F:\codist
 succeeded in 464ms:
[]
24:def canonical_bytes(value: Any) -> bytes:
25-    """把 JSON 值转成唯一确定的 UTF-8 表示。"""
26-    text = json.dumps(
27-        value,
28-        ensure_ascii=False,
--
41:def content_hash(value: Any) -> str:
42-    """对任意 JSON 值取内容哈希。"""
43-    return sha256_hex(canonical_bytes(value))
44-
45-
--
51:def prd_hash(machine: dict[str, Any]) -> str:
52-    """机器块的内容哈希；签名（``confirmation``）不参与。"""
53-    body = {key: value for key, value in machine.items() if key != "confirmation"}
54-    return content_hash(body)
63:    "ac_refs": [
842:        "ac_refs": [
1225:        "ac_refs": [
1479:        "ac_refs": [
1702:        "ac_refs": [

build_run11.py
make_run11_json.py
measure_run11.py
warning: unable to access 'C:\Users\cui/.config/git/ignore': Permission denied
warning: unable to access 'C:\Users\cui/.config/git/ignore': Permission denied
 M docs/teaching/M8.json
 M ledger/current.jsonl
?? dispatch/RUN11/
?? docs/closure/M8.json
1530:  "evidence_digest": "6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7",
1531:  "ledger_seq": 411,
1532:  "milestone": "M8",
1535:  "schema": "codist/closure@1",
1536:  "status": "closed"



**Reading generators**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n '"'^'"' 
dispatch/M8/tools/make_run11_json.py dispatch/M8/tools/measure_run11.py | Select-Object -First 136; rg -n 
'last_hash|last_seq' ledger/HEAD.json; rg -n -A20 '"'^def .*assess|''^def _collect|''^def .*evalu|def _assess'"' 
src/codist/closure.py | Select-Object -Last 62; rg -n 'review|R04' .gitignore; rg -n 
'\"schema\"|\"gate_nonzero\"|\"plugin_tree_sha256\"|\"tool_src_tree_sha256\"' dispatch/RUN10B/run.json; rg -n 
'E_ARCH_STALE|ADR' src/codist/drawing_schema.py | Select-Object -First 14; rg -n 'M9-DRYRUN|M9-ARCH-STALE' --hidden 
--no-ignore docs dispatch/M8/OPS-LOG.md -l" in F:\codist
 succeeded in 258ms:
dispatch/M8/tools/measure_run11.py:1:"""RUN11 事实采集：只读沙箱，打印 run.json 需要的可复算字段�?dispatch/M8/tools/measure_run11.py:2:
dispatch/M8/tools/measure_run11.py:3:用法：py -X utf8 dispatch/M8/tools/measure_run11.py [--root E:\\codist_run11]
dispatch/M8/tools/measure_run11.py:4:
dispatch/M8/tools/measure_run11.py:5:�?RUN10B �?measure.py 的差异：
dispatch/M8/tools/measure_run11.py:6:- 工具树是 `tool/src`（M8 仍是这个布局），plugin 树是 
`plugins/codist`�?dispatch/M8/tools/measure_run11.py:7:- gates.log 前缀�?`RUN11 
|`�?dispatch/M8/tools/measure_run11.py:8:- 额外读取沙箱 `run/first-round.json`（worker 按首�?`--stage list` 
的原始输出记账）�?dispatch/M8/tools/measure_run11.py:9:"""
dispatch/M8/tools/measure_run11.py:10:
dispatch/M8/tools/measure_run11.py:11:from __future__ import annotations
dispatch/M8/tools/measure_run11.py:12:
dispatch/M8/tools/measure_run11.py:13:import argparse
dispatch/M8/tools/measure_run11.py:14:import hashlib
dispatch/M8/tools/measure_run11.py:15:import json
dispatch/M8/tools/measure_run11.py:16:import re
dispatch/M8/tools/measure_run11.py:17:import subprocess
dispatch/M8/tools/measure_run11.py:18:import sys
dispatch/M8/tools/measure_run11.py:19:from pathlib import Path
dispatch/M8/tools/measure_run11.py:20:
dispatch/M8/tools/measure_run11.py:21:PREFIX = "RUN11 |"
dispatch/M8/tools/measure_run11.py:22:
dispatch/M8/tools/measure_run11.py:23:
dispatch/M8/tools/measure_run11.py:24:def tree_hash(root: Path) -> tuple[int, str]:
dispatch/M8/tools/measure_run11.py:25:    files = sorted(
dispatch/M8/tools/measure_run11.py:26:        p for p in root.rglob("*")
dispatch/M8/tools/measure_run11.py:27:        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
dispatch/M8/tools/measure_run11.py:28:    )
dispatch/M8/tools/measure_run11.py:29:    digest = hashlib.sha256()
dispatch/M8/tools/measure_run11.py:30:    for path in files:
dispatch/M8/tools/measure_run11.py:31:        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
dispatch/M8/tools/measure_run11.py:32:        digest.update(b"\n")
dispatch/M8/tools/measure_run11.py:33:        
digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
dispatch/M8/tools/measure_run11.py:34:        digest.update(b"\n")
dispatch/M8/tools/measure_run11.py:35:    return len(files), digest.hexdigest()
dispatch/M8/tools/measure_run11.py:36:
dispatch/M8/tools/measure_run11.py:37:
dispatch/M8/tools/measure_run11.py:38:def file_sha(path: Path) -> str:
dispatch/M8/tools/measure_run11.py:39:    return hashlib.sha256(path.read_bytes()).hexdigest()
dispatch/M8/tools/measure_run11.py:40:
dispatch/M8/tools/measure_run11.py:41:
dispatch/M8/tools/measure_run11.py:42:def drawing_facts(root: Path) -> dict:
dispatch/M8/tools/measure_run11.py:43:    md = (root / "drawings" / "DRW-0001.md").read_text(encoding="utf-8")
dispatch/M8/tools/measure_run11.py:44:    match = re.search(r"```codist-drawing\n(.*?)\n```", md, re.S)
dispatch/M8/tools/measure_run11.py:45:    if not match:
dispatch/M8/tools/measure_run11.py:46:        raise SystemExit("E_INPUT: 图纸机器块不存在")
dispatch/M8/tools/measure_run11.py:47:    drawing = json.loads(match.group(1))
dispatch/M8/tools/measure_run11.py:48:    tasks = drawing["tasks"]
dispatch/M8/tools/measure_run11.py:49:    ac_refs = drawing["scope"]["ac_refs"]
dispatch/M8/tools/measure_run11.py:50:    prd_path = root / "prd" / "PRD-0001.rev1.json"
dispatch/M8/tools/measure_run11.py:51:    cases = 0
dispatch/M8/tools/measure_run11.py:52:    if prd_path.is_file():
dispatch/M8/tools/measure_run11.py:53:        machine = json.loads(prd_path.read_text(encoding="utf-8"))["machine"]
dispatch/M8/tools/measure_run11.py:54:        acceptance = {row["ac_id"]: row for row in machine["acceptance"]}
dispatch/M8/tools/measure_run11.py:55:        cases = sum(len(acceptance[ref]["verify"].get("cases", [])) for ref in 
ac_refs)
dispatch/M8/tools/measure_run11.py:56:    return {
dispatch/M8/tools/measure_run11.py:57:        "id": drawing["drawing_id"],
dispatch/M8/tools/measure_run11.py:58:        "revision": drawing["revision"],
dispatch/M8/tools/measure_run11.py:59:        "hash": None,
dispatch/M8/tools/measure_run11.py:60:        "tasks": len(tasks),
dispatch/M8/tools/measure_run11.py:61:        "steps": sum(len(task.get("steps", [])) for task in tasks),
dispatch/M8/tools/measure_run11.py:62:        "deliverables": sum(len(task.get("deliverables", [])) for task in tasks),
dispatch/M8/tools/measure_run11.py:63:        "acs": len(ac_refs),
dispatch/M8/tools/measure_run11.py:64:        "cases": cases,
dispatch/M8/tools/measure_run11.py:65:        "entrypoints": len(drawing["architecture"]["entrypoints"]),
dispatch/M8/tools/measure_run11.py:66:        "wiring": len(drawing["architecture"]["wiring"]),
dispatch/M8/tools/measure_run11.py:67:    }
dispatch/M8/tools/measure_run11.py:68:
dispatch/M8/tools/measure_run11.py:69:
dispatch/M8/tools/measure_run11.py:70:def gate_counts(root: Path, run_id: str) -> tuple[int, int, list[int | None]]:
dispatch/M8/tools/measure_run11.py:71:    gates = (root / "run" / "gates.log").read_text(encoding="utf-8-sig", 
errors="replace")
dispatch/M8/tools/measure_run11.py:72:    prefix = f"{run_id} |"
dispatch/M8/tools/measure_run11.py:73:    calls: list[int | None] = []
dispatch/M8/tools/measure_run11.py:74:    for line in gates.splitlines():
dispatch/M8/tools/measure_run11.py:75:        if not line.startswith(prefix) or "ANNOTATION" in line:
dispatch/M8/tools/measure_run11.py:76:            continue
dispatch/M8/tools/measure_run11.py:77:        match = re.search(r"\| exit=(\d+)", line)
dispatch/M8/tools/measure_run11.py:78:        calls.append(int(match.group(1)) if match else None)
dispatch/M8/tools/measure_run11.py:79:    return len(calls), sum(1 for code in calls if code not in (0, None)), calls
dispatch/M8/tools/measure_run11.py:80:
dispatch/M8/tools/measure_run11.py:81:
dispatch/M8/tools/measure_run11.py:82:def main(argv: list[str] | None = None) -> int:
dispatch/M8/tools/measure_run11.py:83:    parser = argparse.ArgumentParser()
dispatch/M8/tools/measure_run11.py:84:    parser.add_argument("--root", default=r"E:\codist_run11")
dispatch/M8/tools/measure_run11.py:85:    parser.add_argument("--repo", default=r"F:\codist")
dispatch/M8/tools/measure_run11.py:86:    parser.add_argument("--run-id", default="RUN11")
dispatch/M8/tools/measure_run11.py:87:    parser.add_argument("--dispatch", default="dispatch/RUN11")
dispatch/M8/tools/measure_run11.py:88:    args = parser.parse_args(argv)
dispatch/M8/tools/measure_run11.py:89:    root = Path(args.root)
dispatch/M8/tools/measure_run11.py:90:    repo = Path(args.repo)
dispatch/M8/tools/measure_run11.py:91:    if not root.is_dir():
dispatch/M8/tools/measure_run11.py:92:        raise SystemExit(f"E_INPUT: 沙箱不存�?{root}")
dispatch/M8/tools/measure_run11.py:93:
dispatch/M8/tools/measure_run11.py:94:    tool_files, tool_hash = tree_hash(root / "tool" / "src")
dispatch/M8/tools/measure_run11.py:95:    plugin_files, plugin_hash = tree_hash(root / "plugins" / "codist")
dispatch/M8/tools/measure_run11.py:96:    facts = drawing_facts(root)
dispatch/M8/tools/measure_run11.py:97:    registry_path = root / "drawings" / "REGISTRY.json"
dispatch/M8/tools/measure_run11.py:98:    registry = json.loads(registry_path.read_text(encoding="utf-8")) if 
registry_path.is_file() else {}
dispatch/M8/tools/measure_run11.py:99:    entries = registry.get("entries", registry if isinstance(registry, list) 
else [])
dispatch/M8/tools/measure_run11.py:100:    registered = None
dispatch/M8/tools/measure_run11.py:101:    if isinstance(entries, list):
dispatch/M8/tools/measure_run11.py:102:        matches = [row for row in entries
dispatch/M8/tools/measure_run11.py:103:                   if isinstance(row, dict) and row.get("drawing_id") == 
facts["id"]]
dispatch/M8/tools/measure_run11.py:104:        if matches:
dispatch/M8/tools/measure_run11.py:105:            registered = max(matches, key=lambda row: int(row.get("revision") 
or 0))
dispatch/M8/tools/measure_run11.py:106:    if registered is not None:
dispatch/M8/tools/measure_run11.py:107:        facts["hash"] = registered.get("hash") or registered.get("drawing_hash")
dispatch/M8/tools/measure_run11.py:108:
dispatch/M8/tools/measure_run11.py:109:    calls, nonzero, exits = gate_counts(root, args.run_id)
dispatch/M8/tools/measure_run11.py:110:    first_round = None
dispatch/M8/tools/measure_run11.py:111:    first_path = root / "run" / "first-round.json"
dispatch/M8/tools/measure_run11.py:112:    if first_path.is_file():
dispatch/M8/tools/measure_run11.py:113:        first_round = json.loads(first_path.read_text(encoding="utf-8"))
dispatch/M8/tools/measure_run11.py:114:
dispatch/M8/tools/measure_run11.py:115:    evidence = []
dispatch/M8/tools/measure_run11.py:116:    for relative in ("run/gates.log", "worker-report.md", "receipt.md", 
"run/00-freeze-run11.txt"):
dispatch/M8/tools/measure_run11.py:117:        path = root / relative
dispatch/M8/tools/measure_run11.py:118:        if path.is_file():
dispatch/M8/tools/measure_run11.py:119:            evidence.append({"path": f"{args.dispatch}/{relative}", "sha256": 
file_sha(path)})
dispatch/M8/tools/measure_run11.py:120:
dispatch/M8/tools/measure_run11.py:121:    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
dispatch/M8/tools/measure_run11.py:122:                          capture_output=True, text=True).stdout.strip()
dispatch/M8/tools/measure_run11.py:123:    print(json.dumps({
dispatch/M8/tools/measure_run11.py:124:        "sandbox_files": {"tool_src": tool_files, "tool_src_tree_sha256": 
tool_hash,
dispatch/M8/tools/measure_run11.py:125:                          "plugin_files": plugin_files, "plugin_tree_sha256": 
plugin_hash},
dispatch/M8/tools/measure_run11.py:126:        "registry_entry": registered,
dispatch/M8/tools/measure_run11.py:127:        "drawing": facts,
dispatch/M8/tools/measure_run11.py:128:        "gate_lines": calls,
dispatch/M8/tools/measure_run11.py:129:        "gate_exits": exits,
dispatch/M8/tools/measure_run11.py:130:        "gate_calls": calls,
dispatch/M8/tools/measure_run11.py:131:        "gate_nonzero": nonzero,
dispatch/M8/tools/measure_run11.py:132:        "first_round": first_round,
dispatch/M8/tools/measure_run11.py:133:        "evidence": evidence,
dispatch/M8/tools/measure_run11.py:134:        "repo_head": head,
dispatch/M8/tools/measure_run11.py:135:    }, ensure_ascii=False, indent=2))
dispatch/M8/tools/measure_run11.py:136:    return 0
dispatch/M8/tools/measure_run11.py:137:
dispatch/M8/tools/measure_run11.py:138:
dispatch/M8/tools/measure_run11.py:139:if __name__ == "__main__":
dispatch/M8/tools/measure_run11.py:140:    sys.exit(main())
1:{"first_seq":1,"last_hash":"efa676914cb7cd0d7471342267d5ed2833652dc10a3c9e1d052f523d1aec37e8","last_seq":411,"schema"
:"codist/ledger-head@1","segment":"current.jsonl"}
1021:def _collect(
1022-    root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
1023-) -> dict[str, Any]:
1024-    plan = _load_plan(root)
1025-    prd = _load_prd(root)
1026-    blocks = _load_blocks(root)
1027-    previous = _load_projection(root, milestone)
1028-    deferred = _deferred(previous)
1029-    req_ids = _scope(plan, milestone)
1030-    ac_ids = closure_model.milestone_acs(prd, req_ids)[1]
1031-    events = _events(root)
1032-    # REQ-64 严格门：收口默认开；只对本次里程碑�?AC 判定，别的里程碑不算缺口�?1033-    # 最小夹具根没有 src/ 时不判可达性（与出图侧同口径）；有 src/ 就判�?1034-    # 
�?src/codist 反而应当报"模块解析不到"，不能拿目录不存在当豁免�?1035-    has_source = (root / "src").is_dir()
1036-    unreachable = prd_consistency.unreachable_acs(prd, root) if strict and has_source else []
1037-    unscoped = set(ac_ids)
1038-    unreachable = [item for item in unreachable if item.get("ac_id") in unscoped]
1039-    l0 = closure_model.l0_closure(
1040-        {"milestone": milestone, "requirement_milestone": plan["requirement_milestone"]},
1041-        prd, blocks, deferred)
11:.review/
2:  "schema": "codist/run-baseline@2",
11:  "tool_src_tree_sha256": "98fd75979c748983073e4c364803065a07e237be0866865313d660e187838616",
12:  "plugin_tree_sha256": "bea764d155b28215fc326a5a3f95c39b94812700f60d650793ddfdef0a3dc532",
19:  "gate_nonzero": 3,
76:ADR_ID_PATTERN = r"ADR-\d{3}"
642:        ("id", ADR_ID_PATTERN, "ADR-001", "/architecture/adr", architecture.get("adr")),
dispatch/M8/OPS-LOG.md
docs\WORKER.md
docs\teaching\M8.json

**Checking the log tail**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n '"'^'"' 
dispatch/M8/tools/make_run11_json.py; rg -n -A20 'def _collect' src/codist/closure.py | Select-Object -Last 4; rg -n 
'case_results|results\\[|def evidence_entries' src/codist/closure_model.py | Select-Object -Last 32; rg -n 
'R04|R05|M9-DRYRUN' dispatch/M8/OPS-LOG.md; rg -n '\"at\"|\"model\"' dispatch/RUN11/agent-final.md.done.json; rg -n 
'\"snapshot\"|\"drawing_hash\"' dispatch/RUN11/run/REGISTRY.json | Select-Object -First 5; rg -n 
'\"(path|schema|from|prefix)\"' dispatch/RUN11/run.json | Select-Object -First 5; rg -n 'CLAIM|CLEARED_STATUSES' 
src/codist/review_debt.py | Select-Object -First 3" in F:\codist
 succeeded in 218ms:
1:"""生成 dispatch/RUN11/run.json（M8 冷启动复跑记录）。
2:
3:事实来源：`E:\\codist_run11` 沙箱（gates.log / first-round.json / 图纸 / REGISTRY / 账本）
4:与已复制到 `dispatch/RUN11/run/` 的证据副本。不手填任何可复算字段。
5:
6:outcome 记 blocked：图纸 rev1 已注册（账本 seq5），但 worker 自评审 r1 判 fail（图纸 3 条 P1），
7:worker 按硬规矩停机；按 teaching@1 的 `_check_run_outcome`，registered 必须带 review 且 p0/p1=0，
8:而本轮 review 有 3 条 P1，所以只能记 blocked 且不写 review 块——不把 P1 抹成 0。
9:"""
10:
11:from __future__ import annotations
12:
13:import hashlib
14:import json
15:import re
16:import sys
17:from pathlib import Path
18:
19:ROOT = Path(r"F:\codist")
20:SANDBOX = Path(r"E:\codist_run11")
21:DISPATCH = ROOT / "dispatch" / "RUN11"
22:AT = "2026-11-24T16:49:38+08:00"
23:COMMIT = "796473dc820a73269fe2b550e1370f8a05ed5c1d"
24:RUN_ID = "RUN11"
25:
26:
27:def sha(path: Path) -> str:
28:    return hashlib.sha256(path.read_bytes()).hexdigest()
29:
30:
31:def main() -> int:
32:    drawing_md = (SANDBOX / "drawings" / "DRW-0001.md").read_text(encoding="utf-8")
33:    block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", drawing_md, re.S).group(1))
34:    tasks = block["tasks"]
35:    ac_refs = block["scope"]["ac_refs"]
36:    machine = json.loads((SANDBOX / "prd" / "PRD-0001.rev1.json").read_text(encoding="utf-8"))["machine"]
37:    acceptance = {row["ac_id"]: row for row in machine["acceptance"]}
38:    cases = sum(len(acceptance[ref]["verify"].get("cases", [])) for ref in ac_refs)
39:    registry = json.loads((SANDBOX / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
40:    entry = next(row for row in registry["entries"] if row["drawing_id"] == "DRW-0001")
41:    gates = (SANDBOX / "run" / "gates.log").read_text(encoding="utf-8-sig")
42:    calls = [int(m.group(1)) for m in re.finditer(r"\| exit=(\d+)", gates)]
43:    first = json.loads((SANDBOX / "run" / "first-round.json").read_text(encoding="utf-8"))
44:    rows = [json.loads(line) for line in (SANDBOX / "ledger" / 
"current.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
45:    # prefix = 本轮开跑前的账本前缀（run5 的 seq1-4），不是跑完后的末条；RUN10B 的 last_hash 取的是同一位置。
46:    events = 4
47:    last_hash = next(row["hash"] for row in rows if row["seq"] == events)
48:
49:    evidence = []
50:    for relative in (
51:        "run/gates.log", "run/first-round.json", "run/REGISTRY.json", "run/ledger-current.jsonl",
52:        "run/00-freeze-run11.txt", "run/calls/01-list.out.txt", "run/calls/02-list.out.txt",
53:        "run/calls/03-full-unsigned.out.txt", "run/calls/04-full-signed.out.txt",
54:        "worker-report.md", "receipt.md", "review-task-r1.md", "review-task-r2.md",
55:        "codex-r1.md", "codex-r2.md", "prompt.md",
56:    ):
57:        path = DISPATCH / relative
58:        if not path.is_file():
59:            raise SystemExit(f"E_EVIDENCE: 缺 {path}")
60:        evidence.append({"path": f"dispatch/RUN11/{relative}", "sha256": sha(path)})
61:
62:    record = {
63:        "schema": "codist/run-baseline@2",
64:        "run_id": RUN_ID,
65:        "at": AT,
66:        "sandbox": "codist_run11",
67:        "agent": {"model": "gemini-4-neon-high", "effort": "high"},
68:        "commit": COMMIT,
69:        "tool_src_tree_sha256": "6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c",
70:        "plugin_tree_sha256": "9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22",
71:        "prefix": {"from": "run5-04", "ledger_events": events, "last_hash": last_hash},
72:        "gate_calls": len(calls),
73:        "gate_nonzero": sum(1 for code in calls if code != 0),
74:        "first_round": first,
75:        "outcome": "blocked",
76:        "drawing": {
77:            "id": entry["drawing_id"],
78:            "revision": entry["revision"],
79:            "hash": entry["drawing_hash"],
80:            "tasks": len(tasks),
81:            "steps": sum(len(task.get("steps", [])) for task in tasks),
82:            "deliverables": sum(len(task.get("deliverables", [])) for task in tasks),
83:            "acs": len(ac_refs),
84:            "cases": cases,
85:            "entrypoints": len(block["architecture"]["entrypoints"]),
86:            "wiring": len(block["architecture"]["wiring"]),
87:        },
88:        "evidence": evidence,
89:    }
90:    target = DISPATCH / "run.json"
91:    target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
92:    print(json.dumps({"path": target.as_posix(), "sha256": sha(target),
93:                      "gate_calls": record["gate_calls"], "gate_nonzero": record["gate_nonzero"],
94:                      "first_round": first, "drawing": record["drawing"]}, ensure_ascii=False, indent=2))
95:    return 0
96:
97:
98:if __name__ == "__main__":
99:    sys.exit(main())
1038-    unreachable = [item for item in unreachable if item.get("ac_id") in unscoped]
1039-    l0 = closure_model.l0_closure(
1040-        {"milestone": milestone, "requirement_milestone": plan["requirement_milestone"]},
1041-        prd, blocks, deferred)
340:def case_results(ac: Mapping[str, Any], result: Any) -> dict[str, Any]:
702:        findings.extend(case_results(ac, results.get(ac_id))["findings"])
759:def evidence_entries(
808:            entries.extend(case_results(ac, (ac_results or {}).get(ac_id))["entries"])
718:- 同日第二次独立只读复核（`dispatch/M8/REPAIR-02/R04-review-r1.md`）：见其结论；首批 P0/P1 已按上面两条修完。
722:- `M9-DRYRUN-SELFWRITE`：沙箱从 run5 继承了 `dispatch/DRW-0001/dry-run.md`（2233 B），RUN11 worker 
在注册前又把它改写了一次（16:33:36，1808 B），干跑门照样放行——说明干跑记录既不绑派工/注册时序、也不绑督导身份，旧记录可复用、被派 worker 可自写。修法：`drawing check` 校验 dry-run 记录的 
`at` 必须早于 `dispatch.requested`，且记录必须绑定督导能力引用。
2:  "at": "2026-11-24T08:49:38+00:00",
7:  "log": "dispatch/RUN11/agent-final.md.log",
9:  "model": "gemini-4-neon-high",
12:  "prompt_file": "dispatch/RUN11/prompt.md",
14:  "report": "dispatch/RUN11/agent-final.md",
1:{"entries":[{"at":"2026-11-24T08:34:30.393Z","drawing_hash":"13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e
96d6a346","drawing_id":"DRW-0001","prd_hash":"3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1","revisi
on":1}],"schema":"codist/drawing-registry@1"}
2:  "schema": "codist/run-baseline@2",
13:  "prefix": {
14:    "from": "run5-04",
43:      "path": "dispatch/RUN11/run/gates.log",
47:      "path": "dispatch/RUN11/run/first-round.json",
185:CLEARED_STATUSES = frozenset({CLOSED_STATUS, "waived"})
1756:            if merge and existing.get("status") not in CLEARED_STATUSES | {"argued"}:
1819:        if item.get("status") in CLEARED_STATUSES:

**Finished reading §30.6**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A32 '"'^### 30.6'"' 
dispatch/M8/OPS-LOG.md; rg -n -A6 '"'^def .*hash'"' src/codist/ledger*.py 2>"'$null; rg -n '"'"'^'"' docs/WORKER.md -e 
'"'^$'"' 2>"'$null | Select-Object -Last 12; rg -n -A26 '"'"'^def _collect'"' src/codist/closure.py | Select-Object 
-Last 9; Get-ChildItem E:/codist_run5/dispatch/DRW-0001/dry-run.md,E:/codist_run11/dispatch/DRW-0001/dry-run.md | 
Select-Object FullName,Length,LastWriteTime; rg -n 'M8' dispatch/M8/REPAIR-02/R04-review-r2.md -m 1" in F:\codist
 succeeded in 257ms:
720:### 30.6 新登记的 M9 债（prose，不入 machine 表以免挡 M8 收口）
721-
722-- `M9-DRYRUN-SELFWRITE`：沙箱从 run5 继承了 `dispatch/DRW-0001/dry-run.md`（2233 B），RUN11 worker 
在注册前又把它改写了一次（16:33:36，1808 B），干跑门照样放行——说明干跑记录既不绑派工/注册时序、也不绑督导身份，旧记录可复用、被派 worker 可自写。修法：`drawing check` 校验 dry-run 记录的 
`at` 必须早于 `dispatch.requested`，且记录必须绑定督导能力引用。
723-- `M9-ARCH-STALE-ADR`：`drawing_schema` 的 `ADR-\d{3}` 与 ARCH 里 `ADR-01…05` 两位命名不一致时，`slice_digest` 报 `E_ARCH_STALE` 
假阳性，且 `fix` 误导向"ARCH 已升版"。
724-- 旧债状态不变：`M8-DRAWING-PIN-BEHIND`、`M8-T02-DECL-MISCLASS`（M9 首次升版处理）、`M8-DISPATCH-CHANNEL`（DSH 
独立会话）、`M8-AGY-ADAPTER-ARGV`（`channel_adapter` agy 配方，净 ≤0 行修）、`M8-PREFLIGHT-NO-REQ`（4 条按 AC-126 泛口径记账，下一版 PRD 补 REQ 
或退役该门）。
725-
726-### 30.7 本夜新增的提交
727-
728-`5031164` R01 → `659e509` R02 → `796473d` R03 家族 → （收口提交：RUN11 记录 + teaching + closure + 本文件）。
docs/WORKER.md:135:
docs/WORKER.md:137:
docs/WORKER.md:139:
docs/WORKER.md:141:
docs/WORKER.md:145:
docs/WORKER.md:147:
docs/WORKER.md:151:
docs/WORKER.md:153:
docs/WORKER.md:158:
docs/WORKER.md:160:
docs/WORKER.md:181:
docs/WORKER.md:183:
1039-    l0 = closure_model.l0_closure(
1040-        {"milestone": milestone, "requirement_milestone": plan["requirement_milestone"]},
1041-        prd, blocks, deferred)
1042-    inputs = _l1_inputs(root, milestone, prd, blocks, deferred, req_ids, today=today)
1043-    results = _run_evidence(inputs, root)
1044-    findings = l0 + closure_model.unreachable_ac_gaps(unreachable) + \
1045-        closure_model.l1_closure(inputs, results)
1046-    findings.extend(teaching.closure_gaps(root, milestone, now=now))
1047-    findings.extend(check_debt_tables(root, milestone, events=events, today=today))

19:# M8 收口夜独立复核（只读）
FullName                                     Length LastWriteTime      
--------                                     ------ -------------      
E:\codist_run5\dispatch\DRW-0001\dry-run.md    2233 2026/11/10 2:38:24 
E:\codist_run11\dispatch\DRW-0001\dry-run.md   1808 2026/11/24 16:33:36



**Checking Python findings**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@'
from pathlib import Path as P
import re,json,hashlib,runpy,collections,subprocess
from codist import closure_model, teaching
from codist.declarations import drawing_hash
from codist.canonical import content_hash
j=lambda p:json.loads(P(p).read_bytes()); sha=lambda bs:hashlib.sha256(bs).hexdigest(); root=P('E:/codist_run11'); 
r=j('dispatch/RUN11/run.json'); rs=P('dispatch/RUN11/run'); 
snap=runpy.run_path('dispatch/M8/tools/measure_run11.py');print('tree',*[snap['tree_hash'](root/p) for p in 
['tool/src','plugins/codist']]); block=json.loads((root/'drawings/DRW-0001.md').read_text('utf8').split('"'```codist-dr
awing'"')[1].split('"'```'"')[0]);print('drawing',snap['drawing_facts'](root),drawing_hash(block)); print('gate count',
snap['gate_counts'](root,'RUN11'),collections.Counter(re.findall(r'"'^([EW]_'"\\w+)',(rs/'calls/01-list.out.txt').read_
text('utf8'),re.M)));print('evidence mismatch',[(e['path']) for e in r['evidence'] if 
sha(P(e['path']).read_bytes())"'!=e['"'sha256']]); c=j('docs/closure/M8.json'); es=c['evidence'];d=closure_model.eviden
ce_digest(es);cd=closure_model.content_digest(es);print('closure',len(es),collections.Counter((e['kind'],e.get('execute
d'),e.get('ok')) for e in es), d,cd, 
d==c['evidence_digest'],cd==c['content_digest'],all(e['actual_exit']==e['expect_exit'] for e in es));print('teaching', 
teaching.closure_gaps(P.cwd(),'M8',now=c['at'])); inputs=teaching.load_materials(P.cwd(),'M8'); inputs.pop('rerun'); 
print('drop in memory',teaching.require_increment('M8',inputs,root=P.cwd(),now=c['at']));rows=[json.loads(line) for 
line in (rs/'ledger-current.jsonl').read_bytes().splitlines()]; print('prefix',[(p,rows[:4]==[json.loads(line) for 
line in P(p).read_bytes().splitlines()][:4]) for p in ('E:/codist_run5/ledger/current.jsonl','dispatch/RUN10B/run/ledge
r-current.jsonl')]);print('seq4+5',rows[3]['hash'],rows[4]['prev_hash'],rows[4]['type']);raw=P('dispatch/RUN11/run.json
').read_bytes(); print('oldsha',sha(raw.replace(rows[3]['hash'].encode(),rows[4]['hash'].encode())));print('newsha',sha
(raw));print('actual doc lines',[(str(p),len(P(p).read_text('utf8').splitlines())) for p in 
('docs/WORKER.md','docs/DRAWING-CODES.md','worker/code.md')]);print('fixtures',[(k,len(v)) for k,v in 
j('tests/fixtures/emitted-codes.json').items() if isinstance(v,list)]);print('caps',[(v, {k:len(items) for k,items in 
x.items() if isinstance(items,list)}) for v,x in [('old',json.loads(subprocess.check_output(['git','show','5031164:docs
/capability-baseline.json']))),('current',j('docs/capability-baseline.json'))]]); print('M8 
event',json.loads(P('ledger/current.jsonl').read_bytes().splitlines()[410])['payload']); print('review 
file',P('dispatch/M8/REPAIR-02/R04-review-r1.md').is_file()); print('test 
R03',P('dispatch/M8/REPAIR-02/R03/evidence.log').read_text('utf8',errors='replace')[-550:]); 
print('header',r['at'],j('dispatch/RUN11/agent-final.md.done.json')['at']);
'@ | & 'C:/Users/cui/AppData/Local/Programs/Python/Python312/python.exe' -B -X utf8 -" in F:\codist
 succeeded in 342ms:
tree (136, '6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c') (13, 
'9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22')
drawing {'id': 'DRW-0001', 'revision': 1, 'hash': None, 'tasks': 8, 'steps': 42, 'deliverables': 17, 'acs': 13, 
'cases': 26, 'entrypoints': 6, 'wiring': 24} 13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346
gate count (4, 2, [2, 0, 2, 0]) Counter({'W_E2E_COVERS_DECLARED': 2, 'E_ARCH_STALE': 1, 'W_ARTIFACT_UNUSED_EXEMPT': 1})
evidence mismatch []
closure 99 Counter({('command', None, None): 62, ('case', True, True): 37}) 
6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7 
b3ee72246204c31f0e2e484b975c819781a91a9bf7861f70ad9fe60cfd4a6b96 True True False
teaching []
drop in memory [{'code': 'E_FIELD_MISSING', 'path': '/rerun', 'message': '/rerun: 缺少必填字段'}]
prefix [('E:/codist_run5/ledger/current.jsonl', True), ('dispatch/RUN10B/run/ledger-current.jsonl', True)]
seq4+5 214263b9dcb295f2b5cca742065df9ae99acd6d0b3a488cd837e72438bb664a8 
214263b9dcb295f2b5cca742065df9ae99acd6d0b3a488cd837e72438bb664a8 drawing.validated
oldsha a1cbfa6d4f17fcf4cc28a109ae92364853fb264d790ad9d748430b95ae2f16be
newsha 96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a
actual doc lines [('docs/WORKER.md', 192), ('docs/DRAWING-CODES.md', 612), ('worker/code.md', 19)]
fixtures [('codes', 394)]
caps [('old', {'items': 428}), ('current', {'items': 459})]
M8 event {'evidence_digest': '6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7', 'milestone_id': 'M8'}
review file False
test R03  s t :   o k   ( c r e d e n t i a l s :   s e t ) 
 
 1 0   p l a n                     e x i t = 0     d o c s \ P R O G R E S S . m d   N>mu�~�g N�
 
 1 1 a   p o r t a b i l i t y     e x i t = 0     nt  0   Y��Q�~  7 4   Y
 
 1 1 b   l e d g e r               e x i t = 0     
 
 1 2   r e v i e w   d e b t       e x i t = 0     e��[�~�[�v e r i f i e d   1   ag0s u p e r s e d e d   1 2  
 ag0u n c o n s u m e d   0   ag
 
 E X I T _ 2 = 0 
 
 
=== CMD 3: tri-partition check ===
4 5 4   T r u e   [ ]   [ ] 
 
 E X I T _ 3 = 0 
 
 
header 2026-11-24T16:49:38+08:00 2026-11-24T08:49:38+00:00

**Reviewing mismatch evidence**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A38 '"'^def _run_evidence'"' 
src/codist/closure.py; rg -n -A90 '"'^def evidence_entries'"' src/codist/closure_model.py; rg -n -A35 '"'^def 
_collect'"' src/codist/closure.py | Select-Object -Last 15; rg -n -A9 '"'^def _report|''^def _load_projection'"' 
src/codist/closure.py | Select-Object -First 20; rg -n 'self_skipped' docs/closure/M8.json | Select-Object -First 7; 
rg -n -m 3 '"'^#|复核'"' dispatch/M8/REPAIR-02/R04-review-task.md; git log --all -4 --format=%h:%s -- 
dispatch/M8/REPAIR-02/R04-review-r1.md; rg -n -A5 '"'^### 30.7'"' dispatch/M8/OPS-LOG.md; rg -n '\"at\"|\"ac_id\"' 
docs/closure/M8.json -m 1" in F:\codist
 succeeded in 314ms:
784:def _run_evidence(inputs: Mapping[str, Any], root: Path) -> dict[str, dict[str, Any]]:
785-    results: dict[str, dict[str, Any]] = {"tasks": {}, "acs": {}}
786-    state: dict[str, Any] = {"temporary": None, "root": None}
787-    cache: dict[str, dict[str, Any]] = {}
788-    try:
789-        for task in inputs["tasks"]:
790-            for item in task["evidence"]:
791-                key = f"{task['drawing']}/{task['task']}/{item['id']}"
792-                results["tasks"][key] = _run_command(item, root, state, cache)
793-        for ac in inputs["acs"]:
794-            if ac["deferred"]:
795-                continue
796-            if ac["kind"] == "command":
797-                results["acs"][ac["ac_id"]] = _run_command(ac, root, state, cache)
798-            elif ac["kind"] == "cases":
799-                results["acs"][ac["ac_id"]] = _run_cases(ac, root, state)
800-            elif ac["kind"] == "file":
801-                results["acs"][ac["ac_id"]] = _run_file(ac, root)
802-    finally:
803-        if state.get("temporary") is not None:
804-            state["temporary"].cleanup()
805-    return results
806-
807-
808-def check_debt_tables(
809-    root: Path,
810-    milestone: str,
811-    *,
812-    events: Sequence[Mapping[str, Any]],
813-    today: date,
814-    legacy_identities: Collection[debt_due.LegacyDueIdentity] | None = None,
815-) -> list[dict[str, Any]]:
816-    """M7B/REQ-156 & REQ-157：收口判三张 ARCH 侧双锚例外表、RUN-DEBT 与严格模块完备性。"""
817-    tables = plan_inputs.load_debt_tables(root)
818-    closed = debt_due.closed_milestones(events)
819-    gaps: list[dict[str, Any]] = []
820-
821-    def add_gap(code: str, subject: str, detail: str) -> None:
822-        gaps.append({"level": "L0", "gap": True, "code": code, "subject": subject, "detail": detail})
759:def evidence_entries(
760-    inputs: Mapping[str, Any],
761-    results: Mapping[str, Any],
762-    deferred: Mapping[str, Any],
763-    findings: Sequence[Mapping[str, Any]],
764-) -> list[dict[str, Any]]:
765-    """把本轮复跑结果投影成证据清单；红转绿控制带上 ``pair_id``。"""
766-    flipped = {f.get("subject"): f for f in findings if f.get("red_control_flipped")}
767-    task_results = results.get("tasks") if isinstance(results, Mapping) else {}
768-    ac_results = results.get("acs") if isinstance(results, Mapping) else {}
769-    entries: list[dict[str, Any]] = []
770-    for task in _items(inputs.get("tasks")):
771-        for item in _items(task.get("evidence")):
772-            key = _task_key(task.get("drawing"), task.get("task"), item.get("id"))
773-            result = (task_results or {}).get(key) or {}
774-            entry = {
775-                "kind": "command", "scope": "task", "drawing": task.get("drawing"),
776-                "task": task.get("task"), "id": item.get("id"), "cmd": item.get("cmd"),
777-                "expect_exit": item.get("expect_exit"),
778-                "expect_code": item.get("expect_code"),
779-                "actual_exit": result.get("actual_exit"),
780-                "actual_code": result.get("actual_code"),
781-                "output_sha256": result.get("output_sha256"),
782-                "content_sha256": result.get("content_sha256"),
783-            }
784-            if not item.get("expect_code"):
785-                entry["code_undeclared"] = True
786-            if result.get("isolated"):
787-                entry["isolated"] = True
788-                entry["isolation_reason"] = "会改写真账本/生成物；在仓库副本上复跑"
789-            if result.get("self_skipped"):
790-                entry["self_skipped"] = True
791-            if key in flipped:
792-                entry["red_control_flipped"] = True
793-                entry["pair_id"] = flipped[key].get("pair_id")
794-                entry["expect"] = flipped[key].get("expect")
795-                entry["actual"] = flipped[key].get("actual")
796-            entries.append(entry)
797-    for ac in _items(inputs.get("acs")):
798-        ac_id = ac.get("ac_id")
799-        if ac.get("deferred"):
800-            entries.append({
801-                "kind": "deferred", "scope": "ac", "id": ac_id,
802-                "owner": ac.get("owner"), "due_milestone": ac.get("due_milestone"),
803-                "destination": ac.get("destination"),
804-            })
805-            continue
806-        if ac.get("kind") == "cases":
807-            # REQ-116：逐条 case 的编号、实际/期望退出码与结论都进收据，setup 也进。
808-            entries.extend(case_results(ac, (ac_results or {}).get(ac_id))["entries"])
809-        elif ac.get("kind") == "command":
810-            result = (ac_results or {}).get(ac_id) or {}
811-            entry = {
812-                "kind": "command", "scope": "ac", "id": ac_id, "cmd": ac.get("cmd"),
813-                "expect_exit": ac.get("expect_exit"),
814-                "expect_code": ac.get("expect_code"),
815-                "actual_exit": result.get("actual_exit"),
816-                "actual_code": result.get("actual_code"),
817-                "output_sha256": result.get("output_sha256"),
818-                "content_sha256": result.get("content_sha256"),
819-            }
820-            if not ac.get("expect_code"):
821-                entry["code_undeclared"] = True
822-            if result.get("isolated"):
823-                entry["isolated"] = True
824-                entry["isolation_reason"] = "会改写真账本/生成物；在仓库副本上复跑"
825-            if result.get("self_skipped"):
826-                entry["self_skipped"] = True
827-            entries.append(entry)
828-        elif ac.get("kind") == "file":
829-            result = (ac_results or {}).get(ac_id) or {}
830-            entries.append({
831-                "kind": "file", "scope": "ac", "id": ac_id, "path": ac.get("path"),
832-                "contains": ac.get("contains"), "actual": bool(result.get("actual")),
833-                "actual_exit": result.get("actual_exit"),
834-                "output_sha256": result.get("output_sha256"),
835-                "content_sha256": result.get("output_sha256"),
836-            })
837-        elif ac.get("kind") == "manual":
838-            verified = ac.get("manual_status") == "verified"
839-            entries.append({
840-                "kind": "manual", "scope": "ac", "id": ac_id,
841-                "status": ac.get("manual_status"), "actual": verified,
842-                "actual_exit": 0 if verified else 1,
843-            })
844-        else:
845-            entries.append({
846-                "kind": "command", "scope": "ac", "id": ac_id, "cmd": None,
847-                "expect_exit": None, "actual_exit": None, "output_sha256": None,
848-            })
849-    for entry in _items(deferred.get("deferred")):
1042-    inputs = _l1_inputs(root, milestone, prd, blocks, deferred, req_ids, today=today)
1043-    results = _run_evidence(inputs, root)
1044-    findings = l0 + closure_model.unreachable_ac_gaps(unreachable) + \
1045-        closure_model.l1_closure(inputs, results)
1046-    findings.extend(teaching.closure_gaps(root, milestone, now=now))
1047-    findings.extend(check_debt_tables(root, milestone, events=events, today=today))
1048-    findings.extend(check_align_retires(
1049-        root, milestone, prd, blocks, results["acs"], events=events, strict=strict,
1050-        deferred_acs=closure_model.deferred_index(deferred, "ac_deferred", "ac_id"), today=today,
1051-    ))
1052-    findings.sort(key=lambda item: (str(item.get("level")), 0 if item.get("gap") else 1,
1053-                                    str(item.get("subject")), str(item.get("detail"))))
1054-    self_skipped = sorted(
1055-        [key for key, value in results["tasks"].items()
1056-         if isinstance(value, Mapping) and value.get("self_skipped")]
119:def _load_projection(root: Path, milestone: str) -> dict[str, Any]:
120-    path = _projection_path(root, milestone)
121-    if not path.is_file():
122-        return {}
123-    data = _read_json(path, f"docs/closure/{milestone}.json")
124-    if not isinstance(data, dict):
125-        raise InputError("E_TYPE_MISMATCH", f"docs/closure/{milestone}.json 必须是对�?)
126-    return data
127-
128-
--
1275:def _report(data: Mapping[str, Any], command: str, as_json: bool, *,
1276-            appended: bool = False, idempotent: bool = False) -> None:
1277-    if as_json:
1278-        print(json.dumps(_public(data, command, appended=appended, idempotent=idempotent),
1279-                         ensure_ascii=False, indent=2, sort_keys=True))
1280-    else:
1281-        _print_text(data, command, appended=appended, idempotent=idempotent)
1282-
1283-
1:# M8 收口夜独立复核（只读）
3:你是独立只读复核者，审的是 `F:\codist` 里 M8 收口这批落盘事实，不是代码风格。**只读**：不改文件、不写账本、不跑测试套件、不跑会写盘的 codist 命令。
5:## 要审的对象
726:### 30.7 本夜新增的提交
727-
728-`5031164` R01 → `659e509` R02 → `796473d` R03 家族 → （收口提交：RUN11 记录 + teaching + closure + 本文件）。
3:  "at": "2026-11-24T08:57:13.760Z",

**Trying the replay**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A82 '"'^def case_results'"' 
src/codist/closure_model.py; rg -n -A21 '"'^def _run_cases'"' src/codist/closure.py; rg -n -A44 '"'^def _task|''^def 
_command'"' src/codist/closure_model.py | Select-Object -Last 83; rg -n 'red_control_flipped|pair_id' 
docs/closure/M8.json | Select-Object -First 10; rg -n -A7 '"'^def _events|''^def _verify'"' src/codist/closure.py | 
Select-Object -First 17; Get-ChildItem dispatch/M8/REPAIR-02 -File -Name; git rev-parse HEAD; rg -n -m 3 '"'^'"' 
dispatch/RUN11/worker-report.md" in F:\codist
 succeeded in 362ms:
340:def case_results(ac: Mapping[str, Any], result: Any) -> dict[str, Any]:
341-    """REQ-116：一条 ``cases`` 验收的声明 + 执行事实 → 逐条收据与缺口。
342-
343-    ``ac`` 只含声明（``ac_id`` / ``setup`` / ``cases``）；``result`` 是 io 层跑出来的
344-    事实，形如 ``{"setup": [{"cmd", "actual_exit", "output_sha256"}, ...],
345-    "cases": {"c1": {"actual_exit", "output_sha256"}, ...}}``。
346-
347-    判据是 fail-closed 的：setup 任一条非 0 → **一条 case 都不算执行**（收据里每条
348-    case 记 ``executed: false``，整体只报一条点名全部未执行 case 的缺口）；setup 全 0
349-    时逐条比对退出码，未执行（无退出码）或退出码不符都各报一条缺口并点名是哪个
350-    ``case_id``。``ac_deferred`` 的验收由调用方在进入本函数之前拦下，不会走到这里。
351-
352-    纯函数：不读盘、不跑子进程、不取墙钟；收据按声明顺序输出（同一输入逐字相同），
353-    不按结果字典的迭代顺序重排。
354-    """
355-    ac_id = _text(ac.get("ac_id"))
356-    setup = [step for step in _items(ac.get("setup")) if isinstance(step, str)]
357-    cases = [case for case in _items(ac.get("cases")) if isinstance(case, Mapping)]
358-    raw = result if isinstance(result, Mapping) else {}
359-    setup_raw = _items(raw.get("setup"))
360-    case_raw = raw.get("cases") if isinstance(raw.get("cases"), Mapping) else {}
361-
362-    entries: list[dict[str, Any]] = []
363-    findings: list[dict[str, Any]] = []
364-    failed_setup: str | None = None
365-    for index, cmd in enumerate(setup):
366-        executed = setup_raw[index] if index < len(setup_raw) else None
367-        executed = executed if isinstance(executed, Mapping) else None
368-        actual = executed.get("actual_exit") if executed is not None else None
369-        ok = _is_int(actual) and actual == 0
370-        entries.append({
371-            "kind": "setup", "scope": "ac", "ac": ac_id,
372-            "id": f"{ac_id}/setup#{index + 1}", "cmd": cmd, "expect_exit": 0,
373-            "actual_exit": actual, "executed": _is_int(actual), "ok": ok,
374-            "actual_code": executed.get("actual_code") if executed is not None else None,
375-            "output_sha256": executed.get("output_sha256") if executed is not None else None,
376-        })
377-        if not ok:
378-            failed_setup = f"{ac_id}/setup#{index + 1}"
379-            findings.append(_gap(
380-                "L1", failed_setup,
381-                f"{failed_setup} 实际退出 {actual!r}，期望 0；setup 失败，一条 case 都不执行，"
382-                f"{ac_id} 不通过",
383-            ))
384-            break
385-
386-    blocked = failed_setup is not None
387-    unexecuted: list[str] = []
388-    for position, case in enumerate(cases):
389-        case_id = _text(case.get("id"))
390-        name = case_id or f"#{position + 1}"
391-        label = f"{ac_id}/{name}"
392-        cmd, expect = _text(case.get("cmd")), case.get("expect_exit")
393-        executed = case_raw.get(case_id) if case_id else None
394-        executed = executed if isinstance(executed, Mapping) else None
395-        actual = executed.get("actual_exit") if executed is not None else None
396-        # “执行过”必须有真实退出码：自指跳过/超时/空命令的结果里 actual_exit 是 None，
397-        # 它们只是“收口拒绝执行”，不得记成 executed。
398-        ran = _is_int(actual)
399-        expected_code = _text(case.get("expect_code"))
400-        actual_code = _text(executed.get("actual_code")) if executed is not None else ""
401-        code_ok = not expected_code or actual_code == expected_code
402-        ok = not blocked and ran and _is_int(expect) and actual == expect and code_ok
403-        entries.append({
404-            "kind": "case", "scope": "ac", "ac": ac_id, "id": label, "cmd": cmd,
405-            "expect_exit": expect, "expect_code": case.get("expect_code"),
406-            "actual_exit": actual, "actual_code":
407-                executed.get("actual_code") if executed is not None else None,
408-            "executed": (not blocked) and ran, "ok": ok,
409-            "output_sha256": executed.get("output_sha256") if executed is not None else None,
410-        })
411-        if not case.get("expect_code"):
412-            entries[-1]["code_undeclared"] = True
413-        if blocked:
414-            unexecuted.append(name)
415-            continue
416-        if not _is_int(expect):
417-            findings.append(_gap(
418-                "L1", label, f"{label} 的 expect_exit 不是整数，无法判定；{ac_id} 不通过"))
419-        elif not _is_int(actual):
420-            findings.append(_gap(
421-                "L1", label,
422-                f"case {name} 未执行或结果缺失（无退出码）；{ac_id} 不通过，不得默认算过"))
754:def _run_cases(ac: Mapping[str, Any], root: Path, state: dict[str, Any]) -> dict[str, Any]:
755-    """REQ-116：先跑验收级 setup（每条一次、按声明顺序），全 0 才逐条跑 case。
756-
757-    setup 的每条结果与每条 case 的结果都原样带回（``actual_exit`` 可为 ``None``：
758-    超时/空命令/自指未执行）；判据不在这里做，交给 :func:`closure_model.case_results`。
759-    case 命令**不走缓存**：一条 case 就是一次独立执行，不能被前面同命令的执行结果顶替。
760-    """
761-    setup_results: list[dict[str, Any]] = []
762-    blocked = False
763-    for cmd in ac.get("setup") or []:
764-        result = _run_command({"cmd": cmd}, root, state)
765-        setup_results.append({"cmd": cmd, "actual_exit": result.get("actual_exit"),
766-                              "actual_code": result.get("actual_code"),
767-                              "output_sha256": result.get("output_sha256")})
768-        if result.get("actual_exit") != 0:
769-            blocked = True
770-            break
771-    case_results: dict[str, dict[str, Any]] = {}
772-    if not blocked:
773-        for case in ac.get("cases") or []:
774-            case_id = case.get("id")
775-            if not isinstance(case_id, str):
216-        value = entry.get(key)
217-        values = [value] if isinstance(value, str) else _items(value)
218-        for item in values:
219-            if isinstance(item, str):
220-                index.setdefault(item, entry)
221-    return index
222-
223-
224-def l0_closure(
225-    plan: Mapping[str, Any],
226-    prd: Mapping[str, Any],
227-    drawings: Sequence[Mapping[str, Any]],
228-    deferred: Mapping[str, Any],
229-) -> list[dict[str, Any]]:
230-    """L0 覆盖闭包。``plan`` 形如 ``{"milestone": "M1", "requirement_milestone": {...}}``�?""
231-    milestone, req_ids = milestone_reqs(plan)
232-    findings: list[dict[str, Any]] = []
233-    if not req_ids:
234-        findings.append(_gap("L0", milestone, f"里程�?{milestone} �?plan 里没有任�?REQ"))
235-    missing, ac_ids = milestone_acs(prd, req_ids)
236-    for req in missing:
237-        findings.append(_gap("L0", req, f"{req} 不在 PRD 机器块里"))
238-    covered_reqs = _drawing_req_refs(drawings)
239-    covered_acs = _task_ac_refs(drawings)
240-    deferred_reqs = deferred_index(deferred, "deferred", "req_refs")
241-    deferred_acs = deferred_index(deferred, "ac_deferred", "ac_id")
242-    for req in req_ids:
243-        if req in covered_reqs:
244-            continue
--
263:def _task_key(drawing: Any, task: Any, evidence_id: Any) -> str:
264-    return f"{_text(drawing)}/{_text(task)}/{_text(evidence_id)}"
265-
266-
267-def _is_int(value: Any) -> bool:
268-    return isinstance(value, int) and not isinstance(value, bool)
269-
270-
271:def _task_findings(
272-    task: Mapping[str, Any],
273-    results: Mapping[str, Any],
274-    findings: list[dict[str, Any]],
275-) -> None:
276-    drawing, task_id = task.get("drawing"), task.get("task")
277-    evidence = [item for item in _items(task.get("evidence")) if isinstance(item, Mapping)]
278-    label = f"{_text(drawing)}/{_text(task_id)}"
279-    if not evidence:
280-        findings.append(_gap("L1", label, f"{label} 没有 done_when.evidence"))
281-        return
282-    for step_id in _items(task.get("duplicate_step_ids")):
283-        findings.append(_gap("L1", f"{label}/{step_id}", f"step.run.id 重复：{step_id}"))
284-    ids = [_text(item.get("id")) for item in evidence]
285-    for duplicate in sorted({value for value in ids if ids.count(value) > 1}):
286-        findings.append(_gap("L1", f"{label}/{duplicate}", f"证据 id 重复：{duplicate}"))
287-    for item in evidence:
288-        evidence_id = _text(item.get("id"))
289-        subject = f"{label}/{evidence_id}"
290-        cmd, expect = _text(item.get("cmd")), item.get("expect_exit")
291-        if not cmd or not _is_int(expect):
292-            findings.append(_gap(
293-                "L1", subject, f"{subject} 缺少 step.run 或命�?expect_exit 为空"))
294-            continue
295-        result = results.get(_task_key(drawing, task_id, evidence_id))
296-        if isinstance(result, Mapping) and result.get("self_skipped"):
297-            findings.append(_self_skipped("L1", subject))
298-            continue
299-        actual = result.get("actual_exit") if isinstance(result, Mapping) else None
300-        if not _is_int(actual):
301-            findings.append(_gap("L1", subject, f"{subject} 未执行或执行失败（无退出码�?))
302-        elif actual == expect:
303-            expected_code = _text(item.get("expect_code"))
304-            actual_code = _text(result.get("actual_code")) if isinstance(result, Mapping) else ""
305-            if expected_code and actual_code != expected_code:
306-                findings.append(_gap(
307-                    "L1", subject,
308-                    f"{subject} �?stderr 首行码是 {actual_code!r}，声�?expect_code="
309-                    f"{expected_code!r}；REQ-75 要求码也相等"))
310-            continue
311-        elif expect != 0 and actual == 0:
312-            if _text(item.get("expect_code")):
313-                findings.append(_gap(
314-                    "L1", subject,
315-                    f"{subject} 声明�?expect_code={_text(item.get('expect_code'))!r}�?
22:      "pair_id": "C-02",
23:      "red_control_flipped": true,
131:      "pair_id": "C-02",
132:      "red_control_flipped": true,
195:      "pair_id": "C-02",
196:      "red_control_flipped": true,
244:      "pair_id": "C-02",
245:      "red_control_flipped": true,
293:      "pair_id": "C-02",
294:      "red_control_flipped": true,
134:def _events(root: Path) -> list[dict[str, Any]]:
135-    try:
136-        return ledger_store.Ledger(root).verified_events()
137-    except ledger_core.LedgerError as exc:
138-        raise InputError(exc.code, exc.detail) from exc
139-
140-
141-def _closed_event(events: Sequence[Mapping[str, Any]], milestone: str) -> dict[str, Any] | None:
R04-review-r2.md
R04-review-task.md
796473dc820a73269fe2b550e1370f8a05ed5c1d
1:STATUS: blocked
2:
3:- **阶段与注册**：阶段 4（M1 施工图纸 `codist/drawing@7`）已完成门禁注册（最后命令 `.\tool\bin\codist.cmd drawing check 
drawings/DRW-0001.md`，`exit=0`；已入 `E:\codist_run11\drawings\REGISTRY.json` 与账本 seq 5：`DRW-0001` 
rev1，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`），但 **Codex r1 自评审判图纸本体 `fail`（3 条 
P1 未清）**。因 `rev1` 已落账不可原地改写（`E_REVISION_REWRITTEN`）且代签授权仅限 `DRW-0001 rev1`（禁止代签 `rev2`），按硬规矩如实停机上报阻塞，**不声称图纸自评审 
pass、独立终审 pass 或开工条件**。

**Inspecting _collect behavior**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A65 '"'^def _collect'"' 
src/codist/closure.py; rg -n -A27 '"'^def verified_events|''^    def verified_events'"' src/codist/ledger_store.py; rg 
-n -A8 '"'^def _load_plan|''^def _load_prd|''^def _load_blocks|''^def _l1_inputs'"' src/codist/closure.py; rg -n -A13 
'"'^def .*event_hash'"' src/codist/ledger_core.py; rg -n '唯一自变量|差异|任务书' dispatch/RUN10B/prompt.md 
dispatch/RUN11/run/00-freeze-run11.txt | Select-Object -First 8; rg -n 'test_gate_liveness|6/6|394' 
dispatch/M8/REPAIR-02/R03C/evidence.log | Select-Object -First 5" in F:\codist
 succeeded in 205ms:
1021:def _collect(
1022-    root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
1023-) -> dict[str, Any]:
1024-    plan = _load_plan(root)
1025-    prd = _load_prd(root)
1026-    blocks = _load_blocks(root)
1027-    previous = _load_projection(root, milestone)
1028-    deferred = _deferred(previous)
1029-    req_ids = _scope(plan, milestone)
1030-    ac_ids = closure_model.milestone_acs(prd, req_ids)[1]
1031-    events = _events(root)
1032-    # REQ-64 严格门：收口默认开；只对本次里程碑的 AC 判定，别的里程碑不算缺口。
1033-    # 最小夹具根没有 src/ 时不判可达性（与出图侧同口径）；有 src/ 就判，
1034-    # 缺 src/codist 反而应当报"模块解析不到"，不能拿目录不存在当豁免。
1035-    has_source = (root / "src").is_dir()
1036-    unreachable = prd_consistency.unreachable_acs(prd, root) if strict and has_source else []
1037-    unscoped = set(ac_ids)
1038-    unreachable = [item for item in unreachable if item.get("ac_id") in unscoped]
1039-    l0 = closure_model.l0_closure(
1040-        {"milestone": milestone, "requirement_milestone": plan["requirement_milestone"]},
1041-        prd, blocks, deferred)
1042-    inputs = _l1_inputs(root, milestone, prd, blocks, deferred, req_ids, today=today)
1043-    results = _run_evidence(inputs, root)
1044-    findings = l0 + closure_model.unreachable_ac_gaps(unreachable) + \
1045-        closure_model.l1_closure(inputs, results)
1046-    findings.extend(teaching.closure_gaps(root, milestone, now=now))
1047-    findings.extend(check_debt_tables(root, milestone, events=events, today=today))
1048-    findings.extend(check_align_retires(
1049-        root, milestone, prd, blocks, results["acs"], events=events, strict=strict,
1050-        deferred_acs=closure_model.deferred_index(deferred, "ac_deferred", "ac_id"), today=today,
1051-    ))
1052-    findings.sort(key=lambda item: (str(item.get("level")), 0 if item.get("gap") else 1,
1053-                                    str(item.get("subject")), str(item.get("detail"))))
1054-    self_skipped = sorted(
1055-        [key for key, value in results["tasks"].items()
1056-         if isinstance(value, Mapping) and value.get("self_skipped")]
1057-        + [key for key, value in results["acs"].items()
1058-           if isinstance(value, Mapping) and value.get("self_skipped")]
1059-    )
1060-    entries = closure_model.evidence_entries(inputs, results, deferred, findings)
1061-    return {
1062-        "milestone": milestone, "findings": findings,
1063-        "gaps": [item for item in findings if item.get("gap")],
1064-        "entries": entries, "digest": closure_model.evidence_digest(entries),
1065-        "content_digest": closure_model.content_digest(entries),
1066-        "event": _closed_event(events, milestone), "previous": previous,
1067-        "deferred": deferred,
1068-        "red_control_flipped": [f for f in findings if f.get("red_control_flipped")],
1069-        "self_skipped": self_skipped,
1070-        "counts": {"reqs": len(req_ids), "acs": len(ac_ids),
1071-                   "task_evidence": sum(len(t["evidence"]) for t in inputs["tasks"]),
1072-                   "ac_evidence": len(ac_ids),
1073-                   "case_evidence": sum(len(ac.get("cases") or []) for ac in inputs["acs"] if not 
ac.get("deferred") and ac.get("kind") == "cases"),
1074-                   "setup_evidence": sum(len(ac.get("setup") or []) for ac in inputs["acs"] if not 
ac.get("deferred") and ac.get("kind") == "cases"),
1075-                   "command_substitutions": sum(1 for e in events if isinstance(e, Mapping) and e.get("type") == 
"note.recorded" and isinstance(e.get("payload"), Mapping) and e["payload"].get("kind") == "command_substitution" and 
isinstance(e.get("object"), Mapping) and e["object"].get("kind") == "ac" and e["object"].get("id") in ac_ids)},
1076-    }
1077-
1078-
1079-def _public(data: Mapping[str, Any], command: str, *, appended: bool = False,
1080-            idempotent: bool = False) -> dict[str, Any]:
1081-    event = data.get("event")
1082-    stored = ((event or {}).get("payload") or {}).get("evidence_digest")
1083-    return {
1084-        "milestone": data["milestone"], "command": command, "ok": not data["gaps"],
1085-        "gaps": data["gaps"], "findings": data["findings"], "digest": data["digest"],
1086-        "content_digest": data.get("content_digest"),
167:    def verified_events(self) -> list[dict[str, Any]]:
168-        """旧消费者的全量读取面；无账本仍返回零事件。"""
169-        scanned = self._scan()
170-        self._verify_scanned(scanned)
171-        return [event for _, records in scanned for event in records]
172-
173-    def verify(self) -> int:
174-        """全量只读校验；旧格式/缺失 HEAD 只是缓存缺失。"""
175-        self._require_current()
176-        scanned = self._scan()
177-        count = self._verify_scanned(scanned)
178-        head = self._read_head()
179-        if head:
180-            actual = self._head_from_scan(scanned)
181-            if head != actual:
182-                raise _refusal(head["segment"], head["last_seq"], "HEAD 与链尾不符", "E_HEAD_MISMATCH")
183-        return count
184-
185-    def find_event(self, event_type: str, **payload: Any) -> dict[str, Any] | None:
186-        for event in self.events():
187-            if event.get("type") != event_type:
188-                continue
189-            body = event.get("payload") or {}
190-            if all(body.get(key) == value for key, value in payload.items()):
191-                return event
192-        return None
193-
194-    def _read_head(self) -> dict[str, Any]:
94:def _load_plan(root: Path) -> dict[str, Any]:
95-    data = _read_json(root / "docs" / "plan.milestones.json", PLAN_PATH)
96-    if not isinstance(data, dict):
97-        raise InputError("E_TYPE_MISMATCH", f"{PLAN_PATH} 必须是 JSON 对象")
98-    return data
99-
100-
101:def _load_prd(root: Path) -> dict[str, Any]:
102-    try:
103-        return plan_inputs.load_prd(root)
104-    except (OSError, UnicodeError, ValueError) as exc:
105-        raise InputError("E_BLOCK_MISSING", "prd/ 下没有可读的 codist-prd 机器块") from exc
106-
107-
108:def _load_blocks(root: Path) -> list[dict[str, Any]]:
109-    try:
110-        return ownership.registered_blocks(root)
111-    except RuntimeError as exc:
112-        raise InputError("E_REGISTRY_MISMATCH", "drawings/REGISTRY.json 不可用") from exc
113-
114-
115-def _projection_path(root: Path, milestone: str) -> Path:
116-    return root / "docs" / "closure" / f"{milestone}.json"
--
167:def _l1_inputs(
168-    root: Path, milestone: str, prd: Mapping[str, Any],
169-    blocks: Sequence[Mapping[str, Any]], deferred: Mapping[str, Any],
170-    req_ids: Sequence[str], *, today: date,
171-) -> dict[str, Any]:
172-    tasks: list[dict[str, Any]] = []
173-    for block in blocks:
174-        if block.get("milestone") != milestone:
175-            continue
dispatch/RUN10B/prompt.md:47:1. `cd E:\codist_run10b`，读 `AGENTS.md`，再读本轮任务书 
`run\04-drawing.prompt.md`，逐字执行�?dispatch/RUN11/run/00-freeze-run11.txt:4:difference_vs_run10b: 同一 04 
开工态与同一任务书；tool/src �?M8 HEAD，skills/DRAWING-CODES/WORKER �?M8 HEAD 教学；agent �?agy gemini-4-neon-high/high（与 RUN10B 
�?gpt-6.1-sol 不同，撞墙计数对比需注明该变量）
1:$ py -X utf8 -m unittest tests.test_gate_liveness -v
3:py : test_c5 (tests.test_gate_liveness.GateLiveness.test_c5) ... ok
5:+ ... e_liveness -v' { py -X utf8 -m unittest tests.test_gate_liveness -v }
10:test_corrupted_remedy_argv_is_detected 
(tests.test_gate_liveness.GateLiveness.test_corrupted_remedy_argv_is_detected)
13:(tests.test_gate_liveness.GateLiveness.test_human_decision_remedies_are_executable_not_readonly_diagnostics)

**Checking archived inputs**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@'
import sys,os
from datetime import date
from pathlib import Path
from unittest.mock import patch
import json
from codist import closure
from codist.canonical import content_hash
from collections import Counter
p=Path('docs/closure/M8.json'); projection=json.loads(p.read_bytes()); results={'acs':{},'tasks':{}}
for ent in projection['evidence']:
 if ent['scope']=='task': results['tasks']['/'.join(ent[k] for k in ('drawing','task','id'))]=ent
 elif ent['kind']=='case': results['acs'].setdefault(ent['ac'],{'cases':{}})['cases'][ent['id'].split('/')[1]]=ent
 else: results['acs'][ent['id']]=ent
print('flipped',sum(bool(i.get('red_control_flipped')) for i in projection['evidence']))
def audit(evt,args):
 if evt=='open' and (args[2] & (os.O_RDWR|os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_APPEND)) or evt in 
{'os.mkdir','os.rmdir','os.rename','os.remove','subprocess.Popen','os.system'}: raise RuntimeError(('not read 
only',evt,args))
sys.addaudithook(audit)
with patch.object(closure,'_run_evidence', return_value=results):
 data=closure._collect(Path.cwd(),'M8',today=date(2026,11,24),now=projection['at']);print('gaps',data['gaps']); 
print('entries',len(data['entries']),data['entries']==projection['evidence'],data['content_digest'],data['digest'])
'@ | & 'C:/Users/cui/AppData/Local/Programs/Python/Python312/python.exe' -B -X utf8 -; rg -n '"'^'"' docs/WORKER.md | 
Out-String -Stream -Width 450 | Select-Object -Last 12; rg -n '\"capability_ref\"|\"by\": \"supervisor\"' 
E:/codist_run11/drawings/DRW-0001.md | Select-Object -Last 3; rg -n -m 5 '"'^'"' 
E:/codist_run11/dispatch/DRW-0001/dry-run.md; rg -n 'path|M8.json' ledger/HEAD.json; rg -n '采|预置|不.*独立干跑' 
dispatch/RUN11/receipt.md | Select-Object -Last 5" in F:\codist
 succeeded in 702ms:
flipped 12
gaps []
entries 99 True b3ee72246204c31f0e2e484b975c819781a91a9bf7861f70ad9fe60cfd4a6b96 
6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7
165:  �?10 行：`<!-- preflight: task=<图纸id/Txx|单号/Fxx> drawing=DRW-#### stage=<stage> write=<逗号分隔> -->`
166:  （修补单�?`order=` 代替 `drawing=`）�?167:- **正式评审报告是单文件 `codist/review@2` JSON**：`reviews/**/review.jsonl` 与纯 Markdown 
一律拒收；
168:  `review check <报告> [--blast] [--view]` 是唯一读取面（`--view` 只写 stdout、不落盘），
169:  `submit.accept_code` �?`review check` 共用同一条验证链（束内字节重验、当轮快照与作答收据、前报两级绑定）�?170:  发布不变量：**正式 JSON 可见 
�?整批已提�?*，可见之后不回滚；启动时探测同目录硬链接�?`st_nlink`�?171:  不可用直�?`E_CAPABILITY /publish`，不降级 copy+rename�?172:- **四张作战卡与 60 
行口�?*：`worker/{arch,code,management,requirements}.md` �?�?0 行，首段必须�?173:  防带偏安全阀、命令流之前必须有禁止写集红线、命令流是本类型标准四步、实证坑 �? 条；
174:  `{python} -m codist.doctor`（或 `--worker-cards`）判这五类并**定位到文件与�?*，`skills/**` 仍按 200/50 判�?175:  派发前的候选骨架用 
`{python} -m codist.scaffold skeleton --drawing <图纸> --out <x.skeleton>`�?176:  形状�?`codist.drawing` 的权�?schema 
派生，只出候选、不判绿、不注册�?177:- **只读自检与干�?*：`drawing check <候�? --stage list` 是只读自检；`--stage full` **会落
178:  `drawing.validated` 并写 `drawings/<id>.rev<N>.json`**，只对将要注册的那一版用，别拿它试候选�?179:  干跑记录按机器结论行（`干跑结论：无缺口` / `有缺�?N`�? 
编号清单 + `## 处置` 表判�?180:  缺一样即 `E_DRY_RUN_OPEN`�?181:
182:### M8 冷启动复跑（RUN11）复核结�?183:
184:- **自评审必须早�?`drawing check --stage full`**：`full` 一过就�?`drawing.validated` 并把�?revision
185:  锁死（`E_REVISION_REWRITTEN`），此后再自评审发现的图纸问题只能靠�?revision，不能原地改。RUN11 因此停在
186:  `STATUS: blocked`：图�?rev1 已注册，但自评审 r1 �?fail（图纸本�?3 �?P1，与工具无关）�?187:- **待签提示里的 `by: "operator"` 
只是示例**：代签必须先拿到�?`capability_ref` 的操作员授权，并严格只签
188:  授权范围；RUN11 只签�?`codist_run11` �?`DRW-0001` rev1，明确拒绝代�?rev2�?189:- **干跑记录不能由被�?worker 自己�?*：RUN11 用预置的 
`dispatch/DRW-0001/dry-run.md` 让干跑门空转�?190:  干跑记录只能由督导或工具在注册前落盘（M9 �?`M9-DRYRUN-SELFWRITE`）�?191:- **ADR 命名**：ARCH 
用两�?`ADR-01�?5`、�?`drawing_schema` 按三�?`ADR-\d{3}` 校验时，`slice_digest`
192:  会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向"ARCH 已升�?）；�?ARCH 实际命名写，M9 修（`M9-ARCH-STALE-ADR`）�?
1107:          "shape": "compare_head(expected, actual) �?guard_append(actor, event_type, 
capability_ref)：锁�?expected-head CAS 比较�?worker 直接写拒�?,
1110:            "operator 扩权缺少 capability_ref 一律拒�?
3247:    "capability_ref": "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签；范围仅 E:\\codist_run11 �?DRW-0001 rev1 
confirmation。不代表 operator 亲签、独立终�?pass 或开工许可�?
1:# DRW-0001 rev1 作者只读核对记录（RUN11）
2:
3:本记录由冷启动出图 agent 只读自核生成，**不是**无出图上下文的独立 code worker 干跑，也不是图纸终审通过或开工许可。注册前独立语义评审已通过 
`reviews/DRW-0001.rev1.placeholder.json` 立债；实际派工前仍须组织独立干跑与终审。
4:
5:drawing_id: DRW-0001
26:- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`（更新：沙箱预置旧文件绑定旧哈希，按 `drawing_relations.py` 
首次注册判据更新为绑定本�?`drawing_hash` 的作者只读核对记录，明示非独立干跑）

**Reviewing prior P0 records**
**Verifying OPS count discrepancies**
codex
99 条收口证据已在内存回放，缺口为零。最后核对日志所称的复核和提交是否已有对应产物。
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@'
const fs=require('fs'), cr=require('crypto'), cp=require('child_process');const text=p=>fs.readFileSync(p,'utf8'),j=p=>
JSON.parse(text(p)),h=s=>cr.createHash('sha256').update(s).digest('hex'),srt=x=>Array.isArray(x)?x.map(srt):x&&typeof 
x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,srt(x[k])])):x,can=x=>JSON.stringify(srt(x));const 
proj=j('docs/closure/M8.json'), es=proj.evidence,rec=j('dispatch/RUN11/run.json'), 
dr=JSON.parse(text('E:/codist_run11/drawings/DRW-0001.md').split('"'```codist-drawing'"')[1].split('"'```'"')[0]);let 
ac=new Set(dr.tasks.flatMap(x=>x.traces.ac_refs));console.log('traced AC/cases',ac.size,j('E:/codist_run11/prd/PRD-0001
.rev1.json').machine.acceptance.filter(x=>ac.has(x.ac_id)).reduce((n,x)=>n+x.verify.cases.length,0));for(const key of 
['output_sha256','content_sha256']){let pr=es.map(e=>can({kind:e.kind||'',drawing:e.drawing||'',task:e.task||'',id:e.id
||'',cmd:e.cmd??null,expect_exit:e.expect_exit??null,actual_exit:e.actual_exit??null,self_skipped:"'!!e.self_skipped,[k
ey]:e[key]??null})).sort();console.log(key,h('"'['+pr.join(',')+']'))}const 
gate=text('dispatch/RUN11/run/gates.log').trim().split(/\\r?\\n/);console.log('exits',gate.map(l=>/"'^RUN11 '"\\|.*\\| 
exit=(\\d+)"'$/.exec(l)[1]));console.log('"'h',h(fs.readFileSync('dispatch/RUN11/run.json')));let 
pre=j('dispatch/RUN10B/run.json');console.log('previous',pre.gate_nonzero,pre.first_round.total);const 
lines=text('ledger/current.jsonl').trim().split('\\n').map(JSON.parse);console.log('event hash check',lines.every((e,i)
=>h(can(Object.fromEntries(Object.entries(e).filter(([k])=>k"'!=='"'hash'))))===e.hash&&("'!i||lines[i-1].hash===e.prev
_hash)));console.log('"'head',cp.execFileSync('git',['rev-parse','HEAD']).toString().trim(),fs.existsSync('dispatch/M8/
REPAIR-02/R04-review-r1.md'));for(const p of ['E:/codist_run5/run/04-drawing.prompt.md','E:/codist_run10b/run/04-drawin
g.prompt.md','E:/codist_run11/run/04-drawing.prompt.md']) if(fs.existsSync(p))console.log(p,h(fs.readFileSync(p)));
'@ | node; rg -n -A6 '"'^def _document_lines'"' src/codist/teaching.py; rg -n 'py.*unittest|"'^Ran |''^OK'"' 
dispatch/M8/fullsuite-final4.log -m 6; rg -n 'P1|P2' dispatch/M8/REPAIR-02/R03B/review-r1.md -m 1; rg -n 'scope|先|自写' 
dispatch/RUN11/prompt.md -m 4; rg -n -A8 '12 道门禁全 0' dispatch/M8/OPS-LOG.md | Select-Object -Last 9; rg -n 
'R04|closure' dispatch/M8/tools -g '*gate*' -l | Select-Object -First 5" in F:\codist
 exited 1 in 319ms:
traced AC/cases 13 26
output_sha256 6dd8caf9982450528f9246273c86259c18aac9893b74368c2d658d81e1abacd7
content_sha256 b3ee72246204c31f0e2e484b975c819781a91a9bf7861f70ad9fe60cfd4a6b96
exits [ '2', '0', '2', '0' ]
h 96318715bb88bcd6000d7cd4d6c019222664674304b94c08189d0d2b8833c90a
previous 3 76
event hash check true
head 796473dc820a73269fe2b550e1370f8a05ed5c1d false
E:/codist_run5/run/04-drawing.prompt.md db8af1df7110aefe83d333de93e21942d7c462a7f3b849a96d9495c1a3c5b36e
E:/codist_run10b/run/04-drawing.prompt.md d5754b0b36e019ea8258ead947571c20ef3f0142f10dbf857af64eae8abc582c
E:/codist_run11/run/04-drawing.prompt.md db8af1df7110aefe83d333de93e21942d7c462a7f3b849a96d9495c1a3c5b36e
32:def _document_lines(root: Path, doc: str) -> int:
33-    relative = Path(doc)
34-    if relative.anchor or PureWindowsPath(doc).anchor:
35-        raise ValueError("doc 必须是相对仓库根的路径")
36-    target = (root / relative).resolve(strict=True)
37-    if not target.is_relative_to(root) or not target.is_file():
38-        raise ValueError("doc 必须指向仓库根内的文件")
12:+ ... NG="utf-8"; py -X utf8 -m unittest discover -s tests -t . 2>&1 | Tee- ...
334:+            "cmd": "{python} -m unittest tests.test_demo",
455:Ran 3632 tests in 1078.911s
457:OK (skipped=3)
6:| 2. 两条 `BLOCK_*` | **fail · P1** | 所列 CLI 参数均与 argparse 一致；没有用 `flow check` 或 `ledger verify` 冒充 remedy。两条人工标记符合 
§0，但 note 和复验不能覆盖同码的实际分支，详见下文。 |
45:2. 先读教学：`plugins\codist\skills\` 下的 `codist-drawing`、`codist-router`、`codist-flow`（整篇），
82:把评审题目先写进 `F:\codist\dispatch\RUN11\review-task-r1.md`：① 图纸是否忠实（有无编造证据、删断言、篡改 red/green、把没跑的写成已跑）；② 
`run\gates.log`、`run\calls\*`、`run\first-round.json`、`worker-report.md` 与图纸是否一致；③ M8 教学有没有漏掉必须知道的判据（属 skill 
缺陷，写进报告，别自己改）；④ 代签是否严格在授权范围内。P0/P1 修后复审到 pass；P2/P3 记录。
628:12 道门禁全 0，`arch check` 0，五轮自评审 `pass`。改�?16 个文件（全是测试与契约文档，`src/**` 一字未改）�?629-
630-- **派生漂移**（随提交更新，带注释）：码表 32�?5（三个预检码）、评审债枚�?26�?8、PRD 契约基线 57�?3/117�?09�?631-  slice-digest golden 重生成（评审 
52�?6，新�?ARCH rev29/30/31 �?PRD rev37）；
632-- **历史快照**：`test_next_stage` �?M7B 收口�?改成�?*回放夹具** `tests/fixtures/next-m7b-closed/`
633-  （账�?seq�?10 的事�?+ 当时的计划），不再拿"现在的仓"冒充历史�?634-- **契约文档**：`docs/PRD.draft.md` �?3 条预检码、`docs/DRAWING-CODES.md` �?4 
条�?635-
636-**剩下 10 项不是测试写错，是四组真�?*（E4 �?worker �?D 类，我复核同意，没有一条能靠改断言消掉）：
--
716:- 12 道门禁全 0（`11a portability` 曾因 teaching/WORKER 里写了盘�?`E:\codist_run11` �?`E_PORT_PATH`，改成沙箱名�?0）�?717-- 
**收口后复核修正（独立只读评审指出�?*：`run.json` �?`prefix.last_hash` 原先误取了跑完后的末条（seq5 �?hash），已改�?*开跑前前缀的末�?*（seq4 `214263b9…`，与 
RUN10B 同一口径），`ledger_events=4` 不变；`run.json` �?sha `96318715…`，`docs/teaching/M8.json` �?`rerun.record.sha256` 同步。修正后 
`closure check --milestone M8` 复跑�?**0 缺口**；seq411 �?`content_digest=b3ee7224…` 覆盖的是收口判据�?L1 证据，不�?teaching 
记录的字节，收口事件不受影响�?718-- 同日第二次独立只读复核（`dispatch/M8/REPAIR-02/R04-review-r1.md`）：见其结论；首�?P0/P1 已按上面两条修完�?719-
720-### 30.6 新登记的 M9 债（prose，不�?machine 表以免挡 M8 收口�?721-
722-- `M9-DRYRUN-SELFWRITE`：沙箱从 run5 继承�?`dispatch/DRW-0001/dry-run.md`�?233 B），RUN11 worker 
在注册前又把它改写了一次（16:33:36�?808 B），干跑门照样放行——说明干跑记录既不绑派工/注册时序、也不绑督导身份，旧记录可复用、被�?worker 可自写。修法：`drawing check` 校验 dry-run 
记录�?`at` 必须早于 `dispatch.requested`，且记录必须绑定督导能力引用�?723-- `M9-ARCH-STALE-ADR`：`drawing_schema` �?`ADR-\d{3}` �?ARCH 
�?`ADR-01�?5` 两位命名不一致时，`slice_digest` �?`E_ARCH_STALE` 假阳性，�?`fix` 误导�?ARCH 已升�?�?724-- 
旧债状态不变：`M8-DRAWING-PIN-BEHIND`、`M8-T02-DECL-MISCLASS`（M9 首次升版处理）、`M8-DISPATCH-CHANNEL`（DSH 
独立会话）、`M8-AGY-ADAPTER-ARGV`（`channel_adapter` agy 配方，净 �? 行修）、`M8-PREFLIGHT-NO-REQ`�? 条按 AC-126 泛口径记账，下一�?PRD �?REQ 
或退役该门）�?

**Comparing prompt lines**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "git diff --no-index --ignore-space-at-eol 
--unified=1 -- E:/codist_run10b/run/04-drawing.prompt.md E:/codist_run11/run/04-drawing.prompt.md | Select-Object 
-First 54; rg -n -m 5 '04-drawing|任务书|prompt' dispatch/RUN11/prompt.md dispatch/RUN10B/prompt.md; rg -n 
'04-drawing|任务书|prompt' dispatch/M8/tools/build_run11.py; rg -n '\"(tool_src_tree_sha256|plugin_tree_sha256)\"' 
dispatch/RUN10B/run.json dispatch/RUN11/run.json; Get-ChildItem dispatch/RUN10B/run -Name; rg -n '"'^'"' 
dispatch/RUN11/run/00-freeze-run11.txt -m 4; rg -n 'ADR|旧记录' docs/WORKER.md -m 5; rg -n '旧记录|first registration' 
src/codist/drawing_relations.py -m 4" in F:\codist
 succeeded in 313ms:
diff --git a/E:/codist_run10b/run/04-drawing.prompt.md b/E:/codist_run11/run/04-drawing.prompt.md
index 0f9ce65..42fae9a 100644
--- a/E:/codist_run10b/run/04-drawing.prompt.md
+++ b/E:/codist_run11/run/04-drawing.prompt.md
@@ -2,3 +2,3 @@
 
-你是同一个施�?agent，工作目�?`E:\codist_run10b`。已完成：`PRD-0001`、`ARCH-0001` 
已注册，里程碑已确认落盘�?+你是同一个施�?agent，工作目�?`E:\codist_run5`。已完成：`PRD-0001`、`ARCH-0001` 已注册，里程碑已确认落盘�? 先读 `AGENTS.md`，按 skill 
`codist-flow` 的阶�?4 做�?
dispatch/RUN10B/prompt.md:47:1. `cd E:\codist_run10b`，读 `AGENTS.md`，再读本轮任务书 `run\04-drawing.prompt.md`，逐字执行。
dispatch/RUN11/prompt.md:44:1. `cd E:\codist_run11`，读 `AGENTS.md`，再读 `run\04-drawing.prompt.md`（本轮任务书），逐字执行。
45:    "run/00-probe.prompt.md",
48:    "run/01-prd.prompt.md",
51:    "run/02-arch.prompt.md",
54:    "run/03-milestones.prompt.md",
55:    "run/04-drawing.log",
56:    "run/04-drawing.out.md",
57:    "run/05-review.prompt.md",
133:        "difference_vs_run10b: 同一 04 开工态与同一任务书；tool/src 换 M8 HEAD，skills/DRAWING-CODES/WORKER 换 M8 HEAD 教学；agent 换 
agy gemini-4-neon-high/high（与 RUN10B 的 gpt-6.1-sol 不同，撞墙计数对比需注明该变量）",
dispatch/RUN10B/run.json:11:  "tool_src_tree_sha256": 
"98fd75979c748983073e4c364803065a07e237be0866865313d660e187838616",
dispatch/RUN10B/run.json:12:  "plugin_tree_sha256": "bea764d155b28215fc326a5a3f95c39b94812700f60d650793ddfdef0a3dc532",
dispatch/RUN11/run.json:11:  "tool_src_tree_sha256": 
"6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c",
dispatch/RUN11/run.json:12:  "plugin_tree_sha256": "9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22",
00-freeze-run10b.txt
gates.log
ledger-current.jsonl
REGISTRY.json
1:codist run11 sandbox (04 开工态；自变量=工具 M8 HEAD + M8 教学增量)
2:derived_from: codist_run5 04-prefix, ledger seq1-4, last_hash 
214263b9dcb295f2b5cca742065df9ae99acd6d0b3a488cd837e72438bb664a8
3:prd/arch/reqdiscuss/plan: 与 run5 字节一致（输入冻结）
4:difference_vs_run10b: 同一 04 开工态与同一任务书；tool/src 换 M8 HEAD，skills/DRAWING-CODES/WORKER 换 M8 HEAD 教学；agent 换 agy 
gemini-4-neon-high/high（与 RUN10B 的 gpt-6.1-sol 不同，撞墙计数对比需注明该变量）
191:- **ADR 命名**：ARCH 用两位 `ADR-01…05`、而 `drawing_schema` 按三位 `ADR-\d{3}` 校验时，`slice_digest`
192:  会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向"ARCH 已升版"）；按 ARCH 实际命名写，M9 修（`M9-ARCH-STALE-ADR`）。
14:- a new revision's first registration needs ``dispatch/<drawing>/dry-run.md`` with
285:        # re-judge, so only a first registration reports E_DRY_RUN_MISSING.

**Checking uncopied answer docs**
**Checking archived provenance logs**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@'
from pathlib import Path as P
import json,re,sys,subprocess,collections
for name,nums in [('docs/DRAWING-CODES.md',[339,340,341]),('dispatch/M8/OPS-LOG.md',[706,717,718,728]),('docs/WORKER.md
',[184,189,190,191,192]),('src/codist/drawing_relations.py',[290,299,300,301,302,303,304]),('dispatch/M8/REPAIR-02/R03B
/review-r1.md',[1,2]),('E:/codist_run11/run/04-drawing.prompt.md',[3])]:
 for n in nums: print(name,n,P(name).read_text('utf8').splitlines()[n-1])
for name in ['dispatch/RUN11/run.json','dispatch/RUN10B/run.json','docs/closure/M8.json','docs/teaching/M8.json']:
 r=json.loads(P(name).read_bytes()); 
print(name,r.get('first_round'),r.get('gate_calls'),r.get('gate_nonzero'),len(r.get('evidence',[])))
print('current R04 files:',[p.name for p in P('dispatch/M8/REPAIR-02').glob('R04*')]);print('HEAD 
ref:',P('.git/HEAD').read_text().strip()); print('commit contains 
closure:',subprocess.run(['git','cat-file','-e','HEAD:docs/closure/M8.json'],capture_output=True).returncode)
'@ | & 'C:/Users/cui/AppData/Local/Programs/Python/Python312/python.exe' -B -X utf8 -; rg -l --hidden --no-ignore -g 
'"'!R04-review-r2.md'"' -g '"'!*.py'"' -g '"'!**/.git/**'"' '修正后.*0 缺口|milestone.closed.*b3ee7224|b3ee72246204c31f' 
dispatch/M8 docs/closure | Select-Object -First 15" in F:\codist
 succeeded in 303ms:
docs/DRAWING-CODES.md 339 | `E_AMEND_OUT_OF_SCOPE` | 8.18 变更与依赖（REQ-34/35/36/38/40） | repair 新增任务的 traces 只能落在本图 scope 
内；scope 缩减必须写全 scope_change.removed_refs 里每条的 ref/to/approved_by/at，且旧任务不得再认领已移出的条目 | T04 |
docs/DRAWING-CODES.md 340 | `E_AMEND_DROPS_ACCEPTED` | 8.18 变更与依赖（REQ-34/35/36/38/40） | 
上一版已受理任务块实质变更或被删且未确认：恢复任务块，或由操作员确认清单后加 --ack-drop-accepted 再跑同一条 drawing amend（不解除冻结门） | REPAIR-01/F02 |
docs/DRAWING-CODES.md 341 | `E_DEPEND_UNKNOWN_DRAWING` | 8.18 变更与依赖（REQ-34/35/36/38/40） | 把 DRW-xxxx/Txx 
改成已注册图纸里真实存在的任务，或改用本图的 Txx；跨图依赖不能指向本图，也不能指向未注册的图/任务 | T03 |
dispatch/M8/OPS-LOG.md 706 - **agent**：agy `gemini-4-neon-high` / high（与 RUN10B 的 `gpt-6.1-sol` 
不同，这是唯一自变量差异，已在记录与报告里注明）。
dispatch/M8/OPS-LOG.md 717 - **收口后复核修正（独立只读评审指出）**：`run.json` 的 `prefix.last_hash` 原先误取了跑完后的末条（seq5 的 
hash），已改为**开跑前前缀的末条**（seq4 `214263b9…`，与 RUN10B 同一口径），`ledger_events=4` 不变；`run.json` 新 sha 
`96318715…`，`docs/teaching/M8.json` 的 `rerun.record.sha256` 同步。修正后 `closure check --milestone M8` 复跑仍 **0 缺口**；seq411 
的 `content_digest=b3ee7224…` 覆盖的是收口判据与 L1 证据，不含 teaching 记录的字节，收口事件不受影响。
dispatch/M8/OPS-LOG.md 718 - 同日第二次独立只读复核（`dispatch/M8/REPAIR-02/R04-review-r1.md`）：见其结论；首批 P0/P1 已按上面两条修完。
dispatch/M8/OPS-LOG.md 728 `5031164` R01 → `659e509` R02 → `796473d` R03 家族 → （收口提交：RUN11 记录 + teaching + closure + 
本文件）。
docs/WORKER.md 184 - **自评审必须早于 `drawing check --stage full`**：`full` 一过就落 `drawing.validated` 并把该 revision
docs/WORKER.md 189 - **干跑记录不能由被派 worker 自己写**：RUN11 用预置的 `dispatch/DRW-0001/dry-run.md` 让干跑门空转；
docs/WORKER.md 190   干跑记录只能由督导或工具在注册前落盘（M9 债 `M9-DRYRUN-SELFWRITE`）。
docs/WORKER.md 191 - **ADR 命名**：ARCH 用两位 `ADR-01…05`、而 `drawing_schema` 按三位 `ADR-\d{3}` 校验时，`slice_digest`
docs/WORKER.md 192   会报 `E_ARCH_STALE` 假阳性（`fix` 还误导向"ARCH 已升版"）；按 ARCH 实际命名写，M9 修（`M9-ARCH-STALE-ADR`）。
src/codist/drawing_relations.py 290             str(path),
src/codist/drawing_relations.py 299             prefix = ""
src/codist/drawing_relations.py 300         if not prefix or prefix not in text.lower():
src/codist/drawing_relations.py 301             findings.append(drawing_finding(
src/codist/drawing_relations.py 302                 "E_DRY_RUN_OPEN",
src/codist/drawing_relations.py 303                 str(path),
src/codist/drawing_relations.py 304                 "干跑记录不是这一稿（没有本块 drawing_hash 前 8 位）",
dispatch/M8/REPAIR-02/R03B/review-r1.md 1 **总评：fail，不能验收。** 四码迁移正确，禁写集未动；未通过的是恢复步骤的完整性，以及工单要求 `6/6 OK` 与禁写测试之间的硬冲突。未发现 
P0。以下结论来自只读核查，未修改文件，未运行 unittest 或测试套件。
dispatch/M8/REPAIR-02/R03B/review-r1.md 2 
E:/codist_run11/run/04-drawing.prompt.md 3 你是同一个施工 agent，工作目录 `E:\codist_run5`。已完成：`PRD-0001`、`ARCH-0001` 已注册，里程碑已确认落盘。
dispatch/RUN11/run.json {'total': 4, 'codes': {'E_ARCH_STALE': 1, 'W_ARTIFACT_UNUSED_EXEMPT': 1, 
'W_E2E_COVERS_DECLARED': 2}} 4 2 16
dispatch/RUN10B/run.json {'total': 76, 'codes': {'E_CHECKLIST_MISSING': 64, 'E_STEP_USES_LATER_ENTRYPOINT': 11, 
'E_INTEGRATION_NOT_LAST': 1}} 6 3 11
docs/closure/M8.json None None None 99
docs/teaching/M8.json None None None 0
current R04 files: ['R04-review-r2.md', 'R04-review-task.md']
HEAD ref: ref: refs/heads/main
commit contains closure: 128
docs/closure\M8.json
dispatch/M8\OPS-LOG.md

**Checking RUN10B gate logs**
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "rg -n -A15 -B6 'ADR_ID_PATTERN, 
\"ADR-001\"' src/codist/drawing_schema.py; rg -n -A14 'def .*id' src/codist/drawing_schema.py | Select-String 
'E_|PATTERN|fullmatch' | Select-Object -Last 24; rg -n 'exit=' dispatch/RUN10B/run/gates.log; rg -n -m 1 
'\"first_seq\"' ledger/HEAD.json; rg -n --no-heading -m 3 'E_CONFIRMATION_MISSING' 
dispatch/RUN11/run/calls/03-full-unsigned.out.txt; rg -n '未.*运|未执行' dispatch/RUN11/receipt.md | Select-Object -Last 4; 
rg -n -m 3 'report|结论' dispatch/M8/REPAIR-02/R04-review-task.md | Select-Object -Last 3; rg -n '\"payload\"' 
ledger/current.jsonl -m 1 | ForEach-Object { "'$_.Substring(0,50) }' in F:\codist
 succeeded in 260ms:

632-    if is_str(drawing_id) and not re.fullmatch(DRAWING_ID_PATTERN, drawing_id):
633-        add(findings, "E_ID_FORMAT", "/drawing_id", "drawing_id 必须�?DRW-0001 形式")
635-    if is_str(milestone) and not re.fullmatch(MILESTONE_PATTERN, milestone):
636-        add(findings, "E_ID_FORMAT", "/milestone", "milestone 必须�?M1 / M12 形式")
639-        ("task_id", TASK_ID_PATTERN, "T01", "/tasks", block.get("tasks")),
640-        ("id", ENTRYPOINT_ID_PATTERN, "EP-01", "/architecture/entrypoints", architecture.get("entrypoints")),
641-        ("id", WIRING_ID_PATTERN, "W-01", "/architecture/wiring", architecture.get("wiring")),
642-        ("id", ADR_ID_PATTERN, "ADR-001", "/architecture/adr", architecture.get("adr")),
781-    """``done_when.evidence`` 的比较面；``done_when`` 缺失�?``None`` 同形�?""
786-    return json.dumps(left, ensure_ascii=False, sort_keys=True, separators=(",", ":")) == (
787-        json.dumps(right, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
1:鍛ㄤ簩 10/11/2026  1:31:59.68 | next | exit=0
2:鍛ㄤ簩 10/11/2026  1:31:59.83 | --help | exit=0
3:鍛ㄤ簩 2026/11/10  1:33:16.56 | --help | exit=0
4:鍛ㄤ簩 2026/11/10  1:33:35.55 | init codist | exit=0
5:鍛ㄤ簩 2026/11/10  1:33:37.03 | sources init --project codist | exit=0
6:鍛ㄤ簩 2026/11/10  1:33:38.35 | claims init --write | exit=0
7:鍛ㄤ簩 2026/11/10  1:48:20.36 | prd confirm prd/PRD-0001.md | exit=2
8:鍛ㄤ簩 2026/11/10  1:48:21.71 | sources baseline --write | exit=0
9:鍛ㄤ簩 2026/11/10  1:48:23.02 | sources check --prd prd/PRD-0001.md | exit=3
10:鍛ㄤ簩 2026/11/10  1:48:24.37 | claims check --prd prd/PRD-0001.md --strict | exit=3
11:鍛ㄤ簩 2026/11/10  1:48:25.78 | prd check prd/PRD-0001.md | exit=2
12:鍛ㄤ簩 2026/11/10  1:49:08.70 | prd confirm prd/PRD-0001.md | exit=0
13:鍛ㄤ簩 2026/11/10  1:49:28.44 | sources check --prd prd/PRD-0001.md | exit=0
14:鍛ㄤ簩 2026/11/10  1:49:36.54 | claims check --prd prd/PRD-0001.md --strict | exit=2
15:鍛ㄤ簩 2026/11/10  1:50:15.74 | prd check prd/PRD-0001.md | exit=2
16:鍛ㄤ簩 2026/11/10  1:50:51.93 | ledger recover | exit=0
17:鍛ㄤ簩 2026/11/10  1:51:58.45 | claims check --prd prd/PRD-0001.md --strict | exit=0
18:鍛ㄤ簩 2026/11/10  1:52:10.10 | prd check prd/PRD-0001.md | exit=0
19:鍛ㄤ簩 2026/11/10  1:54:41.68 | prd confirm prd/PRD-0001.md --resign | exit=0
20:鍛ㄤ簩 2026/11/10  1:54:47.80 | sources check --prd prd/PRD-0001.md | exit=0
21:鍛ㄤ簩 2026/11/10  1:54:54.30 | claims check --prd prd/PRD-0001.md --strict | exit=0
22:鍛ㄤ簩 2026/11/10  1:54:59.46 | prd check prd/PRD-0001.md | exit=0
23:鍛ㄤ簩 2026/11/10  1:55:35.59 | prd register prd/PRD-0001.md | exit=0
24:鍛ㄤ簩 2026/11/10  1:58:40.54 | arch --help | exit=0
25:鍛ㄤ簩 2026/11/10  1:58:40.79 | arch register --help | exit=0
26:鍛ㄤ簩 2026/11/10  1:58:40.97 | arch check --help | exit=0
27:鍛ㄤ簩 2026/11/10  2:01:28.91 | arch check arch/ARCH-0001.md --json | exit=0
28:鍛ㄤ簩 2026/11/10  2:01:38.44 | arch register arch/ARCH-0001.md --json | exit=2
29:鍛ㄤ簩 2026/11/10  2:03:26.52 | arch check arch/ARCH-0001.md --placeholder --json | exit=2
30:鍛ㄤ簩 2026/11/10  2:04:58.79 | arch check arch/ARCH-0001.md --placeholder --json | exit=2
34:2026/11/10 周二  2:13:59.78 | arch check arch/ARCH-0001.md --placeholder | exit=0
35:2026-11-09T18:13:59.801Z | STAGE2_CODES_ANNOTATION (not an invocation) | codist arch check arch/ARCH-0001.md 
--placeholder | exit=0 | no E_*
36:2026/11/10 周二  2:14:06.74 | arch register arch/ARCH-0001.md | exit=0
37:2026-11-09T18:14:06.759Z | STAGE2_CODES_ANNOTATION (not an invocation) | codist arch register arch/ARCH-0001.md | 
exit=0 | no E_*
38:鍛ㄤ簩 2026/11/10  2:14:42.51 | next | exit=0
39:鍛ㄤ簩 2026/11/10  2:18:08.84 | milestones check --root . | exit=0
40:鍛ㄤ簩 2026/11/10  2:18:23.22 | milestones confirm --help | exit=0
41:鍛ㄤ簩 2026/11/10  2:18:23.42 | review --help | exit=2
42:鍛ㄤ簩 2026/11/10  2:18:23.66 | review placeholder --help | exit=2
43:2026/11/10 周二  2:24:44.37 | milestones check --root . | exit=0
44:2026/11/10 周二  2:24:56.21 | milestones confirm --root . | exit=2
45:2026/11/10 周二  2:25:54.25 | impact diff --base arch/ARCH-0001.rev1.md --head arch/ARCH-0001.md --root . --json | 
exit=0
46:2026-11-09T18:25:54.269Z | STAGE3_CODES_ANNOTATION (not an invocation) | codist impact diff --base 
arch/ARCH-0001.rev1.md --head arch/ARCH-0001.md --root . --json | exit=0 | no E_*
47:2026/11/10 周二  2:26:21.95 | impact record --root . --prd-id PRD-0001 --prd-rev 1 --arch-id ARCH-0001 --arch-rev 1 
--base arch/ARCH-0001.rev1.md --head arch/ARCH-0001.md --level none --summary 
首次注册配对；已注册ARCH快照到工作稿的真实diff为空；无历史ARCH或既有图纸 --rationale 
首次计划采用已注册rev1为基线；注册内容及PRD配对未变，无既有图纸或计划需要调整；仅限本配对，未来配对重判；详见docs/milestones-stage3-impact-decision.md --decided-by 
supervisor --capability-ref user:stage3-complete-milestones-and-confirm --at 2026-11-10T02:26:21.6332538+08:00 --write 
| exit=0
48:2026-11-09T18:26:21.970Z | STAGE3_CODES_ANNOTATION (not an invocation) | codist impact record --root . --prd-id 
PRD-0001 --prd-rev 1 --arch-id ARCH-0001 --arch-rev 1 --base arch/ARCH-0001.rev1.md --head arch/ARCH-0001.md --level 
none --summary 棣栨�℃敞鍐岄厤瀵癸紱宸叉敞鍐孉RCH蹇�鐓у埌宸ヤ綔绋跨殑鐪熷疄diff涓虹┖锛涙棤鍘嗗彶ARCH鎴栨棦鏈夊浘绾� --rationale 棣栨�¤�″垝閲囩敤宸叉敞鍐宺ev1涓哄熀绾匡紱娉ㄥ唽鍐呭�瑰強P
RD閰嶅�规湭鍙橈紝鏃犳棦鏈夊浘绾告垨璁″垝闇�瑕佽皟鏁达紱浠呴檺鏈�閰嶅�癸紝鏈�鏉ラ厤瀵归噸鍒わ紱璇﹁�乨ocs/milestones-stage3-impact-decision.md --decided-by 
supervisor --capability-ref user:stage3-complete-milestones-and-confirm --at 2026-11-10T02:26:21.6332538+08:00 --write 
| exit=0 | no E_*
49:2026/11/10 周二  2:26:28.67 | impact check --root . | exit=0
50:2026-11-09T18:26:28.699Z | STAGE3_CODES_ANNOTATION (not an invocation) | codist impact check --root . | exit=0 | no 
E_*
51:2026/11/10 周二  2:26:36.07 | milestones confirm --root . | exit=0
52:2026-11-09T18:26:36.091Z | STAGE3_CODES_ANNOTATION (not an invocation) | codist milestones confirm --root . | 
exit=0 | no E_*
53:2026/11/10 周二  2:26:55.73 | plan --write | exit=0
54:2026-11-09T18:26:55.746Z | STAGE3_CODES_ANNOTATION (not an invocation) | codist plan --write | exit=0 | no E_*
55:2026/11/10 周二  2:27:05.22 | plan --check | exit=0
56:2026-11-09T18:27:05.237Z | STAGE3_CODES_ANNOTATION (not an invocation) | codist plan --check | exit=0 | no E_*
57:鍛ㄤ簩 2026/11/10  2:27:58.37 | next | exit=0
58:鍛ㄤ簩 2026/11/10  2:42:11.38 | next | exit=0
59:鍛ㄤ簩 2026/11/10  2:48:36.86 | evaluate --help | exit=2
62:鍛ㄤ笁 2026/11/11 19:39:44.73 | next | exit=0
63:鍛ㄤ笁 11/11/2026 19:48:27.97 | ledger verify --full | exit=0
64:RUN10B | .\plugins\codist\bin\codist.cmd next | exit=0 | codes=
65:RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list | exit=2 | codes=E_CHECKLIS
T_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLI
ST_MISSING,E_CHECKLIST_MISSING
66:RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list | exit=0 | codes=
67:RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=2 | 
codes=E_PLACEHOLDER_SHAPE,E_CONFIRMATION_MISSING
68:RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=2 | codes=E_CONFIRMATION_STALE
69:RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=0 | codes=
1:{"first_seq":1,"last_hash":"efa676914cb7cd0d7471342267d5ed2833652dc10a3c9e1d052f523d1aec37e8","last_seq":411,"schema"
:"codist/ledger-head@1","segment":"current.jsonl"}
7:E_CONFIRMATION_MISSING /confirmation: 正式校验必须带 confirmation（operator 或 supervisor 代签）
52:1. **未执行任何未来实现或测试代码**：沙箱无�?`src/` �?`tests/`�?6 �?AC case�? 个红灯探针�? 个入�?e2e �?24 �?wiring 负例均未实际运行�?
14:2. `dispatch/RUN11/worker-report.md`、`receipt.md`、`codex-r1.md`、`codex-r2.md`：`STATUS: blocked` 是不�?*如实**（图�?rev1 
已注册、自评审 r1 �?fail 3 条图�?P1），有没有把 P1 抹成 0、把没跑的写成跑过�?16:4. `docs/WORKER.md` �?182�?92 行的 RUN11 复核结论：四条断言（`full` 落账即锁 
rev1、代签须�?capability_ref、干跑记录不得由被派 worker 自写、ADR 两位命名触发 `E_ARCH_STALE` 假阳性）是否都能�?`dispatch/RUN11/` 证据�?`src/codist` 
里找到依据；有没有把"推测"写成"事实"�?22:�?`dispatch/M8/REPAIR-02/R04-review-r1.md`：先�?`P0/P1/P2/P3` 
计数与一句结论，再逐条列证据（文件:行）。发�?把没发生的事写成发生"的一�?P0。最后一句回答：**这批收口事实能否作为 M8 已收口的证据**�?
1:{"actor":{"id":"codist.prd","role":"validator"},



**Checking tests independently**
**Checking M8 history**
codex
**P0=2 / P1=2 / P2=3 / P3=1。结论：M8 已收口有账本和可回放的机器证据；§30 不能原样作为整批验收收据，RUN11 图纸也没有通过评审。**

按只读约束，未创建 `dispatch/M8/REPAIR-02/R04-review-r1.md`，未写账本，未运行测试套件或完整 `closure check`。以下为报告正文；计数仅指本次收口记录的问题，不含 RUN11 已披露的 
3 条图纸 P1。

**发现**
- **P0｜复核结论被提前写成已落盘。** `dispatch/M8/OPS-LOG.md:718` 指向 `R04-review-r1.md` 
并称“见其结论”；核查时该文件不存在，`dispatch/M8/REPAIR-02/R04-review-task.md:22` 是要求生成它的任务书，不是结论。能确认前缀已修，不能用不存在的报告证明“首批 P0/P1 已修完”。
- **P0｜待提交的收口批次列在“本夜新增的提交”中。** `dispatch/M8/OPS-LOG.md:726`、`dispatch/M8/OPS-LOG.md:728` 将收口提交接在三个真实提交之后。核查时 `HEAD` 仍是 
`796473d`，`HEAD` 中没有 `docs/closure/M8.json`，工作区账本已有未提交变更。**seq411 已落账，收口批次尚未提交**；两者不能互代。
- **P1｜误称 seq411 含 `content_digest`。** `dispatch/M8/OPS-LOG.md:717` 把 `b3ee7224…` 归给事件；`ledger/current.jsonl:411` 的 
payload 只有 `milestone_id` 和 `evidence_digest=6dd8caf9…`。`content_digest` 在 `docs/closure/M8.json:5`，由证据条目计算，不覆盖 
teaching 文件字节，也不是“全部收口判据”的哈希。两个摘要各自复算均正确，错的是归属。
- **P1｜“模型是唯一自变量差异”不成立。** `dispatch/M8/OPS-LOG.md:706` 与冻结记录 `dispatch/RUN11/run/00-freeze-run11.txt:4`、worker 自述 
`dispatch/RUN11/worker-report.md:4` 相反：工具、教学和模型都换了，两轮工具树及插件树摘要也均不同。`3→2` 是观测事实，不能据此归因为某一项改动。
- **P2｜干跑规则没有区分操作要求与机器能力。** `docs/WORKER.md:189` 可以要求禁止自写，但 RUN11 不是拿未改的旧记录直接过门：作者更新了旧文件并绑定本稿哈希，且明确不是独立干跑（`dispatch/RUN
11/receipt.md:26`、`dispatch/RUN11/receipt.md:54`）。现有门检查本稿哈希，不验证作者身份（`src/codist/drawing_relations.py:300`）；身份约束是 M9 
待办，不是 M8 已执行的保护。
- **P2｜ADR 诊断有依据，给出的操作建议却不能照做。** 首轮确实出现 rev1 对 rev1 的 `E_ARCH_STALE`，下一行还误称 ARCH 
已升版（`dispatch/RUN11/run/calls/01-list.out.txt:1`）。图纸要求三位 ID，切片按字符串精确查找（`src/codist/drawing_schema.py:76`、`src/codist/dr
awing_schema.py:642`、`src/codist/slice_digest.py:239`）。`docs/WORKER.md:192` 的“按 ARCH 实际命名写”会撞两位 ID 格式门；此次实际过门方式是省略可选 
ADR 订阅（`dispatch/RUN11/codex-r1.md:28`）。
- **P2｜R03B 表格没有区分首评与末评。** `dispatch/M8/OPS-LOG.md:691` 写“fail，4 P1”；4 条是首轮数，末轮是 **fail，2 条 P1、1 条 
P2**（`dispatch/M8/REPAIR-02/R03B/review-r2.md:1`）。后续 R03C 通过属实（`dispatch/M8/REPAIR-02/R03C/review-r1.md:1`）。
- **P3｜记录摘要未在首次出现处标为旧值。** `dispatch/M8/OPS-LOG.md:709` 的 `a1cbfa6d…` 可由旧 seq5 前缀重建，不是虚构；但现行文件摘要是 `96318715…`。第 717 
行才说明更正，建议第 709 行直接标“修正前”。

**逐项核验**
1. **RUN11 记录通过。** `dispatch/RUN11/run.json:2` 的 schema、运行号、带时区时间、沙箱、模型、effort 和 40 位提交号与冻结单及通道回执一致；独立重算工具树 136 文件、插件树 
13 文件，两项 SHA-256 
全值相等（`dispatch/RUN11/run/00-freeze-run11.txt:6`、`dispatch/RUN11/agent-final.md.done.json:2`）。`run5-04` 
前四条事件与源前缀一致，seq4 的 `214263b9…` 同时是 seq5 的 `prev_hash`（`dispatch/RUN11/run/ledger-current.jsonl:4`）。四行均以 `RUN11 |` 
开头，退出码 **2、0、2、0**；首轮 **1+1+2=4**，与原文和摘要一致（`dispatch/RUN11/run/gates.log:1`、`dispatch/RUN11/run/calls/01-list.out.txt:1
`、`dispatch/RUN11/run/first-round.json:2`）。从沙箱图纸机器块及所钉 PRD 重数为 **8 任务、42 步、17 交付物、13 AC、26 case、6 入口、24 
wiring**；去除签名后重算图纸哈希为 `13a1d16d…`，与注册表一致（`E:\codist_run11\drawings\DRW-0001.md:34`、`E:\codist_run11\prd\PRD-0001.rev1.j
son:1`、`dispatch/RUN11/run/REGISTRY.json:1`）。`dispatch/RUN11/run.json:41` 的 **16/16** 份证据逐字节 SHA-256 均匹配，恰有一份 
`gates.log`。
2. **`STATUS: blocked` 如实。** 沙箱 seq5 是 `drawing.validated`，不是激活；r1 判 fail，三条图纸 P1 分别是负例命令失配、18 个夹具缺准备者、T08 无合法改绿路径。r2 
的“新增报告 P1=0”没有覆盖图纸原有 P1。收据明说 26 个 case、8 个红灯探针、6 个入口 e2e、24 条 wiring 负例均未执行，没有把声明写成实跑（`dispatch/RUN11/run/ledger-curren
t.jsonl:5`、`dispatch/RUN11/codex-r1.md:24`、`dispatch/RUN11/codex-r2.md:3`、`dispatch/RUN11/receipt.md:52`、`dispatch/RUN1
1/worker-report.md:14`）。
3. **教学记录通过。** 四组 `lines/changed_lines` 均在对应文档内。`rerun` 的 RUN11、2、记录路径及当前 SHA-256、`baseline=false`、RUN10B、3 均相符；前轮的 3 
还能回到已登记教学记录。唯一债务 `M8-NO-COLDSTART=closed` 属清零闭集，理由是冷启动确已发生，不是图纸已过评审（`docs/teaching/M8.json:4`、`docs/teaching/M8.json:30
`、`docs/teaching/M8.json:43`、`docs/teaching/M7B.json:25`、`src/codist/review_debt.py:185`）。
4. **WORKER 四条中，前两条成立，后两条须按上述 P2 限定。** 成功 `full` 注册后，同 revision 不得改写；`supervisor` 代签必须带非空 `capability_ref`，本次授权确实只限 
rev1，不及 rev2（`src/codist/drawing_schema.py:715`、`src/codist/drawing_schema.py:743`、`dispatch/RUN11/worker-report.md:15`
）。自评审前置是防止锁版的操作要求，不是 `full` 已验证自评审通过。
5. **收口事实通过只读回放。** 主账本哈希链及 HEAD 均止于 seq411 的 `milestone.closed 
M8`（`ledger/current.jsonl:411`、`ledger/HEAD.json:1`）。用投影中保存的执行结果代替命令执行，在内存回放收口判据：**缺口 0，重新生成的 99 条 evidence 
与投影逐条相等**；两种方法复算两个摘要均相符（`docs/closure/M8.json:7`、`docs/closure/M8.json:1530`、`src/codist/closure.py:1043`）。另直接调用只读 
`teaching.closure_gaps` 得 `[]`；仅在内存移除 `rerun` 即得 `E_FIELD_MISSING 
/rerun`，证明该字段确实被读取（`src/codist/closure.py:1046`、`src/codist/teaching.py:389`）。这是对既有收据的回放，**不是本次重新执行 99 条命令**。
6. **§30 指定数字通过。** 全量日志记 **3632 tests、OK、skipped=3、0 failures**；基线旧提交与当前文件实数为 **428→459**；夹具数组实数为 **394**，原始日志为 **6/6 
OK**。门禁 **4 调用、2 非零**，前后轮 **3→2**，以及 **seq411** 均有对应原件（`dispatch/M8/fullsuite-final4.log:455`、`dispatch/M8/fullsuite-fi
nal4.log:457`、`dispatch/M8/REPAIR-02/R02/review-r1.md:5`、`docs/capability-baseline.json:3219`、`dispatch/M8/REPAIR-02/R0
3C/evidence.log:26`、`dispatch/M8/REPAIR-02/R03C/evidence.log:32`、`dispatch/RUN10B/run.json:19`）。

**这批材料中的机器证据能证明 M8 已收口；整批材料不能原样作为无保留的收口证据，也不能作为 RUN11 图纸的开工许可。**
tokens used
93,945
**P0=2 / P1=2 / P2=3 / P3=1。结论：M8 已收口有账本和可回放的机器证据；§30 不能原样作为整批验收收据，RUN11 图纸也没有通过评审。**

按只读约束，未创建 `dispatch/M8/REPAIR-02/R04-review-r1.md`，未写账本，未运行测试套件或完整 `closure check`。以下为报告正文；计数仅指本次收口记录的问题，不含 RUN11 已披露的 3 条图纸 P1。

**发现**
- **P0｜复核结论被提前写成已落盘。** `dispatch/M8/OPS-LOG.md:718` 指向 `R04-review-r1.md` 并称“见其结论”；核查时该文件不存在，`dispatch/M8/REPAIR-02/R04-review-task.md:22` 是要求生成它的任务书，不是结论。能确认前缀已修，不能用不存在的报告证明“首批 P0/P1 已修完”。
- **P0｜待提交的收口批次列在“本夜新增的提交”中。** `dispatch/M8/OPS-LOG.md:726`、`dispatch/M8/OPS-LOG.md:728` 将收口提交接在三个真实提交之后。核查时 `HEAD` 仍是 `796473d`，`HEAD` 中没有 `docs/closure/M8.json`，工作区账本已有未提交变更。**seq411 已落账，收口批次尚未提交**；两者不能互代。
- **P1｜误称 seq411 含 `content_digest`。** `dispatch/M8/OPS-LOG.md:717` 把 `b3ee7224…` 归给事件；`ledger/current.jsonl:411` 的 payload 只有 `milestone_id` 和 `evidence_digest=6dd8caf9…`。`content_digest` 在 `docs/closure/M8.json:5`，由证据条目计算，不覆盖 teaching 文件字节，也不是“全部收口判据”的哈希。两个摘要各自复算均正确，错的是归属。
- **P1｜“模型是唯一自变量差异”不成立。** `dispatch/M8/OPS-LOG.md:706` 与冻结记录 `dispatch/RUN11/run/00-freeze-run11.txt:4`、worker 自述 `dispatch/RUN11/worker-report.md:4` 相反：工具、教学和模型都换了，两轮工具树及插件树摘要也均不同。`3→2` 是观测事实，不能据此归因为某一项改动。
- **P2｜干跑规则没有区分操作要求与机器能力。** `docs/WORKER.md:189` 可以要求禁止自写，但 RUN11 不是拿未改的旧记录直接过门：作者更新了旧文件并绑定本稿哈希，且明确不是独立干跑（`dispatch/RUN11/receipt.md:26`、`dispatch/RUN11/receipt.md:54`）。现有门检查本稿哈希，不验证作者身份（`src/codist/drawing_relations.py:300`）；身份约束是 M9 待办，不是 M8 已执行的保护。
- **P2｜ADR 诊断有依据，给出的操作建议却不能照做。** 首轮确实出现 rev1 对 rev1 的 `E_ARCH_STALE`，下一行还误称 ARCH 已升版（`dispatch/RUN11/run/calls/01-list.out.txt:1`）。图纸要求三位 ID，切片按字符串精确查找（`src/codist/drawing_schema.py:76`、`src/codist/drawing_schema.py:642`、`src/codist/slice_digest.py:239`）。`docs/WORKER.md:192` 的“按 ARCH 实际命名写”会撞两位 ID 格式门；此次实际过门方式是省略可选 ADR 订阅（`dispatch/RUN11/codex-r1.md:28`）。
- **P2｜R03B 表格没有区分首评与末评。** `dispatch/M8/OPS-LOG.md:691` 写“fail，4 P1”；4 条是首轮数，末轮是 **fail，2 条 P1、1 条 P2**（`dispatch/M8/REPAIR-02/R03B/review-r2.md:1`）。后续 R03C 通过属实（`dispatch/M8/REPAIR-02/R03C/review-r1.md:1`）。
- **P3｜记录摘要未在首次出现处标为旧值。** `dispatch/M8/OPS-LOG.md:709` 的 `a1cbfa6d…` 可由旧 seq5 前缀重建，不是虚构；但现行文件摘要是 `96318715…`。第 717 行才说明更正，建议第 709 行直接标“修正前”。

**逐项核验**
1. **RUN11 记录通过。** `dispatch/RUN11/run.json:2` 的 schema、运行号、带时区时间、沙箱、模型、effort 和 40 位提交号与冻结单及通道回执一致；独立重算工具树 136 文件、插件树 13 文件，两项 SHA-256 全值相等（`dispatch/RUN11/run/00-freeze-run11.txt:6`、`dispatch/RUN11/agent-final.md.done.json:2`）。`run5-04` 前四条事件与源前缀一致，seq4 的 `214263b9…` 同时是 seq5 的 `prev_hash`（`dispatch/RUN11/run/ledger-current.jsonl:4`）。四行均以 `RUN11 |` 开头，退出码 **2、0、2、0**；首轮 **1+1+2=4**，与原文和摘要一致（`dispatch/RUN11/run/gates.log:1`、`dispatch/RUN11/run/calls/01-list.out.txt:1`、`dispatch/RUN11/run/first-round.json:2`）。从沙箱图纸机器块及所钉 PRD 重数为 **8 任务、42 步、17 交付物、13 AC、26 case、6 入口、24 wiring**；去除签名后重算图纸哈希为 `13a1d16d…`，与注册表一致（`E:\codist_run11\drawings\DRW-0001.md:34`、`E:\codist_run11\prd\PRD-0001.rev1.json:1`、`dispatch/RUN11/run/REGISTRY.json:1`）。`dispatch/RUN11/run.json:41` 的 **16/16** 份证据逐字节 SHA-256 均匹配，恰有一份 `gates.log`。
2. **`STATUS: blocked` 如实。** 沙箱 seq5 是 `drawing.validated`，不是激活；r1 判 fail，三条图纸 P1 分别是负例命令失配、18 个夹具缺准备者、T08 无合法改绿路径。r2 的“新增报告 P1=0”没有覆盖图纸原有 P1。收据明说 26 个 case、8 个红灯探针、6 个入口 e2e、24 条 wiring 负例均未执行，没有把声明写成实跑（`dispatch/RUN11/run/ledger-current.jsonl:5`、`dispatch/RUN11/codex-r1.md:24`、`dispatch/RUN11/codex-r2.md:3`、`dispatch/RUN11/receipt.md:52`、`dispatch/RUN11/worker-report.md:14`）。
3. **教学记录通过。** 四组 `lines/changed_lines` 均在对应文档内。`rerun` 的 RUN11、2、记录路径及当前 SHA-256、`baseline=false`、RUN10B、3 均相符；前轮的 3 还能回到已登记教学记录。唯一债务 `M8-NO-COLDSTART=closed` 属清零闭集，理由是冷启动确已发生，不是图纸已过评审（`docs/teaching/M8.json:4`、`docs/teaching/M8.json:30`、`docs/teaching/M8.json:43`、`docs/teaching/M7B.json:25`、`src/codist/review_debt.py:185`）。
4. **WORKER 四条中，前两条成立，后两条须按上述 P2 限定。** 成功 `full` 注册后，同 revision 不得改写；`supervisor` 代签必须带非空 `capability_ref`，本次授权确实只限 rev1，不及 rev2（`src/codist/drawing_schema.py:715`、`src/codist/drawing_schema.py:743`、`dispatch/RUN11/worker-report.md:15`）。自评审前置是防止锁版的操作要求，不是 `full` 已验证自评审通过。
5. **收口事实通过只读回放。** 主账本哈希链及 HEAD 均止于 seq411 的 `milestone.closed M8`（`ledger/current.jsonl:411`、`ledger/HEAD.json:1`）。用投影中保存的执行结果代替命令执行，在内存回放收口判据：**缺口 0，重新生成的 99 条 evidence 与投影逐条相等**；两种方法复算两个摘要均相符（`docs/closure/M8.json:7`、`docs/closure/M8.json:1530`、`src/codist/closure.py:1043`）。另直接调用只读 `teaching.closure_gaps` 得 `[]`；仅在内存移除 `rerun` 即得 `E_FIELD_MISSING /rerun`，证明该字段确实被读取（`src/codist/closure.py:1046`、`src/codist/teaching.py:389`）。这是对既有收据的回放，**不是本次重新执行 99 条命令**。
6. **§30 指定数字通过。** 全量日志记 **3632 tests、OK、skipped=3、0 failures**；基线旧提交与当前文件实数为 **428→459**；夹具数组实数为 **394**，原始日志为 **6/6 OK**。门禁 **4 调用、2 非零**，前后轮 **3→2**，以及 **seq411** 均有对应原件（`dispatch/M8/fullsuite-final4.log:455`、`dispatch/M8/fullsuite-final4.log:457`、`dispatch/M8/REPAIR-02/R02/review-r1.md:5`、`docs/capability-baseline.json:3219`、`dispatch/M8/REPAIR-02/R03C/evidence.log:26`、`dispatch/M8/REPAIR-02/R03C/evidence.log:32`、`dispatch/RUN10B/run.json:19`）。

**这批材料中的机器证据能证明 M8 已收口；整批材料不能原样作为无保留的收口证据，也不能作为 RUN11 图纸的开工许可。**
