# x_desk CLI

`content/queue.csv` を投稿キューとして、ドラフトから投稿までを状態遷移で管理するツールです。役割ごとの操作は [`docs/OPERATIONS.md`](../docs/OPERATIONS.md) を参照してください。

## 状態遷移

```
draft → review → approved → scheduled → posted
                          ↘ rejected
```

## コマンド

| コマンド | 役割 | 説明 |
|---|---|---|
| `add` | リサーチャー/コピーライター | 新しい投稿案を draft として追加 |
| `list [--status S]` | 全員 | 投稿一覧を表示 |
| `review ID` | コンプラ編集者 | PR表記・禁止表現・リンク・重複を機械チェック |
| `approve ID [--force]` | プロデューサー | 承認して approved に遷移(問題があれば拒否) |
| `reject ID --reason "..."` | プロデューサー/コンプラ編集者 | 却下 |
| `schedule ID --at ISO8601` | オペレーター | 投稿日時を設定し scheduled に遷移 |
| `run [--dry-run]` | オペレーター | 予約時刻を過ぎた投稿を実行(cronから呼び出し想定) |
| `report` | アナリスト | ステータス別・カテゴリ別集計 |

## X API 認証

`run` を `--dry-run` なしで実行する場合、X Developer Portal で発行した OAuth1.0a User Context の4つの値を `.env` に設定してください(`.env.example` 参照)。`--dry-run` の間はAPIキー不要で全工程を試せます。

## 定期実行

`cron` などから1〜5分間隔で以下を実行すると、予約時刻を過ぎた投稿を自動送信できます。

```bash
* * * * * cd /path/to/xyz && python -m x_desk.cli run >> logs/run.log 2>&1
```
