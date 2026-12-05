# DRW-0023 M8a：worker 工具化

> 本图只覆盖 M8 的 **worker 工具化**一半：配置与通道、worker 标准入口、执行期可见性、
> 完工通知接缝、账本 L1/L2 投影与延迟恢复提示。
> **M8b（评审报告与三透镜、code-bundle、骨架与教学卡）等本图完工后另出**，本图不登记那部分模块。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M8 |
| 需求 | `REQ-160`/`161`/`162`/`163`/`164`/`165`/`167`/`168`（8 条） |
| 验收 | `AC-186`/`187`/`188`/`189`/`190`/`191`/`193`/`194`（8 条，与需求一一对应） |
| PRD | PRD-0001 rev37 |
| ARCH | ARCH-0001 rev29（8 个模块在 rev29 里是 `planned`，本图落地后转 `existing` 由 rev30 一次做） |

## 2. 模块与任务

| 任务 | 模块 | 层 | 需求 / AC |
|---|---|---|---|
| T01 | `agents_config` + `config` | io / cli | REQ-167 / AC-193 |
| T02 | `channel_adapter` | io | REQ-168 / AC-194 |
| T03 | `worker_status` | io | REQ-162 / AC-188 |
| T04 | `worker_notifier` | io | REQ-163 / AC-189 |
| T05 | `worker` | cli | REQ-160 / AC-186、REQ-161 / AC-187 |
| T06 | `ledger_view` | service | REQ-164 / AC-190 |
| T07 | `deferred_resume` | domain | REQ-165 / AC-191 |

顺序理由：配置面先成立（T01），通道才能读同一份 `agents.json`（T02）；`status`/`notifier` 是执行期的两个
输出面（T03/T04），`worker` 入口在它们之上编排（T05）；只读投影与恢复提示不依赖执行面，放最后（T06/T07）。

## 3. 三条硬边界

1. **不设允许写集**：`worker` 只对**禁止写集**取快照并在收尾逐项核查；新增模块、拆业务代码、
   补测试夹具都不受路径白名单限制（AC-187）。
2. **通知只是接缝**：终态信封落 `run/inbox/<run_id>.done.json` 并经 `SupervisorNotifier` 交付；
   **不自动唤醒督导 tick、不触发下一棒派工**（那是 M9 的 `REQ-169` 与督导 tick）。
3. **L1/L2 只读**：`ledger_view` 不写任何事件；L2 无活跃事项时**完全缺席**（0 Token），
   `L3`/`L4` 不在本图（M9）。

## 4. 机器块

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-0023",
  "revision": 1,
  "milestone": "M8",
  "title": "M8a：worker 工具化（配置、通道、入口、状态与通知、账本 L1/L2、延迟恢复）",
  "prd": {
    "id": "PRD-0001",
    "rev": 37,
    "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
  },
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 29,
      "hash": "c889055e3ec3bfc0d5ed3d3baedf12989543ab2a4fc4c84618fb9a19b49d62d3"
    },
    "layers": [
      {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": [
          "service",
          "io",
          "cli",
          "adapter",
          "agent"
        ]
      },
      {
        "id": "service",
        "may_depend_on": [
          "domain",
          "io"
        ],
        "must_not_depend_on": [
          "cli",
          "adapter",
          "agent"
        ]
      },
      {
        "id": "io",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "service",
          "cli",
          "adapter",
          "agent"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "service",
          "domain",
          "io"
        ],
        "must_not_depend_on": [
          "adapter",
          "agent"
        ]
      }
    ],
    "modules": [
      {
        "id": "agents_config",
        "layer": "io",
        "path_prefix": "src/codist/agents_config.py",
        "responsibility": "agents.json 的唯一读写面：全局 ~/.codist 与项目 .codist 覆写合并、defaults 1–5 组继承、max_self_review_rounds 校验（默认 3、0 与负数拒）、旧布局只读兼容、config_digest 脱敏",
        "change_reason": "M8：配置从 reviewers.json/worker/*.json 三分裂收敛到 agents.json 一处，旧文件只读兼容"
      },
      {
        "id": "config",
        "layer": "cli",
        "path_prefix": "src/codist/config.py",
        "responsibility": "`python -m codist.config` 的读/写/校验/连通探针子命令；默认 project=current 解析为项目根而非启动目录",
        "change_reason": "M8：把配置面做成可命令行检查的入口，避免 worker 与评审各自解析配置"
      },
      {
        "id": "channel_adapter",
        "layer": "io",
        "path_prefix": "src/codist/channel_adapter.py",
        "responsibility": "薄通道协议 probe(group)->ProbeResult 与 execute(group,request)->ExecResult；agy/codex/dsh 原生装配 + 离线 fake；custom-cli 六占位符、shell=False；按 priority 串行探针与 15m/1h/3h 退避；共用进程基座管 EOF、流式落盘与超时进程树回收",
        "change_reason": "M8：通道各写各的配方、探针与退避散落在 dispatch 里，收敛成一层薄协议"
      },
      {
        "id": "worker_status",
        "layer": "io",
        "path_prefix": "src/codist/worker_status.py",
        "responsibility": "run 执行期把通道输出流实时追加落盘，按阶段与流增量原子更新极小 status.json（run_id/task_id/worker_type/channel/model/phase/self_review_round/started_at/updated_at/stream_bytes/last_activity）",
        "change_reason": "M8：worker 执行过程此前完全不可见，只能等回执；status 只做 io，不做判定"
      },
      {
        "id": "worker_notifier",
        "layer": "io",
        "path_prefix": "src/codist/worker_notifier.py",
        "responsibility": "七种终态原子写 run/inbox/<run_id>.done.json（终态分类、耗时、收据与报告路径、建议督导动作），经窄接口 SupervisorNotifier 交付同一信封；默认为文件信箱，可选本地命令回调，未配置为空操作且不阻塞",
        "change_reason": "M8：终态只靠 worker 自己在回执里写，督导没有可靠到达通知；通知接缝独立成 io 模块"
      },
      {
        "id": "worker",
        "layer": "cli",
        "path_prefix": "src/codist/worker.py",
        "responsibility": "`python -m codist.worker run|status|watch` 标准入口：依 codist.next 三轴与任务（含 kind:align）组装四类最小权威依据；派发前只对禁止写集取快照、收尾逐项核查并留痕；不设任何允许写集",
        "change_reason": "M8：督导手写一次性派发脚本、上下文靠人工裁剪、越权只能事后发现"
      },
      {
        "id": "ledger_view",
        "layer": "service",
        "path_prefix": "src/codist/ledger_view.py",
        "responsibility": "ledger view --tier 1|2 只读投影：L1 默认随派发内联（目标≤1KB，含自审上限与当前轮次），L2 无活跃事项时完全缺席、有则滚动聚合 override/grant/waiver、deferred 恢复提示、未结 note 与上轮失败摘要；删缓存重算逐字节一致",
        "change_reason": "M8：账本只有整本读取面，worker 拿不到紧凑当前态，只能整扫事件"
      },
      {
        "id": "deferred_resume",
        "layer": "domain",
        "path_prefix": "src/codist/deferred_resume.py",
        "responsibility": "跳过任务的 deferred 增可选 resume_after（依赖任务 id）：未验收只显示暂缓事实、不发恢复提示；依赖一经 accepted 立即高亮待恢复原任务；恢复或过期后从 L2 滚出；未填的既有记录保持原行为",
        "change_reason": "M8：暂缓任务靠人记，恢复时机没有任何可机检的提示来源"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "service",
        "reason": "纯判定层不得编排服务层"
      },
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯判定层不得依赖入口"
      },
      {
        "from": "service",
        "to": "cli",
        "reason": "服务层不得依赖入口"
      },
      {
        "from": "io",
        "to": "service",
        "reason": "io 层不得反向编排服务层"
      },
      {
        "from": "io",
        "to": "cli",
        "reason": "io 层不得依赖入口"
      }
    ],
    "ceilings": {
      "file_lines": 900,
      "method_lines": 150,
      "type_members": 24
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "api",
        "created_by": "T01",
        "invoke": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.config validate --help",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m codist.config validate --help",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "api",
        "created_by": "T02",
        "invoke": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-04",
        "kind": "api",
        "created_by": "T03",
        "invoke": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-05",
        "kind": "api",
        "created_by": "T04",
        "invoke": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.worker run --help",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m codist.worker run --help",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-07",
        "kind": "api",
        "created_by": "T06",
        "invoke": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-08",
        "kind": "api",
        "created_by": "T07",
        "invoke": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "agents_config#resolve",
        "negative_case": "agents_config.resolve 收到违反 1–5 组约束的 defaults、max_self_review_rounds=0 或负数时返回 E_FIELD_OUT_OF_RANGE，不静默取默认",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-02",
        "to": "config#main",
        "negative_case": "config validate 读到非法 agents.json 时返回 E_FIELD_OUT_OF_RANGE，且不写任何文件",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_cli_project_root_and_probe",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-03",
        "from": "entrypoint:EP-03",
        "to": "channel_adapter#execute",
        "negative_case": "custom-cli 模板出现六个合法占位符之外的 {input} 时返回 E_FIELD_OUT_OF_RANGE，不下发命令",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_backoff_without_channel",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-04",
        "from": "entrypoint:EP-04",
        "to": "worker_status#write_status",
        "negative_case": "status.json 的 phase 不在闭集内时返回 E_FIELD_OUT_OF_RANGE，不写半份文件",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-05",
        "to": "worker_notifier#deliver",
        "negative_case": "终态不在七种闭集内时返回 E_FIELD_OUT_OF_RANGE，且不写 inbox 信封",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_no_callback_does_not_block",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-06",
        "to": "worker#main",
        "negative_case": "worker run 的 stage 由工具给，worker 自报不符时返回 E_FIELD_OUT_OF_RANGE 且不写 dispatch.started",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_route_mismatch_blocks_started",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-07",
        "to": "ledger_view#build_tier",
        "negative_case": "ledger view --tier 收到 1|2 之外的取值时返回 E_FIELD_OUT_OF_RANGE，不读 L3/L4",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-08",
        "from": "entrypoint:EP-08",
        "to": "deferred_resume#resume_hint",
        "negative_case": "resume_after 指向不存在的任务 id 时返回 E_FIELD_OUT_OF_RANGE，不生成恢复提示",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint",
          "expect_exit": 0,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      }
    ]
  },
  "entry": "T01",
  "scope": {
    "req_refs": [
      "REQ-160",
      "REQ-161",
      "REQ-162",
      "REQ-163",
      "REQ-164",
      "REQ-165",
      "REQ-167",
      "REQ-168"
    ],
    "ac_refs": [
      "AC-193",
      "AC-194",
      "AC-188",
      "AC-189",
      "AC-186",
      "AC-190",
      "AC-191"
    ]
  },
  "forbidden": [
    "prd/**",
    "arch/ARCH-0001*.md",
    "drawings/DRW-*.md",
    "ledger/**",
    "reviews/**",
    "docs/prd-contract-baseline.json",
    "review_debt.py",
    "arch_ratchet.py",
    "closure_model.py",
    "portability.py"
  ],
  "handover": [
    {
      "module": "agents_config",
      "to_drawing": "DRW-0023",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0023/T01/prompt.md"
    },
    {
      "module": "config",
      "to_drawing": "DRW-0023",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0023/T01/prompt.md"
    },
    {
      "module": "channel_adapter",
      "to_drawing": "DRW-0023",
      "to_task": "T02",
      "capability_ref": "dispatch/DRW-0023/T02/prompt.md"
    },
    {
      "module": "worker_status",
      "to_drawing": "DRW-0023",
      "to_task": "T03",
      "capability_ref": "dispatch/DRW-0023/T03/prompt.md"
    },
    {
      "module": "worker_notifier",
      "to_drawing": "DRW-0023",
      "to_task": "T04",
      "capability_ref": "dispatch/DRW-0023/T04/prompt.md"
    },
    {
      "module": "worker",
      "to_drawing": "DRW-0023",
      "to_task": "T05",
      "capability_ref": "dispatch/DRW-0023/T05/prompt.md"
    },
    {
      "module": "ledger_view",
      "to_drawing": "DRW-0023",
      "to_task": "T06",
      "capability_ref": "dispatch/DRW-0023/T06/prompt.md"
    },
    {
      "module": "deferred_resume",
      "to_drawing": "DRW-0023",
      "to_task": "T07",
      "capability_ref": "dispatch/DRW-0023/T07/prompt.md"
    }
  ],
  "tasks": [
    {
      "task_id": "T01",
      "title": "agents_config, config：落地 AC-193, AC-193",
      "kind": "build",
      "depends_on": [],
      "order_reason": "agents_config, config 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-193 的 red 探针：agents_config, config 尚未存在",
          "intent": "red",
          "expect": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/agents_config.py 并接到 EP-01 上",
          "intent": "green",
          "expect": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 agents_config, config 就改 AC-193, AC-193 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-193, AC-193 的机检条款全部成立：agents_config, config 按职责落盘，入口 EP-01 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/agents_config.py",
          "shape": "agents_config, config：agents.json 的唯一读写面：全局 ~/.codist 与项目 .codist 覆写合并、defaults 1–5 组继承、max_self_review_rounds 校验（默认 3、0 与负数拒）、旧布局只读兼容、config_digest 脱敏",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-193"
            },
            {
              "id": "AC-193"
            }
          ],
          "infrastructure": {
            "owner": "agents_config",
            "reason": "T01 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-01",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-167",
          "REQ-167"
        ],
        "ac_refs": [
          "AC-193",
          "AC-193"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "agents_config#resolve"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/agents_config.py",
            "reason": "T01 新建 agents_config"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "agents_config 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "channel_adapter：落地 AC-194",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "channel_adapter 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-194 的 red 探针：channel_adapter 尚未存在",
          "intent": "red",
          "expect": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/channel_adapter.py 并接到 EP-03 上",
          "intent": "green",
          "expect": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 channel_adapter 就改 AC-194 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-194 的机检条款全部成立：channel_adapter 按职责落盘，入口 EP-03 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/channel_adapter.py",
          "shape": "channel_adapter：薄通道协议 probe(group)->ProbeResult 与 execute(group,request)->ExecResult；agy/codex/dsh 原生装配 + 离线 fake；custom-cli 六占位符、shell=False；按 priority 串行探针与 15m/1h/3h 退避；共用进程",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-194"
            }
          ],
          "infrastructure": {
            "owner": "channel_adapter",
            "reason": "T02 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-03",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-168"
        ],
        "ac_refs": [
          "AC-194"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "channel_adapter#resolve"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/channel_adapter.py",
            "reason": "T02 新建 channel_adapter"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "channel_adapter 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "worker_status：落地 AC-188",
      "kind": "build",
      "depends_on": [
        "T02"
      ],
      "order_reason": "worker_status 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-188 的 red 探针：worker_status 尚未存在",
          "intent": "red",
          "expect": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/worker_status.py 并接到 EP-04 上",
          "intent": "green",
          "expect": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 worker_status 就改 AC-188 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-188 的机检条款全部成立：worker_status 按职责落盘，入口 EP-04 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/worker_status.py",
          "shape": "worker_status：run 执行期把通道输出流实时追加落盘，按阶段与流增量原子更新极小 status.json（run_id/task_id/worker_type/channel/model/phase/self_review_round/started_at/updated_at/stream_bytes/last_activity）",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-188"
            }
          ],
          "infrastructure": {
            "owner": "worker_status",
            "reason": "T03 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-04",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-162"
        ],
        "ac_refs": [
          "AC-188"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "worker_status#resolve"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/worker_status.py",
            "reason": "T03 新建 worker_status"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "worker_status 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "worker_notifier：落地 AC-189",
      "kind": "build",
      "depends_on": [
        "T03"
      ],
      "order_reason": "worker_notifier 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-189 的 red 探针：worker_notifier 尚未存在",
          "intent": "red",
          "expect": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/worker_notifier.py 并接到 EP-05 上",
          "intent": "green",
          "expect": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 worker_notifier 就改 AC-189 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-189 的机检条款全部成立：worker_notifier 按职责落盘，入口 EP-05 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/worker_notifier.py",
          "shape": "worker_notifier：七种终态原子写 run/inbox/<run_id>.done.json（终态分类、耗时、收据与报告路径、建议督导动作），经窄接口 SupervisorNotifier 交付同一信封；默认为文件信箱，可选本地命令回调，未配置为空操作且不阻塞",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-189"
            }
          ],
          "infrastructure": {
            "owner": "worker_notifier",
            "reason": "T04 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-05",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-163"
        ],
        "ac_refs": [
          "AC-189"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "worker_notifier#resolve"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/worker_notifier.py",
            "reason": "T04 新建 worker_notifier"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "worker_notifier 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "worker：落地 AC-186",
      "kind": "build",
      "depends_on": [
        "T04"
      ],
      "order_reason": "worker 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-186 的 red 探针：worker 尚未存在",
          "intent": "red",
          "expect": "{python} -m codist.worker run --help 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.worker run --help",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/worker.py 并接到 EP-06 上",
          "intent": "green",
          "expect": "{python} -m codist.worker run --help 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.worker run --help",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 worker 就改 AC-186 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-186 的机检条款全部成立：worker 按职责落盘，入口 EP-06 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/worker.py",
          "shape": "worker：`python -m codist.worker run|status|watch` 标准入口：依 codist.next 三轴与任务（含 kind:align）组装四类最小权威依据；派发前只对禁止写集取快照、收尾逐项核查并留痕；不设任何允许写集",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-186"
            }
          ],
          "infrastructure": {
            "owner": "worker",
            "reason": "T05 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-06",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-160"
        ],
        "ac_refs": [
          "AC-186"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "worker#main"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/worker.py",
            "reason": "T05 新建 worker"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "worker 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    },
    {
      "task_id": "T06",
      "title": "ledger_view：落地 AC-190",
      "kind": "build",
      "depends_on": [
        "T05"
      ],
      "order_reason": "ledger_view 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-190 的 red 探针：ledger_view 尚未存在",
          "intent": "red",
          "expect": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/ledger_view.py 并接到 EP-07 上",
          "intent": "green",
          "expect": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 ledger_view 就改 AC-190 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-190 的机检条款全部成立：ledger_view 按职责落盘，入口 EP-07 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/ledger_view.py",
          "shape": "ledger_view：ledger view --tier 1|2 只读投影：L1 默认随派发内联（目标≤1KB，含自审上限与当前轮次），L2 无活跃事项时完全缺席、有则滚动聚合 override/grant/waiver、deferred 恢复提示、未结 note 与上轮失败摘要；删缓存重算逐字节一致",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-190"
            }
          ],
          "infrastructure": {
            "owner": "ledger_view",
            "reason": "T06 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-07",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-164"
        ],
        "ac_refs": [
          "AC-190"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "ledger_view#resolve"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/ledger_view.py",
            "reason": "T06 新建 ledger_view"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "ledger_view 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    },
    {
      "task_id": "T07",
      "title": "deferred_resume：落地 AC-191",
      "kind": "build",
      "depends_on": [
        "T06"
      ],
      "order_reason": "deferred_resume 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
      "prerequisite": [
        "prd_registered(PRD-0001,37)",
        "arch_registered(ARCH-0001,29)"
      ],
      "steps": [
        {
          "n": 1,
          "do": "写 AC-191 的 red 探针：deferred_resume 尚未存在",
          "intent": "red",
          "expect": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume 因模块缺失而失败",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
            "expect_exit": 1
          }
        },
        {
          "n": 2,
          "do": "实现 src/codist/deferred_resume.py 并接到 EP-08 上",
          "intent": "green",
          "expect": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume 通过且逐字节可复现",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "未实现 deferred_resume 就改 AC-191 相关既有模块",
          "把允许写集写进派工合同或沙箱"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-191 的机检条款全部成立：deferred_resume 按职责落盘，入口 EP-08 可跑，负例返回 E_FIELD_OUT_OF_RANGE"
        }
      ],
      "must_not": [
        "不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
        "不得为通过检查而放宽任何既有校验器",
        "不得把配置或阈值硬编码在模块常量里"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/deferred_resume.py",
          "shape": "deferred_resume：跳过任务的 deferred 增可选 resume_after（依赖任务 id）：未验收只显示暂缓事实、不发恢复提示；依赖一经 accepted 立即高亮待恢复原任务；恢复或过期后从 L2 滚出；未填的既有记录保持原行为",
          "req_refs": [
            {
              "id": "PRD-0001",
              "rev": 37,
              "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
            },
            {
              "id": "AC-191"
            }
          ],
          "infrastructure": {
            "owner": "deferred_resume",
            "reason": "T07 新建的 M8a 模块"
          },
          "produces": [
            {
              "symbol": "EP-08",
              "kind": "entrypoint"
            }
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 37,
          "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"
        },
        "req_refs": [
          "REQ-165"
        ],
        "ac_refs": [
          "AC-191"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "deferred_resume#resolve"
        ],
        "owners": [],
        "writes": [],
        "modified": [],
        "created": [
          {
            "path": "src/codist/deferred_resume.py",
            "reason": "T07 新建 deferred_resume"
          }
        ],
        "contracts": [],
        "time": {
          "clock": "deferred_resume 的时钟由调用方注入 today/now，不读系统墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "注入时刻与事件 at 比较"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "注入时钟",
          "input_hash": "输入按 canonical 逐字节哈希"
        },
        "error_taxonomy": [
          "business_reject",
          "input_error"
        ]
      }
    }
  ],
  "confirmation": {
    "by": "supervisor",
    "at": "2026-11-23T13:10:00+08:00",
    "capability_ref": "operator@2026-11-23T01:45+08:00:M8-NIGHT-AUTOSIGN",
    "drawing_hash": "bd8fe035cd0b94291f8416d4fca971dc7fe4ccea5c7af14004feeccdaf4a5162"
  }
}
```
