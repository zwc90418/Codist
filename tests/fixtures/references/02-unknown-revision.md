# 引用既有入口夹具（02-unknown-revision）

正文只解释，不是契约；机器块是唯一事实。

```codist-drawing
{
  "schema": "codist/drawing@4",
  "drawing_id": "DRW-0011",
  "revision": 1,
  "title": "引用既有入口夹具",
  "milestone": "M2",
  "prd": {
    "id": "PRD-0001",
    "rev": 16,
    "hash": "501671f35c51b3a5e4181e328e51e5a9ca8f73ba4166ff6db15d8311c2bfda9e"
  },
  "scope": {
    "req_refs": [
      "REQ-39"
    ],
    "ac_refs": [
      "AC-55"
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
        "path_prefix": "src/codist/demo_domain",
        "responsibility": "引用夹具的纯函数占位",
        "change_reason": "夹具"
      },
      {
        "id": "demo.refdrawing",
        "layer": "io",
        "path_prefix": "src/codist/drawing",
        "responsibility": "夹具声明的入口模块",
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
        "ref": {
          "drawing_id": "DRW-0002",
          "revision": 99,
          "entrypoint": "EP-01"
        },
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "resolution_by": [
          "T01"
        ],
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "demo.refdrawing#check",
        "negative_case": "坏 stage 返回 3",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md --stage bogus",
          "expect_exit": 3
        }
      },
      {
        "id": "W-02",
        "from": "demo.refdrawing#check",
        "to": "demo.domain#run",
        "negative_case": "缺测试文件时 unittest 退出 1",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_entrypoint_reference",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_definitely_missing_xyz",
          "expect_exit": 1
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "引用既有入口",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,16)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "跑本图的验收测试",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_entrypoint_reference",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "跑被引用入口的 invoke",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0002.md",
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
          "只跑本图测试，没跑被引用入口的 invoke"
        ]
      },
      "deliverables": [
        {
          "id": "D-01",
          "kind": "api",
          "name": "entrypoint reference",
          "shape": "entrypoints[] 用 ref{drawing_id,revision,entrypoint} + resolution_by",
          "req_refs": [
            "REQ-39"
          ]
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "被引用入口的 e2e 命令退出 0"
        }
      ],
      "must_not": [
        "不得改被引用图的入口语义"
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 16,
          "hash": "501671f35c51b3a5e4181e328e51e5a9ca8f73ba4166ff6db15d8311c2bfda9e"
        },
        "req_refs": [
          "REQ-39"
        ],
        "ac_refs": [
          "AC-55"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "demo.refdrawing#check",
          "demo.domain#run"
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**"
  ],
  "handover": [
    {
      "module": "demo.domain",
      "to_drawing": "DRW-0002",
      "to_task": "T01",
      "capability_ref": "operator@2026-11-03:test-fixture"
    }
  ]
}
```
