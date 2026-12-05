# DRW-0016 / T07 自评审 r8（只读，不跑测试套件）

只读评审者。r7 给出 `P0=0 P1=1 P2=0`，worker 已按“不覆盖、不按可疑路径删除、绑定目录”
重做写入链。请只信源码与合同原文，重核该 P1 与六问。**不要修改文件，不跑测试套件。**

## r7 → 本轮修法

1. **报告发布**：`run` 的临时文件写好后用 `_publish_no_clobber()`（同目录 `os.link`）发布；
   目标已存在：字节相同 → 幂等成功，不同 → `E_CAPABILITY` 退 2。**没有 `os.replace`，
   没有任何覆盖既有文件的路径**。
2. **临时文件清理**：`_publish_no_clobber` 自己不再删除；调用方用
   `_discard_if_same(path, inode)`：先 `lstat`，只有 `(st_dev, st_ino)` 仍等于创建时
   捕获的 inode 且不是 reparse 才 `unlink`；目录被换/身份不明 → 保留临时文件、不删。
   所有错误分支也不再按路径清理。
3. **argue 恢复文件**：`.pending` 用 `os.open(..., O_CREAT|O_EXCL)` 独占创建/复用：
   - 不存在 → 创建并写入；
   - 已存在且字节相同 → 复用它；
   - 已存在且不同 → `E_CAPABILITY`，不覆盖；
   之后 `os.link(pending, target)` no-clobber 发布；成功/幂等后仅按 inode 清理 pending。
   **代码中已无 `os.replace`**（`rg "os\.replace" src/codist/review.py` 只剩 docstring）。
4. **目录绑定**：`_bind_directory()` 先 `lstat` 拒 reparse、要求 `S_ISDIR`、再复查
   `(dev, ino)`；`run`/`argue` 都用它绑定 `reviews/`（argue 还绑 `<rid>/argue`），
   发布前/后继续比较。发布前/后的目录变化只保留文件、返回 2/3，不做删除。
5. **回归**：`test_c3` 覆盖首次绑定前 junction、发布时 rename 目录、硬链接目标、
   独立进程真实账本锁、发布失败 pending 恢复、篡改哈希链、别名/空白标识符等。

## 请核

- r7 的 P1：完整写入链（创建、发布、清理、pending）在目录被替换时是否**任何一步都不会
  覆盖或删除既有制品/账本**；`_discard_if_same` 的 inode 检查是否真能阻止误删；
  argue 的 `O_EXCL` 是否真不覆盖不同内容的既有 pending。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读；基线 24 条/390/摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r7 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
