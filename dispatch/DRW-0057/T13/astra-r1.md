verdict: fail

DRW-0057 rev9 / T13 的七个新增反例都有对应测试断言，#6 的候选映射也保留了。但静态复核发现，**快照仍会静默漏掉普通文件，Windows 上同一身份文件有两种路径判定，关图跨 UTC 午夜时还可能沿用已过期的人工 AC**。这些问题均不依赖 #7 的同进程伪造。

| 原项 | 独立复核结论 |
|---|---|
| **#1 · P1，未闭环** | 普通 `assets/hold.json` 的新增已覆盖。但仓库根下的 `~hold.json` 也是合法普通文件；`normalize_rel` 将所有以 `~` 开头的路径判为无效，`is_excluded` 随即将其排除。若门以该文件存在为红，真实树应红，副本却看不到文件；锁内重扫也遗漏它，不能拒绝旧绿收据。见 `src/codist/waiver_snapshot.py:26`、`src/codist/waiver_snapshot.py:38`、`src/codist/ledger_store.py:75`、`src/codist/ledger_store.py:86`。`tests/test_m10_waiver.py:1453` 只覆盖未被过滤的路径。 |
| **#2 · P1，未闭环** | 在大小写不敏感的 Windows 工作区，磁盘目录 `.WAIVER-TMP/` 与声明的 `.waiver-tmp/` 是同一目录。生成锁定文件列表时却用区分大小写的字符串 `startswith`，执行期判可写又用原生 `Path`。结果是既有 `cfg.json` 未进入锁定列表，其父目录却被认作可写；单命令暂改并恢复后，事后摘要也看不出变化。见 `src/codist/waiver_snapshot.py:52`、`src/codist/waiver_snapshot.py:57`、`src/codist/closure.py:630`、`src/codist/closure.py:638`。`tests/test_m10_waiver.py:1478` 的目录拼写始终相同。 |
| **#3 · P1，未闭环** | 显式读取普通 `examples.txt` 的原例已修。但若门按 `*.txt` 发现 doctest，唯一断言源是根目录的 `~examples.txt`，它在性质评审和执行快照中都被 #1 的过滤条件遗漏。评审后清空该文件不会改变基线；副本仍发现零个示例，绿门和 `assertions_intact` 可以同时为真。见 `src/codist/closure.py:1001`、`src/codist/closure.py:1012`、`src/codist/waiver_receipt_model.py:173`。现有反例 `tests/test_m10_waiver.py:1487` 使用的是会被纳入摘要的文件。 |
| **#4 · 原项闭环** | `depends_on` 按所属图归一，再比较原依赖是否为继任依赖的子集；删除依赖、跨图误用裸 `T00`、显式引用原图三种情况均有断言。见 `src/codist/waiver_receipt_model.py:117`、`src/codist/waiver_receipt_model.py:124`、`tests/test_m10_waiver.py:669`、`tests/test_m10_waiver.py:682`。 |
| **#5 · 原项闭环** | 宿主传入实际图纸哈希，债行须与完整 `artifact` 相等；测试既断言同 id/rev 错哈希拒签且零写，也断言换回真哈希可以签发。见 `src/codist/closure.py:988`、`src/codist/waiver_receipt_model.py:138`、`tests/test_m10_waiver.py:1507`、`tests/test_m10_waiver.py:1516`。 |
| **#6 · 保持闭环** | 候选字节从已复制的源写入副本正本路径，映射进入身份摘要，锁内另查候选源仍存在；未退回从活树二次取候选的做法。见 `src/codist/closure.py:1014`、`src/codist/waiver_snapshot.py:67`、`src/codist/drawing.py:1185`、`tests/test_m10_waiver.py:1436`。 |
| **#8 · 原授权反例闭环；另有 P1** | 锁内确实用最终时钟检查授权，`tests/test_m10_waiver.py:1523` 覆盖了跨授权到期点。**但人工 AC 没有随最终时钟复核。** 例如人工 AC 到期日为 `2026-12-01`、豁免授权仍有效：准备发生于 `2026-12-01T23:59:59Z`，锁内核验发生于 `2026-12-02T00:00:01Z`，期间树与账本不变。准备阶段按旧日得到绿收据，锁内只以新时刻查授权并检查旧收据中的布尔值，因此仍可关图。见 `src/codist/drawing.py:1209`、`src/codist/closure.py:1041`、`src/codist/drawing.py:1189`、`src/codist/evidence_waiver.py:219`、`src/codist/evidence_waiver.py:227`。 |
| **#9 · 原项闭环** | 带时区瞬间先转 UTC，再取日期。测试对同一瞬间的两种表示分别断言到期日内均接受、次日均拒绝。见 `src/codist/evidence_waiver.py:50`、`src/codist/closure.py:1042`、`tests/test_m10_waiver.py:1539`。这与 #8 的“准备和提交是两个不同瞬间”不是同一问题。 |

**下一步：** 让全树遍历保留合法的 `~` 前缀文件名；让锁定列表与执行期使用相同的文件系统路径比较规则；锁内若已跨过人工 AC 的核验日，则丢弃旧收据并重新取证。上述三类都应补写边界的零写拒绝断言。

#7 按操作员裁定单列记债（owner=`supervisor`，到期 `2026-12-15`），不计入本次失败。**本次只读，未改文件，未运行测试或门禁；C-47、C-48、C-49 的通过记录仅为施工方自报。**