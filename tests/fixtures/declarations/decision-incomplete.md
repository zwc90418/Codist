# 裁决记录夹具：decision-incomplete.md

五段记录只缺 `owner` 一段（策略：只缺一段，其余四段齐全），用于 W-05 的负例。
正文只解释，不是契约。

```codist-drawing
{
  "schema": "codist/drawing@2",
  "drawing_id": "DRW-9999",
  "revision": 1,
  "title": "最小图纸",
  "milestone": "M1",
  "prd": {
    "id": "PRD-0001",
    "rev": 11,
    "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
  },
  "scope": {
    "req_refs": [
      "REQ-01"
    ],
    "ac_refs": [
      "AC-01"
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
        "id": "demo.domain",
        "layer": "domain",
        "path_prefix": "src/codist/demo",
        "responsibility": "纯函数",
        "change_reason": "语义变化"
      },
      {
        "id": "demo.cli",
        "layer": "cli",
        "path_prefix": "src/codist/demo",
        "responsibility": "入口",
        "change_reason": "命令面变化"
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
        "to": "demo.domain#run",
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
          "REQ-01"
        ],
        "ac_refs": [
          "AC-01"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "demo.domain#run"
        ],
        "decisions": [
          {
            "id": "DEC-01",
            "gap": "五段记录缺一段时，注册口是否必须拒绝，而不是把缺段当成空字符串放行",
            "options": "①只判非空字符串 ②逐段判键在场与类型 ③只在评审里人工看",
            "decision": "②：逐段判键在场、类型是字符串且去空白后非空；缺哪段报哪段",
            "revisit": "M1 收口轮复核"
          }
        ],
        "decision_refs": [
          "DEC-01"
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
    "drawing_hash": "dda3190d6e36714c8bf0e4d156991ce3969b442db168cf8d2d9bad3321770350"
  }
}
```
