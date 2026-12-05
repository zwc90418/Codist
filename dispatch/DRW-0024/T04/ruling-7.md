# 裁定二十五：`ReviewEntry` 两条旧断言要迁移，但**不变量必须仍在**（2026-11-24T06:50+08:00）

我独立复验时发现两条红，它们是你自己提过的"旧产物消费者"，但你这次没跑这个类：

- `tests/test_m6_review.py:161`（`ReviewEntry.test_c2`）：断言 `run` 产出 `DRW-9901.*.report.md`——旧 Markdown 产物；
- `tests/test_m6_review.py:227`（`ReviewEntry.test_c3`）：目录替换用例——发布路径改成单文件 JSON 后，
  触发点（`os.link`）又失效了，`run` 返回 0。

## 授权（严格限定）

允许改 `tests/test_m6_review.py` 的 `ReviewEntry` 类，只做两件事：

1. **产物形状断言迁移**：把"必须出现 `*.report.md`"改成"必须出现单文件 JSON 报告"（按 AC-20），
   并断言 `report=` 输出指向它；**不许**顺手断言 Markdown 消失（AC-21 允许派生视图存在）。
2. **目录替换的触发点迁移**：把 hook 移到**你现在实际使用的发布动作**上（硬链接 / `os.replace` / 写临时文件，
   以你的代码为准），断言不变：
   - 发布前把 `reviews/` 换掉 → `run` **必须退出非 0**；
   - 被评制品字节**不变**；
   - 不得把文件写进被换进来的目录。

## 硬约束

- **不变量必须仍在**：这两条用例原本守的是"评审只读"和"受控目录替换必须中止"。
  迁移后必须仍然断言这两件事；**不许**删掉这两条断言、不许改成"只断言退出码不为 0 而不管写没写盘"。
- 若你判断某个触发点在当前实现里根本不存在（即已经没有可打断的位置），**照实写进回执并停手**，
  不要为了绿去构造一个必然失败的场景。
- 其余：自评审 **0 P1**；`arch check` exit 0；额度不变。

## 复验命令（我要看这两条的输出）

```
py -X utf8 -m unittest tests.test_m6_review.ReviewEntry.test_c2 tests.test_m6_review.ReviewEntry.test_c3
py -X utf8 -m unittest tests.test_m6_review
```
