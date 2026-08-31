from __future__ import annotations

import csv
import os
from pathlib import Path

from .models import CSV_FIELDS, Post


class QueueStore:
    """CSVファイルを唯一の真実として投稿キューを読み書きする。"""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.exists():
            self._write_all([])

    def _read_all(self) -> list[Post]:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return []
        with self.path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return [Post.from_row(row) for row in reader]

    def _write_all(self, posts: list[Post]) -> None:
        tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        with tmp_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
            for post in posts:
                writer.writerow(post.to_row())
        os.replace(tmp_path, self.path)

    def all(self) -> list[Post]:
        return self._read_all()

    def get(self, post_id: str) -> Post | None:
        for post in self._read_all():
            if post.id == post_id:
                return post
        return None

    def by_status(self, status: str) -> list[Post]:
        return [p for p in self._read_all() if p.status == status]

    def next_id(self) -> str:
        posts = self._read_all()
        nums = []
        for p in posts:
            if p.id.startswith("P") and p.id[1:].isdigit():
                nums.append(int(p.id[1:]))
        return f"P{(max(nums) + 1) if nums else 1:04d}"

    def add(self, post: Post) -> Post:
        posts = self._read_all()
        if any(p.id == post.id for p in posts):
            raise ValueError(f"id {post.id} は既に存在します")
        posts.append(post)
        self._write_all(posts)
        return post

    def update(self, post: Post) -> Post:
        posts = self._read_all()
        for i, p in enumerate(posts):
            if p.id == post.id:
                posts[i] = post
                self._write_all(posts)
                return post
        raise KeyError(f"id {post.id} が見つかりません")
