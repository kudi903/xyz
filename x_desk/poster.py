from __future__ import annotations

import os

from .models import Post


class PostError(RuntimeError):
    pass


class XPoster:
    """X API v2 への投稿を薄くラップする。dry_run=True なら実際には送信しない。"""

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self._client = None
        if not dry_run:
            self._client = self._build_client()

    def _build_client(self):
        try:
            import tweepy
        except ImportError as exc:
            raise PostError(
                "tweepy がインストールされていません。`pip install -r requirements.txt` を実行するか、"
                "--dry-run で試してください。"
            ) from exc

        required = (
            "X_CONSUMER_KEY",
            "X_CONSUMER_SECRET",
            "X_ACCESS_TOKEN",
            "X_ACCESS_TOKEN_SECRET",
        )
        missing = [k for k in required if not os.environ.get(k)]
        if missing:
            raise PostError(
                f"X APIの認証情報が未設定です: {', '.join(missing)}。"
                "`.env.example` を参考に `.env` を設定するか、--dry-run で試してください。"
            )
        return tweepy.Client(
            consumer_key=os.environ["X_CONSUMER_KEY"],
            consumer_secret=os.environ["X_CONSUMER_SECRET"],
            access_token=os.environ["X_ACCESS_TOKEN"],
            access_token_secret=os.environ["X_ACCESS_TOKEN_SECRET"],
        )

    def post(self, post: Post) -> str:
        """投稿を実行し、tweet_id(dry-runなら "DRY-RUN")を返す。"""
        text = post.full_text()
        if self.dry_run:
            return "DRY-RUN"
        response = self._client.create_tweet(text=text)
        return str(response.data["id"])
