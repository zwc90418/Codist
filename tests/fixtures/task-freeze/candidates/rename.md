# DRW-9010 反例候选

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-9010",
  "revision": 2,
  "title": "DRW-9010 变更与依赖夹具",
  "milestone": "M9",
  "prd": {
    "id": "PRD-9001",
    "rev": 1,
    "hash": "3b3c6d1a7292eb3b798259a23e44924fc66cd4dde4f39f745d08d16078676766"
  },
  "scope": {
    "req_refs": [
      "REQ-01"
    ],
    "ac_refs": [
      "AC-01"
    ]
  },
  "entry": "T09",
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
      },
      {
        "id": "demo.late",
        "layer": "domain",
        "path_prefix": "src/codist/late",
        "responsibility": "夹具模块",
        "change_reason": "夹具"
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
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.demo repair",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.demo repair",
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
          "expect_exit": 2,
          "error_code": "E_CMD_NOT_PORTABLE"
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-01",
        "to": "demo.cli#run",
        "negative_case": "只打到 demo.cli#run 的坏输入返回 2",
        "e2e": {
          "cmd": "{python} -m codist.demo run",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.demo run --bad demo.cli",
          "expect_exit": 2,
          "error_code": "E_CMD_NOT_PORTABLE"
        }
      },
      {
        "id": "W-03",
        "from": "entrypoint:EP-02",
        "to": "demo.late#run",
        "negative_case": "坏参数返回 2",
        "e2e": {
          "cmd": "{python} -m codist.demo repair",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.demo repair --bad",
          "expect_exit": 2,
          "error_code": "E_CMD_NOT_PORTABLE"
        }
      }
    ],
    "arch": {
      "arch_id": "ARCH-9001",
      "revision": 1,
      "hash": "777d48c2e31447e30a89a5b404cb8254d6fcc2569e8c3070b332243bfeecd181"
    }
  },
  "tasks": [
    {
      "task_id": "T09",
      "title": "T01 的任务",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-9001,1)",
        "milestone_confirmed(M9)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写测试并实现",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_demo",
            "expect_exit": 0
          },
          "do": "写测试并实现",
          "intent": "green",
          "expect": "run 退出 0"
        },
        {
          "n": 2,
          "action": "跑入口",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.demo run",
            "expect_exit": 0
          },
          "do": "跑入口",
          "intent": "green",
          "expect": "run 退出 0"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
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
          "shape": "run(args) -> int；非法参数返回 2",
          "req_refs": [
            "REQ-01"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "夹具交付物由该任务装配"
          }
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
          "id": "PRD-9001",
          "rev": 1,
          "hash": "3b3c6d1a7292eb3b798259a23e44924fc66cd4dde4f39f745d08d16078676766"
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
          "demo.domain#run",
          "demo.cli#run"
        ],
        "created": [
          {
            "path": "tests/test_demo.py",
            "reason": "夹具测试文件，由首个任务创建"
          }
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "T02 的任务",
      "kind": "repair",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-9001,1)",
        "milestone_confirmed(M9)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写测试并实现",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_demo",
            "expect_exit": 0
          },
          "do": "写测试并实现",
          "intent": "green",
          "expect": "run 退出 0"
        },
        {
          "n": 2,
          "action": "跑 T02 的入口",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.demo repair",
            "expect_exit": 0
          },
          "do": "跑 T02 的入口",
          "intent": "green",
          "expect": "run 退出 0"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "命令退出 0 但没有断言"
        ]
      },
      "deliverables": [
        {
          "id": "D-01",
          "kind": "api",
          "name": "demo.late#run",
          "shape": "run(args) -> int；非法参数返回 2",
          "req_refs": [
            "REQ-01"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "夹具交付物由该任务装配"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "入口正常退出 0；坏参数退出 2"
        }
      ],
      "must_not": [
        "不得改变事件封套"
      ],
      "traces": {
        "prd": {
          "id": "PRD-9001",
          "rev": 1,
          "hash": "3b3c6d1a7292eb3b798259a23e44924fc66cd4dde4f39f745d08d16078676766"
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
          "demo.late#run"
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**"
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-11-05T00:00:00.000Z",
    "drawing_hash": "32cd4eb2e51f0d7e7fc9530666e243df5111fe4b8e7c036e44567ce3e3f3bb93"
  }
}
```
