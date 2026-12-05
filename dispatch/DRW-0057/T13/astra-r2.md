verdict: fail

R1 点名的三个反例均已修复：`~hold.json`、`~examples.txt` 已进入快照与基线；Windows 上 `.WAIVER-TMP/cfg.json` 已进入锁定列表；人工 AC 跨 UTC 午夜时，关图会重新取证，签发也会拒绝旧日收据。但 **#1/#3 的全树身份、#2 的既有文件不可改**仍有可静态复核的反例，不依赖已记债的 #7。

| 级别 | 项 | 静态反例与位置 |
|---|---|---|
| **P1** | #1/#3：排除规则不区分文件与目录 | `assets/__pycache__` 可以是普通文件，却会被当作缓存目录排除；反过来，`assets/.lock/` 可以是目录，却会因文件名规则被整棵剪掉。若后者含 `examples.txt`，评审后清空示例不会改变基线，执行副本与锁内重扫也都看不到它。见 `src/codist/waiver_snapshot.py:45`、`src/codist/ledger_store.py:72`、`src/codist/ledger_store.py:75`。 |
| **P1** | #1：遍历失败被当成目录为空 | `Path.walk()` 未提供 `on_error`。在可按已知路径读取文件、但不可列目录的权限配置下，真实门能读到文件，快照却会静默遗漏该子树；锁内重扫同样遗漏，仍可能接受旧绿收据。全树无法枚举时应拒绝取证，而不是返回部分摘要。见 `src/codist/ledger_store.py:70`、`src/codist/ledger_store.py:86`。 |
| **P1** | #2：无尾斜杠的 workspace 有两套语义 | 声明 `workspace: ["order"]` 且 `order` 是既有目录时，锁定列表按**精确文件名**匹配，不含 `order/cfg.json`；执行期却按**目录及其后代**放行。同一命令内暂改再恢复，命令后的 `diff` 看不到变化。无尾斜杠声明已有合同测试用例。见 `src/codist/waiver_snapshot.py:61`、`src/codist/waiver_snapshot.py:66`、`src/codist/closure.py:630`、`src/codist/closure.py:638`、`tests/test_m10_waiver.py:695`。 |
| **P2** | #2：新增测试在大小写敏感卷上测不到写保护 | 夹具创建大写目录，脚本先从小写路径读取。在大小写敏感卷上，读取即因文件不存在而失败，未触发禁止写入；测试却无条件要求 `isolation_violation=True`。应保留同拼写的跨平台写保护断言，再按卷语义验证异形拼写。见 `tests/test_m10_waiver.py:1460`、`tests/test_m10_waiver.py:1464`、`src/codist/closure.py:604`。 |

**未见回归的项：** #4 仍按所属图归一 `depends_on` 并比较前置义务（`src/codist/waiver_receipt_model.py:122`）；#5 仍以真实图纸哈希匹配完整债行制品（`src/codist/closure.py:988`、`src/codist/waiver_receipt_model.py:137`）；#6 仍从已复制的候选源写入副本正本（`src/codist/closure.py:1014`）；#8 的关图与签发均有锁内 UTC 日检查（`src/codist/drawing.py:1214`、`src/codist/ledger_store.py:89`）；#9 先转 UTC 再取日期（`src/codist/evidence_waiver.py:50`、`src/codist/closure.py:1042`）。

#7 按操作员裁定单列记债，不计入本次结论。本次仅作只读静态复审，未改文件，未运行测试或门禁；C-47～C-49 的结果仅为施工方自证。