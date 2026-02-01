import google.genai as genai
import json
import re
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List

# .envファイルから環境変数を読み込む
load_dotenv()

client =genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))

model_name = "gemini-2.5-flash"


def generate_content(client, model_name, generation_config, prompt):

    try:
        # AIにリクエストを送信
        response = client.models.generate_content(
            model=model_name, 
            contents=prompt,
            config=generation_config)
        fixed_json_text = re.sub(r'(?<!\\)\\(?![\\"])', r'\\\\', response.text)
        print(f"{fixed_json_text}")
        parsed_data = json.loads(fixed_json_text)
        return parsed_data  # 生成されたJSONを返す
    except json.JSONDecodeError:
        raise ValueError("JSONパースエラーが発生しました。")
    except Exception as e:
        raise RuntimeError(f"問題生成中にエラーが発生しました: {str(e)}")


def generate_script():
    """TTSの台本を生成するサービス関数"""

    class Question(BaseModel):
        question: str = Field(description="The questions of the TTS.")
        answer: str = Field(description="The answers of the TTS.")
        explanation: str = Field(description="The explanations of the TTS.")

    class Script(BaseModel):
        script: str = Field(description="The script of the TTS.")
        speaker: List[str] = Field(description="The speaker of the TTS.")
        speaker_voice: List[str] = Field(description="The voice of the speaker.")
        questions: List[Question] = Field(description="The questions of the TTS.")

    generation_config = {
        "response_mime_type": "application/json",
        "response_json_schema": Script.model_json_schema(),    
    }

    prompt = f"""
    【指示】
    英語のリスニング問題用の台本を用意してください。
    後にgemini ttsで音声ファイルを生成するため、セリフの内容は以下の要件を満たしてください。

    【要件】
    - セリフは100文字以内に収めること
    - セリフは自然な会話のように見えるように作成すること

    【形式】
    - 対話

    【条件】
    - 対話形式で台本を作成する際は、どの人物のセリフかを明確にすること
    - また、台本中に出てくる人物名は speaker に設定し、それぞれのspeakerのvoiceは以下のリストから選択してください
    - また、文章に関する問題は questions に設定し、それぞれの問題の答えは answers に設定し、それぞれの問題の解説は explanations に設定してください

    【解答について】
    - 回答は日本語文章で作成してください。

   【voiceリスト】
    # 「--」の後ろが声の特徴/タイプです（日本語含む）。

    Zephyr -- Bright, High-pitched（女性）
    Autonoe -- Bright, Middle-pitched（女性）

    Puck -- Upbeat, Middle-pitched（男性）
    Laomedeia -- アップビート, high-pitched（女性）

    Charon -- 情報が豊富, Lower-pitched（男性）
    Rasalgethi -- 情報が豊富, Middle-pitched（男性）
    Sadaltager -- 知識が豊富, middle-pitched（男性）

    Kore -- Firm, Middle-pitched（女性）
    Orus -- Firm, Lower-mid-pitched（男性）
    Alnilam -- Firm, lower-mid-pitched（男性）

    Fenrir -- Excitable, Lower-mid-pitched（男性）

    Leda -- Youthful, High-pitched（女性）

    Aoede -- Breezy, Middle-pitched（女性）

    Callirrhoe -- のんびり屋, Middle-pitched（女性）

    Enceladus -- Breathy, Lower-pitched（男性）

    Iapetus -- Clear, lower-mid-pitched（男性）
    Erinome -- クリア, Middle-pitched（女性）

    Umbriel -- Easy-going, Lower-mid-pitched（男性）

    Algieba -- Smooth, Lower-pitched（男性）
    Despina -- Smooth, Middle-pitched（女性）

    Algenib -- Gravelly, Lower-pitched（男性）

    Achernar -- Soft, high-pitched（女性）

    Schedar -- Even, Lower-mid-pitched（男性）

    Gacrux -- 成人向け, Middle-pitched（女性）

    Pulcherrima -- 転送, Middle-pitched（男性）

    Achird -- フレンドリー, Lower-mid-pitched（男性）

    Zubenelgenubi -- カジュアル, Lower-mid-pitched（男性）

    Vindemiatrix -- Gentle, Middle-pitched（女性）

    Sadachbia -- Lively, Lower-pitched（男性）

    Sulafat -- Warm, middle-pitched（女性）
    """
    
    return generate_content(client, model_name, generation_config, prompt)


if __name__ == "__main__":
    print(generate_script())
