# 第 6 轮 blocked：codex round6 复审无法执行（API 配额）

> 状态：DRW-0005 rev4 **已注册**（`operator.override` seq 113、`drawing.validated` seq 114），机器验收全绿。唯一没做成的是 **codex 只读复审**：`codex exec` 两次都在请求阶段被服务端拒绝，没有任何评审内容产出。

## 1. 缺什么

`codex exec`（模型 `gpt-6-astra-high`，只读）对 `round6-prompt.md` 的两次调用都返回：

```
unexpected status 403 Forbidden: Insufficient user quota, remaining quota: ¥-0.015426
request id 202611030910034090761428268d9d61JeESqvy（第一次）
request id 202611030910311468183288268d9d61wQYDll4（第二次）
```

这是 codex 通道的账号配额问题，不是仓库/图纸缺陷，也不是本会话能自行修复的（不能换 key、不能替 operator 充值、任务书规定模型沿用 `gpt-6-astra-high`）。

## 2. 需要 operator 决定的事

1. 恢复 codex 配额后重跑 `round6-*`（必要时 `round6b-*`），模型仍 `gpt-6-astra-high`；或
2. 书面指定替代评审通道/模型（把 `capability_ref` 写清，例如 `operator@<时间>:authorize-round6-alternate-review`）。

在此之前，我不把 R2 标成“codex 已接受”，也不把 `created_by` 语义当成已被评审确认。

## 3. 改哪些文件

- **不需要改仓库文件**；复审结论只落在仓库外的 `codist-review-evidence/round6-codex.md` / `.err`。
- 如果复审给出 P1 且要求改图，那需要 **DRW-0005 rev5 + 一条新的 `operator.override`**（超出本轮“只此一条 override”的授权），到时按第 7 轮另开 blocked；本轮不会擅自改已注册的 rev4。

## 4. 验收判据（不变）

- `round6-*` / `round6b-*` 无未处置 P0/P1；
- EP-04（`codist.drawing check drawings/DRW-0005.md --stage list`，created_by T02 / resolution_by T04）的 `created_by` 语义被**明确接受**，而不是靠“新 id + 同命令”绕过；
- W-04/W-05/W-06 的三份合法参数夹具被认为真的证明了“断开目标检查器后负例失效”。

## 5. 我在此期间做完的部分（与复审无关）

- rev4 注册：override seq 113、validated seq 114、`drawing_hash=682704d1…`；账本只追加 2 条（112 → 114），seq108 与其它图未动。
- full check 连跑两次 `[]`、exit 0、事件数不变；全量 **1123 tests OK**；9 张图 `--stage list` 全 pass；`ledger verify --full` / `plan --check` / `claims check` / `sources check` 全 0。
- 详见 `dispatch/M2/round-2026-11-03c-report.md`。

## 6. 证据对齐（避免误读）

仓库外 `codist-review-evidence/` 下：`round6-prompt.md`（提示词）、`round6-codex.err` 与 `round6b-codex.err`（只有 403 与连接重试记录，**没有评审内容**）、`round6-codex.md` 与 `round6b-codex.md`（未生成或为空）。不要把 `.err` 当评审结论引用。
