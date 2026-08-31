from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from . import compliance
from .models import Post
from .poster import PostError, XPoster
from .queue_store import QueueStore

DEFAULT_QUEUE_PATH = Path(__file__).resolve().parent.parent / "content" / "queue.csv"


def _load_env_file(path: Path = Path(".env")) -> None:
    import os

    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def cmd_add(store: QueueStore, args: argparse.Namespace) -> None:
    post = Post(
        id=store.next_id(),
        status="draft",
        product_name=args.product,
        category=args.category,
        copy_text=args.copy,
        affiliate_link=args.link,
        hashtags=args.hashtags,
        owner=args.owner,
    )
    store.add(post)
    print(f"追加しました: {post.id} ({post.status})")


def cmd_list(store: QueueStore, args: argparse.Namespace) -> None:
    posts = store.by_status(args.status) if args.status else store.all()
    if not posts:
        print("該当する投稿はありません")
        return
    for p in posts:
        when = p.scheduled_at or "-"
        print(f"{p.id}\t{p.status:9s}\t{when:19s}\t{p.product_name}")


def cmd_review(store: QueueStore, args: argparse.Namespace) -> None:
    post = _require(store, args.id)
    issues = compliance.validate(post, store.all())
    if issues:
        print(f"{post.id}: 未解決の問題があります")
        for issue in issues:
            print(f"  - {issue}")
        post.status = "review"
        post.notes = " / ".join(issues)
    else:
        print(f"{post.id}: 機械チェックを通過しました。approve で承認できます。")
        post.status = "review"
        post.notes = ""
    store.update(post)


def cmd_approve(store: QueueStore, args: argparse.Namespace) -> None:
    post = _require(store, args.id)
    issues = compliance.validate(post, store.all())
    if issues and not args.force:
        print(f"{post.id}: 未解決の問題があるため承認できません(--force で強制承認可)")
        for issue in issues:
            print(f"  - {issue}")
        sys.exit(1)
    post.status = "approved"
    store.update(post)
    print(f"{post.id}: 承認しました")


def cmd_reject(store: QueueStore, args: argparse.Namespace) -> None:
    post = _require(store, args.id)
    post.status = "rejected"
    post.notes = args.reason
    store.update(post)
    print(f"{post.id}: 却下しました ({args.reason})")


def cmd_schedule(store: QueueStore, args: argparse.Namespace) -> None:
    post = _require(store, args.id)
    if post.status != "approved":
        print(f"{post.id}: status が approved ではありません(現在: {post.status})")
        sys.exit(1)
    datetime.fromisoformat(args.at)  # 形式検証
    post.scheduled_at = args.at
    post.status = "scheduled"
    store.update(post)
    print(f"{post.id}: {args.at} に予約しました")


def cmd_run(store: QueueStore, args: argparse.Namespace) -> None:
    now = datetime.fromisoformat(args.now) if args.now else datetime.now()
    due = [
        p
        for p in store.by_status("scheduled")
        if p.scheduled_datetime() is not None and p.scheduled_datetime() <= now
    ]
    if not due:
        print("投稿予定の投稿はありません")
        return
    try:
        poster = XPoster(dry_run=args.dry_run)
    except PostError as exc:
        print(f"投稿ツールの初期化に失敗しました: {exc}")
        sys.exit(1)
    for post in due:
        try:
            tweet_id = poster.post(post)
        except PostError as exc:
            print(f"{post.id}: 投稿に失敗しました: {exc}")
            continue
        post.status = "posted"
        post.posted_at = now.isoformat(timespec="seconds")
        post.tweet_id = tweet_id
        store.update(post)
        print(f"{post.id}: 投稿しました (tweet_id={tweet_id})")


def cmd_report(store: QueueStore, args: argparse.Namespace) -> None:
    posts = store.all()
    by_status = Counter(p.status for p in posts)
    print("ステータス別件数:")
    for status in ("draft", "review", "approved", "scheduled", "posted", "rejected"):
        print(f"  {status:9s}: {by_status.get(status, 0)}")

    posted = [p for p in posts if p.status == "posted"]
    if posted:
        print("\n投稿済みのカテゴリ内訳:")
        by_category = Counter(p.category for p in posted)
        for category, count in by_category.most_common():
            print(f"  {category or '(未分類)':12s}: {count}")


def _require(store: QueueStore, post_id: str) -> Post:
    post = store.get(post_id)
    if post is None:
        print(f"{post_id} が見つかりません")
        sys.exit(1)
    return post


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="x_desk", description="Gadget Desk 投稿キュー管理ツール")
    parser.add_argument("--queue", default=str(DEFAULT_QUEUE_PATH), help="キューCSVのパス")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="ネタをdraftとして追加(リサーチャー/コピーライター)")
    p_add.add_argument("--product", required=True)
    p_add.add_argument("--category", default="")
    p_add.add_argument("--copy", required=True)
    p_add.add_argument("--link", default="")
    p_add.add_argument("--hashtags", default="")
    p_add.add_argument("--owner", default="")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="投稿一覧を表示")
    p_list.add_argument("--status", default=None)
    p_list.set_defaults(func=cmd_list)

    p_review = sub.add_parser("review", help="コンプライアンスの機械チェックを実行(コンプラ編集者)")
    p_review.add_argument("id")
    p_review.set_defaults(func=cmd_review)

    p_approve = sub.add_parser("approve", help="承認する(プロデューサー)")
    p_approve.add_argument("id")
    p_approve.add_argument("--force", action="store_true", help="未解決の問題があっても強制承認")
    p_approve.set_defaults(func=cmd_approve)

    p_reject = sub.add_parser("reject", help="却下する")
    p_reject.add_argument("id")
    p_reject.add_argument("--reason", required=True)
    p_reject.set_defaults(func=cmd_reject)

    p_schedule = sub.add_parser("schedule", help="投稿日時を予約する(オペレーター)")
    p_schedule.add_argument("id")
    p_schedule.add_argument("--at", required=True, help="ISO8601形式 例: 2026-09-01T12:00:00")
    p_schedule.set_defaults(func=cmd_schedule)

    p_run = sub.add_parser("run", help="予約時刻を過ぎた投稿を実行する(cron等から呼び出し)")
    p_run.add_argument("--dry-run", action="store_true", help="実際には投稿せずリハーサルする")
    p_run.add_argument("--now", default=None, help="現在時刻をISO8601で指定(テスト用)")
    p_run.set_defaults(func=cmd_run)

    p_report = sub.add_parser("report", help="ステータス別・カテゴリ別の集計(アナリスト)")
    p_report.set_defaults(func=cmd_report)

    return parser


def main(argv: list[str] | None = None) -> None:
    _load_env_file()
    parser = build_parser()
    args = parser.parse_args(argv)
    store = QueueStore(args.queue)
    args.func(store, args)


if __name__ == "__main__":
    main()
