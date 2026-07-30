import os
import uuid
import json
import requests
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from gtts import gTTS
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, vfx
import textwrap
import numpy as np

# Setup directories
EXPORT_DIR = Path("storage/exports")
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR = Path("storage/temp")
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Configuration - Professional Academic Palette
VIDEO_SIZE = (1280, 720) # 720p
PALETTE = {
    "bg": (15, 17, 26),      # Deep Navy
    "surface": (26, 27, 38), # Surface Dark
    "blue": (79, 172, 254),  # Blue
    "purple": (142, 45, 226),# Purple
    "teal": (0, 242, 254),   # Teal
    "white": (240, 246, 252),# Off white
    "accent": (123, 108, 255)# Primary Accent
}

def get_font(size=40, bold=False):
    """Get system font (Windows)"""
    paths = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf" 
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def draw_rounded_rect(draw, coords, radius, fill):
    """Helper to draw professional rounded rectangles"""
    draw.rounded_rectangle(coords, radius=radius, fill=fill)

def fetch_asset(keyword, output_path):
    """Fetch flat vector icons/illustrations to avoid realistic faces"""
    try:
        # Forcing 'flat vector illustration minimal infographic' style
        search_query = keyword.replace(" ", ",") + ",flat,vector,icon"
        url = f"https://loremflickr.com/512/512/{search_query}"
        # We use source.unsplash or loremflickr for better flat content
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                f.write(response.content)
            return True
    except Exception as e:
        print(f"Asset Fetch Error ({keyword}): {e}")
    return False

# --- Scene Renderers ---

def render_scene_1(data, filename):
    """Scene 1: Title & Context - Minimal & Professional"""
    img = Image.new('RGB', VIDEO_SIZE, color=PALETTE["bg"])
    draw = ImageDraw.Draw(img)
    
    title = data.get("title", "Educational Insight")
    context = data.get("context", "Powered by EduClip AI")
    
    # Draw simple background geometry
    draw.ellipse([-100, -100, 300, 300], fill=(20, 25, 40))
    
    # Draw Title (Center)
    title_font = get_font(80, bold=True)
    w = draw.textlength(title, font=title_font)
    draw.text(((1280-w)/2, 280), title, font=title_font, fill=PALETTE["blue"])
    
    # Draw Context
    context_font = get_font(35)
    w_c = draw.textlength(context, font=context_font)
    draw.text(((1280-w_c)/2, 400), context, font=context_font, fill=PALETTE["white"])
    
    # Simple underline
    draw.rectangle([640-100, 480, 640+100, 484], fill=PALETTE["purple"])
    
    img.save(filename)
    return filename

def render_scene_2(data, filename):
    """Scene 2: Problem Statement - Visualized with Challenge Keywords"""
    img = Image.new('RGB', VIDEO_SIZE, color=PALETTE["bg"])
    draw = ImageDraw.Draw(img)
    
    statement = data.get("statement", "The Core Challenge")
    keywords = data.get("keywords", [])
    
    # Title
    draw.text((80, 60), "THE PROBLEM", font=get_font(40, bold=True), fill=PALETTE["accent"])
    
    # Main statement
    s_font = get_font(50)
    lines = textwrap.wrap(statement, width=45)
    y = 160
    for line in lines:
        draw.text((100, y), line, font=s_font, fill=PALETTE["white"])
        y += 70
        
    # Keywords as tags
    y += 50
    x = 100
    tag_font = get_font(30, bold=True)
    for kw in keywords[:4]:
        kw_w = draw.textlength(kw, font=tag_font)
        draw_rounded_rect(draw, [x, y, x + kw_w + 40, y + 60], 15, fill=PALETTE["surface"])
        draw.text((x + 20, y + 15), kw, font=tag_font, fill=PALETTE["teal"])
        x += kw_w + 60
        if x > 1100: break
        
    img.save(filename)
    return filename

def render_scene_3(concept, filename, asset_path=None):
    """Scene 3: Concept Explanation - Infographic Style"""
    img = Image.new('RGB', VIDEO_SIZE, color=PALETTE["bg"])
    draw = ImageDraw.Draw(img)
    
    # Header
    draw.text((80, 40), "CORE CONCEPT", font=get_font(30, bold=True), fill=PALETTE["blue"])
    
    # Point Title
    p_font = get_font(65, bold=True)
    draw.text((80, 100), concept.get("point", "Key Idea"), font=p_font, fill=PALETTE["white"])
    
    # Explanation Side
    exp_font = get_font(40)
    lines = textwrap.wrap(concept.get("explanation", ""), width=30)
    y = 250
    for line in lines:
        draw.text((80, y), line, font=exp_font, fill=PALETTE["white"])
        y += 55

    # Asset on the right
    if asset_path and os.path.exists(asset_path):
        try:
            asset_img = Image.open(asset_path).convert("RGBA")
            asset_img = ImageOps.fit(asset_img, (500, 500))
            img.paste(asset_img, (720, 150), asset_img if asset_img.mode == 'RGBA' else None)
        except: pass
        
    img.save(filename)
    return filename

def render_scene_4(data, filename):
    """Scene 4: Pipeline Flow - Visualizing Process"""
    img = Image.new('RGB', VIDEO_SIZE, color=PALETTE["bg"])
    draw = ImageDraw.Draw(img)
    
    draw.text((80, 60), "HOW IT WORKS", font=get_font(40, bold=True), fill=PALETTE["teal"])
    
    # Draw Flowchart boxes
    boxes = [
        (100, data.get("input", "Input"), PALETTE["blue"]),
        (540, data.get("logic", "Logic"), PALETTE["purple"]),
        (980, data.get("output", "Output"), PALETTE["accent"])
    ]
    
    box_font = get_font(30, bold=True)
    for x, text, color in boxes:
        draw_rounded_rect(draw, [x, 300, x + 200, 420], 10, fill=color)
        wrapped = textwrap.wrap(text, width=12)
        ty = 320
        for l in wrapped[:2]:
            tw = draw.textlength(l, font=box_font)
            draw.text((x + (200-tw)/2, ty), l, font=box_font, fill=PALETTE["white"])
            ty += 40
            
    # Arrows
    draw.rectangle([300, 360, 540, 364], fill=PALETTE["white"])
    draw.rectangle([740, 360, 980, 364], fill=PALETTE["white"])
    
    img.save(filename)
    return filename

def render_scene_6(data, filename):
    """Scene 6: Final Summary"""
    img = Image.new('RGB', VIDEO_SIZE, color=PALETTE["bg"])
    draw = ImageDraw.Draw(img)
    
    draw.text((80, 60), "KEY TAKEAWAYS", font=get_font(40, bold=True), fill=PALETTE["blue"])
    
    y = 180
    takeaways = data.get("takeaways", [])
    t_font = get_font(35)
    for item in takeaways[:4]:
        draw.ellipse([80, y+10, 100, y+30], fill=PALETTE["teal"])
        lines = textwrap.wrap(item, width=55)
        for line in lines:
            draw.text((130, y), line, font=t_font, fill=PALETTE["white"])
            y += 50
        y += 30
        
    img.save(filename)
    return filename

async def produce_summary_video(video_id, data):
    """Generate the full Advanced AI Explainer Video"""
    print(f"Starting Pro AI Explainer Production for {video_id}...")
    clips = []
    temp_files = []
    
    try:
        # --- Build Scene Sequences ---
        
        # 1. Title
        s1_file = TEMP_DIR / f"{video_id}_s1.png"
        render_scene_1(data.get("scene_1_title", {}), str(s1_file))
        a1_file = TEMP_DIR / f"{video_id}_a1.mp3"
        s1_text = f"{data['scene_1_title']['title']}. {data['scene_1_title']['context']}"
        gTTS(text=s1_text, lang='en').save(str(a1_file))
        
        c1_audio = AudioFileClip(str(a1_file))
        duration1 = c1_audio.duration + 1
        c1 = ImageClip(str(s1_file)).with_duration(duration1).with_audio(c1_audio)
        # In MoviePy 2.x, animations are best handled with simple tools or omitted if buggy
        # We'll stick to static clips for maximum reliability in this environment
        clips.append(c1)
        temp_files.extend([s1_file, a1_file])

        # 2. Problem
        s2_file = TEMP_DIR / f"{video_id}_s2.png"
        render_scene_2(data.get("scene_2_problem", {}), str(s2_file))
        a2_file = TEMP_DIR / f"{video_id}_a2.mp3"
        s2_text = f"The core challenge we address is: {data['scene_2_problem']['statement']}"
        gTTS(text=s2_text, lang='en').save(str(a2_file))
        
        c2_audio = AudioFileClip(str(a2_file))
        duration2 = c2_audio.duration + 1
        c2 = ImageClip(str(s2_file)).with_duration(duration2).with_audio(c2_audio)
        clips.append(c2)
        temp_files.extend([s2_file, a2_file])

        # 3. Concepts
        for idx, concept in enumerate(data.get("scene_3_concepts", [])[:3]):
            si_file = TEMP_DIR / f"{video_id}_s3_{idx}.png"
            ai_file = TEMP_DIR / f"{video_id}_a3_{idx}.mp3"
            asset_file = TEMP_DIR / f"{video_id}_asset_{idx}.jpg"
            
            asset_path = None
            if fetch_asset(concept.get("visual_metaphor", "idea"), str(asset_file)):
                asset_path = str(asset_file)
                temp_files.append(asset_file)
                
            render_scene_3(concept, str(si_file), asset_path)
            narr = f"Next, let's understand {concept['point']}. {concept['explanation']}"
            gTTS(text=narr, lang='en').save(str(ai_file))
            
            ci_audio = AudioFileClip(str(ai_file))
            duration_i = ci_audio.duration + 1
            ci = ImageClip(str(si_file)).with_duration(duration_i).with_audio(ci_audio)
            clips.append(ci)
            temp_files.extend([si_file, ai_file])

        # 4. Pipeline
        s4_file = TEMP_DIR / f"{video_id}_s4.png"
        render_scene_4(data.get("scene_4_process", {}), str(s4_file))
        a4_file = TEMP_DIR / f"{video_id}_a4.mp3"
        p = data.get("scene_4_process", {})
        s4_text = f"The process flow works by taking {p.get('input')}, applying {p.get('logic')}, and producing {p.get('output')}."
        gTTS(text=s4_text, lang='en').save(str(a4_file))
        
        c4_audio = AudioFileClip(str(a4_file))
        duration4 = c4_audio.duration + 1
        clips.append(ImageClip(str(s4_file)).with_duration(duration4).with_audio(c4_audio))
        temp_files.extend([s4_file, a4_file])

        # 5. Use Case
        use_case = data.get("scene_5_use_case", {})
        s5_file = TEMP_DIR / f"{video_id}_s5.png"
        render_scene_1({"title": "REAL WORLD USE CASE", "context": use_case.get("scenario", "Applying this knowledge in practice.")}, str(s5_file))
        a5_file = TEMP_DIR / f"{video_id}_a5.mp3"
        s5_text = f"In the real world, {use_case.get('scenario', 'this can be applied effectively across various domains.')}"
        gTTS(text=s5_text, lang='en').save(str(a5_file))
        
        c5_audio = AudioFileClip(str(a5_file))
        duration5 = c5_audio.duration + 1
        clips.append(ImageClip(str(s5_file)).with_duration(duration5).with_audio(c5_audio))
        temp_files.extend([s5_file, a5_file])

        # 6. Summary
        s6_file = TEMP_DIR / f"{video_id}_s6.png"
        render_scene_6(data.get("scene_6_summary", {}), str(s6_file))
        a6_file = TEMP_DIR / f"{video_id}_a6.mp3"
        s6_text = "To summarize, the key takeaways are. " + ". ".join(data['scene_6_summary'].get("takeaways", []))
        gTTS(text=s6_text, lang='en').save(str(a6_file))
        
        c6_audio = AudioFileClip(str(a6_file))
        duration6 = c6_audio.duration + 1
        clips.append(ImageClip(str(s6_file)).with_duration(duration6).with_audio(c6_audio))
        temp_files.extend([s6_file, a6_file])

        # --- Concatenate & Export ---
        final_video = concatenate_videoclips(clips, method="compose")
        output_filename = EXPORT_DIR / f"{video_id}_explainer.mp4"
        final_video.write_videofile(str(output_filename), fps=10, codec="libx264")
        
        return str(output_filename)
        
    except Exception as e:
        print(f"Explainer Production Error: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        for f in temp_files:
            try:
                if os.path.exists(f): os.remove(f)
            except: pass

if __name__ == "__main__":
    # Test stub for Pro Explainer
    test_data = {
        "scene_1_title": {"title": "The Power of AI", "context": "How Machine Learning transforms our world", "visual_metaphor": "brain"},
        "scene_2_problem": {"statement": "Manual data processing is too slow for modern research scales.", "keywords": ["Efficiency", "Big Data"], "visual_metaphor": "clock"},
        "scene_3_concepts": [
            {"point": "Neural Networks", "explanation": "Systems inspired by the human brain to process complex patterns.", "visual_metaphor": "network"},
            {"point": "Data Processing", "explanation": "Turning raw numbers into meaningful insights automatically.", "visual_metaphor": "data chart"}
        ],
        "scene_4_process": {"input": "Raw Data", "logic": "Neural Processing", "output": "Clear Prediction", "visual_metaphor": "gears"},
        "scene_5_use_case": {"scenario": "A researcher using AI to analyze millions of medical records.", "visual_metaphor": "microscope"},
        "scene_6_summary": {"takeaways": ["AI speeds up research.", "It finds hidden patterns.", "Continuous learning improves results."], "visual_metaphor": "stars"}
    }
    import asyncio
    asyncio.run(produce_summary_video("test_pro_explainer", test_data))
