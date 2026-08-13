# 🎓 EduClip AI

> An AI-powered educational video processing platform that transforms YouTube videos into concise learning materials using speech transcription, AI summarization, and automated video generation.

<p align="center">

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi)
![Gemini](https://img.shields.io/badge/Google-Gemini_AI-4285F4?style=for-the-badge&logo=google)
![MoviePy](https://img.shields.io/badge/MoviePy-Video_Processing-red?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

</p>

---

# 📖 Overview

EduClip AI is a full-stack AI application that helps learners consume educational content more efficiently.

Instead of watching an entire educational video, users can submit a YouTube URL and automatically receive:

- 📝 AI-generated summary
- 📜 Video transcript
- 🎬 AI-generated explainer video
- 📊 Processing dashboard
- 📥 Downloadable output

The application combines FastAPI, Google Gemini AI, MoviePy, and yt-dlp to build a complete AI-powered learning assistant.

---

# ✨ Features

### 🔐 Authentication

- User Registration
- Secure Login
- JWT Authentication
- Protected API Routes

### 🎥 Video Processing

- Process YouTube Videos
- Automatic Video Download
- Transcript Extraction
- AI Summary Generation
- AI Explainer Video Generation

### 📊 Dashboard

- Processing Status
- Video History
- Analytics
- Download Generated Videos

### 🤖 AI Integration

- Google Gemini API
- Intelligent Content Summarization
- Educational Content Extraction

---

# 🛠 Tech Stack

## Frontend

- HTML5
- CSS3
- JavaScript

## Backend

- Python
- FastAPI
- Uvicorn

## AI

- Google Gemini API

## Video Processing

- MoviePy
- yt-dlp

## Authentication

- JWT
- bcrypt

## Database

- JSON-based Storage

---

# 📂 Project Structure

```text
EduClipAI
│
├── backend.py
├── server.py
├── video_producer.py
├── index.html
├── requirements.txt
├── README.md
├── .env
│
├── storage
│   ├── uploads
│   ├── clips
│   ├── exports
│   ├── thumbnails
│   └── db
│
├── __pycache__
└── venv
```

---

# 🚀 Installation

## 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/EduClipAI.git
cd EduClipAI
```

---

## 2. Create Virtual Environment

Windows

```bash
python -m venv venv
```

Activate

```bash
venv\Scripts\activate
```

---

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 4. Create Environment Variables

Create a file named `.env`

```env
SECRET_KEY=your_secret_key
GEMINI_API_KEY=your_gemini_api_key
```

---

## 5. Start Backend

```bash
python backend.py
```

Backend

```
http://localhost:8000
```

Swagger API

```
http://localhost:8000/docs
```

---

## 6. Start Frontend

```bash
python server.py
```

Frontend

```
http://localhost:8080
```

---

# 🔄 Workflow

```text
User Login
      │
      ▼
Paste YouTube URL
      │
      ▼
Download Video
      │
      ▼
Extract Transcript
      │
      ▼
Generate AI Summary
      │
      ▼
Create Explainer Video
      │
      ▼
Display Results
      │
      ▼
Download Video
```

---

# 📸 Screenshots

## Dashboard

> Add Dashboard Screenshot

---

## Processing

> Add Processing Screenshot

---

## Generated Result

> Add Final Output Screenshot

---

# 🔌 API Endpoints

## Authentication

```http
POST /api/auth/register
POST /api/auth/login
```

---

## Video Processing

```http
POST /api/videos/youtube

GET /api/videos

GET /api/videos/{id}

GET /api/videos/{id}/summary

GET /api/videos/{id}/transcript
```

---

## Analytics

```http
GET /api/analytics/dashboard
```

---

# 🧠 How AI Works

1. User submits a YouTube video.

2. yt-dlp downloads the video.

3. Transcript is extracted.

4. Google Gemini analyzes the transcript.

5. AI generates an educational summary.

6. MoviePy creates an explainer video.

7. Results are displayed on the dashboard.

---

# 💡 Future Improvements

- PDF Notes Generation
- Quiz Generation
- Flashcard Generation
- Multi-language Support
- User Profile Management
- Cloud Storage
- Email Notifications

---

# 📄 License

This project is licensed under the MIT License.

---

# 👨‍💻 Author

**Raahin Suhail S**

Full Stack Developer | Backend Python Developer

📧 Email: raahinsuhail5@gmail.com

🔗 LinkedIn: https://linkedin.com/in/raahinsuhail

💻 GitHub: https://github.com/Raahin-SUhail

🌐 Portfolio: https://personal-portfolio-beta-nine-57.vercel.app/
---

# ⭐ Support

If you found this project useful,

⭐ Star this repository

🍴 Fork it

🛠️ Contribute improvements

📢 Share it with others

---

<p align="center">

### Built with ❤️ using FastAPI, Google Gemini AI, and MoviePy

</p>
