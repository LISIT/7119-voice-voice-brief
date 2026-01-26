"""
AI関連のヘルパー関数
Streamlit Cloudで公開する際、?ai=on パラメータで有効化される
"""

import os

# Google Gemini API（無料枠あり）
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# APIキーは環境変数から取得
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")


def generate_script_with_ai(prompt, mode="通常", enabled=False):
    """Google Gemini APIを使って自然な日本語の台本を生成（無料）"""
    if not enabled or not GEMINI_AVAILABLE or not GEMINI_API_KEY:
        return None
    
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-1.5-flash')  # 無料で高速なモデル
        
        system_prompt = """あなたは#7119（救急通報）に伝えるための説明台本を作成するアシスタントです。
以下のルールを厳守してください：
- 診断や断定は絶対にしない（例：「心肺停止」などは言わない）
- 30-45秒で読み上げられる長さにする（100文字程度）
- 自然で聞き取りやすい日本語にする
- 簡潔で分かりやすく
- 事実のみを伝える"""
        
        full_prompt = f"{system_prompt}\n\n{prompt}"
        
        response = model.generate_content(
            full_prompt,
            generation_config={
                "temperature": 0.7,
                "max_output_tokens": 200,
            }
        )
        
        return response.text.strip()
    except Exception as e:
        # エラー時は静かにNoneを返す（フォールバック処理は呼び出し側で行う）
        return None


def polish_department_suggestion_with_ai(departments, red_flags, script_text, enabled=False):
    """AI（Gemini）で診療科候補の説明文を整える（オプション）"""
    if not enabled or not GEMINI_AVAILABLE or not GEMINI_API_KEY:
        return None
    
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        dept_list = ", ".join([d["department"] for d in departments])
        flag_list = ", ".join(red_flags) if red_flags else "なし"
        
        prompt = f"""以下の診療科候補と症状について、患者さんに分かりやすく、かつ診断や断定をしないように注意して説明文を作成してください。

診療科候補: {dept_list}
緊急症状のキーワード: {flag_list}
台本の一部: {script_text[:200]}

要件：
- 診断や断定は絶対にしない（「◯◯科に行け」などと言わない）
- 「可能性のある受診先候補」として提示する
- 迷ったら救急/総合診療を推奨
- 緊急症状がある場合は119/7119を優先することを明記
- 簡潔で分かりやすい日本語で

説明文を作成してください（200文字程度）："""
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return None
