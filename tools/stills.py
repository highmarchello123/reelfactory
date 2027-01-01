import json, sys, time
from reelfactory import config, db, produce
story = json.load(open(sys.argv[1], encoding="utf-8"))
row = db.one("SELECT id FROM reels WHERE slug=?", (story["slug"],))
rid = row["id"] if row else db.insert("reels", slug=story["slug"], title=story["title"], topic=story["topic"], status="script_checked", story=json.dumps(story, ensure_ascii=False), created=db.now())
cfg = config.load(); cfg["render_scale"] = 0.35; cfg["render_samples"] = 12
out = produce.reel_dir(story["slug"])
plan = produce.scene_plan(story, cfg, produce.voiceover(story, cfg, out))
t = time.time()
frames, s = produce.render(plan, out, cfg, lambda p, m: None, stills=True)
print("stills", frames, round(s), "s; Länge", plan["scenes"][-1]["end"])
from PIL import Image
files = sorted(frames.glob("s*/*.png"))
w, h = Image.open(files[0]).size
sheet = Image.new("RGB", (w * 6, h * ((len(files) + 5) // 6)))
for i, f in enumerate(files):
    sheet.paste(Image.open(f), ((i % 6) * w, (i // 6) * h))
sheet.save(out / "sheet.jpg", quality=88)
print(out / "sheet.jpg")
