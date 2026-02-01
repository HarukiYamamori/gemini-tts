from google.genai import types
from dotenv import load_dotenv

# .envファイルから環境変数を読み込む
load_dotenv()

def generate_single_session(prompt, client, wave_file):
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name='Gacrux',
                        )
                    )
                ),
            )
        )

        # レスポンスの検証
        if not response.candidates or len(response.candidates) == 0:
            raise ValueError("レスポンスに候補がありません。")
        
        if not response.candidates[0].content.parts or len(response.candidates[0].content.parts) == 0:
            raise ValueError("レスポンスにパーツがありません。")
        
        part = response.candidates[0].content.parts[0]
        if not hasattr(part, 'inline_data') or not part.inline_data:
            raise ValueError("レスポンスに音声データがありません。")
        
        data = part.inline_data.data
        
        file_name = 'out.wav'
        wave_file(file_name, data)
        print(f"音声ファイル '{file_name}' を保存しました。")
        
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        raise