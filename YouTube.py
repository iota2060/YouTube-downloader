from pytubefix import YouTube
from pytubefix.cli import on_progress
import subprocess
import os

url = input("Enter YouTube URL: ")

yt = YouTube(url, on_progress_callback=on_progress)
print(yt.title)

# Download 1080p video (video only)
video = yt.streams.filter(res="1080p", only_video=True).first()
if not video:
    print("1080p not available, using highest available...")
    video = yt.streams.filter(only_video=True).order_by("resolution").last()

# Download best audio
audio = yt.streams.get_audio_only()

print("Downloading video...")
video_path = video.download(filename="video_temp")
print("Downloading audio...")
audio_path = audio.download(filename="audio_temp")

# Sanitize title for filename
title = "".join(c for c in yt.title if c not in r'\/:*?"<>|')
output = title + ".mp4"

print("Merging...")
subprocess.run(["ffmpeg", "-i", video_path, "-i", audio_path,
                "-c:v", "copy", "-c:a", "aac", output, "-y"])

os.remove(video_path)
os.remove(audio_path)
print(f"Saved: {output}")
