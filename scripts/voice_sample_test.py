"""Generate BoardSetuHub Phase 2 soft female AI voiceover samples using edge-tts."""

import asyncio
from pathlib import Path

try:
    import edge_tts
except ImportError as exc:
    raise SystemExit("edge-tts is not installed. Run: pip install edge-tts") from exc

OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "audio-samples"

SAMPLES = [
    (
        "sample_hinglish_swara.mp3",
        "hi-IN-SwaraNeural",
        "-4%",
        "हेलो स्टूडेंट्स! क्लास 10 मैथ्स का ये 3 मार्क्स का सवाल हर साल बोर्ड एग्जाम में आता है। "
        "चलिए, सिर्फ 30 सेकंड में इसे सबसे आसान तरीके से समझते हैं, और इसके फ्री नोट्स आप BoardSetuHub पर पढ़ सकते हैं।",
    ),
    (
        "sample_english_neerja.mp3",
        "en-IN-NeerjaNeural",
        "-4%",
        "Hey students! This 3-mark question from Class 10 Science appears almost every year in board exams. "
        "Let us solve it step by step in just 30 seconds, and grab the free translated notes on BoardSetuHub.",
    ),
]


async def generate_all() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, voice, rate, text in SAMPLES:
        out_path = OUT_DIR / filename
        communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
        await communicate.save(str(out_path))
        print(f"Saved: {out_path}")


if __name__ == "__main__":
    asyncio.run(generate_all())
