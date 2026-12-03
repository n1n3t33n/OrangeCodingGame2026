"""Benchmark a bot online against the top players on fixed maps (CodinGame test games).

Usage: py -3 tools/online.py v2/bot.py --top 3 --seeds 11 22 33
The language is taken from the file extension (.py -> Python3, .cpp -> C++).
Reads the API token from ~/.config/codingame/token (never printed).
Respects 429 Retry-After. Each game counts against the test-game limits.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://www.codingame.com/api/v1"
CHALLENGE = "odc-2026-qualifications-moj684"
TOKEN = (Path.home() / ".config" / "codingame" / "token").read_text().strip()


def call(method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    while True:
        req = urllib.request.Request(API + path, data=data, method=method, headers={
            "Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            payload = json.loads(err.read().decode("utf-8") or "{}")
            if err.code == 429:
                wait = int(err.headers.get("Retry-After") or payload.get("retry_after_seconds") or 30)
                print(f"  rate limited, waiting {wait}s")
                time.sleep(wait + 1)
                continue
            if err.code == 409 and payload.get("test_game_id"):
                time.sleep(10)
                continue
            raise RuntimeError(f"{err.code} {payload.get('detail')} | hint: {payload.get('hint')}") from None


LANGUAGES = {".py": "Python3", ".cpp": "C++"}


def language_of(path: str) -> str:
    return LANGUAGES[Path(path).suffix]


def run_game(code: str, opponent: int, seed: int, language: str = "Python3") -> tuple[int, int]:
    res = call("POST", f"/challenges/{CHALLENGE}/test-games?wait=30", {
        "language": language, "code": code, "opponents": [opponent], "game_options": f"seed={seed}"})
    while res.get("status") not in ("done", "failed"):
        res = call("GET", f"/test-games/{res['test_game_id']}?wait=30&format=json")
    if res.get("status") == "failed":
        raise RuntimeError(res.get("hint"))
    m = re.search(r"scores: 0=(-?\d+) 1=(-?\d+)", res.get("log", ""))
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bot")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--seeds", type=int, nargs="+", default=[11, 22, 33])
    ap.add_argument("--ranks", type=int, nargs="+", help="opponent ranks to play (instead of --top)")
    args = ap.parse_args()
    code = Path(args.bot).read_text(encoding="utf-8")
    opponents = call("GET", f"/challenges/{CHALLENGE}/opponents")["opponents"]
    if args.ranks:
        # A spread of ranks measures what the arena ranking measures: results against everyone.
        opponents = [o for o in opponents if o["rank"] in set(args.ranks)]
    else:
        opponents = opponents[:args.top]
    wins = total = 0
    diff_sum = 0
    for opp in opponents:
        for seed in args.seeds:
            try:
                me, them = run_game(code, opp["agent_id"], seed, language_of(args.bot))
            except RuntimeError as err:
                if "not an opponent" not in str(err):
                    raise
                # The player resubmitted: its agent id changed. Same rank, fresh id.
                fresh = call("GET", f"/challenges/{CHALLENGE}/opponents")["opponents"]
                opp = next((o for o in fresh if o["nickname"] == opp["nickname"]), fresh[opp["rank"] - 1])
                me, them = run_game(code, opp["agent_id"], seed, language_of(args.bot))
            total += 1
            wins += me > them
            diff_sum += me - them
            print(f"  vs #{opp['rank']} {opp['nickname']:<16} seed {seed}: {me}-{them}")
    print(f"{args.bot}: {wins}/{total} wins, average planet diff {diff_sum / total:+.1f}")


if __name__ == "__main__":
    main()
