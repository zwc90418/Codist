# 接线负例：自证层（认领了 AC 却没有步骤执行它）

本夹具只服务 DRW-0005 rev4 的 W-05 负例：合法参数、目标规则自己拒绝。

```codist-drawing
{
  "schema": "codist/drawing@3",
  "drawing_id": "DRW-9902",
  "revision": 1,
  "title": "接线负例：认领的 AC 没有步骤执行",
  "milestone": "M2",
  "prd": {
    "id": "PRD-0001",
    "rev": 16,
    "hash": "501671f35c51b3a5e4181e328e51e5a9ca8f73ba4166ff6db15d8311c2bfda9e"
  },
  "scope": {
    "req_refs": [
      "REQ-62"
    ],
    "ac_refs": [
      "AC-81"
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
        "id": "wiring_probe_c",
        "layer": "domain",
        "path_prefix": "src/codist/wiring_probe_c.py",
        "responsibility": "负例：交付物追溯的接线端点",
        "change_reason": "负例夹具"
      }
    ],
    "forbidden_edges": [],
    "ceilings": {
      "file_lines": 400,
      "method_lines": 60,
      "type_members": 15
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m unittest tests.test_strict_gate",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_strict_gate",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "wiring_probe_c#check_deliverable_trace",
        "negative_case": "本夹具自身被目标规则拒绝（exit 2）",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_strict_gate",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/wiring/trace-defect.md --stage list",
          "expect_exit": 1
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "负例任务",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,16)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/wiring_probe_c.py",
          "shape": "负例：认领 AC-81 但步骤跑别的测试",
          "req_refs": [
            "REQ-62"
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
        "不得改实现"
      ],
      "steps": [
        {
          "n": 1,
          "action": "负例收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_strict_gate",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01"
        ],
        "fail": [
          "负例夹具失效"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 16,
          "hash": "501671f35c51b3a5e4181e328e51e5a9ca8f73ba4166ff6db15d8311c2bfda9e"
        },
        "req_refs": [
          "REQ-62"
        ],
        "ac_refs": [
          "AC-81"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "wiring_probe_c#check_deliverable_trace"
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**"
  ]
}
```
