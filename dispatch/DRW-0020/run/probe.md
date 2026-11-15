# probe

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-0020",
  "revision": 1,
  "milestone": "M7",
  "title": "M6 横切 AC：P0–P3 债务、通道探针、规则注入与进度报告",
  "prd": {
    "id": "PRD-0001",
    "rev": 32,
    "hash": "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"
  },
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 18,
      "hash": "fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a"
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
        "id": "review_debt",
        "layer": "service",
        "path_prefix": "src/codist/review_debt.py",
        "responsibility": "P0–P3 口径的单一权威：p2 债务清单可查可核销、禁止自动降级；收口门判 p1/p2 未关闭与 p3 未转欠账；findings 的薄 CLI 只做参数与退出码",
        "change_reason": "M6/REQ-15、REQ-18、REQ-57：p2 债与收口门现在没有实现，评审结论没有归宿"
      },
      {
        "id": "review_channel",
        "layer": "io",
        "path_prefix": "src/codist/review_channel.py",
        "responsibility": "reviewer 通道：1–5 组串行探针、首个成功即用、预算与 15 分钟/1 小时/3 小时退避、实际组与提示词哈希入报告；代码评审复用同一份配置",
        "change_reason": "M6/REQ-19：通道只有全局配置文本，没有探针、退避与复用判定"
      },
      {
        "id": "doctor",
        "layer": "cli",
        "path_prefix": "src/codist/doctor.py",
        "responsibility": "规则块注入与自检的唯一入口：按项目实际在用的规则文件写带版本与 digest 的块、重复注入不留第二份；--skills 核对五片 skill 与路由及 skill 引用的每条命令",
        "change_reason": "M6/REQ-29、REQ-30、REQ-31：规则块、五片 skill 与命令漂移现在没有可核入口"
      },
      {
        "id": "plan",
        "layer": "cli",
        "path_prefix": "src/codist/plan.py",
        "responsibility": "进度报告生成与校验：--write 只生成纯 markdown 表格、--check 复算逐字节比对；六档状态按 traces 派生，不取墙钟",
        "change_reason": "M6/REQ-33：进度报告还是手写文档，没有派生与过期判定"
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
        "invoke": "{python} -m codist.findings --severity p2 --open",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.findings --severity p2 --open",
          "expect_exit": 0,
          "covers": [
            "W-01"
          ]
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed",
          "expect_exit": 0,
          "covers": [
            "W-02"
          ]
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok",
        "auth": "none",
        "limits": {
          "timeout_s": 180
        },
        "e2e": {
          "cmd": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok",
          "expect_exit": 0,
          "covers": [
            "W-03",
            "W-04"
          ]
        }
      },
      {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.review tick --root tests/fixtures/review-channel/retry-due",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.review tick --root tests/fixtures/review-channel/retry-due",
          "expect_exit": 0,
          "covers": [
            "W-05"
          ]
        }
      },
      {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.rules check",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.rules check",
          "expect_exit": 0,
          "covers": [
            "W-06"
          ]
        }
      },
      {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.plan --check",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0,
          "covers": [
            "W-07"
          ]
        }
      },
      {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.doctor --skills",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.doctor --skills",
          "expect_exit": 0,
          "covers": [
            "W-08"
          ]
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "review_debt#open_p2",
        "negative_case": "severity 写成闭集外的 p9 时必须拒绝：不能把 p2 清单降级成全量，也不能把 p9 当合法档位",
        "e2e": {
          "cmd": "{python} -m codist.findings --severity p2 --open",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.findings --severity p9 --open",
          "expect_exit": 2,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-02",
        "from": "entrypoint:EP-02",
        "to": "review_debt#closure_gate",
        "negative_case": "p2 债务记录缺 owner/due（或 status 不在闭集）时形状不成立，收口必须拒绝；合法 p2 未关闭的业务拒绝由 C-06 的 PRD verify 命令证明",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/p2-malformed",
          "expect_exit": 2,
          "error_code": "E_REVIEW_DEBT_SHAPE"
        }
      },
      {
        "id": "W-03",
        "from": "entrypoint:EP-03",
        "to": "review_channel#probe",
        "negative_case": "通道配置 6 组（闭集 1–5）必须在探针与发起之前被拒，不许先探再拒",
        "e2e": {
          "cmd": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/six-groups",
          "expect_exit": 2,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      },
      {
        "id": "W-04",
        "from": "entrypoint:EP-03",
        "to": "review_channel#reuse",
        "negative_case": "reviewers.json 的 `channels` 是对象（期望数组）或 `priority` 是字符串（期望整数）：字段类型不符必须拒绝；两份合法配置之间的复用漂移由 C-04 的测试证明",
        "e2e": {
          "cmd": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/config-type",
          "expect_exit": 2,
          "error_code": "E_TYPE_MISMATCH"
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-04",
        "to": "review_channel#backoff",
        "negative_case": "退避记录缺 retry_after 三段之一时必须拒绝：不许在退避窗口不明时继续发起",
        "e2e": {
          "cmd": "{python} -m codist.review tick --root tests/fixtures/review-channel/retry-due",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.review tick --root tests/fixtures/review-channel/retry-missing",
          "expect_exit": 2,
          "error_code": "E_FIELD_MISSING"
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-05",
        "to": "doctor#rules_check",
        "negative_case": "规则块缺 version 或 digest 必填字段时必须拒绝：不可判定的块不能当“未过期”用；版本不一致的 STALE 面由 C-02 的规则块测试证明",
        "e2e": {
          "cmd": "{python} -m codist.rules check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.rules check --root tests/fixtures/rules/missing-version",
          "expect_exit": 2,
          "error_code": "E_FIELD_MISSING"
        }
      },
      {
        "id": "W-07",
        "from": "entrypoint:EP-06",
        "to": "plan#check",
        "negative_case": "进度报告带 BOM 时必须拒绝：坏编码不能当成“未过期”放行",
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.plan --check --root tests/fixtures/plan/bom",
          "expect_exit": 2,
          "error_code": "E_DOC_BOM"
        }
      },
      {
        "id": "W-08",
        "from": "entrypoint:EP-07",
        "to": "doctor#skills_check",
        "negative_case": "skill 片超过 200 行或路由超过 50 行时必须拒绝（长度越界）；命令漂移（SKILL_DRIFT）没有已登记码，由 C-11 的清单测试与 propose(repair) 承接",
        "e2e": {
          "cmd": "{python} -m codist.doctor --skills",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.doctor --skills --root tests/fixtures/skills/over-limit",
          "expect_exit": 2,
          "error_code": "E_FIELD_OUT_OF_RANGE"
        }
      }
    ]
  },
  "entry": "T01",
  "scope": {
    "req_refs": [
      "REQ-15",
      "REQ-18",
      "REQ-19",
      "REQ-29",
      "REQ-30",
      "REQ-31",
      "REQ-33",
      "REQ-57"
    ],
    "ac_refs": [
      "AC-22",
      "AC-26",
      "AC-27",
      "AC-28",
      "AC-40",
      "AC-41",
      "AC-42",
      "AC-43",
      "AC-46",
      "AC-47",
      "AC-48",
      "AC-73"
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
  "tasks": [
    {
      "task_id": "T01",
      "title": "评审策略与 P0–P3 债务：p2 清单、收口门、提示词口径",
      "kind": "build",
      "depends_on": [],
      "order_reason": "唯一无依赖任务：P0–P3 口径与 p2 债务归宿是 AC-22/AC-26/AC-73 的共同前提，先定策略与债务模型，再谈通道和规则",
      "prerequisite": [
        "prd_registered(PRD-0001,31)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "先写红：P2Debt 探针断言 p2 清单可查、可核销、不降级，当前 open_p2 尚未实现",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.review_debt.open_p2.Probe.test_c1_list_open",
            "expect_exit": 1
          },
          "do": "先写红：P2Debt 探针断言 p2 清单可查、可核销、不降级，当前 open_p2 尚未实现",
          "intent": "red",
          "expect": "AssertionError: test_c1_list_open 期待 review_debt#open_p2 列出 p2 债并拒绝降级，清单查询尚未实现"
        },
        {
          "n": 2,
          "action": "跑 P2Debt：p2 清单可查、核销后消失；不存在把 p2 自动降级成 p3 的路径",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_findings.P2Debt",
            "expect_exit": 0
          },
          "do": "跑 P2Debt：p2 清单可查、核销后消失；不存在把 p2 自动降级成 p3 的路径",
          "intent": "green",
          "expect": "tests.test_findings.P2Debt 退出 0，覆盖 AC-26 的查询、核销与不降级三条"
        },
        {
          "n": 3,
          "action": "从 EP-01 走真实 CLI：按 severity=p2 只列未关闭债",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.findings --severity p2 --open",
            "expect_exit": 0
          },
          "do": "从 EP-01 走真实 CLI：按 severity=p2 只列未关闭债",
          "intent": "green",
          "expect": "EP-01 退出 0，`codist.findings --severity p2 --open` 的清单与 review_debt 债务记录同源，AC-26 的命令面可核"
        },
        {
          "n": 4,
          "action": "跑 ReviewPrompt：提示词逐字含 P0/P1 阻塞、P2 收口债清零、P3 不阻塞与跨门槛取高",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_review_policy.ReviewPrompt",
            "expect_exit": 0
          },
          "do": "跑 ReviewPrompt：提示词逐字含 P0/P1 阻塞、P2 收口债清零、P3 不阻塞与跨门槛取高",
          "intent": "green",
          "expect": "tests.test_review_policy.ReviewPrompt 退出 0，`src/codist/prompts/review.md` 同时含 P0–P3 四档与跨门槛字符串，覆盖 AC-22"
        },
        {
          "n": 5,
          "action": "先写红：ClosureGate 探针断言 p2 未关闭时收口被拒，当前 closure_gate 尚未实现",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.review_debt.closure_gate.Probe.test_c1_p2_open_rejected",
            "expect_exit": 1
          },
          "do": "先写红：ClosureGate 探针断言 p2 未关闭时收口被拒，当前 closure_gate 尚未实现",
          "intent": "red",
          "expect": "AssertionError: test_c1_p2_open_rejected 期待 review_debt#closure_gate 拒绝未关闭的 p2，收口门尚未实现"
        },
        {
          "n": 6,
          "action": "跑 ClosureGate：p1 与 p2 未关闭即不得收口，p3 必须转有 owner 与到期的欠账记录",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_review_closure",
            "expect_exit": 0
          },
          "do": "跑 ClosureGate：p1 与 p2 未关闭即不得收口，p3 必须转有 owner 与到期的欠账记录",
          "intent": "green",
          "expect": "tests.test_review_closure 退出 0，覆盖 AC-73 的 p1、p2、p3 三态；这也是 PRD AC-73 的 verify.cmd 原样执行"
        },
        {
          "n": 7,
          "action": "从 EP-02 走真实 CLI：债务清零的夹具上收口检查通过",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed",
            "expect_exit": 0
          },
          "do": "从 EP-02 走真实 CLI：债务清零的夹具上收口检查通过",
          "intent": "green",
          "expect": "EP-02 退出 0，`codist.closure check --milestone M6` 在 `tests/fixtures/review/p2-debt/closed` 上判 AC-73 的清零面可核"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07"
        ],
        "fail": [
          "p2 债务只写在评审报告里、清单查不到，或核销后仍出现在清单里：测试全绿也不算完成",
          "存在一条把 p2 自动降级成 p3 的代码路径：清单能查也不等于判据成立，这条不算完成",
          "p3 只在 review.md 里写过、没有 owner 与到期条件的欠账记录就收口：看着绿也不算完成",
          "提示词只抄了 P0–P3 标签、没有跨门槛取高：AC-22 的原文判据没被证明，不算完成"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-04",
          "assert": "AC-22：提示词原文含 P0–P3 四档与跨门槛取高（P0/P1 取 P0、P1/P2 取 P1、P2/P3 取 P2），`src/codist/prompts/review.md` 的跨门槛字符串可核"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-26：p2 债务清单可查、可核销；p2 不能自动降级为 p3，降级路径不存在"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "AC-26：EP-01 的 `codist.findings --severity p2 --open` 退出 0，清单与债务记录同源"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-06",
          "assert": "AC-73：p1/p2 未关闭时收口被拒；p3 未转 owner 与到期条件的欠账记录也被拒，只在 review.md 写过不算"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-07",
          "assert": "AC-73：EP-02 的 `codist.closure check --milestone M6` 在清零夹具上退出 0，收口门与产品面同源"
        }
      ],
      "must_not": [
        "不得把 p2 自动降级成 p3，也不得只把债务写在评审报告里而不落可核记录",
        "不得在 p1/p2 未关闭时放行收口，或把 p3 的一句说明当成欠账记录",
        "不得为了清单变绿而删除未关闭的 p2 条目或改写 severity",
        "不得让提示词与 review_debt 的策略常量各写一套 P0–P3 口径",
        "不得用 skipTest 或空断言让 ReviewPrompt / P2Debt / ClosureGate 变绿"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/prompts/review.md",
          "shape": "评审提示词原文：P0/P1 阻塞继续派工、P2 记收口债且收口必须清零、P3 不阻塞；跨门槛取高原样可核",
          "req_refs": [
            "REQ-15"
          ],
          "infrastructure": {
            "owner": "review_debt",
            "reason": "P0–P3 口径的唯一权威在 review_debt；提示词是它的可读投影，T01 交付"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/findings.py",
          "shape": "codist.findings 薄 CLI：--severity 闭集、--open 只列未关闭；判定与清单都委托 review_debt，不另写一套 severity 规则",
          "req_refs": [
            "REQ-18"
          ],
          "infrastructure": {
            "owner": "review_debt",
            "reason": "findings 只是 review_debt 债务清单的命令面，逻辑归属 service 层"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/review_debt.py",
          "shape": "p2 清单读取与核销、p2→p3 降级路径不存在；closure_gate 判 p1/p2 未关闭与 p3 未转 owner/到期欠账；策略常量承载 P0–P3 与跨门槛",
          "req_refs": [
            "REQ-18",
            "REQ-57"
          ],
          "infrastructure": {
            "owner": "review_debt",
            "reason": "T01 在既有 review_debt 模块上扩债务清单与收口门，不新建模块"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_review_policy.py",
          "shape": "ReviewPrompt.test_c1_p0_p3_prompt 与 PolicyDrift：提示词四档、跨门槛取高、缺原则判过期；断言文件内容与策略常量同源",
          "req_refs": [
            "REQ-15"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 新建策略提示词测试"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_findings.py",
          "shape": "P2Debt、AutoDowngradeProbe 与 CLI 反例：可查、可核销、不降级；severity 越界退 2",
          "req_refs": [
            "REQ-18"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 新建 p2 债务清单测试"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_review_closure.py",
          "shape": "ClosureGate 与 P2OpenBlocks：p1/p2 未关闭拒绝收口、p3 未转欠账拒绝、只在 review.md 写过不算；接缝用例调真实 closure.run_cases 并注入假下游执行器，断言未清 p1/p2 时执行器一次都没跑",
          "req_refs": [
            "REQ-57"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 新建收口门测试"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/fixtures/review/p2-debt/",
          "shape": "p2 未关闭、p2 已核销、p3 仅写在 review.md 三组输入，外加两个夹具根：`closed`（债务清零、收口可过）与 `p2-malformed`（p2 欠账记录缺 owner/due，形状不成立）；供 AC-26/AC-73 正反例共用",
          "req_refs": [
            "REQ-18",
            "REQ-57"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 新建债务与收口夹具"
          }
        },
        {
          "id": "D-08",
          "kind": "receipt",
          "name": "dispatch/DRW-0019/T01/receipt.md",
          "shape": "逐条命令与退出码、p2 清单前后对照、收口门三态、P0–P3 提示词原文引用",
          "req_refs": [
            "REQ-15",
            "REQ-18",
            "REQ-57"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 的施工收据"
          }
        },
        {
          "id": "D-09",
          "kind": "artifact",
          "name": "tests/review_debt/",
          "shape": "red 探针：`tests/review_debt/open_p2.py`（OpenP2，断言不降级）与 `tests/review_debt/closure_gate.py`（ClosureGate，断言 p1/p2/p3 三态）；路径镜像 `review_debt#open_p2` / `#closure_gate`",
          "req_refs": [
            "REQ-18",
            "REQ-57"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 新建 review_debt 的 red 探针"
          }
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 31,
          "hash": "f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d"
        },
        "req_refs": [
          "REQ-15",
          "REQ-18",
          "REQ-57"
        ],
        "ac_refs": [
          "AC-22",
          "AC-26",
          "AC-73"
        ]
      },
      "touches": [
        "output",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "review_debt#open_p2",
          "review_debt#closure_gate"
        ],
        "created": [
          {
            "path": "src/codist/prompts/review.md",
            "reason": "AC-22 的提示词原文"
          },
          {
            "path": "src/codist/findings.py",
            "reason": "AC-26 的 findings 薄 CLI"
          },
          {
            "path": "tests/test_review_policy.py",
            "reason": "AC-22 的提示词测试"
          },
          {
            "path": "tests/test_findings.py",
            "reason": "AC-26 的 p2 清单测试"
          },
          {
            "path": "tests/test_review_closure.py",
            "reason": "AC-73 的收口门测试"
          },
          {
            "path": "tests/fixtures/review/p2-debt/",
            "reason": "债务与收口夹具：p2 未关闭、p2 已核销、p3 仅写在 review.md 三组输入，以及 EP-02 用的 closed / p2-malformed 两个夹具根"
          },
          {
            "path": "tests/review_debt/",
            "reason": "T01 的 red 探针（镜像 review_debt 的符号）"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "不读墙钟：清单与收口门只按账本事实与注入的到期时间判",
          "input_hash": "p2 债务条目与收口输入的稳定摘要"
        },
        "error_taxonomy": [
          "business_reject",
          "input"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "reviewer 通道：1–5 组串行探针、退避与代码评审复用",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "通道探针的失败结局必须落到 T01 的 P0–P3 债务模型里；先有债务归宿，再谈全失败如何不放行",
      "prerequisite": [
        "prd_registered(PRD-0001,31)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "先写红：Channel 探针断言 1–5 组闭集，当前 0 组与 6 组尚未被拒",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds",
            "expect_exit": 1
          },
          "do": "先写红：Channel 探针断言 1–5 组闭集，当前 0 组与 6 组尚未被拒",
          "intent": "red",
          "expect": "AssertionError: test_c1_group_bounds 期待 review_channel#probe 拒绝 0 组与 6 组，探针尚未实现，AC-27/c1"
        },
        {
          "n": 2,
          "action": "跑 Channel：1–5 组串行探针、首个成功即用、探针失败仍发起被拒、全失败落 review.failed 不放行、报告记录实际组",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_review_channel.Channel",
            "expect_exit": 0
          },
          "do": "跑 Channel：1–5 组串行探针、首个成功即用、探针失败仍发起被拒、全失败落 review.failed 不放行、报告记录实际组",
          "intent": "green",
          "expect": "tests.test_review_channel.Channel 退出 0，覆盖 AC-27/c1 AC-27/c2 AC-27/c3 AC-27/c4 与 AC-28/c4"
        },
        {
          "n": 3,
          "action": "先写红：Reuse 探针断言复用声明必须指向同一份配置与探针摘要，当前复用判定尚未实现",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest",
            "expect_exit": 1
          },
          "do": "先写红：Reuse 探针断言复用声明必须指向同一份配置与探针摘要，当前复用判定尚未实现",
          "intent": "red",
          "expect": "AssertionError: test_c1_reuse_digest 期待 review_channel#reuse 拒绝摘要不可比的复用声明，AC-28/c3"
        },
        {
          "n": 4,
          "action": "跑 Reuse：代码评审与制品评审共用同一份配置、探针与退避表，探针成功前不发起评审",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_review_channel.Reuse",
            "expect_exit": 0
          },
          "do": "跑 Reuse：代码评审与制品评审共用同一份配置、探针与退避表，探针成功前不发起评审",
          "intent": "green",
          "expect": "tests.test_review_channel.Reuse 退出 0，覆盖 AC-28/c3 的配置复用声明"
        },
        {
          "n": 5,
          "action": "先写红：Backoff 探针断言全失败后写 15 分钟/1 小时/3 小时 retry_after，当前尚未实现",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after",
            "expect_exit": 1
          },
          "do": "先写红：Backoff 探针断言全失败后写 15 分钟/1 小时/3 小时 retry_after，当前尚未实现",
          "intent": "red",
          "expect": "AssertionError: test_c1_retry_after 期待 review_channel#backoff 写三段 retry_after，AC-28/c1"
        },
        {
          "n": 6,
          "action": "跑 Backoff：全失败写 15 分钟/1 小时/3 小时轮次，未到点重复发起被拒且只产生 retry_after",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_review_channel.Backoff",
            "expect_exit": 0
          },
          "do": "跑 Backoff：全失败写 15 分钟/1 小时/3 小时轮次，未到点重复发起被拒且只产生 retry_after",
          "intent": "green",
          "expect": "tests.test_review_channel.Backoff 退出 0，覆盖 AC-28/c1 AC-28/c2"
        },
        {
          "n": 7,
          "action": "从 EP-03 走真实 CLI：一轮制品评审在健康通道上跑完并记录实际组",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok",
            "expect_exit": 0
          },
          "do": "从 EP-03 走真实 CLI：一轮制品评审在健康通道上跑完并记录实际组",
          "intent": "green",
          "expect": "EP-03 退出 0，`codist.review run --type drawing` 在 `tests/fixtures/review-channel/ok` 上产出报告，覆盖 AC-27/c4 与 AC-28/c4"
        },
        {
          "n": 8,
          "action": "从 EP-04 走真实 CLI：退避到点的 tick 只按 retry_after 重试，不额外发起",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m codist.review tick --root tests/fixtures/review-channel/retry-due",
            "expect_exit": 0
          },
          "do": "从 EP-04 走真实 CLI：退避到点的 tick 只按 retry_after 重试，不额外发起",
          "intent": "green",
          "expect": "EP-04 退出 0，`codist.review tick` 在 `tests/fixtures/review-channel/retry-due` 上按 AC-28/c1 的三段 retry_after 重试"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08"
        ],
        "fail": [
          "0 组或 6 组被默认放行、探针失败仍发起评审：接口能跑也不算完成",
          "全失败只写日志、没有 review.failed 与 retry_after：报告看着绿也不算完成",
          "代码评审另写一份配置或探针：复用声明不成立，单测全绿也不算完成",
          "报告没有记录实际使用的组与提示词哈希：AC-27/c4 的判据没被证明"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-27：0 组/6 组被拒；探针失败仍发起被拒；全失败落 review.failed 且不放行；报告记录实际使用的组"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-06",
          "assert": "AC-28：全失败写 15 分钟/1 小时/3 小时 retry_after；未到点重复发起被拒且只产生 retry_after"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-07",
          "assert": "AC-27/c4 + AC-28/c4：EP-03 的 `codist.review run` 退出 0，报告记录实际组且探针先于发起"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-08",
          "assert": "AC-28/c1：EP-04 的 `codist.review tick` 退出 0，退避只按 retry_after 重试"
        }
      ],
      "must_not": [
        "不得允许 0 组或 6 组，也不得在探针失败时仍发起评审",
        "不得让全失败变成放行或只写日志，必须落 review.failed 与 retry_after",
        "不得为代码评审另写一份配置/探针，也不得跳过探针直接发起",
        "不得让报告省略实际使用的组或提示词哈希",
        "不得用真实网络调用或墙钟让测试不稳定；探针与时钟必须可注入"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/review_channel.py",
          "shape": "1–5 组串行探针、首个成功即用、15 分钟/1 小时/3 小时退避、实际组与提示词哈希入报告、复用同一配置。被 DRW-0016 T07 的 `review run`/`tick` 调用（`review#main` 持有命令解析/type/能力表权威）；T02 不改 `review.py`，只提供`probe`/`backoff`/`reuse`。消费前置：T07 的 run/tick 接受 `--root` 与仓库相对 `--artifact`，不满足则停住、由 DRW-0016 repair",
          "req_refs": [
            "REQ-19"
          ],
          "infrastructure": {
            "owner": "review_channel",
            "reason": "T02 新建 reviewer 通道；本图只加探针/退避/复用，不接管 DRW-0016 的 argue 事件"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_review_channel.py",
          "shape": "Channel（c1…c4）、Backoff（c1…c2）、Reuse（c3）与 Negatives：组数边界、失败不发起、全失败不放行、实际组、三段退避、配置复用",
          "req_refs": [
            "REQ-19"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 新建通道测试"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/fixtures/review-channel/",
          "shape": "0 组/6 组、探针全失败、可注入时钟与复用配置四组夹具；离线可跑，不连网",
          "req_refs": [
            "REQ-19"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 新建通道夹具"
          }
        },
        {
          "id": "D-04",
          "kind": "receipt",
          "name": "dispatch/DRW-0019/T02/receipt.md",
          "shape": "逐条命令与退出码、探针轮次与失败原因、retry_after 三段值、实际组与提示词哈希",
          "req_refs": [
            "REQ-19"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 的施工收据"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/review_channel/",
          "shape": "red 探针：`probe.py` / `backoff.py` / `reuse.py`，各含 Probe.test_c1_*，路径镜像 `review_channel#probe` / `#backoff` / `#reuse`",
          "req_refs": [
            "REQ-19"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 新建 review_channel 的 red 探针"
          }
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 31,
          "hash": "f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d"
        },
        "req_refs": [
          "REQ-19"
        ],
        "ac_refs": [
          "AC-27",
          "AC-28"
        ]
      },
      "touches": [
        "errors",
        "time",
        "config"
      ],
      "declarations": {
        "authority_of": [
          "review_channel#probe",
          "review_channel#backoff",
          "review_channel#reuse"
        ],
        "created": [
          {
            "path": "src/codist/review_channel.py",
            "reason": "AC-27/AC-28 的通道探针与退避（与 DRW-0016 T12 同文件，先建者建、后建者只改）"
          },
          {
            "path": "tests/test_review_channel.py",
            "reason": "AC-27/AC-28 的通道测试"
          },
          {
            "path": "tests/fixtures/review-channel/",
            "reason": "通道夹具：健康通道、6 组越界、复用声明漂移、retry_after 到点/缺三段，外加一份被评审的制品 drawing.md"
          },
          {
            "path": "tests/review_channel/",
            "reason": "T02 的 red 探针（镜像 review_channel 的符号）"
          }
        ],
        "idempotency": {
          "key": [
            "probe.config",
            "review.artifact",
            "review.revision"
          ],
          "unique": [
            "同一配置与同一制品的 retry_after 只写一次"
          ],
          "transaction": "探针失败与 review.failed/retry_after 同一次判定；重放不追加第二条"
        },
        "time": {
          "clock": "探针预算与 retry_after 的时点由命令行注入带时区 ISO-8601，不读墙钟",
          "tz": "Asia/Shanghai",
          "snapshot": "全失败时点与 retry_after 同一次快照"
        },
        "error_taxonomy": [
          "business_reject",
          "input",
          "conflict"
        ],
        "config": [
          {
            "name": "review_channel.groups",
            "source": "全局 reviewer 配置",
            "default": "1 组",
            "runtime": "每次评审前加载并校验 1–5 组"
          },
          {
            "name": "review_channel.budget",
            "source": "全局 reviewer 配置",
            "default": "单次 6 次/15 分钟，worker 3 次/90 分钟",
            "runtime": "探针与退避判定时读取"
          }
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "规则注入与 skill 漂移自检 + 进度报告派生",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "order_reason": "规则块与 skill 自检都要把「未注入/未确认」落成可复核阻塞，阻塞口径来自 T01 的债务归宿；进度报告只读同一账本事实",
      "prerequisite": [
        "prd_registered(PRD-0001,31)",
        "milestone_confirmed(M6)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "先写红：RuleCheck 探针断言版本/digest 与工具不一致即报过期，当前判定尚未实现",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version",
            "expect_exit": 1
          },
          "do": "先写红：RuleCheck 探针断言版本/digest 与工具不一致即报过期，当前判定尚未实现",
          "intent": "red",
          "expect": "AssertionError: test_c1_stale_version 期待 doctor#rules_check 报过期，规则块判定尚未实现，AC-41"
        },
        {
          "n": 2,
          "action": "跑 RuleCheck：规则块四态 OK/STALE/DRIFT/MISSING 各自可判，过期不静默使用",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_rules_injection.RuleCheck",
            "expect_exit": 0
          },
          "do": "跑 RuleCheck：规则块四态 OK/STALE/DRIFT/MISSING 各自可判，过期不静默使用",
          "intent": "green",
          "expect": "tests.test_rules_injection.RuleCheck 退出 0，覆盖 AC-41 的过期判定"
        },
        {
          "n": 3,
          "action": "从 EP-05 走真实 CLI：rules check 读规则块并报四态",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.rules check",
            "expect_exit": 0
          },
          "do": "从 EP-05 走真实 CLI：rules check 读规则块并报四态",
          "intent": "green",
          "expect": "EP-05 退出 0，`codist.rules check` 与 doctor 的规则块判定同源，AC-41 的命令面可核"
        },
        {
          "n": 4,
          "action": "跑 RuleBlock：四种规则文件检测、首次接入未确认阻塞、重复注入只留一份带版本与 digest 的块",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_rules_injection.RuleBlock",
            "expect_exit": 0
          },
          "do": "跑 RuleBlock：四种规则文件检测、首次接入未确认阻塞、重复注入只留一份带版本与 digest 的块",
          "intent": "green",
          "expect": "tests.test_rules_injection.RuleBlock 退出 0，覆盖 AC-40 与 AC-46 的机器半；人工确认记录仍由 D-10 证明"
        },
        {
          "n": 5,
          "action": "先写红：ProgressReport 探针断言同一输入两次生成逐字节相同，当前生成器尚未交付",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.plan.check.Probe.test_c1_byte_equal",
            "expect_exit": 1
          },
          "do": "先写红：ProgressReport 探针断言同一输入两次生成逐字节相同，当前生成器尚未交付",
          "intent": "red",
          "expect": "AssertionError: test_c1_byte_equal 期待 plan#check 的复算结果与文件一致，AC-42"
        },
        {
          "n": 6,
          "action": "跑 ProgressReport：同一输入（含注入时钟）两次生成逐字节相同，--check 复算与文件一致",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest tests.test_plan_report.ProgressReport",
            "expect_exit": 0
          },
          "do": "跑 ProgressReport：同一输入（含注入时钟）两次生成逐字节相同，--check 复算与文件一致",
          "intent": "green",
          "expect": "tests.test_plan_report.ProgressReport 退出 0，覆盖 AC-42 的逐字节一致"
        },
        {
          "n": 7,
          "action": "从 EP-06 走真实 CLI：plan --check 复算并判定 docs/PROGRESS.md 是否过期",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.plan --check",
            "expect_exit": 0
          },
          "do": "从 EP-06 走真实 CLI：plan --check 复算并判定 docs/PROGRESS.md 是否过期",
          "intent": "green",
          "expect": "EP-06 退出 0，`codist.plan --check` 的复算与派生结果同源，AC-42 的命令面可核"
        },
        {
          "n": 8,
          "action": "跑 StaleReport：用同一输入写出旧报告后再改账本事实，--check 必须判过期并拒绝",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_plan_report.StaleReport",
            "expect_exit": 0
          },
          "do": "跑 StaleReport：用同一输入写出旧报告后再改账本事实，--check 必须判过期并拒绝",
          "intent": "green",
          "expect": "tests.test_plan_report.StaleReport 退出 0，覆盖 AC-42 的过期拒绝半边（BOM 之外的另一条反例）"
        },
        {
          "n": 9,
          "action": "跑 ReportShape：PROGRESS.md 只有 markdown 表格、无代码围栏、六档状态都出现",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m unittest tests.test_plan_report.ReportShape",
            "expect_exit": 0
          },
          "do": "跑 ReportShape：PROGRESS.md 只有 markdown 表格、无代码围栏、六档状态都出现",
          "intent": "green",
          "expect": "tests.test_plan_report.ReportShape 退出 0，覆盖 AC-43 的机器半；人工判定仍由 D-10 证明"
        },
        {
          "n": 10,
          "action": "先写红：SkillDrift 探针断言 skill 引用了工具不支持的命令即 SKILL_DRIFT 并阻塞，当前漂移自检尚未实现",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift",
            "expect_exit": 1
          },
          "do": "先写红：SkillDrift 探针断言 skill 引用了工具不支持的命令即 SKILL_DRIFT 并阻塞，当前漂移自检尚未实现",
          "intent": "red",
          "expect": "AssertionError: test_c1_skill_drift 期待 doctor#skills_check 对不支持的命令报SKILL_DRIFT 并阻塞，AC-48"
        },
        {
          "n": 11,
          "action": "跑 SkillInventory 与 SkillDrift 两个类：五片 skill 与一片路由齐全、行数上限、不含契约正文、一次只加载一片；skill 引用的模块/子命令/flag 都必须在工具支持集合里，出现不存在的命令即 SKILL_DRIFT 并阻塞",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m unittest tests.test_skills_inventory",
            "expect_exit": 0
          },
          "do": "跑 SkillInventory 与 SkillDrift 两个类：五片 skill 与一片路由齐全、行数上限、不含契约正文、一次只加载一片；skill 引用的模块/子命令/flag 都必须在工具支持集合里，出现不存在的命令即 SKILL_DRIFT 并阻塞",
          "intent": "green",
          "expect": "tests.test_skills_inventory 退出 0，覆盖 AC-47 的机器半，并用 SkillDrift 的拒绝断言覆盖 AC-48 的 SKILL_DRIFT 阻塞面；命令面另由 EP-07 证明"
        },
        {
          "n": 12,
          "action": "从 EP-07 走真实 CLI：doctor --skills 列五片与路由，并逐条核对 skill 引用的命令",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m codist.doctor --skills",
            "expect_exit": 0
          },
          "do": "从 EP-07 走真实 CLI：doctor --skills 列五片与路由，并逐条核对 skill 引用的命令",
          "intent": "green",
          "expect": "EP-07 退出 0，`codist.doctor --skills` 逐条核对 skill 引用的命令，AC-48 的命令面可核"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08",
          "C-09",
          "C-10",
          "C-11",
          "C-12"
        ],
        "fail": [
          "规则块写到默认 AGENTS.md 而不是项目实际在用的文件，或重复注入留下两份：测试绿也不算完成",
          "规则块版本与工具不一致时静默使用：四态判定失守，其余绿都不算完成",
          "进度报告生成器取墙钟或代码围栏被放过：逐字节一致与纯表格两条判据都失效",
          "skill 引用了不存在的命令却报 OK：doctor 自检形同虚设，不算完成",
          "把 manual AC 的机器半当成人工判定已通过：AC-40/AC-43/AC-46/AC-47 必须有人的确认记录"
        ]
      },
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-04",
          "assert": "AC-40/AC-46 机器半：检测实际在用的规则文件、首次接入未确认阻塞、重复注入只留一份带版本与 digest 的块"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "AC-41：规则块版本/digest 与工具不一致时报过期，四态 OK/STALE/DRIFT/MISSING 各自可判"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "AC-41：EP-05 的 `codist.rules check` 退出 0，判定与 doctor 一处同源"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-06",
          "assert": "AC-42：同一输入两次生成逐字节相同；--check 复算与文件一致"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-07",
          "assert": "AC-42：EP-06 的 `codist.plan --check` 退出 0，复算与派生结果同源"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-09",
          "assert": "AC-43 机器半：PROGRESS.md 是纯 markdown 表格、无代码围栏、六档状态齐全"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-11",
          "assert": "AC-47 机器半：五片 skill 与路由齐全、每片≤200 行/路由≤50 行、不含契约正文、写明一次只加载一片"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-12",
          "assert": "AC-48：EP-07 的 `codist.doctor --skills` 退出 0，skill 引用的每条命令都被工具支持"
        },
        {
          "id": "X-09",
          "kind": "machine",
          "run": "C-08",
          "assert": "AC-42 过期半边：合法编码但内容过期的报告必须被 `plan --check` 拒绝"
        },
        {
          "id": "X-10",
          "kind": "manual",
          "assert": "AC-40：在无规则块项目首次接入，写出带版本与 digest 的规则块并请用户确认；未确认不开工"
        },
        {
          "id": "X-11",
          "kind": "manual",
          "assert": "AC-46：只有 CLAUDE.md 的项目写进 CLAUDE.md 且不建 AGENTS.md；重复注入只留一份；doctor 写明文件与依据"
        },
        {
          "id": "X-12",
          "kind": "manual",
          "assert": "AC-43：plan --write 后 docs/PROGRESS.md 无代码围栏，六档状态都出现过"
        },
        {
          "id": "X-13",
          "kind": "manual",
          "assert": "AC-47：doctor --skills 列出五片与路由，每片≤200 行/路由≤50 行，每片不含契约正文，说明一次只加载一片"
        },
        {
          "id": "X-14",
          "kind": "machine",
          "run": "C-11",
          "assert": "AC-48：SkillDrift 断言 skill 引用的模块/子命令/flag 不在工具支持集合时报 SKILL_DRIFT 并阻塞；`tests.test_skills_inventory` 同时跑SkillInventory（AC-47 机器半）与 SkillDrift（AC-48 拒绝面）"
        }
      ],
      "must_not": [
        "不得在判断不了项目实际规则文件时默认 AGENTS.md，必须先问人并阻塞",
        "不得让重复注入留下第二份规则块，或让过期规则块静默使用",
        "不得让进度报告生成器取墙钟、写代码块或手改 docs/PROGRESS.md",
        "不得把 skill 里不存在的命令当成漂移以外的事情放行",
        "不得把 AC-40/AC-43/AC-46/AC-47 的机器半写成人工判定已通过"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/rules.py",
          "shape": "codist.rules 薄 CLI：check 读规则块并输出版本/digest 四态；注入与判定委托 doctor，规则文件按项目实际检测，判断不了就问人",
          "req_refs": [
            "REQ-29"
          ],
          "infrastructure": {
            "owner": "doctor",
            "reason": "规则块判定与注入的唯一权威在 doctor；rules 只是命令面"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/doctor.py",
          "shape": "规则文件检测与注入（四种候选、按标记替换、版本+digest）、首次接入未确认阻塞；--skills 列五片与路由并核对 skill 引用的命令",
          "req_refs": [
            "REQ-30",
            "REQ-31"
          ],
          "infrastructure": {
            "owner": "doctor",
            "reason": "T03 在既有 doctor 模块上扩 --skills 与规则块自检"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "src/codist/plan.py",
          "shape": "进度报告生成与校验：纯 markdown 表格、六档状态按 traces 派生、不取墙钟；--check 逐字节复算，BOM/代码围栏拒绝",
          "req_refs": [
            "REQ-33"
          ],
          "infrastructure": {
            "owner": "plan",
            "reason": "T03 扩既有 plan 的生成与过期判定"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_rules_injection.py",
          "shape": "RuleBlock、RuleCheck、UnconfirmedProbe：四文件检测、重复注入、未确认阻塞、四态过期判定",
          "req_refs": [
            "REQ-29"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建规则注入测试"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_skills_inventory.py",
          "shape": "SkillInventory + SkillDrift 两个类：五片与路由、行数上限、无契约正文、一次只加载一片；skill 引用的模块/子命令/flag 不在工具支持集合时SKILL_DRIFT 并阻塞（AC-47 机器半 + AC-48 拒绝面）",
          "req_refs": [
            "REQ-30"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建 skill 清单测试"
          }
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "tests/test_plan_report.py",
          "shape": "ProgressReport、ReportShape、StaleReport、CodeFenceProbe：逐字节一致、纯表格、六档、合法编码但内容过期拒绝、BOM/代码围栏拒绝",
          "req_refs": [
            "REQ-33"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建进度报告测试"
          }
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/fixtures/rules/",
          "shape": "只有 AGENTS.md / 只有 CLAUDE.md / 无规则文件 / 过期规则块 / 缺 version 或 digest 的块五组夹具；供 AC-40/AC-41/AC-46 与 W-06 共用",
          "req_refs": [
            "REQ-29"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建规则注入夹具"
          }
        },
        {
          "id": "D-08",
          "kind": "artifact",
          "name": "tests/fixtures/plan/",
          "shape": "干净报告、带 BOM、带代码围栏三组夹具；供 AC-42/AC-43 与 plan --check 反例共用",
          "req_refs": [
            "REQ-33"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建进度报告夹具"
          }
        },
        {
          "id": "D-09",
          "kind": "artifact",
          "name": "tests/fixtures/skills/",
          "shape": "五片+路由齐全、缺一片、路由超 50 行、skill 引用不存在命令四组夹具",
          "req_refs": [
            "REQ-30"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建 skill 夹具"
          }
        },
        {
          "id": "D-10",
          "kind": "artifact",
          "name": "dispatch/M6/manual.jsonl",
          "shape": "AC-40/AC-43/AC-46/AC-47 四条人工判定记录，status=open 即未验证；by/at/evidence 由督导在 M6 收口前填",
          "req_refs": [
            "REQ-29",
            "REQ-30",
            "REQ-33"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "人工判定记录属证据（与 receipt 同类），由督导在 M6 收口前写；不进 created，因为 forbidden 把 dispatch/** 划为实现禁区"
          }
        },
        {
          "id": "D-11",
          "kind": "receipt",
          "name": "dispatch/DRW-0019/T03/receipt.md",
          "shape": "逐条命令与退出码、规则文件检测依据、四态对照、两次生成字节对照、skill 行数与漂移清单",
          "req_refs": [
            "REQ-29",
            "REQ-30",
            "REQ-31",
            "REQ-33"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 的施工收据"
          }
        },
        {
          "id": "D-12",
          "kind": "artifact",
          "name": "skills/",
          "shape": "五片 skill 与一片路由：新建 router（≤50 行）与 requirements/prd/review/supervisor 四片（各≤200 行）；出图片复用既有 skills/codist-drawing/SKILL.md（76 行）。每片只写此刻做什么、不复制契约，写明一次只加载一片",
          "req_refs": [
            "REQ-30"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "AC-47 的实际制品归宿：skills/ 下的六份 SKILL.md 由 T03 负责整理，tests/fixtures/skills/ 只放反例"
          }
        },
        {
          "id": "D-13",
          "kind": "artifact",
          "name": "tests/doctor/",
          "shape": "red 探针：`tests/doctor/rules_check.py` 与 `tests/doctor/skills_check.py`，各含 Probe.test_c1_*，路径镜像 `doctor#rules_check` / `#skills_check`",
          "req_refs": [
            "REQ-29",
            "REQ-31"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建 doctor 的 red 探针"
          }
        },
        {
          "id": "D-14",
          "kind": "artifact",
          "name": "tests/plan/",
          "shape": "red 探针：`tests/plan/check.py` 含 Probe.test_c1_byte_equal，路径镜像 `plan#check`",
          "req_refs": [
            "REQ-33"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "T03 新建 plan 的 red 探针"
          }
        }
      ],
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 31,
          "hash": "f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d"
        },
        "req_refs": [
          "REQ-29",
          "REQ-30",
          "REQ-31",
          "REQ-33"
        ],
        "ac_refs": [
          "AC-40",
          "AC-41",
          "AC-42",
          "AC-43",
          "AC-46",
          "AC-47",
          "AC-48"
        ]
      },
      "touches": [
        "errors",
        "output",
        "config",
        "time"
      ],
      "declarations": {
        "authority_of": [
          "doctor#rules_check",
          "doctor#skills_check",
          "plan#check"
        ],
        "created": [
          {
            "path": "src/codist/rules.py",
            "reason": "AC-41 的 rules 薄 CLI"
          },
          {
            "path": "tests/test_rules_injection.py",
            "reason": "AC-40/41/46 的规则注入测试"
          },
          {
            "path": "tests/test_skills_inventory.py",
            "reason": "AC-47/48 的 skill 清单测试"
          },
          {
            "path": "tests/test_plan_report.py",
            "reason": "AC-42/43 的进度报告测试"
          },
          {
            "path": "tests/fixtures/rules/",
            "reason": "规则注入夹具"
          },
          {
            "path": "tests/fixtures/plan/",
            "reason": "进度报告夹具"
          },
          {
            "path": "tests/fixtures/skills/",
            "reason": "skill 夹具"
          },
          {
            "path": "skills/codist-requirements/SKILL.md",
            "reason": "AC-47 的记需求片"
          },
          {
            "path": "skills/codist-prd/SKILL.md",
            "reason": "AC-47 的出 PRD 片"
          },
          {
            "path": "skills/codist-review/SKILL.md",
            "reason": "AC-47 的评审片"
          },
          {
            "path": "skills/codist-supervisor/SKILL.md",
            "reason": "AC-47 的督导片"
          },
          {
            "path": "skills/codist-router/SKILL.md",
            "reason": "AC-47 的路由片（≤50 行，新建）"
          },
          {
            "path": "tests/doctor/",
            "reason": "T03 的 red 探针（镜像 doctor 的符号）"
          },
          {
            "path": "tests/plan/",
            "reason": "T03 的 red 探针（镜像 plan 的符号）"
          }
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "进度报告不取墙钟；同一输入（含注入时钟）两次生成逐字节相同",
          "input_hash": "账本事件、traces 与里程碑表的稳定摘要"
        },
        "config": [
          {
            "name": "rules.files",
            "source": "项目根实际在用的规则文件",
            "default": "无默认；判断不了必须问人并阻塞",
            "runtime": "每次注入与 rules check 时检测"
          },
          {
            "name": "skills.limits",
            "source": "REQ-30",
            "default": "每片 200 行、路由 50 行",
            "runtime": "doctor --skills 时读取"
          }
        ],
        "error_taxonomy": [
          "business_reject",
          "input",
          "not_found"
        ],
        "time": {
          "clock": "进度报告与规则块自检不读墙钟；报告时点由命令行注入带时区 ISO-8601",
          "tz": "Asia/Shanghai",
          "snapshot": "同一账本输入快照；两次生成逐字节相同"
        }
      }
    }
  ],
  "handover": [
    {
      "module": "review_debt",
      "to_drawing": "DRW-0019",
      "to_task": "T01",
      "capability_ref": "dispatch/DRW-0019/prompt.md#产出要求（operator 派发本图）"
    },
    {
      "module": "review_channel",
      "to_drawing": "DRW-0019",
      "to_task": "T02",
      "capability_ref": "dispatch/DRW-0019/prompt.md#产出要求（operator 派发本图）"
    },
    {
      "module": "doctor",
      "to_drawing": "DRW-0019",
      "to_task": "T03",
      "capability_ref": "dispatch/DRW-0019/prompt.md#产出要求（operator 派发本图）"
    }
  ],
  "confirmation": {
    "by": "supervisor",
    "at": "2026-11-16T02:30:00+08:00",
    "capability_ref": "probe",
    "drawing_hash": "0000000000000000000000000000000000000000000000000000000000000000"
  }
}
```
