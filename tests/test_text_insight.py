import unittest

from text_insight import analyze, build_markdown_report, extract_action_items, summarize

SAMPLE = """Customer onboarding is the team's top priority this quarter.
The onboarding checklist reduced setup time for new customers.
Support tickets show that customers still struggle with the first import.
A shorter onboarding guide would help customers finish setup faster.
The weather was mild during the offsite lunch.
TODO: publish the shorter onboarding guide.
Maria will review the import error messages by Friday.
We need to measure onboarding completion every week.
"""


class TextInsightTests(unittest.TestCase):
    def test_summary_prefers_on_topic_sentences(self):
        summary = summarize(SAMPLE, sentence_limit=2)
        self.assertEqual(len(summary), 2)
        self.assertTrue(any("onboarding" in sentence.lower() for sentence in summary))
        self.assertNotIn("The weather was mild during the offsite lunch.", summary)

    def test_action_items_are_extracted(self):
        actions = extract_action_items(SAMPLE)
        self.assertIn("Publish the shorter onboarding guide.", actions)
        self.assertIn("Maria will review the import error messages by Friday.", actions)
        self.assertIn("We need to measure onboarding completion every week.", actions)

    def test_action_items_on_one_line_do_not_merge_or_duplicate(self):
        text = (
            "Release planning is the focus of this week. "
            "TODO: publish the release schedule. "
            "Alex will confirm the launch date tomorrow."
        )
        self.assertEqual(
            extract_action_items(text),
            [
                "Publish the release schedule.",
                "Alex will confirm the launch date tomorrow.",
            ],
        )

    def test_report_contains_keywords_and_stats(self):
        insight = analyze(SAMPLE, sentence_limit=2)
        report = build_markdown_report(insight)
        self.assertIn("onboarding", insight.keywords)
        self.assertIn("## Summary", report)
        self.assertIn("## Action items", report)
        self.assertGreater(insight.word_count, 40)

    def test_summary_length_options_are_respected(self):
        for limit in (2, 3, 5):
            self.assertEqual(len(summarize(SAMPLE, sentence_limit=limit)), limit)

    def test_empty_text_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze("   ")

    def test_single_sentence_is_returned_as_summary(self):
        insight = analyze("One clear sentence is enough.")
        self.assertEqual(insight.summary, ["One clear sentence is enough."])
        self.assertEqual(insight.sentence_count, 1)


if __name__ == "__main__":
    unittest.main()
