"""
EduClip AI - Enhanced Backend
Supports: YouTube URL + Direct Upload
Deployment: Render.com ready
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional, List
import os
import uuid
import shutil
import json
from datetime import datetime, timedelta
import asyncio
from pathlib import Path
import logging
import google.generativeai as genai
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter
from dotenv import load_dotenv

load_dotenv()

# JWT and Security
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Initialize FastAPI
app = FastAPI(
    title="EduClip AI API",
    description="AI-Enhanced Video Processing Platform",
    version="2.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add static mounts
app.mount("/storage/thumbnails", StaticFiles(directory="storage/thumbnails"), name="thumbnails")
app.mount("/storage/clips", StaticFiles(directory="storage/clips"), name="clips")
app.mount("/api/exports", StaticFiles(directory="storage/exports"), name="exports")

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440

# Storage directories
UPLOAD_DIR = Path("storage/uploads")
CLIPS_DIR = Path("storage/clips")
THUMBNAILS_DIR = Path("storage/thumbnails")
EXPORT_DIR = Path("storage/exports")
DB_DIR = Path("storage/db")

# Create directories
for directory in [UPLOAD_DIR, CLIPS_DIR, THUMBNAILS_DIR, EXPORT_DIR, DB_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Import Video Producer
try:
    from video_producer import produce_summary_video
except ImportError:
    logger.warning("video_producer.py not found or dependencies missing.")
    produce_summary_video = None

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# In-memory database (with JSON persistence)
def load_db(name, default_val=None):
    path = DB_DIR / f"{name}.json"
    if path.exists():
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading {name} db: {e}")
    return default_val if default_val is not None else {}

def save_db(name, data):
    path = DB_DIR / f"{name}.json"
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        logger.error(f"Error saving {name} db: {e}")

users_db = load_db("users")
videos_db = load_db("videos")
transcripts_db = load_db("transcripts")
summaries_db = load_db("summaries")
clips_db = load_db("clips")
analytics_db = load_db("analytics")

# Pydantic Models
class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str = "student"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

class VideoURLInput(BaseModel):
    url: HttpUrl
    title: str
    description: Optional[str] = None

class VideoProcessingStatus(BaseModel):
    video_id: str
    status: str
    progress: int
    message: str

# Helper Functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        user = users_db.get(email)
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

# YouTube Download Function (using yt-dlp)
async def download_youtube_video(url: str, output_path: Path) -> dict:
    """Download video from YouTube URL"""
    try:
        # Import yt-dlp
        import yt_dlp
        
        ydl_opts = {
            'format': 'best[ext=mp4]',
            'outtmpl': str(output_path / '%(title)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'logtostderr': False,
            'no_color': True,
            'no_plots': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'referer': 'https://www.google.com/',
            'http_headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                'Accept-Language': 'en-US,en;q=0.9',
                'Sec-Fetch-Mode': 'navigate',
            }
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            return {
                'success': True,
                'filename': filename,
                'title': info.get('title', 'Unknown'),
                'duration': info.get('duration', 0),
                'thumbnail': info.get('thumbnail', ''),
            }
    except Exception as e:
        logger.error(f"YouTube download error: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


# AI Processing Functions
async def get_youtube_transcript(video_id: str, url: str) -> dict:
    """Fetch transcript from YouTube"""
    try:
        # Extract video ID from URL if needed
        if "v=" in url:
            yt_id = url.split("v=")[1].split("&")[0]
        elif "youtu.be/" in url:
            yt_id = url.split("youtu.be/")[1].split("?")[0]
        else:
            yt_id = url

        # Use instantiation and fetch method for this version of the library
        api = YouTubeTranscriptApi()
        transcript_data = api.fetch(yt_id)
        
        # Format for display
        segments = []
        full_text = ""
        
        # Iterate over snippets in the FetchedTranscript object
        for item in transcript_data.snippets:
            segments.append({
                'start': item.start,
                'end': item.start + item.duration,
                'text': item.text
            })
            full_text += item.text + " "
            
        return {
            'success': True,
            'transcript': {
                'transcript_id': str(uuid.uuid4()),
                'video_id': video_id,
                'full_text': full_text,
                'segments': segments,
                'language': transcript_data.language_code,
                'confidence_score': 1.0,
                'created_at': datetime.utcnow().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Transcript error: {str(e)}")
        # detailed logging
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': str(e)}

async def generate_gemini_summary(text: str) -> dict:
    """Generate summary using Gemini"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not found in environment")
        return None
        
    genai.configure(api_key=api_key)
    # Use gemini-flash-latest for stability
    model = genai.GenerativeModel('gemini-flash-latest')
    
    prompt = f"""
    Analyze the following video transcript and generate a structured script for a professional "AI Explainer Video".
    The output must follow a 6-scene structure designed for students.

    1. **Scene 1 (Title)**: Catchy title and context.
    2. **Scene 2 (Problem)**: The specific problem or knowledge gap this video addresses.
    3. **Scene 3 (Concepts)**: 3-5 core concepts broken down simply.
    4. **Scene 4 (Process)**: A step-by-step pipeline or flow (Input -> Logic -> Output).
    5. **Scene 5 (Use Case)**: A relatable real-world example of applying this.
    6. **Scene 6 (Summary)**: 3-4 key takeaways.

    For each scene, provide "visual_metaphor" keywords that describe a flat vector/infographic visual (e.g., "gears turning", "flowchart with glowing lines", "magnifying glass over code").

    Return ONLY a JSON object with this exact structure:
    {{
        "scene_1_title": {{
            "title": "Clear Topic Title",
            "context": "Short introductory context line",
            "visual_metaphor": "educational icons, brain, book"
        }},
        "scene_2_problem": {{
            "statement": "The main problem addressed",
            "keywords": ["challenge 1", "challenge 2"],
            "visual_metaphor": "tangled wires, question marks"
        }},
        "scene_3_concepts": [
            {{
                "point": "Short concept name",
                "explanation": "Simple 1-sentence explanation",
                "visual_metaphor": "connecting dots, building blocks"
            }}
        ],
        "scene_4_process": {{
            "input": "Starting point",
            "logic": "The core transformation",
            "output": "The final result",
            "visual_metaphor": "pipeline, data flowing"
        }},
        "scene_5_use_case": {{
            "scenario": "A student using this in X way",
            "visual_metaphor": "laptop screen with clean UI"
        }},
        "scene_6_summary": {{
            "takeaways": ["Takeaway 1", "Takeaway 2", "Takeaway 3"],
            "visual_metaphor": "checkmarks, glowing lightbulb"
        }},
        "executive_summary": "A 2-3 sentence overview for the UI",
        "key_concepts": ["Concept A", "Concept B", "Concept C"],
        "topics": [{{"name": "Introduction", "timestamp": 0.0}}, {{"name": "Core Logic", "timestamp": 30.0}}],
        "learning_objectives": ["Objective 1", "Objective 2"],
        "exam_qa": [
            {{"question": "Question 1?", "answer": "Answer 1"}},
            {{"question": "Question 2?", "answer": "Answer 2"}},
            {{"question": "Question 3?", "answer": "Answer 3"}},
            {{"question": "Question 4?", "answer": "Answer 4"}},
            {{"question": "Question 5?", "answer": "Answer 5"}},
            {{"question": "Question 6?", "answer": "Answer 6"}},
            {{"question": "Question 7?", "answer": "Answer 7"}},
            {{"question": "Question 8?", "answer": "Answer 8"}}
        ],
        "interview_questions": [
            {{"question": "Interview Q1", "answer": "Interview A1"}},
            {{"question": "Interview Q2", "answer": "Interview A2"}},
            {{"question": "Interview Q3", "answer": "Interview A3"}},
            {{"question": "Interview Q4", "answer": "Interview A4"}},
            {{"question": "Interview Q5", "answer": "Interview A5"}},
            {{"question": "Interview Q6", "answer": "Interview A6"}},
            {{"question": "Interview Q7", "answer": "Interview A7"}},
            {{"question": "Interview Q8", "answer": "Interview A8"}}
        ]
    }}
    
    Transcript:
    {text[:30000]} 
    """ # Truncate to avoid token limits if very long
    
    try:
        response = model.generate_content(prompt)

        print("=" * 80)
        print("RAW GEMINI RESPONSE")
        print("=" * 80)
        print(response.text)
        print("=" * 80)

        text_response = response.text.strip()

        if "```json" in text_response:
            text_response = text_response.split("```json")[1].split("```")[0].strip()
        elif "```" in text_response:
            text_response = text_response.split("```")[1].strip()

        return json.loads(text_response)

    except Exception as e:
        import traceback
        traceback.print_exc()
        print("FULL ERROR:", e)
        return None

async def process_video_ai(video_id: str):
    """AI processing pipeline"""
    try:
        video = videos_db[video_id]
        
        # Step 1: Transcribing
        video['status'] = 'transcribing'
        video['progress'] = 10
        
        # Get transcript
        transcript_result = {'success': False}
        if video.get('url'):
            transcript_result = await get_youtube_transcript(video_id, video['url'])
        
        if transcript_result['success']:
            transcript = transcript_result['transcript']
            transcripts_db[video_id] = transcript
            save_db("transcripts", transcripts_db)
            full_text = transcript['full_text']
        else:
            # Fallback to dummy transcript if real one fails
            full_text = "Transcript unavailable. Analyzing metadata only."
            transcripts_db[video_id] = {
                'transcript_id': str(uuid.uuid4()),
                'video_id': video_id,
                'full_text': full_text,
                'segments': [],
                'language': 'en',
                'created_at': datetime.utcnow().isoformat()
            }
            save_db("transcripts", transcripts_db)
        
        video['progress'] = 40
        save_db("videos", videos_db)
        
        # Step 2: Analyzing with Gemini
        video['status'] = 'analyzing'
        
        # Check for API Key
        gemini_summary = await generate_gemini_summary(full_text)
        
        if gemini_summary:
            summary = {
                'summary_id': str(uuid.uuid4()),
                'video_id': video_id,
                **gemini_summary,
                'created_at': datetime.utcnow().isoformat()
            }
            # Step 3: Optional Video Summary Reel
            if produce_summary_video:
                video['status'] = 'generating_reel'
                video['progress'] = 80
                try:
                    export_path = await produce_summary_video(video_id, summary)
                    if export_path:
                        summary['summary_video_url'] = f"/api/exports/{video_id}_explainer.mp4"
                except Exception as ve:
                    logger.error(f"Reel generation error: {ve}")

            # SAVE TO DATABASE
            summaries_db[video_id] = summary
            save_db("summaries", summaries_db)
            video['status'] = 'complete'
            video['progress'] = 100
            save_db("videos", videos_db)
        else:
            # Enhanced Mock Data (if no API key or error)
            summary = {
                'summary_id': str(uuid.uuid4()),
                'video_id': video_id,
                'executive_summary': '⚠️ AI Generation Failed. Please check your GEMINI_API_KEY or connection.',
                'key_concepts': ['API Configuration', 'Environment Setup'],
                'learning_objectives': ['Set GEMINI_API_KEY', 'Check Internet Connection'],
                'topics': [{'name': 'Error Handling', 'timestamp': 0.0}],
                'exam_qa': [
                    {"question": "API Error?", "answer": "Check key."},
                    {"question": "How to fix?", "answer": "Restart app."},
                    {"question": "Missing field?", "answer": "Check formatting."}
                ],
                'interview_questions': [
                    {"question": "What is .env?", "answer": "Config file."},
                    {"question": "Backend port?", "answer": "8000 default."}
                ],
                'scene_1_title': {"title": "Error", "context": "AI Content Generation Missing"},
                'scene_6_summary': {"takeaways": ["Check API logs", "Verify API Key"]},
                'created_at': datetime.utcnow().isoformat()
            }
            
        # SAVE TO DATABASE (Ensuring it saves even if mock data is used)
        summaries_db[video_id] = summary
        save_db("summaries", summaries_db)
        
        # Step 3: Generating Clips (Mapped from topics)
        video['status'] = 'generating_clips'
        video['progress'] = 80
        
        clip_ids = []
        # Use topics from summary to generate clip markers
        topics = summary.get('topics', [])
        if not topics:
             topics = [{'name': 'Main Content', 'timestamp': 0.0}]
             
        for i, topic in enumerate(topics):
            clip_id = str(uuid.uuid4())
            start_time = topic.get('timestamp', 0.0)
            # Estimate end time (next topic or +60s)
            end_time = topics[i+1]['timestamp'] if i < len(topics)-1 else start_time + 60.0
            
            clip = {
                'clip_id': clip_id,
                'video_id': video_id,
                'title': topic['name'],
                'description': f'Segment regarding {topic["name"]}',
                'start_time': start_time,
                'end_time': end_time,
                'duration': end_time - start_time,
                'importance_score': 0.9,
                'file_path': '', # No actual file splitting in this version
                'thumbnail_path': '',
                'views': 0,
                'created_at': datetime.utcnow().isoformat()
            }
            clips_db[clip_id] = clip
            clip_ids.append(clip_id)
            
        save_db("clips", clips_db)
        video['clip_ids'] = clip_ids
        
        # Complete
        video['status'] = 'complete'
        video['progress'] = 100
        video['processed_at'] = datetime.utcnow().isoformat()
        save_db("videos", videos_db)
        
        logger.info(f"Video {video_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Processing error for video {video_id}: {str(e)}")
        video['status'] = 'failed'
        video['progress'] = 0
        video['error'] = str(e)
        save_db("videos", videos_db)


# API Endpoints

@app.get("/")
async def root():
    return {
        "message": "EduClip AI API v2.0",
        "status": "online",
        "features": ["YouTube URL", "Direct Upload", "AI Processing"],
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0"
    }

@app.post("/api/auth/register", response_model=Token)
async def register(user: UserRegister):
    """Register a new user"""
    if user.email in users_db:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_password = get_password_hash(user.password)
    
    user_data = {
        "user_id": user_id,
        "username": user.username,
        "email": user.email,
        "password_hash": hashed_password,
        "role": user.role,
        "created_at": datetime.utcnow().isoformat(),
        "is_active": True
    }
    
    users_db[user.email] = user_data
    save_db("users", users_db)
    
    access_token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "user_id": user_id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        }
    }

@app.post("/api/auth/login", response_model=Token)
async def login(user: UserLogin):
    """Login user"""
    user_data = users_db.get(user.email)
    
    if not user_data or not verify_password(user.password, user_data["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    access_token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "user_id": user_data["user_id"],
            "username": user_data["username"],
            "email": user_data["email"],
            "role": user_data["role"]
        }
    }

@app.post("/api/videos/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """Upload video directly"""
    try:
        # Validate file type
        allowed_types = ['video/mp4', 'video/avi', 'video/mov', 'video/mkv', 'video/webm']
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Invalid file type. Supported: MP4, AVI, MOV, MKV, WEBM")
        
        # Generate video ID
        video_id = str(uuid.uuid4())
        
        # Save file
        file_path = UPLOAD_DIR / f"{video_id}_{file.filename}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Create video record
        video_data = {
            "video_id": video_id,
            "user_id": current_user["user_id"],
            "title": title,
            "description": description,
            "file_path": str(file_path),
            "filename": file.filename,
            "status": "processing",
            "progress": 0,
            "uploaded_at": datetime.utcnow().isoformat(),
            "views": 0,
            "source": "upload"
        }
        
        videos_db[video_id] = video_data
        save_db("videos", videos_db)
        
        # Start background processing
        background_tasks.add_task(process_video_ai, video_id)
        
        return {
            "success": True,
            "video_id": video_id,
            "message": "Video uploaded successfully. Processing started.",
            "status": "processing"
        }
        
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/videos/youtube")
async def process_youtube_url(
    background_tasks: BackgroundTasks,
    data: VideoURLInput,
    current_user: dict = Depends(get_current_user)
):
    """Process video from YouTube URL"""
    try:
        video_id = str(uuid.uuid4())
        
        # Create initial video record
        video_data = {
            "video_id": video_id,
            "user_id": current_user["user_id"],
            "title": data.title,
            "description": data.description,
            "url": str(data.url),
            "status": "downloading",
            "progress": 0,
            "uploaded_at": datetime.utcnow().isoformat(),
            "views": 0,
            "source": "youtube"
        }
        
        videos_db[video_id] = video_data
        save_db("videos", videos_db)
        
        # Download and process in background
        async def download_and_process():
            # Download video
            result = await download_youtube_video(str(data.url), UPLOAD_DIR)
            
            if result['success']:
                video_data['file_path'] = result['filename']
                video_data['status'] = 'processing'
                video_data['progress'] = 10
                save_db("videos", videos_db)
                
                # Start AI processing
                await process_video_ai(video_id)
            else:
                video_data['status'] = 'failed'
                video_data['error'] = result.get('error', 'Download failed')
        
        background_tasks.add_task(download_and_process)
        
        return {
            "success": True,
            "video_id": video_id,
            "message": "YouTube video download started. Processing will begin automatically.",
            "status": "downloading"
        }
        
    except Exception as e:
        logger.error(f"YouTube processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@app.get("/api/videos/{video_id}/status")
async def get_video_status(
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get video processing status"""
    video = videos_db.get(video_id)
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    return {
        "video_id": video_id,
        "status": video["status"],
        "progress": video["progress"],
        "title": video["title"],
        "source": video.get("source", "upload")
    }

@app.get("/api/videos/{video_id}/transcript")
async def get_transcript(
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get video transcript"""
    transcript = transcripts_db.get(video_id)
    
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")
    
    return transcript

@app.get("/api/videos/{video_id}/summary")
async def get_summary(
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get video summary"""
    summary = summaries_db.get(video_id)
    
    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")
    
    return summary

@app.get("/api/videos/{video_id}/clips")
async def get_clips(
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get video clips"""
    video = videos_db.get(video_id)
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    clip_ids = video.get('clip_ids', [])
    clips = [clips_db[clip_id] for clip_id in clip_ids if clip_id in clips_db]
    
    return {"clips": clips, "total": len(clips)}

@app.get("/api/videos")
async def list_videos(
    current_user: dict = Depends(get_current_user)
):
    """List all videos for current user"""
    user_videos = [
        {
            "video_id": v["video_id"],
            "title": v["title"],
            "description": v.get("description"),
            "status": v["status"],
            "progress": v["progress"],
            "uploaded_at": v["uploaded_at"],
            "source": v.get("source", "upload"),
            "views": v.get("views", 0)
        }
        for v in videos_db.values()
        if v["user_id"] == current_user["user_id"]
    ]
    
    return {"videos": user_videos, "total": len(user_videos)}

@app.get("/api/analytics/dashboard")
async def get_dashboard(
    current_user: dict = Depends(get_current_user)
):
    """Get analytics dashboard data"""
    user_videos = [v for v in videos_db.values() if v["user_id"] == current_user["user_id"]]
    
    total_videos = len(user_videos)
    completed_videos = len([v for v in user_videos if v["status"] == "complete"])
    total_clips = sum(len(v.get("clip_ids", [])) for v in user_videos)
    total_views = sum(v.get("views", 0) for v in user_videos)
    
    return {
        "total_videos": total_videos,
        "completed_videos": completed_videos,
        "processing_videos": total_videos - completed_videos,
        "total_clips": total_clips,
        "total_views": total_views,
        "recent_videos": user_videos[:5]
    }

@app.delete("/api/videos/{video_id}")
async def delete_video(
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a video"""
    video = videos_db.get(video_id)
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    if video["user_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Delete files
    if "file_path" in video:
        file_path = Path(video["file_path"])
        if file_path.exists():
            file_path.unlink()
    
    # Delete from databases
    videos_db.pop(video_id, None)
    transcripts_db.pop(video_id, None)
    summaries_db.pop(video_id, None)
    
    # Delete clips
    clip_ids = video.get("clip_ids", [])
    for clip_id in clip_ids:
        clips_db.pop(clip_id, None)
    
    save_db("videos", videos_db)
    save_db("transcripts", transcripts_db)
    save_db("summaries", summaries_db)
    save_db("clips", clips_db)
    
    return {"success": True, "message": "Video deleted successfully"}

# Run server
if __name__ == "__main__":
    import uvicorn
    import sys
    
    # Fix for "ConnectionResetError: [WinError 10054]" on Windows
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
