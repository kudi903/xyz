import unittest

from x_desk import compliance
from x_desk.models import Post


def make_post(**overrides) -> Post:
    base = dict(
        id="P0001",
        status="draft",
        product_name="モバイルバッテリー",
        category="バッテリー",
        copy_text="20000mAhの大容量モバイルバッテリーがセール中。",
        affiliate_link="https://example.com/aff/1",
        hashtags="#PR",
        owner="researcher",
    )
    base.update(overrides)
    return Post(**base)


class DisclosureTests(unittest.TestCase):
    def test_missing_disclosure_flagged(self):
        post = make_post(hashtags="#ガジェット")
        self.assertIsNotNone(compliance.check_disclosure(post))

    def test_pr_tag_passes(self):
        post = make_post(hashtags="#PR #ガジェット")
        self.assertIsNone(compliance.check_disclosure(post))

    def test_ad_tag_passes(self):
        post = make_post(hashtags="#広告")
        self.assertIsNone(compliance.check_disclosure(post))


class BannedPhraseTests(unittest.TestCase):
    def test_flags_absolute_claim(self):
        post = make_post(copy_text="絶対にお得なバッテリーです。")
        issue = compliance.check_banned_phrases(post)
        self.assertIsNotNone(issue)
        self.assertIn("絶対", issue)

    def test_normal_copy_passes(self):
        post = make_post(copy_text="容量重視の人におすすめのバッテリーです。")
        self.assertIsNone(compliance.check_banned_phrases(post))


class AffiliateLinkTests(unittest.TestCase):
    def test_missing_link_flagged(self):
        post = make_post(affiliate_link="")
        self.assertIsNotNone(compliance.check_affiliate_link(post))

    def test_link_present_passes(self):
        post = make_post()
        self.assertIsNone(compliance.check_affiliate_link(post))


class DuplicateTests(unittest.TestCase):
    def test_same_content_within_window_flagged(self):
        existing = make_post(id="P0002", status="scheduled", scheduled_at="2026-09-01T12:00:00")
        target = make_post(id="P0003", scheduled_at="2026-09-01T20:00:00")
        issue = compliance.check_duplicate(target, [existing])
        self.assertIsNotNone(issue)

    def test_same_content_outside_window_passes(self):
        existing = make_post(id="P0002", status="scheduled", scheduled_at="2026-09-01T12:00:00")
        target = make_post(id="P0003", scheduled_at="2026-09-03T12:00:00")
        issue = compliance.check_duplicate(target, [existing])
        self.assertIsNone(issue)

    def test_different_content_passes(self):
        existing = make_post(
            id="P0002",
            status="scheduled",
            scheduled_at="2026-09-01T12:00:00",
            copy_text="別の商品の紹介文です。",
        )
        target = make_post(id="P0003", scheduled_at="2026-09-01T13:00:00")
        issue = compliance.check_duplicate(target, [existing])
        self.assertIsNone(issue)


class ValidateTests(unittest.TestCase):
    def test_clean_post_has_no_issues(self):
        post = make_post()
        self.assertEqual(compliance.validate(post, []), [])

    def test_multiple_issues_collected(self):
        post = make_post(hashtags="", affiliate_link="", copy_text="絶対に得するバッテリー")
        issues = compliance.validate(post, [])
        self.assertEqual(len(issues), 3)


if __name__ == "__main__":
    unittest.main()
