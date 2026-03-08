from mcp.server.fastmcp import FastMCP
from pytubefix import YouTube
import asyncio
import os
import subprocess
import contextlib
import io

mcp = FastMCP("YouTube Downloader")

DOWNLOAD_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

def do_download(url: str, download_dir: str):
    os.makedirs(download_dir, exist_ok=True)
    video_path = None
    audio_path = None
    try:
        # Redirect stdout and stderr so that any debug prints from pytubefix
        # don't corrupt the JSON-RPC stdio protocol.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            yt = YouTube(url)
            title = yt.title
            
            video = yt.streams.filter(res="1080p", only_video=True).first()
            if not video:
                video = yt.streams.filter(only_video=True).order_by("resolution").last()
                
            audio = yt.streams.get_audio_only()
            
            safe_title = "".join(c for c in title if c not in r'\/:*?"<>|')
            output = os.path.join(download_dir, safe_title + ".mp4")
            
            video_path = video.download(output_path=download_dir, filename="video_temp")
            audio_path = audio.download(output_path=download_dir, filename="audio_temp")
            
            # Use -nostdin and stdin=subprocess.DEVNULL to ensure ffmpeg never
            # tries to read from the MCP stdio transport stream.
            subprocess.run(
                ["ffmpeg", "-nostdin", "-i", video_path, "-i", audio_path,
                 "-c:v", "copy", "-c:a", "aac", output, "-y"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                check=True
            )
            return output
    finally:
        if video_path and os.path.exists(video_path):
            try:
                os.remove(video_path)
            except Exception:
                pass
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except Exception:
                pass

@mcp.tool()
async def download_youtube_video(url: str) -> str:
    """Download a YouTube video at the best available quality (up to 1080p) and save it to the Downloads folder."""
    try:
        # Run entire blocking logic in a thread
        output = await asyncio.to_thread(do_download, url, DOWNLOAD_DIR)
        return f"Downloaded: {output}"
    except subprocess.CalledProcessError as e:
        return f"ffmpeg error code: {e.returncode}"
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run(transport="stdio")
