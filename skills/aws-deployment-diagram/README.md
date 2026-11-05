# aws-deployment-diagram

AWS 上のシステムのデプロイメント図を作る Claude Code の skill。IaC（CDK / Terraform / CloudFormation など）を読んで構成を起こし、AWS 公式アイコンを埋め込んだ 1 枚の HTML にして、claude.ai の artifact（作成者だけが見られる private）で公開する。

「デプロイメント図を書いて」「AWS 構成図を作って」などと頼むと使われる。作例は `examples/sample_reservation.py`。

## 必要なもの

- Python 3.9 以上（標準ライブラリだけで動く）
- AWS Architecture Icons のパッケージ（下の「セットアップ」で取り込む）
- 見た目の確認用に Chromium（任意）。Playwright で入れたもの（`npx playwright install chromium`）か、PATH 上の `chromium` / `google-chrome` を使う
- artifact で公開するには、Claude Code から claude.ai の artifact を使えること。使えない環境では HTML ファイルとして渡す

## セットアップ

AWS のアイコンは再配布が認められていないため、この skill には含めていない。各自でダウンロードして取り込む。

1. この `aws-deployment-diagram` ディレクトリを `~/.claude/skills/` に置く（コピーかシンボリックリンク）

   ```bash
   cp -r aws-deployment-diagram ~/.claude/skills/
   ```

2. [AWS Architecture Icons](https://aws.amazon.com/architecture/icons/) からパッケージ（zip）をダウンロードする

3. アイコンを取り込む

   ```bash
   python3 ~/.claude/skills/aws-deployment-diagram/setup_icons.py <ダウンロードした zip または展開したディレクトリ>
   ```

   `icons.json` に載っているアイコンだけが `icons/` にコピーされる。見つからないファイルが表示されたら、パッケージの版でファイル名が変わっているので、`icons.json` のファイル名を直してもう一度実行する。

## ファイル

| パス                             | 内容                                |
| -------------------------------- | ----------------------------------- |
| `SKILL.md`                       | Claude が読む手順書                 |
| `icons.json`                     | アイコンのキー → ファイル名と表示名 |
| `icons/`                         | 取り込んだアイコン（git では除外）  |
| `setup_icons.py`                 | アイコンの取り込み                  |
| `lib/diagram.py`                 | 図を組み立てるライブラリ            |
| `lib/screenshot.py`              | 見た目の確認用に PNG を撮る         |
| `examples/sample_reservation.py` | 架空のシステムの作例                |

## ライセンス

この skill のコードと文書はリポジトリのライセンスに従う。AWS のアイコンは AWS の素材で、このライセンスの対象外。AWS は構成図を作るためにアイコンを使うことを認めているが、アイコンのファイル自体を再配布しないこと（`icons/` をコミットしない）。
