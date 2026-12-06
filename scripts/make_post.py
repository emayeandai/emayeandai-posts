#!/usr/bin/env python3
"""Build a TikTok post from a JSON spec.
Usage: make_post.py spec.json OUT_DIR
spec: {"type":"video"|"photos",
       "scenes":[{"style":"plum"|"lavender","html":"text with <span class=hl>highlight</span>","font":88,"seconds":4}],
       "end":true}
style plum = plum card on lavender; lavender = lavender card on plum.
Creates OUT_DIR/video.mp4 (1080x1920, 30fps) or OUT_DIR/photo-N.png (1080x1920).
"""
import json, os, subprocess, sys, tempfile, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Courgette&family=Lora:wght@600;700&family=Nunito:wght@600;700;800&display=swap" rel="stylesheet">'
def page(body, bg):
    return f'<!doctype html><html><head><meta charset="utf-8">{FONTS}<style>body{{margin:0;width:1080px;height:1920px;background:{bg};position:relative}}</style></head><body>{body}</body></html>'
def scene_html(s):
    if s["style"] == "plum":
        bg, cbg, fg, bd, hl = "#E6DCF0", "#3A2B47", "#FFF3C9", "#FFF3C9", "#F6C453"
    else:
        bg, cbg, fg, bd, hl = "#3A2B47", "#E6DCF0", "#3A2B47", "#3A2B47", "#C8452D"
    html = s["html"].replace('class=hl', f'style="color:{hl}"')
    card = (f'<div style="position:absolute;left:70px;right:70px;top:50%;transform:translateY(-50%);background:{cbg};color:{fg};border:6px solid {bd};border-radius:28px;padding:56px 54px;font-family:Lora,serif;font-weight:700;font-size:{s.get("font",88)}px;line-height:1.16;text-align:center">{html}</div>')
    return page(card, bg)
def end_html():
    cover = (ROOT / "assets/cover.png").as_uri()
    body = (f'<div style="position:absolute;left:90px;right:90px;top:46%;transform:translateY(-50%);display:flex;flex-direction:column;align-items:center;gap:34px;text-align:center;color:#FFF3C9">'
            f'<div style="perspective:1400px;margin-bottom:10px"><div style="position:relative;width:400px;height:640px;transform:rotateY(-24deg) rotateX(3deg);transform-style:preserve-3d;box-shadow:30px 34px 50px rgba(0,0,0,.35)"><img src="{cover}" style="width:400px;height:640px;display:block;border-radius:4px 10px 10px 4px"><div style="position:absolute;left:0;top:0;bottom:0;width:26px;background:linear-gradient(90deg,rgba(0,0,0,.28),rgba(255,255,255,.18) 60%,rgba(0,0,0,.05));border-radius:4px 0 0 4px"></div></div></div>'
            '<div style="font-family:Lora,serif;font-weight:700;font-size:90px;line-height:1.08">Follow for the <span style="color:#F6C453">tricks that actually helped.</span></div>'
            '<div style="font-family:Courgette,cursive;font-size:60px;color:#FDB5A8">Now on Amazon</div>'
            '<div style="background:#F6C453;color:#3A2B47;border-radius:50px;padding:20px 50px;font-size:50px;font-weight:800;font-family:Nunito,sans-serif">The AI-Powered Mom</div></div>')
    return page(body, "#3A2B47")

def main():
    spec = json.load(open(sys.argv[1])); out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    scenes = [(scene_html(s), s.get("seconds", 4)) for s in spec["scenes"]]
    if spec.get("end", True):
        scenes.append((end_html(), 4))
    tmp = pathlib.Path(tempfile.mkdtemp())
    pngs = []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width":1080,"height":1920}, device_scale_factor=2)
        for i, (html, sec) in enumerate(scenes, 1):
            f = tmp / f"s{i}.html"; f.write_text(html)
            pg.goto(f.as_uri(), wait_until="networkidle"); pg.evaluate("document.fonts.ready")
            png = tmp / f"s{i}.png"; pg.screenshot(path=str(png)); pngs.append((png, sec))
        b.close()
    if spec["type"] == "photos":
        from PIL import Image
        for i, (png, _) in enumerate(pngs, 1):
            Image.open(png).convert("RGB").resize((1080,1920)).save(out / f"photo-{i}.png")
        return
    clips = []
    for i, (png, sec) in enumerate(pngs, 1):
        fr = int(sec * 30); clip = tmp / f"c{i}.mp4"
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(png),"-vf",f"zoompan=z='1+0.04*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={fr}:s=1080x1920:fps=30,format=yuv420p","-c:v","libx264","-crf","20","-preset","veryfast","-pix_fmt","yuv420p",str(clip)], check=True)
        clips.append(clip)
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{c}'\n" for c in clips))
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-c","copy",str(out/"video.mp4")], check=True)
if __name__ == "__main__":
    main()
