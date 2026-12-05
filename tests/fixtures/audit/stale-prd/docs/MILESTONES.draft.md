# 划分

```codist-milestones
{
  "schema": "codist/milestones@2",
  "prd": {
    "id": "PRD-0001",
    "rev": 2,
    "hash": "680fd334860abb86a22c1efe21f536af262f67b8ebf1d797815f56bb64327dc5"
  },
  "arch": {
    "id": "ARCH-0001",
    "rev": 1,
    "hash": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
  },
  "scale_hint": {
    "mode": "na",
    "derived_count": 1,
    "rationale": "夹具只有一个里程碑，按 na 模式不推导个数"
  },
  "milestones": [
    {
      "id": "M1",
      "title": "夹具里程碑",
      "after": [],
      "from_state": "PRD rev2 工作稿",
      "to_state": "只认账本里已注册的那一版",
      "req_refs": [
        "REQ-01",
        "REQ-02"
      ]
    }
  ]
}
```
