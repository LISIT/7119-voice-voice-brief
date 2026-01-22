#!/bin/bash
cd "$(dirname "$0")"

# 既存のStreamlitプロセスを停止
pkill -f "streamlit run" 2>/dev/null || true
lsof -ti:8501 2>/dev/null | xargs kill -9 2>/dev/null || true

# ngrokをチェック
if ! command -v ngrok &> /dev/null; then
    echo "⚠️  ngrokがインストールされていません"
    echo ""
    echo "インストール方法:"
    echo "  brew install ngrok"
    echo ""
    echo "または、https://ngrok.com/ からダウンロードしてください"
    echo ""
    echo "ngrokを使用するには、無料アカウントの作成と認証が必要です:"
    echo "  1. https://ngrok.com/ でアカウントを作成"
    echo "  2. ngrok config add-authtoken <YOUR_TOKEN>"
    echo ""
    exit 1
fi

echo ""
echo "=========================================="
echo "🌐 外部アクセス用アプリケーションを起動中..."
echo "=========================================="
echo ""

# Streamlitをバックグラウンドで起動
python3 -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 &
STREAMLIT_PID=$!

# Streamlitが起動するまで少し待つ
sleep 3

echo "🚀 Streamlitを起動しました（PID: $STREAMLIT_PID）"
echo ""
echo "📡 ngrokトンネルを開始しています..."
echo "   外部アクセス用URLが生成されます..."
echo ""
echo "⚠️  停止するには Ctrl+C を押してください"
echo "=========================================="
echo ""

# ngrokトンネルを起動（外部アクセス用URLを生成）
ngrok http 8501

# クリーンアップ
kill $STREAMLIT_PID 2>/dev/null || true
pkill -f ngrok 2>/dev/null || true
