- P0：无。
- P1：无。
- P2：无。上一轮两项均已关闭，无需修法。
  - `D-10`：用通过哈希链校验的内存临时账本构造 `400 → 405` 分配。实际调用 `arch headroom --json`，400、401、405 行时的 `remaining` 分别为 **5、4、0**，`default_remaining` 均为 **200**；同批 400 行无分配的对照文件只有 `file` 和 `lines`。
  - `W-11`：非法 `arch` 配置实测退出 **2**，`findings[0].code` 为 `E_CONFIG`，`E_TYPE_MISMATCH` 只在 `message` 中。`tests/test_m10_provisional.py:109` 的断言与 `drawings/DRW-0049.md:388` 的绑定一致；`src/codist/codes.py:272` 和 `docs/DRAWING-CODES.md:626` 均登记为 9.10 组、owner T04，修法均为按返回的 `fix` 改正配置后重跑原命令。
- P3：无。

连续换层、旧注册重放、只读性、权限拒绝 `E_CAPABILITY` 与层白名单未见回退。六个文件的实测行数均未超过题列额度；其中 `ledger_shapes` 实测 580 行，账本分配上限为 592（seq 1426），余 12，与按 580 验收不冲突。AC-210 的 c1–c7 已逐项核对，case 名与 PRD rev51 一致，rev16 到 rev17 未改。未跑测试套件，未改文件或写账本。

受理