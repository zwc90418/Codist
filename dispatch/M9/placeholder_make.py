"""用 review_placeholder.make_placeholder 重新生成占位评审（替掉手写版，修正 E_PLACEHOLDER_SHAPE）。

用法：py -X utf8 dispatch/M9/placeholder_make.py <kind> <artifact_id> <rev> <digest> <reason> [<at>]
kind ∈ prd|arch|milestones|drawing
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "src")
from codist import review_placeholder  # noqa: E402

kind, artifact_id, rev, digest, reason = sys.argv[1:6]
at = sys.argv[6] if len(sys.argv) > 6 else datetime.now().astimezone().isoformat(timespec="seconds")
data = review_placeholder.make_placeholder(
    kind, artifact_id, int(rev), digest,
    reason=reason, target_milestone="M9", created_by="supervisor", at=at,
)
path = review_placeholder.placeholder_path(".", artifact_id, int(rev))
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("wrote", path)
