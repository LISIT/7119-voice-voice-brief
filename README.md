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

## 注意事項

- `streamlit` コマンドは使用できません。必ず `python3 -m streamlit` を使用してください。
- 音声生成にはインターネット接続が必要です（gTTSを使用）。
- パソコンのブラウザで `http://localhost:8501` が自動的に開きます。
- スマホからアクセスする場合は、パソコンとスマホが**同じWi-Fiネットワーク**に接続されている必要があります。
