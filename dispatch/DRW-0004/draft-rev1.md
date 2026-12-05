# DRW-0004：M2 图生命周期（收口任务、冻结、重开与 expect_code）

> 里程碑 **M2** 的第二张图。entry 是 `T01`（任务终态事实）；scope 只认 `REQ-73 / REQ-74 / REQ-75`
> 与 `AC-92 / AC-93 / AC-94`。
> **本稿是 rev1 草稿，尚未注册。** 注册被一道既有门禁挡住：M2 的前置里程碑 M1 在账本里还没有
> `milestone.closed` 事件，`codist.drawing check --stage list` 会报
> `E_MILESTONE_NOT_READY /milestone: M2 的前置里程碑 M1 尚未收口`。
> 让 M1 有事件收口的唯一合法路径是先施工 `DRW-0003`（收口器）；本稿把这条依赖写在明面上，不绕过。

## 为什么是这张图

`REQ-73` 要的是「图的最后一步是收口任务；收口后冻结；移交只在收口后生效」，`REQ-74` 要「已收口的图可授权重开」，
`REQ-75` 要「证据与 AC verify 可以声明 `expect_code`，四入口的拒绝码在 stderr 首行」。
这三条都在 `DRW-0003` 的边界之外（见 `drawings/DRW-0003.md`「边界」），而 M2 的收口 L0 会因为
`AC-92/93/94` 无人认领而判未覆盖。

## 范围与覆盖

| REQ | AC | 任务 | 交付 |
|---|---|---|---|
| REQ-73 图级收口 / 冻结 / 收口后移交 | AC-92 | T01, T02, T03, T05 | 任务终态事实；收口判据；`drawing.closed` 事件；本图收口 |
| REQ-74 已收口图可授权重开 | AC-93 | T02, T03 | 重开资格与范围守卫；`drawing.reopened` 事件 |
| REQ-75 `expect_code` + stderr 首行码 | AC-94 | T04 | `expect_code` 解析与比对；PRD/图纸 schema 的可选字段；四入口收据 |

**明确不做（本图边界）**：

- **REQ-36 / AC-53 跨图依赖移出本图**：AC-53 要求报 `E_DEPEND_UNKNOWN_DRAWING`，新增错误码会撞上
  `docs/DRAWING-CODES.md` 的属主（`DRW-0002/T01`，已收口），即 G-8。先解 G-8，再由 `DRW-0005` 收
  `REQ-36`；本图不认领它，也不静默改用别的码。
- 不新增错误码：本图所有拒绝复用既有码（`E_USAGE` / `E_CAPABILITY` / `E_OWNER_DUPLICATE` /
  `E_TRACE_*` / `E_EVIDENCE_UNKNOWN` / `E_LEDGER_SCHEMA`）。理由同 `DRW-0003` 的 P0-5。
- 不做 `drawing amend`（REQ-38）、预算（REQ-39）、严格门（REQ-64/65）、产物闭包（REQ-71）：
  归 `DRW-0005`。
- 不重写 `DRW-0003` 的收口判据：`codist.closure` 仍只判里程碑级收口；本图判**图级**收口。

## 写权窗口（本图最重要的一条纪律）

`ledger_core / drawing / ownership / closure*` 已被**尚未施工**的 `DRW-0003` 接管（`handover[]` 在
`DRW-0002` rev18 的注册产物里）。本图**不抢这些模块的属主**：

- `architecture.modules` 只列本图拥有或原本无主的模块：`task_state`、`tasks`、`drawing_lifecycle_model`、
  `drawing_lifecycle`、`expect_code`、`prd_schema`、`drawing_task`。
- T03 对 `ledger_core / drawing / ownership` 只写 `authority_of` **引用**，不写进模块表；写权等
  `DRW-0003` 的收口任务按 REQ-73 移交后生效。**在 DRW-0003 施工并收口之前，T03/T04/T05 不得派工**，
  这是 REQ-73 的规矩，不是本图的临时约定。
- 因此本图 rev1 可注册、可先做 T01（新模块，无共享写权），但**不能**宣告 AC-92/93/94 已通过。

## 收口语义（T02/T03 的判据）

1. **收口任务是本图最后一个任务**：`tasks[-1].task_id == closure_task`，且它 `depends_on` 其余全部任务。
2. **收口 = 本图全部任务 `task.accepted`**：状态只从账本事件 fold，不看 `docs/PROGRESS.md`。
3. **收口后冻结**：`drawing.closed` 事件（payload `{drawing_id, revision, drawing_hash, evidence_digest, handover[]}`）
   一旦存在，本图再被注册新 revision 或被派工一律拒；解冻只走重开。
4. **移交只在收口后生效**：`ownership.handover_map` 的生效条件从「承接图已注册」收紧为「声明图已收口」。
   迁移窗口（DRW-0002 → DRW-0003）保留为一次性例外，写在 T03 的收据里，并在 `DRW-0003` 收口时删除。
5. **重开**：`drawing.reopened` 事件带 `{drawing_id, reason, approved_by, capability_ref, scope, repair_tasks[]}`；
   无授权、加 `build`、改已受理任务的 traces/断言、超预算、抢回已交出的模块，一律拒。
6. **`expect_code`**：证据与 AC verify 可选声明 `expect_code`；声明了就必须「退出码 + stderr 首行码」都相等；
   没声明只判退出码，并在收口证据里记 `code_declared: false`，不许默认通过。

## 与 DRW-0003 的依赖

T03/T04/T05 的 `prerequisite` 指向 `DRW-0003/T01`（事件闭集与 payload）、`DRW-0003/T02`（closure 判据）、
`DRW-0003/T04`（冻结门）。它们未 accepted 之前，本图的共享模块任务不激活；这是有意为之：
先把收口器建起来，再让图级生命周期接管。

```codist-drawing
{
  "schema": "codist/drawing@2",
  "drawing_id": "DRW-0004",
  "revision": 1,
  "title": "M2 图生命周期：收口任务、冻结、重开与 expect_code",
  "milestone": "M2",
  "prd": {
    "id": "PRD-0001",
    "rev": 14,
    "hash": "bbcd6d1000e458c14fa26f999d7b4dc7a13b9a4c995a0ef2c13b355d2d99e340"
  },
  "scope": {
    "req_refs": [
      "REQ-73",
      "REQ-74",
      "REQ-75"
    ],
    "ac_refs": [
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
        "id": "task_state",
        "layer": "domain",
        "path_prefix": "src/codist/task_state.py",
        "responsibility": "任务号的跨图唯一形式、三事件闭集、迁移判定与 fold；只读事件，不碰文件系统",
        "change_reason": "任务事件名、payload 形状或迁移规则变化"
      },
      {
        "id": "tasks",
        "layer": "cli",
        "path_prefix": "src/codist/tasks.py",
        "responsibility": "codist.tasks 入口：show 读 fold，record 校验后追加事件（--dry-run 只校验）",
        "change_reason": "任务事件的生产入口或输出形状变化"
      },
      {
        "id": "drawing_lifecycle_model",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_lifecycle_model.py",
        "responsibility": "图级收口的纯函数：收口任务在末尾、全任务终态、冻结、收口后移交、重开资格",
        "change_reason": "图级收口或重开的判据变化"
      },
      {
        "id": "drawing_lifecycle",
        "layer": "io",
        "path_prefix": "src/codist/drawing_lifecycle.py",
        "responsibility": "codist.lifecycle check/close/reopen：锁外判据、锁内写 drawing.closed / drawing.reopened",
        "change_reason": "图级收口入口、事件写入或冻结门变化"
      },
      {
        "id": "expect_code",
        "layer": "domain",
        "path_prefix": "src/codist/expect_code.py",
        "responsibility": "expect_code 的解析与比对：退出码 + stderr 首行 {code}: {detail}",
        "change_reason": "expect_code 的判据或 stderr 首行格式变化"
      },
      {
        "id": "prd_schema",
        "layer": "domain",
        "path_prefix": "src/codist/prd_schema.py",
        "responsibility": "PRD 结构校验；本图只让 AC verify 接受可选 expect_code，不改既有字段语义",
        "change_reason": "PRD 结构或 AC verify 形状变化"
      },
      {
        "id": "drawing_task",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_task.py",
        "responsibility": "任务合同校验；本图只让 machine 类型的 run 接受可选 expect_code",
        "change_reason": "任务合同或证据形状变化"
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
        "reason": "存储层不得依赖入口；入口只做分发"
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
        "invoke": "{python} -m codist.tasks show --task DRW-xxxx/Tyy [--json]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.lifecycle check|close|reopen --drawing DRW-xxxx [--json]",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "tasks#main",
        "negative_case": "给不存在的任务号 show，退出 3 并打 E_USAGE，不伪装成 pending",
        "e2e": {
          "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.tasks show --task not-a-task --json",
          "expect_exit": 3
        }
      },
      {
        "id": "W-02",
        "from": "tasks#main",
        "to": "task_state#fold",
        "negative_case": "只给事件列表时 fold 能复现 accepted；删掉 task.completed 则停在 activated",
        "e2e": {
          "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_task_state",
          "expect_exit": 0
        }
      },
      {
        "id": "W-03",
        "from": "tasks#main",
        "to": "task_state#record",
        "negative_case": "非法迁移（accepted 后再 activated）退 3 且账本事件数不变",
        "e2e": {
          "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_task_state",
          "expect_exit": 0
        }
      },
      {
        "id": "W-04",
        "from": "task_state#record",
        "to": "task_state#next_state",
        "negative_case": "pending 直接 accepted 被拒；重复同一事件是幂等成功",
        "e2e": {
          "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_task_state",
          "expect_exit": 0
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-02",
        "to": "drawing_lifecycle#check",
        "negative_case": "缺 --drawing 退 3，不占用 2",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.lifecycle check --json",
          "expect_exit": 3
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-02",
        "to": "drawing_lifecycle#close",
        "negative_case": "有任务未 accepted 时 close 退 2 且不写事件",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-02",
        "to": "drawing_lifecycle#reopen",
        "negative_case": "无 capability_ref 的重开退 3，不写成默认授权",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle_reopen",
          "expect_exit": 0
        }
      },
      {
        "id": "W-08",
        "from": "drawing_lifecycle#check",
        "to": "drawing_lifecycle_model#closure_state",
        "negative_case": "收口任务不在末尾，或还有任务未终态，判未收口",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-09",
        "from": "drawing_lifecycle#check",
        "to": "drawing_lifecycle_model#is_frozen",
        "negative_case": "已收口的图再被派工或注册新 revision，判冻结",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle_handover",
          "expect_exit": 0
        }
      },
      {
        "id": "W-10",
        "from": "drawing_lifecycle#check",
        "to": "expect_code#verify",
        "negative_case": "声明了 expect_code 但 stderr 首行码不符，判不通过",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_expect_code",
          "expect_exit": 0
        }
      },
      {
        "id": "W-11",
        "from": "drawing_lifecycle#close",
        "to": "drawing_lifecycle_model#can_close",
        "negative_case": "全部任务终态后才允许写 drawing.closed；重复 close 幂等",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-12",
        "from": "drawing_lifecycle#close",
        "to": "task_state#fold",
        "negative_case": "账本读不到任务事件时按 pending 处理，不许把缺事件当完成",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-13",
        "from": "drawing_lifecycle#close",
        "to": "ownership#handover_map",
        "negative_case": "声明图未收口时移交条目不生效，属主仍归声明图",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle_handover",
          "expect_exit": 0
        }
      },
      {
        "id": "W-14",
        "from": "drawing_lifecycle#close",
        "to": "ledger_core#validate_payload",
        "negative_case": "drawing.closed 的 payload 缺 evidence_digest 或 handover 不是数组时拒收",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-15",
        "from": "drawing_lifecycle#close",
        "to": "ledger_core#EVENT_TYPES",
        "negative_case": "写一个不在闭集里的事件类型被拒，且不进入账本",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-16",
        "from": "drawing_lifecycle#close",
        "to": "drawing#frozen_guard",
        "negative_case": "已收口图的注册入口拒新 revision（复用 E_MILESTONE_NOT_READY，message 写明已冻结）",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
          "expect_exit": 0
        }
      },
      {
        "id": "W-17",
        "from": "drawing_lifecycle#reopen",
        "to": "drawing_lifecycle_model#can_reopen",
        "negative_case": "重开后只允许 repair / fix-only；加 build 或改已受理 traces 被拒",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_lifecycle_reopen",
          "expect_exit": 0
        }
      },
      {
        "id": "W-18",
        "from": "drawing_lifecycle#check",
        "to": "expect_code#parse",
        "negative_case": "expect_code 不是 E_ 开头的码时拒收，不按空值放过",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_expect_code",
          "expect_exit": 0
        }
      },
      {
        "id": "W-19",
        "from": "drawing_lifecycle#check",
        "to": "drawing_task#check_task_contracts",
        "negative_case": "machine 证据的 run 上声明 expect_code 但形状不对时拒收",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_expect_code",
          "expect_exit": 0
        }
      },
      {
        "id": "W-20",
        "from": "drawing_lifecycle#check",
        "to": "prd_schema#check_structure",
        "negative_case": "AC verify 的 expect_code 不是字符串码时拒收",
        "e2e": {
          "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_expect_code",
          "expect_exit": 0
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "任务终态事实与 fold（M3 最小集）",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,14)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/task_state.py",
          "shape": "任务号必须是跨图唯一的 DRW-xxxx/Tyy；三事件 task.activated / task.completed / task.accepted 的 payload 闭集 {task_id, evidence?, note?}；next_state 只允许 pending→activated→completed→accepted，重复同事件幂等，终态后不再接受；fold(events) 只靠事件复现状态，不读工作树"
        },
        {
          "id": "D-02",
          "kind": "command",
          "name": "codist.tasks",
          "shape": "show --task ID [--json] 打印 fold 状态；record --task ID --event activated|completed|accepted [--dry-run] [--evidence C-01,C-02] 校验后追加；未知任务/非法迁移退 3 并打 E_USAGE，重复事件退 0 且事件数不变"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_task_state.py",
          "shape": "重放收据：临时账本上用事件把一条任务从 pending 推到 accepted，只用 ledger.events() 的 fold 复现；同名 T01 在两张图里不串；非法迁移与重复事件各一条；坏 task_id 一条"
        },
        {
          "id": "D-04",
          "kind": "receipt",
          "name": "dispatch/DRW-0004/T01/receipt.md",
          "shape": "C → 命令 → 退出码一张表，加一条真账本复现记录：写入前后事件数、fold 结果、没有第二条状态源"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "pending→activated→completed→accepted 能只用事件列表复现，fold 不接受任何旁路输入"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-01",
          "assert": "重复同一事件幂等：事件数不变、状态不变；非法迁移不写事件且退 3"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-01",
          "assert": "DRW-0003/T01 与 DRW-0004/T01 的 fold 状态互不影响；不带图号的 task_id 被拒"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-02",
          "assert": "真账本追加后 verify --full 仍退 0，且新事件只由 codist.tasks 写入"
        }
      ],
      "must_not": [
        "不得把任务状态存到工作树文件或 PROGRESS.md：状态只从事件流水派生",
        "不得新增事件类型（两事件闭集已含 task.activated/task.completed/task.accepted）",
        "不得让 task_id 不带图号：跨图同名任务必须可区分",
        "不得把非法迁移当幂等成功放过"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现任务号、三事件、迁移判定与 fold，跑重放收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_task_state",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "在真账本上写入并复现 T01 的终态链",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "账本全量校验不受影响",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.ledger verify --full",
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
          "C-01 通过但 fold 读了工作树或账本之外的状态",
          "C-02 通过但事件只在临时目录，真账本仍没有 task.*",
          "C-03 退 0 但追加事件改写了既有事件的哈希链"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 14,
          "hash": "bbcd6d1000e458c14fa26f999d7b4dc7a13b9a4c995a0ef2c13b355d2d99e340"
        },
        "req_refs": [
          "REQ-73"
        ],
        "ac_refs": [
          "AC-92"
        ]
      },
      "touches": [
        "persistence"
      ],
      "declarations": {
        "authority_of": [
          "task_state#fold",
          "task_state#record",
          "task_state#next_state",
          "tasks#main"
        ],
        "created": [
          {
            "path": "tests/test_task_state.py",
            "reason": "任务终态与 fold 的重放收据；按模块前缀派生属主"
          },
          {
            "path": "dispatch/DRW-0004/T01/receipt.md",
            "reason": "T01 的 C → 命令 → 退出码收据"
          }
        ],
        "idempotency": {
          "key": [
            "task_id",
            "type"
          ],
          "unique": [
            "task_id",
            "type"
          ],
          "transaction": "判据在锁外算，只有 append 在锁内；重复事件由 fold 判为幂等，不追加第二条"
        },
        "error_taxonomy": [
          "input",
          "conflict"
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-92"
          },
          {
            "q": "错误码",
            "ref": "REQ-73"
          },
          {
            "q": "顺序",
            "ref": "REQ-73"
          },
          {
            "q": "幂等",
            "ref": "REQ-73"
          },
          {
            "q": "锁",
            "ref": "REQ-73"
          },
          {
            "q": "配置",
            "ref": "REQ-73"
          },
          {
            "q": "确定性",
            "ref": "AC-92"
          },
          {
            "q": "证据",
            "ref": "AC-92"
          }
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "图级收口的纯函数模型",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/drawing_lifecycle_model.py",
          "shape": "closure_state(drawing, states) 给 {closure_task, closure_task_is_last, pending[], all_terminal}；is_frozen(closed_events, drawing_id)；handover_effective(entries, closed_set) 只在声明图收口后生效；can_reopen(drawing, states, reopen, budget) 只放 repair/fix-only，且不许抢回已移交模块"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_drawing_lifecycle.py",
          "shape": "负例逐条：收口任务不在末尾、还有任务未终态、无事件就宣称已收口、未收口就声明移交、收口后仍可派工——各拒；正例：全终态且收口任务在末尾时判可收口"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "收口任务必须是 tasks[-1] 且 depends_on 其余全部任务；缺一条即判未收口"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-01",
          "assert": "全任务 accepted 才可收口；有 pending/activated/completed 时 can_close 为假并点名任务"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-01",
          "assert": "移交条目在声明图收口前不生效、收口后生效；同模块后写覆盖先写"
        }
      ],
      "must_not": [
        "不得读工作树推导任务状态：状态只看事件",
        "不得把「有收口任务」当成「已收口」",
        "不得让重开绕过 repair/fix-only 的限制"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现收口、冻结、移交与重开的纯函数判定",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "生命周期判定的回归与全量不受影响",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle tests.test_task_state",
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
          "C-01 通过但「未收口就移交」放行",
          "C-01 通过但收口任务的末尾判定可以被 tasks 顺序绕过"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 14,
          "hash": "bbcd6d1000e458c14fa26f999d7b4dc7a13b9a4c995a0ef2c13b355d2d99e340"
        },
        "req_refs": [
          "REQ-73",
          "REQ-74"
        ],
        "ac_refs": [
          "AC-92",
          "AC-93"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "drawing_lifecycle_model#closure_state",
          "drawing_lifecycle_model#can_close",
          "drawing_lifecycle_model#can_reopen",
          "drawing_lifecycle_model#is_frozen"
        ],
        "created": [
          {
            "path": "tests/test_drawing_lifecycle.py",
            "reason": "图级收口与冻结判据的收据；按模块前缀派生属主"
          }
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-92"
          },
          {
            "q": "错误码",
            "ref": "REQ-74"
          },
          {
            "q": "顺序",
            "ref": "REQ-73"
          },
          {
            "q": "幂等",
            "ref": "AC-92"
          },
          {
            "q": "锁",
            "ref": "AC-92"
          },
          {
            "q": "配置",
            "ref": "REQ-73"
          },
          {
            "q": "确定性",
            "ref": "AC-93"
          },
          {
            "q": "证据",
            "ref": "AC-93"
          }
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "生命周期入口：check/close/reopen 与冻结门",
      "kind": "build",
      "depends_on": [
        "T02"
      ],
      "prerequisite": [
        "task_accepted(T02)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "command",
          "name": "codist.lifecycle",
          "shape": "check --drawing ID 只判：全绿 0 / 有缺口 2 / 用法错 3；close 全绿时写 drawing.closed（payload 闭集），重复幂等；reopen 写 drawing.reopened（reason/批准人/capability_ref/范围/repair_tasks），无授权退 3 不写"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_drawing_lifecycle_reopen.py",
          "shape": "无授权重开拒；重开后加 build 拒；改已受理任务的 traces 或断言拒；重开次数超预算拒；抢回已移交模块拒；operator 显式批准并写新移交后放行"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_drawing_lifecycle_handover.py",
          "shape": "声明图未收口时 handover_map 不改指；收口后改指承接图；工作树漂移不影响已注册结论；迁移窗口例外只对 DRW-0002→DRW-0003 一条"
        },
        {
          "id": "D-04",
          "kind": "receipt",
          "name": "dispatch/DRW-0004/T03/receipt.md",
          "shape": "check/close/reopen 三条路径的 C → 命令 → 退出码，加事件数前后的对照；明写迁移窗口的到期条件（DRW-0003 收口时删除）"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "未授权的 reopen 退 3 且不写事件；授权完整的 reopen 写一条且账本事件数 +1"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "收口前 handover 不改写权；收口后改指承接图；已移交模块不能靠重开抢回"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "重复 close 幂等：事件数不变；已收口的图再注册 revision 被拒"
        }
      ],
      "must_not": [
        "不得在注册入口之前写 drawing.closed：判据与证据复跑都在账本锁外",
        "不得让重开改已受理任务的 traces 或断言",
        "不得把迁移窗口当永久例外：它只到 DRW-0003 收口",
        "不得新增错误码（复用既有码）"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现 check/close/reopen 与冻结门，跑重开收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle_reopen",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "跑移交生效时点的收据",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle_handover",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "在闭环夹具上跑 check 的绿路径",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "生命周期与任务状态的回归",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle_reopen tests.test_drawing_lifecycle_handover tests.test_task_state",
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
          "C-01 通过但 reopen 在没有 capability_ref 时也写事件",
          "C-02 通过但收口前移交就改了属主",
          "C-03 退 0 但夹具之外的真仓库被写事件"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 14,
          "hash": "bbcd6d1000e458c14fa26f999d7b4dc7a13b9a4c995a0ef2c13b355d2d99e340"
        },
        "req_refs": [
          "REQ-73",
          "REQ-74"
        ],
        "ac_refs": [
          "AC-92",
          "AC-93"
        ]
      },
      "touches": [
        "persistence",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "drawing_lifecycle#check",
          "drawing_lifecycle#close",
          "drawing_lifecycle#reopen",
          "ledger_core#EVENT_TYPES",
          "ledger_core#validate_payload",
          "drawing#frozen_guard",
          "ownership#handover_map"
        ],
        "created": [
          {
            "path": "tests/test_drawing_lifecycle_reopen.py",
            "reason": "重开守卫的收据；按 drawing_lifecycle 前缀派生属主"
          },
          {
            "path": "tests/test_drawing_lifecycle_handover.py",
            "reason": "收口后移交生效的收据；按 drawing_lifecycle 前缀派生属主"
          },
          {
            "path": "tests/fixtures/lifecycle/closed/",
            "reason": "已收口图的夹具根：全任务终态、收口任务在末尾、带 drawing.closed"
          },
          {
            "path": "dispatch/DRW-0004/T03/receipt.md",
            "reason": "T03 的 C → 命令 → 退出码收据"
          }
        ],
        "idempotency": {
          "key": [
            "drawing_id",
            "revision"
          ],
          "unique": [
            "drawing_id",
            "revision"
          ],
          "transaction": "判据在锁外，写事件在锁内；同一 (drawing_id, revision) 的 close 重复执行不追加第二条"
        },
        "error_taxonomy": [
          "input",
          "conflict"
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-92"
          },
          {
            "q": "错误码",
            "ref": "REQ-74"
          },
          {
            "q": "顺序",
            "ref": "REQ-73"
          },
          {
            "q": "幂等",
            "ref": "AC-92"
          },
          {
            "q": "锁",
            "ref": "REQ-73"
          },
          {
            "q": "配置",
            "ref": "REQ-74"
          },
          {
            "q": "确定性",
            "ref": "AC-93"
          },
          {
            "q": "证据",
            "ref": "AC-93"
          }
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "expect_code：证据声明与 stderr 首行码",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/expect_code.py",
          "shape": "parse(value) 只接受 E_ 开头的闭集码；verify(result, expect_code) 声明时要求退出码与 stderr 首行 {code}: {detail} 都相等，未声明时只判退出码并返回 code_declared=false；空 stderr 或首行无码判未通过"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/prd_schema.py",
          "shape": "AC 的 verify 允许可选 expect_code（字符串、E_ 开头）；不声明时行为不变；改动向后兼容，不升 prd schema 版本"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/drawing_task.py",
          "shape": "machine 类型的 expected.run 允许可选 expect_code；形状不对报 E_TYPE_MISMATCH；不改变既有 run/evidence 的必填项"
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_expect_code.py",
          "shape": "声明且码不符拒；未声明时同命令换码仍通过并记 code_declared=false；drawing/prd/milestones/plan 四入口在半账本上 stderr 首行都是 {code}: {detail}；空 stderr 拒"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "声明 expect_code 时退出码与首行码必须同时相等；任一不符即拒"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "未声明时只判退出码，收口证据里记 code_declared=false，不默认通过"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "四个入口在半账本上 stderr 首行是 {code}: {detail}，stdout 不被当成拒绝码"
        }
      ],
      "must_not": [
        "不得把 stdout 的 E_ 文本当成 stderr 首行码",
        "不得在未声明 expect_code 时默认通过",
        "不得改变既有 AC verify 与 run 的必填字段",
        "不得新增错误码"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现 expect_code 的解析与比对，跑正负例",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_expect_code",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "PRD 与任务合同的兼容回归",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_expect_code tests.test_prd_checks tests.test_drawing_contract",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "PRD 校验仍退 0（未新增必填字段）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "全量回归",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest discover -s tests -t .",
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
          "C-01 通过但未声明时默认放行",
          "C-02 通过但改了既有字段的必填性",
          "C-03 退 0 但 PRD 文本被改"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 14,
          "hash": "bbcd6d1000e458c14fa26f999d7b4dc7a13b9a4c995a0ef2c13b355d2d99e340"
        },
        "req_refs": [
          "REQ-75"
        ],
        "ac_refs": [
          "AC-94"
        ]
      },
      "touches": [
        "contract"
      ],
      "declarations": {
        "authority_of": [
          "expect_code#parse",
          "expect_code#verify",
          "drawing_task#check_task_contracts",
          "prd_schema#check_structure"
        ],
        "created": [
          {
            "path": "tests/test_expect_code.py",
            "reason": "expect_code 与四入口 stderr 首行的收据；按模块前缀派生属主"
          }
        ],
        "contracts": [
          {
            "breaking": false,
            "name": "codist/expect-code",
            "version": "1"
          }
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-94"
          },
          {
            "q": "错误码",
            "ref": "REQ-75"
          },
          {
            "q": "顺序",
            "ref": "AC-94"
          },
          {
            "q": "幂等",
            "ref": "AC-94"
          },
          {
            "q": "锁",
            "ref": "AC-94"
          },
          {
            "q": "配置",
            "ref": "REQ-75"
          },
          {
            "q": "确定性",
            "ref": "AC-94"
          },
          {
            "q": "证据",
            "ref": "AC-94"
          }
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "收口本图：证据复跑、写 drawing.closed、声明移交",
      "kind": "integration",
      "depends_on": [
        "T01",
        "T02",
        "T03",
        "T04"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)",
        "task_accepted(T03)",
        "task_accepted(T04)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "tests/test_drawing_lifecycle_e2e.py",
          "shape": "在隔离副本上跑完整链：全任务终态→close→冻结→reopen 只加 repair→再 close；每一步断言事件数、fold 状态与属主指向；不碰仓库真账本"
        },
        {
          "id": "D-02",
          "kind": "receipt",
          "name": "dispatch/DRW-0004/receipt.md",
          "shape": "本图收口的 C → 命令 → 退出码一张表；列出本图移交出去的模块与承接图/任务，并写明交接生效时点"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "隔离副本上 close→冻结→reopen→再 close 全链路可复现，且每步账本只追加预期事件"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "真仓库 check 退 0：本图所有任务 accepted，收口任务在末尾"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-05",
          "assert": "全量测试与账本全量校验同时退 0，收口没有引入第二条状态源"
        }
      ],
      "must_not": [
        "不得改他人的模块或已受理任务的 traces/断言",
        "不得跳过证据复跑直接写 drawing.closed",
        "不得把收口记录写成只有文档没有事件"
      ],
      "steps": [
        {
          "n": 1,
          "action": "入口 EP-01 的 e2e：读 T01 的 fold 状态",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.tasks show --task DRW-0004/T01 --json",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "入口 EP-02 的 e2e：已收口夹具上的图级 check",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --root tests/fixtures/lifecycle/closed --json",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "跑图级生命周期全链 e2e",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_drawing_lifecycle_e2e",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "真仓库上做一次图级 check",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.lifecycle check --drawing DRW-0004 --json",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "全量回归",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "action": "账本全量校验",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.ledger verify --full",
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
          "C-06"
        ],
        "fail": [
          "C-03 通过但 close 之前就写了事件",
          "C-04 退 0 但本图还有任务不是 accepted",
          "C-06 退 0 但 drawing.closed 的 evidence_digest 无法复算"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 14,
          "hash": "bbcd6d1000e458c14fa26f999d7b4dc7a13b9a4c995a0ef2c13b355d2d99e340"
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
        "authority_of": [],
        "created": [
          {
            "path": "tests/test_drawing_lifecycle_e2e.py",
            "reason": "图级生命周期全链的 e2e 收据；按 drawing_lifecycle 前缀派生属主"
          },
          {
            "path": "dispatch/DRW-0004/receipt.md",
            "reason": "本图收口的 C → 命令 → 退出码与移交清单"
          }
        ],
        "checklist": [
          {
            "q": "属主",
            "ref": "AC-92"
          },
          {
            "q": "错误码",
            "ref": "REQ-73"
          },
          {
            "q": "顺序",
            "ref": "REQ-73"
          },
          {
            "q": "幂等",
            "ref": "AC-92"
          },
          {
            "q": "锁",
            "ref": "REQ-73"
          },
          {
            "q": "配置",
            "ref": "REQ-73"
          },
          {
            "q": "确定性",
            "ref": "AC-92"
          },
          {
            "q": "证据",
            "ref": "AC-92"
          }
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**",
    "prd/**",
    "drawings/**",
    "reqdiscuss/**"
  ]
}
```
