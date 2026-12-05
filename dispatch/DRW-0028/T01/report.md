STATUS: done

# DRW-0028/T01 收尾轮·第 2 次施工报告（Dispatch `D-71858d1ee4ef416bb24fac6c0fc6749a` / Run `718c721160fd45fb98db4971209f6b04`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断；未写 `terminal.json`）。
- **本轮评审结论**：
  - 评审记录：`reviews/D-71858d1ee4ef416bb24fac6c0fc6749a.json`（SHA-256 `4d8b57ebc021d20e8aba1a9fe2b68c42a8742e7f7c1f62f4009332195ba30a88`）
  - `mode`：`baseline`（`round=1`，`at=2026-11-28T00:41:27+08:00`）
  - 计数：**`P0=0, P1=0, P2=2, P3=3`**（开放 P2 共 `2` 条，交督导落账）
  - 结论：**`pass-with-notes`**（三透镜 `arch=accepted / biz=accepted / break=accepted`，`trace_coverage=verified`）
  - 机器校验：`codist.review check reviews/D-71858d1ee4ef416bb24fac6c0fc6749a.json --blast --json` 退出码 **`0`**（`records="ok"`）
- **写集外文件检查**：本轮受审 diff 仅含本任务三个文件（`src/codist/supervisor.py`、`src/codist/supervisor_preview.py`、`tests/test_supervisor_preview.py`），**无指向写集外文件的 finding**（`F-01` 证据段提及既有 `worker_prompt.py:182` 的 `_rotate_file` 顺序，但其 finding 路径与行号均落在本任务模块 `src/codist/supervisor_preview.py:369`）。
- **代码侧与约束遵守**：
  - 本轮未修改任何生产代码或测试代码；未碰 `review_lenses.py`、`review_debt.py`、`review.py`、`review_schema.py`、`submit.py`、`supervisor_wake.py`、`worker_prompt.py`、图纸、账本、注册表及任何禁写集；未执行任何 Git 写操作。
  - 两个模块实测行数均严守 `<= 400` 上限：
    - `src/codist/supervisor_preview.py`：**`392`** 行（上限 `400`）
    - `src/codist/supervisor.py`：**`395`** 行（上限 `400`）

---

## 2. 五条注册门与实测证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_preview.Preview.test_guidance_appended_without_hash_change | 1 | run/01-C-01.out | a2d5c5d2e05271ca03ac8721ebb5f0da73e1b56c65a7c6d62dceaa534ee85a11 |

### 2.2 全部五条注册门汇总（`run/workers/718c721160fd45fb98db4971209f6b04/gate-results.json`）

| 门禁 | 意图 | 退出码 | run 目录证据文件名 | SHA-256 | 说明 |
|---|---|---|---|---|---|
| C-01（历史红证） | red | `1` | `01-C-01.out` | `a2d5c5d2e05271ca03ac8721ebb5f0da73e1b56c65a7c6d62dceaa534ee85a11` | 原样保留 `dispatch/DRW-0028/T01/run/01-C-01.out`（mtime 早于实现）并按字节复制到本轮 run 目录 |
| C-02 | green | `0` | `02-C-02.out` | `18981cbd1b358925c77593173d8fbd8a936e0f714adfb3e35443600dcf00618d` | `AC-201/c1` 实测通过（已镜像至 `dispatch/DRW-0028/T01/run/02-C-02.out`） |
| C-03 | green | `0` | `03-C-03.out` | `fd594333daa881e805ec0b917bd058cc247fce1cce695f73c2883b2971877b82` | `AC-201/c2` 实测通过（已镜像至 `dispatch/DRW-0028/T01/run/03-C-03.out`） |
| C-04 | green | `0` | `04-C-04.out` | `b50b3b9d7f797510826ba96ae3b9c83072f48f90b0fe3211228e2430f927aff2` | `W-01` 负例实测通过（已镜像至 `dispatch/DRW-0028/T01/run/04-C-04.out`） |
| C-05 | green | `0` | `05-C-05.out` | `b964fb7dc618d46400eb81d283e3ca8ad6f4e9987bec2a4256e3b720e6244a89` | `W-02` 负例实测通过（已镜像至 `dispatch/DRW-0028/T01/run/05-C-05.out`） |

### 2.3 辅助检查与定向回归

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings=[]`（`run/workers/718c721160fd45fb98db4971209f6b04/06-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）
- `codist.next preflight --prompt-file dispatch/DRW-0028/T01/prompt.md --json`：退出码 **`0`**，`ok=true`, `blocks=[]`, `warns=[]`（`run/workers/718c721160fd45fb98db4971209f6b04/07-preflight.out`，SHA-256 `e05dc053ac3194ae3c3ec70bcc300bd06e4d6eef18b9a8ad95b5f5097b754684`）
- `tests.test_supervisor_preview`：退出码 **`0`**，42/42 通过（`run/workers/718c721160fd45fb98db4971209f6b04/08-preview-full.out`，SHA-256 `545c333702d27d651e8e7fe7e5e55e09849caa9bfe7a532c0868eb745ae5b3ed`）
- `tests.test_capability_claim_binding` + `tests.test_code_capability_trace`：退出码 **`0`**（`run/workers/718c721160fd45fb98db4971209f6b04/09-capability-consumers.out`，SHA-256 `461715bd324af9a08305350ab666a021fa7f38c28f74ff21cb394941fe19cc2e`）

### 2.4 模块实测行数

| 模块 | 实测行数 | 上限 | 状态 |
|---|---|---|---|
| `src/codist/supervisor_preview.py` | `392` | `<= 400` | 合规（余量 8 行） |
| `src/codist/supervisor.py` | `395` | `<= 400` | 合规（余量 5 行） |

---

## 3. 受审束与本轮评审记录

- **受审束与 Diff（仅含本任务三个文件）**：
  - `dispatch/DRW-0028/T01/task.diff`：`290,838` 字节，SHA-256 `36c3654d640d74d24f0ca2a03dc3d2e09440ef3f277bf4f66182c0451c4f8085`（`changed=["src/codist/supervisor.py","src/codist/supervisor_preview.py","tests/test_supervisor_preview.py"]`，`undeclared=[]`）
  - `dispatch/DRW-0028/T01/code-bundle.json`：`3,786` 字节，SHA-256 `95d8238a46146d61ab8cd12df39afda10ed39ea2cd78b98fb8bd9867afabdffe`（`code_bundle.verify_bundle` 通过）
- **本轮评审记录**：
  - 路径：`reviews/D-71858d1ee4ef416bb24fac6c0fc6749a.json`（SHA-256 `4d8b57ebc021d20e8aba1a9fe2b68c42a8742e7f7c1f62f4009332195ba30a88`）
  - 运行日志：`run/workers/718c721160fd45fb98db4971209f6b04/10-review-run-1.out`
  - 校验日志：`run/workers/718c721160fd45fb98db4971209f6b04/11-review-check.out`（`codist.review check --blast --json` 退出码 `0`，`records="ok"`）
  - 命令参数：`--root . --type code --task DRW-0028/T01 --report reviews/D-71858d1ee4ef416bb24fac6c0fc6749a.json --dispatch-id D-71858d1ee4ef416bb24fac6c0fc6749a --self-review-round 1 --at 2026-11-28T00:41:27+08:00 --json`
  - **`mode`**：`baseline`（`round=1`，`at=2026-11-28T00:41:27+08:00`）
  - **计数**：**`P0=0, P1=0, P2=2, P3=3`**
  - **结论**：**`pass-with-notes`**

---

## 4. 开放 P2 逐条清单（交督导落账）与 P3 记录

### 4.1 开放 P2（2 条，交督导落账）

| 编号 | 级别 | 文件与行 | 一句话现象 |
|---|---|---|---|
| `F-01` | `P2`（`BIZ_AC_MISMATCH`） | `src/codist/supervisor_preview.py:369` | 指导文件已经原子替换成功后，若后续图纸复核失败仍只返回普通错误，调用方拿不到收据、无法区分“未写入”与“已写入但复核失败”，而下一轮会读到新指导。 |
| `F-02` | `P2`（`R21` / `ARCH_LAYER_VIOLATION`） | `src/codist/supervisor_preview.py:262` | 图纸正文与归档读取（`:262` 及 `:343`）绕过受限读取边界直接调用 `Path.read_bytes()`，未校验已打开描述符为普通文件亦无读取字节上限，预览与常规首派可能在哈希校验前阻塞或读入过大文件。 |

### 4.2 信息性 P3（3 条）

| 编号 | 级别 | 文件与行 | 一句话现象 |
|---|---|---|---|
| `F-03` | `P3`（`BIZ_AC_MISMATCH`） | `tests/test_supervisor_preview.py:3788` | 真实 FIFO 注册表用例声称验证硬超时，但在测试进程内同步调用 CLI，若非阻塞读取回归测试会挂起而非按时失败。 |
| `F-04` | `P3`（`BIZ_WIRING_MISSING`） | `tests/test_supervisor_preview.py:2037` | B08 的锁 `fstat` 故障注入替换了全局 `os.fstat`，在打开 `.guidance.lock` 之前的注册表读取阶段即触发，未定向证明锁错误分类。 |
| `F-05` | `P3`（`R3` / `ARCH_DUPLICATE_TRUTH`） | `src/codist/supervisor_preview.py:193` | 预检模块复制了 `drawing_registry.py:71` 对注册表 `schema`、`entries` 和条目字段的纯数据校验规则。 |

### 4.3 写集外文件说明

- 本轮评审 5 条 finding（`F-01`–`F-05`）的主路径全部位于本任务写集内（`src/codist/supervisor_preview.py` 与 `tests/test_supervisor_preview.py`），**无指向写集外文件的 finding**。
