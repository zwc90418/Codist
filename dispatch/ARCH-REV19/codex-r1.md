**fail：快照绑定和 pin-only 均通过核验，但当前补审消费工具存在 1 项 P2，不能据此宣称机器清账已通过。**

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|
| P2 | [review_debt.py:416](/F:/codist/src/codist/review_debt.py:416) | 正确的 `@2` 上游 pin 会被补审消费器丢弃 | `_declared_pins()` 将 `{kind,id,rev,hash}` 原样交给 `_content_pin()`；后者第 378 行只接受 `{id,rev,hash}`，因此返回 `None`，最终误报缺少 PRD pin。`review_schema.py:576` 又明确要求 `kind`，不能删除它绕过。 | 本轮补审说明须区分“人工评审结论”和“机器消费结果”，不得提前声称债务已消费。工具缺陷另项处理；本轮不要求实现，**不需要 ARCH rev20**。 |

逐项判断：

1. **字节绑定成立。** rev19 实测 **90022 字节**，SHA256 为 `d1bcb6e4f2e769c083352cb3a9ab00f349748326d96f4f682df2d72f443b4a2f`。rev18 实测 **89193 字节**，SHA256 为 `246fc920e423f828b35f960ff5befc8cb8256fabe146032849de6165d217f1c6`，与上一版评审的 `input.artifact` 完全吻合，均为文件字节口径。

2. **pin-only 成立。** 解析比较两版机器块，变化字段恰好只有 `prd`、`revision`、`title`、`confirmation`；其余字段全部相同，均为 **16 组件、97 模块**。全文差异显示，机器块外仅新增 rev19 变更说明及分隔线。PRD rev32／33 的机器块仅 `revision`、`confirmation` 不同，**152 REQ、178 AC 完全相同**。

3. **pin、内容哈希与账本一致。** seq243／245 的 `payload.prd` 分别与两版机器块完整一致；重算 `arch_hash` 分别为 `fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a`、`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`，均匹配事件。两条事件的 `snapshot.sha256` 也匹配文件。另核对了 PRD 注册事件和快照，并复算当前 248 条事件的哈希链，未发现不一致。

4. **占位叙述自洽。** [rev19 说明](/F:/codist/arch/ARCH-0001.rev19.md:42)、placeholder 和债务项均明确表示未评审，没有冒称已评审或已验证。注册路径确实按组件新增 REQ 差集生成 scope，并拒绝四项全空的 scope。定位需纠正：目标是 **`items[22]`，即第 23 条**，不是从 1 起数的第 22 条。

5. **补审记录格式成立，机器消费尚不能成立。** 可以绑定 rev19 快照字节及 PRD rev33，令 `req_refs/ac_refs/tasks=[]`，并填写实际阅读的 anchors；不能借用 rev18 的阅读清单。还须保留完整 pin、材料哈希、评审身份与独立性声明、真实带时区时间，以及如实填写的执行结果。非空 coverage 不会自动解决注册门的空 scope，也不会消除上述消费器缺陷。目前目标补审 JSON 尚不存在，本次没有将其当作已验证记录。

全程未修改文件、未运行测试套件。`py` 启动器不可用，未执行 `codist.arch check`；以上结论来自直接读取、只读解析比较、哈希复算与源码核对。

计数：P0=0 P1=0 P2=1 P3=0