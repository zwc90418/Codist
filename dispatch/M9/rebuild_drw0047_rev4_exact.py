"""DRW-0047 rev4 -> rev5锛氭柊澧?T04 淇?T02 璇勫鐣欎笅鐨?F-07锛堟浛鎹㈠寘鏀舵嵁閲嶈瘯锛夈€?
F-07锛圥2 / ARCH_LAYER_VIOLATION / supervisor.py:117锛夛細鏇挎崲鍖呭啓鎴愬悗鑻ユ敹鎹病鍐欐垚锛岄噸璇曟棦涓嶈鏂板寘宸叉姇閫掞紝
涔熶笉鑳藉啀鐢ㄦ棫鍖呰韩浠芥浛鎹㈠畠銆傝瘎瀹＄粰鐨勬柟鍚戯細鎸夌鐩樺寘鎽樿銆乥lock_id銆乼arget 涓庢浛鎹㈣韩浠芥牳瀵规寔涔呭寲鎰忓浘锛?鍖归厤灏辫ˉ浜よ纾佺洏鍖呯殑鏀舵嵁锛屼笉瑕佹眰閲嶅缓鍖呭瓧鑺傜浉绛夈€?
T04 鐨勫睘涓绘槸鏂板姞鎺ョ嚎 W-08 鐨?`supervisor#_wake_receipt`锛孴02 鐨勫０鏄庝笌鍥涗釜灞炰富涓€瀛椾笉鍔ㄣ€?"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(r"F:\codist")
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

NOW = datetime.fromisoformat("2026-11-29T12:06:16+08:00")
AT = NOW.isoformat()
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
REV, OF = 4, 3

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
assert match
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]

tasks = {task["task_id"]: task for task in block["tasks"]}
t02 = tasks["T02"]

t04 = {
    "task_id": "T04",
    "title": "鍞ら啋鍖呮浛鎹㈡敹鎹殑閲嶈瘯鍙洖鏀讹細鎸夌鐩樺寘鎽樿鏍稿鎸佷箙鍖栨剰鍥惧苟琛ヤ氦鏀舵嵁",
    "kind": "fix-only",
    "depends_on": ["T02"],
    "order_reason": (
        "T02 楠屾敹鏃惰瘎瀹＄暀涓?F-07锛圥2锛宻upervisor.py:117锛夛細鏇挎崲鍖呭啓鎴愬悗鑻ユ渶缁堟敹鎹病鍐欐垚锛?
        "閲嶈瘯鏃笉鑳芥妸鏂板寘璁や綔宸叉姇閫掞紝涔熶笉鑳藉啀鐢ㄦ棫鍖呰韩浠芥浛鎹㈠畠锛屾仮澶嶈矾寰勭洿鎺ユ姤 conflict銆?
        "F-07 鐨勪慨娉曡鍔ㄦ敹鎹牳瀵规潯浠讹紝鑰?T02 宸查獙鏀躲€佹暣鍧楀喕缁擄紙鏀瑰畠浼氳鍒?E_AMEND_DROPS_ACCEPTED锛夛紝"
        "鎵€浠ュ彟寮€鏈换鍔℃壙鎺ワ細鍙敼鏀舵嵁鏍稿杩欎竴澶勫苟琛ヤ竴鏉＄浜岀瑪鍐欏叆澶辫触鐨勭敤渚嬶紝涓嶅姩 T02 宸查獙鐨勫叾瀹冨垎鏀€?
    ),
    "prerequisite": list(t02["prerequisite"]),
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-14",
            "assert": (
                "鏇挎崲鍖呭凡钀界洏鑰屾渶缁堟敹鎹湭鍐欐垚鏃剁殑閲嶈瘯锛屾寜纾佺洏鍖呮憳瑕併€乥lock_id銆乼arget 涓庢浛鎹㈣韩浠芥牳瀵规寔涔呭寲鎰忓浘锛?
                "鍖归厤灏辫ˉ浜よ纾佺洏鍖呯殑鏀舵嵁锛屼笉瑕佹眰閲嶅缓鍖呭瓧鑺傜浉绛夛紝涔熶笉鍐嶄互 unrelated wake_packet 鎶?conflict銆?
            ),
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-13",
            "assert": (
                "鏂板绗簩绗斿啓鍏ュけ璐ュ悗鎭㈠鐨勭敤渚嬶紝鍏堢孩鍚庣豢锛涙棦鏈夋柇瑷€涓€鏉′笉鍒犮€佷笉鏀惧锛?
                "鍘熸湁銆岀涓€绗斿啓鍏ュけ璐ャ€嶇殑鐢ㄤ緥淇濇寔鍘熸牱銆?
            ),
        },
        {
            "id": "X-03",
            "kind": "machine",
            "run": "C-15",
            "assert": (
                "codist.arch check 鐨?findings 涓虹┖锛堟棤 E_ARCH_RATCHET*锛夛紱supervisor.py 鈮?00 琛屼笖鏈换鍔″噣澧?鈮?銆?
            ),
        },
    ],
    "must_not": [
        "涓嶅緱鏀瑰敜閱掍笌棰勬涓や釜绂佸啓妯″潡",
        "涓嶅緱鍒犻櫎鎴栧急鍖栨棦鏈夋柇瑷€锛屽彧璁告柊澧炵敤渚?,
        "涓嶅緱璁?supervisor.py 瓒呰繃 400 琛岋紝鍑€澧炲繀椤?鈮?",
        "涓嶅緱鏀硅处鏈€佸浘绾搞€佽瘎瀹¤褰曟垨闃熷垪鐘舵€?,
        "涓嶅緱鎵ц浠讳綍 Git 鍐欐搷浣?,
    ],
    "deliverables": [
        {
            "id": "D-01",
            "kind": "artifact",
            "name": "src/codist/supervisor.py",
            "shape": "鏇挎崲鍖呴噸璇曟寜纾佺洏鍖呮憳瑕?block_id+target+鏇挎崲韬唤鏍稿鎰忓浘骞惰ˉ浜ゆ敹鎹紱鍑€澧?鈮?锛?00 琛屼互鍐?,
            "infrastructure": {
                "owner": "supervisor",
                "reason": "鏃㈡湁鍞ら啋鎶曢€掓ā鍧楋紱鍙浛鎹㈡敹鎹牳瀵规潯浠讹紝涓嶆柊澧炲紑鍏?,
            },
            "req_refs": ["REQ-174", "REQ-175", "REQ-178", "REQ-180", "REQ-181"],
        },
        {
            "id": "D-02",
            "kind": "artifact",
            "name": "tests/test_supervisor_wake.py",
            "shape": "杩藉姞绗簩绗斿啓鍏ュけ璐ュ悗鎭㈠鐨勭敤渚嬶紱鏃㈡湁鐢ㄤ緥涓庢柇瑷€涓€鏉′笉鍒?,
            "infrastructure": {"owner": "T04", "reason": "鏃㈡湁鍥炲綊濂椾欢锛涘彧鏂板鐢ㄤ緥"},
            "req_refs": ["REQ-174", "REQ-175", "REQ-178", "REQ-180", "REQ-181"],
        },
    ],
    "done_when": {
        "evidence": ["C-13", "C-14", "C-15"],
        "fail": [
            "鏇挎崲鍖呴噸璇曚粛鎶?conflict锛屾垨浠嶈姹傞噸寤哄寘瀛楄妭鐩哥瓑",
            "鏂板鐢ㄤ緥娌¤兘鍏堢孩锛屾垨鍒犳敼鏃㈡湁鏂█",
            "supervisor.py 瓒呰繃 400 琛屻€佸噣澧?>0锛屾垨 arch findings 闈炵┖",
        ],
    },
    "traces": json.loads(json.dumps(t02["traces"])),
    "touches": [],
    "declarations": {
        "authority_of": ["supervisor#_publish_wake"],
        "owners": [],
        "writes": [],
        "created": [],
        "modified": [
            {"path": "src/codist/supervisor.py", "reason": "T04锛氭浛鎹㈠寘閲嶈瘯鎸夌鐩樺寘鎽樿涓庢浛鎹㈣韩浠芥牳瀵规剰鍥撅紝鍖归厤鍗宠ˉ浜ゆ敹鎹?},
            {"path": "tests/test_supervisor_wake.py", "reason": "T04 杩藉姞绗簩绗斿啓鍏ュけ璐ュ悗鎭㈠鐨勭敤渚?},
        ],
        "contracts": [{"name": "codist/drawing@7", "version": "7", "breaking": False}],
        "time": json.loads(json.dumps(t02["declarations"]["time"])),
        "determinism": json.loads(json.dumps(t02["declarations"]["determinism"])),
        "error_taxonomy": list(t02["declarations"]["error_taxonomy"]),
    },
    "steps": [
        {
            "n": 1,
            "intent": "red",
            "do": (
                "鍦?`tests/test_supervisor_wake.py` 鍙柊澧炰竴鏉＄敤渚嬶細鏇挎崲鍖?blk1鈫抌lk2 鏃惰绗簩绗斿啓鍏ワ紙鏀舵嵁锛夊け璐ワ紝"
                "闅忓悗鍦ㄥ悓涓€娆℃仮澶嶈矾寰勪笂閲嶈瘯锛涙柇瑷€閲嶈瘯鑳借鍑虹鐩樹笂鐨勬柊鍖呭苟琛ヤ氦鏀舵嵁锛岃€屼笉鏄姤 conflict銆?
                "绾㈣瘉钀芥湰浠诲姟鐩綍鐨?`run/C-13.out`锛涙姤鍛婇偅涓€琛岄鍒楀彧鍐欓棬绂佺紪鍙凤紝鍚岃鎭板ソ涓€涓瘉鎹枃浠躲€佷竴涓€€鍑虹爜銆佷竴涓?sha256銆?
            ),
            "expect": (
                "C-13 閫€鍑?1锛欵P-02锛堢粡 W-03 杩欎竴鏉¤竟锛変笅鏂板鐢ㄤ緥 "
                "test_replace_wake_receipt_recovered_after_partial_write 澶辫触锛屽け璐ヤ俊鎭偣鍚?self.assert 鏂█銆?
            ),
            "run": {
                "id": "C-13",
                "cmd": "{python} -m unittest tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_next tests.test_supervisor_wake",
                "expect_exit": 1,
            },
        },
        {
            "n": 2,
            "intent": "green",
            "do": (
                "鏀?`src/codist/supervisor.py` 鐨勬敹鎹牳瀵癸細鎶娿€屽寘瀛楄妭閫愬瓧鐩哥瓑銆嶆崲鎴愭寜纾佺洏鍖呮憳瑕併€乥lock_id銆乼arget 涓?
                "鏇挎崲韬唤鏍稿鎸佷箙鍖栨剰鍥撅紝鍖归厤灏辩洿鎺ヨˉ浜よ纾佺洏鍖呯殑鏀舵嵁銆傚彧鍔ㄨ繖涓€澶勬潯浠讹紝鍑€澧?鈮?銆?
            ),
            "expect": "C-14 閫€鍑?0锛氬敜閱掑浠跺叏缁匡紝鏂板鐢ㄤ緥杞豢锛屾棦鏈夌敤渚嬮浂鏀瑰姩锛汚C-200/c1銆丄C-200/c2銆丄C-200/c3銆丄C-200/c4銆丄C-204/c1銆丄C-204/c2銆丄C-204/c3銆丄C-204/c4銆丄C-204/c5 涓?AC-206/c1銆丄C-206/c2銆丄C-206/c3銆丄C-206/c4 鐨勬棦鏈夌敤渚嬪叏缁裤€?,
            "run": {"id": "C-14", "cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0},
        },
        {
            "n": 3,
            "intent": "green",
            "do": "璺?ARCH 闂ㄤ笌琛屾暟锛歚{python} -m codist.arch check arch/ARCH-0001.md --root . --json` findings 蹇呴』涓虹┖锛涙牳瀵?supervisor.py 鈮?00 琛屼笖鍑€澧?鈮?銆?,
            "expect": "C-15 閫€鍑?0锛歛rch findings 涓虹┖锛宻upervisor.py 涓嶈秴 400 琛屼笖鍑€澧?鈮?锛汚C-207/c1銆丄C-207/c2銆丄C-207/c3銆丄C-207/c4 涓?AC-201/c1銆丄C-201/c2銆丄C-201/c3銆丄C-201/c4銆丄C-201/c5 鍏ㄧ豢銆?,
            "run": {"id": "C-15", "cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json", "expect_exit": 0},
        },
    ],
}

block["revision"] = REV
block["tasks"] = block["tasks"] + [t04]
for entrypoint in block["architecture"]["entrypoints"]:
    if entrypoint.get("id") == "EP-02":
        entrypoint["resolution_by"] = ["T04"]
block["architecture"]["wiring"].append({
    "id": "W-08",
    "from": "entrypoint:EP-02",
    "to": "supervisor#_wake_receipt",
    "negative_case": (
        "鍚屼竴鏉″懡浠?shared-by-design锛氭敹鎹牳瀵逛笌鍞ら啋鎶曢€掑悓灞?EP-02 鐨勫敜閱掕竟銆傝嫢鏇挎崲鍖呭啓鎴愬悗鏀舵嵁缂哄け鐨勯噸璇曚粛鎸?
        "鍖呭瓧鑺傞€愬瓧鐩哥瓑鍒ゅ畾銆佹垨浠嶄互 unrelated wake_packet 鎶?conflict锛屾湰杈硅礋渚嬪繀椤讳粛绾€?
    ),
    "e2e": {"cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0},
    "negative": {"cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
})
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
draft = root / "dispatch/M9/DRAW-0047-rev4/DRW-0047.rev4.exact.md"
draft.parent.mkdir(parents=True, exist_ok=True)
draft.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("revision", block["revision"], "hash", block["confirmation"]["drawing_hash"])
print("tasks", [t["task_id"] for t in block["tasks"]])
print("T02 authority", t02["declarations"]["authority_of"])

placeholder = root / "reviews/DRW-0047.rev4.placeholder.json"
placeholder.write_text(
    json.dumps(
        make_placeholder(
            "drawing", "DRW-0047", REV, block["confirmation"]["drawing_hash"],
            reason="rev5锛氭柊澧?T04 鎵挎帴 F-07锛堟浛鎹㈠寘鏀舵嵁閲嶈瘯锛夛紝灞炰富涓烘柊鎺ョ嚎 W-08 鐨?supervisor#_wake_receipt",
            target_milestone="M9", created_by="supervisor", at=AT,
        ),
        ensure_ascii=False, indent=2,
    ),
    encoding="utf-8", newline="\n",
)
dry = root / "dispatch/DRW-0047/dry-run.md"
lines = dry.read_text(encoding="utf-8").split("\n")
lines[0] = f"drawing_hash: {block['confirmation']['drawing_hash']}"
lines[1] = f"at: {AT}"
dry.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("placeholder + dry-run synced; AT", AT)

