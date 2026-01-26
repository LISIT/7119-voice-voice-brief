# 救急説明アシスタント

#7119にそのまま読める音声要約を生成するStreamlitアプリケーション

## インストール

```bash
pip3 install -r requirements.txt
```

## 実行方法

**重要：** `streamlit` コマンドではなく、`python3 -m streamlit` を使用してください。

### 方法1: スクリプトを使用（推奨）

```bash
./run.sh
```

スクリプトを実行すると、スマホからアクセスできるURLが表示されます。

### 方法2: 直接コマンドで実行

```bash
python3 -m streamlit run app.py --server.address 0.0.0.0
```

## 📱 スマホからアクセスする方法

1. パソコンとスマホを**同じWi-Fiネットワーク**に接続してください
2. `./run.sh` を実行すると、ローカルIPアドレスが表示されます（例：`http://192.168.4.48:8501`）
3. スマホのブラウザでそのURLを開いてください

**注意：** 初回実行時にmacOSのファイアウォールで許可を求められる場合があります。その場合は「許可」を選択してください。

## 🌐 外部（インターネット）からアクセスする方法

外部からアクセスできるようにするには、以下のツールのいずれかを使用してください。

### 方法1: Cloudflare Tunnel（推奨・無料・アカウント不要）

1. **Cloudflaredをインストール:**
   ```bash
   brew install cloudflare/cloudflare/cloudflared
   ```

2. **外部アクセス用スクリプトを実行:**
   ```bash
   ./run_external.sh
   ```

3. **表示されたURLを友達に共有**（例：`https://xxx.trycloudflare.com`）

### 方法2: ngrok（無料プランあり・アカウント必要）

1. **ngrokをインストール:**
   ```bash
   brew install ngrok
   ```

2. **ngrokのアカウントを作成と認証:**
   - https://ngrok.com/ で無料アカウントを作成
   - ダッシュボードからauthtokenをコピー
   - ターミナルで認証:
     ```bash
     ngrok config add-authtoken <YOUR_TOKEN>
     ```

3. **外部アクセス用スクリプトを実行:**
   ```bash
   ./run_external_ngrok.sh
   ```

4. **表示されたURLを友達に共有**（例：`https://xxx.ngrok.io`）

**⚠️ セキュリティ注意事項:**
- 外部公開すると、URLを知っている誰でもアクセスできます
- 一時的な共有用途に限定してください
- 共有が終わったら必ず停止してください（Ctrl+C）

## 停止方法

アプリケーションを停止するには、実行中のターミナルで `Ctrl+C` を押してください。

別のターミナルから停止する場合：

```bash
pkill -f "streamlit run"
```

## 🤖 AI機能（オプション）

このアプリは**APIキーなしでも使用できます**。デフォルトでは、テンプレートベースで自然な日本語の台本を生成します。

### AI機能を有効にする場合（より自然な日本語）

1. **Google Gemini APIキーを取得（無料）:**
   - https://aistudio.google.com/apikey にアクセス
   - Googleアカウントでログイン
   - 「Create API Key」をクリックしてAPIキーを取得

2. **環境変数を設定して起動:**
   ```bash
   export GEMINI_API_KEY="your-api-key-here"
   export USE_AI=1
   ./run_external.sh
   ```

**注意:** APIキーがなくても、アプリは正常に動作します。AI機能はオプションです。

## 🏥 医療機関検索機能（無料・APIキー不要）

住所を入力すると、近隣の救急対応医療機関を検索・表示する機能があります。

### 使用方法

**APIキーは不要です！** OpenStreetMap（無料・オープンソース）を使用しているため、誰でもすぐに使えます。

1. アプリを起動
2. 「🏥 近隣の救急対応医療機関を検索」セクションで住所を入力
3. 「🔍 医療機関を検索」ボタンをクリック

### オプション：Google Maps APIを使用する場合

より詳細な情報が必要な場合は、Google Maps APIキーを設定すると、OpenStreetMapとGoogle Mapsの両方の結果を表示できます。

1. **Google Maps Platform APIキーを取得:**
   - https://console.cloud.google.com/ にアクセス
   - プロジェクトを作成（または既存のプロジェクトを選択）
   - 「APIとサービス」→「ライブラリ」から以下を有効化:
     - Geocoding API
     - Places API
   - 「認証情報」→「認証情報を作成」→「APIキー」でAPIキーを取得

2. **環境変数を設定して起動:**
   ```bash
   export GOOGLE_MAPS_API_KEY="your-api-key-here"
   ./run_external.sh
   ```

**注意事項:**
- この機能は医療機関情報の提示のみを行います。診断や受診指示は行いません。
- 胸痛・意識障害など緊急度が高い場合は、まず119番または#7119を優先してください。
- 住所は検索にのみ使用され、保存やログには記録されません。
- **APIキーがなくても、医療機関検索機能は正常に動作します**（OpenStreetMapを使用）。

## 注意事項

- `streamlit` コマンドは使用できません。必ず `python3 -m streamlit` を使用してください。
- 音声生成にはインターネット接続が必要です（gTTSを使用）。
- **APIキーは不要です**。デフォルトで動作します。
- パソコンのブラウザで `http://localhost:8501` が自動的に開きます。
- スマホからアクセスする場合は、パソコンとスマホが**同じWi-Fiネットワーク**に接続されている必要があります。
