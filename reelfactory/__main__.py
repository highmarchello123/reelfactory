"""python -m reelfactory serve | make <story.json> | ideas | connect <plattform> | instagram"""
import argparse
import getpass

from . import config, pipeline, publish


def main():
    ap = argparse.ArgumentParser(prog="reelfactory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve").add_argument("--port", type=int, default=8420)
    sub.add_parser("make").add_argument("story")
    sub.add_parser("ideas")
    sub.add_parser("connect").add_argument("platform", choices=["youtube", "tiktok"])
    sub.add_parser("instagram")
    a = ap.parse_args()
    if a.cmd == "serve":
        from . import server

        server.serve(a.port)
    elif a.cmd == "make":
        rid = pipeline.import_story(a.story)
        report = pipeline.produce_and_check(rid, lambda p, m: print(f"{p:5.0%} {m}", flush=True))
        print(f"Score {report['score']}, bestanden: {report['passed']}, kritisch: {report['critical']}")
    elif a.cmd == "ideas":
        from . import agents, db, social

        for i in agents.find_ideas(config.load(), insights=social.insights()):
            row = db.one("SELECT * FROM ideas WHERE id=?", (i,))
            print(row["priority"], row["title"])
    elif a.cmd == "connect":
        publish.connect(a.platform, input("Client-ID / Client-Key: ").strip(), getpass.getpass("Client-Secret: ").strip())
        print("Verbunden (verschlüsselt gespeichert).")
    else:
        publish.save_account("instagram", {"user_id": input("Instagram-User-ID: ").strip(),
                                           "access_token": getpass.getpass("Access-Token: ").strip()})
        print("Gespeichert (verschlüsselt).")


if __name__ == "__main__":
    main()
