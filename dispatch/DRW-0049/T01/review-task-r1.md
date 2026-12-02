# 只读评审：DRW-0049 / T01（棘轮额度引擎与 `ratchet.allocated` 载体）

你是独立评审者，只读，**不要运行测试套件**（会挂死），不要修改任何文件。仓库 `F:\codist`。

## 判什么

被评审的是 T01 的落地（图纸 `DRW-0049` rev2，`REQ-184` ↔ `AC-210`）：

- `src/codist/arch_headroom.py`（新模块）
- `src/codist/ledger_core.py` 的 `ratchet.allocated` 事件闭集 / 角色 / payload 校验
- `src/codist/ledger_shapes.py` 的同名 `Shape` 深校验
- `src/codist/arch_ratchet.py` 的额度消费（`allocation_valid` 复用）
- `tests/test_m10_ratchet_engine.py`（12 例）、`tests/test_event_payload_shapes.py` 的新增正例

## 请按这份清单逐条给结论（每条都要 file:line 与证据）

1. **事件契约**：`ratchet.allocated` 的必填/可选字段是否与图纸一致（`file`、`from`、`to`、`grant_seq`、可选 `milestone`）；未知键、布尔伪整数、倒序、坏路径是否真被拒；写者是否只有 `supervisor`，越权是否留痕。
2. **额度算术**：默认 `to ≤ max(current, limit) + limit//2`、单次授权 `to ≤ max(current, limit) + limit` 是否被正确实现（注意 `current` 必须是**实测**而非基线）；`grandfathered` 是否只影响下界、没被用来绕过额度。
3. **棘轮消费**：`arch_ratchet` 判断 `E_ARCH_RATCHET_GROWTH` 时，是否**只认可核验、未过期、未撤销**的分配；分配过期/撤销后是否重新变红；`from` 覆盖与 `to` 上限是否都校验；是否有可能用"最新一条分配"掩盖更早的超额。
4. **复用而非复制**：额度有效性判定是否只有一份（`allocation_valid`），`arch_headroom.allocation_for` 是否只是薄封装。
5. **测试是不是证据**：12 例是否真的驱动了真实代码路径（而不是 mock 掉判定），是否覆盖"过期变红 / 超 to 变红 / 非 supervisor 被拒 / 畸形 payload 被拒"。
6. **回归风险**：`ledger_core` 的事件闭集变化会不会让历史事件或既有用例的假设失效；`ledger_shapes` 的新增是否破坏"历史事件无扩展字段也合法"。
7. **有没有自证**：有没有用本图新交付的机制给本图自己开后门（例如分配额度时绕过 `grant_seq` 校验）。

## 输出格式

```
## 结论
（accepted / accepted-with-notes / rejected）

## 发现
- [P0|P1|P2] <file:line> — <问题> — <为什么是问题> — <怎么改>

## 复核过的点
（逐条对上文 7 项，写"通过"或"未覆盖/无法判定"）
```

P0 = 契约错误或可被绕过；P1 = 判据不完整、会在真实序列上误判；P2 = 可读性/防御性建议。不要提风格偏好。
