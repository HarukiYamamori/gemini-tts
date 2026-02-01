from google import genai
from google.genai import types
import wave
import os
from dotenv import load_dotenv
from single_session import generate_single_session
from multi_session import generate_multi_session

# .envファイルから環境変数を読み込む
load_dotenv()

# Set up the wave file to save the output:
def wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

# APIキーを.envファイルから取得
api_key = os.getenv('GOOGLE_API_KEY')
if not api_key:
    raise ValueError("GOOGLE_API_KEY環境変数が設定されていません。")

client = genai.Client(api_key=api_key)

# generate_single_session("Say angrily: おちんちんビローーん!びろろろろーーーーん!!!", client, wave_file)

multi_session_prompt = """
TTS the following conversation between Joe and Jane:
         Joe: How's it going today Jane?
         Jane: Not too bad, how about you?
         Joe: I'm doing well, thanks.
         Jane: That's good to hear.
         Joe: What are you up to today?
         Jane: I'm going to the store to get some groceries.
         Joe: What are you going to get?
         Jane: I'm going to get some vegetables and fruits.
         Joe: That sounds good.
"""

generate_multi_session(multi_session_prompt, client, wave_file)
