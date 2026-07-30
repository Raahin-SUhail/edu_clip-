
import os
import asyncio
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi
import google.generativeai as genai

load_dotenv()

async def test_transcript():
    print("\n--- Testing YouTubeTranscriptApi Fix ---")
    video_id = "jNQXAC9IVRw" # Me at the zoo
    try:
        # Use instantiation and fetch method
        print("Attempting: YouTubeTranscriptApi().fetch(video_id)...")
        transcript = YouTubeTranscriptApi().fetch(video_id)
        # Check if it returns a list directly or an object
        print(f"Type: {type(transcript)}")
        if isinstance(transcript, list):
            print(f"Success! First item: {transcript[0]}")
        else:
             print(f"Returned object: {transcript}")
             # If it's an object, maybe it has a .fetch() method or is the result?
             # Based on _api.py line 127: return self._fetcher.fetch(video_id) which returns ?
             # Line 56 says -> FetchedTranscript
             # Let's inspect it
             print(f"Dir: {dir(transcript)}")
             
    except Exception as e:
        print(f"Method failed: {e}")

async def test_gemini():
    print("\n--- Testing Google Gemini Fix ---")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY not found in env.")
        return

    try:
        genai.configure(api_key=api_key)
        # Use a model from the list we saw earlier
        model = genai.GenerativeModel('gemini-1.5-flash-latest') 
        response = model.generate_content("Say 'Hello from Gemini!'")
        print(f"Gemini Response: {response.text}")
    except Exception as e:
        print(f"Gemini error: {e}")
        try:
             # Fallback to gemini-pro if flash fails
             print("Trying gemini-pro...")
             model = genai.GenerativeModel('gemini-pro')
             response = model.generate_content("Say 'Hello from Gemini Pro!'")
             print(f"Gemini Pro Response: {response.text}")
        except Exception as e2:
             print(f"Gemini Pro error: {e2}")

if __name__ == "__main__":
    asyncio.run(test_transcript())
    asyncio.run(test_gemini())
