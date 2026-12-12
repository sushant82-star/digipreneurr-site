"""Build the @digipreneurr intro website.

Fetches the channel page, reads the channel title/description and up to six
latest video ids (with titles when available), then writes a single
self-contained `digipreneurr_site/index.html`.

Run: python build_digipreneurr_site.py
"""

import html
import json
import re
import sys
import urllib.request
from pathlib import Path

CHANNEL_HANDLE = "@digipreneurr"
CHANNEL_URL = f"https://www.youtube.com/{CHANNEL_HANDLE}"
SUBSCRIBE_URL = f"{CHANNEL_URL}?sub_confirmation=1"
OUT_DIR = Path(__file__).parent / "digipreneurr_site"
OUT_FILE = OUT_DIR / "index.html"

FALLBACK_TITLE = "digipreneurr"
FALLBACK_DESCRIPTION = (
    "No-fluff, slide-based breakdowns on building digital businesses, "
    "automating workflows, and mastering modern tools."
)
FALLBACK_IDS = [
    "4HsDphN4-9Q",
    "7C2s9TeWpQ4",
    "O1Zw6B6t-ik",
    "LFs_tySw31o",
    "c5S1B1cEXIs",
    "wduR-TA57sI",
]

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def fetch_channel_html(url=CHANNEL_URL):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", "replace")


def unescape_json(raw):
    try:
        return json.loads('"' + raw + '"')
    except Exception:
        return raw


def extract_meta(page):
    title = FALLBACK_TITLE
    description = FALLBACK_DESCRIPTION
    m = re.search(r'<meta property="og:title" content="([^"]*)"', page)
    if m and m.group(1).strip():
        title = html.unescape(m.group(1)).strip()
    m = re.search(r'<meta property="og:description" content="([^"]*)"', page)
    if m and m.group(1).strip():
        description = html.unescape(m.group(1)).strip()
    return title, description


def extract_subscribers(page):
    m = re.search(r'"subscriberCountText":(.{0,400}?)subscribers?"', page, re.S)
    if not m:
        return None
    count = re.search(r'"((?:[\d.,]+\s*[KMB]?)|(?:[\d.,]+))\s*subscribers?"', m.group(1))
    if not count:
        return None
    return count.group(1).strip() + " subscribers"


TITLE_PATTERNS = (
    r'"title":\{"content":"((?:[^"\\]|\\.)*)"',
    r'"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"',
    r'"title":\{"simpleText":"((?:[^"\\]|\\.)*)"',
)


def find_title(window):
    for pattern in TITLE_PATTERNS:
        m = re.search(pattern, window)
        if m:
            title = unescape_json(m.group(1)).strip()
            if title:
                return title
    return ""


def extract_videos(page):
    seen, videos = set(), []
    for chunk in page.split('"lockupViewModel"')[1:]:
        m = re.search(r'"videoId":"([A-Za-z0-9_-]{11})"', chunk)
        if not m:
            continue
        vid = m.group(1)
        if vid in seen:
            continue
        seen.add(vid)
        videos.append((vid, find_title(chunk) or "Watch on YouTube"))
        if len(videos) >= 6:
            break
    return videos


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__PAGE_TITLE__</title>
<meta name="description" content="__DESC_ATTR__">
<meta name="theme-color" content="#0b0d17">
<meta property="og:type" content="website">
<meta property="og:title" content="__PAGE_TITLE__">
<meta property="og:description" content="__DESC_ATTR__">
<meta property="og:url" content="__CHANNEL_URL__">
<meta property="og:image" content="__OG_IMAGE__">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="__PAGE_TITLE__">
<meta name="twitter:description" content="__DESC_ATTR__">
<style>
  :root {
    --bg: #0b0d17;
    --bg-soft: #121527;
    --surface: #171b30;
    --line: #262c47;
    --text: #f2f4ff;
    --muted: #a3acc9;
    --accent: #ff3b3b;
    --accent-2: #7c5cff;
    --radius: 16px;
    --space-1: 8px;
    --space-2: 16px;
    --space-3: 24px;
    --space-4: 40px;
    --space-5: 72px;
    --space-6: 112px;
    --max: 1080px;
    --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--font);
    font-size: 17px;
    line-height: 1.65;
    -webkit-font-smoothing: antialiased;
  }
  h1, h2, h3 { line-height: 1.15; letter-spacing: -0.02em; margin: 0; }
  h1 { font-size: clamp(34px, 6vw, 62px); font-weight: 800; }
  h2 { font-size: clamp(24px, 3.4vw, 34px); font-weight: 750; }
  h3 { font-size: 18px; font-weight: 650; }
  p { margin: 0; }
  a { color: inherit; }
  .wrap { width: 100%; max-width: var(--max); margin: 0 auto; padding: 0 var(--space-3); }
  .muted { color: var(--muted); }

  .topbar {
    position: sticky; top: 0; z-index: 10;
    background: rgba(11, 13, 23, 0.86);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--line);
  }
  .topbar-inner {
    display: flex; align-items: center; justify-content: space-between;
    gap: var(--space-2); padding: 12px 0;
  }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 700; letter-spacing: -0.01em; text-decoration: none; }
  .brand-mark {
    width: 30px; height: 30px; border-radius: 9px;
    display: grid; place-items: center;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    font-size: 13px; font-weight: 800;
  }
  .topbar .btn { padding: 9px 16px; font-size: 14px; }

  .btn {
    display: inline-flex; align-items: center; gap: 9px;
    padding: 14px 26px; border-radius: 999px;
    font-weight: 700; font-size: 16px; text-decoration: none;
    border: 1px solid transparent; transition: transform .15s ease, box-shadow .15s ease, background .15s ease;
  }
  .btn:hover { transform: translateY(-1px); }
  .btn-primary { background: var(--accent); color: #fff; box-shadow: 0 8px 26px rgba(255, 59, 59, 0.28); }
  .btn-primary:hover { background: #ff5252; }
  .btn-ghost { border-color: var(--line); color: var(--text); background: var(--bg-soft); }
  .btn-ghost:hover { border-color: #3b4468; }

  .hero {
    position: relative; overflow: hidden;
    padding: var(--space-6) 0 var(--space-5);
    background:
      radial-gradient(900px 420px at 12% -10%, rgba(124, 92, 255, 0.22), transparent 65%),
      radial-gradient(760px 380px at 92% 0%, rgba(255, 59, 59, 0.18), transparent 62%);
  }
  .hero-grid {
    display: grid; grid-template-columns: 1.15fr 1fr; gap: var(--space-5);
    align-items: center;
  }
  .eyebrow {
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 13px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
    color: #d7d2ff; background: rgba(124, 92, 255, 0.16);
    border: 1px solid rgba(124, 92, 255, 0.35);
    padding: 7px 14px; border-radius: 999px; margin-bottom: var(--space-3);
  }
  .eyebrow .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); }
  .hero p.lead { font-size: clamp(17px, 2vw, 20px); color: #c8cfe8; margin-top: var(--space-3); max-width: 34em; }
  .hero-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: var(--space-4); }
  .hero-note { margin-top: var(--space-3); font-size: 14px; color: var(--muted); }

  .hero-media { position: relative; }
  .hero-media .frame {
    position: relative; aspect-ratio: 16 / 9; border-radius: var(--radius); overflow: hidden;
    border: 1px solid var(--line); background: var(--surface);
    box-shadow: 0 30px 70px rgba(0, 0, 0, 0.5);
  }
  .hero-media img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .hero-media .frame::after {
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(180deg, transparent 45%, rgba(11, 13, 23, 0.7));
  }
  .play {
    position: absolute; z-index: 2; inset: auto auto 18px 18px;
    display: inline-flex; align-items: center; gap: 10px;
    font-size: 14px; font-weight: 700; text-decoration: none;
    background: rgba(11, 13, 23, 0.72); border: 1px solid var(--line);
    padding: 10px 16px; border-radius: 999px;
  }
  .play span.icon {
    width: 22px; height: 22px; border-radius: 50%; background: var(--accent);
    display: grid; place-items: center; font-size: 10px; color: #fff;
  }

  section { padding: var(--space-5) 0; }
  section.alt { background: var(--bg-soft); border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
  .section-head { max-width: 42em; margin-bottom: var(--space-4); }
  .section-head p { margin-top: var(--space-2); color: var(--muted); }

  .about-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: var(--space-5); align-items: start; }
  .about-copy p + p { margin-top: var(--space-3); }
  .about-copy .topics + p, .about-copy .topics + .topics { margin-top: var(--space-3); }
  .topics { display: flex; flex-wrap: wrap; gap: 10px; margin-top: var(--space-4); }
  .chip {
    font-size: 14px; font-weight: 600; padding: 8px 14px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--line); color: #cfd6ef;
  }
  .facts { display: grid; gap: 12px; }
  .fact {
    background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
    padding: var(--space-3);
  }
  .fact .label { font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); font-weight: 700; }
  .fact .value { font-size: 20px; font-weight: 700; margin-top: 4px; }
  .fact .value a { text-decoration: none; }
  .fact .value a:hover { color: #cfc7ff; }

  .videos { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--space-3); }
  .video-card {
    display: flex; flex-direction: column; text-decoration: none;
    background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
    overflow: hidden; transition: transform .16s ease, border-color .16s ease, box-shadow .16s ease;
  }
  .video-card:hover { transform: translateY(-3px); border-color: #3a4268; box-shadow: 0 16px 36px rgba(0, 0, 0, 0.38); }
  .thumb { position: relative; aspect-ratio: 16 / 9; background: #0e1120; }
  .thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .thumb::after {
    content: "\\25B6"; position: absolute; right: 12px; bottom: 12px;
    width: 34px; height: 34px; border-radius: 50%; background: rgba(255, 59, 59, 0.94);
    color: #fff; font-size: 12px; display: grid; place-items: center;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.4);
  }
  .video-card .meta { padding: var(--space-2) 18px 20px; }
  .video-card .meta h3 { font-size: 16px; line-height: 1.4; }
  .video-card .meta .kicker { margin-top: 8px; font-size: 13px; color: var(--muted); }

  .cta-band {
    padding: var(--space-5) 0;
    background:
      radial-gradient(700px 300px at 20% 0%, rgba(124, 92, 255, 0.2), transparent 65%),
      radial-gradient(600px 300px at 85% 100%, rgba(255, 59, 59, 0.16), transparent 60%);
    border-top: 1px solid var(--line);
  }
  .cta-inner {
    display: flex; align-items: center; justify-content: space-between; gap: var(--space-4);
    flex-wrap: wrap;
  }
  .cta-inner h2 { max-width: 22em; }
  .cta-inner p { color: var(--muted); margin-top: var(--space-2); max-width: 36em; }

  footer { padding: var(--space-4) 0 var(--space-5); border-top: 1px solid var(--line); }
  .foot-inner { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2); flex-wrap: wrap; font-size: 14px; color: var(--muted); }
  .foot-inner a { color: #cfd6ef; text-decoration: none; }
  .foot-inner a:hover { text-decoration: underline; }

  @media (max-width: 900px) {
    .hero-grid, .about-grid { grid-template-columns: 1fr; gap: var(--space-4); }
    .videos { grid-template-columns: repeat(2, 1fr); }
    .hero { padding: var(--space-5) 0; }
  }
  @media (max-width: 620px) {
    .videos { grid-template-columns: 1fr; }
    .topbar .btn { display: none; }
    .cta-inner .btn { width: 100%; justify-content: center; }
  }
</style>
</head>
<body>

<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="__CHANNEL_URL__">
      <span class="brand-mark">D</span>
      <span>__CHANNEL_TITLE__</span>
    </a>
    <a class="btn btn-primary" href="__SUBSCRIBE_URL__">Subscribe</a>
  </div>
</header>

<main>
  <section class="hero">
    <div class="wrap hero-grid">
      <div>
        <span class="eyebrow"><span class="dot"></span> YouTube channel</span>
        <h1>__HEADLINE__</h1>
        <p class="lead">__LEAD__</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="__SUBSCRIBE_URL__">Subscribe on YouTube</a>
          <a class="btn btn-ghost" href="__CHANNEL_URL__">See all videos</a>
        </div>
        <p class="hero-note">__HERO_NOTE__</p>
      </div>
      <div class="hero-media">
        <div class="frame">
          <img src="__OG_IMAGE__" alt="Latest video from __CHANNEL_TITLE__" loading="eager">
          <a class="play" href="__CHANNEL_URL__">
            <span class="icon">&#9654;</span> Watch the channel
          </a>
        </div>
      </div>
    </div>
  </section>

  <section class="alt" id="about">
    <div class="wrap">
      <div class="section-head">
        <h2>What this channel is about</h2>
        <p>Practical videos on self-improvement, learning, focus, and a growth mindset.</p>
      </div>
      <div class="about-grid">
        <div class="about-copy">
          __ABOUT_PARAGRAPH__
          <p>Every video takes one idea and turns it into clear steps you can use the same day. No hype, no long intros, no guesswork.</p>
          <div class="topics">
            <span class="chip">Self-improvement</span>
            <span class="chip">Learning strategies</span>
            <span class="chip">Mindfulness</span>
            <span class="chip">Growth mindset</span>
          </div>
        </div>
        <div class="facts">
          <div class="fact">
            <div class="label">Channel</div>
            <div class="value"><a href="__CHANNEL_URL__">youtube.com/@digipreneurr</a></div>
          </div>
          __SUBSCRIBER_FACT__
          <div class="fact">
            <div class="label">New videos</div>
            <div class="value">Short videos, one idea at a time</div>
          </div>
          <div class="fact">
            <div class="label">Start here</div>
            <div class="value"><a href="#videos">Watch a recent video &rarr;</a></div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section id="videos">
    <div class="wrap">
      <div class="section-head">
        <h2>Recent videos</h2>
        <p>Pick one and watch on YouTube. New uploads appear on the channel first.</p>
      </div>
      <div class="videos">
__VIDEO_CARDS__
      </div>
    </div>
  </section>

  <section class="cta-band">
    <div class="wrap cta-inner">
      <div>
        <h2>Get the next video as soon as it drops.</h2>
        <p>A subscription costs nothing and puts every new video in your feed. Share the channel with one person who wants to grow.</p>
      </div>
      <a class="btn btn-primary" href="__SUBSCRIBE_URL__">Subscribe now</a>
    </div>
  </section>
</main>

<footer>
  <div class="wrap foot-inner">
    <span>&copy; <span id="year">2026</span> __CHANNEL_TITLE__</span>
    <span><a href="__CHANNEL_URL__">YouTube channel</a> &middot; <a href="#about">About</a> &middot; <a href="#videos">Videos</a></span>
  </div>
</footer>

<script>document.getElementById('year').textContent = new Date().getFullYear();</script>
</body>
</html>
"""


def description_blocks(text):
    """Split the channel description into paragraphs, dropping contact lines."""
    email = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
    blocks, current = [], []
    for line in (raw.strip() for raw in text.splitlines()):
        if not line:
            if current:
                blocks.append(" ".join(current))
                current = []
            continue
        if email.search(line) or "collaboration" in line.lower():
            continue
        current.append(line)
    if current:
        blocks.append(" ".join(current))
    return blocks or [FALLBACK_DESCRIPTION]


EMOJI_SPLIT = re.compile(
    r"(?=[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF])"
)


def render_block(block):
    """Render one description block. Emoji-led bullet lines become chips."""
    items = [part.strip() for part in EMOJI_SPLIT.split(block) if part.strip()]
    if len(items) >= 3:
        chips = "\n            ".join(
            '<span class="chip">%s</span>' % html.escape(item) for item in items
        )
        return '          <div class="topics">\n            %s\n          </div>' % chips
    return "          <p>%s</p>" % html.escape(block)


def build_page(title, description, subscribers, videos, og_image):
    cards = []
    for vid, vtitle in videos:
        cards.append(
            "        <a class=\"video-card\" href=\"https://www.youtube.com/watch?v=%s\" "
            "target=\"_blank\" rel=\"noopener\">\n"
            "          <div class=\"thumb\"><img src=\"https://i.ytimg.com/vi/%s/hqdefault.jpg\" "
            "alt=\"%s\" loading=\"eager\" decoding=\"async\"></div>\n"
            "          <div class=\"meta\">\n"
            "            <h3>%s</h3>\n"
            "            <div class=\"kicker\">Watch on YouTube &rarr;</div>\n"
            "          </div>\n"
            "        </a>"
            % (vid, vid, html.escape(vtitle, quote=True), html.escape(vtitle))
        )
    subscriber_fact = ""
    if subscribers:
        subscriber_fact = (
            "          <div class=\"fact\">\n"
            "            <div class=\"label\">Community</div>\n"
            "            <div class=\"value\">%s</div>\n"
            "          </div>" % html.escape(subscribers)
        )

    headline = "Learn. Focus. Grow. Transform."
    lead = (
        "Practical videos on self-improvement, learning strategies, mindfulness, "
        "and a growth mindset."
    )
    hero_note = "New videos on the channel. Watch free, no signup."
    blocks = description_blocks(description)
    about_html = "\n".join(render_block(b) for b in blocks)
    short_desc = lead + " Learn. Focus. Grow. Transform."
    if len(short_desc) > 155:
        short_desc = short_desc[:152].rsplit(" ", 1)[0] + "..."

    page = TEMPLATE
    replacements = {
        "__PAGE_TITLE__": html.escape("%s — YouTube channel" % title),
        "__CHANNEL_TITLE__": html.escape(title),
        "__DESC_ATTR__": html.escape(short_desc, quote=True),
        "__LEAD__": html.escape(lead),
        "__HEADLINE__": html.escape(headline),
        "__HERO_NOTE__": html.escape(hero_note),
        "__ABOUT_PARAGRAPH__": about_html,
        "__CHANNEL_URL__": CHANNEL_URL,
        "__SUBSCRIBE_URL__": SUBSCRIBE_URL,
        "__OG_IMAGE__": og_image,
        "__SUBSCRIBER_FACT__": subscriber_fact,
        "__VIDEO_CARDS__": "\n".join(cards),
    }
    for key, value in replacements.items():
        page = page.replace(key, value)
    return page


def main():
    source, videos, title, description, subscribers = "fallback", [], FALLBACK_TITLE, FALLBACK_DESCRIPTION, None
    try:
        page = fetch_channel_html()
        fetched_title, fetched_desc = extract_meta(page)
        fetched_videos = extract_videos(page)
        if fetched_videos:
            title, description, videos = fetched_title, fetched_desc, fetched_videos
            subscribers = extract_subscribers(page)
            source = "live channel page"
    except Exception as exc:  # network/parse failure -> fallback
        print("fetch failed: %s" % exc)

    if not videos:
        videos = [(vid, "Watch on YouTube") for vid in FALLBACK_IDS]
        source = "fallback list"

    og_image = "https://i.ytimg.com/vi/%s/hqdefault.jpg" % videos[0][0]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page = build_page(title, description, subscribers, videos, og_image)
    OUT_FILE.write_text(page, encoding="utf-8")

    print("source      : %s" % source)
    print("title       : %s" % title)
    print("description : %s" % description)
    print("subscribers : %s" % (subscribers or "not shown"))
    print("videos      : %d" % len(videos))
    for vid, vtitle in videos:
        print("  %s  %s" % (vid, vtitle))
    print("output      : %s (%d bytes)" % (OUT_FILE, len(page.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
