# 独立评审：DRW-0049 / T03（AC-210 的七条正式用例）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不改文件，不写账本。

## 受审对象

- 图纸 `drawings/DRW-0049.md`（**rev17**）的 **T03** 块（八个 step、`EP-02`、`W-*` 的 e2e/negative 引用）。
- 回执 `dispatch/DRW-0049/T03/report.md`（本轮）。
- 需求原文 `prd/PRD-0001.md` 的 **AC-210**（七条 case，命令与 case 名逐字；`criterion` 文本是语义判据）。
- 被测实现：`src/codist/arch.py`（headroom/check）、`arch_headroom.py`、`arch_ratchet.py`、`arch_review.py`、`ledger_store.py`（`_approve_ratchet`/`_approve_provisional`）、`ledger_core.py`（`ratchet_approval_error`/`pick_allocation` 相关）。

## 逐条判（重点：用例是不是真的打了生产路径）

对 c1–c7 每条：**读测试代码**，回答三问——
1. 它断言的是 PRD `criterion` 说的那件事，还是只断言"某个函数返回了"？
2. 有没有把判定本身 mock 掉（只 patch 时钟/根目录/外部返回值才算合法）？
3. 正面与反面**两侧**都有吗（例如 c3 恰好 100% 可用 / 多一行拒；c7 每种非法值都拒 + 合法值可用）？

特别核对：
- **c2 的口径**：默认额度 = 单文件硬限的 +50%（400 → 加 200），且按**生效 `arch.line_limit`** 算、不按文件当前行数；超 50% 无单次授权即拒。
- **c5**：`headroom` 的行数必须与真实 `splitlines()` 一致（不是自己算一遍再比）；新模块只能挂既有层，**借临时映射新增层或换层必须拒**；`remaining`/`default_remaining` 的语义是否与 rev16/rev17 的声明一致。
- **c4**：到期与撤销两条路都要变红，且**不能用真实睡眠**（固定时钟）。
- **c6**：运行时改配置后打印新行限，历史基线仍按固定 400 口径、不重算。

## 还要判

- **隔离**：七个用例是否各自建临时根/临时账本/临时基线，不读实仓 `ledger/`、`arch/`、`.codist/`，不依赖执行顺序、不联网。
- **未放宽**：AC-210 的七个方法名与 PRD 逐字一致（不许加、删、改名）；断言强度没被"改成 in / >= / 只查不抛异常"稀释。
- **写集**：本轮除 `tests/test_m10_ratchet.py` 与 `dispatch/DRW-0049/T03/**` 外有没有被动过（`git status` 里其他改动属于 T01/T02/T04 的既有交付，不要算给 T03）。

## 已披露、不要重复报

- `tests/test_arch_register.py::test_unreadable_ledger_blocks_unregistered_arch` 的 `E_SAMPLE` 夹具失败是既有缺陷（`BLOCK_CODE_TABLE@1` 收紧后旧夹具未跟改），已记 backlog K1；
- 分配事件无"可信预测量收据"，回放用 `min(from, 实测)`/`min(limit, 生效行限)`；11 条历史分配无 `limit` 走回退；
- `arch_review.LINE_LIMIT=400` 是历史门禁常量，不随配置变化（c6 要求的就是这一点）。

## 输出

P0–P3 分组（没有写"无"），每条：对象（文件:行）+ 规则（AC-210 原文/图纸声明）+ 可执行修法。最后一句必须是 **受理** 或 **暂不受理（列阻塞项）**。
