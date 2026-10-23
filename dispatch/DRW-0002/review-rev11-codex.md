**不能派：rev11 已修正写权与 AC 延后口径，但新的注册门禁仍允许仅凭派生 registry 绕过首次注册检查，另有三处证据合同缺口。**

评审入口固定为 **DRW-0002 rev11、账本 seq 57**：

`drawing_hash = cf86beab03af3d7d74e733b2ad9df0e6b0a2e9b0bd14570fced811d30f737a28`

重算 hash、confirmation、冻结 JSON 与账本一致。全程只读，最终工作树干净。

| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | [DRW-0002.md:2157](/F:/codist/drawings/DRW-0002.md:2157)、[1219](/F:/codist/drawings/DRW-0002.md:1219) | “REGISTRY **或**账本存在”即可按已注册版本放行。仅有 registry 条目、没有注册事件的新版本，也能绕过 `@2`＋六项门禁。 | 内存构造 rev12／`@1`、重签，仅补 registry 条目，真实账本保持不变；现有 full 内存校验返回 `[]`。现有版本检查只核对 registry hash，不补查注册事件存在性。违反 AGENTS 的事件权威原则。 | 以有效链中的 `drawing.validated` 事件及匹配 hash 判定已注册；registry 只作索引。补“仅 registry／仅事件／两者冲突／同 rev 改内容”收据。 |
| 2 | p2 | [DRW-0002.md:3234](/F:/codist/drawings/DRW-0002.md:3234)、[3254](/F:/codist/drawings/DRW-0002.md:3254) | T08 每次先重建基线，再运行检查；合同未要求重建前与旧基线比较，也没有“删锚点后先重建”的反例。 | 现有收据只要求真实落盘、同内容幂等；基线三种破坏的反例只覆盖检查口，未覆盖重建口。 | 已有基线时先校验单调性，再允许更新；删除、降级或非法替换必须拒绝且保留旧字节。首次建基线单独定义。 |
| 3 | p2 | [DRW-0002.md:192](/F:/codist/drawings/DRW-0002.md:192)、[1071](/F:/codist/drawings/DRW-0002.md:1071)、[3654](/F:/codist/drawings/DRW-0002.md:3654) | doctor 尚有两套命令；W-14 仍要求真实环境 `doctor --json` 退 0。T10 X-01 又引用只运行 `plan --check` 的 C-02，声称证明八入口。 | 机器块 T06 C-03／T10 C-05 已改为离线测试；正文仍是 doctor CLI。C-02 无法证明八入口结果。 | 同步正文、EP、wiring 和 C；doctor 用离线夹具验入口；X-01 改指实际覆盖八入口的 C-12。 |
| 4 | p2 | [dry-run.md:175](/F:/codist/dispatch/DRW-0002/dry-run.md:175)、[199](/F:/codist/dispatch/DRW-0002/dry-run.md:199) | 最后一次独立 worker 回报绑定 `90ffbad1…`；最终 `cf86beab…` 的五处修改由督导复核，缺少独立 worker 对最终对象的确认。 | 本图 [DEC-08:406](/F:/codist/drawings/DRW-0002.md:406) 要求干跑对象是本次签署稿；终稿补入了注册与 T01 交付的先后合同。 | 下一 revision 在内容定稿后，对固定 hash 做独立复核，再签署注册；保留原始回报与处置对应关系。 |

其中 finding 1 是**设计合同反例**，并非声称尚未交付的新门禁已经实测失败。内存反例证明：合同所依赖的现有版本检查不会阻止这个旁路。

已核对成立的部分：

- 0002 的 **24 REQ／30 AC** 与任务 traces 并集一致，没有混入 M2／M3。
- 两图 scope 覆盖 M1 **32/32 REQ**；M1 的 **41 条 AC 仍缺 AC-29**。DEC-11 移交成立，尚待 rev24 真正认领。
- 旧图仍有 M3 的 **REQ-06**，rev24 应移出。
- 机器块 **74 条 C** 均有唯一命令、整数 `expect_exit` 和有效 evidence 引用；wiring 无悬空端点，18 个模块均被触达。
- OWNERS 为 **33 条**、路径无重复；七个目录 `created` 均有尾斜杠，当前没有把既有路径误报为 `created`。
- `drawing check --stage list`、`ledger verify --full` 均退出 **0**；现有校验器 full 内存检查为 `findings=[]`。未运行会写盘的 full CLI、安装或测试。

**0002 完工＋001 rev24 重钉 rev11、修掉汇总五条 p1，仍不足以直接宣布 001 close。** 还须具体完成：

1. **移除六条先红 evidence。** 001 的 T01／T02／T04／T05／T06／T07 都把相同测试命令同时要求退出 1 和 0；例如 [DRW-0001.md:1001](/F:/codist/drawings/DRW-0001.md:1001)。终态复跑不能同时满足。
2. **兑现 AC-29 与 AC-05／07。** AC-29 进入 scope、任务 traces 并修通 `propose --prd`；本轮实际子进程退出 **2**。拒绝留痕须交实现与收据，AC-05／07 须补人工判定。
3. **落实跨图移交。** rev24 删除六模块声明，调整入口、wiring 与引用；同时处理 `docs/DSH-BRIDGE.md` 的写权。旧符号引用不得恢复模块写权。
4. **关闭原评审其余 p1／p2。** 包括能力表收据错指、真实持锁证据、新检查未接入合同等，不能只核销 inventory 汇总五项。
5. **兑现 DEC-22 并更新最终证据。** 修清十二条干净副本失败；rev24 使用 `@2`、真实签署时间，最终注册和状态变化后重生成进度、复跑证据。

**M1 的 L0／L1／L2 还差：**

- **L0：**真正补入 AC-29；督导在收口时写 AC-02→M5、AC-61→M3 的 `ac_deferred[]`。这两项处置符合 rev11，不再作为新缺陷。
- **L1：**两图 evidence 与 AC verify 当场复跑；十二条 manual AC 中，两条合法延后仍保持未验证，其余十条须有人工判定。当前 `manual.jsonl` 与 `docs/closure/M1.json` 均不存在。轮换收据也仍缺。
- **L2：****DRW-0003／`milestone.closed` 仍是 M1 正式完成的硬依赖。** DEC-10 只解除启动循环，不产生收口事件；还须生成、复核 `evidence_digest`。单张 001 的派生 close 则不以该事件为必要条件，见[讨论记录:57](/F:/codist/reqdiscuss/codist/2026-10-23-closure.md:57)。

六项设计风险的判定：

- **跨图符号重叠：可接受。** rev11 已统一为 `path_prefix`＋本图 `modules` 声明；`authority_of` 只作引用。rev24 的移交与 C-08 收据必须兑现。
- **自举门禁：必须改 finding 1。** 只对未登记版本首次注册生效的方向成立，但“已登记”必须从事件判定。
- **码表扩容：可接受。** 规模由代码常量派生；施工后逐码核验 fix 与收据。
- **18 模块超过 15：可接受有期限例外。** DEC-07 已含 owner、到期日、授权引用和理由，按并集 23 登记。
- **`.tmp-secret.txt`：删除处置可接受。** 文件确已不存在；轮换收据仍是已登记的 M1 阻塞项。
- **AC-65：方案可接受，尚未验收。** 仓库外 venv、清空 `PYTHONPATH`、核对安装副本导入的要求已落下；十二条干净副本失败仍由 rev24 兑现。

**如果只能改三处：**

1. **注册事实判定：**用账本事件关闭 registry 单独放行的旁路。
2. **锚点基线更新：**先验证旧基线，再更新；补“删锚点后重建”拒绝收据。
3. **证据合同：**统一 doctor 命令与 X→C 引用，并让独立干跑绑定最终签署 hash。
