# DRW-0004 图生命周期

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-0004",
  "revision": 6,
  "title": "DRW-0004 图生命周期",
  "milestone": "M2",
  "prd": {
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
    "id": "PRD-0001",
    "rev": 33
  },
  "scope": {
    "req_refs": [
      "REQ-39",
      "REQ-73",
      "REQ-74",
      "REQ-75"
    ],
    "ac_refs": [
      "AC-55",
      "AC-92",
      "AC-93",
      "AC-94"
    ]
  },
  "entry": "T01",
  "architecture": {
    "layers": [
      {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": [
          "service",
          "io",
          "cli"
        ]
      },
      {
        "id": "service",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "io",
          "cli"
        ]
      },
      {
        "id": "io",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "service",
          "cli"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "service",
          "domain",
          "io"
        ],
        "must_not_depend_on": []
      }
    ],
    "modules": [
      {
        "id": "plan_model",
        "layer": "domain",
        "path_prefix": "src/codist/plan_model.py",
        "responsibility": "任务状态 fold 与跨图任务号",
        "change_reason": "REQ-73 任务终态"
      },
      {
        "id": "drawing",
        "layer": "cli",
        "path_prefix": "src/codist/drawing.py",
        "responsibility": "图级收口/冻结/重开入口",
        "change_reason": "REQ-73/74"
      },
      {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "drawing.closed/reopened 事件与能力表",
        "change_reason": "REQ-73/74 新事件"
      },
      {
        "id": "drawing_codes",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_codes.py",
        "responsibility": "冻结/重开错误码与 fix",
        "change_reason": "REQ-73/74 新码"
      },
      {
        "id": "prd",
        "layer": "cli",
        "path_prefix": "src/codist/prd.py",
        "responsibility": "PRD 入口的 expect_code",
        "change_reason": "REQ-75"
      },
      {
        "id": "milestones",
        "layer": "service",
        "path_prefix": "src/codist/milestones.py",
        "responsibility": "里程碑入口的 expect_code",
        "change_reason": "REQ-75"
      },
      {
        "id": "plan",
        "layer": "cli",
        "path_prefix": "src/codist/plan.py",
        "responsibility": "plan 入口的 expect_code",
        "change_reason": "REQ-75"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "io",
        "reason": "纯函数层不得触碰文件系统"
      },
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯函数层不得依赖入口"
      },
      {
        "from": "io",
        "to": "cli",
        "reason": "存储层不得依赖入口"
      }
    ],
    "ceilings": {
      "file_lines": 400,
      "method_lines": 60,
      "type_members": 15
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "resolution_by": "T01"
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.prd check prd/PRD-0001.md [--strict]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.milestones check docs/MILESTONES.draft.md [--json]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.plan --stdout",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.plan --stdout",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.milestones check",
        "auth": "none",
        "limits": {
          "timeout_s": 300
        },
        "e2e": {
          "cmd": "{python} -m codist.milestones check",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
        "auth": "operator",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle",
        "auth": "operator",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "drawing#main",
        "negative_case": "缺 PRD 的 root 上 check 退 2 并报 E_TRACE_UNKNOWN；同一条命令同时证明 EP-01→drawing#main 与 drawing#main→plan_model#load_prd 两段",
        "e2e": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md --root tests/fixtures/close-cycle",
          "expect_exit": 2,
          "error_code": "E_TRACE_UNKNOWN"
        }
      },
      {
        "id": "W-02",
        "from": "drawing#main",
        "to": "ledger_core#validate_payload",
        "negative_case": "drawing.closed/reopened 的 payload 必须过账本 payload 门；缺字段时 validate_payload 拒收并点名缺失键",
        "e2e": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_event_payload_shapes.PerTypeShapeTest.test_missing_required_key_code_is_segment_tampered",
          "expect_exit": 0,
          "error_code": "E_SEGMENT_TAMPERED"
        }
      },
      {
        "id": "W-03",
        "from": "drawing#main",
        "to": "drawing_codes#Code",
        "negative_case": "重开后加 build 任务必须由 E_REOPEN_TASK_KIND 拒绝，拒绝带码与 fix，不是自由文本",
        "e2e": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_reopen.ReopenBoundaryTest.test_reopened_drawing_rejects_a_new_build_task",
          "expect_exit": 0,
          "error_code": "E_REOPEN_TASK_KIND"
        }
      },
      {
        "id": "W-04",
        "from": "drawing#main",
        "to": "plan_model#load_prd",
        "negative_case": "读不到 prd/PRD-0001.md 时 drawing check 退 2 并报 E_TRACE_UNKNOWN，证明 drawing 的 PRD 载入段真实可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md --root tests/fixtures/close-cycle",
          "expect_exit": 2,
          "error_code": "E_TRACE_UNKNOWN"
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-02",
        "to": "prd#main",
        "negative_case": "半账本上 prd check 退 2、stderr 首行 E_SEGMENT_TAMPERED，且不改写产物",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_cli_exit.CliExitTest.test_half_ledger_commands_have_coded_refusal",
          "expect_exit": 0,
          "error_code": "E_SEGMENT_TAMPERED"
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-03",
        "to": "milestones#main",
        "negative_case": "半账本上 milestones confirm/check 退 2、stderr 首行 E_SEGMENT_TAMPERED，不写新产物",
        "e2e": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_milestones_confirm.CheckCommandTest.test_half_ledger_is_a_coded_refusal",
          "expect_exit": 0,
          "error_code": "E_SEGMENT_TAMPERED"
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-04",
        "to": "plan#main",
        "negative_case": "PROGRESS.md 带 BOM 时 plan --check 退 2、首行 E_DOC_BOM，坏编码不被当成未过期",
        "e2e": {
          "cmd": "{python} -m codist.plan --stdout",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_plan_report.CodeFenceProbe.test_c2_bom_is_rejected_with_e_doc_bom",
          "expect_exit": 0,
          "error_code": "E_DOC_BOM"
        }
      },
      {
        "id": "W-08",
        "from": "entrypoint:EP-06",
        "to": "drawing#close_drawing",
        "negative_case": "对未注册/已被改写的块收口退 2 并报 E_SCOPE_FROZEN，账本不落事件",
        "e2e": {
          "cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_close_cli.CloseCliTest.test_close_unregistered_drawing_exits_two_with_code",
          "expect_exit": 0,
          "error_code": "E_SCOPE_FROZEN"
        }
      },
      {
        "id": "W-09",
        "from": "entrypoint:EP-07",
        "to": "drawing#reopen_drawing",
        "negative_case": "未收口/未匹配 revision 的图重开退 2 并报 E_SCOPE_FROZEN，不写 drawing.reopened",
        "e2e": {
          "cmd": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_close_cli.ReopenCliTest.test_reopen_requires_closed_state_and_exits_two",
          "expect_exit": 0,
          "error_code": "E_SCOPE_FROZEN"
        }
      },
      {
        "id": "W-10",
        "from": "entrypoint:EP-05",
        "to": "milestones#main",
        "negative_case": "milestones check 必须读账本取上游 pin；半账本退 2、首行 E_SEGMENT_TAMPERED，不绕过账本看工作稿",
        "e2e": {
          "cmd": "{python} -m codist.milestones check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_cli_exit.CliExitTest.test_milestones_check_reads_the_registered_pin",
          "expect_exit": 0,
          "error_code": "E_SEGMENT_TAMPERED"
        }
      }
    ],
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 19,
      "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"
    }
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "任务终态 fold 与跨图任务号",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,33)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/plan_model.py",
          "shape": "按 drawing_id+task_id 读事件；task_state 从 pending 到 accepted 可重放",
          "req_refs": [
            "REQ-73"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 修改既有 plan_model（任务终态 fold），不新建模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_ownership.py",
          "shape": "同一模块两图声明且无移交 → E_OWNER_DUPLICATE",
          "req_refs": [
            "REQ-73"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "既有属主冲突回归测试，T01 只复跑"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 退出 0"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-06",
          "assert": "C-06 退出 0：AC-92 指定测试（收口/冻结）"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-15",
          "assert": "C-15 退出 0：无移交的双声明仍报 E_OWNER_DUPLICATE"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-16",
          "assert": "C-16 退出 0：移交改变属主、收口后新 revision 被 E_SCOPE_FROZEN 拒绝"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "do": "fold 与跨图任务号",
          "intent": "green",
          "expect": "C-01 退出 0：tests.test_task_state_fold 断言 accepted 终态可重放且同号任务按 drawing_id 区分",
          "action": "fold 与跨图任务号",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_task_state_fold",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "do": "执行 AC-92 的验收命令：收口任务未完成即声明移交被拒、收口后冻结",
          "intent": "green",
          "expect": "C-06 退出 0：tests.test_drawing_lifecycle 的 test_close_then_reopen、test_closed_drawing_rejects_new_revision、test_closed_drawing_rejects_dispatch_before_runner 与 test_legacy_accepted_without_drawing_id_allows_close 断言收口、冻结、拒派工与旧格式受理",
          "action": "执行 AC-92 的验收命令：收口任务未完成即声明移交被拒、收口后冻结",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "do": "补重复属主断言：同一模块两图声明且无移交仍报 E_OWNER_DUPLICATE",
          "intent": "green",
          "expect": "C-15 退出 0：tests.test_ownership 的 test_cross_drawing_duplicate_module_without_handover_is_a_conflict 断言 E_OWNER_DUPLICATE",
          "action": "补重复属主断言：同一模块两图声明且无移交仍报 E_OWNER_DUPLICATE",
          "run": {
            "id": "C-15",
            "cmd": "{python} -m unittest tests.test_ownership",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "do": "补移交/属主变化与收口后拒派工的真断言：收口任务未受理不能收口/移交、收口后 dispatch.once 拒派工、承接图注册后属主改指",
          "intent": "green",
          "expect": "C-16 退出 0：ac92_probe 断言收口任务未受理时 close 被拒且 owner_of 仍判 E_OWNER_DUPLICATE、补 task.accepted（含旧格式无 drawing_id）后 handover 生效、收口后 dispatch.once 退 E_SCOPE_FROZEN 且 runner 未跑/无 dispatch.requested、改源码常量前后 owner_of 不变",
          "action": "补移交/属主变化与收口后拒派工的真断言：收口任务未受理不能收口/移交、收口后 dispatch.once 拒派工、承接图注册后属主改指",
          "run": {
            "id": "C-16",
            "cmd": "{python} -m unittest discover -s dispatch/A1-DRW-0004/tools -t dispatch/A1-DRW-0004/tools -p ac92_probe.py",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-06",
          "C-15",
          "C-16"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
          "id": "PRD-0001",
          "rev": 33
        },
        "req_refs": [
          "REQ-73"
        ],
        "ac_refs": [
          "AC-92"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "plan_model#load_prd"
        ],
        "created": [
          {
            "path": "tests/test_task_state_fold.py",
            "reason": "模块测试按前缀派生"
          },
          {
            "path": "tests/test_drawing_lifecycle.py",
            "reason": "AC-92 收据由 T01 与 T03 共用"
          }
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "图级收口、冻结与重开",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,33)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/drawing.py",
          "shape": "收口事件 drawing.closed（reason/scope/capability_ref/写权去向）；收口后拒派工；close/reopen 子命令；重开只加 repair/fix-only 且需 reason/批准人/capability_ref/范围",
          "req_refs": [
            "REQ-73",
            "REQ-74",
            "REQ-39"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 修改既有 drawing 入口，不新建模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/ledger_core.py",
          "shape": "drawing.closed/reopened 事件闭集与能力表",
          "req_refs": [
            "REQ-73",
            "REQ-74"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 修改既有 ledger_core 的事件闭集与能力表"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/drawing_codes.py",
          "shape": "冻结/重开错误码与 fix",
          "req_refs": [
            "REQ-73",
            "REQ-74"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 修改既有 drawing_codes 的码表与 fix"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_drawing_reopen.py",
          "shape": "重开边界：build 拒、repair/fix-only 过、已受理不可改、写权回收",
          "req_refs": [
            "REQ-74"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "既有重开边界回归测试，T03 只复跑"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_drawing_close_cli.py",
          "shape": "close/reopen CLI 的事件、幂等、预算与退出码",
          "req_refs": [
            "REQ-73",
            "REQ-74",
            "REQ-39"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "既有 close/reopen CLI 回归测试，T03 只复跑"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "src/codist/dispatch.py",
          "shape": "已收口图的派工门：runner 之前按 drawing.closed/reopened 拒派工（E_SCOPE_FROZEN）",
          "req_refs": [
            "REQ-73"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 在既有 dispatch 入口加收口门；模块属 ARCH 的 dispatch（service）"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "src/codist/ownership.py",
          "shape": "移交门：只有里程碑已收口或收口任务已受理的声明图才能移交写权；损坏账本 fail-closed",
          "req_refs": [
            "REQ-73"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 在既有 ownership 属主派生面加移交门；模块属 ARCH 的 ownership"
          }
        },
        {
          "id": "D-08",
          "kind": "artifact",
          "name": "src/codist/scope_drift.py",
          "shape": "越界检查把目标 root 传给 owner_of；全局属主冲突转成阻断 finding",
          "req_refs": [
            "REQ-73"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 在既有 scope_drift 消费者面传 root；模块属 ARCH 的 scope_drift"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 退出 0"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-08",
          "assert": "C-08 退出 0：close/reopen CLI 幂等与预算拒绝"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-07",
          "assert": "C-07 退出 0：AC-93 重开边界（build 拒、repair/fix-only 过）"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "do": "收口与重开",
          "intent": "green",
          "expect": "C-01 退出 0：tests.test_drawing_lifecycle 断言 close/reopen 事件与冻结判定",
          "action": "收口与重开",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "do": "执行 AC-93 的验收命令：无授权重开被拒、重开只加 repair/fix",
          "intent": "green",
          "expect": "C-07 退出 0：tests.test_drawing_reopen 的 ReopenBoundaryTest 断言 E_REOPEN_TASK_KIND 与已受理任务不可改",
          "action": "执行 AC-93 的验收命令：无授权重开被拒、重开只加 repair/fix",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_drawing_reopen",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "do": "收口/重开 CLI 的事件形状、幂等、预算与退出码",
          "intent": "green",
          "expect": "C-08 退出 0：tests.test_drawing_close_cli 断言 drawing.closed/reopened 事件、幂等与重开预算，重复调用不追加事件",
          "action": "收口/重开 CLI 的事件形状、幂等、预算与退出码",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_drawing_close_cli",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-07",
          "C-08"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
          "id": "PRD-0001",
          "rev": 33
        },
        "req_refs": [
          "REQ-73",
          "REQ-74",
          "REQ-39"
        ],
        "ac_refs": [
          "AC-92",
          "AC-93",
          "AC-55"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "drawing#main",
          "ledger_core#validate_payload",
          "drawing_codes#Code",
          "drawing#close_drawing",
          "drawing#reopen_drawing"
        ],
        "created": [
          {
            "path": "tests/test_drawing_lifecycle.py",
            "reason": "AC-92 收据由 T01 与 T03 共用"
          },
          {
            "path": "tests/test_drawing_reopen.py",
            "reason": "AC-93 重开边界测试"
          },
          {
            "path": "tests/test_drawing_close_cli.py",
            "reason": "close/reopen CLI 收据"
          }
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "expect_code 与四个入口的 stderr 首行",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,33)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/prd.py",
          "shape": "内置码拒绝写 stderr 首行；expect_code 未声明只判退出码",
          "req_refs": [
            "REQ-75"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 修改既有 prd 入口的码首行契约"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/milestones.py",
          "shape": "同 prd 的码首行契约",
          "req_refs": [
            "REQ-75"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 修改既有 milestones 入口的码首行契约"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/plan.py",
          "shape": "同 prd 的码首行契约",
          "req_refs": [
            "REQ-75"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 修改既有 plan 入口的码首行契约"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_cli_exit.py",
          "shape": "四入口在半账本上退 2 且 stderr 首行带码，拒绝不改写产物",
          "req_refs": [
            "REQ-75"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "既有半账本退出码回归测试，T04 只复跑"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "src/codist/closure.py",
          "shape": "证据复跑采集 stderr 首行码；expect_code 声明随 AC/证据进入判定",
          "req_refs": [
            "REQ-75"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 在既有 closure 证据面接 expect_code；模块属 ARCH 的 closure（service）"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "src/codist/closure_model.py",
          "shape": "L1 判定与收据比较 expect_code；未声明码记 code_undeclared",
          "req_refs": [
            "REQ-75"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 在既有 closure_model 判定面接 expect_code；模块属 ARCH 的 closure_model（domain）"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 退出 0"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-15",
          "assert": "C-15 退出 0：四入口半账本退 2 且首行带 E_SEGMENT_TAMPERED"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-16",
          "assert": "C-16 退出 0：声明码比对与未声明码记录"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "do": "四入口 expect_code",
          "intent": "green",
          "expect": "C-01 退出 0：tests.test_expect_code 断言四入口拒绝时 stderr 首行是 E_*: 详情",
          "action": "四入口 expect_code",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_expect_code",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "do": "补半账本与退出码断言：四入口在缺 current.jsonl 的根上都退 2，首行 E_SEGMENT_TAMPERED",
          "intent": "green",
          "expect": "C-15 退出 0：tests.test_cli_exit 的 test_half_ledger_commands_have_coded_refusal 断言四入口退 2、首行 E_SEGMENT_TAMPERED: 详情且产物字节不变",
          "action": "补半账本与退出码断言：四入口在缺 current.jsonl 的根上都退 2，首行 E_SEGMENT_TAMPERED",
          "run": {
            "id": "C-15",
            "cmd": "{python} -m unittest tests.test_cli_exit.CliExitTest.test_half_ledger_commands_have_coded_refusal",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "do": "补 expect_code 维度：用生产收口判定器消费声明码，错码判不符；未声明只判退出码并记明未声明码",
          "intent": "green",
          "expect": "C-16 退出 0：ac94_probe 的 ProductionConsumerTest 调 closure_model.l1_closure/evidence_entries，声明码不符即报缺口、未声明码记 code_undeclared；输入同时逐条比对真实 stderr 首行",
          "action": "补 expect_code 维度：用生产收口判定器消费声明码，错码判不符；未声明只判退出码并记明未声明码",
          "run": {
            "id": "C-16",
            "cmd": "{python} -m unittest discover -s dispatch/A1-DRW-0004/tools -t dispatch/A1-DRW-0004/tools -p ac94_probe.py",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-15",
          "C-16"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
          "id": "PRD-0001",
          "rev": 33
        },
        "req_refs": [
          "REQ-75"
        ],
        "ac_refs": [
          "AC-94"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "prd#main",
          "milestones#main",
          "plan#main"
        ],
        "created": [
          {
            "path": "tests/test_expect_code.py",
            "reason": "AC-94 四入口首行码测试"
          }
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "生命周期 e2e 与收据",
      "kind": "integration",
      "depends_on": [
        "T01",
        "T03",
        "T04"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,33)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "dispatch/DRW-0004/T05/receipt.md",
          "shape": "收口→冻结→重开→预算→close/reopen CLI 事件五组 e2e 收据",
          "req_refs": [
            "REQ-73",
            "REQ-74",
            "REQ-75",
            "REQ-39"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "e2e 收据是 dispatch/ 下的文档产物，不是新模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/fixtures/close-cycle",
          "shape": "close/reopen CLI e2e 的临时根夹具；T05 只在它的副本上跑，不改真夹具",
          "req_refs": [
            "REQ-73",
            "REQ-74"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "既有 e2e 夹具，T05 只读副本；不是本图新建模块"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 退出 0"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "C-02 退出 0"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "C-03 退出 0"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-04",
          "assert": "C-04 退出 0"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-05",
          "assert": "C-05 退出 0"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-11",
          "assert": "C-11 退出 0"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-12",
          "assert": "C-12 退出 0"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-13",
          "assert": "C-13 退出 0"
        },
        {
          "id": "X-10",
          "kind": "machine",
          "run": "C-08",
          "assert": "C-08 退出 0：AC-92 收口/冻结复核"
        },
        {
          "id": "X-11",
          "kind": "machine",
          "run": "C-09",
          "assert": "C-09 退出 0：AC-93 重开复核"
        },
        {
          "id": "X-12",
          "kind": "machine",
          "run": "C-10",
          "assert": "C-10 退出 0：AC-94 码首行复核"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "do": "生命周期 e2e",
          "intent": "green",
          "expect": "C-01 退出 0：tests.test_drawing_lifecycle_e2e 断言 close→冻结→reopen 的事件顺序与载荷",
          "action": "生命周期 e2e",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle_e2e",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "do": "入口 e2e（EP-01：真实 check 命令，不再用 --help）",
          "intent": "green",
          "expect": "C-02 退出 0：check --stage list 真跑 drawing 的 list 路径并输出 pass",
          "action": "入口 e2e（EP-01：真实 check 命令，不再用 --help）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "do": "入口 e2e（EP-02）",
          "intent": "green",
          "expect": "C-03 退出 0：prd check 读 PRD-0001 并输出 pass",
          "action": "入口 e2e（EP-02）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "do": "入口 e2e（EP-03）",
          "intent": "green",
          "expect": "C-04 退出 0：milestones check 读已注册草案并输出 pass",
          "action": "入口 e2e（EP-03）",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "do": "入口 e2e（EP-04）",
          "intent": "green",
          "expect": "C-05 退出 0：plan --stdout 输出派生进度",
          "action": "入口 e2e（EP-04）",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.plan --stdout",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "do": "执行 AC-92 的验收命令（e2e 复核收口与冻结）",
          "intent": "green",
          "expect": "C-08 退出 0：tests.test_drawing_lifecycle 复核收口事件与冻结判定",
          "action": "执行 AC-92 的验收命令（e2e 复核收口与冻结）",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        },
        {
          "n": 7,
          "do": "执行 AC-93 的验收命令（e2e 复核重开）",
          "intent": "green",
          "expect": "C-09 退出 0：tests.test_drawing_reopen 复核重开边界与已受理不可改",
          "action": "执行 AC-93 的验收命令（e2e 复核重开）",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m unittest tests.test_drawing_reopen",
            "expect_exit": 0
          }
        },
        {
          "n": 8,
          "do": "执行 AC-94 的验收命令（四入口 stderr 首行码与 expect_code）",
          "intent": "green",
          "expect": "C-10 退出 0：tests.test_expect_code 复核四入口的码首行",
          "action": "执行 AC-94 的验收命令（四入口 stderr 首行码与 expect_code）",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m unittest tests.test_expect_code",
            "expect_exit": 0
          }
        },
        {
          "n": 9,
          "do": "入口 e2e（EP-05：AC-30/AC-62 的 milestones check，只读）",
          "intent": "green",
          "expect": "C-11 退出 0：milestones check 读账本 pin 但不写 milestone.closed",
          "action": "入口 e2e（EP-05：AC-30/AC-62 的 milestones check，只读）",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m codist.milestones check",
            "expect_exit": 0
          }
        },
        {
          "n": 10,
          "do": "入口 e2e（EP-06：close 写 drawing.closed 到临时根）",
          "intent": "green",
          "expect": "C-12 退出 0：在 tests/fixtures/close-cycle 副本上 close 写出 drawing.closed",
          "action": "入口 e2e（EP-06：close 写 drawing.closed 到临时根）",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
            "expect_exit": 0
          }
        },
        {
          "n": 11,
          "do": "入口 e2e（EP-07：reopen 写 drawing.reopened 到临时根）",
          "intent": "green",
          "expect": "C-13 退出 0：同一副本上 reopen 写出 drawing.reopened",
          "action": "入口 e2e（EP-07：reopen 写 drawing.reopened 到临时根）",
          "run": {
            "id": "C-13",
            "cmd": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-11",
          "C-12",
          "C-13",
          "C-08",
          "C-09",
          "C-10"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
          "id": "PRD-0001",
          "rev": 33
        },
        "req_refs": [
          "REQ-73",
          "REQ-74",
          "REQ-75",
          "REQ-39"
        ],
        "ac_refs": [
          "AC-92",
          "AC-93",
          "AC-94",
          "AC-55"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [],
        "created": [
          {
            "path": "tests/test_drawing_lifecycle_e2e.py",
            "reason": "模块测试按前缀派生"
          }
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**",
    "prd/**",
    "drawings/**"
  ],
  "confirmation": {
    "by": "supervisor",
    "at": "2026-11-18T01:33:00+08:00",
    "capability_ref": "operator@2026-11-18T00:02+08:00:A1-continue-DRW-0004#milestone-override",
    "drawing_hash": "888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393"
  }
}
```
