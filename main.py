from google import genai
import os
from datetime import datetime
from dotenv import load_dotenv
from multi_session import generate_multi_session_from_json
from generate_scripts import generate_script

# .envファイルから環境変数を読み込む
load_dotenv()
client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
is_debug = os.getenv('DEBUG', '').lower() in ('true', '1')

if is_debug:
    # JSONデータの例
    json_data = {
        'script': 'Sarah: "Hi, Tom! How was your weekend?" Tom: "It was great, Sarah! I went hiking in the mountains." Sarah: "Oh, really? That sounds like fun. Was the weather good?" Tom: "Perfect! Sunny and not too hot. How about yours?" Sarah: "I just relaxed at home and read a book."', 
        'speaker': ['Sarah', 'Tom'], 
        'speaker_voice': ['Autonoe', 'Puck'], 
        'questions': [
            {
                'question': 'What did Tom do last weekend?', 
                'answer': 'He went hiking in the mountains.', 
                'explanation': "Tom explicitly states, 'I went hiking in the mountains.'"
            }, 
            # {
            #     'question': 'What was the weather like when Tom went hiking?', 
            #     'answer': 'It was sunny and not too hot.', 
            #     'explanation': "Tom describes the weather as 'Perfect! Sunny and not too hot.'"
            # }, 
            # {
            #     'question': 'What did Sarah do last weekend?', 
            #     'answer': 'She relaxed at home and read a book.', 
            #     'explanation': "Sarah mentions, 'I just relaxed at home and read a book.'"
            # }
        ]
    }
else:
    # 台本を自動生成
    json_data = generate_script()

# タイムスタンプ付きのファイル名を生成
timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
output_filename = f'output_{timestamp}.wav'

# 音声ファイルを生成
generate_multi_session_from_json(json_data, client, output_filename)
