# M9-REVREC 收据（receipt）

本收据逐条记录把 `dispatch/M9/REVIEW-PRD39/` 四轮真实 `codex exec -m gpt-6.2-astra -s read-only` 独立评审落盘为仓内 `codist/review@2` 评审记录后的文件核对、真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令追加至 `dispatch/M9/REVREC/gates.log`（只追加、不改写旧行）。

## 1. 目标文件核对（`reviews/` 下精确 2 个文件）

| 文件 | schema | conclusion | 绑定对象 | 字节数 / canonical 字节数 | SHA-256 |
|---|---|---|---|---:|---|
| `reviews/PRD-0001.rev42.review.json` | `codist/review@2` | `pass` | `prd/PRD-0001.md`（rev42，bytes=298955，file sha256=`edf929fded11da941cee9f95ec4a8a29702c92f7a020bfeb974c4a0adfc8f8e6`，`prd_hash=c9e6b72dfb38c62dd02ffebf986246454f7eddc727ff123a2e065520ff374d8d`） | 11470 / 7979 | `d69fed229eddc2a7e7b5daaaa6531b5b2dd2bd377c943e1e62370e653e6d3ccc` |
| `reviews/PRD-0001.rev39.review.json` | `codist/review@2` | `fail` | `prd/PRD-0001.rev39.json`（rev39 注册快照，bytes=219618，file sha256=`961a7395ff7a72dee6e2ecf9e785c57e35a7e9a5dc5e2ac44167496aafd00364`，`prd_hash=35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`） | 19793 / 15340 | `dae8733aa92cc0734dd36459903d8a418411bba5301e4921d032d26aaef2aafb` |

关键字段核对：

- **形状口径**：对照 `reviews/PRD-0001.rev32.review.json`、`src/codist/review_schema.py`（`REPORT_FIELDS` 闭集、`MAX_FINDINGS=40`、`MAX_BRIEF_CHARS=600`、`MAX_REPORT_BYTES=65536`）、`src/codist/review_placeholder.py`、`src/codist/review_record_gate.py` 与 `src/codist/review_debt.py`。两份文件均采用 `codist/review@2`，不自创未登记顶层字段。
- **执行者与真实时间**：
  - `reviewer`: `{"by": "codex gpt-6.2-astra / high / 只读", "role": "independent-reviewer", "independence_declared": true}`
  - `rev42.at`: `2026-11-25T04:22:42+08:00`（取自 `dispatch/M9/REVIEW-PRD39/astra-r4-rev42.md` 文件修改时间）
  - `rev39.at`: `2026-11-25T03:48:30+08:00`（取自 `dispatch/M9/REVIEW-PRD39/astra-r1.md` 文件修改时间）
- **rev42 处置摘要**：`exits[]` 与 `brief`（535 字 ≤ 600）逐轮列出 r1–r4 四个文件路径与结论（`astra-r1.md` fail P0=5 P1=16 P2=1、`astra-r2-rev40.md` fail P0=2 P1=4 P2=1、`astra-r3-rev41.md` fail P0=0 P1=1 P2=1、`astra-r4-rev42.md` pass P0=0 P1=0 P2=0），写明 r1 原 22 条 findings 已修 / P0 归零，明确限定为只读静态条文与契约复核、未声称运行通过测试或通过全部产品判据。
- **rev39 findings 与取代声明**：从 `dispatch/M9/REVIEW-PRD39/astra-r1.md` 原样转录全部 22 条 findings（`P0=5`、`P1=16`、`P2=1`，`severity`/`path`/`message`/`fix` 逐字一致，未改写严重度）；因 `@2` 顶层字段为闭集，按等价位将 `superseded_by: "PRD-0001 rev42"` 写入 `brief`（347 字 ≤ 600）、`input.artifact.label` 与 `exits[0].superseded_by`。

## 2. 验收命令与真实输出

环境：`cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"`

### 2.1 `codist.review check reviews/PRD-0001.rev42.review.json`

- 命令：`py -X utf8 -m codist.review check reviews/PRD-0001.rev42.review.json`
- 退出码：**`0`**
- 原始输出：`dispatch/M9/REVREC/run/01-review-check-rev42.out`
- 输出 SHA-256：`40e64adb1809e43f63590f60684e19d8e92b7f78b56bfbc2ee9017eff1155eb7`
- 内容：

```text
review check: type=prd root=. records=ok
```

### 2.2 `codist.review check reviews/PRD-0001.rev39.review.json`

- 命令：`py -X utf8 -m codist.review check reviews/PRD-0001.rev39.review.json`
- 退出码：**`0`**
- 原始输出：`dispatch/M9/REVREC/run/02-review-check-rev39.out`
- 输出 SHA-256：`40e64adb1809e43f63590f60684e19d8e92b7f78b56bfbc2ee9017eff1155eb7`
- 内容：

```text
review check: type=prd root=. records=ok
```

### 2.3 `codist.prd check prd/PRD-0001.md`

- 命令：`py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：**`2`**
- 原始输出：`dispatch/M9/REVREC/run/03-prd-check.out`
- 输出 SHA-256：`204ba8eaa1b21fe93b417db03af214ccad28d3956cb50966bda403544abedc90`
- 统计：共 161 条（`block=1`、`warn=160`：`E_PRD_CONTRACT_DEBT×109` + `E_AC_UNREACHABLE×51`）。
- 全部 block 项（原样贴出）：

```json
[
  {
    "code": "E_REVISION_NOT_MONOTONIC",
    "severity": "block",
    "path": "/revision",
    "message": "revision 必须是 40（已知最大版本 39）"
  }
]
```

- 说明：未按过门要求改动 `prd/PRD-0001.md` 或 `ledger/`。该阻断系 rev40/rev41 作为中间失败稿未注册、正文版本号直接跳至 42 所致。

### 2.4 `codist.review_debt check`

- 命令：`py -X utf8 -m codist.review_debt check`
- 退出码：**`2`**
- 原始输出：`dispatch/M9/REVREC/run/04-review-debt-check.out`
- 输出 SHA-256：`a49a11cce06c98104b0eec173b10705f1ac2cd633751e65563b379a05d5adea9`
- 内容（原样贴出）：

```text
E_REVIEW_DEBT_COVERAGE /items: 已注册图纸 DRW-0025 不在债务清单里：要么登记债务，要么写明已评审
补审绑定：verified 2 条、superseded 12 条、unconsumed 0 条
```

- 说明：`reviews/PRD-0001.rev39.review.json` 已被 `review_debt` 的补审校验正常消费为 `verified`（`unconsumed 0 条`）。唯一阻断为 `drawings/DRW-0025.md` 尚未登记在 `reviews/REVIEW-DEBT.json` 中；按本任务硬约束只写 2 个评审记录文件到 `reviews/`，未修改 `reviews/REVIEW-DEBT.json` 或 `drawings/`。

### 2.5 附加只读复核（不修改任何文件）

- `codist.review_record_gate.gate('.', kind='prd', artifact_id='PRD-0001', revision=42, ...)` 返回 **`[]`**（0 findings，证明 `reviews/PRD-0001.rev42.review.json` 可直接满足 PRD 注册门的 `@2` 校验）。
- `py -X utf8 -m codist.review check --type prd` 退出 **`0`**（`review check: type=prd root=. records=ok`）。

## 3. 禁区核对

- `reviews/` 目录内仅新增 2 个文件：`reviews/PRD-0001.rev42.review.json`、`reviews/PRD-0001.rev39.review.json`。
- 未改动 `prd/`、`src/`、`ledger/`、`reqdiscuss/`、`docs/`、`arch/`、`drawings/`、`reviews/REVIEW-DEBT.json` 及任何已有占位/记录。
- 未改动任何评审结论或 finding 严重度；未把 fail 写成 pass。
- 未执行 Git 写操作；未跑全量测试套件。
