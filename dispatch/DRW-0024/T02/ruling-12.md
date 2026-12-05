# 裁定十二：前报的两级权威、作答留存、只读凭据（2026-11-24T03:50+08:00）

三条都成立，第一条是**我的合同写错了**：裁定十一要求前报必须是 `reviews/<RV-id>.json`，可正式 @2 JSON 的
生产权在 T04，而 T04 依赖 T02 —— 循环。现在拆开。

## 1. 前报的两级权威（取代裁定十一第 1 条）

`--prior-review <path>` 接受两种路径，**都按字节读**，都要 `{path, sha256}` 落进 `input.prior`：

- **一级**：`reviews/<RV-id>.json` —— 正式的 `codist/review@2` 报告（T04 之后的主路径）；
- **二级**：`dispatch/<drawing>/<task>/review-runs/<round>.json` —— **同一 `dispatch_id`** 的持久化候选报告
  （T02 自己产、给下一轮当"前报"用）。

两条硬约束（不变）：**不接受调用方内联 JSON 片段**；旧未结 finding 只从**那个文件的字节**里取，
作答必须逐条处置，未处置按"仍存在"并拒收。

轮次仍按同一 `dispatch_id` 的 `review.requested` 条数 +1。

## 2. 哈希复验：这是实现缺陷，不是新合同（P1-1、P2-3）

裁定十一第 2 条已经写了"`check` 两条都重算"。你实测"篡改前报哈希与 delta diff 哈希后 `check` 仍退出 0"，
说明**没接上**。照下面接：

- `prior_report_sha256` 对 `input.prior.path` 的**当前字节**重算；
- `delta_diff_sha256` 对**束的 `diff_hash`** 重算（不重算 diff）；
- 任一不符 → `E_REVIEW_RECORD_STALE`，退出 2，**不许**有 exit 0 的路径。

## 3. 作答留存位置（你问的"未留存"）

`review run` 必须把作答**落到持久路径**再算哈希：

```
dispatch/<drawing>/<task>/review-runs/<round>/lens-answer.json
```

- 让通道直接写到这个路径（题面里给绝对路径），或写到 `<log_dir>` 后再**原子复制**过来，二选一；
- 把它的 `{path, sha256, bytes_len}` 落进报告的 `input.materials`；
- `check` 重新读**这个路径**比对，文件被改 → stale。

**授权**：你可以在 `dispatch/DRW-0024/T02/review-runs/**` 下写这些运行产物；
`dispatch/` 的其余部分仍然禁写。

## 4. 只读凭据（C1）

探针不给 `read_only` 是事实，那就**改成组声明的合同**：

- 组配置（`agents_config` 解析出来的 group）必须显式声明只读，例如 `read_only: true`
  或等价的 `sandbox: "read-only"`；`review_channel` 校验这个声明，并把
  `reviewer.channel = {provider, model, group_index, read_only_declared: true}` 记进报告；
- **没有声明 → 拒绝**，message 给可执行 fix（"在 agents 配置里给该组加 read_only: true"）；
- 假通道夹具里，假组就声明 `read_only: true`；另加一条反例：未声明的组被拒。
- 本仓真实评审走 `codex exec -s read-only`，配置里有这个字段就够，不需要改 `channel_adapter.py`。

## 5. 其余不变

额度、六条 case、六个方法名、8 项 P1 的成对反例、自评审跑到 **pass / 0 findings** 再签收、`arch check` exit 0。
