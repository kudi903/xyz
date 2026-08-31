from __future__ import annotations

from datetime import datetime, timedelta

from .models import Post

DISCLOSURE_TAGS = ("#pr", "#広告", "#プロモーション")

BANNED_PHRASES = ("絶対", "必ず得", "100%", "唯一", "確実に儲か")

DUPLICATE_WINDOW_HOURS = 24


def check_disclosure(post: Post) -> str | None:
    text = post.full_text().lower()
    if not any(tag in text for tag in DISCLOSURE_TAGS):
        return "PR表記(#PR または #広告)が本文に含まれていません"
    return None


def check_banned_phrases(post: Post) -> str | None:
    hits = [w for w in BANNED_PHRASES if w in post.copy_text]
    if hits:
        return f"誇大・断定表現の疑いがあります: {', '.join(hits)}"
    return None


def check_affiliate_link(post: Post) -> str | None:
    if not post.affiliate_link.strip():
        return "アフィリエイトリンクが設定されていません"
    return None


def check_duplicate(post: Post, existing: list[Post]) -> str | None:
    target_time = post.scheduled_datetime()
    for other in existing:
        if other.id == post.id or other.status not in ("scheduled", "posted"):
            continue
        if other.product_name != post.product_name or other.copy_text != post.copy_text:
            continue
        other_time = other.scheduled_datetime()
        if target_time is None or other_time is None:
            return f"同一内容の投稿 {other.id} が既にキューにあります"
        if abs((other_time - target_time)) < timedelta(hours=DUPLICATE_WINDOW_HOURS):
            return f"同一内容の投稿 {other.id} が {DUPLICATE_WINDOW_HOURS} 時間以内に予定/投稿済みです"
    return None


def validate(post: Post, existing: list[Post] | None = None) -> list[str]:
    """機械チェックで見つかった問題点を返す。空リストなら一次チェック通過。"""
    existing = existing or []
    checks = [
        check_disclosure(post),
        check_banned_phrases(post),
        check_affiliate_link(post),
        check_duplicate(post, existing),
    ]
    return [c for c in checks if c]
