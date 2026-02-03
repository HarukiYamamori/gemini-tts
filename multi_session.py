from google.genai import types
import wave
import struct
import array
import os
import shutil
from generate_scripts import generate_script

def wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

def create_silence(duration_seconds=5, channels=1, rate=24000, sample_width=2):
    """無音のWAVデータを生成する"""
    num_frames = int(rate * duration_seconds)
    num_samples = num_frames * channels
    
    # 無音データを生成（0で埋める）
    if sample_width == 2:  # 16-bit
        silence = struct.pack('<' + 'h' * num_samples, *([0] * num_samples))
    else:
        raise ValueError(f"サンプル幅 {sample_width} は未対応です。")
    
    return silence

def resample_audio(data, from_rate, to_rate, channels=1, sample_width=2):
    """簡易的なサンプルレート変換（線形補間）"""
    if from_rate == to_rate:
        return data
    
    # 16-bit PCMデータを数値配列に変換
    if sample_width == 2:
        # little-endianの16-bit整数として読み取り
        num_samples = len(data) // 2
        samples = list(struct.unpack('<' + 'h' * num_samples, data))
        
        # サンプルレート変換の比率を計算
        ratio = to_rate / from_rate
        
        # 新しいサンプル数を計算
        new_length = int(len(samples) * ratio)
        new_samples = [0] * new_length
        
        # 線形補間でリサンプリング
        for i in range(new_length):
            src_index = i / ratio
            src_index_int = int(src_index)
            src_index_frac = src_index - src_index_int
            
            if src_index_int + 1 < len(samples):
                # 線形補間
                new_samples[i] = int(samples[src_index_int] * (1 - src_index_frac) + 
                                    samples[src_index_int + 1] * src_index_frac)
            elif src_index_int < len(samples):
                new_samples[i] = samples[src_index_int]
        
        # little-endianの16-bit整数としてパック
        return struct.pack('<' + 'h' * new_length, *new_samples)
    else:
        raise ValueError(f"サンプル幅 {sample_width} は未対応です。")

def combine_wav_files(file_list, output_file):
    """複数のWAVファイルを結合する（異なるパラメータの場合は最初のファイルのパラメータに統一）"""
    if not file_list:
        raise ValueError("結合するファイルがありません。")
    
    combined_data = b''
    params = None
    
    for file_path in file_list:
        with wave.open(file_path, 'rb') as wf:
            file_params = wf.getparams()
            
            if params is None:
                params = file_params
            else:
                # パラメータが異なる場合、最初のファイルのパラメータに変換
                if file_params != params:
                    print(f"警告: WAVファイル '{file_path}' のパラメータが異なります。")
                    print(f"  基準パラメータ: channels={params.nchannels}, sampwidth={params.sampwidth}, framerate={params.framerate}")
                    print(f"  ファイルパラメータ: channels={file_params.nchannels}, sampwidth={file_params.sampwidth}, framerate={file_params.framerate}")
                    
                    # チャンネル数とサンプル幅が異なる場合はエラー
                    if (file_params.nchannels != params.nchannels or 
                        file_params.sampwidth != params.sampwidth):
                        raise ValueError(
                            f"WAVファイル '{file_path}' のパラメータが互換性がありません。\n"
                            f"  基準: channels={params.nchannels}, sampwidth={params.sampwidth}, framerate={params.framerate}\n"
                            f"  ファイル: channels={file_params.nchannels}, sampwidth={file_params.sampwidth}, framerate={file_params.framerate}"
                        )
            
            data = wf.readframes(wf.getnframes())
            
            # サンプルレートが異なる場合は変換
            if params is not None and file_params.framerate != params.framerate:
                print(f"  サンプルレートを {file_params.framerate}Hz から {params.framerate}Hz に変換します。")
                data = resample_audio(data, file_params.framerate, params.framerate, 
                                     params.nchannels, params.sampwidth)
            
            combined_data += data
    
    with wave.open(output_file, 'wb') as wf_out:
        wf_out.setparams(params)
        wf_out.writeframes(combined_data)

def generate_single_question_audio(question_text, question_num, client, output_filename):
    """単一のquestionの音声を生成する"""
    try:
        # プロンプトを作成
        prompt = f"Say clearly: Question {question_num}: {question_text}"
        
        # APIリクエスト（単一スピーカー）
        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name='Iapetus',  # Clearな声を使用（必要に応じて変更可能）
                        )
                    )
                )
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

        # 音声ファイルを保存
        wave_file(output_filename, data)
        return output_filename
        
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        raise

def generate_questions_audio(questions, client, output_filename='questions.wav', silence_duration=5):
    """questionsの音声を生成する（各questionの後に無音を挿入）"""
    try:
        # tmpディレクトリを作成（存在しない場合）
        tmp_dir = 'tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        
        temp_files = []
        
        # 各questionを個別に生成
        for i, q in enumerate(questions, 1):
            question_text = q.get('question', '')
            
            # 一時ファイル名を生成（tmpディレクトリ内）
            temp_question_file = os.path.join(tmp_dir, f'temp_question_{i}.wav')
            temp_files.append(temp_question_file)
            
            # 各questionの音声を生成
            generate_single_question_audio(question_text, i, client, temp_question_file)
            
            # 最後のquestion以外は、無音を追加
            if i < len(questions):
                # 無音データを生成
                silence_data = create_silence(duration_seconds=silence_duration)
                
                # 無音を一時ファイルに保存（tmpディレクトリ内）
                temp_silence_file = os.path.join(tmp_dir, f'temp_silence_{i}.wav')
                temp_files.append(temp_silence_file)
                wave_file(temp_silence_file, silence_data)
        
        # すべてのファイルを結合（question + 無音 + question + 無音 + ...）
        combine_wav_files(temp_files, output_filename)
        print(f"質問音声ファイル '{output_filename}' を保存しました（各質問の後に{silence_duration}秒の無音を挿入）。")
        
        return output_filename
        
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        raise

def generate_multi_session_from_json(json_data, client, output_filename='out.wav'):
    """
    JSONデータからmulti_sessionの音声ファイルを生成する（会話 + questions）
    
    Args:
        json_data: dict型のJSONデータ（script, speaker, speaker_voice, questionsを含む）
        client: genai.Clientインスタンス
        output_filename: 出力ファイル名
    
    Returns:
        str: 生成されたファイル名（dataディレクトリ内のパス）
    """
    try:
        # ディレクトリを作成（存在しない場合）
        tmp_dir = 'tmp'
        data_dir = 'data'
        os.makedirs(tmp_dir, exist_ok=True)
        os.makedirs(data_dir, exist_ok=True)
        
        # JSONデータから情報を取得
        script = json_data.get('script', '')
        speakers = json_data.get('speaker', [])
        speaker_voices = json_data.get('speaker_voice', [])
        questions = json_data.get('questions', [])

        # プロンプトを作成（TTS指示を追加）
        prompt = f"TTS the following conversation:\n\n{script}"
        
        # speaker_voice_configsを動的に作成
        speaker_voice_configs = []
        for speaker, voice_name in zip(speakers, speaker_voices):
            speaker_voice_configs.append(
                types.SpeakerVoiceConfig(
                    speaker=speaker,
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice_name,
                        )
                    )
                )
            )
        
        # 会話部分のAPIリクエスト
        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(
                        speaker_voice_configs=speaker_voice_configs
                    )
                )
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
        
        conversation_data = part.inline_data.data

        # 会話部分を一時ファイルに保存（tmpディレクトリ内）
        conversation_file = os.path.join(tmp_dir, 'conversation_temp.wav')
        wave_file(conversation_file, conversation_data)
        
        # 最終出力ファイルのパス（dataディレクトリ内）
        output_path = os.path.join(data_dir, output_filename)
        
        # questionsがある場合、questionsの音声を生成して結合
        if questions:
            questions_file = os.path.join(tmp_dir, 'questions_temp.wav')
            generate_questions_audio(questions, client, questions_file)
            
            # 2つのファイルを結合
            combine_wav_files([conversation_file, questions_file], output_path)
            print(f"音声ファイル '{output_path}' を保存しました（会話 + 質問）。")
        else:
            # questionsがない場合は会話部分だけを出力
            shutil.move(conversation_file, output_path)
            print(f"音声ファイル '{output_path}' を保存しました（会話のみ）。")
        
        # tmpディレクトリを削除
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir)
            print(f"一時ディレクトリ '{tmp_dir}' を削除しました。")
        
        return output_path
        
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        # エラー時もtmpディレクトリを削除
        tmp_dir = 'tmp'
        if os.path.exists(tmp_dir):
            try:
                shutil.rmtree(tmp_dir)
                print(f"一時ディレクトリ '{tmp_dir}' を削除しました。")
            except:
                pass
        raise


# 使用例
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    import google.genai as genai
    from datetime import datetime
    
    load_dotenv()
    client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
    is_debug = os.getenv('DEBUG')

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