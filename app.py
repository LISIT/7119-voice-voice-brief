import streamlit as st
from gtts import gTTS
from io import BytesIO
import os
import json
import base64
from datetime import datetime
import requests
import math
import re

# AI関連のヘルパー関数をインポート
from ai_helpers import generate_script_with_ai, polish_department_suggestion_with_ai

# Google Maps API（オプション）
try:
    import googlemaps
    GOOGLE_MAPS_AVAILABLE = True
except ImportError:
    GOOGLE_MAPS_AVAILABLE = False

# 設定
SAVE_LAST_SCRIPT = int(os.getenv("SAVE_LAST_SCRIPT", "0"))  # デフォルトは保存OFF
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")

# URLクエリパラメータでAI機能を制御（?ai=on のときのみ有効）
USE_ADVANCED_AI = st.query_params.get("ai", "").lower() == "on"

# ページ設定（高齢者向けに大きく）
st.set_page_config(
    page_title="救急説明アシスタント",
    layout="centered",
    initial_sidebar_state="expanded"
)

# カスタムCSS（文字を大きく）
st.markdown("""
<style>
    .big-font {
        font-size: 24px !important;
        font-weight: bold;
    }
    .medium-font {
        font-size: 20px !important;
    }
    .stButton>button {
        font-size: 20px !important;
        height: 60px !important;
        padding: 10px 30px !important;
    }
    .emergency-button {
        font-size: 24px !important;
        height: 80px !important;
        padding: 15px 40px !important;
        margin: 10px 0 !important;
    }
</style>
""", unsafe_allow_html=True)

st.title("救急説明アシスタント")
st.caption("#7119にそのまま読める音声要約")

# セッション状態の初期化
if "last_script" not in st.session_state:
    st.session_state.last_script = None
if "current_mode" not in st.session_state:
    st.session_state.current_mode = "通常"
if "current_script" not in st.session_state:
    st.session_state.current_script = ""
if "current_mode_script" not in st.session_state:
    st.session_state.current_mode_script = ""

# 入力値の保持（通常モード）
if "normal_place" not in st.session_state:
    st.session_state.normal_place = ""
if "normal_age" not in st.session_state:
    st.session_state.normal_age = 40
if "normal_who" not in st.session_state:
    st.session_state.normal_who = "本人"
if "normal_since" not in st.session_state:
    st.session_state.normal_since = ""
if "normal_symptom" not in st.session_state:
    st.session_state.normal_symptom = ""
if "normal_history" not in st.session_state:
    st.session_state.normal_history = "なし"

# 入力値の保持（超救急モード）
if "emergency_place" not in st.session_state:
    st.session_state.emergency_place = ""
if "emergency_cb_1" not in st.session_state:
    st.session_state.emergency_cb_1 = False
if "emergency_cb_2" not in st.session_state:
    st.session_state.emergency_cb_2 = False
if "emergency_cb_3" not in st.session_state:
    st.session_state.emergency_cb_3 = False

# 関数：通常モードの台本生成
def build_script_normal(place, age, who, since, symptom, history):
    """通常モードの台本を生成（30-45秒）"""
    # AIを使用する場合（?ai=on のときのみ）
    if USE_ADVANCED_AI:
        prompt = f"""以下の情報から、#7119に伝えるための説明台本を作成してください。

場所: {place}
年齢: {age}歳
誰: {who}
いつから: {since}
症状: {symptom}
持病・服薬: {history}

30-45秒で読み上げられる長さで、自然な日本語の台本を作成してください。"""
        
        ai_script = generate_script_with_ai(prompt, "通常", enabled=USE_ADVANCED_AI)
        if ai_script:
            return ai_script
    
    # フォールバック（AI未使用またはエラー時）- より自然な日本語に改善
    # 年齢の表現を自然に
    if age == 0:
        age_text = "0歳"
    elif age < 10:
        age_text = f"{age}歳"
    else:
        age_text = f"{age}歳"
    
    # 持病・服薬の表現を自然に
    if history == "なし" or history == "" or history.lower() == "none":
        history_text = "持病や服薬は特にありません"
    else:
        history_text = f"持病や服薬は{history}です"
    
    # より自然な台本を生成
    text = f"""こちらは{place}に住む{age_text}の{who}です。
{since}から、{symptom}という症状があります。
{history_text}。"""
    return text

# 関数：超救急モードの台本生成
def build_script_emergency(place, selected_conditions):
    """超救急モードの台本を生成（30-45秒、診断や断定はしない）"""
    if not selected_conditions:
        return None
    
    # AIを使用する場合（?ai=on のときのみ）
    if USE_ADVANCED_AI:
        conditions_text = "、".join(selected_conditions)
        prompt = f"""以下の情報から、#7119に伝えるための緊急時の説明台本を作成してください。

場所: {place if place else "未指定"}
状況: {conditions_text}

重要：診断や断定は絶対にしないでください（例：「心肺停止」などは言わない）。
30-45秒で読み上げられる長さで、自然な日本語の台本を作成してください。"""
        
        ai_script = generate_script_with_ai(prompt, "超救急", enabled=USE_ADVANCED_AI)
        if ai_script:
            return ai_script
    
    # フォールバック（AI未使用またはエラー時）- より自然な日本語に改善
    # 選択された条件を自然な文章に変換
    if len(selected_conditions) == 1:
        conditions_text = selected_conditions[0]
    elif len(selected_conditions) == 2:
        conditions_text = f"{selected_conditions[0]}と{selected_conditions[1]}"
    else:
        conditions_text = "、".join(selected_conditions[:-1]) + f"、そして{selected_conditions[-1]}"
    
    # より自然な台本を生成
    if place:
        text = f"""こちらは{place}です。目の前に人が倒れています。状況は{conditions_text}という状態です。今すぐ助けが必要です。"""
    else:
        text = f"""目の前に人が倒れています。状況は{conditions_text}という状態です。今すぐ助けが必要です。"""
    
    return text

# 関数：台本を保存
def save_last_script(script_text, mode):
    """直近1件の台本を保存"""
    if not SAVE_LAST_SCRIPT:
        return
    
    script_data = {
        "script_text": script_text,
        "created_at": datetime.now().isoformat(),
        "mode": mode
    }
    
    # セッションに保存
    st.session_state.last_script = script_data
    
    # ローカルファイルにも保存（任意）
    os.makedirs("./data", exist_ok=True)
    with open("./data/last_script.json", "w", encoding="utf-8") as f:
        json.dump(script_data, f, ensure_ascii=False, indent=2)

# 関数：台本を読み込み
def load_last_script():
    """直近1件の台本を読み込み"""
    if not SAVE_LAST_SCRIPT:
        return None
    
    # セッションから読み込み
    if st.session_state.last_script:
        return st.session_state.last_script
    
    # ローカルファイルから読み込み
    if os.path.exists("./data/last_script.json"):
        try:
            with open("./data/last_script.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return None
    
    return None

# 関数：住所から緯度経度を取得（OpenStreetMap Nominatim - 無料・APIキー不要）
def geocode_address_osm(address):
    """住所を緯度経度に変換（OpenStreetMap Nominatim API使用）"""
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": address,
            "format": "json",
            "limit": 1,
            "countrycodes": "jp",  # 日本に限定
            "addressdetails": 1
        }
        headers = {
            "User-Agent": "Emergency-Assistant/1.0"  # 必須：User-Agentを設定
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        if data and len(data) > 0:
            lat = float(data[0]['lat'])
            lng = float(data[0]['lon'])
            return lat, lng
        return None, None
    except Exception as e:
        return None, None

# 関数：住所から緯度経度を取得（Google Maps - オプション）
def geocode_address_google(address, api_key):
    """住所を緯度経度に変換（Google Maps API使用）"""
    if not GOOGLE_MAPS_AVAILABLE or not api_key:
        return None, None
    
    try:
        gmaps = googlemaps.Client(key=api_key)
        geocode_result = gmaps.geocode(address)
        
        if geocode_result and len(geocode_result) > 0:
            location = geocode_result[0]['geometry']['location']
            return location['lat'], location['lng']
        return None, None
    except Exception as e:
        return None, None

# 関数：距離を計算（ハーバーサイン公式）
def calculate_distance(lat1, lon1, lat2, lon2):
    """2点間の距離を計算（km）"""
    R = 6371  # 地球の半径（km）
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

# 関数：周辺の救急対応医療機関を検索（OpenStreetMap Overpass API - 無料・APIキー不要）
def search_nearby_hospitals_osm(lat, lng, radius=10000, search_address=""):
    """周辺の救急対応医療機関を検索（OpenStreetMap Overpass API使用）"""
    try:
        # Overpass APIクエリ（半径はメートル単位）
        overpass_url = "https://overpass-api.de/api/interpreter"
        
        # 入力住所から市区町村を抽出（優先マッチング用、全国対応）
        search_city = ""
        search_prefecture = ""
        if search_address:
            # 都道府県を抽出（例：「東京都」「大阪府」「神奈川県」）
            prefecture_match = re.search(r'([都道府県]+)', search_address)
            if prefecture_match:
                # 都道府県名を抽出（「都」「府」「県」の前の文字列）
                prefecture_full_match = re.search(r'(.+?[都道府県])', search_address)
                if prefecture_full_match:
                    search_prefecture = prefecture_full_match.group(1)
            
            # 市区町村を抽出（例：「目黒区」「杉並区」「横浜市」「大阪市」など）
            city_match = re.search(r'([都道府県]?)([市区町村]+)', search_address)
            if city_match:
                search_city = city_match.group(2)  # 区名、市名、町名、村名
        
        # 段階的に半径を拡大（近い範囲から検索）
        all_hospitals = []
        seen_names = set()
        
        for search_radius in [3000, 5000, 10000, 15000]:  # 3km, 5km, 10km, 15km
            # クエリ：病院・救急・クリニックを検索
            query = f"""
            [out:json][timeout:30];
            (
              node["amenity"~"hospital|clinic|doctors"](around:{search_radius},{lat},{lng});
              way["amenity"~"hospital|clinic|doctors"](around:{search_radius},{lat},{lng});
              relation["amenity"~"hospital|clinic|doctors"](around:{search_radius},{lat},{lng});
            );
            out center;
            """
            
            try:
                response = requests.post(overpass_url, data=query, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                
                if 'elements' in data:
                    for element in data['elements']:
                        if 'tags' in element:
                            tags = element['tags']
                            name = tags.get('name', tags.get('name:ja', '名称不明'))
                            
                            # 重複を避ける
                            if name in seen_names or name == '名称不明':
                                continue
                            seen_names.add(name)
                            
                            # 座標を取得
                            if 'lat' in element and 'lon' in element:
                                place_lat = element['lat']
                                place_lng = element['lon']
                            elif 'center' in element:
                                place_lat = element['center']['lat']
                                place_lng = element['center']['lon']
                            else:
                                continue
                            
                            # 距離を計算
                            distance = calculate_distance(lat, lng, place_lat, place_lng)
                            
                            # 住所を取得
                            address_parts = []
                            hospital_city = ""
                            hospital_prefecture = ""
                            if 'addr:prefecture' in tags:
                                hospital_prefecture = tags['addr:prefecture']
                                address_parts.append(hospital_prefecture)
                            if 'addr:city' in tags:
                                hospital_city = tags['addr:city']
                                address_parts.append(hospital_city)
                            if 'addr:street' in tags:
                                address_parts.append(tags['addr:street'])
                            if 'addr:housenumber' in tags:
                                address_parts.append(tags['addr:housenumber'])
                            address = ' '.join(address_parts) if address_parts else tags.get('addr:full', '住所不明')
                            
                            # 電話番号
                            phone = tags.get('phone', tags.get('contact:phone', '電話番号不明'))
                            
                            # 入力住所の市区町村・都道府県と一致するかチェック（全国対応）
                            same_city = False
                            same_prefecture = False
                            
                            # 都道府県の一致チェック
                            if search_prefecture and hospital_prefecture:
                                # 「東京都」と「東京」など、部分一致も考慮
                                prefecture_short = search_prefecture.replace('都', '').replace('府', '').replace('県', '')
                                hospital_prefecture_short = hospital_prefecture.replace('都', '').replace('府', '').replace('県', '')
                                same_prefecture = (
                                    search_prefecture in hospital_prefecture or 
                                    hospital_prefecture in search_prefecture or
                                    prefecture_short in hospital_prefecture_short or
                                    hospital_prefecture_short in prefecture_short
                                )
                            
                            # 市区町村の一致チェック
                            if search_city and hospital_city:
                                same_city = (
                                    search_city in hospital_city or 
                                    hospital_city in search_city or
                                    search_city.replace('区', '').replace('市', '').replace('町', '').replace('村', '') in hospital_city or
                                    hospital_city.replace('区', '').replace('市', '').replace('町', '').replace('村', '') in search_city
                                )
                            
                            # 同じ都道府県かつ同じ市区町村の場合を最優先
                            priority_score = 0
                            if same_prefecture and same_city:
                                priority_score = 3  # 最優先
                            elif same_prefecture:
                                priority_score = 2  # 次に優先
                            elif same_city:
                                priority_score = 1  # その次
                            
                            hospital_info = {
                                'name': name,
                                'address': address,
                                'phone': phone,
                                'lat': place_lat,
                                'lng': place_lng,
                                '_distance': distance,
                                'amenity': tags.get('amenity', ''),
                                'emergency': tags.get('emergency', ''),
                                '_same_city': same_city,  # 同じ市区町村かどうか
                                '_same_prefecture': same_prefecture,  # 同じ都道府県かどうか
                                '_city': hospital_city,
                                '_prefecture': hospital_prefecture,
                                '_priority_score': priority_score  # 優先度スコア
                            }
                            all_hospitals.append(hospital_info)
                            
                            # 十分な数の病院が見つかったら終了
                            if len(all_hospitals) >= 50:
                                break
                
                # 十分な数の病院が見つかったら終了
                if len(all_hospitals) >= 50:
                    break
            except Exception as e:
                # エラーが発生しても次の検索を続ける
                continue
        
        # 優先度スコア（高い順）、その後距離でソート
        all_hospitals.sort(key=lambda x: (
            -x.get('_priority_score', 0),  # 優先度スコア（高い順）
            x.get('_distance', 999)  # 距離でソート
        ))
        return all_hospitals[:30]  # 最大30件返す（後でフィルタリング）
    except Exception as e:
        return []

# 関数：周辺の救急対応医療機関を検索（Google Maps - オプション）
def search_nearby_hospitals_google(lat, lng, api_key, radius=5000):
    """周辺の救急対応医療機関を検索（Google Maps API使用）"""
    if not GOOGLE_MAPS_AVAILABLE or not api_key:
        return []
    
    try:
        gmaps = googlemaps.Client(key=api_key)
        
        # 複数のキーワードで検索
        keywords = ["救急外来", "救急", "夜間休日", "Emergency Room", "ER"]
        all_results = []
        seen_place_ids = set()
        
        for keyword in keywords:
            try:
                places_result = gmaps.places_nearby(
                    location=(lat, lng),
                    radius=radius,
                    keyword=keyword,
                    type="hospital"
                )
                
                if 'results' in places_result:
                    for place in places_result['results']:
                        place_id = place.get('place_id')
                        if place_id and place_id not in seen_place_ids:
                            seen_place_ids.add(place_id)
                            all_results.append(place)
                            
                            # 最大10件まで
                            if len(all_results) >= 10:
                                break
                
                if len(all_results) >= 10:
                    break
            except Exception as e:
                continue
        
        # 距離でソート（近い順）
        for place in all_results:
            if 'geometry' in place and 'location' in place['geometry']:
                place_lat = place['geometry']['location']['lat']
                place_lng = place['geometry']['location']['lng']
                distance = calculate_distance(lat, lng, place_lat, place_lng)
                place['_distance'] = distance
        
        all_results.sort(key=lambda x: x.get('_distance', 999))
        return all_results[:10]
    except Exception as e:
        return []

# 関数：医療機関の詳細情報を取得
def get_place_details(place_id, api_key):
    """医療機関の詳細情報（電話番号など）を取得"""
    if not GOOGLE_MAPS_AVAILABLE or not api_key:
        return {}
    
    try:
        gmaps = googlemaps.Client(key=api_key)
        details = gmaps.place(place_id=place_id, fields=['formatted_phone_number', 'opening_hours'])
        return details.get('result', {})
    except:
        return {}

# 診療科候補提案用のキーワード辞書
DEPARTMENT_KEYWORDS = {
    "循環器内科": [
        "胸痛", "胸が痛い", "胸痛", "胸の痛み", "胸がくるし", "胸が苦しい", "胸が締め付けられる", 
        "ぎゅっと", "締め付け", "圧迫感", "動悸", "不整脈", "心臓", "心拍", "血圧", "高血圧", "低血圧", 
        "狭心症", "心筋梗塞", "心不全", "不整脈", "脳梗塞", "既往", "血液サラサラ"
    ],
    "脳神経内科": ["頭痛", "片麻痺", "しびれ", "めまい", "ふらつき", "意識", "失神", "けいれん", "てんかん", "脳", "神経", "脳梗塞"],
    "救急科": ["救急", "緊急", "外傷", "転倒", "転落", "事故", "出血", "骨折", "やけど", "熱中症"],
    "整形外科": ["骨折", "捻挫", "脱臼", "関節痛", "腰痛", "肩痛", "膝痛", "手足", "骨", "筋肉痛"],
    "呼吸器内科": ["咳", "痰", "息苦しい", "呼吸困難", "呼吸が苦しい", "ぜんそく", "気管支", "肺", "肺炎", "喘息"],
    "消化器内科": ["腹痛", "胃痛", "吐き気", "嘔吐", "下痢", "便秘", "血便", "胃", "腸", "肝臓", "胆のう"],
    "皮膚科": ["かゆみ", "発疹", "湿疹", "かぶれ", "やけど", "皮膚", "アレルギー"],
    "眼科": ["目", "視力", "見えにくい", "充血", "目の痛み", "眼の痛み", "異物", "眼", "視力低下"],
    "耳鼻咽喉科": ["耳", "鼻", "のど", "喉", "声", "聞こえない", "鼻血", "めまい"],
    "小児科": ["子供", "乳児", "幼児", "小児", "発熱", "熱", "高熱"],
    "産婦人科": ["妊娠", "出産", "生理", "月経", "出血", "腹痛"],
    "泌尿器科": ["尿", "血尿", "頻尿", "排尿痛", "腎臓", "膀胱"],
    "精神科": ["うつ", "不安", "パニック", "不眠", "幻覚", "妄想"],
    "総合診療科": []  # 迷った場合のフォールバック
}

# 赤旗語（緊急度が高い可能性のある症状）
RED_FLAG_KEYWORDS = [
    "意識がない", "意識を失った", "反応がない", "呼びかけに応じない",
    "胸痛", "胸が痛い", "心臓が痛い",
    "呼吸困難", "息ができない", "呼吸が止まった",
    "けいれん", "ひきつけ", "てんかん",
    "大量出血", "血が止まらない",
    "倒れた", "動かない",
    "心肺停止", "心停止"
]

# 関数：台本テキストから診療科候補を抽出
def suggest_departments(script_text):
    """台本テキストから診療科候補を提案（最大3つ）"""
    if not script_text or not script_text.strip():
        return []
    
    script_lower = script_text.lower()
    department_scores = {}
    department_reasons = {}
    
    # 重要キーワード（高スコア）
    important_keywords = {
        "循環器内科": ["胸痛", "胸が痛い", "胸の痛み", "胸がくるし", "胸が苦しい", "胸が締め付けられる", "ぎゅっと", "締め付け", "圧迫感", "心臓", "心筋梗塞", "狭心症", "脳梗塞"],
        "呼吸器内科": ["呼吸困難", "呼吸が苦しい", "息苦しい", "ぜんそく", "喘息"],
        "脳神経内科": ["頭痛", "片麻痺", "しびれ", "めまい", "脳梗塞"],
    }
    
    # 各診療科のキーワードをチェック
    for department, keywords in DEPARTMENT_KEYWORDS.items():
        if department == "総合診療科":
            continue  # 総合診療科はスコア計算から除外
        
        score = 0
        matched_keywords = []
        
        # 重要キーワードのチェック（高スコア）
        if department in important_keywords:
            for important_keyword in important_keywords[department]:
                if important_keyword.lower() in script_lower:
                    score += 3  # 重要キーワードは3点
                    matched_keywords.append(important_keyword)
        
        # 通常キーワードのチェック（低スコア、重複を避ける）
        for keyword in keywords:
            if keyword.lower() in script_lower:
                # 重要キーワードに含まれていない場合のみ追加
                if department not in important_keywords or keyword not in important_keywords[department]:
                    score += 1
                    matched_keywords.append(keyword)
        
        if score > 0:
            department_scores[department] = score
            department_reasons[department] = matched_keywords
    
    # スコア順にソート（最大3つ）
    sorted_departments = sorted(department_scores.items(), key=lambda x: x[1], reverse=True)[:3]
    
    results = []
    for department, score in sorted_departments:
        results.append({
            "department": department,
            "reasons": department_reasons[department],
            "score": score
        })
    
    return results

# 関数：赤旗語をチェック
def check_red_flags(script_text):
    """台本テキストに赤旗語が含まれているかチェック"""
    if not script_text or not script_text.strip():
        return []
    
    script_lower = script_text.lower()
    found_flags = []
    
    for flag in RED_FLAG_KEYWORDS:
        if flag.lower() in script_lower:
            found_flags.append(flag)
    
    return found_flags


# 関数：音声を生成して表示
def generate_audio_from_text(script_text, mode, save_to_session=True):
    """テキストから音声を生成して表示"""
    try:
        with st.spinner("音声を生成中..."):
            tts = gTTS(text=script_text, lang="ja")
            audio_buffer = BytesIO()
            tts.write_to_fp(audio_buffer)
            
            audio_buffer.seek(0, 2)
            buffer_size = audio_buffer.tell()
            audio_buffer.seek(0)
            
            if buffer_size == 0:
                st.error("音声データの生成に失敗しました。")
                return None
            
            # セッション状態に音声データを保存（base64エンコード）
            if save_to_session:
                audio_data = audio_buffer.read()
                audio_buffer.seek(0)
                audio_base64 = base64.b64encode(audio_data).decode('utf-8')
                st.session_state[f"audio_data_{mode}"] = audio_base64
                st.session_state[f"audio_script_{mode}"] = script_text
                st.session_state[f"audio_generated_{mode}"] = True
        
        st.markdown("### 🔊 音声")
        st.markdown("""
        <div style="background-color: #ff6b35; color: #ffffff; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
            <strong>⚠️ 注意：</strong>通話中に同じスマホから音声を相手に流すことはできません。
            電話前に内容を確認してください。
        </div>
        """, unsafe_allow_html=True)
        
        st.audio(audio_buffer, format="audio/mpeg", autoplay=False)
        
        # 台本を保存
        save_last_script(script_text, mode)
        st.success("台本と音声を生成しました")
        
        return audio_buffer
        
    except Exception as e:
        error_msg = str(e)
        st.error(f"音声生成エラー: {error_msg}")
        if "Connection" in error_msg or "network" in error_msg.lower():
            st.info("⚠️ インターネット接続を確認してください。")
        return None

# 関数：保存された音声を表示
def display_saved_audio(mode):
    """セッション状態に保存された音声を表示"""
    if st.session_state.get(f"audio_generated_{mode}", False):
        audio_base64 = st.session_state.get(f"audio_data_{mode}")
        if audio_base64:
            audio_data = base64.b64decode(audio_base64)
            audio_buffer = BytesIO(audio_data)
            
            st.markdown("### 🔊 音声")
            st.markdown("""
            <div style="background-color: #ff6b35; color: #ffffff; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
                <strong>⚠️ 注意：</strong>通話中に同じスマホから音声を相手に流すことはできません。
                電話前に内容を確認してください。
            </div>
            """, unsafe_allow_html=True)
            
            st.audio(audio_buffer, format="audio/mpeg", autoplay=False)
            return True
    return False

# モード切替
st.markdown("### モード選択")
mode = st.radio(
    "使用モードを選択してください",
    ["通常", "超救急"],
    index=0 if st.session_state.current_mode == "通常" else 1,
    horizontal=True
)
st.session_state.current_mode = mode

st.markdown("---")

# テキストファイルをアップロードして読み込む機能
st.markdown("### 📁 テキストファイルから台本を読み込む")
uploaded_file = st.file_uploader(
    "保存したテキストファイルを選択してください",
    type=['txt'],
    help="以前保存したテキストファイルをアップロードすると、台本を読み込めます"
)

if uploaded_file is not None:
    try:
        # ファイルの内容を読み込む
        file_content = uploaded_file.read().decode("utf-8")
        st.session_state.current_script = file_content
        st.session_state.current_mode_script = "通常"  # デフォルトは通常モード
        st.success(f"テキストファイルを読み込みました（{len(file_content)}文字）")
        st.info("下の「編集した台本で音声を生成」ボタンで音声を生成できます")
    except Exception as e:
        st.error(f"ファイルの読み込みに失敗しました: {str(e)}")

st.markdown("---")

# 前回の台本を復元する機能
if SAVE_LAST_SCRIPT:
    last_script = load_last_script()
    if last_script:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📋 前回の台本を復元", use_container_width=True):
                st.session_state.restore_script = last_script
        with col2:
            if st.button("🗑️ 前回の台本を削除", use_container_width=True):
                st.session_state.last_script = None
                if os.path.exists("./data/last_script.json"):
                    os.remove("./data/last_script.json")
                st.success("前回の台本を削除しました")
                st.rerun()

# 前回の台本を復元
if SAVE_LAST_SCRIPT and "restore_script" in st.session_state:
    restore_data = st.session_state.restore_script
    st.info(f"前回の台本を復元しました（{restore_data['mode']}モード）")
    st.text_area("復元された台本", restore_data["script_text"], height=150, key="restored_script")
    del st.session_state.restore_script

# 通常モード
if mode == "通常":
    st.markdown("### 通常モード")
    
    # リセットボタン
    if st.button("🔄 入力内容をリセット", use_container_width=True, type="secondary"):
        st.session_state.normal_place = ""
        st.session_state.normal_age = 40
        st.session_state.normal_who = "本人"
        st.session_state.normal_since = ""
        st.session_state.normal_symptom = ""
        st.session_state.normal_history = "なし"
        st.success("入力内容をリセットしました")
        st.rerun()
    
    # keyパラメータで自動的にセッション状態に保存される（valueパラメータは使用しない）
    place = st.text_input("お住まいの市区町村（例：品川区）", key="normal_place")
    age = st.number_input("年齢", min_value=0, max_value=120, key="normal_age")
    
    # radioボタン（keyパラメータで自動的にセッション状態に保存される）
    who = st.radio("誰の症状ですか？", ["本人", "家族（代理）"], key="normal_who")
    
    since = st.text_input("いつから？（例：2時間前 / 昨夜から）", key="normal_since")
    symptom = st.text_area("症状（短く要点だけ）", height=120, key="normal_symptom")
    history = st.text_input("持病・服薬（なければ「なし」）", key="normal_history")
    
    # ウィジェットの値を変数に取得（keyパラメータで自動保存されている）
    place = st.session_state.normal_place
    age = st.session_state.normal_age
    who = st.session_state.normal_who
    since = st.session_state.normal_since
    symptom = st.session_state.normal_symptom
    history = st.session_state.normal_history
    
    # 台本生成ボタン
    if st.button("📝 説明文を作成して音声を生成", use_container_width=True, type="primary"):
        if not place or not since or not symptom:
            st.error("必須項目を入力してください（市区町村、いつから、症状）")
        else:
            script_text = build_script_normal(place, age, who, since, symptom, history)
            # セッション状態に台本を保存
            st.session_state.current_script = script_text
            st.session_state.current_mode_script = "通常"
            st.session_state.script_generated_normal = True
            st.session_state.edited_script_normal = script_text
            st.rerun()
    
    # 台本が生成された場合、編集UIを表示
    if st.session_state.get("script_generated_normal", False):
        st.markdown("---")
        st.markdown("### 📄 読み上げ原稿（編集可能）")
        
        # 編集可能なテキストエリア（keyパラメータで自動的にセッション状態に保存される）
        edited_script = st.text_area(
            "台本を編集できます",
            value=st.session_state.get("edited_script_normal", st.session_state.get("current_script", "")),
            height=150,
            key="edited_script_normal",
            help="台本を編集してから「編集した台本で音声を生成」ボタンを押してください"
        )
        
        # セッション状態から編集した台本を取得（keyパラメータで自動保存されている）
        edited_script = st.session_state.edited_script_normal
        
        col1, col2 = st.columns(2)
        with col1:
            # 編集した台本で音声を再生成
            if st.button("🔊 編集した台本で音声を生成", use_container_width=True, type="primary", key="regenerate_normal"):
                # 音声生成のリクエストをセッション状態に保存
                st.session_state["regenerate_audio_normal"] = edited_script
                st.rerun()
        
        with col2:
            # テキストファイルとしてダウンロード
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"台本_{timestamp}.txt"
            st.download_button(
                label="💾 テキストファイルとして保存",
                data=edited_script,
                file_name=filename,
                mime="text/plain",
                use_container_width=True
            )
        
        # 音声生成リクエストの処理
        if "regenerate_audio_normal" in st.session_state:
            script_to_generate = st.session_state["regenerate_audio_normal"]
            del st.session_state["regenerate_audio_normal"]
            generate_audio_from_text(script_to_generate, "通常")
        # 保存された音声を表示（既に生成済みの場合）
        elif not display_saved_audio("通常"):
            # 音声生成（初回）
            initial_script = st.session_state.get("current_script", "")
            if initial_script:
                generate_audio_from_text(initial_script, "通常")
        
        # 診療科候補を提案
        st.markdown("---")
        st.markdown("### 🏥 受診先診療科候補")
        
        if st.button("🔍 診療科候補を表示", use_container_width=True, type="secondary", key="btn_show_departments_normal"):
            st.session_state["departments_shown_normal"] = True
        
        if st.session_state.get("departments_shown_normal", False):
            current_script = st.session_state.get("edited_script_normal", st.session_state.get("current_script", ""))
            
            if current_script and current_script.strip():
                with st.spinner("診療科候補を分析中..."):
                    # 診療科候補を抽出
                    departments = suggest_departments(current_script)
                    red_flags = check_red_flags(current_script)
                    
                    # セッション状態に診療科候補を保存（病院検索で使用）
                    st.session_state["departments_normal"] = departments
                    
                    # 免責文を表示
                    st.markdown("""
                    <div style="background-color: #fff3cd; color: #856404; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 16px;">
                        <strong>⚠️ 免責事項：</strong>この機能は診断や受診指示を行いません。あくまで可能性のある受診先候補の参考情報です。
                        迷ったら救急科・総合診療科を受診するか、119番または#7119にご相談ください。
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # 赤旗語が含まれる場合の警告
                    if red_flags:
                        st.markdown(f"""
                        <div style="background-color: #f8d7da; color: #721c24; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
                            <strong>🚨 緊急度が高い可能性：</strong>台本に「{', '.join(red_flags[:3])}」などの緊急症状が含まれています。
                            まず119番または#7119にご連絡することをお勧めします。
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # 診療科候補を表示
                    if departments:
                        st.markdown("#### 可能性のある受診先候補（最大3つ）")
                        
                        for i, dept_info in enumerate(departments, 1):
                            dept = dept_info["department"]
                            reasons = dept_info["reasons"]
                            
                            with st.container():
                                st.markdown(f"""
                                <div style="background-color: #e7f3ff; padding: 15px; border-radius: 5px; margin: 10px 0; border-left: 5px solid #2196F3;">
                                    <h4 style="margin-top: 0; color: #1976D2;">{i}. {dept}</h4>
                                    <p style="margin-bottom: 0;"><strong>理由：</strong>{', '.join(reasons)}</p>
                                </div>
                                """, unsafe_allow_html=True)
                        
                        # 迷った場合の推奨
                        st.markdown("""
                        <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin: 10px 0;">
                            <strong>💡 迷ったら：</strong>救急科・総合診療科を受診するか、119番または#7119にご相談ください。
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.info("台本から診療科候補を特定できませんでした。迷ったら救急科・総合診療科を受診するか、119番または#7119にご相談ください。")
                        st.session_state["departments_normal"] = []
            else:
                st.warning("台本が生成されていません。まず台本を生成してください。")
                st.session_state["departments_normal"] = []
            
            # 診療科候補が表示されたら、既存の住所入力欄を使って近隣の病院を検索（通常モード）
            departments = st.session_state.get("departments_normal", [])
            if departments:
                st.markdown("---")
                st.markdown("### 📍 近隣の病院を検索（診療科と照合）")
                st.markdown("""
                <div style="background-color: #fff3cd; color: #856404; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
                    <strong>⚠️ 重要：</strong>胸痛・意識障害など緊急度が高い場合は、まず119番または#7119を優先してください。
                    この検索は医療機関情報の提示のみを行います。診断や受診指示は行いません。
                </div>
                """, unsafe_allow_html=True)
                
                # 既存の住所入力欄の値を取得
                search_address = st.session_state.get("normal_place", "")
                
                if search_address and search_address.strip():
                    st.info(f"住所: {search_address} で検索します")
                else:
                    st.warning("上記の住所入力欄に住所を入力してください。")
                
                if st.button("🔍 近隣の病院を検索", use_container_width=True, type="primary", key="btn_search_hospitals_normal"):
                    search_address = st.session_state.get("normal_place", "")
                    if search_address and search_address.strip():
                        with st.spinner("近隣の病院を検索中..."):
                            # Google Maps APIを優先的に使用（精度が高い）
                            lat, lng = None, None
                            if GOOGLE_MAPS_AVAILABLE and GOOGLE_MAPS_API_KEY:
                                lat, lng = geocode_address_google(search_address, GOOGLE_MAPS_API_KEY)
                            
                            # Google Maps APIがない場合、OpenStreetMapを使用
                            if (lat is None or lng is None):
                                lat, lng = geocode_address_osm(search_address)
                            
                            if lat and lng:
                                hospitals = []
                                
                                # Google Maps APIを優先的に使用（精度が高い）
                                if GOOGLE_MAPS_AVAILABLE and GOOGLE_MAPS_API_KEY:
                                    google_hospitals = search_nearby_hospitals_google(lat, lng, GOOGLE_MAPS_API_KEY, radius=10000)
                                    if google_hospitals:
                                        # 入力住所から都道府県・市区町村を抽出
                                        search_city = ""
                                        search_prefecture = ""
                                        if search_address:
                                            prefecture_full_match = re.search(r'(.+?[都道府県])', search_address)
                                            if prefecture_full_match:
                                                search_prefecture = prefecture_full_match.group(1)
                                            city_match = re.search(r'([都道府県]?)([市区町村]+)', search_address)
                                            if city_match:
                                                search_city = city_match.group(2)
                                        
                                        # Google Mapsの結果をOpenStreetMap形式に変換
                                        for h in google_hospitals:
                                            if 'geometry' in h and 'location' in h['geometry']:
                                                place_lat = h['geometry']['location']['lat']
                                                place_lng = h['geometry']['location']['lng']
                                                distance = calculate_distance(lat, lng, place_lat, place_lng)
                                                
                                                place_id = h.get('place_id', '')
                                                details = {}
                                                if place_id:
                                                    details = get_place_details(place_id, GOOGLE_MAPS_API_KEY)
                                                
                                                # 住所から都道府県・市区町村を抽出
                                                hospital_address = h.get('vicinity', '')
                                                hospital_prefecture = ""
                                                hospital_city = ""
                                                if hospital_address:
                                                    prefecture_match = re.search(r'(.+?[都道府県])', hospital_address)
                                                    if prefecture_match:
                                                        hospital_prefecture = prefecture_match.group(1)
                                                    city_match = re.search(r'([都道府県]?)([市区町村]+)', hospital_address)
                                                    if city_match:
                                                        hospital_city = city_match.group(2)
                                                
                                                # 入力住所との一致チェック
                                                same_city = False
                                                same_prefecture = False
                                                priority_score = 0
                                                
                                                if search_prefecture and hospital_prefecture:
                                                    prefecture_short = search_prefecture.replace('都', '').replace('府', '').replace('県', '')
                                                    hospital_prefecture_short = hospital_prefecture.replace('都', '').replace('府', '').replace('県', '')
                                                    same_prefecture = (
                                                        search_prefecture in hospital_prefecture or 
                                                        hospital_prefecture in search_prefecture or
                                                        prefecture_short in hospital_prefecture_short
                                                    )
                                                
                                                if search_city and hospital_city:
                                                    same_city = (
                                                        search_city in hospital_city or 
                                                        hospital_city in search_city
                                                    )
                                                
                                                if same_prefecture and same_city:
                                                    priority_score = 3
                                                elif same_prefecture:
                                                    priority_score = 2
                                                elif same_city:
                                                    priority_score = 1
                                                
                                                hospital_info = {
                                                    'name': h.get('name', '名称不明'),
                                                    'address': hospital_address,
                                                    'phone': details.get('formatted_phone_number', '電話番号不明'),
                                                    'lat': place_lat,
                                                    'lng': place_lng,
                                                    '_distance': distance,
                                                    'amenity': 'hospital',
                                                    'emergency': '',
                                                    'is_google': True,
                                                    '_same_city': same_city,
                                                    '_same_prefecture': same_prefecture,
                                                    '_city': hospital_city,
                                                    '_prefecture': hospital_prefecture,
                                                    '_priority_score': priority_score
                                                }
                                                hospitals.append(hospital_info)
                                        
                                        # 優先度スコアと距離でソート
                                        hospitals.sort(key=lambda x: (
                                            -x.get('_priority_score', 0),
                                            x.get('_distance', 999)
                                        ))
                                        hospitals = hospitals[:30]
                                
                                # Google Maps APIがない場合、または結果が少ない場合、OpenStreetMapを使用
                                if len(hospitals) < 5:
                                    osm_hospitals = search_nearby_hospitals_osm(lat, lng, radius=10000, search_address=search_address)
                                    # OpenStreetMapの結果を追加（重複を避ける）
                                    existing_names = {h.get('name', '') for h in hospitals}
                                    for h in osm_hospitals:
                                        h_name = h.get('name', '名称不明')
                                        if h_name not in existing_names:
                                            hospitals.append(h)
                                    
                                    # 再度ソート
                                    hospitals.sort(key=lambda x: (
                                        -x.get('_priority_score', 0),
                                        x.get('_distance', 999)
                                    ))
                                    hospitals = hospitals[:30]
                                
                                if hospitals:
                                    # 診療科候補と照合して、診療科候補にマッチする病院を優先
                                    suggested_depts = [d["department"] for d in departments]
                                    
                                    # 病院を4つのカテゴリに分類
                                    matching_dept_with_emergency = []  # 診療科候補にマッチ + 救急外来あり
                                    matching_dept_no_emergency = []    # 診療科候補にマッチ + 救急外来なし
                                    other_with_emergency = []          # 診療科候補にマッチしない + 救急外来あり
                                    other_no_emergency = []           # 診療科候補にマッチしない + 救急外来なし
                                    
                                    for hospital in hospitals:
                                        name = hospital.get('name', '').lower()
                                        amenity = hospital.get('amenity', '').lower()
                                        emergency = hospital.get('emergency', '').lower()
                                        
                                        # 救急外来があるかチェック（大学病院、総合病院なども含む）
                                        has_emergency = (
                                            'emergency' in amenity or 
                                            'emergency' in emergency or
                                            '救急' in name or
                                            '救急外来' in name or
                                            'er' in name or
                                            '大学病院' in name or
                                            '総合病院' in name or
                                            '医療センター' in name or
                                            'メディカルセンター' in name or
                                            '病院' in name  # 病院名に「病院」が含まれる場合も救急外来がある可能性が高い
                                        )
                                        
                                        # 診療科候補に該当するかチェック（病院名から推測）
                                        matches_dept = False
                                        for dept in suggested_depts:
                                            dept_keywords = {
                                                '循環器': ['循環器', '心臓', '心臓血管', '循環器内科'],
                                                '脳神経': ['脳神経', '神経内科', '脳外科', '神経'],
                                                '整形': ['整形', '骨', '関節', '整形外科'],
                                                '呼吸器': ['呼吸器', '呼吸', '肺', '呼吸器内科'],
                                                '消化器': ['消化器', '胃腸', '内科', '消化器内科'],
                                                '皮膚': ['皮膚', '皮膚科'],
                                                '眼科': ['眼科', '眼'],
                                                '耳鼻': ['耳鼻', '耳鼻咽喉', '耳鼻科'],
                                                '小児': ['小児', 'こども', '小児科'],
                                                '産婦人': ['産婦人', '産科', '婦人科'],
                                                '泌尿器': ['泌尿器', '腎臓', '膀胱', '泌尿器科'],
                                                '救急': ['救急', 'er', '救急科']
                                            }
                                            
                                            for keyword in dept_keywords.get(dept.replace('科', '').replace('内科', ''), []):
                                                if keyword in name:
                                                    matches_dept = True
                                                    break
                                            if matches_dept:
                                                break
                                        
                                        hospital['_has_emergency'] = has_emergency
                                        hospital['_matches_dept'] = matches_dept
                                        
                                        # 4つのカテゴリに分類
                                        if matches_dept and has_emergency:
                                            matching_dept_with_emergency.append(hospital)
                                        elif matches_dept and not has_emergency:
                                            matching_dept_no_emergency.append(hospital)
                                        elif not matches_dept and has_emergency:
                                            other_with_emergency.append(hospital)
                                        else:
                                            other_no_emergency.append(hospital)
                                    
                                    # 診療科候補にマッチする病院を優先して表示
                                    # 診療科候補にマッチしない専門病院（救急外来なし）は除外
                                    display_hospitals = (
                                        matching_dept_with_emergency + 
                                        matching_dept_no_emergency + 
                                        other_with_emergency  # 救急外来がある総合病院のみ表示
                                        # other_no_emergency は除外（診療科候補にマッチしない専門病院）
                                    )
                                    display_hospitals = display_hospitals[:10]  # 最大10件
                                    
                                    if display_hospitals:
                                        matching_count = len(matching_dept_with_emergency) + len(matching_dept_no_emergency)
                                        st.success(f"{len(display_hospitals)}件の病院が見つかりました（診療科候補にマッチする病院を優先表示、{matching_count}件が候補に該当）")
                                        st.markdown("---")
                                        
                                        for i, hospital in enumerate(display_hospitals, 1):
                                            name = hospital.get('name', '名称不明')
                                            address = hospital.get('address', '住所不明')
                                            phone = hospital.get('phone', '電話番号不明')
                                            distance = hospital.get('_distance', 0)
                                            place_lat = hospital.get('lat')
                                            place_lng = hospital.get('lng')
                                            has_emergency = hospital.get('_has_emergency', False)
                                            matches_dept = hospital.get('_matches_dept', False)
                                            
                                            # Google Mapsリンクを生成
                                            if place_lat and place_lng:
                                                maps_url = f"https://www.google.com/maps/dir/?api=1&destination={place_lat},{place_lng}"
                                            else:
                                                maps_url = f"https://www.google.com/maps/search/?api=1&query={name.replace(' ', '+')}"
                                            
                                            # 表示（診療科候補にマッチする場合は強調）
                                            with st.container():
                                                title_prefix = ""
                                                if matches_dept and has_emergency:
                                                    title_prefix = "🎯🚨 "
                                                elif matches_dept:
                                                    title_prefix = "🎯 "
                                                elif has_emergency:
                                                    title_prefix = "🚨 "
                                                
                                                title_suffix = ""
                                                if matches_dept and has_emergency:
                                                    title_suffix = " 【診療科候補に該当・救急外来あり】"
                                                elif matches_dept:
                                                    title_suffix = " 【診療科候補に該当】"
                                                elif has_emergency:
                                                    title_suffix = " 【救急外来あり】"
                                                
                                                st.markdown(f"#### {title_prefix}{i}. {name}{title_suffix}")
                                                
                                                col1, col2 = st.columns([3, 1])
                                                with col1:
                                                    st.markdown(f"**住所：** {address}")
                                                    st.markdown(f"**電話：** {phone}")
                                                    if distance > 0:
                                                        st.markdown(f"**距離：** 約{distance:.1f}km")
                                                    if matches_dept:
                                                        st.markdown("**診療科：** ✅ 候補診療科に該当")
                                                
                                                with col2:
                                                    st.link_button("🗺️ 地図で開く", maps_url, use_container_width=True)
                                                
                                                st.markdown("---")
                                    else:
                                        st.warning("近隣に病院が見つかりませんでした。")
                                else:
                                    st.warning("近隣に病院が見つかりませんでした。")
                            else:
                                st.error("住所の変換に失敗しました。住所を確認して再度お試しください。")
                    else:
                        st.warning("住所を入力してください。")

# 超救急モード
else:  # mode == "超救急"
    st.markdown("### 🚨 超救急モード")
    
    # リセットボタン
    if st.button("🔄 入力内容をリセット", use_container_width=True, type="secondary"):
        st.session_state.emergency_place = ""
        st.session_state.emergency_cb_1 = False
        st.session_state.emergency_cb_2 = False
        st.session_state.emergency_cb_3 = False
        st.success("入力内容をリセットしました")
        st.rerun()
    
    # 大きなチェックボックス3つ（複数選択可）
    st.markdown('<div class="big-font">状況を選択してください（複数選択可）</div>', unsafe_allow_html=True)
    
    selected_conditions = []
    
    # 大きなチェックボックス
    st.markdown("""
    <style>
        .stCheckbox > label {
            font-size: 24px !important;
            padding: 15px !important;
        }
        .stCheckbox > label > div {
            font-size: 24px !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # チェックボックスのkeyパラメータで自動的にセッション状態に保存される
    cb1 = st.checkbox("意識がない／反応がない", key="emergency_cb_1")
    if cb1:
        selected_conditions.append("意識がない／反応がない")

    cb2 = st.checkbox("倒れている／動かない", key="emergency_cb_2")
    if cb2:
        selected_conditions.append("倒れている／動かない")

    cb3 = st.checkbox("けいれん・出血・呼吸がおかしい", key="emergency_cb_3")
    if cb3:
        selected_conditions.append("けいれん・出血・呼吸がおかしい")
    
    # 場所（任意）- keyパラメータで自動的にセッション状態に保存される（valueパラメータは使用しない）
    place = st.text_input("場所（市区町村）※任意", key="emergency_place", placeholder="例：品川区")
    
    # セッション状態から値を取得
    place = st.session_state.emergency_place
    
    # 台本生成ボタン
    if st.button("📝 説明文を作成して音声を生成", use_container_width=True, type="primary"):
        if not selected_conditions:
            st.error("少なくとも1つの状況を選択してください")
        else:
            script_text = build_script_emergency(place, selected_conditions)
            # セッション状態に台本を保存
            st.session_state.current_script = script_text
            st.session_state.current_mode_script = "超救急"
            st.session_state.script_generated_emergency = True
            st.session_state.edited_script_emergency = script_text
            st.rerun()
    
    # 台本が生成された場合、編集UIを表示
    if st.session_state.get("script_generated_emergency", False):
        st.markdown("---")
        st.markdown("### 📄 読み上げ原稿（編集可能）")
        
        # 編集可能なテキストエリア（keyパラメータで自動的にセッション状態に保存される）
        edited_script = st.text_area(
            "台本を編集できます",
            value=st.session_state.get("edited_script_emergency", st.session_state.get("current_script", "")),
            height=150,
            key="edited_script_emergency",
            help="台本を編集してから「編集した台本で音声を生成」ボタンを押してください"
        )
        
        # セッション状態から編集した台本を取得（keyパラメータで自動保存されている）
        edited_script = st.session_state.edited_script_emergency
        
        col1, col2 = st.columns(2)
        with col1:
            # 編集した台本で音声を再生成
            if st.button("🔊 編集した台本で音声を生成", use_container_width=True, type="primary", key="regenerate_emergency"):
                # 音声生成のリクエストをセッション状態に保存
                st.session_state["regenerate_audio_emergency"] = edited_script
                st.rerun()
        
        with col2:
            # テキストファイルとしてダウンロード
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"台本_超救急_{timestamp}.txt"
            st.download_button(
                label="💾 テキストファイルとして保存",
                data=edited_script,
                file_name=filename,
                mime="text/plain",
                use_container_width=True,
                key="download_emergency"
            )
        
        # 音声生成リクエストの処理
        if "regenerate_audio_emergency" in st.session_state:
            script_to_generate = st.session_state["regenerate_audio_emergency"]
            del st.session_state["regenerate_audio_emergency"]
            generate_audio_from_text(script_to_generate, "超救急")
        # 保存された音声を表示（既に生成済みの場合）
        elif not display_saved_audio("超救急"):
            # 音声生成（初回）
            initial_script = st.session_state.get("current_script", "")
            if initial_script:
                generate_audio_from_text(initial_script, "超救急")
        
        # 診療科候補を提案
        st.markdown("---")
        st.markdown("### 🏥 受診先診療科候補")
        
        if st.button("🔍 診療科候補を表示", use_container_width=True, type="secondary", key="btn_show_departments_emergency"):
            st.session_state["departments_shown_emergency"] = True
        
        if st.session_state.get("departments_shown_emergency", False):
            current_script = st.session_state.get("edited_script_emergency", st.session_state.get("current_script", ""))
            
            if current_script and current_script.strip():
                with st.spinner("診療科候補を分析中..."):
                    # 診療科候補を抽出
                    departments = suggest_departments(current_script)
                    red_flags = check_red_flags(current_script)
                    
                    # セッション状態に診療科候補を保存（病院検索で使用）
                    st.session_state["departments_emergency"] = departments
                    
                    # 免責文を表示
                    st.markdown("""
                    <div style="background-color: #fff3cd; color: #856404; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 16px;">
                        <strong>⚠️ 免責事項：</strong>この機能は診断や受診指示を行いません。あくまで可能性のある受診先候補の参考情報です。
                        迷ったら救急科・総合診療科を受診するか、119番または#7119にご相談ください。
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # 赤旗語が含まれる場合の警告（超救急モードでは特に強調）
                    if red_flags:
                        st.markdown(f"""
                        <div style="background-color: #f8d7da; color: #721c24; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
                            <strong>🚨 緊急度が高い可能性：</strong>台本に「{', '.join(red_flags[:3])}」などの緊急症状が含まれています。
                            まず119番または#7119にご連絡することをお勧めします。
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        # 超救急モードでは常に緊急対応を推奨
                        st.markdown("""
                        <div style="background-color: #fff3cd; color: #856404; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
                            <strong>⚠️ 超救急モード：</strong>このモードで選択された症状は緊急度が高い可能性があります。
                            まず119番または#7119にご連絡することをお勧めします。
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # 診療科候補を表示
                    if departments:
                        st.markdown("#### 可能性のある受診先候補（最大3つ）")
                        
                        for i, dept_info in enumerate(departments, 1):
                            dept = dept_info["department"]
                            reasons = dept_info["reasons"]
                            
                            with st.container():
                                st.markdown(f"""
                                <div style="background-color: #e7f3ff; padding: 15px; border-radius: 5px; margin: 10px 0; border-left: 5px solid #2196F3;">
                                    <h4 style="margin-top: 0; color: #1976D2;">{i}. {dept}</h4>
                                    <p style="margin-bottom: 0;"><strong>理由：</strong>{', '.join(reasons)}</p>
                                </div>
                                """, unsafe_allow_html=True)
                        
                        # 迷った場合の推奨
                        st.markdown("""
                        <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin: 10px 0;">
                            <strong>💡 迷ったら：</strong>救急科・総合診療科を受診するか、119番または#7119にご相談ください。
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.info("台本から診療科候補を特定できませんでした。迷ったら救急科・総合診療科を受診するか、119番または#7119にご相談ください。")
                        st.session_state["departments_emergency"] = []
            else:
                st.warning("台本が生成されていません。まず台本を生成してください。")
                st.session_state["departments_emergency"] = []
            
            # 診療科候補が表示されたら、既存の住所入力欄を使って近隣の病院を検索（超救急モード）
            departments = st.session_state.get("departments_emergency", [])
            if departments:
                st.markdown("---")
                st.markdown("### 📍 近隣の病院を検索（診療科と照合）")
                st.markdown("""
                <div style="background-color: #fff3cd; color: #856404; padding: 15px; border-radius: 5px; margin: 10px 0; font-size: 18px; font-weight: bold;">
                    <strong>⚠️ 重要：</strong>胸痛・意識障害など緊急度が高い場合は、まず119番または#7119を優先してください。
                    この検索は医療機関情報の提示のみを行います。診断や受診指示は行いません。
                </div>
                """, unsafe_allow_html=True)
                
                # 既存の住所入力欄の値を取得
                search_address = st.session_state.get("emergency_place", "")
                
                if search_address and search_address.strip():
                    st.info(f"住所: {search_address} で検索します")
                else:
                    st.warning("上記の住所入力欄に住所を入力してください。")
                
                if st.button("🔍 近隣の病院を検索", use_container_width=True, type="primary", key="btn_search_hospitals_emergency"):
                    search_address = st.session_state.get("emergency_place", "")
                    if search_address and search_address.strip():
                        with st.spinner("近隣の病院を検索中..."):
                            # Google Maps APIを優先的に使用（精度が高い）
                            lat, lng = None, None
                            if GOOGLE_MAPS_AVAILABLE and GOOGLE_MAPS_API_KEY:
                                lat, lng = geocode_address_google(search_address, GOOGLE_MAPS_API_KEY)
                            
                            # Google Maps APIがない場合、OpenStreetMapを使用
                            if (lat is None or lng is None):
                                lat, lng = geocode_address_osm(search_address)
                            
                            if lat and lng:
                                hospitals = []
                                
                                # Google Maps APIを優先的に使用（精度が高い）
                                if GOOGLE_MAPS_AVAILABLE and GOOGLE_MAPS_API_KEY:
                                    google_hospitals = search_nearby_hospitals_google(lat, lng, GOOGLE_MAPS_API_KEY, radius=10000)
                                    if google_hospitals:
                                        # 入力住所から都道府県・市区町村を抽出
                                        search_city = ""
                                        search_prefecture = ""
                                        if search_address:
                                            prefecture_full_match = re.search(r'(.+?[都道府県])', search_address)
                                            if prefecture_full_match:
                                                search_prefecture = prefecture_full_match.group(1)
                                            city_match = re.search(r'([都道府県]?)([市区町村]+)', search_address)
                                            if city_match:
                                                search_city = city_match.group(2)
                                        
                                        # Google Mapsの結果をOpenStreetMap形式に変換
                                        for h in google_hospitals:
                                            if 'geometry' in h and 'location' in h['geometry']:
                                                place_lat = h['geometry']['location']['lat']
                                                place_lng = h['geometry']['location']['lng']
                                                distance = calculate_distance(lat, lng, place_lat, place_lng)
                                                
                                                place_id = h.get('place_id', '')
                                                details = {}
                                                if place_id:
                                                    details = get_place_details(place_id, GOOGLE_MAPS_API_KEY)
                                                
                                                # 住所から都道府県・市区町村を抽出
                                                hospital_address = h.get('vicinity', '')
                                                hospital_prefecture = ""
                                                hospital_city = ""
                                                if hospital_address:
                                                    prefecture_match = re.search(r'(.+?[都道府県])', hospital_address)
                                                    if prefecture_match:
                                                        hospital_prefecture = prefecture_match.group(1)
                                                    city_match = re.search(r'([都道府県]?)([市区町村]+)', hospital_address)
                                                    if city_match:
                                                        hospital_city = city_match.group(2)
                                                
                                                # 入力住所との一致チェック
                                                same_city = False
                                                same_prefecture = False
                                                priority_score = 0
                                                
                                                if search_prefecture and hospital_prefecture:
                                                    prefecture_short = search_prefecture.replace('都', '').replace('府', '').replace('県', '')
                                                    hospital_prefecture_short = hospital_prefecture.replace('都', '').replace('府', '').replace('県', '')
                                                    same_prefecture = (
                                                        search_prefecture in hospital_prefecture or 
                                                        hospital_prefecture in search_prefecture or
                                                        prefecture_short in hospital_prefecture_short
                                                    )
                                                
                                                if search_city and hospital_city:
                                                    same_city = (
                                                        search_city in hospital_city or 
                                                        hospital_city in search_city
                                                    )
                                                
                                                if same_prefecture and same_city:
                                                    priority_score = 3
                                                elif same_prefecture:
                                                    priority_score = 2
                                                elif same_city:
                                                    priority_score = 1
                                                
                                                hospital_info = {
                                                    'name': h.get('name', '名称不明'),
                                                    'address': hospital_address,
                                                    'phone': details.get('formatted_phone_number', '電話番号不明'),
                                                    'lat': place_lat,
                                                    'lng': place_lng,
                                                    '_distance': distance,
                                                    'amenity': 'hospital',
                                                    'emergency': '',
                                                    'is_google': True,
                                                    '_same_city': same_city,
                                                    '_same_prefecture': same_prefecture,
                                                    '_city': hospital_city,
                                                    '_prefecture': hospital_prefecture,
                                                    '_priority_score': priority_score
                                                }
                                                hospitals.append(hospital_info)
                                        
                                        # 優先度スコアと距離でソート
                                        hospitals.sort(key=lambda x: (
                                            -x.get('_priority_score', 0),
                                            x.get('_distance', 999)
                                        ))
                                        hospitals = hospitals[:30]
                                
                                # Google Maps APIがない場合、または結果が少ない場合、OpenStreetMapを使用
                                if len(hospitals) < 5:
                                    osm_hospitals = search_nearby_hospitals_osm(lat, lng, radius=10000, search_address=search_address)
                                    # OpenStreetMapの結果を追加（重複を避ける）
                                    existing_names = {h.get('name', '') for h in hospitals}
                                    for h in osm_hospitals:
                                        h_name = h.get('name', '名称不明')
                                        if h_name not in existing_names:
                                            hospitals.append(h)
                                    
                                    # 再度ソート
                                    hospitals.sort(key=lambda x: (
                                        -x.get('_priority_score', 0),
                                        x.get('_distance', 999)
                                    ))
                                    hospitals = hospitals[:30]
                                
                                if hospitals:
                                    # 診療科候補と照合して、診療科候補にマッチする病院を優先
                                    suggested_depts = [d["department"] for d in departments]
                                    
                                    # 病院を4つのカテゴリに分類
                                    matching_dept_with_emergency = []  # 診療科候補にマッチ + 救急外来あり
                                    matching_dept_no_emergency = []    # 診療科候補にマッチ + 救急外来なし
                                    other_with_emergency = []          # 診療科候補にマッチしない + 救急外来あり
                                    other_no_emergency = []           # 診療科候補にマッチしない + 救急外来なし
                                    
                                    for hospital in hospitals:
                                        name = hospital.get('name', '').lower()
                                        amenity = hospital.get('amenity', '').lower()
                                        emergency = hospital.get('emergency', '').lower()
                                        
                                        # 救急外来があるかチェック（大学病院、総合病院なども含む）
                                        has_emergency = (
                                            'emergency' in amenity or 
                                            'emergency' in emergency or
                                            '救急' in name or
                                            '救急外来' in name or
                                            'er' in name or
                                            '大学病院' in name or
                                            '総合病院' in name or
                                            '医療センター' in name or
                                            'メディカルセンター' in name or
                                            '病院' in name  # 病院名に「病院」が含まれる場合も救急外来がある可能性が高い
                                        )
                                        
                                        # 診療科候補に該当するかチェック（病院名から推測）
                                        matches_dept = False
                                        for dept in suggested_depts:
                                            dept_keywords = {
                                                '循環器': ['循環器', '心臓', '心臓血管', '循環器内科'],
                                                '脳神経': ['脳神経', '神経内科', '脳外科', '神経'],
                                                '整形': ['整形', '骨', '関節', '整形外科'],
                                                '呼吸器': ['呼吸器', '呼吸', '肺', '呼吸器内科'],
                                                '消化器': ['消化器', '胃腸', '内科', '消化器内科'],
                                                '皮膚': ['皮膚', '皮膚科'],
                                                '眼科': ['眼科', '眼'],
                                                '耳鼻': ['耳鼻', '耳鼻咽喉', '耳鼻科'],
                                                '小児': ['小児', 'こども', '小児科'],
                                                '産婦人': ['産婦人', '産科', '婦人科'],
                                                '泌尿器': ['泌尿器', '腎臓', '膀胱', '泌尿器科'],
                                                '救急': ['救急', 'er', '救急科']
                                            }
                                            
                                            for keyword in dept_keywords.get(dept.replace('科', '').replace('内科', ''), []):
                                                if keyword in name:
                                                    matches_dept = True
                                                    break
                                            if matches_dept:
                                                break
                                        
                                        hospital['_has_emergency'] = has_emergency
                                        hospital['_matches_dept'] = matches_dept
                                        
                                        # 4つのカテゴリに分類
                                        if matches_dept and has_emergency:
                                            matching_dept_with_emergency.append(hospital)
                                        elif matches_dept and not has_emergency:
                                            matching_dept_no_emergency.append(hospital)
                                        elif not matches_dept and has_emergency:
                                            other_with_emergency.append(hospital)
                                        else:
                                            other_no_emergency.append(hospital)
                                    
                                    # 診療科候補にマッチする病院を優先して表示
                                    # 診療科候補にマッチしない専門病院（救急外来なし）は除外
                                    display_hospitals = (
                                        matching_dept_with_emergency + 
                                        matching_dept_no_emergency + 
                                        other_with_emergency  # 救急外来がある総合病院のみ表示
                                        # other_no_emergency は除外（診療科候補にマッチしない専門病院）
                                    )
                                    display_hospitals = display_hospitals[:10]  # 最大10件
                                    
                                    if display_hospitals:
                                        matching_count = len(matching_dept_with_emergency) + len(matching_dept_no_emergency)
                                        st.success(f"{len(display_hospitals)}件の病院が見つかりました（診療科候補にマッチする病院を優先表示、{matching_count}件が候補に該当）")
                                        st.markdown("---")
                                        
                                        for i, hospital in enumerate(display_hospitals, 1):
                                            name = hospital.get('name', '名称不明')
                                            address = hospital.get('address', '住所不明')
                                            phone = hospital.get('phone', '電話番号不明')
                                            distance = hospital.get('_distance', 0)
                                            place_lat = hospital.get('lat')
                                            place_lng = hospital.get('lng')
                                            has_emergency = hospital.get('_has_emergency', False)
                                            matches_dept = hospital.get('_matches_dept', False)
                                            
                                            # Google Mapsリンクを生成
                                            if place_lat and place_lng:
                                                maps_url = f"https://www.google.com/maps/dir/?api=1&destination={place_lat},{place_lng}"
                                            else:
                                                maps_url = f"https://www.google.com/maps/search/?api=1&query={name.replace(' ', '+')}"
                                            
                                            # 表示（診療科候補にマッチする場合は強調）
                                            with st.container():
                                                title_prefix = ""
                                                if matches_dept and has_emergency:
                                                    title_prefix = "🎯🚨 "
                                                elif matches_dept:
                                                    title_prefix = "🎯 "
                                                elif has_emergency:
                                                    title_prefix = "🚨 "
                                                
                                                title_suffix = ""
                                                if matches_dept and has_emergency:
                                                    title_suffix = " 【診療科候補に該当・救急外来あり】"
                                                elif matches_dept:
                                                    title_suffix = " 【診療科候補に該当】"
                                                elif has_emergency:
                                                    title_suffix = " 【救急外来あり】"
                                                
                                                st.markdown(f"#### {title_prefix}{i}. {name}{title_suffix}")
                                                
                                                col1, col2 = st.columns([3, 1])
                                                with col1:
                                                    st.markdown(f"**住所：** {address}")
                                                    st.markdown(f"**電話：** {phone}")
                                                    if distance > 0:
                                                        st.markdown(f"**距離：** 約{distance:.1f}km")
                                                    if matches_dept:
                                                        st.markdown("**診療科：** ✅ 候補診療科に該当")
                                                
                                                with col2:
                                                    st.link_button("🗺️ 地図で開く", maps_url, use_container_width=True)
                                                
                                                st.markdown("---")
                                    else:
                                        st.warning("近隣に病院が見つかりませんでした。")
                                else:
                                    st.warning("近隣に病院が見つかりませんでした。")
                            else:
                                st.error("住所の変換に失敗しました。住所を確認して再度お試しください。")
                    else:
                        st.warning("住所を入力してください。")