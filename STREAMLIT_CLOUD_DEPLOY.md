# Streamlit Cloud デプロイガイド

このアプリをStreamlit Cloudで一般公開するための詳細な手順です。

## 📋 前提条件

1. **GitHubアカウント**（無料）
2. **Streamlit Cloudアカウント**（無料）
   - https://share.streamlit.io/ でサインアップ可能
   - GitHubアカウントでログイン

## 🚀 デプロイ手順

### ステップ1: コードをGitHubにプッシュ

```bash
# 変更をコミット
git add -A
git commit -m "Phase1対応: URLクエリパラメータでAI機能を制御"

# GitHubにプッシュ
git push origin main
```

### ステップ2: Streamlit Cloudにアクセス

1. **Streamlit Cloudにログイン**
   - https://share.streamlit.io/ にアクセス
   - 「Sign in」をクリック
   - GitHubアカウントでログイン

2. **新しいアプリを作成**
   - ダッシュボードで「New app」をクリック
   - または https://share.streamlit.io/ の右上の「Deploy an app」をクリック

### ステップ3: アプリの設定

以下の情報を入力します：

#### 基本設定

- **Repository（リポジトリ）**: 
  - ドロップダウンからあなたのGitHubリポジトリを選択
  - 例: `your-username/7119-voice-voice-brief`

- **Branch（ブランチ）**: 
  - `main` を選択（デフォルト）

- **Main file path（メインファイル）**: 
  - `app.py` を入力（デフォルト）

- **App URL（アプリURL）**: 
  - 自動生成されます（例: `https://your-app-name.streamlit.app`）
  - カスタムURLを設定することも可能

#### 高度な設定（Advanced settings）

「Advanced settings」をクリックして展開：

- **Python version**: 
  - `3.9` または `3.10` を選択（推奨: `3.10`）

- **Secrets（シークレット）**: 
  - 以下の形式で環境変数を設定できます：

```toml
GEMINI_API_KEY = "your-gemini-api-key-here"
GOOGLE_MAPS_API_KEY = "your-google-maps-api-key-here"
```

**注意**: 
- `GEMINI_API_KEY` は `?ai=on` パラメータでAI機能を使用する場合のみ必要
- `GOOGLE_MAPS_API_KEY` は医療機関検索の精度向上用（オプション）
- どちらも設定しなくても、アプリは正常に動作します

### ステップ4: デプロイ

1. 「Deploy!」ボタンをクリック
2. デプロイが完了するまで待ちます（通常1-2分）
3. デプロイが完了すると、自動的にアプリが開きます

## 🔗 アプリのURL

デプロイが完了すると、以下のようなURLが生成されます：

```
https://your-app-name.streamlit.app
```

このURLを誰でもアクセスできるようになります。

## 🎯 使用方法

### 通常モード（無料・軽量）

```
https://your-app-name.streamlit.app
```

- テンプレートベースの台本生成
- APIキー不要
- 完全無料

### AI機能を有効にする場合

```
https://your-app-name.streamlit.app/?ai=on
```

- より自然な日本語で台本を生成
- `GEMINI_API_KEY` がSecretsに設定されている必要があります
- UI上には「有料」「高度AI」などの表現は表示されません

## 🔧 トラブルシューティング

### エラー: "You do not have access to this app or it does not exist"

**原因**: 
- アプリがまだデプロイされていない
- リポジトリ名やブランチ名が間違っている
- アクセス権限がない

**解決方法**:
1. Streamlit Cloudダッシュボードでアプリの状態を確認
2. リポジトリ名とブランチ名が正しいか確認
3. デプロイログを確認（「Manage app」→「Logs」）

### エラー: "ModuleNotFoundError"

**原因**: 
- `requirements.txt` に必要なパッケージが記載されていない

**解決方法**:
1. `requirements.txt` を確認
2. 不足しているパッケージを追加
3. 再度デプロイ

### エラー: "ImportError: cannot import name 'generate_script_with_ai'"

**原因**: 
- `ai_helpers.py` がGitHubにプッシュされていない

**解決方法**:
```bash
git add ai_helpers.py
git commit -m "Add ai_helpers.py"
git push origin main
```

### アプリが更新されない

**原因**: 
- キャッシュの問題
- デプロイが完了していない

**解決方法**:
1. Streamlit Cloudダッシュボードで「⋮」メニューから「Reboot app」をクリック
2. ブラウザのキャッシュをクリア（Ctrl+Shift+R または Cmd+Shift+R）

## 📝 デプロイ後の確認事項

1. ✅ アプリが正常に起動するか
2. ✅ 通常モードで台本生成が動作するか
3. ✅ 音声生成が動作するか
4. ✅ 医療機関検索が動作するか
5. ✅ `?ai=on` パラメータでAI機能が動作するか（APIキー設定時）

## 🔄 コードを更新する場合

1. ローカルでコードを変更
2. GitHubにプッシュ:
   ```bash
   git add -A
   git commit -m "Update: 変更内容"
   git push origin main
   ```
3. Streamlit Cloudが自動的に再デプロイします（通常30秒-1分）

## 🔐 セキュリティ注意事項

- **APIキーは絶対にコードに直接書かないでください**
- Secrets機能を使用して環境変数として設定してください
- 公開リポジトリの場合、APIキーがコミットされていないか確認してください

## 📞 サポート

問題が発生した場合：
1. Streamlit Cloudのログを確認（「Manage app」→「Logs」）
2. GitHubのIssuesで報告
3. Streamlit Community Forumで質問
