import streamlit as st
from gtts import gTTS
from io import BytesIO

st.set_page_config(page_title="救急説明アシスタント", layout="centered")
st.title("救急説明アシスタント")
st.caption("#7119にそのまま読める音声要約")

place = st.text_input("お住まいの市区町村（例：品川区）")
age = st.number_input("年齢", min_value=0, max_value=120, value=40)
who = st.radio("誰の症状ですか？", ["本人", "家族（代理）"])
since = st.text_input("いつから？（例：2時間前 / 昨夜から）")
symptom = st.text_area("症状（短く要点だけ）", height=120)
history = st.text_input("持病・服薬（なければ「なし」）", value="なし")

if st.button("説明文を作成して音声を生成"):
    text = f"""こちらは{place}に住む{age}歳の{who}です。
{since}から、{symptom}があります。
持病や服薬は{history}です。"""

    st.subheader("読み上げ原稿（このまま読めます）")
    st.write(text)

    try:
        # gTTSで音声を生成
        st.info("音声を生成中...")
        tts = gTTS(text=text, lang="ja")
        audio_buffer = BytesIO()
        tts.write_to_fp(audio_buffer)
        
        # バッファのサイズを確認
        audio_buffer.seek(0, 2)  # 末尾に移動
        buffer_size = audio_buffer.tell()
        audio_buffer.seek(0)  # 先頭に戻る
        
        if buffer_size == 0:
            st.error("音声データの生成に失敗しました。バッファが空です。")
            st.info("Google Text-to-Speechサービスへの接続を確認してください。")
            st.stop()
        
        st.success(f"音声を生成しました（{buffer_size} バイト）")
        
        st.subheader("音声")
        # iOS Safariでも動作するようにformatを明示的に指定せず、デフォルトの動作に任せる
        st.audio(audio_buffer, format="audio/mpeg")
        
    except Exception as e:
        error_msg = str(e)
        st.error(f"音声生成エラー: {error_msg}")
        
        # より詳細なエラー情報を表示
        if "Connection" in error_msg or "network" in error_msg.lower():
            st.info("⚠️ インターネット接続を確認してください。gTTSはGoogleのサービスに接続する必要があります。")
        elif "timeout" in error_msg.lower():
            st.info("⚠️ タイムアウトエラーが発生しました。しばらく待ってから再度お試しください。")
        else:
            st.info("⚠️ 詳細なエラー情報: " + error_msg)
            st.info("インターネット接続を確認してください。gTTSはインターネット接続が必要です。")

