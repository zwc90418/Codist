# DRW-0016 / T07 自评审 r9（只读，不跑测试套件）

只读评审者。r8 给出 `P0=0 P1=1 P2=0`，worker 已按“**不做任何按路径删除/覆盖**”收口。
请只信源码与合同原文，重核该 P1 与六问。**不要修改文件，不跑测试套件。**

## r8 → 本轮修法（关键：写入链里已无删除与覆盖）

1. **报告 `run`**：content-addressed 文件名 `<stem>.<body-sha12>.report.md`，
   直接 `os.open(target, O_WRONLY|O_CREAT|O_EXCL)` 写入：
   - 目标不存在 → 独占创建并写；
   - 已存在且字节相同 → 幂等成功；
   - 已存在且不同 → `E_CAPABILITY` 退 2。
   **没有临时文件、没有 `unlink`、没有 `os.replace`**。
2. **argue `.pending`**：`os.open(..., O_CREAT|O_EXCL)` 独占创建/复用；已存在且不同 →
   `E_CAPABILITY`，不覆盖。证据发布用 `os.link(pending, target)` no-clobber；
   **`.pending` 成功后也保留**（同字节可复用），不做路径删除。
3. **删除面**：`rg -n "unlink|os\.remove|rmtree|os\.replace" src/codist/review.py`
   只应命中 docstring 里对 `os.replace` 的历史说明；代码里没有任何删除调用。
4. **目录绑定**：`_bind_directory()` 先 `lstat` 拒 reparse、要求 `S_ISDIR`、复查
   `(dev, ino)`；`run` 绑 `reviews/`，`argue` 绑 `reviews/` 与 `<rid>/argue`；
   发布前后比较，变化只返回 2/3，不做删除。
5. **回归**：`test_c3` 覆盖首次绑定前 junction、报告发布时 rename 目录、硬链接目标、
   独立进程真实账本锁（`.pending` 保留且不被 B 改）、发布失败 pending 复用、篡改哈希链、
   别名/空白标识符、content-addressed 报告名等。

## 请核

- r8 的 P1：在“绑定前/绑定中/发布前/发布后/失败清理”任一阶段替换目录，是否**任何一步
  都不会覆盖或删除既有文件**？报告与 argue 是否真的没有 `unlink`/`replace`？
  若发生目录替换，最多产生什么副作用？是否改动了既有制品/账本字节？
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读；基线 24 条/390/摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r8 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
