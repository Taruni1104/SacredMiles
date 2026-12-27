"""Offline, catalogue-based narration and an original captioned visual episode.

The input is a server-owned catalogue record, never user-submitted text. No
external media provider or credentials are required. Generated media is cached
by version and source content; one worker renders at a time.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Lock
import wave

from PIL import Image, ImageDraw, ImageFont

VERSION = "1"
CACHE = Path(os.getenv("SACREDMILES_MEDIA_CACHE", "/tmp/sacredmiles-media"))
RENDER_LOCK = Lock()
WIDTH, HEIGHT = 960, 540
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def episode_segments(destination):
    return [
        ("Discover", f"Welcome to SacredMiles. Today we explore {destination['name']}, in {destination['state']}, India."),
        ("Catalogue story", f"Our provisional destination catalogue describes this place as follows. {destination['description']}"),
        ("Travel thoughtfully", "This short episode is an illustration based on our unreviewed catalogue, not a verified historical or visitor guide. Before you travel, check official local sources for opening hours, access, and cultural guidance."),
    ]


def _font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def _wrap(draw, text, font, max_width):
    words = text.split()
    lines, line = [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and draw.textlength(candidate, font=font) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def _card(path, destination, section, text, index):
    image = Image.new("RGB", (WIDTH, HEIGHT), "#122E29")
    draw = ImageDraw.Draw(image)
    # Original abstract line art; deliberately not a photograph of the site.
    for radius in range(120, 360, 42):
        draw.ellipse((WIDTH-60-radius, -radius+30, WIDTH-60+radius, radius+30), outline="#31544A", width=2)
    draw.rounded_rectangle((42, 38, WIDTH-42, HEIGHT-42), 22, fill="#FAF5E8", outline="#C5A36A", width=3)
    draw.text((75, 63), f"SACREDMILES   /   DESTINATION EPISODE   /   0{index+1}", font=_font(19, True), fill="#705328")
    title_font = _font(38, True)
    title_lines = _wrap(draw, destination["name"], title_font, 810)
    y = 112
    for line in title_lines:
        draw.text((75, y), line, font=title_font, fill="#183D34")
        y += 49
    draw.text((76, y+3), destination["state"], font=_font(23), fill="#49665E")
    y += 57
    draw.line((75,y,WIDTH-75,y), fill="#D7C59F", width=2)
    draw.text((75,y+18), section.upper(), font=_font(20, True), fill="#705328")
    body_size = 26
    body_font = _font(body_size)
    lines = _wrap(draw,text,body_font,800)
    while len(lines) > 6 and body_size > 19:
        body_size -= 1
        body_font = _font(body_size)
        lines = _wrap(draw,text,body_font,800)
    ty=y+53
    for line in lines:
        draw.text((75,ty),line,font=body_font,fill="#233832")
        ty += body_size+7
    draw.text((75, HEIGHT-73), "Illustrative design • catalogue content not independently verified", font=_font(16), fill="#705328")
    image.save(path)


def _run(args):
    subprocess.run(args, check=True, capture_output=True, timeout=45)


def _timecode(value):
    ms = round(value*1000)
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02}.{ms:03}"


def media_directory(destination):
    fingerprint = hashlib.sha256(json.dumps(episode_segments(destination), ensure_ascii=False).encode()).hexdigest()[:12]
    return CACHE / f"{destination['id']}-{VERSION}-{fingerprint}"


def render_episode(destination):
    target = media_directory(destination)
    expected = ("audio.mp3", "video.mp4", "captions.vtt", "poster.png")
    if all((target / filename).is_file() for filename in expected):
        return target
    if not shutil.which("ffmpeg"):
        raise RuntimeError("Media renderer is unavailable.")
    if not RENDER_LOCK.acquire(timeout=12):
        raise RuntimeError("Media renderer is busy. Please try again shortly.")
    try:
        if all((target / filename).is_file() for filename in expected):
            return target
        CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE, prefix="episode-") as folder:
            tmp = Path(folder)
            duration = 0.0
            cues, frame_list = ["WEBVTT\n"], []
            wavs = []
            for i, (section, text) in enumerate(episode_segments(destination)):
                txt, wav, png = tmp / f"{i}.txt", tmp / f"{i}.wav", tmp / f"{i}.png"
                txt.write_text(text, encoding="utf-8")
                # The Flite voice is offline and synthetic; no source recordings.
                _run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",f"flite=textfile={txt}:voice=slt","-ac","1","-ar","22050",str(wav)])
                with wave.open(str(wav),"rb") as stream:
                    seconds = stream.getnframes()/stream.getframerate()
                if seconds <= 0 or seconds > 90:
                    raise RuntimeError("Invalid narration duration.")
                _card(png,destination,section,text,i)
                wavs.append(wav)
                frame_list += [f"file '{png}'",f"duration {seconds:.6f}"]
                cues += [f"{_timecode(duration)} --> {_timecode(duration+seconds)}", text, ""]
                duration += seconds
            frame_list.append(f"file '{png}'")
            with wave.open(str(tmp/"joined.wav"),"wb") as out:
                out.setnchannels(1); out.setsampwidth(2); out.setframerate(22050)
                for wav in wavs:
                    with wave.open(str(wav),"rb") as source:
                        out.writeframes(source.readframes(source.getnframes()))
            (tmp/"frames.txt").write_text("\n".join(frame_list)+"\n")
            (tmp/"captions.vtt").write_text("\n".join(cues)+"\n",encoding="utf-8")
            shutil.copyfile(tmp/"0.png",tmp/"poster.png")
            _run(["ffmpeg","-y","-loglevel","error","-i",str(tmp/"joined.wav"),"-c:a","libmp3lame","-b:a","64k",str(tmp/"audio.mp3")])
            _run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(tmp/"frames.txt"),"-i",str(tmp/"joined.wav"),"-vf","fps=15","-c:v","libx264","-preset","veryfast","-crf","25","-pix_fmt","yuv420p","-c:a","aac","-b:a","64k","-movflags","+faststart","-shortest","-threads","2",str(tmp/"video.mp4")])
            target.mkdir(exist_ok=True)
            for filename in expected:
                os.replace(tmp/filename,target/filename)
        return target
    finally:
        RENDER_LOCK.release()
