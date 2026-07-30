
import asyncio
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# YouTube Download Function (using yt-dlp)
async def download_youtube_video(url: str, output_path: Path) -> dict:
    """Download video from YouTube URL"""
    try:
        # Import yt-dlp
        import yt_dlp
        
        ydl_opts = {
            'format': 'best[ext=mp4]',
            'outtmpl': str(output_path / '%(title)s.%(ext)s'),
            'quiet': False, # Changed to False to see output
            'no_warnings': False, # Changed to False
        }
        
        print(f"Attempting to download {url} to {output_path}")
        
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
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'error': str(e)
        }

async def main():
    output_path = Path("storage/uploads")
    output_path.mkdir(parents=True, exist_ok=True)
    # Test with the specific video ID that failed for the user
    url = "https://www.youtube.com/watch?v=aywZrzNaKjs" 
    result = await download_youtube_video(url, output_path)
    print("Result:", result)

if __name__ == "__main__":
    asyncio.run(main())
