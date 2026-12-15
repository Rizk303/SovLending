#!/usr/bin/env python3
"""
Publish one SEO page on sovereignlending.co.uk (static site on GitHub Pages).

Usage:
  python3 _seo/publish.py /tmp/spec.py     # build a new page from a spec file, then rebuild hubs + sitemap
  python3 _seo/publish.py --rebuild        # only rebuild every page's shell, the hubs, sitemap.xml and robots.txt

A spec file is a Python file that defines SPEC, a dict with:
  section       "guides" (how-to / problem / explainer pages) or "industries" (sector pages)
  slug          url slug, lowercase-with-hyphens, e.g. "business-loan-to-pay-hmrc-bill"
  title         <title> text, max 60 chars, no brand needed (" | Sovereign Lending" is added)
  h1            the on-page headline
  description   meta description, 120-160 chars
  keyword       the main search this page targets (logged; must not repeat a published keyword)
  lede          one or two sentences under the headline (plain text)
  answer_html   short direct answer to the search, shown in a highlighted box near the top (HTML, 40-90 words)
  body_html     the main content: <h2>, <h3>, <p>, <ul>, <ol>, <table>, <div class="note">. Internal links use
                root paths, e.g. <a href="/#check">eligibility check</a> or <a href="/guides/some-slug/">...</a>.
                Do NOT include the FAQ, sources, call-to-action or related links: the template adds those.
  faqs          list of (question, answer_text) tuples, 3-6 items, plain text answers
  sources       list of (title, url) tuples, every external fact you relied on
  summary       one sentence for the hub page card
  related       optional list of internal paths to feature in "Read next" (e.g. ["/guides/x/"])
"""
import csv, datetime, html, json, os, re, sys, runpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.sovereignlending.co.uk"
CSV_PATH = os.path.join(ROOT, "_seo", "published.csv")
SECTIONS = {
    "guides": ("Guides", "Plain-English guides for UK limited company directors on business loans, cash flow and funding when the bank says no."),
    "industries": ("Industries", "How directors in different UK industries use unsecured business loans, and what lenders look at in each sector."),
}
FIELDS = ["date", "section", "slug", "title", "h1", "keyword", "description", "summary"]
BANNED = [
    r"\bguarantee(d)? (approval|acceptance|funding)\b", r"\bguaranteed\b", r"\bno credit checks?\b",
    r"\bwe lend\b", r"\bour (loans|rates)\b", r"\bFCA[- ](regulated|authorised|authorized)\b",
    r"\b100% approval\b", r"\binstant approval\b", r"\b4x\b", r"\bsole traders? (can|are welcome)\b",
]

esc = lambda s: html.escape(s, quote=True)

CALLBACK_SECTION = """<section class="cbbox" id="callback" aria-labelledby="cb-title">
  <div class="cb-copy"><h2 id="cb-title">Request a free callback</h2><p>Tell us roughly what you need and a case manager will call you back to talk through your options. Prefer to check first? Try the <a href="/#check" style="color:#A7EC4F;font-weight:600">60-second eligibility check</a>.</p><ul class="cb-points"><li>Free, no-obligation assessment</li><li>Won't affect your credit score</li><li>Callback within 24 hours on working days</li></ul></div>
  <div class="cbform"></div>
  <noscript><p><a href="/#contact" style="color:#A7EC4F">Request a callback on our homepage</a> or call 07354 007264.</p></noscript>
</section>"""


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def shared_bits():
    idx = read(os.path.join(ROOT, "index.html"))
    sprite = re.search(r'<svg width="0" height="0".*?</svg>', idx, re.S).group(0)
    fav = re.search(r'<link rel="icon"[^>]*>', idx)
    return sprite, (fav.group(0) if fav else "")


def load_rows():
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_rows(rows):
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def head(title, desc, canonical, extra_ld, fav, robots="index,follow"):
    lds = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in extra_ld)
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Sovereign Lending">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#013024">
{fav}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Public+Sans:wght@400;500;600;700&family=Montserrat:wght@700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/callback.css">
{lds}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
"""


def chrome_top(sprite, cta_href="#callback"):
    return f"""{sprite}
<div class="topbar"><div class="wrap"><span class="hours">Open Monday to Saturday, 9am to 5pm</span><div class="links"><a href="tel:+447354007264">07354 007264</a><a href="#" data-wa>WhatsApp us</a></div></div></div>
<header class="nav">
  <div class="wrap">
    <a class="brand" href="/" aria-label="Sovereign Lending home"><svg class="coin" aria-hidden="true"><use href="#logo-mark"/></svg><span class="wordmark">Sovereign Lending</span></a>
    <button class="burger" aria-expanded="false" aria-controls="menu" aria-label="Open menu"><svg viewBox="0 0 24 24" aria-hidden="true"><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" d="M4 7h16M4 12h16M4 17h16"/></svg></button>
    <ul class="menu" id="menu">
      <li><a href="/#services">Loans</a></li>
      <li><a href="/#calculator">Calculator</a></li>
      <li><a href="/guides/">Guides</a></li>
      <li><a href="/#faq">FAQs</a></li>
      <li><a class="btn btn-gold" href="{cta_href}">Request a callback</a></li>
    </ul>
  </div>
</header>
"""


def chrome_bottom(rows):
    latest = sorted(rows, key=lambda r: r["date"], reverse=True)[:5]
    items = "".join(f'<li><a href="/{r["section"]}/{r["slug"]}/">{esc(r["h1"])}</a></li>' for r in latest)
    ind = '<li><a href="/industries/">Funding by industry</a></li>' if any(r["section"] == "industries" for r in rows) else ""
    return f"""<footer>
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <a class="brand" href="/" style="color:#fff;margin-bottom:16px"><svg class="coin" aria-hidden="true"><use href="#logo-mark"/></svg><span class="wordmark">Sovereign Lending</span></a>
        <p style="max-width:38ch">Helping UK limited companies find the funding they need since 2020.</p>
      </div>
      <div>
        <h3>Guides</h3>
        <ul>{items}<li><a href="/guides/">All guides</a></li>{ind}</ul>
      </div>
      <div>
        <h3>Contact</h3>
        <ul><li><a href="tel:+447354007264">07354 007264</a></li><li><a href="#" data-wa>WhatsApp</a></li><li><a href="/#contact">Request a callback</a></li><li><a href="/#check">Check if you qualify</a></li><li>Monday to Saturday, 9am to 5pm</li><li><a href="/privacy/">Privacy notice</a></li></ul>
      </div>
    </div>
    <div class="legal">
      <p>Sovereign Lending Ltd is a credit broker, not a lender. We introduce limited companies and other incorporated businesses to third-party lenders. We do not arrange finance for sole traders, partnerships or consumers.</p>
      <p>Commercial lending to limited companies is not regulated by the Financial Conduct Authority. Finance is subject to status and the lender's criteria. Directors may be asked to provide a personal guarantee.</p>
      <p>This guide is general information, not financial, tax or legal advice.</p>
      <p>© <span id="yr"></span> Sovereign Lending Ltd. All rights reserved.</p>
    </div>
  </div>
</footer>
<nav class="actionbar" aria-label="Quick contact">
  <a href="tel:+447354007264"><svg aria-hidden="true"><use href="#i-phone"/></svg>Call</a>
  <a href="#" data-wa><svg aria-hidden="true"><use href="#i-wa"/></svg>WhatsApp</a>
  <a href="/#contact"><svg aria-hidden="true"><use href="#i-calc"/></svg>Callback</a>
</nav>
<script src="/assets/callback.js" defer></script>
<script>
document.querySelectorAll("[data-wa]").forEach(a=>{{a.href="https://wa.me/447354007264?text="+encodeURIComponent("Hi Sovereign Lending, I'd like to talk about funding for my business.");a.target="_blank";a.rel="noopener";}});
document.getElementById("yr").textContent=new Date().getFullYear();
const b=document.querySelector(".burger"),m=document.getElementById("menu");
b.addEventListener("click",()=>{{const o=m.classList.toggle("open");b.setAttribute("aria-expanded",o);b.setAttribute("aria-label",o?"Close menu":"Open menu");}});
</script>
</body>
</html>
"""


def render_page(spec, rows, sprite, fav):
    sec = spec["section"]
    sec_name = SECTIONS[sec][0]
    url = f"{SITE}/{sec}/{spec['slug']}/"
    date = spec["date"]
    nice_date = datetime.date.fromisoformat(date).strftime("%-d %B %Y")
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": spec["h1"], "description": spec["description"],
         "datePublished": date, "dateModified": date, "mainEntityOfPage": url, "inLanguage": "en-GB",
         "author": {"@type": "Organization", "name": "Sovereign Lending"},
         "publisher": {"@type": "Organization", "name": "Sovereign Lending", "url": SITE + "/"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": sec_name, "item": f"{SITE}/{sec}/"},
            {"@type": "ListItem", "position": 3, "name": spec["h1"], "item": url}]},
    ]
    if spec.get("faqs"):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in spec["faqs"]]})

    faq_html = ""
    if spec.get("faqs"):
        faq_html = '<section class="faq"><h2>Common questions</h2>' + "".join(
            f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in spec["faqs"]) + "</section>"
    src_html = '<section class="sources"><h2>Sources</h2><ol>' + "".join(
        f'<li><a href="{esc(u)}" rel="noopener" target="_blank">{esc(t)}</a></li>' for t, u in spec["sources"]) + "</ol></section>"

    others = [r for r in rows if not (r["section"] == sec and r["slug"] == spec["slug"])]
    wanted = [p.strip("/") for p in spec.get("related", [])]
    chosen = [r for r in others if f'{r["section"]}/{r["slug"]}' in wanted]
    chosen += [r for r in sorted(others, key=lambda r: r["date"], reverse=True) if r not in chosen][: max(0, 5 - len(chosen))]
    related = "".join(f'<li><a href="/{r["section"]}/{r["slug"]}/">{esc(r["h1"])}</a></li>' for r in chosen[:5])
    related_card = f'<div class="side-card"><h2>Read next</h2><ul>{related}</ul></div>' if related else ""

    cta = CALLBACK_SECTION

    return head(f'{spec["title"]} | Sovereign Lending', spec["description"], url, ld, fav) + chrome_top(sprite) + f"""
<main id="main">
<section class="page-head"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">›</span><a href="/{sec}/">{sec_name}</a></nav>
  <h1>{esc(spec["h1"])}</h1>
  <p class="lede">{esc(spec["lede"])}</p>
  <p class="meta">Updated {nice_date} · By the Sovereign Lending team</p>
</div></section>
<div class="wrap layout">
  <article class="prose">
    <div class="answer">{spec["answer_html"]}</div>
    {spec["body_html"]}
    {cta}
    {faq_html}
    {src_html}
  </article>
  <aside class="side">
    <div class="side-card dark"><h2>Need funding?</h2><p>Unsecured loans from £5,000 to £500,000 for UK limited companies. Free, no-obligation assessment.</p><a class="btn btn-gold" href="#callback">Request a callback</a></div>
    {related_card}
  </aside>
</div>
</main>
""" + chrome_bottom(rows)


def render_hub(sec, rows, sprite, fav):
    name, intro = SECTIONS[sec]
    url = f"{SITE}/{sec}/"
    mine = sorted([r for r in rows if r["section"] == sec], key=lambda r: r["date"], reverse=True)
    cards = "".join(f'<li><a href="/{sec}/{r["slug"]}/"><h3>{esc(r["h1"])}</h3><p>{esc(r["summary"])}</p></a></li>' for r in mine)
    body = f'<ul class="cards">{cards}</ul>' if cards else '<p class="empty">New guides are on the way.</p>'
    other = "industries" if sec == "guides" else "guides"
    other_link = f'<p><a href="/{other}/" style="color:var(--green);font-weight:600">{"Funding by industry" if other == "industries" else "All guides"}</a></p>' if any(r["section"] == other for r in rows) else ""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{name} | Sovereign Lending", "url": url, "description": intro}]
    robots = "index,follow" if mine else "noindex,follow"
    title = "Business loan guides for UK limited companies" if sec == "guides" else "Business loans by industry"
    return head(f"{title} | Sovereign Lending", intro, url, ld, fav, robots) + chrome_top(sprite) + f"""
<main id="main">
<section class="page-head"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a></nav>
  <h1>{title}</h1>
  <p class="lede">{esc(intro)}</p>
</div></section>
<div class="wrap hub">
  {body}
  {other_link}
  {CALLBACK_SECTION}
</div>
</main>
""" + chrome_bottom(rows)


SPEC_DIR = os.path.join(ROOT, "_seo", "specs")


def save_spec(spec):
    write(os.path.join(SPEC_DIR, spec["slug"] + ".json"), json.dumps(spec, ensure_ascii=False, indent=1))


PRIVACY_BODY = """<p>Sovereign Lending Ltd is the data controller for the personal information you give us through this website.</p>
    <h2>What we collect</h2>
    <p>Your name, company name, phone number, email address and the details you share about your funding needs.</p>
    <h2>Why we use it</h2>
    <p>To respond to your enquiry, assess which lenders may suit your business and, with your agreement, pass your details to those lenders. Our lawful basis is your consent and our legitimate interest in responding to business enquiries.</p>
    <h2>Who we share it with</h2>
    <p>Only lenders and finance partners relevant to your application, and service providers who help us run our business. We never sell your data.</p>
    <h2>How long we keep it</h2>
    <p>Enquiries that don't go ahead are deleted after 12 months. Records of completed applications are kept as long as the law requires.</p>
    <h2>Your rights</h2>
    <p>You can ask to see, correct or delete your information, or withdraw consent, by emailing <a href="mailto:info@sovereignnetwork.co.uk">info@sovereignnetwork.co.uk</a>. You can also complain to the Information Commissioner's Office at ico.org.uk.</p>"""


def render_privacy(rows, sprite, fav):
    url = f"{SITE}/privacy/"
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": "Privacy notice | Sovereign Lending", "url": url}]
    return head("Privacy notice | Sovereign Lending", "How Sovereign Lending Ltd collects, uses and protects the details you give us when you ask about business funding.", url, ld, fav) + chrome_top(sprite, "/#contact") + f"""
<main id="main">
<section class="page-head"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a></nav>
  <h1>Privacy notice</h1>
</div></section>
<div class="wrap layout"><article class="prose">{PRIVACY_BODY}</article></div>
</main>
""" + chrome_bottom(rows)


def rebuild(rows, sprite, fav):
    today = datetime.date.today().isoformat()
    for r in rows:
        sp = os.path.join(SPEC_DIR, r["slug"] + ".json")
        if os.path.exists(sp):
            spec = json.loads(read(sp))
            spec["faqs"] = [tuple(x) for x in spec.get("faqs", [])]
            spec["sources"] = [tuple(x) for x in spec.get("sources", [])]
            write(os.path.join(ROOT, spec["section"], spec["slug"], "index.html"), render_page(spec, rows, sprite, fav))
    write(os.path.join(ROOT, "privacy", "index.html"), render_privacy(rows, sprite, fav))
    for sec in SECTIONS:
        write(os.path.join(ROOT, sec, "index.html"), render_hub(sec, rows, sprite, fav))
    urls = [(SITE + "/", today, "1.0"), (SITE + "/privacy/", today, "0.2")]
    for sec in SECTIONS:
        if any(r["section"] == sec for r in rows):
            urls.append((f"{SITE}/{sec}/", max(r["date"] for r in rows if r["section"] == sec), "0.6"))
    urls += [(f'{SITE}/{r["section"]}/{r["slug"]}/', r["date"], "0.8") for r in rows]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{u}</loc><lastmod>{d}</lastmod><priority>{p}</priority></url>\n" for u, d, p in urls) + "</urlset>\n"
    write(os.path.join(ROOT, "sitemap.xml"), xml)
    write(os.path.join(ROOT, "robots.txt"), f"User-agent: *\nAllow: /\nDisallow: /_seo/\n\nSitemap: {SITE}/sitemap.xml\n")


def check_internal_links(page_html):
    bad = []
    for href in re.findall(r'href="(/[^"#?]*)', page_html):
        path = href.rstrip("/")
        cand = [os.path.join(ROOT, path.lstrip("/")), os.path.join(ROOT, path.lstrip("/"), "index.html")]
        if href == "/" or any(os.path.isfile(c) for c in cand):
            continue
        bad.append(href)
    return bad


def validate(spec, rows):
    errs = []
    req = ["section", "slug", "title", "h1", "description", "keyword", "lede", "answer_html", "body_html", "faqs", "sources", "summary"]
    errs += [f"missing field: {k}" for k in req if not spec.get(k)]
    if errs:
        return errs
    if spec["section"] not in SECTIONS: errs.append("section must be guides or industries")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", spec["slug"]): errs.append("slug must be lowercase-with-hyphens")
    if len(spec["title"]) > 60: errs.append(f"title too long ({len(spec['title'])} > 60)")
    if not 120 <= len(spec["description"]) <= 160: errs.append(f"description must be 120-160 chars (is {len(spec['description'])})")
    if len(spec["sources"]) < 2: errs.append("need at least 2 sources")
    if any(r["slug"] == spec["slug"] for r in rows): errs.append("slug already published")
    if any(r["keyword"].strip().lower() == spec["keyword"].strip().lower() for r in rows): errs.append("keyword already targeted")
    words = len(re.sub(r"<[^>]+>", " ", spec["answer_html"] + spec["body_html"]).split())
    if words < 600: errs.append(f"page too thin ({words} words, need 600+)")
    text = " ".join([spec["title"], spec["h1"], spec["description"], spec["lede"], spec["answer_html"], spec["body_html"]] + [q + " " + a for q, a in spec["faqs"]])
    for pat in BANNED:
        m = re.search(pat, text, re.I)
        if m: errs.append(f"banned claim: '{m.group(0)}' (see _seo/FACTS.md)")
    return errs


def main():
    sprite, fav = shared_bits()
    rows = load_rows()
    if len(sys.argv) == 2 and sys.argv[1] == "--rebuild":
        rebuild(rows, sprite, fav)
        print("Rebuilt hubs, sitemap.xml and robots.txt")
        return
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(1)
    spec = runpy.run_path(sys.argv[1])["SPEC"]
    spec.setdefault("date", datetime.date.today().isoformat())
    errs = validate(spec, rows)
    if errs:
        print("NOT PUBLISHED:\n- " + "\n- ".join(errs)); sys.exit(2)
    new_row = {k: spec.get(k, "") for k in FIELDS}
    page = render_page(spec, rows, sprite, fav)
    out = os.path.join(ROOT, spec["section"], spec["slug"], "index.html")
    write(out, page)
    rows.append(new_row)
    rebuild(rows, sprite, fav)
    bad = check_internal_links(read(out))
    if bad:
        os.remove(out); rows.pop(); rebuild(rows, sprite, fav)
        print("NOT PUBLISHED, broken internal links: " + ", ".join(sorted(set(bad)))); sys.exit(3)
    save_rows(rows)
    save_spec(spec)
    rebuild(rows, sprite, fav)
    print(f"Published {SITE}/{spec['section']}/{spec['slug']}/")


if __name__ == "__main__":
    main()
