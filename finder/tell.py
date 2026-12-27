"""Phone notifications through ntfy, the same app Clip Studio uses.

  python -m finder.tell daily              today's find, and what needs attention
  python -m finder.tell problem "text"     something needs a look
"""
import datetime
import json
import os
import sys
import urllib.request

from build import ROOT, make_site, tag


def daily(site, finds, today):
    """(title, text, address)"""
    new = [f["name"] for f in site.finds if f["added"] == today.isoformat()]
    waiting = sum(f["added"] > today.isoformat() for f in finds)
    lines = [site.star["line"], f"{len(site.finds)} finds online" + (f", {len(new)} new today." if new else ".")]
    lines.append(f"{waiting} more waiting for their day." if waiting else "Nothing new is waiting. Ask for more finds.")
    if not tag(site.cfg):
        lines.append("No Amazon ID yet, so links don't earn anything.")
    return f"Find of the day: {site.star['name']}", "\n".join(lines), f"{site.base}/f/{site.star['slug']}/"


def send(title, text, url, urgent=False, opener=urllib.request.urlopen):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("NTFY_TOPIC isn't set, so no notification was sent.")
        return False
    body = {"topic": topic, "title": title, "message": text[:1500], "click": url, "priority": 4 if urgent else 3, "tags": ["warning" if urgent else "gift"]}
    req = urllib.request.Request("https://ntfy.sh/", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with opener(req, timeout=20):
            print("notification sent")
            return True
    except OSError as e:
        print("notification failed:", type(e).__name__)              # never stops the site
        return False


if __name__ == "__main__":
    day = datetime.datetime.now(datetime.timezone.utc).date()
    if sys.argv[1] == "problem":
        send("Ludo Finds: needs a look", sys.argv[2], f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', '')}/actions", True)
    else:
        send(*daily(make_site(day), json.loads((ROOT / "data" / "finds.json").read_text(encoding="utf-8")), day))
