# B32 F-06 最小修复：baseline 标记双向强制

你是本仓施工 worker。按 `dispatch/M10/toolfix-b32/design.md` §8 完成 astra r3 唯一 P1（F-06）的最小修复。允许写：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据与说明只写 `dispatch/M10/toolfix-b32/`

禁止修改 `src/codist/supervisor_bundle_state.py`、`tests/test_supervisor_bundle_state.py`、T02 冻结五文件、`worker.py`、`supervisor_wake.py`、`prd/ arch/ drawings/ ledger/ reviews/ .codist/`。不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审，不创建 `report.md`。

## 必读

- `dispatch/M10/investigation-b32-f06.md`
- `dispatch/M10/toolfix-b32/astra-r3.md`
- `dispatch/M10/toolfix-b32/design.md` §8
- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`

## 必须实现

1. `authorize_cumulative_bundle`：
   - 在恢复 baseline 前校验 `bundle_sha256` 为 64 位小写 hex；非法值报 `E_FIELD_OUT_OF_RANGE`、路径 `/bundle_sha256`。
   - 对已验签 persisted baseline 强制要求 `producer.cumulative_bundle_sha256` 非 `None` 且等于 `bundle_sha256`；缺失或不符报 `E_REVIEW_RECORD_STALE`、路径 `/host-state`、消息沿用 `cumulative digest does not match baseline marker`。
   - 拒绝必须发生在扫描工作树与创建 `ca-*` 之前；不得事后补写 baseline。
2. `BundleProducer._snapshot`：
   - 在已确认 `ca-*` 身份后，删除 `self.cumulative_bundle_sha256 is not None and` 豁免，直接要求授权摘要等于 producer 标记；无标记或异值均拒绝。
3. 保持正式 `stage_cumulative_bundle → wrap_execute → _wrapped` 时序、记录 schema、Windows 锁、快照门禁、round 1 限制与普通派工行为不变。
4. `src/codist/supervisor_bundle.py` 必须保持 **≤400 行**，目标净增 0 行。不得改 state 文件或新增模块。

## 测试要求

先补回归测试并保留修复前红输出，再改生产代码：

- 未标记 baseline 直接签发：在创建 `ca-*` 前拒绝；断言文件不存在。
- `bundle_sha256=None`、`"invalid"`：在创建 `ca-*` 前按 `/bundle_sha256` 拒绝。
- 已标记 baseline 直接签发正例、同参幂等、异体冲突保持。
- 未标记内存 producer 即使面对合法 `ca-*` 也必须拒绝，不能采纳。
- 删除 `ca-*` 后制造真实 delta：热 producer 与 recover producer 均因 baseline 标记拒绝；无 admission/round claim、评审 0 次、原累计 bundle/diff 字节不变。
- 普通无授权派工：零改动仍报原 `/changed`；真实 delta 仍能正常发布并调用评审 1 次。
- 正式 `cs-* → wrap_execute → ca` 端到端、Windows 独立进程锁探针、冷重放评审累计 1 次、round 2/3、跨身份、请求首绑、未知结果禁重跑、门禁/快照漂移既有断言不得削弱。
- 修正测试辅助默认值时，必须区分普通未标记派工与累计带标记派工，不得把同一 baseline 先当普通派工再原地升级为累计派工。

## 命令与原始证据

使用本机 `E:\python\python.exe -X utf8`，设置 `PYTHONPATH=src`。保留原始输出，不得用重跑掩盖确定性失败：

```bat
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/45-r3-red.out 2>&1
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/46-r3-unittest-bundle.out 2>&1
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b32/run/47-r3-unittest-bundle-state.out 2>&1
E:\python\python.exe -X utf8 -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines())); print(len(Path('src/codist/supervisor_bundle_state.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b32/run/48-r3-line-count.out 2>&1
E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md > dispatch/M10/toolfix-b32/run/49-r3-arch-check.out 2>&1
```

施工前后各运行一次 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')`，输出分别保存为 `dispatch/M10/toolfix-b32/run/50-r3-t02-before.out` 与 `51-r3-t02-after.out`。

## 交付

写 `dispatch/M10/toolfix-b32/implementation-r3.md`：首行 `STATUS: done/blocked`，列 F-06 两处守卫的 file:line、红→绿证据、所有命令退出码、源码行数、T02 五文件/bundle/diff 未变证明、未触碰文件与未写 Git。

**不要创建 `report.md`，不要自评审。**
