P0=0 / P1=0 / P2=0。**P1-1 的四条（EP-09／EP-10／EP-03／EP-11）全部关闭。**但第 7 项的收口命令本次受只读环境限制，未取得实跑通过结果。

1. **EP-09：已关闭。**  
   当前只有 `ref{DRW-0001,25,EP-04}`，没有本图 `created_by` 或 `invoke`。最终 invoke 是：
   `{python} -m codist.plan --check [--root PATH]`。  
   `T01/C-02`、`T04/C-05`、`T10/C-02` 均为 `{python} -m codist.plan --check`，按现有可选参数解析规则可以解析到该入口。  
   证据：[引用声明](drawings/DRW-0002.md:989)、[源入口](drawings/DRW-0001.md:383)、步骤行 [1498](drawings/DRW-0002.md:1498)、[2700](drawings/DRW-0002.md:2700)、[4134](drawings/DRW-0002.md:4134)。

2. **EP-10：已关闭。**  
   同样只有 `ref{DRW-0001,25,EP-04}`，创建者从源入口读取，为 T04；上述三个步骤均能解析。**解析后的 invoke 与源入口逐字相同**。本地 `e2e.cmd` 不含可选段 `[--root PATH]`，因此不能说 e2e 与源 invoke 字面完全相同。  
   证据：[EP-10](drawings/DRW-0002.md:1007)、[可选参数解析规则](src/codist/drawing_selfproof.py:304)。

3. **EP-03：已关闭。**  
   `DRW-0003` 当前引用 `DRW-0001 rev25 EP-02`，没有本图创建者声明；源创建者是 T01，最终 invoke 为 `{python} -m codist.ledger verify --full [--root PATH]`。  
   证据：[引用声明](drawings/DRW-0003.md:300)、[源入口](drawings/DRW-0001.md:355)。实跑 `audit DRW-0003 --json`：**rev15、findings=0、退出码 0**。

4. **EP-11：已关闭。**  
   创建者现在从 **DRW-0004 rev4 EP-05** 读取，为 **T04**。该图声明了 CLI 模块 `milestones`，路径是 `src/codist/milestones.py`；T04 的 `authority_of` 包含 `milestones#main`，所以 EP-05 的本图创建声明成立。T05/C-11 原样执行其 e2e；与 rev3 比较，wiring 完全相同，仍为 7 条。  
   证据：[消费方引用](drawings/DRW-0002.md:1025)、[模块声明](drawings/DRW-0004.md:95)、[EP-05](drawings/DRW-0004.md:190)、[T04 权威声明](drawings/DRW-0004.md:597)、[C-11](drawings/DRW-0004.md:753)。  
   当前 DRW-0002 的 EP-11 **没有 `created_by`／`invoke` 残留**；第 890 行的 `created_by:"T05"` 属于 EP-02。旧 revision 中的历史声明仍保留。

5. **代签判据：已关闭，未发现剩余命中。**  
   已逐张实跑 `py -m codist.drawing audit <ID> --json`：

   | 图纸 | revision | findings／退出码 |
   |---|---:|---:|
   | DRW-0001 | 25 | 101／2 |
   | DRW-0002 | 24 | 0／0 |
   | DRW-0003 | 15 | 0／0 |
   | DRW-0004 | 4 | 0／0 |
   | DRW-0005 | 5 | 0／0 |
   | DRW-0007 | 3 | 0／0 |
   | DRW-0008 | 4 | 0／0 |
   | DRW-0009 | 2 | 0／0 |
   | DRW-0010 | 3 | 0／0 |

   九张图均无 `E_ENTRY_RELABELED`。另外将九张当前图的创建式入口与 **85 份已注册 revision 产物**交叉比较，满足题述“逐字同 invoke、无本图模块／接收、无本图 wiring”的候选数为 **0**。

6. **命令与覆盖判据：已关闭。**  
   逐字比较最终 invoke、源入口 e2e、引用入口 e2e、T05/C-08、T10/C-19、PRD rev17 AC-30／AC-62，共 **7 个字段，差异 0**，全部为：
   `{python} -m codist.milestones check`。  
   证据：[源入口](drawings/DRW-0004.md:193)、[引用 e2e](drawings/DRW-0002.md:1038)、[C-08](drawings/DRW-0002.md:2992)、[C-19](drawings/DRW-0002.md:4287)、[AC-30](prd/PRD-0001.md:1472)、[AC-62](prd/PRD-0001.md:1836)。  
   没有换成 `confirm`；本轮没有修改 `_covers`，其非 unittest 分支仍要求参数完全一致：[第 343 行](src/codist/drawing_selfproof.py:343)。

7. **账本与提交已核实；收口实跑验证未完成。**  
   `ledger verify --full` **退出码 0**；账本 **143 条**。本轮 Git 差异仅在尾部新增 5 行（`+139,5`），seq 108／134 原样保留；本轮新增 override **仅 139／141 两条**。seq 140／142 的产物 SHA-256 与事件 `json_hash` 相符。seq 143 与[收口投影](docs/closure/M2.json:1183)均记录 `26f17654…`。DRW-0001 未改动，仍是历史 101 条；其他八图 audit 无回归。

   **不能确认本次 `closure check` 返回 `ok:true、gaps:[]、event_digest_matches:true`。**实跑退出码为 1：它在 [closure.py:339](src/codist/closure.py:339) 创建临时文件时失败，报 `No usable temporary directory found`。[既有记录](docs/M2-EXECUTABILITY-DESIGN.md:544)记载三项通过，但不替代本次实跑。

   最终 `git log --oneline -3` 已看到：
   ```text
   0ebd9a0 M2 第 12 轮: DRW-0004 rev4 补 EP-05 / DRW-0002 rev24 引用它，关掉 EP-11
   fdbb42e M2 第 11 轮: 复核数字（registry 83 条，非 84）
   1b091df M2 第 11 轮报告与 blocked: P1-1 关 3/4，EP-11 待 operator
   ```

**仍未处置的 P0/P1：无。**剩余验证事项是由可写临时目录的执行环境复跑 `closure check --milestone M2 --json`；本次未绕过只读限制。执行校验时使用了真实 Python 3.12.9，并禁用字节码写入。