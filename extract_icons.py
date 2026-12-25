"""Extract app icons from the shortcuts listed under `paths:` in the layout, so buttons can show the apps' own logos.
Windows only. Writes assets/icons/<key>.png (256 px). Usage: extract_icons.py [--out DIR]"""
import os, subprocess, sys, tempfile
from pathlib import Path

import config

PS = r'''
param($lnk, $out)
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public static class Ico { [DllImport("user32.dll", CharSet=CharSet.Unicode)]
  public static extern uint PrivateExtractIcons(string f, int i, int w, int h, IntPtr[] h2, uint[] ids, uint n, uint fl);
  [DllImport("user32.dll")] public static extern bool DestroyIcon(IntPtr h); }
"@
$sc = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$src = $sc.IconLocation.Split(',')[0]
if (-not $src) { $src = $sc.TargetPath }
$src = [Environment]::ExpandEnvironmentVariables($src)
$h = New-Object IntPtr[] 1; $ids = New-Object uint32[] 1
if ([Ico]::PrivateExtractIcons($src, 0, 256, 256, $h, $ids, 1, 0) -lt 1) { exit 1 }
$bmp = [System.Drawing.Icon]::FromHandle($h[0]).ToBitmap()
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
[Ico]::DestroyIcon($h[0]) | Out-Null
'''


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else config.HERE / "assets/icons"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False) as f:
        f.write(PS)
    try:
        for name, target in config.load().get("paths", {}).items():
            lnk = os.path.expandvars(target)
            if not os.path.exists(lnk):
                print(f"skip {name}: {lnk} not found")
                continue
            r = subprocess.run(["powershell", "-NoProfile", "-File", f.name, lnk, str(out / f"{name}.png")])
            print(("wrote" if r.returncode == 0 else "failed"), name)
    finally:
        os.unlink(f.name)


if __name__ == "__main__":
    main()
