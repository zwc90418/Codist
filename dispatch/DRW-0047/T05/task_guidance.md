# DRW-0047/T05 收尾：唤醒边回归（预算套件的评审桩缺身份 + 评审请求被外层 patch 劫持）

## 本班职责

上一轮把 `read_only` 的缺省修掉了，但预算套件仍红：同一个桩还缺 `request_id`，另有 duty-breaker 用例把评审请求一起劫走。本班只改共享夹具（`tests/test_supervisor_wake.py`）三处，不动任何断言、不动预算套件用例、不动门禁。

## 一、红项原文（当前工作树的实测）

`py -m unittest tests.test_supervisor_budget` 退出 1，1 条 failure + 2 条 error：

- 两条 error：`AttributeError: 'types.SimpleNamespace' object has no attribute 'request_id'`，栈顶在 `tests/test_supervisor_wake.py` 的 `request_host_review(dispatch_id, request.request_id, ...)`。触发点是 `tests/test_supervisor_budget.py` 里两处 `req_stub = SimpleNamespace(prompt=active.run.prompt, log_dir=active.run.run_dir)`；
- 一条 failure：`test_daemon_duty_breaker_pause_and_continue`。该用例用 `patch.object(channel_adapter, "execute", side_effect=lambda g, r: publish_for_current(...))` 把**所有**通道执行都接管了，评审请求也被它截走；`publish_for_current` 从 prompt 里找 `Dispatch ID: `，评审 prompt 没有这行 → `StopIteration` → 宿主桥把它记成 `E_INTERNAL`，message 就是 `StopIteration:`。

根因不是预算套件写错，是夹具在「请求身份」与「评审分流」两件事上假设了调用方一定给全字段、且假设没有外层 patch。

## 二、怎么修（三处，全在 `tests/test_supervisor_wake.py`）

1. `publish_fake_review` 的第一行保留：`if getattr(request, "read_only", False):` —— 缺只读位按 False。
2. `publish_fake_review` 末尾那行改成按「请求身份缺省按运行目录名派生」：

   ```python
   self.request_host_review(dispatch_id, getattr(request, "request_id", None) or request.log_dir.name, answer, round_number=1)
   ```

   `request_id` 就是 `ExecRequest.run_id`，而运行目录恒为 `run/workers/<run_id>`，桩给的就是 `log_dir=active.run.run_dir`，所以派生值与真实身份一致。
3. `enable_host_review` 里装的 in-process runner 自己接管评审请求的通道执行，外层 `execute` patch 就劫持不到了：

   ```python
   def enable_host_review(self):
       self._review_adapter = None
       def runner(argv, cwd):
           with patch.object(channel_adapter, "execute", side_effect=self._review_adapter.execute):
               return _in_process_review_runner(argv, cwd)
       self.enterContext(patch.object(
           review_channel.HostReview, "_DEFAULT_RUNNER", staticmethod(runner),
       ))
   ```

这三处已在影子树（仓库外的一份拷贝）里验证过：预算套件 15/15、唤醒套件 30/30 全绿。影子树不作为证据，也不许把它的任何文件搬进仓库。

## 三、硬边界

- 只动 `tests/test_supervisor_wake.py` 这三处；`tests/test_supervisor_budget.py` 只许被跑，用例内容一个字不改（桩缺字段不是桩的错，是夹具该容忍）；
- 既有断言一条不删、不放宽，既有用例一条不删；不要用 `try/except` 把 `StopIteration` 吞掉；
- 不改 `src/codist/` 下任何文件，尤其 `supervisor.py` 与 `supervisor_wake.py`；
- 不做 Git 写操作，不改账本、图纸、评审记录、队列或注册确认；
- 不改门禁判据、码表，也不改任何与收口相关的规则。

## 四、门禁与证据

- C-01（绿）：`py -m unittest tests.test_supervisor_budget` 退出 0，15 条全绿；
- C-02（绿）：`py -m unittest tests.test_supervisor_wake` 退出 0，30 条全绿；
- C-03（绿）：按图纸 C-03 登记的完整命令与参数跑 `codist.arch check`，退出 0、findings 为空。

证据落本任务目录的 `run` 下；每个门禁行首列只写门禁编号，同一行恰好一个证据文件、一个退出码、一个 sha256。

## 五、写 code bundle 时注意（上一轮踩过）

`code-bundle.json` 的 `code_facts.arch_check.output` 与 `code_facts.tests.gates[].output` 请写成**任务目录下的稳定证据路径**（例如 `dispatch/DRW-0047/T05/run/C-01.out`），不要写成按 run id 分层的 worker 运行目录路径。写成后者时，评审会按老 run 认 worker 通道，判不出独立性，验收会被 `E_CAPABILITY` 拒。`files`、`diff_hash`、`changed`、`declared` 与源码绑定必须与工作树逐字节对得上。

## 六、评审与收尾

自评审走宿主桥、第 1 轮；评审落地后再写 `report.md` 与 `receipt.md`，引用本轮回执与报告 sha256，然后发布 `ready_to_accept`。若报告打不开（宿主评审产物的 DACL 有时受限），用桥回执字段记账即可，findings 分类留给督导验收复核；不要凭猜写结论。

## 七、沙箱里跑门禁的两个坑（前两轮都栽在这里）

1. **`%TEMP%` 写不进去**：codex 的 `workspace-write` 沙箱只放开 `--cd` 目录，用例往 `%TEMP%` 写配置会被拒，
   表现是 `tests.test_supervisor_budget` 里两条用例报 `E_INTERNAL`（agents.json 写不进去）
   ——**这不是代码错**。

   **别把临时目录指到仓内**（上一版 guidance 的 `run\tmp` 是错的，2026-11-29 实测）：把 `TEMP/TMP` 指到
   `run\tmp` 会让 `tests.test_supervisor_budget` **挂死**——用例自己的临时工程落在仓内，
   `agents_config.project_root` 往上找就找到真实仓，`supervisor.main(["wait"])` 于是等真实仓的唤醒包、永不返回。
   正确做法是指到**仓外且可写**的位置：

   ```powershell
   $tmp = Join-Path $env:LOCALAPPDATA 'codist-worker-tmp'
   New-Item -ItemType Directory -Force $tmp | Out-Null
   $env:TEMP = $tmp
   $env:TMP  = $tmp
   ```

   然后再跑 C-01/C-02/C-03。命令字符串不要改，只改环境变量。**若沙箱连仓外可写目录都不允许**：
   C-01 由宿主（沙箱外的一次干净运行）执行并落证据，worker 不要为了让门禁变绿去改用例。
2. **解释器**：用 `py -X utf8`（3.12，带 tzdata）。别用裸 `python`：PATH 上的那个是 uv 的 3.13，
   没有 tzdata，会在 `ZoneInfo("Asia/Shanghai")` 上直接崩。

## 只读引用

- tests/test_supervisor_wake.py
- tests/test_supervisor_budget.py
- src/codist/review_channel.py
- src/codist/supervisor.py
