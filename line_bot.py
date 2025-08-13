import os
import json
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

# 讀取環境變數
api = LineBotApi(os.environ['LINE_TOKEN'])
handler = WebhookHandler(os.environ['LINE_SECRET'])

app = Flask(__name__)

DATA_FILE = 'sign_in_data.json'

def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f)
        return []
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    return 'Welcome to Line Bot!'

@app.route('/callback', methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    app.logger.info("Request body:\n" + body)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        print("電子簽章錯誤, 請檢查密鑰是否正確？")
        abort(400)
    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    text = event.message.text.strip()
    user_id = event.source.user_id
    profile = api.get_profile(user_id)
    user_name = profile.display_name

    data = load_data()

    if text.startswith('!簽到 '):
        name = text[4:].strip()
        if not name:
            reply_text = '請輸入姓名，例如：!簽到 張三'
        else:
            # 檢查是否已簽到
            if any(entry['user_id'] == user_id for entry in data):
                reply_text = f'{user_name}，您已簽到過了。'
            else:
                data.append({'user_id': user_id, 'name': name})
                save_data(data)
                reply_text = f'{name}，簽到成功！'
        api.reply_message(event.reply_token, TextSendMessage(text=reply_text))
        return

    if text == '!請顯示簽到名單':
        if not data:
            reply_text = '目前沒有任何人簽到。'
        else:
            names = [entry['name'] for entry in data]
            reply_text = '簽到名單：\n' + '\n'.join(names)
        api.reply_message(event.reply_token, TextSendMessage(text=reply_text))
        return

    if text == '!請清除簽到名單':
        save_data([])
        reply_text = '簽到名單已清除。'
        api.reply_message(event.reply_token, TextSendMessage(text=reply_text))
        return

    # 非關鍵字訊息不回應
