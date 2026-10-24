310,455
**不能收：有 4 条 p1 实现缺陷。** 标准路径上的“旧图通过／升版钉旧 PRD 被拒”成立，但索引滞后、坏里程碑输入、未验证收口事件和目录认领仍有漏洞。

审查 HEAD=`6a0959b`；已先读第 3 轮结论。全程只读，反例通过内存替换输入复现。12 条无需写盘的现有测试通过；没有运行会创建临时文件的全量测试，因此 **638 OK 仅核对了收据，未独立复跑**。工作区状态未变化。

以下是**本轮应修的实现缺陷**。

1. **p1：新增版本判断只认 registry，会误拒账本已确认的历史图。**  
   位置：[prd_revision.py:249](F:/codist/src/codist/prd_revision.py:249)，尤其第 257 行。  
   最小反例：真实账本确认 `DRW-0002@14`；内存中令图纸索引滞后到 rev13、最新 PRD 为 rev12。原图仍钉 rev11，`check_milestone` 报 `E_PRD_HASH_MISMATCH`。同一块经 `drawing._check_ledger_revision` 确认为历史已注册版本。  
   **改法：**先用已验证账本中的同 `(drawing_id, revision, drawing_hash)` 确认历史身份；已确认版本豁免“钉最新”。缓存最大 revision 不能承担这个权威。

2. **p1：未验证的账本行能冒充“已收口”，直接放开里程碑门。**  
   位置：[prd_revision.py:228](F:/codist/src/codist/prd_revision.py:228)；`Ledger.events()` 的读取保证见 [ledger_store.py:147](F:/codist/src/codist/ledger_store.py:147)。  
   最小反例只有一行：
   ```json
   {"seq":1,"type":"milestone.closed","payload":{"milestone_id":"M1"}}
   ```
   将它作为读取到的当前段，`early` 实际输出 `pass`、退出 0；`verified_events()` 对同一行拒绝：“封套字段不完整”。  
   **改法：**使用验证后的事件读取面，验证失败按无法确证收口拒绝。当前类型尚未登记，就不能把手写事件当合法收口证据。实际 `EVENT_TYPES` 定义在 `ledger_core.py`，不是 `ledger_codes.py`。

3. **p1：`plan.after` 缺失或类型错误会被当成“没有前置”。**  
   位置：[prd_revision.py:299](F:/codist/src/codist/prd_revision.py:299)，过滤函数第 86 行；加载器第 222 行也会丢弃非对象条目。  
   最小反例：在 `early` 的 M2 条目中，删除 `after`，或改成 `"M1"`、`[1,null]`，三种情况均实测 `pass/0`。  
   **改法：**读取 plan 时严格检查条目、唯一 ID、必填 `after`、字符串数组及引用存在性；错误应报拒绝，不能过滤后继续。

4. **p1：R1 目录修复没有完整兜住“覆盖别人的文件”；新增文件会提前放行。**  
   位置：[ownership.py:560](F:/codist/src/codist/ownership.py:560)、[ownership.py:744](F:/codist/src/codist/ownership.py:744)。  
   最小反例：T01 拥有模块 `alpha → src/codist/alpha.py`；T02 声明 `created: [{"path":"src/codist/","reason":"create subtree"}]`。结果：
   - `declaration_issues(..., blocks=[block], baseline=frozenset()) == []`
   - `owner_of(...,"src/codist/alpha.py")` 明确返回 T01
   - 对该路径的 `FileDiff(..., is_new=True)`，`judge_file(...) is None`

   `rstrip("/")` 后只检查目录自身，无法发现子文件属主；新增分支又先于全局属主检查。**已有文件**的 OWNERS 越权确实会被拒，不能据此证明新增文件安全。  
   **改法：**目录声明检查已知子路径的属主交集；新增路径在通用放行前也须经过全局属主和冲突检查。新增两条回归还缺“目录覆盖他人路径”的负例。

5. **p2：scan 把缺少判定材料报告成“不失效”。**  
   位置：[prd_revision.py:162](F:/codist/src/codist/prd_revision.py:162)、第 166、185 行。  
   对原本失效的 `stale` 夹具，以下内存变体均实测 `pass/0`：
   - 删除 `prd` 或 `scope`，或把它们改成数组；
   - 把 `prd.rev` 改成字符串 `"1"`；
   - 把 `scope.req_refs` 改成 `"REQ-42"` 或 `[42,null]`，同时令 `ac_refs=[]`。

   **改法：**在 scan 中严格验证它实际依赖的字段；缺失或类型错返回输入不可用／明确 finding。`drawing check` 会拒绝坏结构，降低了注册面的影响，但不能替 scan 的独立出口补证。

6. **p2：BOOTSTRAP 没有实现到期条件，并会豁免后续里程碑的前置。**  
   位置：[prd_revision.py:304](F:/codist/src/codist/prd_revision.py:304)；合同到期条件见 [DRW-0002.md:2214](F:/codist/drawings/DRW-0002.md:2214)。  
   最小反例：`DRW-0003@2` 属于 M3，M3 `after:["M2"]`，M2 未收口，仍实测 `pass/0`。即使 M1 已收口，当前条件也不会撤销豁免。  
   **改法：**将豁免限定为“M1 尚未收口、待满足前置仅为 M1”的引导场景。合同按 drawing ID 豁免，本身没有规定只能 rev1；应限制期限和前置范围，不能自行补一个 revision 限制。未知里程碑仍拒绝，最新 PRD 检查也仍会执行，这两点成立。

7. **p2：坏 UTF-8 registry 会逃出 0／2／3 出口，进程通常退 1。**  
   位置：[prd_revision.py:363](F:/codist/src/codist/prd_revision.py:363)。  
   最小反例：令 `prd/REGISTRY.json` 的读取抛出 `UnicodeDecodeError`，`main(["scan",...])` 实测直接抛异常。  
   **改法：**把编码错误统一转换为输入错误并退 3。

8. **p3：测试有空跑证明和错误的“已注册”前提。**  
   位置：[test_prd_revision.py:386](F:/codist/tests/test_prd_revision.py:386)、第 665、838 行。  
   - 第 386 行的历史产物测试没有写入任何图，随后 `stale_drawings(root)==[]` 是空枚举通过。
   - 第 665 行声称当前 rev2 已注册，夹具实际只登记 rev3。
   - 第 838 行从实现码表取 fix 当期望，只能证明输出格式一致。

   **改法：**补真实被扫描图；历史身份使用准确条目及账本确认；新增上述失败边界。没有发现 `skipTest`、条件提前返回或跳过装饰器；criterion／verify 两个变化分支都有测试。

**合同／需求级事项，登记 rev15，不算 worker 擅自偏离派工。**

- **p2：首版适用面仍需定稿。** [prd_revision.py:257](F:/codist/src/codist/prd_revision.py:257)、[PRD-0001.md:1405](F:/codist/prd/PRD-0001.md:1405)。AC-54 第四步明确测“旧图升 revision”，当前普通升版反例成立；首版不判不是该步骤的直接反例。但合同没有明确登记首版豁免，不能用“45 个夹具会红”代替授权。最小定稿方式：历史已确认版本豁免；其余新版本是否包括首版明确写入合同。第 1 条索引漏洞则应本轮修。

- **p2：“变更 REQ／AC”的字段投影未进入注册合同。** [prd_revision.py:69](F:/codist/src/codist/prd_revision.py:69)、[PRD-0001.md:544](F:/codist/prd/PRD-0001.md:544)。只交换两个 REQ 的 `acceptance` 归属，`changed_refs` 返回双空；改变 `origin` 或 `source_refs` 也一样。验收归属变化改变需求含义，应至少标记受影响 REQ；来源字段是否仅属不触发失效的元数据，需要 rev15 明定。保守改法是比较规范化后的完整 REQ／AC 内容，明确列出允许忽略的字段。

- **p2：符号与调用边漏登记成立。** [DRW-0002.md:2546](F:/codist/drawings/DRW-0002.md:2546) 点名 `changed_refs`，而 [第 2737 行](F:/codist/drawings/DRW-0002.md:2737) 未列；实现第 28、30、32 行引入的三条存储调用边未登记。rev15 补引用与 wiring；`authority_of` 不是写权，不能据此判本轮越权。

- **p2：930 行测试没有规模豁免。** [DRW-0002.md:765](F:/codist/drawings/DRW-0002.md:765)、[PRD-0001.md:419](F:/codist/prd/PRD-0001.md:419)。生产文件 372 行未超过 400；新测试 930 行超过限制，合同没有测试例外。rev15 应拆分或登记完整例外，不能只用生产文件合规作整体收据。现有 ceilings 检查仅验证正整数，不会检查实际文件长度。

其余验收核对结果：

| 项目 | 结论 |
|---|---|
| X-01／AC-54 | 标准版本对成立；未覆盖账本确认但索引滞后的情况 |
| X-02 | 真实仓库 scan 实测 `pass/0` |
| X-03 | stale 实测退出 2，并点名图及 REQ-42 |
| X-04／X-05 | 首行分别确为 `E_MILESTONE_NOT_READY`／`E_MILESTONE_UNKNOWN` |
| X-06 | close-bootstrap 实测 `pass/0`；换成 0004 后退 2 |
| X-07 | 两图 `--stage list` 均退 0；40 条测试只检查挂接，不能替代 full 注册 |
| X-08 | `milestones check` 实测退 0；不在这 40 条测试内 |

四份夹具各自带齐所需 PRD、registry、plan，结构检查均通过，没有借用真仓库输入。分别消除 stale／early／unknown 的目标条件后均转为 0；close-bootstrap 改 ID 后转为 2，说明反例彼此独立。

正常出口边界已确认：根目录或 PRD 输入缺失退 3，参数错误退 3，校验 findings 退 2，plan 缺失／坏 JSON 属于明确拒绝、退 2。scan 在禁止文件写入的审计钩子下完成，未触发写盘。

另有 **p3 覆盖边界**：[prd_revision.py:152](F:/codist/src/codist/prd_revision.py:152) 的 glob 若没有匹配图，扫描直接 `pass/0`，连 plan 都不会读取；非匹配名称和缺失的已登记图也不会通过 registry 补扫。这符合派工指定枚举方式，但 `pass` 不能证明注册图清单完整，rev15 应明确空扫描和覆盖范围的出口。

`make_root` 补复制 docs 的改动没有放宽校验或改断言，未发现遮蔽注册门禁问题；两条 ownership 回归使用字面预期，也不是自证断言，但不足以支持“逐文件完整兜住”的结论。

不能收；p1：历史图被索引滞后误拒、未验证事件冒充收口、坏 after 静默撤销前置、created 目录覆盖他人新增路径。
