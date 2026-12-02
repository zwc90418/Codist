import unittest
from unittest.mock import patch

from codist import doctor
from tests import test_m10_preflight as preflight_tests
from tests import test_worker_entry as entry


class Margin(unittest.TestCase):
    def _modified_preflight(self):
        fixture = preflight_tests.Preflight()
        self.addCleanup(fixture.doCleanups)
        modified = fixture.arch_path
        created = "src/codist/new_thing.py"
        document = entry.WorkerEntry.document

        def declare_modified(worker_fixture, relative, fence, block):
            if relative == entry.DRAWING_DOC:
                declarations = block["tasks"][0]["declarations"]
                declarations["created"].remove({"path": modified})
                declarations["created"].append({"path": created})
                declarations["modified"] = [{"path": modified}]
            return document(worker_fixture, relative, fence, block)

        with patch.object(entry.WorkerEntry, "document", declare_modified):
            fixture.setUp()
        return fixture, modified, created

    def test_write_set_margin_rejects_missing_modified_source(self):
        fixture, modified, created = self._modified_preflight()
        report = doctor.preflight(fixture.root, "worker", now=entry.NOW)
        self.assertIs(report["ok"], False, report)
        (failure,) = [check for check in report["checks"] if not check["ok"]]
        self.assertEqual((failure["id"], failure["code"]), ("write-set-margin", "E_FIELD_OUT_OF_RANGE"))
        self.assertIn(modified, failure["detail"])
        self.assertNotIn(created, failure["detail"])
        self.assertEqual(failure["fix"], "声明的 modified 源文件不存在，请先核对写集或把文件补回")

        fixture.fixture.put(modified, "pass\n" * 100)
        report = doctor.preflight(fixture.root, "worker", now=entry.NOW)
        self.assertIs(report["ok"], True, report)

    def test_write_set_margin_names_unreadable_modified_source(self):
        fixture, modified, _ = self._modified_preflight()
        source = fixture.root / modified
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b"\xff\xfe\x00")

        report = doctor.preflight(fixture.root, "worker", now=entry.NOW)
        self.assertIs(report["ok"], False, report)
        (failure,) = [check for check in report["checks"] if not check["ok"]]
        self.assertEqual((failure["id"], failure["code"]), ("write-set-margin", "E_FIELD_OUT_OF_RANGE"))
        self.assertIn(modified, failure["detail"])
