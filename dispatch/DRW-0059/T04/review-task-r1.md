# 代码评审：DRW-0059 rev2 / T04「宿主准入凭证与生产桥单次调用接缝」（Round 1）

你是独立只读代码评审者（gpt-6.2-astra，read-only 沙盒，**不要运行测试套件、不要写盘**，只读代码、图纸、PRD 与测试并输出评审结论）。

## 评审对象（本任务唯一写集）

1. src/codist/supervisor_bundle_state.py（新建/续写，service 层，≤400 行）：宿主独占的首次准入凭证、材料键、单轮调用 claim。
2. src/codist/supervisor_bundle.py（修改，硬顶 400 行）。
3. src/codist/supervisor_wake.py（修改，400 行，净增 ≤0，仅薄挂接）。
4. 	ests/test_supervisor_bundle_state.py（新建，离线测试）。
5. 	ests/test_supervisor_bundle.py（只允许保留/调整实现耦合断言，三条业务断言不得删除）。

## 权威对照（只读）

- drawings/DRW-0059.md 的 T04 块：C-12…C-17、D-11…D-14、must_not、done_when。
- dispatch/M10/investigation-supervisor-bundle.md：唯一设计依据，尤其是第 3 节“材料键 / 首次绑定 / 重建与调用权”和第 44–51 行“T01 立刻可执行的修改清单”。
- prd/PRD-0001.md 的 REQ-203 / AC-229 / AC-230 原文。
- rch/ARCH-0001.md rev69：supervisor_bundle 为 existing，supervisor_bundle_state 为 planned。

## 重点审查清单

按 P0/P1/P2/P3 逐条核查，每条给 ile:line 与可执行修法：

1. **可信根与权限边界**：首次准入凭证是否只由宿主写？worker / 门禁子进程能否读密钥、删首绑、替换目录或回滚整套状态？缺首绑/回滚时是否 fail-closed，而不是当第一次？
2. **材料键完整性**：是否绑定派工前基线、受审快照（排序路径 + 前后哈希 + 长度 + 模式）、diff 原始字节、图纸 pin、门禁实际输入（.codist/agents.json、账本 head 等）？旧请求是否先于“无变更”判定？还原/漂移是否统一 E_REVIEW_RECORD_STALE 且零通道调用？
3. **共用单轮 claim**：生产桥 _wrapped_run 与独立入口 handle_request 是否共用同一持久 claim？同轮换请求字节是否能第二次调用？崩溃后结果未知是否禁止自动重派？冷启动是否按受管处理？
4. **门禁输入/输出隔离**：门禁是否在只读副本上执行、输出另放？清单是否最后提交点？发布前新增路径能否到达消费者？
5. **防假绿**：退出 0 但 uto-denied / 
equired the "command" permission、空输出、只改自报字段是否都被判失败？有没有用 mock 判定代替真实 code_bundle.verify_bundle / 
eview.main / start_dispatch？
6. **写集与行数**：是否禁改 
eview*.py / closure*.py / drawing*.py / worker.py / channel_adapter.py / process_tree.py / code_bundle.py？supervisor_bundle.py ≤400、supervisor_wake.py 净增 ≤0、supervisor_bundle_state.py ≤400？测试是否真实覆盖 6 条固定入口？
7. **测试充分性**：6 条测试是否对应 C-12…C-17 的业务断言，而不是只证明私有实现细节？是否覆盖错 dispatch/run、缺 producer、首绑回滚、同 diff 不同基线/pin、真实桥重启、门禁输入只读六个负例？

## 输出格式

1. erdict: pass 或 erdict: fail（存在任何 P0/P1/P2 即 fail）。
2. P0=N P1=N P2=N P3=N。
3. 按严重度列 finding（id、severity、file:line、问题、修法）；某级为 0 写 0。
4. 若认为某条只能靠“部署环境权限”证明，明确写“静态不可证”，不要用代码形状冒充已证。
