# ARCH rev21 验收收据

STATUS: blocked

`ARCH-0001` 已重钉 PRD-0001 rev34，并按 `codist/arch@4` 写入督导代签。保留 `G-ARCH-LAYER-SCAN` 条目以登记 C6 已接线的源码越层门和 R3/R15 的剩余验证边界。候选稿的 `E_ARCH_PRD_NOT_LATEST` 已消除。

## 实跑结果

在仓库根用 Python 3.13.12 和 `PYTHONPATH=src` 运行 `python -m codist.arch check arch/ARCH-0001.md`，退出 **2**。同一命令加 `--json` 复跑，退出 **2**，共 **107 条阻塞、6 条告警**。

| 级别 | 代码 | 数量 | 来源 |
|---|---|---:|---|
| 阻塞 | `E_ARCH_RATCHET_OVERDUE` | 46 | `arch/ratchet.json` 中期限为 rev20 的超限项仍存在 |
| 阻塞 | `E_ARCH_CLOCK_READ` | 12 | `arch/clock-allowlist.json` 中期限为 rev20 的系统时钟例外仍命中 |
| 阻塞 | `E_ARCH_LAYER_IMPORT_OVERDUE` | 49 | `arch/layers-allowlist.json` 的 49 条 `M3` 例外仍命中。`M3_BASELINE_REVISION = 20`，rev21 开始拒绝 |
| 告警 | `W_ARCH_RATCHET_APPROVED` | 5 | `arch/ratchet.json` 的既有审批 |
| 告警 | `W_ARCH_BUDGET_UNCALIBRATED` | 1 | 预算未校准 |

修改前的 rev20 CLI 实跑退出 2，唯一阻塞为 `E_ARCH_PRD_NOT_LATEST`。将改后机器块的 `revision` 仅在内存中设回 20，再调用同一个 `arch_register.check_block`，结果为 0 条阻塞和同一组 6 条告警。两版的告警逐条一致，包括代码、级别、路径和消息。达到退出 0 需要在另行授权的任务中收敛这些到期存量或重新审批例外。

## 逐对象核对

从 `git show HEAD:arch/ARCH-0001.md` 读取 rev20 原始字节，并用 `arch_schema.parse` 分别解析两版机器块。先逐键比较解析后的对象，再用 `json.JSONDecoder.raw_decode` 定位各字段取值的原始文本并比较 UTF-8 字节，两个比较均通过。

| 对象 | 解析值 | 原始 UTF-8 |
|---|---|---|
| `components` | 相同 | 逐字节相同 |
| `layers` | 相同 | 逐字节相同 |
| `modules` | 相同 | 逐字节相同 |
| `drivers` | 相同 | 逐字节相同 |
| `adrs` | 相同 | 逐字节相同 |
| `technology` | 相同 | 逐字节相同 |
| `target_state` | 相同 | 逐字节相同 |

解析后变化仅限 `revision`、`prd`、`confirmation` 和 `gaps`。`gaps` 的 ID 与顺序一致，仅 `G-ARCH-LAYER-SCAN` 的 `from`、`to` 变化。机器块外正文逐字节相同。`git diff --check -- arch/ARCH-0001.md` 通过。

## Diff

`git diff --stat -- arch/ARCH-0001.md`

```text
 arch/ARCH-0001.md | 16 ++++++++--------
 1 file changed, 8 insertions(+), 8 deletions(-)
```

`git diff -- arch/ARCH-0001.md`

```diff
diff --git a/arch/ARCH-0001.md b/arch/ARCH-0001.md
index bcdcb20..73dbf97 100644
--- a/arch/ARCH-0001.md
+++ b/arch/ARCH-0001.md
@@ -734,13 +734,13 @@ M8 tick），事件与门不变（REQ-150/AC-175）。
 {
   "schema": "codist/arch@4",
   "arch_id": "ARCH-0001",
-  "revision": 20,
+  "revision": 21,
   "title": "codist 的系统架构（rev20：棕地现状与迁移门禁）",
   "mode": "standard",
   "prd": {
     "id": "PRD-0001",
-    "rev": 33,
-    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
+    "rev": 34,
+    "hash": "190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075"
   },
   "components": [
     {
@@ -2449,8 +2449,8 @@ M8 tick），事件与门不变（REQ-150/AC-175）。
     },
     {
       "id": "G-ARCH-LAYER-SCAN",
-      "from": "violations 门只拦候选自报项新增；真实源码越层没有机器比对。",
-      "to": "静态比对源码导入与已确认的层和 V1–V12 基线。",
+      "from": "源码越层门已收口。`check_block` 通过 `arch_layers.scan_imports/check_imports` 静态比对 `src/codist/**/*.py` 的导入与 `layers[].depends_on`。`arch/layers-allowlist.json` 登记 49 条基线例外，未登记或到期的越层边拒绝，已消失的导入只告警，坏输入阻塞。",
+      "to": "静态扫描的边界包括运算符或描述符重载、C 扩展或导入钩子、`sys.modules` 改写、`exec`/`eval`、子模块反写父包及运行期导入时序。这些情形交 R3/R15 人工与运行时验证。`del` 后整包 opaque 等保守误拒属于 fail-closed 取舍。判据与 9 轮复评见 `dispatch/C6/receipt.md`。",
       "owner": "supervisor",
       "retire_at": "M3"
     },
@@ -2529,9 +2529,9 @@ M8 tick），事件与门不变（REQ-150/AC-175）。
   ],
   "confirmation": {
     "by": "supervisor",
-    "at": "2026-11-18T22:34:41+08:00",
-    "capability_ref": "operator@2026-11-18T19:35+08:00:C4-arch-continue",
-    "reason": "C4：ARCH 升 codist/arch@4（目标/差距/迁移/边界反例/证据 kind/模块 status/mode 与 minimal 豁免），并把驱动、文件集完整性、规模棘轮、静态时钟、组件边界接进 check/register 共享入口；rev20 只补新字段与如实上提 rev19 正文的 V1–V12、G-2/G-3、S1–S6，组件/层/模块/ADR 语义不变。"
+    "at": "2026-11-19T06:40:00+08:00",
+    "capability_ref": "supervisor@2026-11-19T06:40+08:00:C6-layer-scan#arch-rev21",
+    "reason": "PRD rev34 重钉；G-ARCH-LAYER-SCAN 收口为已接线的源码越层门"
   }
 }
 ```
```
