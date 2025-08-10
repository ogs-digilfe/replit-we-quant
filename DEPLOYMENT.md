# WE-QUANTS Deployment Guide

## Production Deployment

このアプリケーションはReplit上でGunicornを使用して本番環境に展開されています。

### Environment Variables

以下の環境変数が必要です：

```bash
DATABASE_URL=postgresql://username:password@host:port/database
SESSION_SECRET=your-secret-key-here
```

### Database Setup

PostgreSQLデータベースが必要です。アプリケーション起動時に自動的にテーブルが作成されます。

### Production URL

本番環境URL: https://we-quants-ogs-digilife.replit.app

### Admin Access

管理者アカウントでログイン後、以下の機能が利用可能です：
- ユーザー管理
- パスフレーズ管理
- ファイルアップロード
- システム監視

### API Access

REST APIエンドポイント:
- `/api/files` - ファイル一覧
- `/api/download/<filename>` - ファイルダウンロード
- `/api/user-info` - ユーザー情報
- `/api/generate-api-key` - APIキー生成

認証にはAPIキーヘッダー `X-API-Key` を使用します。