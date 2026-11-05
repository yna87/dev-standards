"""作例: 架空の「予約サービス」のデプロイメント図。

実在のシステムではない。レイアウトの組み方（グループの入れ子、母線、迂回、横帯のレーン）の参考にする。

    python3 sample_reservation.py /path/to/out.html
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from diagram import COLOR, Diagram, page, table  # noqa: E402


def runtime() -> Diagram:
    d = Diagram(1600, 860, aria="利用者は CloudFront を経由して S3 の画面と ALB の API に届く。API は Private Subnet の ECS で動き、Aurora と ElastiCache を使い、NAT Gateway 経由で外部の決済 API を呼ぶ。非同期処理は SQS から Lambda、定期処理は EventBridge Scheduler から Lambda が担う。")

    # グループ（外側から順に描く）
    d.group(160, 20, 1260, 820, "group-aws-cloud", "AWS Cloud")
    d.group(180, 60, 1220, 760, "group-region", "Region: ap-northeast-1")
    d.group(480, 90, 900, 560, "group-vpc", "VPC")
    d.group(500, 130, 860, 150, "group-public-subnet", "Public subnet × 2 AZ")
    d.group(500, 300, 860, 330, "group-private-subnet", "Private subnet × 2 AZ")

    # 外部
    d.icon("users", 80, 250, "利用者", "ブラウザ")
    d.ext(1520, 205, "決済サービス", "外部 API", text="¥", fill="#232F3E")

    # エッジ
    d.icon("waf", 260, 120, "WAF", side="right")
    d.icon("cloudfront", 260, 250, "CloudFront")
    d.icon("s3", 400, 150, "S3", "SPA 静的資産")

    # VPC
    d.icon("alb", 600, 205, "ALB", "HTTPS :443")
    d.icon("nat-gateway", 1200, 205, "NAT Gateway")
    d.icon("internet-gateway", 1380, 205, "IGW")
    d.icon("fargate", 760, 400, "ECS Fargate", "api ×2")
    d.icon("rds-multi-az", 1060, 390, "Aurora PostgreSQL", "Multi-AZ")
    d.icon("elasticache", 1060, 560, "ElastiCache", "セッション")

    # 非同期・定期処理（VPC の外）
    d.icon("eventbridge-scheduler", 300, 740, "EventBridge Scheduler", "毎日 3:00")
    d.icon("lambda", 460, 740, "Lambda", "日次集計")
    d.icon("s3", 620, 740, "S3", "レポート")
    d.icon("sqs-queue", 760, 740, "SQS", "通知キュー")
    d.icon("lambda", 940, 740, "Lambda", "通知ワーカー")
    d.icon("ses", 1120, 740, "SES", "予約確認メール")

    # 矢印
    d.arrow([(108, 250), (232, 250)], "HTTPS")
    d.arrow([(260, 146), (260, 224)], "Web ACL", 266, 190, anchor="start", dashed=True, head=False)
    d.arrow([(284, 240), (374, 160)], "/* (OAC)", 340, 216, anchor="start")
    d.arrow([(284, 254), (574, 210)], "/api/*", 440, 222)
    d.arrow([(626, 205), (680, 205), (680, 400), (734, 400)], "転送", 686, 350, anchor="start")
    d.arrow([(786, 392), (1034, 392)], "SQL :5432", 910, 384)
    d.arrow([(786, 410), (900, 410), (900, 560), (1034, 560)], "Redis :6379", 906, 500, anchor="start")
    # 外向き通信は色付きの破線で区別する
    d.arrow([(760, 374), (760, 290), (1140, 290), (1140, 205), (1174, 205)], "外部 API 呼び出し", 950, 284, dashed=True, color=COLOR["compute"])
    d.arrow([(1226, 205), (1354, 205)], dashed=True, color=COLOR["compute"])
    d.arrow([(1406, 205), (1494, 205)], dashed=True, color=COLOR["compute"])
    d.arrow([(760, 462), (760, 714)], "SendMessage", 766, 690, anchor="start")
    d.arrow([(786, 740), (914, 740)], "イベント")
    d.arrow([(966, 740), (1094, 740)], "SendEmail")
    d.arrow([(326, 740), (434, 740)])
    d.arrow([(486, 740), (594, 740)], "PUT")
    return d


def operations() -> Diagram:
    d = Diagram(1600, 860, aria="アラームとセキュリティ検知は SNS から Chatbot 経由でチャットに届く。CloudTrail と VPC Flow Logs は S3 に保存される。GitHub Actions は OIDC ロールで CloudFormation、ECR、S3 にデプロイする。")

    d.band(30, 360, "通知", "アラーム / セキュリティ検知")
    d.icon("cloudwatch-alarm", 300, 100, "CloudWatch Alarm", "ALB 5xx / CPU")
    d.icon("sns-topic", 540, 100, "SNS", "運用トピック")
    d.icon("guardduty", 300, 240, "GuardDuty", "Finding")
    d.icon("config", 300, 330, "Config", "変更通知", side="left")
    d.icon("eventbridge-rule", 540, 285, "EventBridge", "ルール")
    d.icon("sns-topic", 720, 285, "SNS", "セキュリティトピック")
    d.icon("chatbot", 900, 200, "Chatbot")
    d.ext(1140, 200, "チャット", "通知チャンネル", text="#", fill="#4A154B")
    d.arrow([(326, 100), (514, 100)])
    d.arrow([(566, 100), (840, 100), (840, 192), (874, 192)])
    d.arrow([(326, 248), (514, 280)], "Finding", 420, 254)
    d.arrow([(326, 322), (514, 292)], "変更", 420, 318)
    d.arrow([(566, 285), (694, 285)])
    d.arrow([(746, 285), (840, 285), (840, 208), (874, 208)])
    d.arrow([(926, 200), (1114, 200)], "投稿")

    d.band(410, 170, "監査ログ")
    d.icon("cloudtrail", 300, 480, "CloudTrail", "管理イベント")
    d.icon("s3", 540, 480, "S3", "Object Lock")
    d.icon("vpc-flow-logs", 800, 480, "VPC Flow Logs")
    d.icon("s3", 1040, 480, "S3", "フローログ")
    d.arrow([(326, 480), (514, 480)], "配信")
    d.arrow([(826, 480), (1014, 480)], "配信")

    d.band(600, 240, "CI/CD")
    d.ext(300, 760, "GitHub Actions", "ワークフロー", text="CI", fill="#24292F")
    d.icon("iam-role", 540, 760, "IAM Role", "OIDC デプロイロール")
    d.icon("cloudformation", 800, 760, "CloudFormation")
    d.icon("ecr", 1060, 760, "ECR")
    d.icon("s3", 1320, 760, "S3", "SPA 静的資産")
    d.arrow([(326, 760), (514, 760)], "AssumeRoleWithWebIdentity", 420, 752)
    d.arrow([(540, 734), (540, 680), (1320, 680)], head=False)
    d.arrow([(800, 680), (800, 732)], "deploy", 806, 708, anchor="start")
    d.arrow([(1060, 680), (1060, 732)], "push", 1066, 708, anchor="start")
    d.arrow([(1320, 680), (1320, 732)], "sync", 1326, 708, anchor="start")
    return d


def main(out):
    stacks = [
        ("network", "VPC、サブネット、NAT Gateway、VPC Flow Logs"),
        ("data", "Aurora PostgreSQL、ElastiCache"),
        ("api", "ALB、ECS Fargate サービス"),
        ("frontend", "CloudFront、WAF、S3"),
        ("async", "SQS、通知ワーカー Lambda、日次集計 Lambda、EventBridge Scheduler"),
        ("monitoring", "CloudWatch Alarm、SNS、Chatbot"),
    ]
    html = page(
        "予約サービス デプロイメント図（作例）",
        "架空のシステムの作例です。アイコンは AWS Architecture Icons の公式 SVG を埋め込んでいます。",
        [
            ("1. ランタイム構成", runtime(), "利用者は CloudFront から入り、画面は S3、API は ALB 経由で Private Subnet の ECS に届きます。外部への通信は NAT Gateway を通ります。"),
            ("2. 運用・監視・CI/CD", operations(), "通知はすべて SNS → Chatbot でチャットに届きます。デプロイは GitHub Actions が OIDC ロールで行います。"),
        ],
        [("3. スタック一覧", table(["スタック", "主なリソース"], stacks))],
    )
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
