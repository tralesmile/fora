"""Phone notifications through ntfy, the same app Clip Studio uses.

  python -m finder.tell daily              what the daily job did (says nothing on a day when nothing happened)
  python -m finder.tell problem "text"     something needs a look
"""
import datetime
import json
import os
import sys
import urllib.request

from .daily import ROOT, load


def daily(run, cfg, today=None):
    """(title, text, urgent) or None."""
    today = today or datetime.date.today()
    name = cfg["name"]
    if run.get("failed"):
        return f"{name}: lookup failed", "The site still works with yesterday's products and prices.\n" + "\n".join(run["log"][-3:]), True
    lines = [f"+ {p['name']}, €{p['price']:.2f}" for p in run["new"]] + [f"- {x} (sold out)" for x in run["gone"]]
    if lines:
        n, g = len(run["new"]), len(run["gone"])
        head = ", ".join(x for x in (f"{n} new" if n else "", f"{g} sold out" if g else "") if x)
        return f"{name}: {head}", "\n".join(lines[:14]) + f"\n{run['live']} products online.", False
    if today.weekday() == 0:                                   # Monday: a sign of life
        return f"{name}: all quiet", ("Still waiting for the AliExpress keys." if run.get("waiting_for_keys") else f"{run['live']} products online, prices up to date."), False
    return None


def send(title, text, url, urgent=False, opener=urllib.request.urlopen):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("NTFY_TOPIC isn't set, so no notification was sent.")
        return False
    body = {"topic": topic, "title": title, "message": text[:1500], "click": url, "priority": 4 if urgent else 3, "tags": ["warning" if urgent else "house"]}
    req = urllib.request.Request("https://ntfy.sh/", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with opener(req, timeout=20):
            print("notification sent")
            return True
    except OSError as e:
        print("notification failed:", type(e).__name__)              # never stops the site
        return False


if __name__ == "__main__":
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    actions = f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', '')}/actions"
    if sys.argv[1] == "problem":
        send(f"{cfg['name']}: needs a look", sys.argv[2], actions, True)
    else:
        m = daily(load("last_run.json", {"live": 0, "new": [], "gone": [], "log": []}), cfg)
        if m:
            send(m[0], m[1], actions if m[2] else cfg["url"], m[2])
        else:
            print("nothing to tell today")
