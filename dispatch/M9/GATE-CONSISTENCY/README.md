# M9 鏀跺彛闂ㄤ竴鑷存€т慨澶嶏紙2026-11-29锛岀潱瀵兼墜宸ユ柦宸ワ紝鎿嶄綔鍛樻巿鏉冿級

## 涓轰粈涔堝姩瀹?
`closure confirm --milestone M9` 閲嶆斁 15 鏉＄己鍙ｃ€傝ˉ浜?2 鏉′汉宸ヨ褰曘€佷慨浜?7 鏉℃祴璇曞洖褰掑悗锛屽墿 6 鏉?鍏ㄦ槸鍚屼竴褰㈢姸锛?*绾㈡帰閽堝綋骞存寜鍙楃悊闂ㄦ斁琛岋紝浠婂ぉ鎸夋敹鍙ｉ棬閲嶆斁琚垽绾?*銆?
astra 鍙瀹¤锛坄run/investigations/ASTRA-gate-audit/audit.md`锛夐€愭潯鏍歌繃璐︽湰锛岀粨璁轰笉鏄?鍏潯鍚岀被璇姤"锛?
| 浠诲姟 | 浜嬪疄锛堣处鏈級 | 澶勭疆 |
|---|---|---|
| 0031/T01銆?037/T01銆?046/T01銆?047/T04 | 鏈?`task.accepted`锛涚孩闂ㄦā鍧?*琚豢闂ㄥ懡浠よ鐩?*锛屽彧鏄懡浠や覆涓嶉€愬瓧鐩哥瓑 | 鎸夊師绾㈠懡浠や粖鏃ュ璺戜负 0锛岃ˉ鍚屽懡浠ょ豢鐏厤瀵?|
| 0044/T01 | 鍙湁 `drawing.validated`锛坰eq 1117锛夛紝浠庢湭鍙楃悊 | 鍚屼笂锛堣绾㈤棬鍛戒护浠婃棩涓?0锛夛紱鎵挎帴杈规湭鍏ヨ处鏈紝璁板€?|
| 0043/T01 | seq 1118 `task.skipped(kind=superseded, superseded_by=DRW-0046/T01)` | 鏁存潯浠诲姟鍑哄垪锛屼笉鍦ㄥ焦 |

## 鏀逛簡浠€涔堬紙鍒ゆ嵁涓€琛屾病鏀癸級

| 鏂囦欢 | 鏀瑰姩 |
|---|---|
| `src/codist/plan_inputs.py` | 鏂板 `read_replay_basis` / `apply_replay_basis`锛氳 `docs/closure/replay-basis/<M>.json`锛屾妸 `red_reverified` 缈昏瘧鎴愩€屽悓鍛戒护 + `expect_exit=0`銆嶇殑娉ㄥ叆椤癸紝鎶?`superseded` 鐨勪换鍔″嚭鍒?|
| `src/codist/closure.py` | `_l1_inputs` 鐨勮繑鍥炶鏀逛负 `plan_inputs.apply_replay_basis(tasks, root, milestone)`锛?*鍑€澧?0 琛?*锛岄伩寮€妫樿疆锛?|
| `docs/closure/replay-basis/M9.json` | 5 鏉?`red_reverified` + 1 鏉?`superseded`锛屾瘡鏉″甫杈撳嚭 sha256銆佸璺戞椂闂淬€乣capability_ref` |
| `tests/test_closure_replay_basis.py` | 11 鏉＄绾垮す鍏凤細娉ㄥ叆銆佸懡浠や笉绗︿笉娉ㄥ叆銆佺湡鍥炲綊浠嶇孩銆乣expect_code` 璐熶緥涓嶆斁杩囥€佸潖鏂囦欢 fail-closed銆佹浛浠ｄ换鍔″嚭鍒?|

鍏抽敭璁捐锛?*涓嶆柊澧?鏀捐鍒嗘敮"**銆傜孩杞豢浠嶈蛋 `closure_model` 鏃㈡湁鐨?`pair_id` 閫氶亾锛屾敞鍏ョ殑椤?id 鍙?`<闂?.basis`锛屾墍浠ュ湪璇佹嵁鎶曞奖涓庣孩杞豢琛岄噷閮界湅寰楄锛沗closure_model.py` 涓€涓瓧娌℃敼銆?
## 璇佹嵁

- 鎰忓浘瀹¤锛歚run/investigations/ASTRA-gate-audit/audit.md`锛坓pt-6.2-astra锛?47s锛?7138 B锛?- 鍥涙潯绾㈠懡浠や粖鏃ュ璺戯細`run/investigations/M9-red-reverify/*.out`锛堝叏閮?exit 0锛屽惈 sha256锛?- 浜哄伐璁板綍锛圓C-17/AC-45锛夛細`dispatch/M9/manual.jsonl`锛? 鏉?`verified`锛?- 妫樿疆锛歚codist.arch check` findings 0锛坄closure.py` 1438/1440銆乣plan_inputs.py` 涓嶅湪妫樿疆琛ㄥ唴锛?
## 杩樺墿浠€涔堝€猴紙杩?M10锛?
1. **鍙楃悊闂ㄤ笌鏀跺彛闂ㄥ彛寰勪粛涓嶄竴鑷?*锛氳繖娆￠潬浜哄伐绛剧讲鐨勪緷鎹枃浠跺厹搴曪紝娌℃湁鎶?鍙楃悊鏃剁殑瑙勫垯鐗堟湰"閽夎繘
   `task.accepted`銆俛stra 鐨?A 鍗曪紙`basis{policy_id,driving_rev,red_refs[]}`锛変粛鏄瑙ｃ€?2. **0044鈫?046 鎵挎帴杈规病鍏ヨ处鏈?*锛氬彧鍦ㄤ緷鎹枃浠堕噷鍐欎簡璇存槑锛岃处鏈噷缂?`task.skipped`銆?3. **璐熶緥缂栧啓鏈熻鍒?*锛氭妸"鏌愬浠剁幇鍦ㄧ孩"鍐欐垚 `expect_exit:1` 鐨勮礋渚嬶紝淇ソ鍗崇己鍙ｏ紙鏈 W-08 宸叉敼锛夈€?4. 鍏潯宸ュ叿鍙潬鎬х己闄凤紙TEMP 鍋囩孩銆丏ACL銆乧hen鏃?inflight銆乀LS 绛夛級瑙?HANDOFF銆?

## 第二轮（confirm 之后还剩 6 条）

`closure confirm` 跑到 15 → 6 条：红探针 6 条全消（5 条 `.basis`、0043/T01 出列），人工 AC 2 条已消。
剩下的 6 条是**真缺陷/数据陈旧**，不是门禁口径：

| 缺口 | 真实原因 | 修法 |
|---|---|---|
| DRW-0026/T03/C-06 | `review_debt._pending_text` 无条件 `read_text` 探测不存在的 `P2-DEBT.json.pending`，只读面被 `test_ledger_view` 的读取白名单判违规 | 先 `is_file()` 再读（+1 行，`review_debt.py` 1984/1988） |
| DRW-0032/C-06、0033/C-06、0035/C-06 | `tests/support.py` 的债务快照陈旧：仓库 68 → 76 条（M9 新图与 ARCH rev47/48 占位债） | 按现状重钉 `EXPECTED_DEBT_TOTAL` 与有序 `EXPECTED_DEBT_OUTSTANDING` |
| DRW-0031/T01/C-07 | 12 模块套件实测 **113.5s**，`EVIDENCE_TIMEOUT=120` 只剩 5% 余量，隔离副本里必超时（"无退出码"） | 120 → 300，并在注释里写明两条实测依据（行数不变，棘轮不破） |
| DRW-0034/T01/C-07 | 同批多模块套件，随上面三条一起转绿 | 无独立改动 |

这三处都不改断言口径：读取白名单不变、债务总数仍逐条精确、超时只是活性余量。
