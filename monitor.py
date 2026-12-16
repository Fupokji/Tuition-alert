"""
Checks the public TutorSociety channel page and sends a Telegram alert for
new posts that are P1-P5 Math in Upper Thomson. Runs on GitHub Actions.
No Telegram login needed: it reads the public web preview t.me/s/TutorSociety.
"""
import html
import os
import re
import urllib.parse
import urllib.request

CHANNEL = "TutorSociety"
STATE_FILE = "last_id.txt"
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

LEVEL = re.compile(r"\b(p\s?[1-5]|pri(mary)?\s?[1-5])\b", re.I)
MATH = re.compile(r"\bmath(s|ematics)?\b", re.I)
AREA = re.compile(r"\bupp(er)?\.?\s*thom(p)?son\b", re.I)


def is_match(text):
    return bool(LEVEL.search(text) and MATH.search(text) and AREA.search(text))


def fetch_posts():
    req = urllib.request.Request(
        f"https://t.me/s/{CHANNEL}",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    posts = []
    for chunk in page.split(f'data-post="{CHANNEL}/')[1:]:
        m = re.match(r"(\d+)", chunk)
        t = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', chunk, re.S)
        if not m or not t:
            continue
        raw = re.sub(r"<br\s*/?>", "\n", t.group(1))
        text = html.unescape(re.sub(r"<[^>]+>", "", raw)).strip()
        posts.append((int(m.group(1)), text))
    return posts


def send_alert(text):
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode()
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data=data, timeout=30
    )


def main():
    last_id = int(open(STATE_FILE).read().strip()) if os.path.exists(STATE_FILE) else 0
    posts = fetch_posts()
    if not posts:
        print("No posts found on page")
        return

    newest = max(pid for pid, _ in posts)
    if last_id == 0:
        print(f"First run: starting from post {newest}, no alerts sent")
    else:
        for pid, text in sorted(posts):
            if pid > last_id and is_match(text):
                send_alert(f"🔔 Match found!\n\n{text[:3500]}\n\nhttps://t.me/{CHANNEL}/{pid}")
                print("Alert sent for", pid)

    with open(STATE_FILE, "w") as f:
        f.write(str(max(newest, last_id)))


if __name__ == "__main__":
    main()
