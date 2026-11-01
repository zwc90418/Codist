# 里程碑划分提案

六个里程碑，61 条需求全部有归属。M1 覆盖的是"能让整条流程跑通"的那一批；图纸侧的
产品级校验（L1 关系层、干跑门禁、字段互指）也在 M1，但 M1 的图纸会分多张出，
第一张只覆盖跑通所必需的部分。

| 里程碑 | 名称 | 起点 | 目标 | 需求数 |
|---|---|---|---|---|
| M1 | 地基与契约 | 空仓库，只有工具骨架 | 讨论、PRD、里程碑、图纸四段跑通，账本读取面与消费者出口可用 | 32 |
| M2 | 变更、预算与收口 | 图能出，但一动工就改不了 | 图能改、能插 repair、预算到顶会跳闸、里程碑能收口 | 8 |
| M3 | 施工闭环 | 任务都还停在 pending | 一个任务能走到 completed（假 worker） | 5 |
| M4 | 评审闭环 | 任务到 completed 就停住 | 同一任务被评审收口到 accepted，整轮离线跑通 | 8 |
| M5 | 督导与裁决 | 每一步都要人手推 | 无人值守跑完一轮，争议按三段走完 | 3 |
| M6 | 接入与汇报 | 只有源码，没有交付形态 | 新项目只凭 skill 就能接入并跑完整个流程 | 5 |

划分是图纸的输入：确认之后由校验器写 `docs/plan.milestones.json`，图纸的 `milestone`
只能是这里面已确认的一个。

M1 收口时 `docs/closure/M1.json` 要记两条 AC 级延后（`ac_deferred[]`，PRD rev11 / AC-72）：
**AC-02 → M5**（删快照后启动要督导 tick）、**AC-61 → M3**（baseline 任务走完整状态链）。
有记录才计入覆盖，仍不算已验证；到期里程碑必须补上人工判定，deferred 不是永久豁免。

```codist-milestones
{
  "schema": "codist/milestones@1",
  "prd": {
    "id": "PRD-0001",
    "rev": 12,
    "hash": "1eb25598c9a6d983fc1474fd0887932f764670d389f26c552c10b0ff1f29ea51"
  },
  "milestones": [
    {
      "id": "M1",
      "title": "地基与契约",
      "after": [],
      "from_state": "空仓库，只有工具骨架",
      "to_state": "讨论、PRD、里程碑、图纸四段跑通，账本读取面与消费者出口可用",
      "req_refs": [
        "REQ-01",
        "REQ-02",
        "REQ-03",
        "REQ-04",
        "REQ-05",
        "REQ-20",
        "REQ-21",
        "REQ-22",
        "REQ-23",
        "REQ-24",
        "REQ-25",
        "REQ-26",
        "REQ-27",
        "REQ-28",
        "REQ-37",
        "REQ-41",
        "REQ-42",
        "REQ-43",
        "REQ-44",
        "REQ-45",
        "REQ-46",
        "REQ-47",
        "REQ-48",
        "REQ-49",
        "REQ-50",
        "REQ-51",
        "REQ-52",
        "REQ-53",
        "REQ-54",
        "REQ-55",
        "REQ-60",
        "REQ-61"
      ]
    },
    {
      "id": "M2",
      "title": "变更、预算与收口",
      "after": [
        "M1"
      ],
      "from_state": "图能出，但一动工就改不了",
      "to_state": "图能改、能插 repair、预算到顶会跳闸、里程碑能收口",
      "req_refs": [
        "REQ-34",
        "REQ-35",
        "REQ-36",
        "REQ-38",
        "REQ-39",
        "REQ-56",
        "REQ-58",
        "REQ-59"
      ]
    },
    {
      "id": "M3",
      "title": "施工闭环",
      "after": [
        "M2"
      ],
      "from_state": "任务都还停在 pending",
      "to_state": "一个任务能走到 completed（假 worker）",
      "req_refs": [
        "REQ-06",
        "REQ-07",
        "REQ-09",
        "REQ-10",
        "REQ-40"
      ]
    },
    {
      "id": "M4",
      "title": "评审闭环",
      "after": [
        "M3"
      ],
      "from_state": "任务到 completed 就停住",
      "to_state": "同一任务被评审收口到 accepted，整轮离线跑通",
      "req_refs": [
        "REQ-12",
        "REQ-13",
        "REQ-14",
        "REQ-15",
        "REQ-16",
        "REQ-17",
        "REQ-18",
        "REQ-57"
      ]
    },
    {
      "id": "M5",
      "title": "督导与裁决",
      "after": [
        "M4"
      ],
      "from_state": "每一步都要人手推",
      "to_state": "无人值守跑完一轮，争议按三段走完",
      "req_refs": [
        "REQ-08",
        "REQ-11",
        "REQ-19"
      ]
    },
    {
      "id": "M6",
      "title": "接入与汇报",
      "after": [
        "M5"
      ],
      "from_state": "只有源码，没有交付形态",
      "to_state": "新项目只凭 skill 就能接入并跑完整个流程",
      "req_refs": [
        "REQ-29",
        "REQ-30",
        "REQ-31",
        "REQ-32",
        "REQ-33"
      ]
    }
  ]
}
```
