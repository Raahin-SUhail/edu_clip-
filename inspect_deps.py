
import os
from dotenv import load_dotenv
import youtube_transcript_api
from youtube_transcript_api import YouTubeTranscriptApi
import google.generativeai as genai

load_dotenv()

print(f"youtube_transcript_api file: {youtube_transcript_api.__file__}")
print(f"YouTubeTranscriptApi attributes: {dir(YouTubeTranscriptApi)}")

api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
    print("Listing Gemini Models:")
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")
    except Exception as e:
        print(f"Error listing models: {e}")
else:
    print("No API key for Gemini model listing")
