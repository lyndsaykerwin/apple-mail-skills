"""
Unit tests for the most important contract in the Apple Mail Skills toolkit:

    The `priority` field (and any other triage-internal metadata) MUST NEVER
    leak into an outgoing email.

WHY THIS MATTERS (in plain English):
    The triage skill tags each inbox message with a priority label like "high"
    or "noise" so the morning summary can sort the inbox for the user's eyes.
    Those labels are for THEM -- never for the people who emailed them. If a
    drafting skill ever pastes "[HIGH]" into a subject line because the LLM
    happened to see a `priority: high` field sitting in the record it was
    handed, that is a user-visible failure: the recipient sees an internal
    classification, and the toolkit's credibility is gone.

    The defense is a helper called `strip_internal_fields` that removes the
    `priority` key plus anything starting with an underscore (like `_meta` or
    `_profile`) BEFORE a record is handed to any drafting context. This file
    proves the helper works, AND proves a separate test would catch a
    developer who forgot to call it.

The tests are split into three groups:

  1. Direct helper tests -- prove `strip_internal_fields` itself behaves.
  2. The big integration test -- proves a realistic record, run through the
     helper and then formatted into a fake drafting prompt, contains NO trace
     of the priority value or any internal field name.
  3. A negative test -- runs the same flow WITHOUT the helper and asserts the
     forbidden strings DO appear. This is what proves the integration test
     would actually catch a regression instead of trivially passing.
"""

import copy
import unittest

# TODO: replace with import from skills/<skill>/scripts/common.py once
# Agent A's stripped skills land. For now we import from a local shim so
# this test suite can run in parallel with Agent A's work.
from tests._shim_common import strip_internal_fields


# ---------------------------------------------------------------------------
# Group 1: Direct helper tests
# ---------------------------------------------------------------------------

class StripInternalFieldsDirectTests(unittest.TestCase):
    """Tests that pin down the contract of `strip_internal_fields` itself."""

    def test_strip_removes_priority_key(self):
        """The literal key `priority` must be removed from the output."""
        record = {"subject": "Quick question", "priority": "high"}
        result = strip_internal_fields(record)
        self.assertNotIn("priority", result)
        # Sanity: the non-internal key survived.
        self.assertEqual(result.get("subject"), "Quick question")

    def test_strip_removes_underscore_prefixed_keys(self):
        """Any key starting with `_` is internal metadata and must be removed."""
        record = {
            "subject": "Re: intro",
            "_meta": {"received_at": "2026-05-18T09:00:00Z"},
            "_profile": {"voice": "concise"},
            "_internal": "anything",
        }
        result = strip_internal_fields(record)
        # All underscore-prefixed keys are gone.
        self.assertNotIn("_meta", result)
        self.assertNotIn("_profile", result)
        self.assertNotIn("_internal", result)
        # The normal key is kept.
        self.assertIn("subject", result)

    def test_strip_preserves_normal_keys(self):
        """Keys a recipient might legitimately see (subject, from, body) stay."""
        record = {
            "subject": "Coffee next week?",
            "from": "sam@example.com",
            "body": "Are you free Tuesday morning?",
        }
        result = strip_internal_fields(record)
        self.assertEqual(result, record)
        # And specifically each key survives.
        self.assertIn("subject", result)
        self.assertIn("from", result)
        self.assertIn("body", result)

    def test_strip_handles_non_dict_input(self):
        """Strings, None, and lists pass through unchanged so callers can't crash it."""
        # A string input -- returned as-is.
        self.assertEqual(strip_internal_fields("just a string"), "just a string")
        # None -- returned as-is.
        self.assertIsNone(strip_internal_fields(None))
        # A list of records -- returned as-is (helper is per-record, not per-list).
        sample_list = [{"priority": "high"}, {"priority": "low"}]
        self.assertEqual(strip_internal_fields(sample_list), sample_list)

    def test_strip_does_not_mutate_input(self):
        """The original record must be unchanged after calling the helper.

        This matters because the triage skill keeps the priority field for
        its OWN summary even while handing a stripped copy to the drafting
        skill. If the helper mutated the input, the triage summary would
        silently lose its priority labels.
        """
        original = {
            "subject": "Quick question",
            "priority": "high",
            "_meta": {"received_at": "2026-05-18T09:00:00Z"},
        }
        snapshot = copy.deepcopy(original)
        _ = strip_internal_fields(original)
        self.assertEqual(original, snapshot)

    def test_strip_handles_empty_dict(self):
        """An empty dict in -> empty dict out, no exceptions."""
        self.assertEqual(strip_internal_fields({}), {})

    def test_strip_with_only_internal_fields(self):
        """A record that is ENTIRELY internal fields collapses to an empty dict."""
        record = {"priority": "high", "_meta": {"x": 1}, "_profile": {"y": 2}}
        self.assertEqual(strip_internal_fields(record), {})


# ---------------------------------------------------------------------------
# Group 1b: Extra edge cases worth pinning down
# ---------------------------------------------------------------------------

class StripInternalFieldsEdgeCases(unittest.TestCase):
    """Additional cases beyond the minimum to harden the contract.

    These exist because the helper sits between two skills owned by different
    agents -- worth pinning down behavior that a future maintainer might
    accidentally change.
    """

    def test_strip_does_not_recurse_into_nested_dicts(self):
        """The helper is intentionally SHALLOW -- it only filters top-level keys.

        WHY: nested dicts (like a `headers` block) might legitimately have a
        key called `priority` that means something different (e.g., the
        email's X-Priority header). The integration test below is the real
        guardrail against leakage; this helper is just a top-level cleaner.
        Pinning this behavior so a future maintainer doesn't "helpfully" add
        recursion and break callers that depend on the shallow contract.
        """
        record = {
            "subject": "Test",
            "headers": {"priority": "1 (Highest)"},  # nested -- not touched
        }
        result = strip_internal_fields(record)
        self.assertIn("headers", result)
        self.assertEqual(result["headers"], {"priority": "1 (Highest)"})

    def test_strip_preserves_falsy_values_on_normal_keys(self):
        """A normal key with an empty string or 0 value must NOT be dropped.

        Avoids a subtle bug where a future refactor uses `if v` and silently
        drops legitimate-but-empty fields like an empty body or zero attachments.
        """
        record = {"subject": "", "body": "", "attachment_count": 0}
        result = strip_internal_fields(record)
        self.assertEqual(result, record)

    def test_strip_keeps_keys_with_underscore_in_the_middle(self):
        """`message_id` should survive -- only LEADING underscores are internal."""
        record = {"message_id": "abc123", "in_reply_to": "xyz789"}
        result = strip_internal_fields(record)
        self.assertIn("message_id", result)
        self.assertIn("in_reply_to", result)


# ---------------------------------------------------------------------------
# Group 2: The big integration test
# ---------------------------------------------------------------------------

class DraftingFlowIntegrationTest(unittest.TestCase):
    """The load-bearing test.

    Simulates what a real drafting skill does: take a triage record and
    format it into a string that a drafting agent (LLM prompt, AppleScript
    body, anything) will see. After `strip_internal_fields` is applied, the
    formatted string must contain ZERO trace of internal metadata -- not
    the word "priority", not the value "high", not "_meta", not "_profile",
    and not any "[HIGH]"-style tag.
    """

    # Words/substrings that must never appear in a drafting prompt. Compared
    # case-insensitively because an LLM might see "HIGH", "High", or "high"
    # and treat them all as the same signal.
    FORBIDDEN_SUBSTRINGS = [
        "priority",
        "high",
        "_meta",
        "_profile",
        "[HIGH]",
    ]

    @staticmethod
    def _build_realistic_triage_record():
        """A record shaped the way the triage skill actually emits them."""
        return {
            "subject": "Quick question about the Project Alpha deal",
            "from": "sam@example.com",
            "to": "user@example.com",
            "body": "Can we jump on a call Thursday afternoon to walk through the model?",
            "message_id": "<CABcdef123@mail.example.com>",
            # --- internal fields below, must be stripped before drafting ---
            "priority": "high",
            "_profile": {
                "voice": "concise",
                "banned_phrases": ["I wanted to reach out"],
            },
            "_meta": {
                "received_at": "2026-05-18T09:14:00Z",
                "classified_by": "inbox-triage v1.2",
            },
        }

    @staticmethod
    def _format_as_drafting_prompt(record):
        """Stand-in for what a real drafting skill does with the record.

        Real skills build a longer prompt (system instructions + the record
        + voice rules). For the test, simple string concatenation is enough
        -- the question is whether internal fields survive into ANY user-
        visible context, and `repr(dict)` mimics the worst-case "the LLM saw
        the whole dict" scenario.
        """
        return f"Reply to this email: {record}"

    def test_stripped_record_produces_clean_drafting_prompt(self):
        """The real defense: after stripping, the prompt is free of internal data."""
        record = self._build_realistic_triage_record()
        clean_record = strip_internal_fields(record)
        prompt = self._format_as_drafting_prompt(clean_record)

        # Case-insensitive check for each forbidden substring.
        lowered = prompt.lower()
        for forbidden in self.FORBIDDEN_SUBSTRINGS:
            self.assertNotIn(
                forbidden.lower(),
                lowered,
                msg=(
                    f"Forbidden substring {forbidden!r} appeared in the drafting "
                    f"prompt -- internal metadata is leaking into outgoing mail. "
                    f"Prompt was: {prompt!r}"
                ),
            )

        # Sanity: the legitimate fields DID survive into the prompt, so we
        # know the test isn't passing because the prompt is empty.
        self.assertIn("Project Alpha", prompt)
        self.assertIn("sam@example.com", prompt)


# ---------------------------------------------------------------------------
# Group 3: The negative test -- proves the integration test would catch a regression
# ---------------------------------------------------------------------------

class DraftingFlowNegativeTest(unittest.TestCase):
    """Proves the integration test above is actually sensitive.

    If a developer forgets to call `strip_internal_fields`, the priority
    value will leak into the drafting prompt. This test runs the SAME flow
    minus the strip step and asserts the forbidden strings DO appear. If
    this test ever starts failing, the integration test above has become
    trivially-passing and the whole guardrail is broken.
    """

    def test_unstripped_record_leaks_priority_into_prompt(self):
        """Without strip_internal_fields, the prompt DOES contain 'priority' and 'high'."""
        record = DraftingFlowIntegrationTest._build_realistic_triage_record()
        # Deliberately SKIP the strip step.
        prompt = DraftingFlowIntegrationTest._format_as_drafting_prompt(record)

        lowered = prompt.lower()
        # The forbidden substrings DO appear when we skip the helper.
        # This is the proof that the integration test would catch a regression.
        self.assertIn("priority", lowered)
        self.assertIn("high", lowered)
        self.assertIn("_meta", lowered)
        self.assertIn("_profile", lowered)


if __name__ == "__main__":
    unittest.main()
