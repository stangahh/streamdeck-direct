"""Video background art: crop to the deck's aspect, retime, crossfade into a seamless loop."""
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageEnhance


class VideoArt:
    def __init__(self, path, cols, rows, fps=20, speed=0.7, crossfade=1.5, dim=0.85, per_key=108, trim=None):
        W, H = cols * per_key, rows * per_key
        vf = f"crop=ih*{cols}/{rows}:ih,scale={W}:{H},setpts=PTS/{speed},fps={fps}"
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error"] + (["-t", str(trim)] if trim else []) + ["-i", str(path), "-vf", vf,
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        raw_bytes = subprocess.run(cmd, capture_output=True, check=True).stdout
        size = W * H * 3
        raw = [Image.frombytes("RGB", (W, H), raw_bytes[i:i + size]) for i in range(0, len(raw_bytes) - size + 1, size)]
        n, c = len(raw), int(crossfade * fps)
        out = []
        for i in range(n - c):   # tail fades into the head so the last frame flows into the first
            out.append(Image.blend(raw[n - c + i], raw[i], i / c) if i < c else raw[i])
        if dim != 1.0:
            out = [ImageEnhance.Brightness(f).enhance(dim) for f in out]
        self.frames = out
        self.n = len(out)

    def art(self, t, F=None):
        return self.frames[t % self.n]
