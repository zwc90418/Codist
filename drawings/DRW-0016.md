# DRW-0016 M6 审计缺口修复（草案 rev2）

> 本稿是 `DRW-0016` rev2 候选（`codist/drawing@6`，M6，钉 PRD-0001 rev26 / ARCH-0001 rev12），
> 覆盖 REQ-108…REQ-116 与 AC-132…AC-140；不是 `drawings/DRW-0016.md`，注册由督导做。
>
> **本图是施工合同，不是交付收据。** 9 条验收全部是 `cases` 形态（REQ-115），
> 每条 AC 由**唯一一个任务整条认领**，认领任务的 steps 逐组执行该 AC 的 case 类；
> 真正的逐 case 执行与逐 case 留痕在收口（`codist.closure`，REQ-116），出图只做静态检查，
> 不执行任何 case。收据落 `dispatch/DRW-0016/T01…T06/receipt.md`。
>
> 任务按「一个交付理由」切开：T01 cases 契约与执行（闭包侧）、T02 评审记录与签名身份（PRD 签名侧）、
> T03 豁免/授权入账与重签（账本事件与重签侧）、T04 AC 可解析门与入口生产者（出图侧）、
> T05 上游 pin 与里程碑确认（里程碑侧）、T06 影响面通道④（基础设施，无独占 REQ）。
> 依赖：T01 是入口；T02…T06 全部 `depends_on:["T01"]`（T06 也必须是 T01 的下游，否则从 `entry`
> 不可达，报 `E_ENTRY_UNREACHABLE`——它不是一条可选的边，见 `notes.md` §rev2）。
>
> `steps` 与 `done_when.evidence` 里的命令一律 `{python} -m ...` 形态，不出现盘符与绝对路径。
>
> **T06 的 traces 说明**：T06 是基础设施修复，没有独占 REQ；`codist/drawing@6` 要求每个任务至少
> 1 条 req + 1 条 ac（`E_TRACE_EMPTY`），且 traces 里的 req 必须有交付物回指（`E_DELIVERABLE_NO_REQ`），
> 所以它的 traces 写 `REQ-110` / `AC-134` 作为复跑前提，代码交付物一律按 `infrastructure{owner,reason}`
> 登记——这不是第二条认领：AC-134 的整条认领人是 T03，T06 只有收据回指 REQ-110。
>
> **pin 漂移（核稿时实测，注册前必须处理）**：核稿过程中账本已前进到 **PRD-0001 rev27**
> （`6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff`，seq 202）与
> **ARCH-0001 rev13**（`a5482b66781028a05618c78ad045aca1226bf56719a7fd2916139173e02c1741`，seq 203），
> `docs/plan.milestones.json` 也已钉这一对。本块的 `prd`/`architecture.arch` 按任务书写的仍是
> rev26 / rev12；注册前若不换成 rev27 / rev13，`--stage list` 会报 `E_ARCH_STALE`（REQ-114 的三方 pin 也不成立）。
>
> **已知上游缺口（不在本图写权内）**：`reviews/PRD-0001.rev26.review.json` 与
> `reviews/DRW-0016.rev1.placeholder.json` 两条前置记录只能由督导/操作员补齐；
> 补齐前 `--stage list` 各报一条 block，本图其余判据已全绿。详见 `dispatch/DRW-0016/notes.md`。

<!-- codist-drawing:begin -->
```codist-drawing
{
  "schema": "codist/drawing@6",
  "drawing_id": "DRW-0016",
  "revision": 1,
  "milestone": "M6",
  "title": "M6 审计缺口修复：cases 契约/评审可核/签名身份/豁免入账/AC 门/上游 pin/通道④",
  "prd": {
    "id": "PRD-0001",
    "rev": 28,
    "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
  },
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 14,
      "hash": "95b368277f247de1aa86a8e26c782bcef71dd830fce4fc486a714e98a2441667"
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
        "id": "closure",
        "layer": "service",
        "path_prefix": "src/codist/closure.py",
        "responsibility": "收口的 case 执行器：按声明顺序逐条跑 case、逐条进收据，setup 先跑且失败即阻断",
        "change_reason": "M6/REQ-116：现在收口只认一条命令的退出码，认不出 case 级的通过与否"
      },
      {
        "id": "closure_model",
        "layer": "domain",
        "path_prefix": "src/codist/closure_model.py",
        "responsibility": "cases 契约的纯判定：编号唯一且 cN、setup 只在验收级、cmd 可移植、整条 AC 认领",
        "change_reason": "M6/REQ-115：验收契约要能表达成对判据，判定必须与执行分开"
      },
      {
        "id": "prd_schema",
        "layer": "domain",
        "path_prefix": "src/codist/prd_schema.py",
        "responsibility": "PRD 机器块的 cases 形状：criterion 必须逐字点名每个 case id，缺一条即拒",
        "change_reason": "M6/REQ-115：AC-139 的四条反例都落在 PRD 侧的契约校验"
      },
      {
        "id": "drawing_selfproof",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_selfproof.py",
        "responsibility": "出图只做静态检查（声明完整与可解析，不执行 case）；入口 invoke 的 -m 模块必须有本图声明与任务覆盖",
        "change_reason": "M6/REQ-116 与 REQ-113：出图不许替收口执行 case，入口也不许自证"
      },
      {
        "id": "review_placeholder",
        "layer": "service",
        "path_prefix": "src/codist/review_placeholder.py",
        "responsibility": "评审记录门：conclusion/reviewer/at/scope 四项可核；非 pass 只登记债务，不做放行",
        "change_reason": "M6/REQ-108：一行 artifact stub 就能过门，评审记录必须可核"
      },
      {
        "id": "prd",
        "layer": "cli",
        "path_prefix": "src/codist/prd.py",
        "responsibility": "PRD 的 CLI：check/confirm 接线、by 默认值、--resign 分支与退出码",
        "change_reason": "M6/REQ-109 与 REQ-111：by 默认 operator 是伪造，重签路径不存在"
      },
      {
        "id": "prd_registration",
        "layer": "service",
        "path_prefix": "src/codist/prd_registration.py",
        "responsibility": "PRD 确认写盘的 service 边界：confirmed_by 与 validator 两个字段在同一处分开写",
        "change_reason": "M6/REQ-109：身份与账本 payload 必须同源，越权代签要留痕"
      },
      {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "账本 payload 校验入口：review.waived / grant.recorded 必须登记形状，未知类型与缺字段一律拒",
        "change_reason": "M6/REQ-110：占位与授权各写一条可核事件，闭集外类型必须在入口被拒"
      },
      {
        "id": "drawing",
        "layer": "cli",
        "path_prefix": "src/codist/drawing.py",
        "responsibility": "图纸 CLI 与 AC 可解析门：按 modules[].path_prefix 判，判不了即拒（fail-closed）",
        "change_reason": "M6/REQ-112：冷启动项目正是没有 src/ 的项目，缺目录不等于通过"
      },
      {
        "id": "milestones",
        "layer": "service",
        "path_prefix": "src/codist/milestones.py",
        "responsibility": "里程碑确认门：上游只认账本里已注册的那一版，并三方核对 pin",
        "change_reason": "M6/REQ-114：现在读的是 Markdown 工作稿，未确认内容被当成上游事实"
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
        "invoke": "{python} -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "resolution_by": [
          "T04"
        ],
        "e2e": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.prd check tests/fixtures/audit/identity/PRD-0001.md --stage list",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "resolution_by": [
          "T01"
        ],
        "e2e": {
          "cmd": "{python} -m codist.prd check tests/fixtures/audit/identity/PRD-0001.md --stage list",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.closure check --milestone M6",
        "auth": "none",
        "limits": {
          "timeout_s": 300
        },
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M6",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "resolution_by": [
          "T03"
        ],
        "e2e": {
          "cmd": "{python} -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T03",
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
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.milestones check --root tests/fixtures/audit/stale-prd",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.milestones check --root tests/fixtures/audit/stale-prd",
          "expect_exit": 2
        }
      },
      {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T06",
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
        "to": "drawing_selfproof#check_cases_static",
        "negative_case": "断开静态判定时，AC 的 cases 声明不全的图仍能从出图口过门",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.CasesContract",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/audit/cases-unbound/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-01",
        "to": "drawing#check_file",
        "negative_case": "断开 fail-closed 时没有 src/ 的根让 AC 可解析门整段静默通过",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.AcResolvability",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-03",
        "from": "drawing#check_file",
        "to": "drawing_selfproof#check_selfproof",
        "negative_case": "断开生产者判定时声明了 -m 入口却无人交付的图仍被放行",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.EntryProducer",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-04",
        "from": "entrypoint:EP-02",
        "to": "prd#check_file",
        "negative_case": "断开身份判定时 by=operator 且无授权来源的 PRD 仍退 0",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.SignIdentity",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd check tests/fixtures/audit/identity/PRD-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-05",
        "from": "prd#check_file",
        "to": "review_placeholder#require_record",
        "negative_case": "断开四项校验时一行 artifact stub 仍被当成评审放行",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.drawing check tests/fixtures/audit/review-stub/DRW-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-06",
        "from": "prd#check_file",
        "to": "prd_schema#check_cases_contract",
        "negative_case": "断开契约判定时 criterion 漏掉某个 case 编号的 AC 仍能过 prd check",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.CasesContract",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd check tests/fixtures/audit/cases-unbound/PRD-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-03",
        "to": "closure#run_cases",
        "negative_case": "断开逐条执行时一条 case 失败仍被多数通过掩盖成通过",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.CasesExecution",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.closure check --milestone M6",
          "expect_exit": 2
        }
      },
      {
        "id": "W-08",
        "from": "closure#run_cases",
        "to": "closure_model#case_results",
        "negative_case": "断开收据模型时 case 的期望退出码不符也写不出失败条目",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.CasesExecution",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.closure check --milestone M6",
          "expect_exit": 2
        }
      },
      {
        "id": "W-09",
        "from": "closure#run_cases",
        "to": "prd_schema#check_cases_contract",
        "negative_case": "两条 case 用同一个编号时收口照跑，契约判定没拦住",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.CasesContract",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd check tests/fixtures/audit/cases-unbound/PRD-0001.md --stage list",
          "expect_exit": 2
        }
      },
      {
        "id": "W-10",
        "from": "entrypoint:EP-04",
        "to": "prd#confirm",
        "negative_case": "断开重签时摘要不符的旧 confirmation 让升版后永久无法签",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.Resign",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd confirm --resign tests/fixtures/audit/resign-missing/PRD-0001.md",
          "expect_exit": 2
        }
      },
      {
        "id": "W-11",
        "from": "prd#confirm",
        "to": "prd_registration#write_confirmation",
        "negative_case": "断开写盘 helper 时账本 confirmed_by 与写入者身份无法对上",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.SignIdentity",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd confirm --resign tests/fixtures/audit/resign-missing/PRD-0001.md",
          "expect_exit": 2
        }
      },
      {
        "id": "W-12",
        "from": "prd#confirm",
        "to": "prd#resign",
        "negative_case": "断开重签分支时同内容重复执行会追加第二条确认事件",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.Resign",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.prd confirm --resign tests/fixtures/audit/resign-missing/PRD-0001.md",
          "expect_exit": 2
        }
      },
      {
        "id": "W-13",
        "from": "entrypoint:EP-05",
        "to": "ledger_core#validate_payload",
        "negative_case": "断开形状表时闭集外的 waiver/grant 事件类型仍能过 --schema",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.WaiverGrant",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived-bad",
          "expect_exit": 2
        }
      },
      {
        "id": "W-14",
        "from": "entrypoint:EP-06",
        "to": "milestones#check",
        "negative_case": "断上游核对时未注册的 PRD 工作稿被当成已注册事实确认里程碑",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_audit_fixes.UpstreamPin",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.milestones check --root tests/fixtures/audit/stale-prd",
          "expect_exit": 2
        }
      },
      {
        "id": "W-15",
        "from": "entrypoint:EP-07",
        "to": "arch_impact#grant_allows",
        "negative_case": "断开通道④ 时 scope.milestones 命中的授权在 status 里仍报 0 条可用",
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
      "REQ-114",
      "REQ-115",
      "REQ-116"
    ],
    "ac_refs": [
      "AC-132",
      "AC-133",
      "AC-134",
      "AC-135",
      "AC-136",
      "AC-137",
      "AC-138",
      "AC-139",
      "AC-140"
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
      "module": "closure",
      "to_drawing": "DRW-0016",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0016/notes.md#T01"
    },
    {
      "module": "closure_model",
      "to_drawing": "DRW-0016",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0016/notes.md#T01"
    },
    {
      "module": "prd_schema",
      "to_drawing": "DRW-0016",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0016/notes.md#T01"
    },
    {
      "module": "drawing_selfproof",
      "to_drawing": "DRW-0016",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0016/notes.md#T01"
    },
    {
      "module": "review_placeholder",
      "to_drawing": "DRW-0016",
      "to_task": "T02",
      "capability_ref": "dispatch/DRW-0016/notes.md#T02"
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
      "module": "ledger_core",
      "to_drawing": "DRW-0016",
      "to_task": "T03",
      "capability_ref": "dispatch/DRW-0016/notes.md#T03"
    },
    {
      "module": "drawing",
      "to_drawing": "DRW-0016",
      "to_task": "T04",
      "capability_ref": "dispatch/DRW-0016/notes.md#T04"
    },
    {
      "module": "milestones",
      "to_drawing": "DRW-0016",
      "to_task": "T05",
      "capability_ref": "dispatch/DRW-0016/notes.md#T05"
    },
    {
      "module": "arch_impact",
      "to_drawing": "DRW-0016",
      "to_task": "T06",
      "capability_ref": "dispatch/DRW-0016/notes.md#T06"
    }
  ],
  "tasks": [
    {
      "task_id": "T01",
      "title": "AC cases 契约落地：逐条执行、逐条入收据、setup 阻断、整条认领",
      "kind": "build",
      "depends_on": [],
      "order_reason": "唯一无依赖任务：cases 契约的形状与逐条执行口径是其余全部验收认领的前提，先定判据再谈各自的 REQ",
      "prerequisite": [
        "prd_registered(PRD-0001,26)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-140 入口实跑：收口按 case 逐条执行并逐条留痕（c1…c7 七条断言在同一组里）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.closure check --milestone M6",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "AC-140 的静态面实跑：AC 全为 cases 形态的图从出图口过门，且出图不执行任何 case",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "AC-139 的契约面实跑：CasesContract 的 c1…c5（合法通过、漏编号、重复编号、不可移植命令、setup 层级）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_audit_fixes.CasesContract",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "AC-140 的收据面实跑：CasesExecution 的 c1…c7（全过、未执行、退出码不符、两次收据逐字相同、setup 失败阻断、setup 进收据、整条认领）",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_audit_fixes.CasesExecution",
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
          "把执行顺序改成并行或先跑 case 再跑 setup：全部 case 退出码都对，但 setup 失败时仍跑了 case，这条不算完成",
          "收据里只写「通过」不写每条 case 的编号与实际退出码：整组绿也不算完成，逐条留痕才是判据",
          "让出图校验顺手执行 case：出图退 0、AC 也真的跑过，但出图与收口的分工已被破坏，同样不算完成",
          "两条 case 共用编号、或 criterion 漏点名某个编号时仍收口：契约判定失守时，执行面全绿也不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "criterion 漏掉任一 case 编号、两条 case 共用编号、编号不是 cN、cmd 带盘符或绝对路径、setup 写进 case 里，五种形态各自被拒并点名；合法 cases 验收通过"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "全部 case 符合期望才算通过；未执行的 case、退出码不符的 case 都让该验收不通过并点名是哪条；setup 非 0 时一条 case 都不跑；同一成品两次收据除时间字段外逐字相同"
        }
      ],
      "must_not": [
        "不得让多数 case 通过就把整条验收判成通过，也不得因某条 case 未执行而默认算过",
        "不得在 setup 失败后继续执行任何 case，或把 setup 的结果排除在收据之外",
        "不得让出图校验执行 case（出图只判声明完整与可解析），也不得把出图退 0 当成 case 跑过",
        "不得只认领一条 case 就宣称该验收有认领人；一条 AC 必须由某个任务整条认领"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/closure.py",
          "shape": "run_cases：先跑验收级 setup（结果也进收据），再按声明顺序逐条跑 case 并比对退出码；每条 case 的编号、实际退出码、期望退出码与结论进收据；setup 非 0 则不跑任何 case 且该验收不通过",
          "req_refs": [
            "REQ-116"
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/closure_model.py",
          "shape": "纯判定（不读盘）：case 编号唯一且为 cN、setup 只在验收级、cmd 无盘符与绝对路径、criterion 逐字点名每个 case 编号、一条 AC 必须整条被认领",
          "req_refs": [
            "REQ-115"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/prd_schema.py",
          "shape": "PRD 机器块的 cases 形状校验：cN 形式与唯一性、setup 只能写在验收级、命令可移植、criterion 缺哪个编号就点名哪个；与 closure_model 共用同一份判据，不另写一套",
          "req_refs": [
            "REQ-115"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "src/codist/drawing_selfproof.py",
          "shape": "出图侧的 cases 静态检查：只判声明完整与可解析，绝不执行 case；REQ-64 的严格门照旧，不因目录不存在而关闭",
          "req_refs": [
            "REQ-116"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_audit_fixes.py",
          "shape": "在既有红骨架上补齐 CasesContract（c1…c5）与 CasesExecution（c1…c7）两组断言：构造夹具 → 跑命令 → 断言退出码与副作用，不用 skipTest 或空断言凑绿",
          "req_refs": [
            "REQ-115",
            "REQ-116"
          ]
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/fixtures/audit/cases-static/",
          "shape": "scope 内的 AC 全部为 cases 形态的图纸夹具：出图静态检查必须退 0，且夹具里的 case 命令一次都不被执行",
          "req_refs": [
            "REQ-116"
          ]
        },
        {
          "id": "D-07",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T01/receipt.md",
          "shape": "逐条命令与退出码、setup 的每条命令与结果、两次收口收据的逐字节对照（时间字段除外）",
          "req_refs": [
            "REQ-115",
            "REQ-116"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 28,
          "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
        },
        "req_refs": [
          "REQ-115",
          "REQ-116"
        ],
        "ac_refs": [
          "AC-139",
          "AC-140"
        ]
      },
      "touches": [
        "output",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "closure#run_cases",
          "closure_model#case_results",
          "prd_schema#check_cases_contract",
          "drawing_selfproof#check_cases_static"
        ],
        "created": [
          {
            "path": "tests/fixtures/audit/cases-static/",
            "reason": "AC-140 的出图静态面夹具（不执行 case 的证明）"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "不读墙钟：收据里的时间字段由命令行注入，其余逐字节稳定",
          "input_hash": "cases 声明与逐条 case 结果的稳定摘要"
        },
        "error_taxonomy": [
          "business_reject",
          "input"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "评审记录可核 + 签名身份绑定（by 默认 agent，代签要授权）",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "身份与评审记录都写在 T01 定的 cases 契约之上：先有「哪条验收、哪个任务认领」，才谈得上谁签的字",
      "prerequisite": [
        "prd_registered(PRD-0001,26)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-132 实跑：ReviewRecord 的 c1…c4（四项齐全放行、stub 被拒、fail 不成放行依据、无时区被拒）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "AC-133 实跑：SignIdentity 的 c1…c5（by 默认 agent、冒称 operator 被拒、无授权代签被拒、授权后三方事实可读、只读可复算）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_audit_fixes.SignIdentity",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "入口实跑：带 operator 签名而无授权来源的 PRD 在 prd check 下必须退 2",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.prd check tests/fixtures/audit/identity/PRD-0001.md --stage list",
            "expect_exit": 2
          }
        },
        {
          "n": 4,
          "action": "入口实跑：升版后 --resign 重算摘要并写新签名（旧签名不被覆盖），同内容重放字节不变",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md",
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
          "把 confirmation.by 的默认值留成 operator、账本仍写 confirmed_by=operator：签名能落盘、摘要也对，但身份无法与写入者对上，其余绿都不算完成",
          "让 confirmed_by 与 validator 互相顶替（只留一个字段）：账本读得出一个名字，却读不出「谁签的」与「哪个工具写的」，不算完成",
          "只写 conclusion 的 stub 记录仍被当放行依据：四个字段里有三个空着却过门，说明判据还停在形状层",
          "改 PRD 正文后再跑 --resign 仍抛 ConfirmationMismatch：提示「先升 revision」却不给可执行的重签路径，重签就没兑现"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "四项齐全且 conclusion=pass 的记录可放行；只写结论的 stub、conclusion=fail、at 不带时区三种记录各自被拒（真实非零退出码与账本副作用），fail 只登记为债务"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "无授权时 confirmation.by 与账本 confirmed_by 都是 agent，而同一事实里的 validator 仍是 codist.<module>；手写 operator 无授权来源被拒并留痕；操作员授权后三个事实可分别读出"
        }
      ],
      "must_not": [
        "不得把 confirmation.by 默认成 operator，也不得让工具代填 operator 或接受无授权来源的 operator 署名",
        "不得把 confirmed_by 与 validator 混用一个字段，或让其中一个顶替另一个",
        "不得让缺 conclusion/reviewer/at/scope 任一项、或 conclusion 不是 pass 的记录成为放行依据（只能登记为债务）",
        "不得要求人手删机器块或手填摘要才能完成重签"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/review_placeholder.py",
          "shape": "require_record：conclusion（pass/pass-with-notes/fail）、reviewer（身份与独立性声明）、at（带时区）、scope（被评对象的 REQ/AC 摘要）四项可核；缺项或非 pass 只登记债务，不做放行依据",
          "req_refs": [
            "REQ-108"
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/prd.py",
          "shape": "check/confirm 接线：by 是显式参数且默认 agent、账本 payload 同时写 confirmed_by 与 actor/validator、不一致即拒；--resign 是 confirm 的一个分支",
          "req_refs": [
            "REQ-109"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/prd_registration.py",
          "shape": "确认写盘的 service 边界：写入者身份与账本 confirmed_by 同源判定，validator 只记执行工具；越权代签被拒并留痕，授权来源进 payload",
          "req_refs": [
            "REQ-109"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_audit_fixes.py",
          "shape": "补齐 ReviewRecord（c1…c4）与 SignIdentity（c1…c5）两组断言：构造记录/PRD 夹具 → 跑命令 → 断言退出码与账本副作用，不断言文案",
          "req_refs": [
            "REQ-108",
            "REQ-109"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/identity/",
          "shape": "带 operator 署名但没有授权来源的 PRD 夹具（AC-133 c2/c3 的输入），以及一份授权后可比对的正当代签夹具",
          "req_refs": [
            "REQ-109"
          ]
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/fixtures/audit/resign/",
          "shape": "已升版、既有 confirmation 摘要与新正文不符的 PRD 夹具：--resign 必须重算摘要、写新签名并保留旧签名历史",
          "req_refs": [
            "REQ-111"
          ]
        },
        {
          "id": "D-07",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T02/receipt.md",
          "shape": "逐条命令与退出码、confirmation 与账本 payload 的前后摘要、越权代签被拒时留下的痕迹位置",
          "req_refs": [
            "REQ-108",
            "REQ-109"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 28,
          "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
        },
        "req_refs": [
          "REQ-108",
          "REQ-109"
        ],
        "ac_refs": [
          "AC-132",
          "AC-133"
        ]
      },
      "touches": [
        "time",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "review_placeholder#require_record",
          "prd#check_file",
          "prd#confirm",
          "prd_registration#write_confirmation"
        ],
        "created": [
          {
            "path": "tests/fixtures/audit/identity/",
            "reason": "AC-133 的身份反例与授权代签正例夹具"
          },
          {
            "path": "tests/fixtures/audit/resign/",
            "reason": "AC-135 的重签夹具（摘要已不符）"
          }
        ],
        "time": {
          "clock": "评审时点与签署时点由命令行注入的带时区 ISO-8601，不读墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "确认时点同时写进 confirmation.at 与账本 payload.at，两处必须同值"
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
      "title": "豁免/授权入账 + 升版重签（REQ-110 / REQ-111）",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "豁免与授权的事件形状要先过 T01 的契约判定（对象/版本/理由/到期/来源），重签写的新签名也要过同一口径",
      "prerequisite": [
        "prd_registered(PRD-0001,26)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-134 实跑：WaiverGrant 的 c1…c3（占位事件、授权事件、账本能区分评审过与豁免放行）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_audit_fixes.WaiverGrant",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "AC-135 实跑：Resign 的 c1…c4（摘要重算、旧签名留史、同内容幂等、无需人手改块）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_audit_fixes.Resign",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "入口实跑：含 review.waived / grant.recorded 的账本过事件闭集与 payload 形状校验",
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
          "把占位或授权只写成磁盘文件而不写账本事件：文件在、门也过，但账本读不出「豁免放行」这件事，不算完成",
          "写一条闭集外的事件类型、或把 grant.recorded 的 payload 去掉 expires_at 后形状表仍放行：类型在闭集里不等于 payload 可核",
          "重签时覆盖旧签名（历史只剩一条）：摘要对了、命令也退 0，但旧签名被吃掉，不算完成",
          "同内容重复 --resign 追加第二条确认事件或改写字节：幂等不成立时，单次成功不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "review.waived 与 grant.recorded 各写恰好一条事件，payload 含对象/版本/理由/到期/授权来源；同一键重放不追加第二条；两者的 fold 结果不同（评审过 ≠ 豁免放行）"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "--resign 对当前正文重算摘要并写新签名，旧签名进账本历史；同内容重复执行文件字节不变且不新增事件；整条路径不需要人手改机器块"
        }
      ],
      "must_not": [
        "不得把占位或授权只写成磁盘文件而不写账本事件，也不得把事件写成闭集外的类型",
        "不得为了放行旧账本而放宽 payload 必填字段（对象/版本/理由/到期/授权来源）或把未知事件类型当警告",
        "不得在重签时改写正文、REQ/AC 或覆盖旧签名（旧签名只能进历史）",
        "不得要求人手删机器块或手填摘要才能完成升版重签"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/ledger_core.py",
          "shape": "validate_payload：review.waived / grant.recorded 必须登记形状（对象/版本/理由/到期/授权来源）；未知事件类型与缺字段一律拒，不放宽既有事件的必填面",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/prd.py",
          "shape": "confirm 的 --resign 分支：重算摘要、写新签名、旧签名进历史、同内容幂等；不改正文，不给人手改块留路",
          "req_refs": [
            "REQ-111"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_audit_fixes.py",
          "shape": "补齐 WaiverGrant（c1…c3）与 Resign（c1…c4）两组断言：事件写入与形状、fold 差异、重签四态；断言对象是退出码与账本副作用",
          "req_refs": [
            "REQ-110",
            "REQ-111"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/fixtures/audit/waived/",
          "shape": "含 review.waived 与 grant.recorded 各一条合法事件的账本夹具（AC-134 c1/c2 的输入）",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/waived-bad/",
          "shape": "闭集外事件类型与缺 expires_at 的坏账本夹具：--schema 必须退 2 并点名缺的字段",
          "req_refs": [
            "REQ-110"
          ]
        },
        {
          "id": "D-06",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T03/receipt.md",
          "shape": "逐条命令与退出码、两条事件的 payload 全文、重签前后 confirmation 与历史条数对照",
          "req_refs": [
            "REQ-110",
            "REQ-111"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 28,
          "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
        },
        "req_refs": [
          "REQ-110",
          "REQ-111"
        ],
        "ac_refs": [
          "AC-134",
          "AC-135"
        ]
      },
      "touches": [
        "persistence",
        "time",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "ledger_core#validate_payload",
          "prd#resign"
        ],
        "created": [
          {
            "path": "tests/fixtures/audit/waived/",
            "reason": "AC-134 的合法豁免/授权事件夹具"
          },
          {
            "path": "tests/fixtures/audit/waived-bad/",
            "reason": "AC-134 的闭集外类型与缺字段反例夹具"
          }
        ],
        "idempotency": {
          "key": [
            "event.type",
            "object.id",
            "object.revision"
          ],
          "unique": [
            "账本 (type, object, revision)",
            "confirmation（每版一条当前签名）"
          ],
          "transaction": "豁免/授权各 append 一条事件；同一键重放不追加第二条、不改既有事件；重签 = 旧签名入历史 + 写新签名 + append 一条事件"
        },
        "time": {
          "clock": "expires_at 与签署时点由命令行注入的带时区 ISO-8601，不读墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "到期与签署时点写进事件 payload 与 confirmation.at"
        },
        "error_taxonomy": [
          "business_reject",
          "conflict"
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "AC 可解析门 fail-closed + 入口生产者（REQ-112 / REQ-113）",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "两道门都要按「可证的声明 + 真实的属主」判：声明口径来自 T01 的契约判定，门本身在出图侧落地",
      "prerequisite": [
        "prd_registered(PRD-0001,26)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-136 实跑：AcResolvability 的 c1…c2（声明足够即放行、判不了即拒）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_audit_fixes.AcResolvability",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "AC-137 实跑：EntryProducer 的 c1…c4（声明且有属主放行、有覆盖没声明拒、声明了没覆盖拒、is_new 不豁免）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_audit_fixes.EntryProducer",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "入口实跑：没有 src/ 的夹具根做图纸校验必须因解析不到模块退 2，不得整段静默通过",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.drawing check tests/fixtures/audit/no-src/DRW-0001.md --stage list",
            "expect_exit": 2
          }
        },
        {
          "n": 4,
          "action": "入口实跑：声明了 -m 入口却无本图声明与任务覆盖的图必须退 2",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.drawing check tests/fixtures/audit/ghost-entry/DRW-0001.md --stage list",
            "expect_exit": 2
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
          "在没有 src/ 的夹具根上把严格门短路成「无源码树即通过」：图纸能出、结构全绿，但 REQ-64 的严格门整段失效，其余绿都不算完成",
          "让 is_new 文件跳过属主判定：入口有 created_by、e2e 也齐，但「有人交付」仍是自证",
          "只在「有任务覆盖」或「在 modules 里声明」一侧判定：两个反向各有一条反例，任一侧漏判都不算完成",
          "把入口模块只在 entrypoints 自身里解析：invoke 与步骤逐字相同，缺少本图 modules 声明时仍必须拒"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "缺 src/ 不再短路：按 modules[].path_prefix 判可解析性，声明足以判定即放行，判不了就退 2 并点名 AC"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "入口 invoke 的 -m 模块必须既在本图 modules 又被某任务 created/authority 覆盖；两个反向各拒一条；is_new 文件不豁免属主"
        }
      ],
      "must_not": [
        "不得用目录存在性（src/ 或 tests/）短路 AC 可解析门",
        "不得让 is_new 或新建文件绕过入口生产者与属主判定",
        "不得把「入口 invoke 在 entrypoints 里能找到自己」当成有人交付",
        "不得只判「已声明」或只判「有任务覆盖」一侧就放行"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/drawing.py",
          "shape": "AC 可解析门 fail-closed：按 modules[].path_prefix 解析，判不了即拒，不再因缺 src/ 整段关闭；缺失目录按不可证处理",
          "req_refs": [
            "REQ-112"
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/drawing_selfproof.py",
          "shape": "入口生产者双向判：invoke 的 -m 模块必须在 modules 内、且被某任务 created 或 authority 覆盖；缺任一半即拒，is_new 不豁免",
          "req_refs": [
            "REQ-113"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_audit_fixes.py",
          "shape": "补齐 AcResolvability（c1…c2）与 EntryProducer（c1…c4）两组断言：正反例各一条，断言退出码与拒绝码",
          "req_refs": [
            "REQ-112",
            "REQ-113"
          ]
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/fixtures/audit/no-src/",
          "shape": "没有源码树、且声明不足以判定可解析性的图纸夹具（AC-136 c2 的输入）",
          "req_refs": [
            "REQ-112"
          ]
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/ghost-entry/",
          "shape": "声明了 -m 入口却无人交付的图纸夹具（AC-137 c2/c3 的输入，含 is_new 变体）",
          "req_refs": [
            "REQ-113"
          ]
        },
        {
          "id": "D-06",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T04/receipt.md",
          "shape": "逐条命令与退出码、两份夹具的拒绝码与点名位置、is_new 变体的判定路径",
          "req_refs": [
            "REQ-112",
            "REQ-113"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 28,
          "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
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
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "drawing#check_file",
          "drawing_selfproof#check_selfproof"
        ],
        "created": [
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
      "task_id": "T05",
      "title": "上游只认已注册版本 + 三方 pin 核对（REQ-114 / AC-138 c1…c6）",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "milestone_confirm 读的是账本里的 pin，而 pin 与 AC 范围的对应关系由 T01 的契约判定给出，先有契约再核来源",
      "prerequisite": [
        "prd_registered(PRD-0001,26)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "AC-138 实跑：UpstreamPin 的 c1…c6（引用版本一致放行、工作稿不符即拒、历史图纸仍可取 hash、锚点基线、里程碑确认读 pin、三方 pin 不一致即拒）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_audit_fixes.UpstreamPin",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "入口实跑：计划工作稿的 pin 与账本已注册版本不一致时里程碑校验必须退 2",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.milestones check --root tests/fixtures/audit/stale-prd",
            "expect_exit": 2
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "把工作稿与已注册版本改成一致后再跑却仍读工作稿路径：两种输入都绿说明判据没换源，不算完成",
          "计划 pin 与账本 prd_hash 不一致时只报 warning：里程碑照样确认、条数也对，三方核对没成立就不算完成",
          "账本读不到时退回工作稿：fail-open 与「读不到即拒」相反，这条路径绿了也不算完成",
          "为了让历史图纸不失效而要求所有图纸重钉：这与 REQ-37 相反，历史图纸钉旧版本必须仍可取 hash"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "下游引用的版本与账本已注册版本一致才放行；工作稿与它不一致即拒；历史图纸钉旧版本仍可取 hash；PRD 新版本注册时删锚点或降级被拒"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "里程碑确认从账本读 pin；PRD、ARCH、计划三方 pin 各有登记但互不一致时拒；读不到任何一侧按不可证拒（不回退工作稿）"
        }
      ],
      "must_not": [
        "不得把 PRD Markdown 工作稿当上游事实（工作稿只用于提出新版本）",
        "不得在计划 pin 与账本不一致时降级为警告或只打印差异",
        "不得在账本不可读时退回工作稿继续确认（fail-closed）",
        "不得为了让历史图纸通过而要求它们重钉新版本（REQ-37 的不追溯口径照旧）"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/milestones.py",
          "shape": "确认与校验的上游取值改为账本已注册版本的内容 hash；PRD/ARCH/计划三方 pin 逐项核对，任一不符或读不到即拒；工作稿只用于提出新版本",
          "req_refs": [
            "REQ-114"
          ]
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_audit_fixes.py",
          "shape": "补齐 UpstreamPin（c1…c6）六条断言：一致放行、工作稿漂移、历史 pin、锚点基线、里程碑读 pin、三方 pin 不一致",
          "req_refs": [
            "REQ-114"
          ]
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/fixtures/audit/stale-prd/",
          "shape": "计划工作稿的 pin 与账本已注册版本不一致的夹具（AC-138 c5 的输入），另带一份账本不可读的变体",
          "req_refs": [
            "REQ-114"
          ]
        },
        {
          "id": "D-04",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T05/receipt.md",
          "shape": "逐条命令与退出码、三方 hash 对照表（PRD / ARCH / 计划）与账本事件 seq",
          "req_refs": [
            "REQ-114"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 28,
          "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
        },
        "req_refs": [
          "REQ-114"
        ],
        "ac_refs": [
          "AC-138"
        ]
      },
      "touches": [
        "output"
      ],
      "declarations": {
        "authority_of": [
          "milestones#check"
        ],
        "created": [
          {
            "path": "tests/fixtures/audit/stale-prd/",
            "reason": "AC-138 c5 的工作稿漂移夹具"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "不读墙钟：只比内容 hash 与事件 seq",
          "input_hash": "账本 prd.registered.prd_hash 与 ARCH 所钉的 prd hash"
        },
        "error_taxonomy": [
          "business_reject",
          "not_found"
        ]
      }
    },
    {
      "task_id": "T06",
      "title": "影响面通道④在 milestone_confirm 可达（N1，基础设施）",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "通道④ 判的是 T01 定的契约事实（授权事件的对象/范围/到期）；另外从 entry 不可达的任务会被 E_ENTRY_UNREACHABLE 拒，所以这条边不是可选项",
      "prerequisite": [
        "prd_registered(PRD-0001,26)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "通道④ 单测：scope.milestones 命中的授权在 milestone_confirm 可用、在 milestone_close 仍挡、过期授权不放行",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_audit_impact_channel",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "入口实跑：有效授权夹具上 impact status 的通道可用性与 check_hold 同源",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.impact status --root tests/fixtures/audit/grant-channel",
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
          "把 grant_allows 改成「给了 milestone 就一律返回授权」：status 说可用、hold 也不挡了，但过期授权同样放行，绿了也不算完成",
          "status 说通道④可用而 check_hold 在 milestone_confirm 仍挡：两处各写一套规则时，任一处绿都不算完成",
          "把 affected.milestones 清空来绕开 hold：记录能过、确认也过，但授权根本没被用上，不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "minor 记录 + scope.milestones 含目标里程碑时 milestone_confirm 不再被挡；同一状态下 milestone_close 仍报影响面 hold；过期或范围不覆盖的授权不放行"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "impact status 报的通道可用性与 check_hold 同源：说可用的通道对应点不挡，说不可用的不得偷偷放行（一次判定派生两处）"
        }
      ],
      "must_not": [
        "不得用清空 affected.milestones 或放宽 hold 来让通道「能用」",
        "不得让 status 的通道表与 check_hold 各写一套判据",
        "不得让过期或范围不覆盖的授权被当成可用通道",
        "不得用 skipTest、空断言或改夹具让 N1 的单测变绿"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/arch_impact.py",
          "shape": "grant_allows 接受里程碑上下文：milestone_confirm 传 None 时也按 scope.milestones 命中授权；通道可用性与 check_hold 同源（一次判定派生两处），过期与范围不覆盖仍不放行",
          "infrastructure": {
            "owner": "supervisor",
            "reason": "N1 是基础设施修复，没有独占 REQ：有 REQ 的那一半（授权入账）归 T03 的 REQ-110；本条按基础设施登记，owner 由督导复核"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_audit_impact_channel.py",
          "shape": "四条通道正反例：confirm 可用而 close 仍挡、过期授权不放行、坏形状授权被拒、status 与 check_hold 同源；离线可跑",
          "infrastructure": {
            "owner": "supervisor",
            "reason": "N1 的离线收据：只服务这条基础设施修复，不对应本图 scope 内的任何一条 REQ"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/fixtures/audit/grant-channel/",
          "shape": "scope.milestones=[M6] 且未过期的有效授权夹具",
          "infrastructure": {
            "owner": "supervisor",
            "reason": "N1 的正例夹具；fixture 不承载需求，只承载这一条回归场景"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/fixtures/audit/grant-expired/",
          "shape": "已过期授权的反例夹具（status 必须报不可用、check_hold 必须仍挡）",
          "infrastructure": {
            "owner": "supervisor",
            "reason": "N1 的过期反例夹具"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/fixtures/audit/grant-bad-shape/",
          "shape": "缺 expires_at / owner 的坏授权夹具：形状校验必须先拒",
          "infrastructure": {
            "owner": "supervisor",
            "reason": "N1 的形状反例夹具"
          }
        },
        {
          "id": "D-06",
          "kind": "receipt",
          "name": "dispatch/DRW-0016/T06/receipt.md",
          "shape": "逐条命令与退出码、status 前后通道表、confirm 与 close 两个阻塞点的判定对照",
          "req_refs": [
            "REQ-110"
          ]
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 28,
          "hash": "6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff"
        },
        "req_refs": [
          "REQ-110"
        ],
        "ac_refs": [
          "AC-134"
        ]
      },
      "touches": [
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "arch_impact#grant_allows"
        ],
        "created": [
          {
            "path": "tests/test_audit_impact_channel.py",
            "reason": "N1 的通道正反例（本任务新建）"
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
        "error_taxonomy": [
          "business_reject",
          "conflict"
        ]
      }
    }
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-11-08T20:25:00+08:00",
    "drawing_hash": "f6089303caa9538dcf7648424ba29760ca83802f39aa67c69e660c11569e2e43"
  }
}
```
