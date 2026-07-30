
import os
from dotenv import load_dotenv
import google.generativeai as genai

def check_key():
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    
    print("-" * 50)
    print(f"Checking GEMINI_API_KEY...")
    
    if not api_key:
        print("❌ ERROR: GEMINI_API_KEY not found in environment variables.")
        print("Please check your .env file.")
        return
        
    print(f"✅ Key found: {api_key[:5]}...{api_key[-5:]}")
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-flash-latest')
        print("Attempting test generation with gemini-flash-latest...")
        response = model.generate_content("Hello, reply with 'OK' if you can read this.")
        print(f"✅ API Response: {response.text.strip()}")
        print("API Key is working correctly!")
    except Exception as e:
        print(f"❌ API Error: {str(e)}")
        print("Your key might be invalid or quota exceeded.")

    print("-" * 50)

if __name__ == "__main__":
    check_key()
