# Gadget Desk — X運用ツール

ガジェット・家電アフィリエイトをX(旧Twitter)で運用するための、役割分担型ワークフローと投稿キュー管理ツールです。

- 運用体制・ワークフロー・コンプライアンスの設計は [`docs/OPERATIONS.md`](docs/OPERATIONS.md) を参照してください。
- 投稿キューの管理・承認・スケジューリング・投稿は `x_desk` CLI で行います。使い方は [`x_desk/README.md`](x_desk/README.md) を参照してください。

## クイックスタート

```bash
pip install -r requirements.txt
cp .env.example .env  # X APIキーを設定(未設定でも --dry-run で全工程を試せます)

python -m x_desk.cli list
python -m x_desk.cli add --product "USB-C急速充電器 65W" --category 充電器 \
  --copy "デスクもカバンもこれ1台。65W出力のUSB-C充電器が本日セール中。" \
  --link "https://example.com/aff/12345" --hashtags "#PR #ガジェット" --owner researcher
python -m x_desk.cli review P0001
python -m x_desk.cli approve P0001
python -m x_desk.cli schedule P0001 --at 2026-09-01T12:00:00
python -m x_desk.cli run --dry-run
python -m x_desk.cli report
```
