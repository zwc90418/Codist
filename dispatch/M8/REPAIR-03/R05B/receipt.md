# R05-B 收据（`receipt.md`）

## 1. 环境与 `agy` CLI 探测
命令：`where.exe agy; agy --version`
退出码：`0`
关键输出：
```text
C:\Users\cui\AppData\Local\agy\bin\agy.exe
1.5.16
```

## 2. `agy` stdin NDJSON 实验（结论：放弃 stdin，记债 `M9-AGY-STDIN`）
命令（两种消息形状，各 60s 超时）：
```text
agy --input-format stream-json --output-format stream-json --model gemini-3.8-flash-low --effort low --mode plan --sandbox --print-timeout 60s
```
- 形状 1：`{"type": "user", "message": {"role": "user", "content": "Reply with OK only."}}`
  - 退出码：`1`（4.1s）
  - 原始 stderr：`error: failed to start conversation: backend returned an empty conversation id`
  - 原始 stdout：`{"event":"result","result":{"conversation_id":"","status":"ERROR","response":"","error":"failed to start conversation: backend returned an empty conversation id","duration_seconds":0,"num_turns":0,"usage":{"input_tokens":0,"output_tokens":0,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":0},"finished_reason":"error"}}`
- 形状 2：`{"type": "user", "content": "Reply with OK only."}`
  - 退出码：`1`（4.8s）
  - 原始 stderr：`error: stream input message is missing the "event" field`
  - 原始 stdout：`{"event":"result","result":{"conversation_id":"bea3872a-a6b6-41f2-90c4-2708369ae49e","status":"ERROR","response":"","error":"stream input message is missing the \"event\" field","duration_seconds":0,"num_turns":0,"usage":{"input_tokens":0,"output_tokens":0,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":0},"finished_reason":"error"}}`

## 3. 证据命令（基于最终代码）
```powershell
$env:PYTHONPATH="F:\codist\src"
(Get-Content F:\codist\src\codist\channel_adapter.py).Count
py -X utf8 -m unittest tests.test_channel_adapter -q
py -X utf8 -m codist.doctor
py -X utf8 -m unittest discover -s tests -t . -q
```
逐条退出码与关键输出：
- 行数统计：`400`（`src/codist/channel_adapter.py` 400/400，净增 0）
- `py -X utf8 -m unittest tests.test_channel_adapter -q` → 退出码 `0`
  ```text
  Ran 8 tests in 3.157s

  OK
  ```
- `py -X utf8 -m codist.doctor` → 退出码 `0`
  ```text
  interpreter: ok (3.12.9)
  package: ok (0.1.0)
  repository: ok
  credentials: set
  host: ok (credentials: set)
  ```
- `py -X utf8 -m unittest discover -s tests -t . -q` → 退出码 `0`
  ```text
  Ran 3641 tests in 1503.155s

  OK (skipped=3)
  ```

## 4. 真机冒烟（`codist.channel_adapter.execute`，只读、`timeout_s=120`）
入参：
- `group = {"channel": "agy", "provider": "antigravity", "model": "gemini-3.8-flash-low", "effort": "low", "priority": 1, "project": "F:\\codist", "timeout_s": 120}`
- `request = ExecRequest("r05b-live-smoke-final", "Line 1: Final read-only channel_adapter live smoke test.\nLine 2: Do not edit any files or run any commands.\nLine 3: Return the JSON receipt with state succeeded.", log_dir, read_only=True)`

退出码：`0`
返回结果：
```text
RESULT: {'ok': True, 'terminal': 'succeeded', 'error': '', 'exit_code': 0, 'request_hash': '7be0194e73f8aaa8aeee68eeb0a24a72ac545146b7c7e3ba98cd26ac45175baa', 'receipt_hash': '418d07ee5b9ffffe86870067f1f61176dee5878aeb486fabdfcf407a37f617fa', 'session_terminal': 'succeeded'}
```
原始 stdout：
```json
{"event":"init","conversation_id":"669df70f-c489-4ba5-a8d5-c915771ba442","init":{"model":"gemini-3.8-flash-low","cwd":"F:\\codist","tools":["ask_custom_permission","ask_permission","ask_question","browser_click_element","browser_drag_pixel_to_pixel","browser_get_dom","browser_get_network_request","browser_input","browser_list_network_requests","browser_mouse_down","browser_mouse_up","browser_move_mouse","browser_press_key","browser_refresh_page","browser_resize_window","browser_scroll","browser_scroll_dom","browser_select_option","browser_subagent","call_mcp_tool","capture_browser_console_logs","capture_browser_screenshot","click_browser_pixel","command_status","define_subagent","delete_knowledge","execute_browser_javascript","find_by_name","finish","generate_image","grep_search","invoke_subagent","list_browser_pages","list_dir","list_permissions","list_plugin_accounts","list_resources","manage_inbox","manage_subagents","manage_task","multi_replace_file_content","notebook_edit","notebook_execution","open_browser_url","read_browser_page","read_resource","read_url_content","replace_file_content","run_command","run_workflow","schedule","search_marketplace","search_web","sed_file","send_command_input","send_message","view_file","wait","wait_5_seconds","write_to_file"],"permission_mode":"request-review","json_schema":{"additionalProperties":false,"properties":{"request_hash":{"const":"7be0194e73f8aaa8aeee68eeb0a24a72ac545146b7c7e3ba98cd26ac45175baa","type":"string"},"state":{"enum":["succeeded","failed"]}},"required":["request_hash","state"],"type":"object"},"expanded_commands":[{"name":"plan","type":"system"}]}}
{"event":"step_update","step_update":{"conversation_id":"669df70f-c489-4ba5-a8d5-c915771ba442","step_index":0,"state":"DONE","step_type":"user_input"}}
{"event":"step_update","step_update":{"conversation_id":"669df70f-c489-4ba5-a8d5-c915771ba442","step_index":1,"state":"DONE","step_type":"agent_response","text_delta":"{\"request_hash\":\"7be0194e73f8aaa8aeee68eeb0a24a72ac545146b7c7e3ba98cd26ac45175baa\",\"state\":\"succeeded\"}\n","duration_seconds":2.8226303,"usage":{"input_tokens":13846,"output_tokens":74,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":13920}}}
{"event":"step_update","step_update":{"conversation_id":"669df70f-c489-4ba5-a8d5-c915771ba442","step_index":2,"state":"DONE","step_type":"finish","duration_seconds":0.0157977}}
{"event":"result","result":{"conversation_id":"669df70f-c489-4ba5-a8d5-c915771ba442","status":"SUCCESS","response":"{\"request_hash\":\"7be0194e73f8aaa8aeee68eeb0a24a72ac545146b7c7e3ba98cd26ac45175baa\",\"state\":\"succeeded\"}\n","duration_seconds":2.8667839,"num_turns":1,"structured_output":{"request_hash":"7be0194e73f8aaa8aeee68eeb0a24a72ac545146b7c7e3ba98cd26ac45175baa","state":"succeeded"},"json_schema":{"additionalProperties":false,"properties":{"request_hash":{"const":"7be0194e73f8aaa8aeee68eeb0a24a72ac545146b7c7e3ba98cd26ac45175baa","type":"string"},"state":{"enum":["succeeded","failed"]}},"required":["request_hash","state"],"type":"object"},"usage":{"input_tokens":13846,"output_tokens":74,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":13920}}}
```
原始 stderr：（空）

## 5. Codex 只读自评审轨迹
命令：
```powershell
Get-Content -Raw -Encoding UTF8 F:\codist\dispatch\M8\REPAIR-03\R05B\review-task-r1.md | codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o F:\codist\dispatch\M8\REPAIR-03\R05B\codex-r1.md -
```
- R1：P0=0 / P1=3 / P2=2（结果 `error`/`status`、超长行、Windows 序列化边界、`stderr` 吞 OSError、恢复 `def execute`）
- R2：P0=0 / P1=2 / P2=1（外层 `is_error`/`denied_actions`、`RecursionError`、`os.name == "nt"` 平台范围）
- R3：P0=0 / P1=1 / P2=1（超限整数 `ValueError`、改用私有 `_AGY_WIN32`）
- R4：P0=0 / P1=1 / P2=0（截断 JSON 对象行）
- R5：P0=0 / P1=1 / P2=0（统一 `utf-8-sig` 解码防 BOM/UTF-16 绕过）
- R6：P0=0 / P1=1 / P2=0（裸 NUL 防无 BOM UTF-16BE）
- R7：P0=0 / P1=0 / P2=1（裸 NUL 优先于拒绝词）
- R8（终审落盘于 `codex-r1.md`，退出码 `0`）：**`VERDICT: PASS` — P0: 0 / P1: 0 / P2: 0**
