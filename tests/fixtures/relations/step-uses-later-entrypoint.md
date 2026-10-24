# step uses later entrypoint

正文只解释，不是契约。

```codist-drawing
{
  "schema": "codist/drawing@2",
  "drawing_id": "DRW-9990",
  "revision": 1,
  "title": "step uses later entrypoint",
  "milestone": "M1",
  "prd": {
    "id": "PRD-0001",
    "rev": 11,
    "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
  },
  "scope": {
    "req_refs": [
      "REQ-43"
    ],
    "ac_refs": [
      "AC-59"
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
        "id": "demo.t07",
        "layer": "io",
        "path_prefix": "src/codist/demo_t07.py",
        "responsibility": "T07 夹具模块：只承载关系判定",
        "change_reason": "关系判据变化"
      }
    ],
    "forbidden_edges": [
      {
        "from": "io",
        "to": "cli",
        "reason": "存储层不得依赖入口"
      }
    ],
    "ceilings": {
      "file_lines": 400,
      "type_members": 15,
      "method_lines": 60
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.demo_t07 check",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.demo_t07 check",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.demo_t07 follow",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.demo_t07 follow",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "demo.t07#check",
        "negative_case": "坏输入退出 2",
        "e2e": {
          "cmd": "{python} -m codist.demo_t07 check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.demo_t07 check --bad",
          "expect_exit": 2
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-02",
        "to": "demo.t07#follow",
        "negative_case": "坏输入退出 2",
        "e2e": {
          "cmd": "{python} -m codist.demo_t07 check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.demo_t07 check --bad",
          "expect_exit": 2
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "夹具任务 T01",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,11)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/demo_t07.py",
          "shape": "fixture only"
        }
      ],
      "steps": [
        {
          "n": 1,
          "action": "跑收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.demo_t07 follow",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "夹具失败"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "夹具判定成立"
        }
      ],
      "must_not": [
        "不得改实现"
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-43"
        ],
        "ac_refs": [
          "AC-59"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "demo.t07#check"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "夹具任务 T02",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,11)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/demo_t07.py",
          "shape": "fixture only"
        }
      ],
      "steps": [
        {
          "n": 1,
          "action": "跑收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.demo_t07 follow",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "夹具失败"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "夹具判定成立"
        }
      ],
      "must_not": [
        "不得改实现"
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-43"
        ],
        "ac_refs": [
          "AC-59"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "demo.t07#follow"
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**"
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-10-24T00:00:00.000Z",
    "drawing_hash": "1246b8adcfbf48ee1e05e6d52ef9b4ca731a9c74699e606a2824ec4b68f04718"
  }
}
```
