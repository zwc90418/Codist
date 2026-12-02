## 结论

**accepted-with-notes**（限 T01 本轮写集）。A、C 已关；D 的原始金额反例已关，但“所有不成立的首笔都不占位”仍不成立。B 可以移交 T02，但仅给新追加加等值校验，不能自动关闭切换前已写入的 B。本轮只读，未跑测试、未改文件。

## A / C / D

- **A：已关，前提是把虚报 `limit` 单列为 B。** 追加在写盘前对目标文件 `splitlines()`，用实测值覆盖 `measured_from`；`from` 不等于实测，或 `to` 超过按记录值计算的批准顶，均不落账。回放再验同一批准判据，且只取记录行限与当前行限的较小值。后续源码增长不能抬高批准起点。见 `src/codist/ledger_store.py:25`、`src/codist/ledger_store.py:361`、`src/codist/ledger_core.py:267`、`src/codist/arch_headroom.py:119`。
- **C：已关。** 分配和授权信封都必须恰有 `kind/id/rev`，对象为 `arch/ARCH-0001`，且 `type(rev) is int`、`rev > 0`；授权 payload 的身份还必须与其自身信封一致。错授权对象或布尔版本均不能放行。这里证明的是题定的“正整数版本”，不是“分配版本必须等于授权版本”。见 `src/codist/ledger_shapes.py:42`、`src/codist/ledger_core.py:230`、`src/codist/ledger_core.py:250`、`src/codist/arch_headroom.py:180`。
- **D：原反例已关，广义结论未关。** 追加与回放确实共用 `first_ratchet_allocation`，超批准顶的首笔不占位。但它只检查 `grant.at <= allocation.at`，不检查 `allocation.at < expires_at`；一笔从未可能生效的记录仍能占用特批。见 `src/codist/ledger_core.py:260`、`src/codist/ledger_core.py:276`、`src/codist/ledger_store.py:34`、`src/codist/arch_headroom.py:182`。
- **r8 接受但覆盖：未发现新的量测信任入口。** 覆盖发生在批准、哈希和写盘之前；`from` 必须与覆盖后的值相等，未知 payload 键被拒。调用方仍能自报的 `limit` 影响的是额度公式，属于 B，不是 `measured_from` 的别名。见 `src/codist/ledger_shapes.py:296`、`src/codist/ledger_shapes.py:504`、`src/codist/ledger_store.py:31`、`src/codist/ledger_core.py:269`。

## B 的移交

**有条件成立。** 对切换后的新分配，等值检查必须位于**所有追加都会经过的批准入口**，使用同一工作区经 c7 校验的生效行限；不能只校验 `codist.arch` 命令。现图 T02 的生产写集只有 `agents_config.py`、`arch.py`，而直接 `Ledger.append` 调用 `_approve_ratchet`，不经过该命令。移交需要明确这处接线的写集或前置交付。见 `drawings/DRW-0049.md:688`、`src/codist/ledger_store.py:326`、`src/codist/ledger_store.py:361`。

**先合法调高、写分配、再调回，不是绕过。** 写时额度按当时的真实高限批准；调回后，回放取两者较小值，超过低限批准顶就红。再次合法调高后恢复的是原本有效的批准，不是追认原本超额的批准。反之，**切换前自报高限的记录**没有经过这条等值检查，必须另行核对。见 `src/codist/arch_headroom.py:108`、`src/codist/ledger_core.py:267`。

## 反例（若有）

- **D｜永远不能生效的首笔占位。** 同一天、同一时区，文件实测及行限均为 400。① `seq=1`，09:00 给该文件签单次 `to=700`，10:00 到期。② 09:05 通过 `Ledger.append(at=10:01)` 写 `from=400,to=700,limit=400,grant_seq=1`，成为 `seq=2`：金额未过特批硬顶 800，追加成功。③ 09:06 以真实 `at=09:06` 申请同一分配，被 `seq=2` 占位拒绝。④ 回放时，10:01 前首笔尚不可见，10:01 起授权早已到期；它没有任何有效时段。此例是**误拒**，不是过期放行。见 `src/codist/ledger_store.py:343`、`src/codist/ledger_core.py:260`、`src/codist/arch_headroom.py:103`、`src/codist/arch_headroom.py:173`。
- **B｜仅修新写，旧的完整记录仍可被追认。** 已登记历史锚与实测均为 500，其他非豁免文件不超过 400。① 切换前生效限 400，`seq=1` 为有效常设授权；`seq=2` 写 `from=500,to=701,limit=402`，账本实测并记 `measured_from=500`。② 源码长到 701：按真实限 400，常设顶为 `500+200=700`，红。③ T02 上线，仅校验新追加；随后把配置合法调到 402，不追加分配。回放顶变为 `500+201=701`，同一旧记录转绿。**两个字段都齐全**，不依赖历史缺 `limit` 回落；这是静态可构造序列，不是断言生产账本已有该坏账。见 `src/codist/ledger_shapes.py:47`、`src/codist/arch_headroom.py:119`、`src/codist/arch_ratchet.py:247`。

## 必须继续修的清单

- **AC-210 文本依据（c1–c3、c6–c7）：** T02 在统一追加入口核对生效行限，并在切换时核清仍可消费的旧分配；不能证明批准时行限的，不能因日后放宽配置而首次生效。验收分别覆盖直接 `Ledger.append` 和旧记录第二次回放。依据 `prd/PRD-0001.md:6280`。
- **超出 AC-210 明文，但要宣告 D 全关就必须修：** 共享占位判据至少排除 `allocation.at >= grant.expires_at` 的记录，追加与回放均不得让它挡住有效首笔。c4 要求过期后不放行；本反例没有违反 c4，不能据此单独拒收 T01。