# DRW-0049 / T02 第二轮：解环用 domain 下沉，不扩 io 的依赖

你的 `propose(repair)` 我接受，判断是对的：`_approve_ratchet` 在 io，`arch_headroom` 在 service，而 `arch_headroom → grant → ledger_store` 已有边，反转就成环，延迟导入也不消环。**裁定如下，照做。**

## 裁定：把纯解析下沉到 `arch_review`（domain）

1. 在 `src/codist/arch_review.py`（domain，321 行，≤400）新增**纯函数**：

   ```python
   def resolve_line_limit(section, *, non_exempt_max=0) -> int
   ```

   - 不做任何 I/O、不读事件、不读文件；输入是已解析的 `arch` 段与下界，输出生效行限或抛带 `fix` 的错误；
   - 语义与现 `arch_headroom.validate_arch_section` 完全一致（缺省 400、非整数/负数/布尔拒、低于下界拒）。

2. `arch_headroom.validate_arch_section` 改成**薄委派**（保留公开签名，内部调 `arch_review.resolve_line_limit`），这样 service 侧行为不变、判据只有一份。

3. `ledger_store._approve_ratchet`：先用 `agents_config` 读配置（两者都是 io，合法），把 `arch` 段与 `non_exempt_max` 交给 `arch_review.resolve_line_limit`，再要求 `payload.limit == 生效值`；不等就拒、不落事件、给出两个数。**不许**在 `ledger_store` 里自己写解析逻辑或复制校验分支。

4. `arch.py` 的 CLI 路径也走同一个 `arch_review.resolve_line_limit`，去掉重复实现。

## rev6 已把三处写集给你

`src/codist/arch_review.py`、`tests/test_arch_cli_json.py`、`tests/test_m10_ratchet_engine.py`（见图纸 rev6 变更说明）。

- `tests/test_arch_cli_json.py` 的双键断言：**补上** `arch.line_limit`，断言不弱化（仍是精确相等）。
- `tests/test_m10_ratchet_engine.py` 的伪造分配夹具：新门生效后 `limit=100000` 这类记录不能再经正式追加，**改成历史事件夹具直接灌事件**；断言本身不变（回放仍必须拒）。

## 上一轮遗留必须一起解决

- `tests.test_m10_ratchet_config` 里那条 `test_appending_with_limit_different_from_configuration_is_rejected` 之前是红的（因为门还没实现），这一轮必须绿。
- `tests.test_agents_config` 的两条失败：先在**改动前**的等价状态下确认是否既存问题（例如用 `git stash` 不可用时，直接读代码判断并说明），是既存就在回执里写明"既存、非本任务引入"，并给出判断依据；不许默默跳过。
- 我上一轮给的证据命令里 `tests.test_arch_check` 不存在，替换成 `tests.test_arch_cli_json`。

## 写集（rev6）

`src/codist/agents_config.py`、`src/codist/arch.py`、`src/codist/arch_review.py`、`src/codist/ledger_store.py`、`src/codist/ledger_core.py`、`tests/test_m10_ratchet_config.py`、`tests/test_arch_cli_json.py`、`tests/test_m10_ratchet_engine.py`、`dispatch/DRW-0049/T02/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/agents.json`、其他源码、Git 写操作。

行数：`agents_config ≤410`（现 408）、`arch ≤400`（191）、`arch_review ≤400`（321）、`ledger_store ≤534`（520）、`ledger_core ≤1052`（1046）。`arch_headroom` / `ledger_shapes` / `arch_ratchet` 不许动。

## 证据（全绿才算交）

```
py -X utf8 -m unittest tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_arch_cli_json
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

另外**必须**有一条读真实账本的断言：仓里现有 8 笔 `ratchet.allocated` 的 `limit` 都是 400 = 当前生效值，开关打开后仍有效（防"开关一开旧额度全失效"）。

回执覆盖 `dispatch/DRW-0049/T02/report-r2.md`。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
