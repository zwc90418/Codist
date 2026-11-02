# 八问夹具：答案指到不存在的 DEC-99

正文只解释，不是契约；八问按固定位置写在机器块里。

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
            "gap": "夹具里八问的答案需要一个真实存在的 DEC 记录",
            "options": "①只指 REQ/AC ②顺带建一条最小记录",
            "decision": "②：建 DEC-01，答案同时指 AC-01 与它",
            "owner": "supervisor",
            "revisit": "无"
          }
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-01 / DEC-01"
          },
          {
            "q": "错误码",
            "ref": "AC-01 / DEC-01"
          },
          {
            "q": "顺序",
            "ref": "AC-01 / DEC-01"
          },
          {
            "q": "幂等",
            "ref": "DEC-99"
          },
          {
            "q": "锁",
            "ref": "AC-01 / DEC-01"
          },
          {
            "q": "配置",
            "ref": "AC-01 / DEC-01"
          },
          {
            "q": "确定性",
            "ref": "AC-01 / DEC-01"
          },
          {
            "q": "证据",
            "ref": "AC-01 / DEC-01"
          }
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
    "drawing_hash": "16b3913377fa29a093eb2f983d3ca8dcc7d92dde757c2c7e39a4b5ee5d0b13eb"
  }
}
```
