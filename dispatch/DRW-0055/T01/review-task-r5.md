# 独立复审：DRW-0055 / T01 / revision 1（r5，容量收敛）

你是只读复审者。不要改任何文件、不要跑完整测试套件。只读源码、测试与回执。

## 背景

r4 评审判：**P1-1 pass**（正式阶段严格校验、直调兼容、非 code 零读盘、分组 agents 跑通），唯一 fail 是容量——`review.py` HEAD 2090 → 2096，`arch check` 报 `E_ARCH_RATCHET_GROWTH`。r4 题面里的"≤2014"是我算错的数字（我当时用错基线），不是交付的问题。

r5（`report-r5.md`）的任务是：**保留全部行为，把 `review.py` 压回净增 0**。

我的复核：`review.py` 工作树与 `git show HEAD:` 均为 **2090 行**（Python `splitlines`，CRLF=0）；`arch check` 已**不再**列 `review.py`，仍只有原有三条（`channel_adapter` 450→475、`supervisor_judge` 506→706、`worker` 457→464）；`tests.test_m8_review_formal_guard + test_worker_contract + test_review_channel + test_agents_config + test_review_run_path = 239 项 OK（1 skip）`；`drawing check --stage list` pass。

## 你要判的三件事

1. **净增 0 是真的吗**：用你自己的计数法核 `review.py` 工作树 vs `git show HEAD:src/codist/review.py`，确认 2090→2090；确认 `arch check` 不含 `review.py`。
2. **压缩有没有改行为**：把 r5 的每一处等价压缩与 HEAD 对照，逐条判断语义是否相同（尤其：错误码、拒绝顺序、`probe`/`reuse` 的调用次序、报告构建时机、非 code 零读盘、直调探针的 `allow_probe_defaults`）。**重点看新加的严格校验那几行有没有被压缩进别的分支**（例如被合并进 `reuse` 的早返回，导致顺序变化）。
3. **有没有"删代码换容量"**：有没有整段删除、把 `if` 改成 `assert`、把显式拒绝改成默认通过、删日志/告警、删异常分支；`tests/` 下四个既有测试文件是否一字未改；`review_channel.py`(1402/1940)、`agents_config.py`(387) 是否未动。

## 输出

结论先行：**accept / accept-with-notes / reject**；三件事逐条 `pass|fail` + 文件:行 + 反例；列 P0/P1/P2，没有就写"P0/P1/P2 全清零"。不要修改任何文件。
