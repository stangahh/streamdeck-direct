"""Turn a button from the layout into an action tuple for the driver."""
import os

KEYS = {"playpause": 179, "next": 176, "prev": 177, "volup": 175, "voldown": 174, "mute": 173}


def resolve(b, cfg):
    if b.get("cycle_bg"):
        return ("cycle_bg", None)
    if "goto" in b:
        return ("goto", b["goto"])
    if "brightness" in b:
        return ("brightness", b["brightness"])
    if "media" in b:
        return ("shell", 'powershell -NoProfile -Command "(New-Object -ComObject WScript.Shell)'
                         f'.SendKeys([char]{KEYS[b["media"]]})"')
    if "url" in b:
        return ("shell", f'start "" "{b["url"]}"')
    if "launch" in b:
        return ("shell", f'start "" "{os.path.expandvars(cfg.get("paths", {}).get(b["launch"], b["launch"]))}"')
    if "run" in b:
        return ("shell", b["run"])
    return None
