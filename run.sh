#!/bin/bash
cd "$(dirname "$0")"

# 既存のStreamlitプロセスを停止
pkill -f "streamlit run" 2>/dev/null || true
lsof -ti:8501 2>/dev/null | xargs kill -9 2>/dev/null || true

# ローカルIPアドレスを取得
LOCAL_IP=$(ifconfig | grep "inet " | grep -v 127.0.0.1 | awk '{print $2}' | head -1)

if [ -z "$LOCAL_IP" ]; then
    LOCAL_IP="localhost"
fi

echo ""
echo "=========================================="
echo "🚀 アプリケーションを起動しています..."
echo "=========================================="
echo ""
echo "📱 スマホからアクセスするURL:"
echo "   http://$LOCAL_IP:8501"
echo ""
echo "💻 パソコンからアクセスするURL:"
echo "   http://localhost:8501"
echo ""
echo "⚠️  同じWi-Fiネットワークに接続していることを確認してください"
echo ""
echo "停止するには Ctrl+C を押してください"
echo "=========================================="
echo ""

# Streamlitを起動（すべてのネットワークインターフェースでリッスン）
python3 -m streamlit run app.py --server.headless true --server.address 0.0.0.0
