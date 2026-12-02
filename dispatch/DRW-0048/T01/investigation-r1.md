## 结论（≤5 行）
**建议先由图纸属主定 rev3，再派 run5；T01 保留只读分配门，不接管旧注册门的历史语义。**  
r3 四条 P1 依次判 **A、B、A、A**。必须拍板的是：旧授权串在哪个时点确定目标；不是要不要允许已撤授权自行复活。  
真实账本有两条旧撤销：`389 → 388`、`1136 → 1135`。不能删旧式兼容，也没有证据表明这两条发生过误撤或复活。  
本次只读，未改文件、未写 Git、未跑测试；指定的 `dispatch/DRW-0048/T01/investigation-r1.md` 已存在、为 0 字节，以下为交付正文，未落盘。

## Q1 归类

| # | file:line | 类别 | 理由 |
|---|---|---|---|
| 1 | `src/codist/arch_ratchet.py:146` | **A** | 要求是封套版本与 payload 的整数版本一致，不是 Python 宽松相等。payload 被严格验为正整数，封套这里只验了 `kind`；真实账本入口并未排除 `rev: true`。在新分配门比较前严格验 `type(rev) is int`，不必改全仓封套合同。见 `src/codist/ledger_core.py:515`、`src/codist/ledger_core.py:962`。 |
| 2 | `src/codist/grant.py:97` | **B** | “同一撤销不能随查询时间改判”是缺陷；**用哪个候选集修**是契约。rev2 只说旧串只读兼容，没说按入账顺序还是按撤销发生时间绑定；账本又允许调用者指定 `at`，不保证它随 seq 递增。建议 rev3 定为 `record.seq < revoke.seq` **且** `record.at <= revoke.at`；查询 `now` 控制可见性，不重新选目标。见 `drawings/DRW-0048.md:732`、`src/codist/ledger_store.py:337`。 |
| 3 | `src/codist/arch_ratchet.py:183` | **A** | rev2 只授权旧门**新增十进制识别**，没有授权把历史准入规则换成新列表的单目标规则。恢复旧门原有判据即可；只有主动选择迁移才需要额外批准。见 `drawings/DRW-0048.md:586`、`539d95c7` 版 `src/codist/arch_ratchet.py:151`。 |
| 4 | `src/codist/arch_ratchet.py:184` | **A** | 旧门把任一 `GrantError` 变成两个空索引，随后报“缺少有效授权”；这把无关对象的历史异常误报成当前 ARCH 缺授权。第 3 条恢复逐候选判断时一起去掉该兜底，不必新建全仓历史修复机制。见 `src/codist/grant.py:68`、`src/codist/ledger_shapes.py:272`、`src/codist/arch_ratchet.py:190`。 |

## Q2 真实账本

逐行解析 `ledger/current.jsonl`，按顶层 `type` 筛选；PowerShell 与 Node 独立复算一致。快照共 **1,315** 条，末条为 `ledger/current.jsonl:1315`。下列分类有交集，不能相加。

| 口径 | 数量 |
|---|---:|
| `type == grant.revoked` | 2 |
| `payload.grant_id` 为十进制 seq | 0 |
| `payload.grant_id` 为 `grant.recorded#<seq>` | 2 |
| 仅靠 `capability_ref` 才能命中 | 0 |
| 顶层 `cause_seq` 非空 | 1 |

- **`389 → 388`，ARCH rev30。** `grant_id=grant.recorded#388`，`cause_seq=388`。`capability_ref` 的授权串实际被 **387 和 388 共用**。新投影先认精确引用，只撤 388；原注册门也因精确引用和 cause 都指 388 而拒绝使用 388，不靠该授权串否决 387。不能把“授权串重复”写成纯假设。见 `ledger/current.jsonl:387`、`ledger/current.jsonl:388`、`ledger/current.jsonl:389`。
- **`1136 → 1135`，ARCH rev48。** `grant_id` 和 `capability_ref` 都是 `grant.recorded#1135`，`cause_seq=null`。新投影与原注册门都命中 1135；它不是“仅靠 capability”的样本。见 `ledger/current.jsonl:1135`、`ledger/current.jsonl:1136`。

当前 `list`、`allocation_valid`、旧注册门分别在 `src/codist/grant.py:154`、`src/codist/arch_ratchet.py:161`、`src/codist/arch_ratchet.py:183` 使用该投影；精确引用优先级见 `src/codist/grant.py:50`。**解释撤销目标不等于通过分配门**：388、1135 本身都没有 headroom scope。真实的是旧格式与重复授权串；本快照没有“只能用串消歧”、精确引用与 cause 相矛盾、或跨时点复活的实例。这些应标为回归夹具，而非生产事故。即使样本为零，PRD 也明确要求旧串／cause 只读兼容，不能改成“十进制以外一律报错”（`prd/PRD-0001.md:6808`）。

## Q3 旧注册门

**裁定确实变了，推荐 (a)。** 区分夹具可以直接组合两条现有测试：按 `tests/test_m10_grant.py:169` 让 **B** 成为唯一满足本次注册对象、父锚及 `reason` 的授权；另建 A，按 `tests/test_m10_grant.py:224` 写一条 `grant_id=grant.recorded#A, cause_seq=B` 的旧撤销。其余条件不变：

| 读侧 | 对 B 的裁定 |
|---|---|
| 改动前的注册门 | **拒绝注册**。逐笔检查时，`cause_seq == B.seq` 足以否决 B。见 `539d95c7` 版 `src/codist/arch_ratchet.py:151`。 |
| run4 注册门 | **放行注册**。精确引用 A 先返回，撤销集中没有 B。见 `src/codist/grant.py:53`、`src/codist/arch_ratchet.py:186`。 |
| 推荐的 run5 | **注册仍拒绝 B；新列表和分配门仍只把 A 标成已撤。** 前者是“矛盾历史不足以支持本次注册”，不是第二份授权状态，也不往账本写“B 已撤”。 |

旧门保留历史全量读取、原角色／顺序／精确引用／cause 判断；对**新十进制格式**只匹配指定 seq，不回退到授权串或矛盾 cause。既有 19 条原样保留，预期仍为 19/19，**本次未重跑**。它们覆盖了独立的引用路径及注册中途撤销（`tests/test_arch_ratchet_anchor.py:321`、`tests/test_arch_ratchet_anchor.py:359`），而 `tests/test_m10_grant.py:224` 只断言新分配门和列表。不能用三组绿灯替代上表的注册差分断言。

## Q4 接缝归属

**留 T01，只留“绑定的授权在此刻是否仍可用于这笔分配”。** 最硬的依据不是 rev2 的 handover，而是 T01 钉住的 PRD rev51：`AC-227/c2` 明文要求由 REQ-184 联动门证明未结算分配重新变红（`drawings/DRW-0048.md:20`、`prd/PRD-0001.md:6808`）。把它移走后，命令和形状可以先交，但**不能把 AC-227 整体报绿**。反过来，额度计算、落 `ratchet.allocated` 与债务结算属于完整 REQ-184，不需要为验这一个条件提前实现（`prd/PRD-0001.md:2275`、`drawings/DRW-0048.md:586`）。

| 项 | 处置 |
|---|---|
| **C-02 保留** | 同一笔分配、同一 `now`，真实撤销是唯一变化；重读已验证账本，断言生产函数 `True → False`。到期等值与列表筛选另验。不能用列表文案或基线注册失败替代。见 `drawings/DRW-0048.md:688`、`tests/test_m10_grant.py:147`。 |
| **W-10 改写，不移图** | 明分两项证据：分配函数返回 `False`；同夹具的既有注册门抛 `E_ARCH_RATCHET_GROWTH`。删除错误登记的 `E_FIELD_OUT_OF_RANGE`，不得声称布尔函数抛了注册错误。真实双断言见 `tests/test_m10_grant.py:179`；现行登记见 `drawings/DRW-0048.md:380`。 |
| **D-04 保留、收窄** | `grant` 唯一解释新读侧的撤销目标；`allocation_valid` 消费结果并判断 ARCH 对象、严格版本、scope、时效；`_authorize` 只守既有注册准入。分配字典是绑定输入，不是已落账的 `ratchet.allocated`，不证明额度或结算正确。见 `src/codist/arch_ratchet.py:151`、`drawings/DRW-0048.md:583`。 |

## Q5 决定清单

1. **图纸属主先 amend rev3。** 改 `revision`、`tasks[T01].deliverables[D-04].shape`、`tasks[T01].steps[n=6].do`、`tasks[T01].expected[X-06].assert`：写死 Q1 的 seq／事件时间双界；新读侧按“十进制自身 → 旧精确引用 → cause → 旧授权串唯一命中”分格式解析，歧义不自动撤任何一笔。同步改 `tasks[T01].steps[n=2].expect`、`expected[X-02].assert` 和 `architecture.wiring[W-10].{negative_case,negative.cmd,negative.error_code}`，按 Q4 分开布尔断言与注册错误码；后者是已登记的码（`src/codist/codes.py:179`）。保留 handover 和四文件写集。按仓规完成正本就位、以当前时刻激活任务和图纸，再派 run5。
2. **run5 只动原写集。** 修 `src/codist/grant.py`、`src/codist/arch_ratchet.py`，在 `tests/test_m10_grant.py` 补证；`src/codist/ledger_shapes.py` 沿用既有改动，不为这些反例收紧历史形状。用临时真实账本追加并读回 `rev:true / revision:1`，断言分配为 `False`，只换成整数 `1` 的对照为 `True`；再做合法 ARCH、未过期未撤、**只错 scope** 的独立反例（现有混杂项见 `tests/test_m10_grant.py:153`）。
3. **锁住时间与兼容。** 按 seq 追加 A、未来生效的同串 B、发生在两者之间的旧串撤销 R；在 `R.at` 和 `B.at` 各查一次。两次都须 `A.revoked_by_seq == R.seq` 且 A 的分配为 `False`；B 由不可见变为可用，不新增歧义。另用与 `389`、`1136` 同形的夹具断言各只撤指定一笔，尤其不能误撤与 388 同串的另一笔。保留既有歧义修复退出码回归（`tests/test_m10_grant.py:332`）。
4. **锁住旧门隔离。** 把 Q3 的 A/B 差分写成直接调用注册门的断言；再加有效 ARCH 授权与**另一对象**的异常十进制撤销并存，断言注册仍通过、不是 `E_ARCH_RATCHET_GROWTH`。同一正对照换成合法十进制撤销直接指向该 ARCH 授权，必须拒绝注册。不得以吞 `E_GRANT_HISTORY`、清空索引实现拒绝。
5. **写明未做与后续归属。** `report.md` 的“未做”列出：分配事件写入、额度／结算、历史基线重算、全仓撤销消费者迁移。不为只读接缝另开任务；完整 REQ-184 写侧须由后续任务承接。`supervisor_queue`／`supervisor_judge` 仍有各自的 cause／授权串判断；如要统一，另立迁移任务，不夹带进 run5（`src/codist/supervisor_queue.py:194`、`src/codist/supervisor_judge.py:97`）。
6. **验收后才收口。** 用已确认的项目解释器运行 `{python} -m codist drawing check --stage list drawings/DRW-0048.md`，再运行 `{python} -m unittest -v tests.test_m10_grant tests.test_event_payload_shapes tests.test_arch_ratchet_anchor`。要求两命令退出 0，原 15＋18＋19 条不删不弱化，第 2–4 项的新断言逐项有回执；最后由独立只读复审对照四条 r3 反例及 W-10 双证据给出 **P0=0、P1=0**。现有草稿与绿灯不算这张收据。