#!/bin/bash
# GitHubにプッシュするためのスクリプト
# 使用方法: ./push_to_github.sh YOUR_PERSONAL_ACCESS_TOKEN

if [ -z "$1" ]; then
    echo "使用方法: ./push_to_github.sh YOUR_PERSONAL_ACCESS_TOKEN"
    echo ""
    echo "Personal Access Tokenを引数として指定してください"
    exit 1
fi

TOKEN=$1

# リモートURLをトークン付きに設定
git remote set-url origin https://LISIT:${TOKEN}@github.com/LISIT/7119-voice-voice-brief.git

# プッシュを実行
echo "GitHubにプッシュしています..."
git push -u origin main

# セキュリティのため、トークンをURLから削除（通常のURLに戻す）
git remote set-url origin https://LISIT@github.com/LISIT/7119-voice-voice-brief.git

echo ""
echo "完了しました！"
echo "⚠️  セキュリティのため、トークンはURLから削除されました"
