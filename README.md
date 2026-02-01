# Gemini TTS

Google Gemini APIを使用したText-to-Speech（TTS）のサンプルプロジェクトです。

## 機能

- **単一スピーカー音声生成**: 1人の声でテキストを音声化
- **複数スピーカー会話生成**: 複数の声で会話を音声化
- **台本自動生成**: AIでリスニング問題用の台本を自動生成
- **質問付き音声生成**: 会話と質問を含む音声ファイルの生成

## セットアップ

### 1. 仮想環境の作成

```bash
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
```

### 2. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 3. 環境変数の設定

`.env`ファイルを作成し、以下を記述：

```
GOOGLE_API_KEY=your-api-key-here
```

## 使い方

### 単一スピーカー音声生成

```python
from single_session import generate_single_session
import google.genai as genai
import os
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))

generate_single_session("Say cheerfully: Hello, world!", client, wave_file)
```

### 複数スピーカー会話生成

```python
from multi_session import generate_multi_session_from_json
import google.genai as genai
import os
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))

json_data = {
    'script': 'Sarah: "Hi, Tom!" Tom: "Hello, Sarah!"',
    'speaker': ['Sarah', 'Tom'],
    'speaker_voice': ['Autonoe', 'Puck'],
    'questions': [
        {'question': 'What did Tom say?'}
    ]
}

generate_multi_session_from_json(json_data, client, 'output.wav')
```

### 台本の自動生成

```python
from generate_scripts import generate_script

script_data = generate_script()
print(script_data)
```

## ファイル構成

- `main.py`: メイン実行ファイル
- `single_session.py`: 単一スピーカー音声生成
- `multi_session.py`: 複数スピーカー音声生成と質問付き音声生成
- `generate_scripts.py`: 台本自動生成
- `requirements.txt`: 依存パッケージ一覧

## 利用可能なボイス

以下のボイスが利用可能です：

- Zephyr, Autonoe (Bright)
- Puck, Laomedeia (Upbeat)
- Kore, Orus, Alnilam (Firm)
- Achird (フレンドリー)
- Iapetus, Erinome (Clear)
- その他多数

詳細は`generate_scripts.py`内のvoiceリストを参照してください。

## 注意事項

- APIキーは`.env`ファイルに保存し、Gitにコミットしないでください
- 音声生成にはトークンが消費されます（無音データはローカル生成のため消費されません）
- 生成された音声ファイルは`data/`ディレクトリに保存されます

## ライセンス

MIT
