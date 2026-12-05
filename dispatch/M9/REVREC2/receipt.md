# M9-REVREC2 收据（receipt）

本收据逐条记录对重编号后的当前 `prd/PRD-0001.md`（rev40）重跑只读独立评审（第 5 轮 `r5`）、将 `@2` 评审记录按当前文件字节重绑落盘至 `reviews/PRD-0001.rev40.review.json`、清理旧 `reviews/PRD-0001.rev42.review.json` 后的全部文件核对、真实命令、退出码、原始输出路径与 SHA-256。完整门禁流水由命令追加至 `dispatch/M9/REVREC2/gates.log`（只追加、不改写旧行）。

## 1. 第 5 轮只读评审落盘核对

- **执行命令**：
  ```powershell
  cd F:\codist; $env:PYTHONIOENCODING="utf-8"
  Get-Content dispatch/M9/REVIEW-PRD39/task-rev42.md -Raw -Encoding UTF8 |
    codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist `
      -o dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md -
  ```
- **退出码**：**`0`**（Codex session `01a20f42-48c9-70b2-9ef7-724c64ea14cd`，sandbox `read-only`）
- **评审报告文件**：`dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md`
  - 字节数：`1051`
  - SHA-256：`57fa2376c20166dac2c137dfaee27392fa9a07ecd1b24298f31e4b368da61f7f`
  - 落盘时间：`2026-11-25T04:34:23+08:00`
- **逐字结论**：`VERDICT: pass P0=0 P1=0 P2=0`（`verdict: "pass"`，`previous_findings`: `r3-P1` `fixed`，`findings: []`）
- **编号差异说明**：输入任务书 `dispatch/M9/REVIEW-PRD39/task-rev42.md` 标题写为 `PRD-0001 rev42`，评审者只读核对的系当前仓内 `prd/PRD-0001.md`（rev40）；评审者在 `notes` 中确认从当前 rev40 还原签前 rev42 的内容一致，相对 rev39 基线仅允许项变化，46 个用例 `cN` 与 `cases.id` 一一对应。

## 2. `@2` 评审记录与清理核对

| 操作 / 文件 | 状态 | 关键字段与哈希 |
|---|---|---|
| `reviews/PRD-0001.rev40.review.json` | 新增（由原 `rev42` 记录按当前字节重算并追加 `r5` 生成） | `schema`: `codist/review@2`；`conclusion`: `pass`；`findings`: `[]`；`exits`: 5 轮（`r1`–`r5`）；`at`: `2026-11-25T04:34:23+08:00`；`brief`: 497 字（≤ 600）；文件字节 `12759` / canonical 字节 `8640`；文件 SHA-256 `045ab72a9216815f9c2f36dcb8bd4c9cb662f5d7851828e891be8350ac477526` |
| `reviews/PRD-0001.rev42.review.json` | 已删除 | `exists: False`（按任务要求清理旧编号记录） |
| `reviews/PRD-0001.rev39.review.json` | 保留未动 | 未修改 |

`reviews/PRD-0001.rev40.review.json` 中重算的绑定字段：

- `input.artifact.rev`: `40`
- `input.artifact.label`: `PRD-0001 rev40（M9 督导运行时十条需求；prd_hash=54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd）`
- `input.artifact.bytes_len`: `298980`
- `input.artifact.sha256`: `730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8`
- `input.materials["prd/PRD-0001.md"]`: `730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8`
- `input.materials["dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md"]`: `57fa2376c20166dac2c137dfaee27392fa9a07ecd1b24298f31e4b368da61f7f`
- `exits[4]`: `round="r5"`, `artifact="PRD-0001 rev40"`, `file="dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md"`, `verdict="pass"`, `counts={"P0": 0, "P1": 0, "P2": 0}`

## 3. 验收命令与真实输出

环境：`cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"`

### 3.1 `codist.review check reviews/PRD-0001.rev40.review.json`

- 命令：`py -X utf8 -m codist.review check reviews/PRD-0001.rev40.review.json`
- 退出码：**`0`**
- 原始输出：`dispatch/M9/REVREC2/run/01-review-check-rev40.out`
- 输出 SHA-256：`7529546facf677bd978afbc7670a256c648b9583a977bfc4725f1a13f4725ce3`
- 内容：

```text
review check: type=prd root=. records=ok
```

### 3.2 `sha256` 一致性核对

- 命令：`py -X utf8 -c "import hashlib,json;d=json.load(open('reviews/PRD-0001.rev40.review.json',encoding='utf-8'));print(d['input']['artifact']['sha256']);print(hashlib.sha256(open('prd/PRD-0001.md','rb').read()).hexdigest())"`
- 退出码：**`0`**
- 原始输出：`dispatch/M9/REVREC2/run/02-sha256-compare.out`
- 输出 SHA-256：`da99ec70d74706c644e97a4de91c04fb5e3b142240bca2ede5b885bbbcb9c4e0`
- 内容（两行完全相同）：

```text
730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8
730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8
```

### 3.3 `codist.prd check prd/PRD-0001.md`

- 命令：`py -X utf8 -m codist.prd check prd/PRD-0001.md`
- 退出码：**`2`**
- 原始输出：`dispatch/M9/REVREC2/run/03-prd-check.out`
- 输出 SHA-256：`b7cf69ac0637e0dc0c8b71606f5ee0a455db4e37453453ff46747e40bf5d6c0c`
- 统计：共 `161` 条（`block=110`、`warn=51`）：
  - `E_PRD_BASELINE_PIN`（`block`）：**`1` 条**（`/prd`）
  - `E_AC_UNVERIFIABLE`（`block`）：**`109` 条**（全部为既有 M1–M7 历史契约债；因 `E_PRD_BASELINE_PIN` 拒绝复用 rev42 基线继续降级，109 条未降级为 `warn`；M9 新增 `AC-198…207` 零阻断）
  - `E_AC_UNREACHABLE`（`warn`）：**`51` 条**
  - 其他 block（含 `E_REVISION_NOT_MONOTONIC` 等）：**`0` 条**
- `E_PRD_BASELINE_PIN` 原文：

```json
{
  "code": "E_PRD_BASELINE_PIN",
  "severity": "block",
  "path": "/prd",
  "message": "被检查的 PRD 不是基线冻结的版本（基线 PRD-0001 rev42 c9e6b72dfb38…，当前 PRD-0001 rev40 54fae0aff72f…）；PRD 升版后必须重新冻结 docs/prd-contract-baseline.json，不能复用旧 pin 继续降级"
}
```

### 3.4 附加只读复核（不修改任何文件）

- `review_schema.validate_report(raw)` 返回 `findings=[]`，`canonical_bytes=8640`。
- `review_record_gate.gate('.', kind='prd', artifact_id='PRD-0001', revision=40, digest='730dea6e12dc0005b92db572d1dc30827873230f8d0192efab229c2f5daa82b8', path='prd/PRD-0001.md', scope=...)` 返回 **`[]`**（0 findings，证明 `reviews/PRD-0001.rev40.review.json` 可直接满足 PRD rev40 注册门的 `@2` 校验）。

## 4. 禁区核对

- 未改动 `prd/`（0 字节变动）、`src/`、`ledger/`、`docs/`、`reqdiscuss/`、`arch/`、`drawings/`、`reviews/PRD-0001.rev39.review.json`、`reviews/REVIEW-DEBT.json`。
- 未改写评审结论，未绕过重跑评审伪造哈希，未执行任何 Git 写操作。
- 实际文件变更仅限：
  - 新增 `dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md`
  - 新增 `reviews/PRD-0001.rev40.review.json`
  - 删除 `reviews/PRD-0001.rev42.review.json`
  - 产物 `dispatch/M9/REVREC2/{receipt.md, report.md, gates.log, run/*}`
