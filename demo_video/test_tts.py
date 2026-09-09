import asyncio
import edge_tts

async def test():
    tts = edge_tts.Communicate("Welcome to OVIO, the autonomous post-production studio for Google Cloud Agentic Cinema.", "en-US-ChristopherNeural")
    await tts.save("test_audio.mp3")
    print("TTS SUCCESS")

if __name__ == "__main__":
    asyncio.run(test())
