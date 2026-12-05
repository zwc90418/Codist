
## 39. 字节刷新轮：CRLF→LF 只能靠一次真评审重绑（2026-11-25T06:30+08:00）

**触发**：提交前 `git add` 报 `prd/PRD-0001.md` 的 "CRLF will be replaced by LF"。查下去发现该文件有 **99 处 CRLF**
（HEAD 的 blob 是 0 处）——rev40 正文是 worker 用 CRLF 写的，而 `.gitattributes` 是 `* text=auto eol=lf`。
后果：仓库里存的是 LF，干净签出后字节与"评审记录绑定的字节"不一致。`prd_hash` 不受影响（它是机器块 canonical 口径），
但 `reviews/PRD-0001.rev40.review.json` 的 `input.artifact.sha256` / `input.materials` 绑的是**文件字节**。

**处置（不投机）**：把 md 规范为纯 LF（sha256 `730dea6e…` → `a3c07cd6…`），然后**重跑评审**而不是改记录：

| 轮 | 目的 | 结论 |
|---|---|---|
| r6 | 证明"只是行尾、内容没变" | **fail P0=0 P1=2 P2=0** —— 但**证据很有价值**：把当前字节的 99 处 LF 还原成 CRLF 即**精确命中** r5 绑定的 `730dea6e…`（298981 + 99 = 298980 字节），即内容等价成立。两条 P1 都在文档口径上：①版本记录把 rev39→rev40 的"**修订**"写成"新增"（相对 rev39，REQ/AC 的 id 集合没变、case 30→46）；②`confirmation` 的 `at`/`digest`/`authorization` 差异没在记录里交代 |
| r7 | 按 P1 改措辞后复核 | **pass 0/0/0**：自证 id 集合未变、case 30→46；改动只落在第 3 行且 `prd_hash` 未变；P1-②用账本事实交代（rev39 注册 seq=418 `…#PRD39` ↔ rev40 注册 seq=422 `…#PRD42`，同一条 `operator@2026-11-25:supervisor-handover` 授权下的两个决定号） |

记录按现有 schema 重绑：`input.artifact.sha256=0fbd0235…`、`bytes_len=299250`，`materials` 11 条（含 r6/r7 原件），
`exits` 补 r6/r7 两轮，`brief` 改成七轮口径。**记录内容全部来自真实评审产出，没有手写结论**。

**踩到的两个坑**：

1. **`brief` 上限 600 字**：追加说明后 634 字被 `E_FIELD_OUT_OF_RANGE` 拒；"不许截断 brief"意味着必须重写成
   ≤600 字的完整表述，不能砍尾巴了事。
2. **`input.artifact` 对 PRD 的口径本来就是错位的**（本轮发现，不属本轮改动）：`review_checks._check_manifest_binding`
   拿记录里的 `sha256` 去比 `review_store.read_registered('prd',…)`，而后者返回的是**注册快照 JSON**
   （`prd/PRD-0001.rev40.json`，sha256 `bdd62f3c…`），记录绑的却是 **md 文件字节**。于是 58 条现存记录全部落在
   `tests/fixtures/slice-digest/history-golden.json` 的 `bind_inputs_rejected` 里（`bind_inputs_ok` 为空）。
   **这是存量口径问题，不是新引入的**；已记入 M9 收口批的待办（要么修检查器口径，要么统一记录口径），本轮不动它。

**教训**：文件字节一旦被评审记录绑定，**改行尾等于改字节**。以后写 PRD 正文先定行尾（纯 LF），
别让 worker 的 CRLF 一路带进提交；`git add` 的 CRLF 警告是这道门的最后一道提示。
