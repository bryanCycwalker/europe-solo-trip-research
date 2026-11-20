"""Make a calendar file (.ics) with staged "day-before" reminders for ticket sale dates.

Usage:
    python reminders_ics.py reminders.json out.ics

reminders.json:
{
  "tz": "Asia/Taipei",
  "remind_at": "09:00",            # reminder time on the day BEFORE the sale date (local tz)
  "items": [
    {"date": "2027-03-14", "title": "挪威縮影 開賣", "url": "https://...",
     "note": "2027-03-14 是用『出發前 120 天開賣』推算（官網規則，查證 2026-11-18）", "estimated": true},
    {"date": "2027-01-10", "title": "DFDS 夜船 2027 夏季班表公布？", "url": "https://...", "estimated": true}
  ]
}

Each item becomes an all-day event on the sale date with an alarm the day before at remind_at.
Items with "estimated": true get "（推算）" in the title so the user knows to re-check the date.
Import the file into Google Calendar / Apple Calendar / Outlook. No account or network access needed.
"""
import json, sys, uuid
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from datetime import date, datetime, timedelta, timezone


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    out, b = [], line.encode("utf-8")
    while len(b) > 73:
        cut = 73
        while (b[cut] & 0xC0) == 0x80:  # don't split a UTF-8 character
            cut -= 1
        out.append(b[:cut].decode("utf-8"))
        b = b[cut:]
    out.append(b.decode("utf-8"))
    return "\r\n ".join(out)


def main(src, dst):
    cfg = json.load(open(src, encoding="utf-8"))
    hh, mm = map(int, cfg.get("remind_at", "09:00").split(":"))
    before = timedelta(hours=24 - hh, minutes=-mm)  # all-day event starts 00:00; alarm at hh:mm the day before
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//europe-solo-trip-research//reminders//ZH",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-TIMEZONE:{cfg.get('tz', 'Asia/Taipei')}"]
    for it in sorted(cfg["items"], key=lambda x: x["date"]):
        d = date.fromisoformat(it["date"])
        title = it["title"] + ("（推算）" if it.get("estimated") else "")
        desc = "\n".join(x for x in [it.get("note", ""), it.get("url", ""),
                                     "明天開賣／公布，請先登入帳號、準備好付款方式。"] if x)
        secs = int(before.total_seconds())
        lines += ["BEGIN:VEVENT", f"UID:{uuid.uuid4()}@europe-solo-trip-research", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                  f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(desc)}"]
        if it.get("url"):
            lines.append(f"URL:{it['url']}")
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc('明天：' + title)}",
                  f"TRIGGER:-PT{secs // 3600}H{(secs % 3600) // 60}M", "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    with open(dst, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(fold(l) for l in lines) + "\r\n")
    print(dst, len(cfg["items"]), "reminders")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
