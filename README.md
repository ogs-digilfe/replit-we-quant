# WE-QUANTS Financial Data Portal

WE-QUANTSは、金融データファイル（Parquet形式）の管理と配布を行うFlaskベースのWebアプリケーションです。ロールベースのアクセス制御により、ユーザーのメンバーシップステータスに基づいて異なるレベルのデータアクセスを提供します。

## 主な機能

### ユーザー管理
- **ロールベースアクセス制御**: ゲスト、メンバー、管理者の3つの役割
- **デュアル認証**: Webセッション認証とAPIキー認証
- **パスフレーズベースの会員登録**: 安全な会員登録システム
- **アカウント管理**: ダウンロード制限とアカウントステータスの追跡

### ファイル管理
- **階層ストレージ**: ゲストとメンバー用の分離されたディレクトリ
- **ファイルメタデータ追跡**: 管理されるすべてのファイルのデータベース記録
- **アクセス制御**: ロールベースのファイルアクセス制限
- **ファイルアップロード**: WebインターフェースとREST APIでのファイル管理

### API システム
- **REST エンドポイント**: ファイル一覧とダウンロードのプログラマティックアクセス
- **APIキー管理**: 安全なキー生成と検証
- **レート制限**: ダウンロード数の追跡と実行
- **認証ミドルウェア**: 保護されたエンドポイント用のAPIキー検証

### 管理者インターフェース
- **ユーザー管理**: ユーザーアカウントの完全なCRUD操作
- **ファイル管理**: データファイルのアップロード、整理、管理
- **パスフレーズ管理**: 会員登録コードの作成と管理
- **システム監視**: ユーザー活動ログとシステム統計

## 技術スタック

- **バックエンド**: Flask with SQLAlchemy ORM
- **データベース**: PostgreSQL
- **認証**: Flask-Login（セッション）、APIキーベース（プログラマティックアクセス）
- **フロントエンド**: Bootstrap 5、vanilla JavaScript
- **タスクスケジューリング**: APScheduler
- **データ処理**: Pandas、PyArrow（Parquetファイル処理）

## セットアップと実行

### 必要な環境変数

```bash
DATABASE_URL=postgresql://username:password@localhost/database_name
SESSION_SECRET=your-secret-key-here
```

### インストールと実行

```bash
# 依存関係のインストール
pip install -r requirements.txt

# データベースの設定
python db_migrate.py

# アプリケーションの起動
gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
```

## ディレクトリ構造

```
├── data/
│   ├── guest/          # ゲストユーザー用ファイル
│   └── member/         # メンバーユーザー用ファイル
├── templates/          # HTMLテンプレート
│   ├── admin/          # 管理者用ページ
│   └── member/         # メンバー用ページ
├── static/             # 静的ファイル (CSS, JS)
├── main.py             # アプリケーションエントリーポイント
├── app.py              # Flask アプリケーション設定
├── models.py           # データベースモデル
├── routes.py           # Webルート
├── api.py              # API エンドポイント
├── auth.py             # 認証機能
└── utils.py            # ユーティリティ関数
```

## API エンドポイント

### 認証
- `GET /api/user-info` - ユーザー情報の取得
- `POST /api/generate-api-key` - APIキーの生成

### ファイル操作
- `GET /api/files` - 利用可能ファイルの一覧取得
- `GET /api/download/<filename>` - ファイルのダウンロード

### 管理者機能
- `GET /api/admin/users` - ユーザー一覧の取得
- `POST /api/admin/users` - 新規ユーザーの作成
- パスフレーズ管理エンドポイント

## セキュリティ機能

- Werkzeugパスワードハッシュ化
- UUID ベースのAPIキー
- セッション管理（Flask-Login）
- 入力検証とサニタイゼーション
- ロールベースアクセス制御

## ライセンス

このプロジェクトは[ライセンス]の下で公開されています。

---

**WE-QUANTS Financial Data Portal** - 金融データ管理のための包括的なWebアプリケーション

最終更新: 2025年8月10日