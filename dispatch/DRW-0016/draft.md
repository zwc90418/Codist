# DRW-0016 M6 审计缺口修复（草案 rev1）

> 本稿是 `DRW-0016` rev1 候选（`codist/drawing@6`，M6，PRD-0001 rev23，ARCH-0001 rev9），只覆盖 REQ-108…114 与 AC-132…138；不是 `drawings/DRW-0016.md`，注册由督导做。
>
> **本图是施工合同，不是交付收据。** 7 条 AC 全是负例夹具，验收命令逐字落在认领任务的 step 里，`expect_exit` 按 PRD 写的 2，
> 不写成 0——把“必须被拒”的命令写成退 0，就是把拒收谎报成通过；本图不执行它们，收据落 `dispatch/DRW-0016/T01…T05/receipt.md`。
>
> 任务按文件归属切开：T01 记录层（review_placeholder/ledger_core）、T02 PRD 链（prd/prd_registration）、T03 图纸链（drawing/drawing_selfproof）、
> T04 里程碑链（milestones）、T05 影响面通道④（arch_impact）；依赖 T01→T02→{T03,T04}、T01→T05，每个任务的 `order_reason` 说明为什么是这个顺序。
>
> 三条 `{python} -m codist drawing check …` 夹具入口同属一个 CLI 家族，由 T01 统一声明出口契约；其中两条的行为属主是 T03，
> 用 `resolution_by:["T03"]` 显式写解析归属——这是 @5 的双属主机制，不是换属主。
>
> **已知上游缺口（不在本图写权内）**：`reviews/PRD-0001.rev23.review.json` 与 `reviews/DRW-0016.rev1.placeholder.json` 两条前置记录由督导补齐；
> 补齐前 `--stage list` 会各报一条 block，本图其余判据已全绿。详见 `dispatch/DRW-0016/notes.md`。

<!-- codist-drawing:begin -->
```codist-drawing
{
  "schema": "codist/drawing@6",
  "drawing_id": "DRW-0016",
  "revision": 1,
  "milestone": "M6",
  "title": "M6 审计缺口修复：评审可核/签名身份/重签/AC 门/入口生产者/上游已注册",
  "prd": {
    "id": "PRD-0001",
    "rev": 23,
    "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"
  },
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 9,
      "hash": "3254721276086dc0114df0cc8bb7d4e88457a9878a095e89f8b9804b9efda436"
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
          "domain"
        ],
        "must_not_depend_on": [
          "io",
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
        "id": "review_placeholder",
        "layer": "service",
        "path_prefix": "src/codist/review_placeholder.py",
        "responsibility": "占位/评审记录的门：require_record 必须能核结论、评审者、时点与范围摘要",
        "change_reason": "M6/REQ-108：一行 artifact stub 就能过门，评审记录必须可核"
      },
      {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "账本 payload 校验入口：未知事件类型与缺字段一律拒，新增类型必须同时登记形状",
        "change_reason": "M6/REQ-110：占位与授权各写一条可核事件，闭集外类型与缺字段必须在入口被拒"
      },
      {
        "id": "prd",
        "layer": "cli",
        "path_prefix": "src/codist/prd.py",
        "responsibility": "PRD 注册门与 CLI：check/confirm 的身份与重签入口",
        "change_reason": "M6/REQ-109/REQ-111：by 默认 operator 是伪造，重签路径不存在"
      },
      {
        "id": "prd_registration",
        "layer": "service",
        "path_prefix": "src/codist/prd_registration.py",
        "responsibility": "PRD 确认写盘的 service 边界：写入者身份与账本 confirmed_by 同一处判定",
        "change_reason": "M6/REQ-109：身份与账本 payload 必须同源，越权代签署拒"
      },
      {
        "id": "drawing",
        "layer": "cli",
        "path_prefix": "src/codist/drawing.py",
        "responsibility": "图纸 CLI：AC 可解析门 fail-closed（缺 src/ 不再整段关闭）",
        "change_reason": "M6/REQ-112：冷启动项目正是没有 src 的项目"
      },
      {
        "id": "drawing_selfproof",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_selfproof.py",
        "responsibility": "图纸自证：入口 invoke 的 -m 模块必须有本图声明与任务覆盖",
        "change_reason": "M6/REQ-113：入口只被自己解析，新建文件还能绕过属主"
      },
      {
        "id": "milestones",
        "layer": "service",
        "path_prefix": "src/codist/milestones.py",
        "responsibility": "里程碑确认门：上游只认账本里已注册的那一版并三方核对 pin",
        "change_reason": "M6/REQ-114：现在读的是 Markdown 工作稿"
      },
      {
        "id": "arch_impact",
        "layer": "service",
        "path_prefix": "src/codist/arch_impact.py",
        "responsibility": "影响面 hold 与四条通道：通道④（operator 授权）在 milestone_confirm 必须可达",
        "change_reason": "M6/N1：grant_allows 只在给了 milestone 时才匹配，授权写了也白写"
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
      "file_lines": 2000,
      "method_lines": 220,
      "type_members": 20
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist drawing check tests/fixtures/audit/review-stub/DRW-0001.md --stage list",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist drawing check tests/fixtures/audit/review-stub/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist prd check tests/fixtures/audit/identity/PRD-0001.md",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist prd check tests/fixtures/audit/identity/PRD-0001.md",
          "expect_exit": 2
        }
      },
      {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist prd confirm --resign prd/PRD-0001.md",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist prd confirm --resign prd/PRD-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list",
          "expect_exit": 2
        },
        "resolution_by": [
          "T03"
        ]
      },
      {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list",
          "expect_exit": 2
        },
        "resolution_by": [
          "T03"
        ]
      },
      {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist milestones check --root tests/fixtures/audit/stale-prd",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist milestones check --root tests/fixtures/audit/stale-prd",
          "expect_exit": 2
        }
      },
      {
        "id": "EP-08",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.impact status --root tests/fixtures/audit/grant-channel",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.impact status --root tests/fixtures/audit/grant-channel",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "review_placeholder#require_record",
        "negative_case": "断开 require_record 时一行 artifact stub 仍被当成评审放行",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_review_record",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist drawing check tests/fixtures/audit/review-stub/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-02",
        "to": "ledger_core#validate_payload",
        "negative_case": "断开形状表时闭集外的 waiver/grant 事件类型仍能过 --schema",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_waiver_events",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived-bad",
          "expect_exit": 2
        }
      },
      {
        "id": "W-03",
        "from": "entrypoint:EP-03",
        "to": "prd#check_file",
        "negative_case": "断开身份判定时 by=operator 的 PRD 在非操作员身份下仍退 0",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_prd_identity",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist prd check tests/fixtures/audit/identity/PRD-0001.md",
          "expect_exit": 2
        }
      },
      {
        "id": "W-04",
        "from": "entrypoint:EP-04",
        "to": "prd#confirm",
        "negative_case": "断开重签时已有不符摘要的旧 confirmation 让升版后永久无法签",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_prd_resign",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist prd confirm --resign prd/missing.md",
          "expect_exit": 2
        }
      },
      {
        "id": "W-05",
        "from": "prd#confirm",
        "to": "prd_registration#write_confirmation",
        "negative_case": "断开写盘 helper 时确认只打印、账本 confirmed_by 与写入者身份无法对上",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_prd_resign",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist prd confirm --resign prd/missing.md",
          "expect_exit": 2
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-05",
        "to": "drawing#check_file",
        "negative_case": "断开 fail-closed 时没有 src/ 的根让 AC 可解析门整段静默通过",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_drawing_ac_gate",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-06",
        "to": "drawing_selfproof#check_selfproof",
        "negative_case": "断开生产者判定时声明了 -m codist 入口却无人交付仍被放行",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_entry_producer",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-08",
        "from": "entrypoint:EP-07",
        "to": "milestones#check",
        "negative_case": "断上游核对时未注册的 PRD 工作稿被当成已注册事实确认里程碑",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_milestones_upstream",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist milestones check --root tests/fixtures/audit/stale-prd",
          "expect_exit": 2
        }
      },
      {
        "id": "W-09",
        "from": "entrypoint:EP-08",
        "to": "arch_impact#grant_allows",
        "negative_case": "断开通道④ 时 scope.milestones 命中的授权在 status 里仍报 0 条可用",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_impact_channel",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.impact status --root tests/fixtures/audit/grant-bad-shape",
          "expect_exit": 2
        }
      },
      {
        "id": "W-10",
        "from": "arch_impact#grant_allows",
        "to": "arch_impact#check_hold",
        "negative_case": "断开同源判定时 status 说可用而 check_hold 在 milestone_confirm 仍挡",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_impact_channel",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.impact status --root tests/fixtures/audit/grant-expired",
          "expect_exit": 2
        }
      }
    ]
  },
  "entry": "T01",
  "scope": {
    "req_refs": [
      "REQ-108",
      "REQ-109",
      "REQ-110",
      "REQ-111",
      "REQ-112",
      "REQ-113",
      "REQ-114"
    ],
    "ac_refs": [
      "AC-132",
      "AC-133",
      "AC-134",
      "AC-135",
      "AC-136",
      "AC-137",
      "AC-138"
    ]
  },
  "forbidden": [
    "prd/**",
    "arch/**",
    "drawings/**",
    "ledger/**",
    "reviews/**",
    "reqdiscuss/**",
    "dispatch/**"
  ],
  "handover": [
    {
      "module": "review_placeholder",
      "to_drawing": "DRW-0016",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0016/notes.md#T01"
    },
    {
      "module": "ledger_core",
      "to_drawing": "DRW-0016",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0016/notes.md#T01"
    },
    {
      "module": "prd",
      "to_drawing": "DRW-0016",
      "to_task": "T02",
      "capability_ref": "dispatch/DRW-0016/notes.md#T02"
    },
    {
      "module": "prd_registration",
      "to_drawing": "DRW-0016",
      "to_task": "T02",
      "capability_ref": "dispatch/DRW-0016/notes.md#T02"
    },
    {
      "module": "drawing",
      "to_drawing": "DRW-0016",
      "to_task": "T03",
      "capability_ref": "dispatch/DRW-0016/notes.md#T03"
    },
    {
      "module": "drawing_selfproof",
      "to_drawing": "DRW-0016",
      "to_task": "T03",
      "capability_ref": "dispatch/DRW-0016/notes.md#T03"
    },
    {
      "module": "milestones",
      "to_drawing": "DRW-0016",
      "to_task": "T04",
      "capability_ref": "dispatch/DRW-0016/notes.md#T04"
    },
    {
      "module": "arch_impact",
      "to_drawing": "DRW-0016",
      "to_task": "T05",
      "capability_ref": "dispatch/DRW-0016/notes.md#T05"
    }
  ],
  "tasks": [
    {
      "task_id": "T01",
      "title": "记录层：占位/授权入账 + 评审记录可核",
      "kind": "build",
      "depends_on": [],
      "order_reason": "唯一无依赖任务：评审记录与账本事件的机器形状是其余四个任务的共同上游，先定形状再谈下游判定",
      "prerequisite": [
        "prd_registered(PRD-0001,23)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-132 入口实跑：一行 artifact stub 的评审记录不得放行，图纸必须退 2 并点名记录不合格",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist drawing check tests/fixtures/audit/review-stub/DRW-0001.md --stage list",
            "expect_exit": 2
          }
        },
        {
          "n": 2,
          "action": "AC-134 入口实跑：含 waiver/grant 事件的账本过事件闭集与 payload 形状校验",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "评审记录四项（结论/评审者与时点/范围摘要）与非 pass 结论只能登记为债务的单测",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_audit_review_record",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "占位与授权各写一条可核事件、闭集外类型被拒、同一豁免键重放不追加的单测",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_audit_waiver_events",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04"
        ],
        "fail": [
          "把评审记录换成只有 artifact{kind,id,rev,hash} 四字段的 stub 后 --stage list 仍退 0：stub 能过门说明判据还停在形状层，单测全绿也不算完成",
          "删掉账本里 waiver 事件类型后 --schema 仍退 0：事件条数、字段齐全、其余事件合法都不算完成，闭集外类型本身才是判据",
          "把 grant.recorded 的 payload 去掉 expires_at 后形状表不报错：事件类型在闭集里不等于它的 payload 可核，缺到期字段就不算入账"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "评审记录缺 conclusion/reviewer/at/scope 任一项、或 conclusion 不是 pass 时被拒并点名缺项；四项齐全且 conclusion=pass 才放行；同一条记录两次判定逐字相同"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "review.waived 与 grant.recorded 各写恰好一条事件，payload 含对象/版本/理由/到期/授权来源；同一键重放不追加第二条；闭集外事件类型让 --schema 退 2"
        }
      ],
      "must_not": [
        "不得让缺 conclusion/reviewer/at/scope 的评审记录、或 conclusion 不是 pass 的记录成为放行依据（只能登记为债务）",
        "不得把占位或授权只写成磁盘文件而不写账本事件，也不得把事件写成闭集外的类型",
        "不得为了放行旧账本而放宽 payload 必填字段或把未知事件类型当警告"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/review_placeholder.py",
          "shape": "require_record：结论/评审者与时点/范围摘要四项可核；非 pass 只登记债务，不做放行",
          "req_refs": [
            "REQ-108"
          ],
          "produces": [
            {
              "kind": "symbol",
              "ref": "review_placeholder#require_record",
              "step": "C-03"
            }
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/ledger_core.py",
          "shape": "validate_payload：review.waived / grant.recorded 必须登记形状；未知类型与缺字段一律拒",
          "req_refs": [
            "REQ-110"
          ],
          "produces": [
            {
              "kind": "symbol",
              "ref": "ledger_core#validate_payload",
              "step": "C-04"
            }
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_audit_review_record.py",
          "shape": "四项与非 pass 债务化的正反例；stub 记录必须被拒",
          "req_refs": [
            "REQ-108"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_audit_waiver_events.py",
          "shape": "两条事件的写法、形状表与幂等键",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/review-stub/",
          "shape": "一行 artifact stub 的坏图夹具（AC-132 的输入）",
          "req_refs": [
            "REQ-108"
          ]
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/fixtures/audit/waived/",
          "shape": "含 review.waived 与 grant.recorded 的账本夹具",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/fixtures/audit/waived-bad/",
          "shape": "删掉 waiver 事件类型后的账本夹具（闭集外类型）",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-08",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T01/receipt.md",
          "shape": "施工轮逐条命令、退出码与账本前后摘要",
          "req_refs": [
            "REQ-108"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 23,
          "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"
        },
        "req_refs": [
          "REQ-108",
          "REQ-110"
        ],
        "ac_refs": [
          "AC-132",
          "AC-134"
        ]
      },
      "touches": [
        "review_placeholder",
        "ledger_core"
      ],
      "declarations": {
        "authority_of": [
          "review_placeholder#require_record",
          "ledger_core#validate_payload"
        ],
        "created": [
          {
            "path": "tests/test_audit_review_record.py",
            "reason": "REQ-108 的记录内容与债务化断言"
          },
          {
            "path": "tests/test_audit_waiver_events.py",
            "reason": "REQ-110 的事件写入与形状断言"
          },
          {
            "path": "tests/fixtures/audit/review-stub/",
            "reason": "AC-132 的 stub 评审记录夹具"
          },
          {
            "path": "tests/fixtures/audit/waived/",
            "reason": "AC-134 的 waiver/grant 账本夹具"
          },
          {
            "path": "tests/fixtures/audit/waived-bad/",
            "reason": "AC-134 的闭集外类型反例夹具"
          }
        ],
        "idempotency": {
          "key": [
            "artifact.kind",
            "artifact.id",
            "artifact.rev",
            "artifact.hash"
          ],
          "unique": [
            "reviews/<id>.rev<n>.placeholder.json",
            "账本 (type, object, revision)"
          ],
          "transaction": "占位/授权各 append 一条事件；同一键重放不再追加第二条，也不改既有事件"
        },
        "error_taxonomy": [
          "business_reject",
          "input"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "PRD 注册链：签名身份 + 升版重签",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "重签复用 T01 定的记录与事件身份口径：confirmed_by 与写入者身份只在 prd_registration 一处判定，不能各写一套",
      "prerequisite": [
        "prd_registered(PRD-0001,23)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-133 入口实跑：带 operator 签名的 PRD 在非操作员身份下必须退 2",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist prd check tests/fixtures/audit/identity/PRD-0001.md",
            "expect_exit": 2
          }
        },
        {
          "n": 2,
          "action": "AC-135 入口实跑：升版后 --resign 重算摘要并写新签名，旧签名进历史",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist prd confirm --resign prd/PRD-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "身份绑定单测：by 默认 agent、账本 confirmed_by 与写入者不符即拒、operator 不自造",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_audit_prd_identity",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "重签单测：同内容幂等、旧摘要不符不再是死路、旧签名历史不被覆盖",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_audit_prd_resign",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04"
        ],
        "fail": [
          "把确认命令的 by 默认值留成 operator、账本仍写 confirmed_by=operator：签名能落盘、摘要也对，但身份无法与写入者对上，其余绿都不算完成",
          "改 PRD 正文后再跑 --resign 仍抛 ConfirmationMismatch：“先升 revision”这句提示如果照旧不给可执行路径，重签就没兑现",
          "重复跑 --resign 追加第二条确认事件或改掉旧摘要：幂等不成立时，单次成功不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "confirmation.by 缺省为 agent；账本 payload 的 confirmed_by 与 actor 不一致即退 2；非操作员身份写 operator 被拒并留痕"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "--resign 对当前正文重算摘要并写新签名，旧签名进账本历史；同内容重复执行字节不变；遗留的不符 confirmation 不再阻止重签"
        }
      ],
      "must_not": [
        "不得把 confirmation.by 默认成 operator，也不得让工具代填 operator",
        "不得在重签时改写正文、REQ/AC 或覆盖旧签名（旧签名只能进历史）",
        "不得要求人手删机器块或手填摘要才能完成升版重签"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/prd.py",
          "shape": "check/confirm 接线：身份判定、--resign 分支、拒绝文案指出真实缺失步骤",
          "req_refs": [
            "REQ-109",
            "REQ-111"
          ],
          "produces": [
            {
              "kind": "symbol",
              "ref": "prd#confirm",
              "step": "C-04"
            }
          ],
          "consumes": [
            {
              "kind": "symbol",
              "ref": "review_placeholder#require_record"
            }
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/prd_registration.py",
          "shape": "确认写盘的 service 边界：写入者身份与账本 confirmed_by 同源判定，旧签名留史",
          "req_refs": [
            "REQ-109"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_audit_prd_identity.py",
          "shape": "身份默认值、账本一致性、越权代签拒绝",
          "req_refs": [
            "REQ-109"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_audit_prd_resign.py",
          "shape": "升版重签、旧签名历史与同内容幂等",
          "req_refs": [
            "REQ-111"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/identity/",
          "shape": "带 operator 签名但写入者非 operator 的 PRD 夹具（AC-133 的输入）",
          "req_refs": [
            "REQ-109"
          ]
        },
        {
          "id": "D-06",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T02/receipt.md",
          "shape": "施工轮命令、退出码与 confirmation 前后摘要",
          "req_refs": [
            "REQ-109"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 23,
          "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"
        },
        "req_refs": [
          "REQ-109",
          "REQ-111"
        ],
        "ac_refs": [
          "AC-133",
          "AC-135"
        ]
      },
      "touches": [
        "prd",
        "prd_registration"
      ],
      "declarations": {
        "authority_of": [
          "prd#check_file",
          "prd#confirm",
          "prd_registration#write_confirmation"
        ],
        "created": [
          {
            "path": "tests/test_audit_prd_identity.py",
            "reason": "REQ-109 的身份与账本一致性断言"
          },
          {
            "path": "tests/test_audit_prd_resign.py",
            "reason": "REQ-111 的重签与幂等断言"
          },
          {
            "path": "tests/fixtures/audit/identity/",
            "reason": "AC-133 的身份反例夹具"
          }
        ],
        "idempotency": {
          "key": [
            "prd_id",
            "revision",
            "digest"
          ],
          "unique": [
            "confirmation（每版一条当前签名）",
            "账本 (type, prd_id, revision)"
          ],
          "transaction": "重签 = 旧签名入历史 + 写新签名 + append 一条事件；同内容重放不改字节"
        },
        "time": {
          "clock": "事件时点用带时区 ISO-8601，由命令行注入，不读墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "确认时点写进 confirmation.at 与账本 payload.at"
        },
        "error_taxonomy": [
          "business_reject",
          "conflict",
          "input"
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "图纸链：AC 可解析门 fail-closed + 入口生产者",
      "kind": "build",
      "depends_on": [
        "T02"
      ],
      "order_reason": "两道门都要按“已注册事实 + 真实身份”判：AC 门要解析到模块、入口门要认声明与任务覆盖，身份口径由 T02 先定",
      "prerequisite": [
        "prd_registered(PRD-0001,23)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-136 入口实跑：没有 src/ 的根做图纸校验必须因解析不到模块退 2",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list",
            "expect_exit": 2
          }
        },
        {
          "n": 2,
          "action": "AC-137 入口实跑：声明了 -m 入口却无模块声明与任务覆盖的图必须退 2",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list",
            "expect_exit": 2
          }
        },
        {
          "n": 3,
          "action": "AC 可解析门单测：缺源码树、模块前缀命中、判不了即拒三种事实",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_audit_drawing_ac_gate",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "入口生产者单测：-m 模块未声明、无任务 created/authority 覆盖、is_new 不豁免",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_audit_entry_producer",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04"
        ],
        "fail": [
          "在没有 src/ 的夹具根上把严格门短路成“无源码树即通过”：图纸能出、结构全绿，但 REQ-64 的严格门整段失效，其余绿都不算完成",
          "让 is_new 文件跳过属主判定：入口有 created_by、e2e 也齐，但“有人交付”仍是自证，属主豁免不算完成",
          "把入口模块只在 entrypoints 自身里解析：invoke 与步骤逐字相同，缺少本图 modules 声明或任务覆盖时仍必须拒"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "缺 src/ 的根不再短路：按 modules[].path_prefix 判可解析性，判不了就退 2 并点名 AC；能解析到的 AC 不退 2"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "入口 invoke 的 -m 模块必须既在本图 modules 又被某任务 created/authority 覆盖；is_new 文件不豁免；缺任一项退 2"
        }
      ],
      "must_not": [
        "不得用目录存在性（src/ 或 tests/）短路 AC 可解析门",
        "不得让 is_new 或新建文件绕过入口生产者与属主判定",
        "不得把“入口 invoke 在 entrypoints 里能找到自己”当成有人交付"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/drawing.py",
          "shape": "AC 可解析门 fail-closed：按 modules[].path_prefix 解析，判不了即拒，不再因缺 src/ 整段关闭",
          "req_refs": [
            "REQ-112",
            "REQ-113"
          ],
          "produces": [
            {
              "kind": "symbol",
              "ref": "drawing#check_file",
              "step": "C-03"
            }
          ],
          "consumes": [
            {
              "kind": "symbol",
              "ref": "review_placeholder#require_record"
            },
            {
              "kind": "symbol",
              "ref": "prd#confirm"
            }
          ],
          "not_consumed": {
            "owner": "supervisor",
            "reason": "check_file 的消费者是校验器 CLI 与 closure，图内没有依赖本图的后置任务；豁免由督导复核，不改成自消费"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/drawing_selfproof.py",
          "shape": "入口生产者：invoke 的 -m 模块须有本图声明与任务 created/authority 覆盖",
          "req_refs": [
            "REQ-113"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_audit_drawing_ac_gate.py",
          "shape": "缺 src、前缀命中、判不了即拒三组事实",
          "req_refs": [
            "REQ-112"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_audit_entry_producer.py",
          "shape": "无本地声明的 CLI 入口、无任务覆盖、is_new 不豁免",
          "req_refs": [
            "REQ-113"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/no-src/",
          "shape": "没有 src/ 的图纸夹具（AC-136 的输入）",
          "req_refs": [
            "REQ-112"
          ]
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/fixtures/audit/ghost-entry/",
          "shape": "声明了 -m 入口却无人交付的图纸夹具（AC-137 的输入）",
          "req_refs": [
            "REQ-113"
          ]
        },
        {
          "id": "D-07",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T03/receipt.md",
          "shape": "施工轮命令、退出码与两份夹具的拒绝码",
          "req_refs": [
            "REQ-112"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 23,
          "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"
        },
        "req_refs": [
          "REQ-112",
          "REQ-113"
        ],
        "ac_refs": [
          "AC-136",
          "AC-137"
        ]
      },
      "touches": [
        "drawing",
        "drawing_selfproof"
      ],
      "declarations": {
        "authority_of": [
          "drawing#check_file",
          "drawing_selfproof#check_selfproof"
        ],
        "created": [
          {
            "path": "tests/test_audit_drawing_ac_gate.py",
            "reason": "REQ-112 的 fail-closed 断言"
          },
          {
            "path": "tests/test_audit_entry_producer.py",
            "reason": "REQ-113 的生产者断言"
          },
          {
            "path": "tests/fixtures/audit/no-src/",
            "reason": "AC-136 的缺源码树夹具"
          },
          {
            "path": "tests/fixtures/audit/ghost-entry/",
            "reason": "AC-137 的无人交付入口夹具"
          }
        ],
        "error_taxonomy": [
          "business_reject",
          "input"
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "里程碑链：上游只认已注册版本",
      "kind": "build",
      "depends_on": [
        "T02"
      ],
      "order_reason": "上游“已注册的那一版”由 T02 的注册与确认链产生：先有可核 pin，才谈得上只认它并三方核对",
      "prerequisite": [
        "prd_registered(PRD-0001,23)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-138 入口实跑：工作稿与已注册版本不一致时里程碑校验必须退 2",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist milestones check --root tests/fixtures/audit/stale-prd",
            "expect_exit": 2
          }
        },
        {
          "n": 2,
          "action": "上游来源单测：只读账本已注册的 PRD 内容，不读工作稿，读不到即拒",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_audit_milestones_upstream",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "三方 pin 单测：计划 pin、账本 prd_hash、ARCH 所钉 hash 三者要一致",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_audit_milestones_pin",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03"
        ],
        "fail": [
          "把工作稿与已注册版本改成一致后再跑，却仍读工作稿路径：两种输入都绿说明判据没换源，不算完成",
          "计划 pin 与账本 prd_hash 不一致时只报 warning：里程碑照样确认、条数也对，三方核对没成立就不算完成",
          "账本读不到时退回工作稿：fail-open 与“读不到即拒”相反，这条路径绿了也不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "确认与校验都从账本取已注册的 PRD 版本（内容 hash 与 prd.registered 事件一致）；工作稿与它不一致即退 2，工作稿一致也不作为判据"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-03",
          "assert": "计划 pin、账本 prd_hash、ARCH 所钉 prd hash 三者任一不符即拒；读不到任何一侧按不可证拒"
        }
      ],
      "must_not": [
        "不得把 PRD Markdown 工作稿当上游事实（工作稿只用于提出新版本）",
        "不得在计划 pin 与账本不一致时降级为警告或只打印差异",
        "不得在账本不可读时退回工作稿继续确认（fail-closed）"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/milestones.py",
          "shape": "确认与校验的上游取值改为账本已注册版本，三方 pin 逐项核对",
          "req_refs": [
            "REQ-114"
          ],
          "produces": [
            {
              "kind": "symbol",
              "ref": "milestones#check",
              "step": "C-02"
            }
          ],
          "consumes": [
            {
              "kind": "symbol",
              "ref": "prd#confirm"
            }
          ],
          "not_consumed": {
            "owner": "supervisor",
            "reason": "check 的消费者是里程碑 CLI 与 prd_revision，图内没有依赖本图的后置任务；豁免由督导复核，不改成自消费"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_audit_milestones_upstream.py",
          "shape": "工作稿与已注册版本不一致、账本不可读两组拒绝",
          "req_refs": [
            "REQ-114"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_audit_milestones_pin.py",
          "shape": "计划 pin / 账本 prd_hash / ARCH 所钉 hash 三方不一致",
          "req_refs": [
            "REQ-114"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/fixtures/audit/stale-prd/",
          "shape": "工作稿被改而账本仍是旧版本的夹具（AC-138 的输入）",
          "req_refs": [
            "REQ-114"
          ]
        },
        {
          "id": "D-05",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T04/receipt.md",
          "shape": "施工轮命令、退出码与三方 hash 对照",
          "req_refs": [
            "REQ-114"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 23,
          "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"
        },
        "req_refs": [
          "REQ-114"
        ],
        "ac_refs": [
          "AC-138"
        ]
      },
      "touches": [
        "milestones"
      ],
      "declarations": {
        "authority_of": [
          "milestones#check"
        ],
        "created": [
          {
            "path": "tests/test_audit_milestones_upstream.py",
            "reason": "REQ-114 的上游来源断言"
          },
          {
            "path": "tests/test_audit_milestones_pin.py",
            "reason": "REQ-114 的三方 pin 断言"
          },
          {
            "path": "tests/fixtures/audit/stale-prd/",
            "reason": "AC-138 的工作稿漂移夹具"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "不读墙钟；只比内容 hash 与事件 seq",
          "input_hash": "账本 prd.registered.prd_hash 与 arch 所钉 hash"
        },
        "error_taxonomy": [
          "business_reject",
          "not_found"
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "影响面：通道④在 milestone_confirm 可达（N1）",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "通道④ 判的是 T01 写入账本的 grant 事件（对象/范围/到期），先有可核的事件形状，才谈得上“授权可用”",
      "prerequisite": [
        "prd_registered(PRD-0001,23)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "通道④ 单测：scope.milestones 命中的授权在 milestone_confirm 可用、在 milestone_close 仍挡",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_audit_impact_channel",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "入口实跑：授权夹具上 impact status 的通道可用性与 check_hold 同源",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.impact status --root tests/fixtures/audit/grant-channel",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "AC-134 复跑：授权事件必须先过账本事件闭集与 payload 形状（通道④ 的前提）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03"
        ],
        "fail": [
          "把 grant_allows 改成“给了 milestone 就一律返回授权”：status 说可用、也不挡了，但过期授权同样放行，绿了也不算完成",
          "status 说通道④可用而 check_hold 在 milestone_confirm 仍挡：两处各写一套规则时，任一处绿都不算完成",
          "把 affected.milestones 清空来绕开 hold：记录能过、确认也过，但授权根本没被用上，不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "minor 记录 + scope.milestones 含目标里程碑时 milestone_confirm 不再被挡；同一状态下 milestone_close 仍报影响面 hold；过期授权不放行"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "impact status 报的通道可用性与 check_hold 同源：说可用的通道对应点不挡，说不可用的不得偷偷放行；一次判定函数派生两处"
        }
      ],
      "must_not": [
        "不得用清空 affected.milestones 或放宽 hold 来让通道“能用”",
        "不得让 status 的通道表与 check_hold 各写一套判据",
        "不得让过期或范围不覆盖的授权被当成可用通道"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/arch_impact.py",
          "shape": "grant_allows 接受里程碑上下文；通道可用性与 check_hold 同源（一次判定派生两处）",
          "req_refs": [
            "REQ-110"
          ],
          "produces": [
            {
              "kind": "symbol",
              "ref": "arch_impact#grant_allows",
              "step": "C-01"
            }
          ],
          "consumes": [
            {
              "kind": "symbol",
              "ref": "ledger_core#validate_payload"
            }
          ],
          "not_consumed": {
            "owner": "supervisor",
            "reason": "grant_allows 的消费者是 milestones 的 check_hold 与 impact status，图内没有依赖本图的后置任务；豁免由督导复核"
          },
          "infrastructure": {
            "owner": "supervisor",
            "reason": "N1 修复没有独占 REQ（属 REQ-110“授权可用”那一半），按基础设施登记，owner 由督导复核"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_audit_impact_channel.py",
          "shape": "四条通道正反例；confirm 通过而 close 仍挡的主场景",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/fixtures/audit/grant-channel/",
          "shape": "scope.milestones=[M6] 的有效授权夹具",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/fixtures/audit/grant-expired/",
          "shape": "已过期授权的反例夹具",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/grant-bad-shape/",
          "shape": "缺 expires_at/owner 的坏授权夹具",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-06",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T05/receipt.md",
          "shape": "施工轮命令、退出码与 status 前后通道表",
          "req_refs": [
            "REQ-110"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 23,
          "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"
        },
        "req_refs": [
          "REQ-110"
        ],
        "ac_refs": [
          "AC-134"
        ]
      },
      "touches": [
        "arch_impact"
      ],
      "declarations": {
        "authority_of": [
          "arch_impact#grant_allows",
          "arch_impact#check_hold"
        ],
        "created": [
          {
            "path": "tests/test_audit_impact_channel.py",
            "reason": "N1 的通道正反例"
          },
          {
            "path": "tests/fixtures/audit/grant-channel/",
            "reason": "有效授权夹具"
          },
          {
            "path": "tests/fixtures/audit/grant-expired/",
            "reason": "过期授权反例"
          },
          {
            "path": "tests/fixtures/audit/grant-bad-shape/",
            "reason": "坏形状授权反例"
          }
        ],
        "idempotency": {
          "key": [
            "grant_id"
          ],
          "unique": [
            "arch/grants/<grant_id>.json"
          ],
          "transaction": "只读授权文件；判定不改写任何授权或影响面记录"
        },
        "error_taxonomy": [
          "business_reject",
          "conflict"
        ]
      }
    }
  ]
}
```
