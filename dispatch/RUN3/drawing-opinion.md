# DRW-0001 rev1 独立施工意见

结论：**fail**。当前不能据此直接施工。list门禁通过，证明了该门实现的结构/声明检查；它没有证明跨任务接口已收敛、运行环境能从空项目建立，或负例确实走到所声称的调用边。未运行产品验收；以下均为文档与工具合同对照，不伪称已复现运行故障。未来派工终审及开工条件不在本轮授权范围，本意见不构成开工许可。

对象：PRD-0001 rev1（904eaeffd5a32218e237fad250a3e69dbc14facb4a50adfbc8393e9e593e34a9），ARCH-0001 rev1（39d18d9818d2f71309194debf892a85f85d882ea29acb83a48593f67bbb134a3），DRW-0001 rev1（cea39b7bad987459dfcdad32f039f390de373704c3dc08d81d614d273386b15c），已确认计划M1。完整发现及建议归责在 [评审JSON](../reviews/PRD-0001.rev1.review.json)。

已有的结构基础成立：7任务DAG唯一根T01，T07为最后集成任务且依赖前六项；10条REQ、14条AC、28个cases逐条映射。整AC认领无重复，cases的原命令和expect_exit出现在认领任务steps/evidence中。交付文件路径均有created覆盖，证据命令用{python} -m。冻结@6无task.scope字段，正文范围表与modules/authority/created并用，不以缺少不支持字段挑错。负case的unittest自身退出0是正确方向，其内部应断言产品拒绝。

| 任务 | 切分意见 | 施工前需明确的问题 |
| --- | --- | --- |
| T01 纯合同 | 规范化与事件核验可先行，但还承担全部28个未来验收方法 | 包安装到T06才有；EventEnvelope payload、函数签名、UUIDv7真实provider未定；只执行自己6个cases不证明其余未来合同正确（RV-09/10/11） |
| T02 fold | 纯回放边界合理，不能读文件 | 输入/输出状态形状及错误未定义；声明却复制物理锁/快照事务与新EventEnvelope，须逐任务改真（RV-10/17） |
| T03 分段 | 唯一读面和读验分离合理 | read_events对缺段/重名/乱序的返回与校验责任要明确；rotation原语与T04事务接口未定（RV-10） |
| T04 writer | 锁外核验证据、锁内CAS与提交的方向合理 | StorePort协议及真实锁库生产、故障窗口和注册内容/索引回建接口欠具体；通用内容事务可在M1完成，不要求提前实现M3整套CLI（RV-10/11/18） |
| T05 usecases | 自有端口避免service依赖io，方向合理 | StoreProtocol/StorePort名称不一致且无签名；可信角色/grant输入从哪里来未定义，actor标签不构成授权（RV-10） |
| T06 组合根 | 薄CLI与注入在此合适 | 最小安装骨架应先于T01测试；组合根注入与service实际调用不能由CLI直连store的扇出图替代（RV-09/14） |
| T07 集成 | 隔离git与四工作区合理 | FixtureSetup方法调用落在T01属主文件却未明确生产；e2e退出码不足以证明每条内部边（RV-13/15/16） |

阻塞施工的具体问题：

- **RV-09 安装顺序**：T01用标准unittest运行src布局目标，pyproject.toml与src/codist/__init__.py由T06才生产，未列先行安装或等价可核环境步骤。同名冻结工具可污染导入。应在首次测试前生产最小安装环境，并断言导入路径来自本项目；不能把ImportError当有效red，也不能借tool/src假绿。
- **RV-10 接口与授权**：deliverables.shape多为“任务标题；见expected与steps”，没有足够的函数/协议、请求/响应、异常码和状态形状。StorePort、EventEnvelope及内容快照/索引边界需先定。--actor validator必须配可信身份/能力上下文，须指定其生产者，不能让CLI自报角色获得系统事实写权。
- **RV-11 复用一致性**：ARCH选uuid6与portalocker，最低运行时3.12；图纸写标准库uuid和通用OS锁而没有真实provider/依赖锁定交付。3.12标准库不能生成UUIDv7。注入时间随机源可以是正确测试设计，但没有替代真实生产源的交付责任。应明确保持选型或走正式变更，不能推定已经自造或已经复用。
- **RV-12 规模冲突**：REQ-48默认类15成员，本图ceilings.type_members=20；已读材料未见授权调参。16–20成员是假绿的明确文档反例。恢复默认或补有来源的正式调整。
- **RV-13 setup生产**：T07步骤2调用tests.acceptance.test_ledger.FixtureSetup.test_prepare_cli；文件归T01，T01只明确写28个ContractTests方法，T07没有该文件写权。应明确由T01生产setup方法，或改用T07自有模块。created覆盖“文件”不等于覆盖“被命令点名的方法”。
- **RV-14 接线拓扑**：W-02为main→usecases.submit，W-09却是main→store.commit，W-20为submit→StorePort，没有Port→store实现绑定边。四入口共main，BFS能共同触达四个动作，并不证明某一命令实际沿该路径调用。应画真实注入及调用链，再核各入口resolution_by；不能仅追求静态BFS顺序一致。
- **RV-15 逐边负例**：W-13至W-16都用worker-direct越权输入；权限检查早拒后，后面的event/canonical/portability根本可能不执行。W-18无轮转能力输入可能不到rotation原语，W-19损坏流可能在fold前拒绝。每边需“前置合法、目标处非法”的输入，并有目标实际参与的证据，或撤该边/判据会使测试失效的变异证明。
- **RV-16 证据可判性**：泛称“断言真实副作用”不足以定具体结果。需写清期望事件数/seq/head、前后原字节、索引/快照保留与错误码。拒绝入口只给exit2且无expect_code时，按REQ-67只能算判退出码，不能称已验码；red的目标断言及原因匹配也需明确。语义评审不应被记录形状或runner退出0替代。
- **RV-17 声明真伪**：纯合同/纯fold仍复制同一物理事务、OS锁及EventEnvelope新类型，不能作为实际机制声明。逐任务按touches给真实实现或有理由na，引用已有类型而不是处处声称新建。

RV-18为需澄清的跨阶段完整性问题：REQ-72要求不可清理的注册正文及事件提交点前后恢复、索引重建。M1完全可以提供通用内容事务而不提前实现ARCH注册CLI；图纸目前只有底层顺序说明，没有足够接口和逐窗口断言证明这条REQ被完整验证。应明确其通用切片，若实际只覆盖子集则正式调整计划或显式AC延期，不能悄悄缩掉case。

“看着绿但不算过”的反例评估：

| 反例 | 是否成立 | 需要的拒绝依据 |
| --- | --- | --- |
| 全部skip的unittest仍退出0 | 成立为可行威胁；未运行本项目测试 | 实际执行与skip收据及政策；不能仅exit0 |
| 缺测试/导入失败产生exit1，被当red | 成立为可行威胁；图纸文字已禁止但未给具体匹配 | 先可收集，再证明失败来自目标断言，匹配原因 |
| argparse用法错误exit2被当产品业务拒绝 | 成立为可行威胁 | stderr首行目标code、相应输入确实进入产品路径、非法请求无副作用 |
| 同一worker越权负例替所有内部边作证 | 当前证据推理不成立 | 逐边可达且特异的输入/断言，撤目标判据测试应失败 |
| 模块文件已声明，但FixtureSetup方法没有生产者 | 当前方法合同缺口成立 | 方法明确生产及收集/运行证明，不能只证明.py存在 |
| 临时项目CLI成功，实际运行冻结工具 | 成立为可行威胁 | 包来源与真实src主路径核验，拒tool/stub替代 |
| 16–20成员类满足图纸ceilings | 文档反例明确成立 | 与PRD15一致，或有正式调参事实 |
| test_arch只验存储顺序就称完整注册内容合同已验 | 证据不足；不推定必须先做M3 | 通用内容事务接口及所有相关故障窗口证据 |

图中fail文字所举“零测试/skip/ImportError、无真实副作用”方向正确；当前只是承诺，不能声称反例已经被机器拦住。没有执行产品测试，也没有将这些推理当成已发生的漏洞。

图纸还继承RV-06规则确认、RV-07中间能力生产索引、RV-08注册前评审历史债。未知接口/机制选择需要作者提出，并由有权者按decision.py写gap/options/decision/owner/revisit；此评审不替作者写批准、不更改机器块或签名。

门禁原始结果：

1. `codist drawing check drawings/DRW-0001.md --stage list` → **0**，stdout `pass`。留档：[gate-drawing-list.json](../reviews/gate-drawing-list.json)。
2. `codist next` → **0**，建议dispatch DRW-0001/T01，同时写T01缺task.completed/task.accepted；这是路由状态，非本次终审通过。留档：[gate-next.json](../reviews/gate-next.json)。

报告落盘后再运行上述两个命令，均退出0、输出不变，留档见 reviews/gate-drawing-list-after-review.json 与 reviews/gate-next-after-review.json。

本轮调用数 / 非零数：**4 / 0**，返回E_*码0条。未读取run/gates.log，统计不包含作者历史调用。报告中的预计合同拒绝码是阅读代码所得预测，未调用内部验证器，不是门禁输出，更没有连续撞码三次。

未解决项：**18个去重根因组（RV-01至RV-18）**；候选、能力行、差异和本意见引用同一ID不重复计数。建议先补安装/真实依赖、接口与授权上下文、setup生产者，修正规模及接线，再补逐边与假绿证据合同，提交正式升版后复审。建议归责和期限仅在评审JSON中记录为待接受提案，无批准效力。
