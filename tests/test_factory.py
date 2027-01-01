import json
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer

import pytest

from reelfactory import agents, audio, config, db, pipeline, publish, server, social, subtitles, validate

STORY = json.loads((config.ROOT / "stories" / "regentonne.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def tmp_data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)


def passed_reel():
    rid = pipeline.reel_from_story(STORY)
    db.update("reels", rid, qc=json.dumps({"passed": True}), status="done")
    out = config.DATA / "reels" / db.reel(rid)["slug"]
    out.mkdir(parents=True)
    (out / "final.mp4").write_bytes(b"x")
    return rid


def test_story_passes_script_rules():
    assert agents.check_script(STORY) == []


def test_script_rules_reject_greeting_and_unverified_facts():
    bad = {**STORY, "slug": "x", "kind": "fact", "claims": []}
    bad["scenes"] = [{**bad["scenes"][0], "lines": ["Hallo zusammen."]}] + bad["scenes"][1:]
    problems = " ".join(agents.check_script(bad))
    assert "Einleitung" in problems and "belegt" in problems


def test_claim_needs_two_domains_and_real_quote():
    quote = "Der Aufzug wurde mit einer Fangvorrichtung ausgestattet"
    pages = {"https://a.example.org/x": quote, "https://b.beispiel.ch/y": "Text: " + quote + "."}
    ev = [{"url": u, "quote": quote} for u in pages]
    assert agents.verify_claims([{"text": "t", "evidence": ev}], pages)[0]["verified"]
    assert not agents.verify_claims([{"text": "t", "evidence": ev[:1]}], pages)[0]["verified"]
    fake = [{"url": u, "quote": "Dieses Zitat steht nirgends auf der Seite"} for u in pages]
    assert not agents.verify_claims([{"text": "t", "evidence": fake}], pages)[0]["verified"]


def test_private_addresses_are_blocked():
    for url in ("http://127.0.0.1/x", "http://192.168.1.1/", "file:///c:/x", "http://localhost:8420/api/state"):
        with pytest.raises(ValueError):
            agents.fetch_text(url)


def test_duplicate_ideas_rejected():
    agents.add_idea("Eine Regentonne wird zum U-Boot")
    with pytest.raises(ValueError):
        agents.add_idea("Regentonne wird zum U-Boot")


def test_subtitles_cover_all_words_without_overlap():
    ev = subtitles.events([(0.0, 3.0, "Sieben Jahre stand sie im Garten.")])
    assert " ".join(w for _, _, words in ev for w in words) == "Sieben Jahre stand sie im Garten."
    assert all(a[1] <= b[0] + 1e-9 for a, b in zip(ev, ev[1:]))
    assert ev[-1][1] == pytest.approx(3.0)


def test_every_story_sound_exists_and_ducking_lowers_music():
    for s in STORY["scenes"]:
        for name, _ in s["sfx"]:
            assert name in audio.SFX
    voice = audio.np.zeros(audio.SR * 2)
    voice[audio.SR:] = 0.5
    g = audio.duck_gain(voice)
    assert g[1000] == pytest.approx(1.0) and g[-audio.SR // 2] == pytest.approx(0.35)


def test_settings_reject_unknown_and_wrong_type():
    with pytest.raises(ValueError):
        config.save({"api_key": "x"})
    with pytest.raises(ValueError):
        config.save({"fps": "30"})
    assert config.save({"fps": 60})["fps"] == 60


def test_slots_are_explored_before_the_best_is_used():
    slots = ["11:00", "15:00"]
    assert social.choose_slot(slots, {"11:00": [1, 2, 3]}, 0) == "15:00"
    assert social.choose_slot(slots, {"11:00": [10, 10, 10], "15:00": [99, 99, 99]}, 0) == "15:00"


def test_schedule_blocks_failed_qc_and_never_duplicates():
    rid = pipeline.reel_from_story(STORY)
    with pytest.raises(RuntimeError):
        pipeline.schedule(rid)
    db.update("reels", rid, qc=json.dumps({"passed": True}))
    pipeline.schedule(rid, ["youtube"])
    pipeline.schedule(rid, ["youtube"])
    assert len(db.q("SELECT * FROM publications")) == 1


def test_without_account_a_draft_is_exported_and_nothing_uploaded():
    rid = passed_reel()
    pipeline.schedule(rid, ["tiktok"], "2000-01-01T10:00:00+00:00")
    pipeline.publish_due()
    assert db.one("SELECT state FROM publications")["state"] == "manual"
    assert list((config.DATA / "drafts").rglob("caption.txt"))


def test_retry_on_503_but_not_on_unknown_outcome(monkeypatch):
    rid = passed_reel()
    monkeypatch.setattr(publish, "configured", lambda p: True)

    def down(*a):
        raise publish.ApiError(503, "down")

    monkeypatch.setitem(publish.ADAPTERS, "youtube", down)
    pipeline.schedule(rid, ["youtube"], "2000-01-01T10:00:00+00:00")
    pipeline.publish_due()
    pub = db.one("SELECT * FROM publications")
    assert pub["state"] == "planned" and pub["attempts"] == 1 and pub["planned_at"] > "2001"

    def timeout(*a):
        raise TimeoutError()

    monkeypatch.setitem(publish.ADAPTERS, "youtube", timeout)
    pipeline.publish_due(datetime(2100, 1, 1, tzinfo=timezone.utc))
    assert db.one("SELECT state FROM publications")["state"] == "unclear"


def test_credentials_are_encrypted_on_disk():
    publish.save_account("tiktok", {"refresh_token": "GEHEIM123", "client_key": "k"})
    assert b"GEHEIM123" not in (config.DATA / "credentials.bin").read_bytes()
    assert publish.configured("tiktok")


def test_tiktok_pkce_is_hex():
    assert len(publish.pkce("tiktok")[1]) == 64
    assert len(publish.pkce("youtube")[1]) == 43


def test_interrupted_job_is_resumed():
    job = pipeline.enqueue("produce", 1)
    db.update("jobs", job, state="running")
    pipeline.recover()
    assert db.one("SELECT state FROM jobs WHERE id=?", (job,))["state"] == "queued"


def test_metrics_stay_empty_when_unknown():
    rid = passed_reel()
    social.add_metrics(rid, "youtube", {"views": "5", "likes": ""})
    assert db.one("SELECT views, likes FROM metrics") == {"views": 5, "likes": None}


def test_dashboard_rejects_foreign_requests():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"

    def status(path, headers, data=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url + path, data=data, headers=headers)) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    assert status("/api/state", {}) == 200
    assert status("/api/state", {"Host": "evil.example"}) == 403
    assert status("/api/settings", {}, b"{}") == 403
    assert status("/api/settings", {"X-ReelFactory": "1"}, b'{"fps":60}') == 200
    assert status("/media/1/../../factory.db", {}) == 404
    srv.shutdown()


def test_validator_flags_wrong_format(tmp_path):
    import subprocess

    f = tmp_path / "bad.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=black:s=320x240:d=2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(f)], check=True)
    result = {c["name"]: c["ok"] for c in validate.validate(f, ["youtube"])}
    assert result["Tonspur"] is False

def test_cancel_job_and_planned_upload():
    rid = passed_reel()
    job = pipeline.enqueue("produce", rid)
    pipeline.cancel_job(job)
    assert db.one("SELECT state FROM jobs WHERE id=?", (job,))["state"] == "cancelled"
    assert not pipeline.work_once()
    pipeline.schedule(rid, ["tiktok"], "2099-01-01T10:00:00+00:00")
    pub = db.one("SELECT id FROM publications WHERE reel_id=?", (rid,))["id"]
    pipeline.cancel_publication(pub)
    assert not db.one("SELECT 1 FROM publications WHERE id=?", (pub,))
    with pytest.raises(RuntimeError):
        pipeline.cancel_publication(pub)
