from fishaudio import FishAudio
from fishaudio.exceptions import FishAudioError
from fishaudio.types import Prosody, TTSConfig

PAGE_SIZE = 100


def get_available_voices(
    api_key: str, language: str | None = None, self_only: bool = False
) -> tuple[list[dict], int]:
    client = FishAudio(api_key=api_key)
    page = client.voices.list(
        page_size=PAGE_SIZE,
        page_number=1,
        language=language,
        self_only=self_only,
        sort_by="task_count",
    )

    voices = [
        {
            "id": v.id,
            "title": v.title,
            "languages": list(v.languages),
            "tags": list(v.tags),
        }
        for v in page.items
    ]
    return voices, page.total


def synthesize_speech(
    text: str,
    api_key: str,
    reference_id: str,
    output_path: str,
    speed: float = 1.0,
    volume: float = 0.0,
    audio_format: str = "mp3",
) -> tuple[bool, str]:
    client = FishAudio(api_key=api_key)
    config = TTSConfig(
        reference_id=reference_id,
        prosody=Prosody(speed=speed, volume=volume),
        format=audio_format,
    )

    try:
        audio = client.tts.convert(text=text, config=config)
    except FishAudioError as exc:
        return False, str(exc)

    with open(output_path, "wb") as f:
        f.write(audio)

    return True, "音声の生成が完了しました"
