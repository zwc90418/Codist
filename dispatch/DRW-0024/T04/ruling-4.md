# 裁定二十二：静态例外、派生视图不写盘、收据四补、旧消费者迁移（2026-11-24T05:40+08:00）

## 1. 静态报告的可信例外（只有一种）

**只有冻结清单登记过的 `path + sha256` 才算历史**（`tests/fixtures/arch-history-45.json` 的 `entries` 与 `pre_gate`），
且这些条目**只用于回放与兼容判定，不用于放行**。

- 可信身份来源 = 清单本身（我签发、`capability_ref` 可核）；**不从报告自述的 `at` / `reviewer` / 缺栏推断**。
- AC-23 的 `reviews/RV-0007.json` 是**当前正例**，它必须走完整收据（束绑定、作答绑定、派发绑定），
  不享受任何历史豁免。
- 历史兼容只走"路径 + 原字节摘要"，清单外的一律按新规则判。

## 2. 派生视图：`check --view` **只输出字节，不写盘**

只读角色写盘是越权，你判断对。口径：

- `check --view` 把派生视图**输出到 stdout**，由操作员/督导重定向保存；**不许**在 `check` 里创建文件；
- 需要落盘时用既有写入口（发布路径），不新开"派生写入口"；
- AC-21 的判据是"删除后可重生成且逐字节一致"，用 stdout 两次比对即可证明，不需要写盘。

## 3. 收据与路径四补（R2 的四条全部采纳）

1. 报告必须绑定**本次提交的派发**（`dispatch_id` 与当前派发一致，否则拒）；
2. 第二轮及以后**不许删掉前报**来冒充 baseline（缺前报即拒，不降级）；
3. **不许**靠改 `run_report` 后缀跳过通道核验；
4. 两个入口都**拒绝 `reviews/` 子目录**（对称，不许一处允许一处拒绝）。

## 4. 旧消费者迁移授权（只改断言与路径）

允许改：

- `tests/test_review_channel.py`、`tests/test_code_bundle.py`、`tests/test_review_lenses.py`：
  把"新产物是 `.report.md` 并解析围栏"的断言改成**读单文件 JSON 报告**；
- `tests/test_arch_rubric.py:208`：冻结路径断言从 `reviews/RV-0007.json` 改指
  `tests/fixtures/arch-history/RV-0007.json`（字节与 sha256 不变）。

**不许**：恢复 Markdown 双写、改冻结摘要、放宽 AC 判据、改历史条目。

## 5. 你自评审的 8 项 P1

按 R2 判据全修，修完自评审必须 **0 P1**（P2 可留，逐条列）。额度：`review.py` ≤2102、`review_report.py` ≤400、
`codes.py` +185、`review_schema.py` 净 0、`submit.py` ≤800；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。

## 6. 签收要求

七步（C-01 红 + C-02…C-07 绿）+ AC-23 正负例 + 两入口结论对照 + 双跑逐字节一致 +
`review_schema` 净 0 + 自评审 0 P1，缺一不签。
