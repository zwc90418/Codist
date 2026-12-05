**fail：A 补审记录 pass；B 补审判定逻辑 fail，发现 1 项 P2；不需要 ARCH rev20。**

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|
| P2 | [review_debt.py:810](/F:/codist/src/codist/review_debt.py:810)、[review_debt.py:552](/F:/codist/src/codist/review_debt.py:552) | 消费器未完整核验快照与注册事实的绑定，可错误缩小 scope 并清债 | 当前 PRD 只比较报告与盘上文件的字节哈希，未复算内容哈希并核对注册事件的 `prd_hash`；ARCH/PRD 用于差分的上一版快照也只读解析、不验注册哈希。因此，被改写但仍可解析的快照会被当作注册事实。 | 对当前及上一版快照统一核验注册身份、字节或内容哈希；不一致即报 `E_REVIEW_DEBT_UNCONSUMED`。补充对应负例。 |

该问题有两条具体证据，均通过只读计算与源码核对得到：

- PRD rev19 注册事件没有 `snapshot.sha256`，只有 `prd_hash`；现有分支不会核对后者。若快照中的 requirements/acceptance 被清空，并同步更新报告字节绑定，消费器会得到空 scope，遗漏注册内容已改变这一事实。
- ARCH rev18 相对 rev17 的正常 scope 含 **29 个 REQ**。仅在内存中将上一版组件替换为当前组件，现有差分算法便得到空 scope；源码没有核验上一版注册哈希来拒绝这种情况。未改动实际文件。

**A 的核验通过：**rev19 实测 90022 字节，SHA256 与记录、seq245 一致；PRD pin 精确匹配注册时 rev33。两版机器块仅 `prd/revision/title/confirmation` 不同。15 个锚点逐项核对成立，其中 2 个为明确排除项，其余 13 个的 target、PRD 回指及组件映射成立。16 项材料哈希全部匹配，brief 为 378 字，独立性声明及带时区时间齐全，未提前宣称 r2 通过。

**B 的其余检查：**四字段 pin 修复成立，closure 消费链已接通，默认 `retro=True`。独立核对仍得到原有 **12 条历史图纸问题**，与退出码 2 的说明一致；六类指定测试均有对应代码，存档输出为 22 tests / OK。这些不抵消上述快照核验缺口。

全程未修改文件、未运行测试套件。`py` 返回 `No installed Python found`，故未重跑 `axes()`、`arch check`、`review check`、`review_debt check` 或 `ledger verify --full`；采用 Node 只读解析、哈希复算及源码核对，248 条账本哈希链复算通过。

计数：P0=0 P1=0 P2=1 P3=0