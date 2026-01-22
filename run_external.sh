#!/bin/bash
cd "$(dirname "$0")"

# 既存のStreamlitプロセスを停止
pkill -f "streamlit run" 2>/dev/null || true
lsof -ti:8501 2>/dev/null | xargs kill -9 2>/dev/null || true

# cloudflaredをチェック
if ! command -v cloudflared &> /dev/null; then
    echo "⚠️  cloudflaredがインストールされていません"
    echo ""
    echo "インストール方法（Homebrewを使用）:"
    echo "  brew install cloudflare/cloudflare/cloudflared"
    echo ""
    echo "または、ngrokを使用する場合は:"
    echo "  brew install ngrok"
    echo ""
    exit 1
fi

echo ""
echo "=========================================="
echo "🌐 外部アクセス用アプリケーションを起動中..."
echo "=========================================="
echo ""

# Streamlitをバックグラウンドで起動
python3 -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 > /tmp/streamlit.log 2>&1 &
STREAMLIT_PID=$!

echo "⏳ Streamlitアプリを起動中..."
# Streamlitがポート8501でリスニングするまで待つ（最大15秒）
STREAMLIT_READY=0
for i in {1..15}; do
    sleep 1
    if lsof -i :8501 > /dev/null 2>&1; then
        STREAMLIT_READY=1
        break
    fi
done

if [ $STREAMLIT_READY -eq 1 ]; then
    echo "🚀 Streamlitを起動しました（PID: $STREAMLIT_PID）"
else
    echo "⚠️  Streamlitの起動に時間がかかっていますが、続行します..."
fi
echo ""
echo "📡 Cloudflare Tunnelを開始しています..."
echo "   外部アクセス用URLが生成されます..."
echo ""
echo "⚠️  停止するには Ctrl+C を押してください"
echo "=========================================="
echo ""

# Cloudflare Tunnelを起動（外部アクセス用URLを生成）
echo ""
echo "📡 Cloudflare Tunnelを起動しています..."
echo "   外部アクセス用URLが生成されますので、少々お待ちください..."
echo ""

# ログファイルをクリア
rm -f /tmp/cloudflared.log

# cloudflaredをバックグラウンドで起動（出力をログファイルにも記録）
cloudflared tunnel --url http://localhost:8501 > /tmp/cloudflared.log 2>&1 &
CLOUDFLARED_PID=$!

# URLが表示されるまで待つ（最大15秒）
URL=""
for i in {1..15}; do
    sleep 1
    if [ -f /tmp/cloudflared.log ]; then
        # cloudflaredの出力からURLを抽出
        URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' /tmp/cloudflared.log | head -1)
        if [ ! -z "$URL" ]; then
            break
        fi
    fi
done

# URLが取得できた場合、表示する
if [ ! -z "$URL" ]; then
    echo ""
    echo "=========================================="
    echo "✅ 外部アクセス用URLが生成されました！"
    echo "=========================================="
    echo ""
    echo "🌐 外部ユーザーがアクセスするURL:"
    echo "   $URL"
    echo ""
    echo "📋 このURLをコピーして外部ユーザーに共有してください"
    echo ""
    echo "⚠️  停止するには Ctrl+C を押してください"
    echo "=========================================="
    echo ""
else
    echo ""
    echo "⚠️  URLの取得に時間がかかっています..."
    echo "   cloudflaredの出力を確認してください"
    echo ""
    if [ -f /tmp/cloudflared.log ]; then
        echo "最新のログ出力:"
        tail -5 /tmp/cloudflared.log
        echo ""
    fi
fi

# cloudflaredプロセスを待機（Ctrl+Cで停止されるまで）
wait $CLOUDFLARED_PID

# クリーンアップ
kill $STREAMLIT_PID 2>/dev/null || true
kill $CLOUDFLARED_PID 2>/dev/null || true
rm -f /tmp/cloudflared.log