
import os
import asyncio
from youtube_transcript_api import YouTubeTranscriptApi
import google.generativeai as genai

async def test_transcript():
    print("\n--- Testing YouTubeTranscriptApi ---")
    video_id = "jNQXAC9IVRw" # Me at the zoo
    try:
        # Try static method
        print("Attempting static method: YouTubeTranscriptApi.get_transcript...")
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        print(f"Success! First 50 chars: {str(transcript)[:50]}")
    except Exception as e:
        print(f"Static method failed: {e}")
        try:
            # Try instantiation
            print("Attempting instance method: YouTubeTranscriptApi().get_transcript...")
            transcript = YouTubeTranscriptApi().get_transcript(video_id)
            print(f"Success! First 50 chars: {str(transcript)[:50]}")
        except Exception as e2:
            print(f"Instance method failed: {e2}")

async def test_gemini():
    print("\n--- Testing Google Gemini ---")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY not found in env.")
        # Try to read from .env manually if present
        if os.path.exists(".env"):
            print("Reading .env file...")
            with open(".env", "r") as f:
                for line in f:
                    if line.startswith("GEMINI_API_KEY="):
                        api_key = line.strip().split("=", 1)[1].strip('"')
                        os.environ["GEMINI_API_KEY"] = api_key
                        print("Loaded key from .env")
                        break
    
    if not api_key:
        print("Skipping Gemini test (no key)")
        return

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content("Say 'Hello from Gemini!'")
        print(f"Gemini Response: {response.text}")
    except Exception as e:
        print(f"Gemini error: {e}")

if __name__ == "__main__":
    asyncio.run(test_transcript())
    asyncio.run(test_gemini())
