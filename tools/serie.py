import json, pathlib
def S(shot, setting, mood, lines, keywords, sfx=(), **kw):
    return {"set": setting, "shot": shot, "mood": mood, "lines": lines, "keywords": keywords, "sfx": [list(x) for x in sfx], **kw}
NOTE = "Gedankenspiel – keine echte Warnung"
base = {"kind": "fiction", "note": NOTE, "style": "drama", "voice_style": "documentary", "claims": [], "sources": [],
        "hashtags": ["#waswärewenn", "#9minuten", "#gedankenspiel", "#3danimation", "#serie"]}
e1 = {**base, "slug": "9min-f1-alarm", "topic": "9 Minuten Folge 1 Alarm: Bunker oder Auto", "title": "9 Minuten – Folge 1: Der Alarm",
 "caption": "Du hast neun Minuten. Bunker oder Auto? Schreib es in die Kommentare, die Mehrheit entscheidet Folge 2. (Gedankenspiel)",
 "description": "Was würdest du tun? Animiertes Gedankenspiel.", "pinned_comment": "BUNKER oder AUTO? Und warum?", "cover_time": 1.6,
 "scenes": [
  S("teaser", "city", "tense", ["In neun Minuten ist dieser Himmel weiss."], ["neun", "weiss"], [("boom", 0.9)]),
  S("evening", "city", "none", ["Noch trinkst du Kaffee.", "Berlin. Ein ganz normaler Abend."], ["Kaffee", "normaler"], [("whoosh", 0.0)]),
  S("alarm", "city", "tense", ["Dann schreit dein Handy.", "Raketenalarm. Keine Übung."], ["schreit", "Raketenalarm"], [("alert", 0.0), ("siren", 1.4)]),
  S("mia", "city", "tense", ["Deine Tochter Mia schaut dich an.", "Was ist das für ein Ton?"], ["Mia", "Ton"], [("siren", 0.4), ("heartbeat", 2.0)], subtitle_margin=430),
  S("street", "city", "tense", ["Draussen rennen alle.", "Die Strassen sind schon voll."], ["rennen", "voll"], [("siren", 0.0), ("whoosh", 0.1)]),
  S("choice", "city", "build", ["Unten: der alte Bunker im Keller.", "Draussen: dein Auto, voll getankt.", "Dir bleiben sechs Minuten."], ["Bunker", "Auto", "sechs"], [("ding", 0.2), ("heartbeat", 4.0)]),
  S("vote", "studio", "tense", ["Du entscheidest.", "Bunker oder Auto?"], ["entscheidest", "Bunker", "Auto"], [("hit", 0.05), ("heartbeat", 1.5)], subtitle_margin=430),
 ]}
e2 = {**base, "slug": "9min-f2-klopfen", "topic": "9 Minuten Folge 2 Klopfen an der Bunkertür", "title": "9 Minuten – Folge 2: Das Klopfen",
 "caption": "Zu zweit zehn Tage. Zu viert fünf. Machst du die Tür auf? AUF oder ZU – schreib es in die Kommentare. (Gedankenspiel)",
 "description": "Was würdest du tun? Animiertes Gedankenspiel.", "pinned_comment": "AUF oder ZU? Und warum?", "cover_time": 14.0,
 "scenes": [
  S("knocking", "bunker", "tense", ["Es klopft. Und du hast Angst."], ["klopft", "Angst"], [("knock", 0.15)]),
  S("count_cans", "bunker", "none", ["Tag zwei im Bunker.", "Für euch beide reicht das Essen zehn Tage."], ["zwei", "zehn"], [("whoosh", 0.0)]),
  S("child", "bunker", "none", ["Mia fragt, wann ihr raus dürft.", "Du lügst: Bald."], ["Mia", "lügst"], []),
  S("peephole", "bunker", "tense", ["Wieder drei Schläge.", "Durch den Spion: Tom von nebenan.", "Mit seinem kleinen Sohn."], ["Tom", "Sohn"], [("knock", 0.1), ("heartbeat", 2.4)]),
  S("split_cans", "bunker", "build", ["Lässt du sie rein, seid ihr vier.", "Dann reicht alles nur fünf Tage."], ["vier", "fünf"], [("hit", 2.4)]),
  S("latch", "bunker", "tense", ["Deine Hand liegt am Riegel.", "Draussen flüstert Tom: Bitte."], ["Riegel", "Bitte"], [("heartbeat", 0.2), ("creak", 1.3), ("heartbeat", 2.4)]),
  S("vote_door", "studio", "tense", ["Machst du auf?", "Schreib es: auf oder zu?"], ["auf", "zu"], [("hit", 0.05), ("heartbeat", 1.4)], subtitle_margin=430),
 ]}
for s in (e1, e2):
    pathlib.Path("stories", s["slug"] + ".json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
from reelfactory import agents
for s in (e1, e2):
    print(s["slug"], agents.check_script(s) or "Drehbuch ok")
