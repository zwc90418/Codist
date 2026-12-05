{
  "verdict": "fail",
  "findings": [
    {
      "id": "R1-1",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "REQ-172「无信封死补、活不重派」；AC-198/c3、c4",
      "locus": "src/codist/supervisor_reconcile.py:355",
      "message": "只有元数据、PID 和探测器齐全且探测返回真时才保留在途；其他情况一律补 dispatch.reconciled。因此缺少 PID 时，即便子进程仍活着，也会在未探测的情况下永久结清。生产派发写入的 dispatch.started 只有 dispatch_id 和 prompt_sha256；测试则手工创建了 inflight 文件。",
      "fix": "区分已死、存活、未知三种观测。只在明确探测到已死时结清；缺少 PID 或无法确认时保留在途。补一个无 PID 且探测器未被调用的冷启动用例，断言账本字节不变。"
    },
    {
      "id": "R1-2",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 expected X-01；AC-198/c2",
      "locus": "src/codist/supervisor_loop.py:333",
      "message": "恢复端只读取 run/supervisor/inflight/<dispatch_id>.json，再到项目的 run/inbox 查找信封；没有映射就猜 run_id 等于派发 ID。实际 worker 在 src/codist/worker.py:195 独立生成 UUID，默认向 .codist/runs/<UUID>/inbox 发布信封。现有生产路径没有写入恢复端所读的映射。结果是完整信封已落盘，重启仍会漏掉它；绿色用例显式指定了收件目录或手写了映射。",
      "fix": "让派发端持久记录可恢复的 dispatch_id、run_id 与信箱位置，双方读取同一份关联，不靠文件名猜测。用实际生产者的目录和命名验证补记及二次重启幂等；如需改动额外写集，先申请授权。"
    },
    {
      "id": "R1-3",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 expected X-01、X-04；W-04「不伪造 dispatch.ended」",
      "locus": "src/codist/supervisor_reconcile.py:347",
      "message": "服务传入的 envelopes 以 dispatch_id 为键，域层却又用 run_id 在同一字典中回退查找，并用快照自己的 run_id 校验自己。例如派发 A 的 run_id 为 b、自己的信封缺失，另一派发 b 有 run_id 为 c 的完整信封：A 会取到 b 的快照，校验 c 等于 c 后，把同一信封同时用于两笔 ended。",
      "fix": "只按当前 dispatch_id 取已关联的快照；以当前孤儿独立确定的预期 run_id 校验信封，不用快照自证。增加两个派发标识交叉的用例，断言缺信封的一方绝不借用另一方的信封。"
    },
    {
      "id": "R1-4",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 expected X-02、done_when.fail「封存差异补丁快照」；AC-198/c3",
      "locus": "src/codist/supervisor_loop.py:304",
      "message": "默认快照用 git diff HEAD，遗漏未跟踪的新文件，也不生成可还原的二进制补丁；Git 失败或超时又被转换成与干净工作树相同的空字节。第 339 行因此可以跳过封存，随后照常写 reconciled。特别是 worker 只新建一个源文件时，该文件仍在工作树里，但没有任何快照可交接。现有测试直接注入 expected_diff，绕过了这个实现。",
      "fix": "区分采集失败和确认无差异；以只读方式覆盖已暂存、未暂存和未跟踪的工作文件，并保留二进制内容。存在差异时先确认快照落盘，再结清。用仅含未跟踪文件的临时仓库和采集失败用例验证默认路径。"
    },
    {
      "id": "R1-5",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 expected X-01「无损补记」；AC-198/c2",
      "locus": "src/codist/supervisor_loop.py:342",
      "message": "补写 ended 统一使用重启时刻，信封中的 duration_s 只校验、不用于恢复耗时。现有 c2 夹具本身就是反例：10:00:01 启动，信封声明 12.5 秒，补记为 10:01:00；现有消费者 worker_runtime.py:136 会读出 59 秒。若更晚重启，原本成功的短任务还会被 round_budget 判为超时。",
      "fix": "区分终态发生时刻与督导观察时刻，按可信终态事实恢复 ended 的时间语义，把重启时刻留作对账审计。让 c2 通过现有 round_budget 消费补记事件，验证延迟重启不改变耗时或超时判定。"
    },
    {
      "id": "R1-6",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 expected X-04；W-04「E_TYPE_MISMATCH、不破坏账本链」",
      "locus": "src/codist/supervisor_reconcile.py:172",
      "message": "JSON 中以转义形式写入的孤立代理码位（例如 suggested_action 为 \"\\ud800\"）能通过字符串检查和 payload 形状校验，却不能由账本编码为 UTF-8。异常到逐条 append 计算哈希时才发生，且不是 E_TYPE_MISMATCH；若这是第二个孤儿，第一个孤儿已写入，违反坏信封整批零落账。",
      "fix": "在计划阶段、任何补丁或账本写入之前，按账本的规范 UTF-8 编码预检所有待写 payload，将不可编码的信封报为 E_TYPE_MISMATCH。增加第一份正常、第二份含孤立代理码位的用例，比对账本和 HEAD 前后字节。"
    },
    {
      "id": "R1-7",
      "severity": "P2",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 must_not「所有 IO 须由 supervisor_loop 传入纯数据」及 done_when.fail 的 domain IO 禁令",
      "locus": "src/codist/supervisor_reconcile.py:355",
      "message": "域层虽未导入 service，却在 plan 内执行 is_pid_alive 回调；生产回调实际调用 OpenProcess/GetExitCodeProcess 或 os.kill。相同的事件、元数据和信封快照可因调用瞬间的进程状态而产生不同计划，并非纯数据判定。只拦截 builtins.open 的纯度测试没有覆盖这一点。",
      "fix": "在持锁的 supervisor_loop 中执行可注入的进程探测，将每个孤儿的存活、已死或未知结果作为数据传入 plan。域层不接收也不执行系统探测回调。"
    }
  ],
  "summary": "不通过：P0=0，P1=6，P2=1，P3=0。仅做只读审查，未修改文件、未运行测试。五文件按题列顺序为 363/397/976/439/991 行，生产文件行数及类成员预算未见超限。10/10 份收据的 SHA-256 与 gates.log 一致：01 为缺少 ended 的 AssertionError（exit=1，非 ImportError）；02–10 均记 exit=0，09 记录 15 项通过，10 输出两条 W_ARCH 告警。c1 持锁后对账、c5 空转零账及遥测、c6 混合账本 verify --full 与删 HEAD 后 L1/L2 重建均有对应证据；reconciled 的闭集、能力、前置和不扣 attempts/退避逻辑已接入，DISPATCH_OUTCOMES 未改。c2 仅证明约定夹具下的补记和重启幂等；c3 未证明真实差异已封存；c4 未覆盖 PID 未知；W-04 对常见坏信封有效，但多孤儿零落账仍有反例。"
}