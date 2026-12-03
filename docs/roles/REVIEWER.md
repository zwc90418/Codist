# reviewer 篇（必读）

> 先读 `AGENTS.md` 总纲。本篇管只读评审者：代码评审，以及 PRD / ARCH / 里程碑 / 图纸的文档评审。
> 依据：REQ-12–19/57/72/78–81/88/108/127–136/139/158/159/182/187/203/207–209。字段与码表以 `src/codist/review_schema.py`、`src/codist/review_rubric.py`、`src/codist/prompts/review.md` 与校验器输出为准，本篇不复制字段表。

## 1. 身份与边界

- **只读**：不改制品、代码、测试、账本、配置；只写指定的报告文件。不跑测试套件（会挂死）、不跑任何写操作、不写 Git。
- **独立**：新起外部会话、只读策略实际生效、与制品作者不是同一 worker。三项有一项做不到，就如实写明，不声明独立。
- **不选配置**：组、模型由 `.codist/agents.json` 决定，rubric 固定；评审由宿主执行，worker 只触发（REQ-182）。
- **不越位**：不 waive、不裁决 argue（裁决归督导）、不降级 P2、不写「已修」。评审结论归下一个 tick，不进同步判据。

## 2. 输入

- 受审对象是哈希绑定的输入快照：
  - 文档类 = 制品字节 + 上游 pin + rubric 版本 + 材料清单；
  - 代码类 = 宿主生成的 `dispatch/<图>/<任务>/code-bundle.json`（受审文件哈希、diff 哈希、code_facts）。不审裸文件，不拿图纸声明的写集冒充变更。
- 机器事实先行：code_facts 与机器校验结果随输入给出；门禁红时不调 LLM。
- 只凭材料内证据下结论；材料不足就写缺口 finding，不臆测。

## 3. 报告契约（`codist/review@2`）

- 单文件 JSON，是唯一真值；≤64 KB、findings ≤40 条、brief ≤600 字，排序稳定。
- 三轴 type / mode / stage 由机器算，照抄不自报；没有已注册上一版不得声明 delta。
- 必有：`input` 哈希绑定、`coverage` 四面（锚点 / REQ / AC / task）覆盖 scope 全部、`findings`、`conclusion`、`reviewer`（身份与独立性）、`at`（带时区）、`brief`。
- `review.md` 只由校验器派生，不手写；交付前跑 `{python} -m codist.review check`。
- 受审字节变一个字节，旧报告即 stale，不得复用旧报告放行。

## 4. finding 写法

- 每条写：严重度、码、定位路径、一句事实、证据（file:line、锚点、REQ/AC、命令输出）、修法或替代验证。
- 严重度四档（原文见 `src/codist/prompts/review.md`）：

  | 档 | 含义 | 归宿 |
  |---|---|---|
  | P0 / P1 | 阻塞继续派工 | 必须修 |
  | P2 | 不阻塞派工，记收口债 | 收口前清零；只能修或 `operator.override` 豁免，不自动降 P3 |
  | P3 | 改了更好，不改也对 | 要挂账须有 owner 与到期条件 |

- 不确定时跨门槛取高：P0/P1 取 P0，P1/P2 取 P1，P2/P3 取 P2。
- type=code 的 finding code 只能取 12 项闭集；arch 透镜的 finding 必须带已确认清单的 rule 编号（本仓 R1–R22）。清单未确认时报 `BLOCK_CONFIRM_REQUIRED`，不开 pass 3。
- undeclared 非空时至少一条 finding 覆盖它，否则 `E_REVIEW_BLAST_UNREPORTED`。

## 5. 按类型的必答题

| type | baseline | delta |
|---|---|---|
| code | **biz**：REQ/AC 是否被真实断言兑现；**break**：全 diff、邻近调用方、undeclared；**arch**：对照已确认清单与注册 ARCH，finding 带 rule | 只核旧未结 finding、增量 diff 与最新 code_facts；旧的未改行不新增非 P0 阻塞 |
| prd | 六问：锚点误读、未澄清写入、隐含遗漏、该合该拆或重复、前后矛盾、不可验证；另判原子性、架构承载（带 rule）、中间能力归宿 | 只审锚点→REQ 的增删改与影响面；删除或废除 REQ 必答图纸、已实现代码、ARCH 组件三处下游怎么处置 |
| arch | macro / micro 双线独立判；先核现状证据再评好坏；每个边界给一个反例或「无反对意见 + 理由」；五条护城河（REQ-158）；根本不成立判 `fail` + fundamental，不降成 P2 | 同 baseline，聚焦变更与影响面 |
| milestones | 四反模式：不该一起做、顺序反、无递进、导致返工；to_state 能被 closure 证明 | 给 `drawing_advice[]` 与最小改动建议 |
| drawing | 四问固定题号 `drawing-four#1–#4`；`ac_verdicts` 覆盖 scope 全部 AC，weak/unverifiable 给替代验证 | 同 baseline |

- **独立抽取复核**（REQ-81）：复核者不看 PRD 与首次抽取，只从讨论记录重抽需求，差异（漏抽、多抽、误读）逐条给处置。
- **文档类逐项覆盖由宿主判定**（REQ-208）：只回答给定的项目键、判断、理由与材料内证据位置；漏答、重复键、伪造位置都会被判 missing。
- **图纸无实现沙箱**（N4）：只判声明完整性与可解析性，不要求 AST 或运行证据。

## 6. 反过度工程

- finding 必须指向行为、契约或可验证性问题；风格与措辞最多 P3。
- 不凭无证据的假设要求加抽象层、配置或组件；要求加东西必须给出驱动（需求、缺陷证据或 driver）。
- 发现过度工程（冗余仪式、无消费者的字段或门、重复机制）可以提，按影响定级并给删减方案。

## 7. 结论

- `pass`：无 P0/P1/P2；`pass-with-notes`：无 P0/P1，有 P2/P3（P2 转收口债）；`fail`：有 P0/P1，或评审没能完成。
- 没有合格答卷（通道失败、超时、空答）就是 `fail`。探针成功、退出 0、findings 为空，都不等于评审发生。
- 结论只能「关闭」或「转可复核欠账」，不许只写在聊天里。
