STATUS: done

# M9-REVREC2 报告：对当前 `prd/PRD-0001.md`（rev40）重跑只读评审并落 `@2` 记录

## 1. 结论先行

已完成对当前 `prd/PRD-0001.md`（rev40，bytes=`298980`，SHA-256 `730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8`）的第 5 轮 `codex exec`（`gpt-6.2-astra` / `high` / `read-only`）独立只读复审，结论为 **`pass`（P0=0, P1=0, P2=0）**；已按当前字节重算并落盘 `reviews/PRD-0001.rev40.review.json`，删除旧 `reviews/PRD-0001.rev42.review.json`，保留 `reviews/PRD-0001.rev39.review.json` 未动。

| 验收项 | 退出码 | 结果摘要 | 证据 |
|---|---:|---|---|
| r5 只读评审（`codex exec -m gpt-6.2-astra -s read-only`） | **0** | `VERDICT: pass P0=0 P1=0 P2=0`（`r3-P1` `fixed`，`findings: []`） | `dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md` |
| `codist.review check reviews/PRD-0001.rev40.review.json` | **0** | `review check: type=prd root=. records=ok`（且 `review_record_gate` 返回 `[]`） | `dispatch/M9/REVREC2/run/01-review-check-rev40.out` |
| `sha256` 字节绑定核对 | **0** | 两行均为 `730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8`（完全一致） | `dispatch/M9/REVREC2/run/02-sha256-compare.out` |
| `codist.prd check prd/PRD-0001.md` | **2** | 共 161 条：仅 1 条 `E_PRD_BASELINE_PIN`（基线仍钉在 rev42）+ 109 条既有历史契约债 `E_AC_UNVERIFIABLE`（因 pin 不匹配未降级为 warn）+ 51 条 `E_AC_UNREACHABLE` warn；**无其他 block**（`E_REVISION_NOT_MONOTONIC` 已消除，M9 新增 `AC-198…207` 零阻断） | `dispatch/M9/REVREC2/run/03-prd-check.out` |

## 2. r5 评审与编号差异说明

- 评审输出：`dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md`（SHA-256 `57fa2376c20166dac2c137dfaee27392fa9a07ecd1b24298f31e4b368da61f7f`，时间 `2026-11-25T04:34:23+08:00`）。
- 输入任务书沿用 `dispatch/M9/REVIEW-PRD39/task-rev42.md`（标题为 `rev42`），评审对象为当前工作区 `prd/PRD-0001.md`（已重编号为 `rev40`）。评审者逐字核对确认：`r3-P1` 已由 `REQ-179` 的 `dispatch_id` 去重键与 `AC-205 c5` 闭环，相对 `prd/PRD-0001.rev39.json` 仅允许项变更，与 `REQ-08/39/139` 无新冲突，`AC-198…207` 共 46 个 `cN` 与 `cases.id` 一一对应，输出 `VERDICT: pass P0=0 P1=0 P2=0`。

## 3. `@2` 记录与旧记录清理

1. **`reviews/PRD-0001.rev40.review.json`**（SHA-256 `045ab72a9216815f9c2f36dcb8bd4c9cb662f5d7851828e891be8350ac477526`）：
   - `input.artifact`：`rev=40`，`bytes_len=298980`，`sha256=730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8`，`label` 更新为 rev40 及 `prd_hash=54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`。
   - `input.materials`：`prd/PRD-0001.md` 更新为当前 SHA-256，并新增 `dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md` 的 SHA-256。
   - `exits[]`：在 r1–r4 后追加 `r5`（`file=dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md`，`verdict=pass`，`counts={P0:0, P1:0, P2:0}`）。
   - `conclusion`: `pass`，`at`: `2026-11-25T04:34:23+08:00`，`brief`: 497 字（≤ 600）。
2. **`reviews/PRD-0001.rev42.review.json`**：已删除。
3. **`reviews/PRD-0001.rev39.review.json`**：原样保留未动。

## 4. `prd check` 说明与下一步

- `prd check` 退出码 `2` 的全部 block 仅由两类构成：
  1. `E_PRD_BASELINE_PIN`（1 条，`/prd`）：`docs/prd-contract-baseline.json` 当前冻结的是 `PRD-0001 rev42 (c9e6b72dfb38…)`，而待检 PRD 为 `PRD-0001 rev40 (54fae0aff72f…)`。
  2. `E_AC_UNVERIFIABLE`（109 条）：即既有 109 条 M1–M7 历史契约债；按 `codist.prd` 规则，pin 不匹配时拒绝复用旧基线降级，因此这 109 条维持 `block` 而未降级为 `warn`。
- 下一步由督导重冻 `docs/prd-contract-baseline.json` 到 `PRD-0001 rev40` 后，`E_PRD_BASELINE_PIN` 消除且 109 条既有契约债将恢复降级为 `warn`，`prd check` 即可零阻断。

## 5. 禁区核对

- 未触碰 `prd/`、`src/`、`ledger/`、`docs/`、`reqdiscuss/`、`arch/`、`drawings/`，未修改评审结论，未执行 Git 写操作。
- 详细哈希与门禁命令流水见 `dispatch/M9/REVREC2/receipt.md` 与 `dispatch/M9/REVREC2/gates.log`。
