# DRW-0016 / T07 自评审 r6（只读，不跑测试套件）

只读评审者。r5 给出 `P0=0 P1=1 P2=1`，worker 已修。请只信源码与合同原文，重核两条与
六问。**不要修改文件，不要运行测试套件。**

## r5 → 本轮修法

1. **P1 父目录 TOCTOU**：
   - `run` 的报告现在是 `<root>/reviews/` 的**直接子文件**；`check_report_target` 对
     `resolved.parent != container` 一律拒（`--report reviews/sub/out.md` 退 2），
     子目录替换面不存在。
   - `_dir_identity()` 取目录的 `(st_dev, st_ino)`；`run` 在 `mkstemp` 前绑定
     `reviews/` 的 identity，写入后、`os.replace` 前比较；目录被换掉就丢弃临时文件、
     退 2；发布后再比较，变化则退 3。临时文件建在同一目录，父目录被换后临时路径不再
     指向已写文件，`os.replace` 会失败而不是写进新目录。
   - `argue` 在账本锁内对 `container` 与 `<review_id>/argue` 两级目录都绑定 identity；
     `temp -> pending`、`pending -> target` 前各比较一次，发布后再比较；变化即中止。
   - `test_c3` 新增“受控目录替换”回归：发布时把 `reviews/` rename 再 mkdir，`run`
     必须中止、制品字节不变、新 reviews 下没有报告。
2. **P2 review_id 空白**：只有**真正省略**（`args.review_id == ""`）才用默认 `argue`；
   原始参数直接过 `_slug_problem`，`" RV"`、`"RV "`、`"   "` 都退 `E_FIELD_OUT_OF_RANGE`。
   测试别名列表已加这三种。

## 请核

- r5 两条逐条：报告子目录是否真的拒；目录 identity 是否在发布前/后都检查；
  受控替换回归是否真的把 `reviews/` 换掉且 `run` 中止；argue 两级目录 identity 是否
  都在锁内比较；`review_id` 空白是否原样拒。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读（run 只写 reviews/ 直接子文件、
  链接/硬链接/并发不逃逸、事件与文件一致）；基线 24 条/390/摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r5 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
