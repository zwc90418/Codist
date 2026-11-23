# 裁定十一：8 项 P1 的权威口径（2026-11-24T03:10+08:00）

你的独立评审判 `changes-required` 是对的：伪造前报能丢掉旧未结 P1、篡改 delta 哈希后 `check` 仍退 0，
这两条正是 M8 要防的"假通过"，**不修完不许签收**。下面把 8 项 P1 的权威口径一次定死，你按条实现。

## 1. 前报的权威输入（P1-2、P1-3、P1-4）

- **只接受仓库内持久化路径**：`--prior-review reviews/<RV-id>.json`。**不接受**调用方直接给 JSON 片段、
  不接受临时根外的路径、不接受非 `reviews/` 下的路径。
- `review run` 读该文件**字节**、算 sha256，把 `{path, sha256, round, dispatch_id}` 注入；
  报告里落 `input.prior = {path, sha256}`。
- **旧未结 finding 不得被擦除**：`review_lenses` 从**那个文件的字节**里取未结 finding（severity ≥ P1），
  新作答必须逐条给出处置（已修 / 仍存在 / 判为不成立 + 理由）；**没有处置的按"仍存在"处理并拒收**。
  作答里出现前报没有的 finding 不构成"处置"。
- **round 归属**：轮次按**同一 `dispatch_id`** 的 `review.requested` 条数 +1 派生。
  `dispatch_id` 与 delta 里声明的派发不一致 → `E_FIELD_OUT_OF_RANGE`。
- **P1-3（复用旧 finding id 绕过）**：「新 P1 落在未改动行」按**文件 + 行区间**判，**不按 finding id**。
  旧 id 复用不产生任何豁免。

## 2. 哈希绑定（P1-1、P2 的 delta 字节）

- **作答文件是评审输入材料**：`<log_dir>/lens-answer.json` 的 `{path, sha256, bytes_len}` 落进报告的
  `input.materials`，`check` 重新读该文件并比对；文件被改 → `E_REVIEW_RECORD_STALE`。
- **`delta_diff_sha256` 必须等于束里的 `diff_hash`**；**`prior_report_sha256` 必须等于前报文件字节的 sha256**。
  `check` 两条都重算，对不上即 stale。**任何一条对不上都不许 exit 0。**
- 题面里用的 diff 字节必须来自**同一份被哈希的束材料**（P2-3）：先读束、再用束里的绑定字节拼题面。

## 3. 轮次上限（P1-5）

上限检查与送审用的是**同一个数**：从 `agents_config.resolve` 的 `max_self_review_rounds` 读一次，
同一个变量既判上限又写进本次请求。**不许**两处各算一次。

## 4. 已知恒真/漏条件的处置（P1-6）

`code_facts` 里带的**已知缺陷清单**（prescreen 产出的 `known_defects[]`，含 id 与类型）必须被作答**逐条处置**：
作答省略某条、或只说"已核查"而不给文件+行 → 拒收。**不许**因为作答没提就当作不存在。

## 5. 只读通道（P1-7）

- **只允许被证明只读的组**：`review_channel` 探针结果里 `read_only` 能力为真才可用；
  探不出或为假 → 拒绝并给可执行 fix（"换只读组 / 关掉写权限后重试"），**不许**带着 `read_only=True`
  的意图把可写会话当成只读。
- 报告里记 `reviewer.channel = {provider, model, group_index}`；`check` 校验它与本次实际使用的组一致（P1-8），
  不一致即拒收（防"报告说探的是 A、实际送给 B"）。

## 6. 授权：迁移 `tests/test_agents_config.py:30` 的文件作答夹具

按裁定四同一口径：允许在该夹具建立处把"通道作答"从旧形态改成**文件作答**（写 `lens-answer.json`）；
只许改夹具与新增断言，不许删用例、不许放宽断言、不许改被测语义。回执列出改动的文件与行号。

## 7. 额度与门禁（不变）

`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0；
`channel_adapter.py`、`code_bundle.py` 不许改。自评审跑到 **pass / 0 findings** 再签收；
`arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。

## 8. 交付不变

六条 case（AC-18/c1–c5、AC-19）与六个方法名照旧；另外把上面 8 项 P1 各自的**成对反例**写进用例
（伪造前报被拒 / 篡改哈希被拒 / 复用 id 不豁免 / 跨派发轮次被拒 / 上限与送审同数 / 省略已知缺陷被拒 /
非只读组被拒 / 报告通道与实际不符被拒）。
