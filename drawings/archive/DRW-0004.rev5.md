# DRW-0004 图生命周期

```codist-drawing
{
  "schema": "codist/drawing@5",
  "drawing_id": "DRW-0004",
  "revision": 5,
  "title": "DRW-0004 图生命周期",
  "milestone": "M2",
  "prd": {
    "hash": "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
    "id": "PRD-0001",
    "rev": 17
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
          "cli"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "domain",
          "io"
        ],
        "must_not_depend_on": []
      }
    ],
    "modules": [
      {
        "id": "plan_model",
        "layer": "io",
        "path_prefix": "src/codist/plan_model.py",
        "responsibility": "任务状态 fold 与跨图任务号",
        "change_reason": "REQ-73 任务终态"
      },
      {
        "id": "drawing",
        "layer": "io",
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
        "layer": "cli",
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
        "negative_case": "W-01 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 3
        }
      },
      {
        "id": "W-02",
        "from": "drawing#main",
        "to": "ledger_core#append",
        "negative_case": "W-02 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 3
        }
      },
      {
        "id": "W-03",
        "from": "drawing#main",
        "to": "drawing_codes#Code",
        "negative_case": "W-03 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 2
        },
        "negative": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 3
        }
      },
      {
        "id": "W-04",
        "from": "drawing#main",
        "to": "plan_model#load_prd",
        "negative_case": "W-04 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing close drawings/DRW-0004.md",
          "expect_exit": 3
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-02",
        "to": "prd#main",
        "negative_case": "W-05 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 3
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-03",
        "to": "milestones#main",
        "negative_case": "W-06 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 3
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-04",
        "to": "plan#main",
        "negative_case": "W-07 断开时该调用不可达",
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.plan --bad",
          "expect_exit": 3
        }
      },
      {
        "id": "W-08",
        "from": "entrypoint:EP-06",
        "to": "drawing#close_drawing",
        "negative_case": "W-08 断开时收口入口不可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing close",
          "expect_exit": 3
        }
      },
      {
        "id": "W-09",
        "from": "entrypoint:EP-07",
        "to": "drawing#reopen_drawing",
        "negative_case": "W-09 断开时重开入口不可达",
        "e2e": {
          "cmd": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing reopen",
          "expect_exit": 3
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "任务终态 fold 与跨图任务号",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,17)",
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
          ]
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 退出 0"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "action": "fold 与跨图任务号",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_task_state_fold",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "执行 AC-92 的验收命令：收口任务未完成即声明移交被拒、收口后冻结",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
          "id": "PRD-0001",
          "rev": 17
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
        "prd_registered(PRD-0001,17)",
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
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/ledger_core.py",
          "shape": "drawing.closed/reopened 事件闭集与能力表",
          "req_refs": [
            "REQ-73",
            "REQ-74"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/drawing_codes.py",
          "shape": "冻结/重开错误码与 fix",
          "req_refs": [
            "REQ-73",
            "REQ-74"
          ]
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
          "assert": "C-08 退出 0"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "action": "收口与重开",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "执行 AC-93 的验收命令：无授权重开被拒、重开只加 repair/fix",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_drawing_reopen",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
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
          "C-08"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
          "id": "PRD-0001",
          "rev": 17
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
          "ledger_core#append",
          "drawing_codes#Code",
          "drawing#close_drawing",
          "drawing#reopen_drawing"
        ],
        "created": [
          {
            "path": "tests/test_drawing_lifecycle.py",
            "reason": "模块测试按前缀派生"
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
        "prd_registered(PRD-0001,17)",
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
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/milestones.py",
          "shape": "同 prd 的码首行契约",
          "req_refs": [
            "REQ-75"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/plan.py",
          "shape": "同 prd 的码首行契约",
          "req_refs": [
            "REQ-75"
          ]
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 退出 0"
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "action": "四入口 expect_code",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_expect_code",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
          "id": "PRD-0001",
          "rev": 17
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
            "reason": "模块测试按前缀派生"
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
        "prd_registered(PRD-0001,17)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "receipt",
          "name": "dispatch/DRW-0004/T05/receipt.md",
          "shape": "收口→冻结→重开→预算→close/reopen CLI 事件五组 e2e 收据",
          "req_refs": [
            "REQ-73",
            "REQ-74",
            "REQ-75"
          ]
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
        }
      ],
      "must_not": [
        "不得改已受理任务的 traces 或断言",
        "不得绕过 operator 授权重开"
      ],
      "steps": [
        {
          "n": 1,
          "action": "生命周期 e2e",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle_e2e",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "入口 e2e（EP-01：真实 check 命令，不再用 --help）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "入口 e2e",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "入口 e2e",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "入口 e2e",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.plan --stdout",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "action": "执行 AC-92 的验收命令（e2e 复核收口与冻结）",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        },
        {
          "n": 7,
          "action": "执行 AC-93 的验收命令（e2e 复核重开）",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m unittest tests.test_drawing_reopen",
            "expect_exit": 0
          }
        },
        {
          "n": 8,
          "action": "执行 AC-94 的验收命令（四入口 stderr 首行码与 expect_code）",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m unittest tests.test_expect_code",
            "expect_exit": 0
          }
        },
        {
          "n": 9,
          "action": "入口 e2e（EP-05：AC-30/AC-62 的 milestones check，只读）",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m codist.milestones check",
            "expect_exit": 0
          }
        },
        {
          "n": 10,
          "action": "入口 e2e（EP-06：close 写 drawing.closed 到临时根）",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
            "expect_exit": 0
          }
        },
        {
          "n": 11,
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
          "C-13"
        ],
        "fail": [
          "收口后仍可派工",
          "重开无授权"
        ]
      },
      "traces": {
        "prd": {
          "hash": "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
          "id": "PRD-0001",
          "rev": 17
        },
        "req_refs": [
          "REQ-73",
          "REQ-74",
          "REQ-75"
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
    "at": "2026-11-05T02:45:00+08:00",
    "capability_ref": "operator@2026-11-05T02:40+08:00:authorize-M3-A3#delegated-sign",
    "drawing_hash": "713236ae6d2e7eac21ae4180b8c7a9e38692cf51b907e907b69789a074c6dadb"
  }
}
```
