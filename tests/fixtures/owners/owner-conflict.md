# 源图级属主冲突：同一路径两个属主

正文只解释，不是契约。

```codist-drawing
{
  "schema": "codist/drawing@2",
  "drawing_id": "DRW-9002",
  "revision": 1,
  "title": "属主夹具",
  "milestone": "M1",
  "prd": {
    "id": "PRD-0001",
    "rev": 11,
    "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
  },
  "scope": {
    "req_refs": [
      "REQ-61"
    ],
    "ac_refs": [
      "AC-78"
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
        "id": "ownership",
        "layer": "io",
        "path_prefix": "src/codist/ownership.py",
        "responsibility": "属主派生",
        "change_reason": "属主规则变化"
      },
      {
        "id": "scope_drift",
        "layer": "io",
        "path_prefix": "src/codist/scope_drift.py",
        "responsibility": "越界判定",
        "change_reason": "判定顺序变化"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯函数层不碰入口"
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
        "invoke": "{python} -m codist.demo run",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.demo run",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "ownership#owner_of",
        "negative_case": "坏参数返回 2",
        "e2e": {
          "cmd": "{python} -m codist.demo run",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.demo run --bad",
          "expect_exit": 2
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-01",
        "to": "scope_drift#check",
        "negative_case": "坏参数返回 2",
        "e2e": {
          "cmd": "{python} -m codist.demo run",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.demo run --bad",
          "expect_exit": 2
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "T01 的任务",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,11)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写测试并实现",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_demo",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "命令退出 0 但没有断言"
        ]
      },
      "deliverables": [
        {
          "id": "D-01",
          "kind": "api",
          "name": "demo.run",
          "shape": "run(args) -> int；非法参数返回 2"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "demo run 正常退出 0；坏参数退出 2"
        }
      ],
      "must_not": [
        "不得改变事件封套"
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-61"
        ],
        "ac_refs": [
          "AC-78"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "ownership#owner_of"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "T02 的任务",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,11)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写测试并实现",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_demo",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "命令退出 0 但没有断言"
        ]
      },
      "deliverables": [
        {
          "id": "D-01",
          "kind": "api",
          "name": "demo.run",
          "shape": "run(args) -> int；非法参数返回 2"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "demo run 正常退出 0；坏参数退出 2"
        }
      ],
      "must_not": [
        "不得改变事件封套"
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-61"
        ],
        "ac_refs": [
          "AC-78"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "scope_drift#check"
        ],
        "owners": [
          {
            "path": "docs/PROGRESS.md",
            "owner": "DRW-9002/T01",
            "reason": "甲"
          },
          {
            "path": "docs/PROGRESS.md",
            "owner": "DRW-9002/T02",
            "reason": "乙"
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
    "by": "operator",
    "at": "2026-10-24T00:00:00.000Z",
    "drawing_hash": "baeee6b4b670bf5b42a05129760b033fc3fe6e7247a123c6b3ccd27789835b60"
  }
}
```
