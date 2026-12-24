# 日数計算機

- 入力した日付と今日の差分を日数で表示（差分が1年以上なら年数を併記）
- 紀元前999年〜西暦9999年に対応（紀元前の年は負数で入力）

**https://datecalc.duckdns.org/**

<br>

---

## 構築概要

- AWS EC2上にNginx（リバースプロキシとTLS終端）を含むコンテナ構成を構築
- 稼働中のAWS環境をTerraformでコード化し、Gitによる構成管理を実現
- GitHub ActionsでCI/CDを構築し、テストからデプロイまでを自動化
- OIDCとSSMを使用し、アクセスキーやSSH鍵をGitHubに保存しないデプロイを実現
- デプロイ後のスモークテストと失敗時の自動ロールバックを実装

<br>

---

## 使用技術

<br>

| 分類 | 技術 |
|---|---|
| AWS | EC2、IAM (OIDC)、Systems Manager (SSM)、CloudWatch Logs |
| インフラ | Terraform、Docker、Docker Compose、Nginx、Let's Encrypt (Certbot) |
| CI/CD | GitHub Actions、GitHub Container Registry (GHCR) |
| アプリ | Python、Flask、Gunicorn、pytest、HTML、CSS、JavaScript |

<br>

---

## AWS構成

<br>

<p align="center">
  <img src="docs/aws-architecture.svg" alt="AWS構成図" width="700">
</p>

<br>

---

## コンテナ構成

<br>

<p align="center">
  <img src="docs/container-architecture.svg" alt="コンテナ構成図" width="700">
</p>

<br>

| コンテナ | 役割 |
|---|---|
| **proxy** | ・TLS終端を行うリバースプロキシ（Nginx）<br>・443ポート：HTTPSを復号してappコンテナへ転送<br>・80ポート：ACMEチャレンジ（証明書の発行・更新時のドメイン確認）の受付<br>・80ポート：HTTPSへのリダイレクト<br>・6時間ごとに自動リロードして更新後の証明書を反映 |
| **app** | ・アプリ本体（Gunicorn + Flask + 計算ロジック）<br>・8000ポート：外部からはproxyコンテナ経由でのみアクセス可能 |
| **cert** | ・証明書の自動更新（Certbot）<br>・12時間ごとに更新を試行<br>・有効期間が残り3分の1以下（既定値）の場合に更新<br>・初回発行は対象外（bootstrap-https.shで実施） |

<br>

---

## CI/CDパイプライン

<br>

<p align="center">
  <img src="docs/cicd-pipeline.svg" alt="CI/CDパイプライン図" width="700">
</p>

<br>

---

## ユニットテスト

### 計算ロジック（test_DateCalc.py）

| 分類 | 件数 |
|---|---|
| 今日・曜日 | 2 |
| 日付の妥当性 | 7 |
| 年の変換・表示 | 2 |
| 日数差・表示 | 2 |
| 計算（正常） | 19 |
| 計算（エラー） | 2 |
| 戻り値の形式 | 1 |
| 暦の内部計算 | 8 |
| HTMLとの整合 | 1 |
| 小計 | 44 |

### Webサーバー（test_DateCalc_server.py）

| 分類 | 件数 |
|---|---|
| 画面 | 1 |
| 今日の取得 | 1 |
| 計算（正常） | 2 |
| 計算（エラー） | 2 |
| 入力エラー | 8 |
| 応答形式 | 1 |
| 公開範囲 | 4 |
| 小計 | 19 |

### 合計：63件

<br>

---

## ファイル構成

<br>

```
datecalc/
├── .github/
│   └── workflows/
│       └── cicd.yml                # GitHub Actions（CI/CD）
│
├── app/
│   ├── src/
│   │   ├── DateCalc.py             # 計算ロジック
│   │   ├── DateCalc_server.py      # Flask Webサーバー（API・HTML配信）
│   │   └── wsgi.py                 # Gunicornエントリポイント
│   ├── static/
│   │   └── DateCalc.html           # Webフロントエンド
│   ├── tests/
│   │   ├── test_DateCalc.py        # ユニットテスト（計算ロジック）
│   │   └── test_DateCalc_server.py # ユニットテスト（Webサーバー）
│   │
│   ├── .dockerignore               # Dockerビルド除外設定
│   ├── Dockerfile                  # appコンテナイメージ用
│   ├── gunicorn.conf.py            # Gunicorn設定
│   ├── pytest.ini                  # pytest設定
│   ├── requirements-dev.txt        # 開発用依存パッケージ（pytest・pytest-cov）
│   └── requirements.txt            # 依存パッケージ（flask・gunicorn）
│
├── docs/
│   ├── aws-architecture.svg        # AWS構成図
│   ├── cicd-pipeline.svg           # CI/CDパイプライン図
│   └── container-architecture.svg  # コンテナ構成図
│
├── proxy/
│   ├── Dockerfile                  # proxyコンテナイメージ用
│   └── nginx.conf.template         # リバースプロキシ設定（TLS終端）
│
├── scripts/
│   └── bootstrap-https.sh          # HTTPS初回セットアップスクリプト
│
├── terraform/
│   ├── .terraform.lock.hcl         # プロバイダーのバージョン固定
│   ├── ec2.tf                      # EC2・Elastic IP
│   ├── iam.tf                      # IAMロール・OIDCプロバイダー
│   ├── logs.tf                     # ロググループ（CloudWatch Logs）
│   ├── security_group.tf           # セキュリティグループ
│   ├── variables.tf                # 変数定義
│   └── versions.tf                 # Terraform設定（バージョン・バックエンド）
│
├── .gitattributes                  # 改行コード設定（LF固定）
├── .gitignore                      # Git管理除外設定
├── docker-compose.yml              # コンテナ構成定義
├── LICENSE                         # MITライセンス
└── README.md                       # プロジェクト説明
```

<br>
<br>
<br>

---

Copyright (c) 2026 Horikawa Takato<br>
Released under the MIT License
