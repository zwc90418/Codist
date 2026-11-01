# 术语缺失样例

这份夹具用于 AC-57 的反例：PRD 有术语表，但需求里用了不在表内的术语。

## 术语表

| 术语 | 定义 | 来源 |
|---|---|---|
| `TRACE_ID` | 需求追踪号 | codist/2026-10-23-closure#16 |

```codist-prd
{
  "requirements": [
    {
      "req_id": "REQ-01",
      "statement": "每条需求都要带 `TRACE_ID`，并申报 `UNKNOWN_TERM`。"
    }
  ],
  "acceptance": []
}
```
