发现 2 条 P1、2 条 P2。以下均为静态审查结论；未跑测试、未执行 Git、未改文件。

P1（必须修）

- [src/codist/drawing_arch_pin.py:571](F:/codist/src/codist/drawing_arch_pin.py:571) — 图纸门没有绑定实际提交的文件及首次读取字节。
  evidence: 调用共享门未传 `path`、`snapshot`，因此另读 `drawings/<id>.md`。而 `drawing.check_file()` 从传入路径解析机器块，最终提交该块。若默认文件 A 已评审，另一路径 B 与 A 同 id/rev/pins/traces、仅修改任务实施内容，门会核验 A，却注册 B；根外 B 也没有经过实际目标路径检查。t8/t9 仅直接调用门，未覆盖这个注册入口。
  fix: 从图纸入口把实际路径和首次读取的原始 bytes 贯穿到共享门，解析、校验、提交使用同一快照。补实际注册测试，覆盖不同路径、读取后替换及根外目标，断言拒绝码、无事件和无注册产物。

- [src/codist/arch_register.py:329](F:/codist/src/codist/arch_register.py:329) — ARCH 差集信任未经完整性核验的上一版快照，可缩小必审范围。
  evidence: `registered_revisions()` 只确定版本存在；随后仅 `arch_schema.parse()`，未核快照身份及注册哈希。上一版真实范围为 `{REQ-01}`、本版为 `{REQ-01,REQ-02,REQ-03}` 时，把旧快照改成包含 `REQ-02`，报告只覆盖 `REQ-03` 就能满足计算出的 scope，漏掉本应评审的 `REQ-02`。
  fix: 复用已有注册快照校验能力，核对上一版身份、字节哈希及内容哈希后，再从同一份已核字节计算差集；补旧快照篡改后拒绝且无注册副作用的测试。

P2（应修）

- [src/codist/arch_register.py:348](F:/codist/src/codist/arch_register.py:348) — ARCH 与里程碑把换行归一化后的文本当成原始字节快照。
  evidence: ARCH 使用 `read_text()`，再于第 260 行编码；`milestones.py:827`、`:601` 同样如此。CRLF 会变成 LF。报告正确绑定磁盘 CRLF 字节时，`review_checks` 的磁盘比对通过，但独立 artifact 的 SHA/长度比对失败，误报 stale。新夹具显式写 LF，未覆盖此情况。
  fix: 两处入口改为一次 `read_bytes()`，decode 后解析，原始 bytes 传门；ARCH 快照写入也保持对应字节。补 CRLF 合法报告放行用例。

- [src/codist/review_checks.py:1550](F:/codist/src/codist/review_checks.py:1550) — 显式 `required_pins` 只检查键存在，没有完整校验字段类型。
  evidence: `_required_pin_missing()` 用元组集合匹配；显式 `rev=True` 能匹配报告的 `rev=1`，坏形状仍可通过。显式 `hash=[]` 则在集合查找时抛 `TypeError`，没有返回结构化拒绝。
  fix: 在唯一判定模块内校验每条必需 pin 的 kind、id、非 bool 正整数 rev 和 hash 形状，再进行匹配；补布尔 revision、容器字段、缺键的拒绝测试。

其余重点面的判定：

1. **单一判定、死锁**：正常接线成立。`@2` 调用一次 `gates`，没有新增 severity/stale 表；四处都显式传 list，不回落到本版已注册快照取 pins。
2. **legacy**：分支仍调用 `require_record`；ARCH 差集函数仅在 `@2` 求值。t10 确实断言 `gates` 未调用。
3. **fail-closed**：共享门自身的读文件失败、根外路径、空 scope，以及上一版 ARCH 快照缺失都会拒绝；上述图纸接线和显式 pin 类型问题仍需修复。
4. **放行及债务**：检查的是门计算后的 verdict；P0/P1、P2 owner/due 检查仍在门内。有效必需 pin 被报告删除会拒绝。
5. **里程碑绑定**：已有确认事件的 revision 仍调用原 `review_store.binding`，正文摘要检查保留；读取账本异常不会进入跳过分支。未确认 revision 跳过绑定的取舍可接受。
6. **PRD**：锁内首次读取、`confirmation.at` 和根外目标拒绝链路保留；静态检查未见破坏 t1–t7 的改动，不能据此宣称已运行全绿。
7. **测试质量**：t1–t7 有事件/产物或拒绝码断言；t5 确由真实机器块差集得到空 scope；t12 证明 ARCH 路径恰好调用一次。图纸缺实际注册链路覆盖。
8. **其余取舍**：`digest`、仅装饰 legacy 的 `legacy_fix` 均可接受。伪 `@2` 夹具被拒符合合同，应另行迁移夹具，不能为保留旧测试放宽门。
9. **范围**：本次审查没有写操作或 Git 操作；缺少可比较基线，无法证明施工方此前未修改列出的制品、账本或注册表。

总判：`fail`；P0=0，P1=2，P2=2。