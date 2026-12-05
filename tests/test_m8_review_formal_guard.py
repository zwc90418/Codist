"""Offline coverage for strict legacy validation in the formal review run."""

import hashlib
import json
from pathlib import Path
from unittest import mock

from codist import review, review_channel
from codist.code_registry import KNOWN_REJECT_CODES
from tests import test_review_channel as fixtures


class FormalGuard(fixtures._TempFixture):
    def _prd_args(self, root):
        return {
            "known_codes": KNOWN_REJECT_CODES,
            "root": str(root),
            "type": "prd",
            "artifact": fixtures.PRD_ARTIFACT,
            "artifact_hash": hashlib.sha256(Path(fixtures.PRD_ARTIFACT).read_bytes()).hexdigest(),
        }

    def _run_prd(self, root):
        candidate = fixtures._document_candidate(root, "prd")
        return fixtures._call_document(root, "prd", candidate)

    def test_direct_probe_accepts_same_legacy_config_that_formal_run_rejects(self):
        root = self.copy_fixture("reuse-config")
        self.isolated_agents(root, {"prd": [fixtures._agent_group("agents-prd")]})
        path = root / review_channel.CONFIG_NAME
        config = json.loads(path.read_bytes())
        del config["channels"][0]["timeout_s"]
        fixtures._write_json(path, config)

        with mock.patch.object(review_channel, "TRANSPORT", return_value={"ok": True}) as transport:
            direct = review_channel.probe(**self._prd_args(root))
            self.assertTrue(direct["ok"], direct)
            self.assertEqual(direct["payload"]["actual_group"]["model"], "fake-1")
            self.assertEqual(direct["payload"]["config_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            transport.assert_called_once()
            transport.reset_mock()
            with (
                mock.patch.object(review_channel, "_read_json", wraps=review_channel._read_json) as read,
                mock.patch.object(review_channel, "reuse", wraps=review_channel.reuse) as reuse,
                mock.patch.object(review, "_run_report", wraps=review._run_report) as report,
            ):
                exit_code, output, error = self._run_prd(root)

        self.assertEqual(exit_code, 2, (output, error))
        self.assertTrue(error.startswith("E_FIELD_MISSING: /channel/reuse:"), error)
        finding, = json.loads(output)
        self.assertEqual((finding["code"], finding["path"]), ("E_FIELD_MISSING", "/channel/reuse"))
        self.assertIn("/channels/0/timeout_s", finding["message"])
        transport.assert_called_once()
        self.assertNotIn(review_channel.REUSE_NAME, [call.args[0].name for call in read.call_args_list])
        reuse.assert_not_called()
        report.assert_not_called()
        self.assertFalse(fixtures._reports(root))

    def test_formal_run_accepts_valid_legacy_and_grouped_prd_agents(self):
        for legacy, expected_model in ((True, "fake-1"), (False, "agents-prd")):
            with self.subTest(legacy=legacy):
                root = self.copy_fixture("reuse-config")
                self.isolated_agents(root, {"prd": [fixtures._agent_group(expected_model)]})
                if not legacy:
                    (root / review_channel.CONFIG_NAME).unlink()
                self.assertEqual(review_channel.legacy_config_present(root), legacy)
                with mock.patch.object(review_channel, "TRANSPORT", return_value={"ok": True}) as transport:
                    refusal = self._run_prd(root)
                transport.assert_called_once()
                self.assertFalse(fixtures._reports(root))
                report, = fixtures._document_failures(root)
                candidate = root / "prd" / Path(fixtures.PRD_ARTIFACT).name
                self.assert_fake_document_refused(refusal, report, root, candidate, "prd")
                self.assertEqual(fixtures._report_channel(report)["probe"]["actual_group"]["model"], expected_model)

    def test_non_code_reuse_reads_no_config_or_declaration(self):
        root = self.copy_fixture("reuse-config")
        prd = self._prd_args(root)
        with mock.patch.object(review_channel, "_read_json", wraps=review_channel._read_json) as read:
            result = review_channel.reuse(**prd)
        read.assert_not_called()
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["payload"], {"type": "prd"})
