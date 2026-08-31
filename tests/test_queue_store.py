import tempfile
import unittest
from pathlib import Path

from x_desk.models import Post
from x_desk.queue_store import QueueStore


class QueueStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tmpdir.name) / "queue.csv"
        self.store = QueueStore(self.path)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_add_and_get_roundtrip(self):
        post = Post(id="P0001", product_name="テスト商品", copy_text="テスト投稿文")
        self.store.add(post)
        loaded = self.store.get("P0001")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.product_name, "テスト商品")

    def test_duplicate_id_rejected(self):
        self.store.add(Post(id="P0001", product_name="A"))
        with self.assertRaises(ValueError):
            self.store.add(Post(id="P0001", product_name="B"))

    def test_next_id_increments(self):
        self.assertEqual(self.store.next_id(), "P0001")
        self.store.add(Post(id="P0001"))
        self.assertEqual(self.store.next_id(), "P0002")
        self.store.add(Post(id="P0002"))
        self.assertEqual(self.store.next_id(), "P0003")

    def test_update_persists_changes(self):
        post = Post(id="P0001", status="draft")
        self.store.add(post)
        post.status = "approved"
        self.store.update(post)
        self.assertEqual(self.store.get("P0001").status, "approved")

    def test_update_missing_id_raises(self):
        with self.assertRaises(KeyError):
            self.store.update(Post(id="P9999"))

    def test_by_status_filters(self):
        self.store.add(Post(id="P0001", status="draft"))
        self.store.add(Post(id="P0002", status="approved"))
        approved = self.store.by_status("approved")
        self.assertEqual([p.id for p in approved], ["P0002"])


if __name__ == "__main__":
    unittest.main()
