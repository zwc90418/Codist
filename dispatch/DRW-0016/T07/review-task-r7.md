# DRW-0016 / T07 自评审 r7（只读，不跑测试套件）

只读评审者。r6 给出 `P0=0 P1=1 P2=0`，worker 已修。请只信源码与合同原文，重核该 P1
与六问。**不要修改文件，不要运行测试套件。**

## r6 → 本轮修法

1. **发布改为“绝不覆盖”**：`review.py` 新增 `_same_bytes()` / `_publish_no_clobber()`。
   - `run` 不再用 `os.replace` 覆盖报告；临时文件写好后用**同目录硬链接** `os.link(temp, target)`
     发布。目标已存在时 `os.link` 直接 `FileExistsError`：字节相同 → 幂等成功，
     字节不同 → `E_CAPABILITY` 退 2，**任何既有文件都不会被截断或替换**。
     即使父目录在发布前被换成指向制品目录的 junction，`victim.md` 已存在就只会被判
     “内容不同、不覆盖”；不存在则最多新建一个报告文件，不会改制品。
   - `argue` 同样不再 `os.replace(pending, target)`：目标不存在才 `os.link(pending,target)`；
     已存在且字节相同 → 幂等成功并删 pending；不同 → 退 2、保留 pending、不覆盖。
   - 重放的正文使用账本事件的 `fid/review_id/actor/reason`，`at` 用本命令注入值，
     因此大小写变体/不同理由重放的字节与既有文件一致，幂等成立。
2. **绑定看穿链接**：新增 `_bind_directory()`：先 `lstat` 拒 reparse/symlink，再要求
   `S_ISDIR`，再复查 `(dev, ino)`；`run` 与 `argue` 都用它绑定 `reviews/`（argue 还绑
   `<rid>/argue`），发布前/后继续用 `_dir_changed` 比较。
3. **受控回归**：`test_c3` 新增“首次绑定 identity 前把 `reviews/` 换成 junction 到制品
   目录”的用例（Windows `mklink /J`），断言 `run` 退 2、`victim.md` 字节不变。另有
   子目录拒绝、发布时 rename 目录、硬链接目标、独立进程持真实账本锁等断言。

## 请核

- r6 的 P1：`run` 在“绑定前/绑定中/发布前/发布后”各阶段的 junction 替换是否都不会
  覆盖既有制品或账本；`os.link` 发布是否真的 no-clobber；argue 是否同样不覆盖。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读；基线 24 条/390/摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r6 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
