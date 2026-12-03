# claude-code-config

Claude Code の個人設定です。

- `statusline.py` … ステータスライン。1 行に「モデル（effort）・advisor モデル | コンテキスト使用率 | 5 時間制限の使用率 | ディレクトリ | git ブランチ」を表示します。使用率は 50% 未満で緑、80% 未満で黄、それ以上で赤。長さが変わるディレクトリとブランチは末尾に置いて幅を切り詰めるので、使用率が画面外に押し出されません。
- `CLAUDE.md` … 全プロジェクト共通のグローバル指示（`~/.claude/CLAUDE.md` に置く）。

## ステータスラインの設定

`statusline.py` を `~/.claude/` に置き、`~/.claude/settings.json` に次を追記します。`<HOME>` はホームディレクトリに置き換えてください。

```json
"statusLine": {
  "type": "command",
  "command": "uv run --no-project --no-config --no-python-downloads --python 3.15 --quiet python <HOME>/.claude/statusline.py",
  "padding": 0
}
```

[uv](https://docs.astral.sh/uv/) と、uv が管理する Python 3.15 が必要です。標準ライブラリだけで動くので、追加のパッケージは要りません。
