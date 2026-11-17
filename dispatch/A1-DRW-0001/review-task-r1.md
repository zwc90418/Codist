# DRW-0001 rev29 自评审（r1，只读）

你是独立评审者，只读。**不要跑测试套件**（`py -m unittest discover` 会挂 9 分钟且会写临时副本），
也不要修改任何文件。只读下面列出的文件与命令输出，按四问给结论。

## 被评对象

- `drawings/DRW-0001.md`：`codist/drawing@7`、`revision=29`、`drawing_hash=82aad9cf4ef5854edf75cc027109de2bc8fbd1200e7668670126e64ae4e3b2e6`、
  文件 sha256=`9b35923f01c3dcab5a4ad34c505733477e75217bde2bcdf76fb0f785291d0cbe`、`194714` 字节。
- 上一版是 rev28（`@6`，`reviews/DRW-0001.rev28.review.json` 判 fail，P1×4 / P2×2）。
- 解冻授权：`operator.override` 账本 seq257（`operator@2026-11-17T19:20+08:00:A1-continue-DRW-0001#milestone-override`）。

## 评审四问（逐条给结论 + 证据）

1. **6 条 findings 是否真修**（不是改措辞绕门）：
   - F-01 T01/D-17 的 `req_refs` 摘掉 REQ-48；
   - F-02 X-04/D-05 按 REQ-113 改成「`new file mode` 只定新增，放行看属主派生」；
   - F-03 C-17 改成干净夹具零命中（`tests.test_scope_drift`），X-10 同粒度；
   - F-04 X-11 收紧到发起角色 + 新增 `ImpersonationTest` 负例；
   - F-05 三个模块 layer 按 ARCH rev19 改，层表补 `service` 与两条 io 读取边；
   - F-06 按代码写（`plan --check` 持锁退 4），ARCH 矛盾留给督导裁。
2. **`@7` 迁移是否只动该动的**：80 步的 `do`/`intent`/`expect`、交付物 `produces`/`infrastructure`、
   20 个测试/夹具登记、25 条 wiring `error_code`、6 条 red 探针、2 条 `touches` 删除。
   有没有顺手改判定口径、删交付物/断言/AC/步骤、改无关图纸或 `prd/`/`arch/`？
3. **证据能否复跑**：`dispatch/DRW-0001/dry-run.md` 的 `## rev29 干跑`（80 步、26 条不一致归因）、
   `dispatch/A1-DRW-0001/run/` 的 `01-check-list.out`、`03-unittest-all.out`、`04-full-copy.out`、
   `run/dryrun.json`、`run/dryrun/*.out`。命令与退出码是否与图纸里的 C-xx 对得上？
4. **有没有顺手改别的**：本 worker 声明只写过 `drawings/DRW-0001.md`、`dispatch/DRW-0001/dry-run.md`（只追加）、
   `dispatch/A1-DRW-0001/**`、`tests/test_ledger_split.py`、`tests/test_ledger_capability_denied.py`、
   `tests/test_contract_checklist.py`、`tests/test_contract_e2e.py`、`tests/test_drawing_arch_pin.py`、
   6 个 `tests/<module>/<symbol>/probe.py` 与同路径 `__init__.py`、派生物 `docs/PROGRESS.md`。
   请核对是否还有别的改动（`git status` 只读可看，但注意工作区里有并行的其它 A① worker）。

## 已知的两处「不能在本轮闭环」的事实（不要当 finding，除非你证明它写错了）

- 全量套件在 rev29 注册前有 30+ 条失败：`ownership._latest_blocks` 只认 registry 最新版 == 当前文件 revision，
  于是当前文件 rev29 时 DRW-0001 被整体丢掉（OWNERS/入口引用/影响面三类用例红）。报告已逐条归因，
  并把「注册后由督导复跑」的清单单列；**不要要求 worker 在注册前把套件凑绿**。
- `E_DSH_AUTH` / `E_DSH_UNREACHABLE` / `E_DSH_CREATE_REJECTED` / `E_DSH_PROMPT_REJECTED` 不在
  `code_registry.KNOWN_REJECT_CODES`，所以 `wiring.negative.error_code` 不能写它们；rev29 的 DSH 四跳负例
  改成参数守卫（`E_USAGE`），真码由 T07 的 expected 与 T03 C-27 证明。这是「要督导裁」的登记项。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```

每条 finding 写：**位置（文件:行 或 JSON 指针）、问题、为什么是问题、具体改法**。
不要泛泛而谈；只报你能用手上的文件/命令证明的事。

## 督导口径（2026-11-17 裁定）

**注册前全量套件因未注册而红是预期，不以此判 fail**；只看图纸内容、findings 是否真修、证据能否复跑（可跑单命令）。全量套件的门是「注册后跑」，由督导在 `drawing check --stage full` + `plan --write` 之后跑并留证。
