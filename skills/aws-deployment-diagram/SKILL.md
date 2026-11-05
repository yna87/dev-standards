---
name: aws-deployment-diagram
description: AWS 上のシステムのデプロイメント図（構成図）を、AWS 公式アイコンを埋め込んだ 1 枚の HTML にして private の artifact で公開する。IaC（CDK / Terraform / CloudFormation / SAM / Serverless など）を読んで構成を起こし、ランタイム構成と運用・監視・CI/CD の 2 枚の図とスタック一覧を作る。「デプロイメント図を書いて」「AWS 構成図を作って」「インフラ構成を図にして」などのときに使う。
---

# AWS デプロイメント図

IaC から AWS の構成を読み取り、AWS Architecture Icons の公式 SVG を埋め込んだ HTML ページを作って artifact で公開する。

## 同梱物

| パス                             | 内容                                                                                                                                                 |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `icons.json`                     | アイコンのキー → ファイル名と表示名。図ではこのキーで指定する                                                                                        |
| `icons/`                         | `icons.json` に載っている SVG（サービス 48px、リソース 48px、汎用は Light/Dark、グループ枠 32px）。リポジトリには含めず、`setup_icons.py` で取り込む |
| `setup_icons.py`                 | AWS Architecture Icons のパッケージから `icons/` にアイコンをコピーする                                                                              |
| `lib/diagram.py`                 | 図を組み立てるライブラリ（`Diagram`、`page`、`table`）。使い方は先頭の docstring                                                                     |
| `lib/screenshot.py`              | ヘッドレス Chromium で PNG にする。見た目の確認用                                                                                                    |
| `examples/sample_reservation.py` | 架空のシステムの作例。レイアウトの参考                                                                                                               |

## セットアップ

AWS のアイコンは再配布が認められていないため、リポジトリには含めていない。初めて使う前に、ユーザーに次を頼む（`icons/` が空か、図の生成でアイコンがないエラーが出たとき）。

1. https://aws.amazon.com/architecture/icons/ から AWS Architecture Icons のパッケージ（zip）をダウンロードする
2. `python3 setup_icons.py <zip または展開したディレクトリ>` を実行する

見つからないファイルが表示されたら、パッケージの版でファイル名が変わっている。パッケージの中から同じアイコンを探して `icons.json` のファイル名を直し、もう一度実行する。

## 手順

### 1. 構成を読み取る

IaC のエントリポイント（CDK の `bin/*.ts`、Terraform の `main.tf` やモジュール、`template.yaml` など）からスタック / モジュールを洗い出し、それぞれについて次を集める。

- **作られるリソース**: `new xxx.Yyy(`、`resource "aws_..."`、`Type: AWS::...`
- **参照される既存リソース**: `fromLookup`、`fromXxxName`、`data "aws_..."`、`Fn::ImportValue`。どのスタックが作ったものかをたどる
- **つながり**: 誰が誰を呼ぶか / 起動するか。`addBehavior`（CloudFront のパス）、`addTarget`、リスナールール、`grant*`、イベントソース、サブスクリプションフィルタ、スケジュール、Pipes の source/target、セキュリティグループの ingress（どこからどのポートで入るか）
- **配置**: VPC とサブネットの種類（Public / Private）、NAT の有無、AZ 数、Multi-AZ、`assignPublicIp`
- **単位**: アカウント / 環境 / ステージなど、スタックがどの単位で何個作られるか
- **外部**: 利用者の種類、外部 API、通知先（チャットなど）、CI/CD

IaC だけでは分からないこと（どのコンピュートが外部 API を呼ぶか、など）は、アプリのコードで確かめる。確かめられなければ推測だと分かる書き方にして、最後の報告で伝える。

ファイルが多いときは Explore エージェントに読み取りを任せてよい。

### 2. 図の構成を決める

既定は次の 3 部構成にする。規模が小さければ 1 枚にまとめてよい。

1. **ランタイム構成**: 利用者 → エッジ（CloudFront / API Gateway / WAF）→ VPC（ALB → コンピュート → データ）→ 外部 API。非同期処理やバッチは VPC の下に横一列で並べる
2. **運用・監視・CI/CD**: `Diagram.band()` で横帯を作り、通知、監査ログ、CI/CD などをレーンに分ける
3. **スタック一覧**: `table()` でスタック名・単位・主なリソースの表を作る

### 3. 図を書く

スクリプトは作業用のディレクトリ（スクラッチパッドなど）に書き、ライブラリを読み込む。

```python
import os, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/aws-deployment-diagram/lib"))
from diagram import COLOR, Diagram, page, table
```

API と座標の約束は `lib/diagram.py` の docstring、組み方は `examples/sample_reservation.py` を見る。

レイアウトのルール:

- **グループは外側から描く**: AWS Cloud → Region → VPC → Subnet の順に `group()` を呼ぶ。枠の左上にグループのアイコンが付く
- **アイコンの使い分け**: サービス全体はサービスアイコン（`lambda`、`s3` など）、具体的なリソースを強調したいときはリソースアイコン（`alb`、`nat-gateway`、`sqs-queue`、`eventbridge-scheduler` など）。AWS 以外は `ext()` で文字か記号を入れた四角にし、他社のロゴは描かない
- **格子に揃える**: 列の x と行の y を決めて、そこにだけ置く。アイコン同士は横 150〜240px、縦 120〜160px 空ける（下にラベルが 2〜3 行入るため）
- **矢印はアイコンの縁から引く**: 中心から ±26〜28px ずらす。ラベルの下を通らないように、出口と入口の向きを選ぶ
- **交差を減らす**: 多対一の接続（複数のコンピュート → DB など）は `head=False` の母線にまとめてから 1 本の矢印で入れる。迂回するときは直角の折れ線にする
- **矢印にはラベルを付ける**: パス（`/api/*`）、操作（`PutRecord`）、ポート（`SQL :5432`）、頻度（`10 分毎`）など
- **意味のある線だけ色を変える**: 例えば外部への通信を `color=COLOR["compute"], dashed=True` にするなど。色は 1〜2 種類に抑える
- **キャプション**: 図が何を示すかを 1〜2 文で書く。`Diagram(aria=...)` にも同じ内容を入れる

### 4. 見た目を確かめる

```sh
python3 ~/.claude/skills/aws-deployment-diagram/lib/screenshot.py page.html shot.png 1720 2600
DARK=1 python3 ~/.claude/skills/aws-deployment-diagram/lib/screenshot.py page.html shot-dark.png 1720 2600
```

PNG を Read で見て、ラベルと線の重なり、ラベル同士の重なり、枠からのはみ出しを直す。1 回目はたいてい重なりがあるので、なくなるまで繰り返す。ダークモードでも確かめる（汎用アイコンは Light/Dark が自動で切り替わる）。

### 5. 公開する

- artifact のツールの `guide`（pages、diagrams）をまだ読んでいなければ読む
- `publish_files` で HTML を `index.html` として公開する（新規は title と icon を付ける）。新しい artifact は作成者だけが見られる private になる
- 更新するときは slug と base_version を付けて公開し直す
- 報告では、図の範囲（どの IaC から起こしたか）と、推測で描いた部分を伝える

## アイコンを足す

`icons.json` にないサービスが必要になったら、AWS Architecture Icons のパッケージ（https://aws.amazon.com/architecture/icons/ からダウンロード）から探して `icons.json` に追記し、`setup_icons.py` を実行し直す。`icons.json` に書いておけば、他の環境でもセットアップで同じアイコンがそろう。

- サービスは `Architecture-Service-Icons_*/Arch_<カテゴリ>/48/Arch_<名前>_48.svg`
- リソースは `Resource-Icons_*/Res_<カテゴリ>/Res_<名前>_48.svg`（汎用アイコンは `_48_Light` / `_48_Dark` の 2 つ）
- グループは `Architecture-Group-Icons_*/<名前>_32.svg`
- `icons.json` の形式: 1 ファイルなら `{"label": ..., "file": ...}`、Light/Dark があるものは `{"label": ..., "light": ..., "dark": ...}`
- パッケージが手元になければ、ユーザーにダウンロードを頼む。それまでは近いアイコンで代用し、代用したことを伝える

`icons.json` の `source` には、ファイル名を確かめたパッケージの版が書いてある。アイコンは年に数回更新されるので、新しい版でファイル名が変わっていたら `icons.json` を直して `source` も更新する。

## 注意

- 図に書くのは IaC から確かめられた構成だけにする。アカウント ID、IP アドレス、ドメイン、シークレットの値は、必要がなければ図に入れない
- AWS のアイコンは構成図に使うことが認められているが、アイコンのファイル自体の再配布は認められていない。`icons/` をコミットしない（`.gitignore` で除外してある）
