import requests
import json
import os
from jose import jwt
from datetime import datetime, timedelta

# Configuration from backend.py
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"

def create_test_token(email):
    expire = datetime.utcnow() + timedelta(minutes=60)
    to_encode = {"sub": email, "exp": expire}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def test_api():
    # 1. Get a video ID from the database
    try:
        with open('storage/db/videos.json', 'r') as f:
            videos = json.load(f)
            video_id = list(videos.keys())[0]
            email = videos[video_id]['user_id']
    except Exception as e:
        print(f"Error reading videos.json: {e}")
        return

    # 2. Create token
    token = create_test_token(email)
    
    # 3. Fetch Summary
    url = f"http://localhost:8000/api/videos/{video_id}/summary"
    headers = {"Authorization": f"Bearer {token}"}
    
    print(f"\n--- Testing API for Video: {video_id} ---\n")
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            summary = response.json()
            print("SUCCESS! Received AI Summary Content:")
            print(json.dumps({
                "title": summary.get('scene_1_title', {}).get('title'),
                "executive_summary": summary.get('executive_summary'),
                "key_concepts": summary.get('key_concepts'),
                "learning_objectives": summary.get('learning_objectives')
            }, indent=4))
        else:
            print(f"FAILED: Status {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Request Error: {e}")

if __name__ == "__main__":
    test_api()
