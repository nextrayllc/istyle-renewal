#!/usr/bin/env python3
"""I-style renewal — static site builder.

Wraps src/pages/*.html with the shared layout (head / header / drawer / CTA / footer)
and writes the result to site/. Page bodies may use these placeholders:
  {{R}}            relative path to site root ("", "../", ...)
  {{I:name}}       inline SVG icon (see ICONS)
  {{RING:id:text}} rotating circular text SVG
  {{CTA}}          shared contact CTA section
Run:  python build.py
"""
import os
import re
import json

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "src", "pages")
OUT = os.path.join(BASE, "site")

SITE_NAME = "I-style（アイスタイル）"
SITE_URL = "https://www.istyle-fun.com/"
# デザイン確認用の公開（GitHub Pages）では検索エンジンに載せない。本番公開時は False に。
PREVIEW = True
SHOP_URL = "https://istyle-fun.shop-pro.jp/"
IG_URL = "https://www.instagram.com/I_style2021/"
X_URL = "https://twitter.com/istyle79256137"
MAP_URL = "https://www.google.com/maps/search/?api=1&query=%E6%96%B0%E6%BD%9F%E5%B8%82%E9%B3%A5%E5%B1%8B%E9%87%8E1-33-14"

ICONS = {
    "arrow": '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M1 8h13M9 3l5 5-5 5"/></svg>',
    "ext": '<svg class="ext-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M6.5 3H3v10h10V9.5M9.5 2.5H14V7M14 2.5 7.5 9"/></svg>',
    "down": '<svg class="scroll-badge__arrow" viewBox="0 0 14 22" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M7 0v20M1.5 14.5 7 20l5.5-5.5"/></svg>',
    "xst": '<svg class="xst" viewBox="0 0 14 14" aria-hidden="true"><path d="M2.5 2.5l9 9M11.5 2.5l-9 9" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5.2"/><circle cx="12" cy="12" r="4.1"/><circle cx="17.4" cy="6.6" r="1.1" fill="currentColor" stroke="none"/></svg>',
    "x": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>',
    "mail": '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="2" y="4" width="16" height="12" rx="1.5"/><path d="m2.8 5 7.2 6 7.2-6"/></svg>',
    "pin": '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true" width="14" height="14"><path d="M8 15s5-4.6 5-8.6A5 5 0 0 0 3 6.4C3 10.4 8 15 8 15Z"/><circle cx="8" cy="6.4" r="1.8"/></svg>',
    "photo": '<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><rect x="3" y="7" width="26" height="19" rx="2"/><circle cx="16" cy="16.5" r="5"/><path d="M11 7l2-3h6l2 3"/></svg>',
    "check": '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M2.5 8.5l3.6 3.6L13.8 3.6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "pause": '<svg class="i-pause" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><rect x="2" y="1" width="2.6" height="10" rx=".6"/><rect x="7.4" y="1" width="2.6" height="10" rx=".6"/></svg><svg class="i-play" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><path d="M3 1.2v9.6a.5.5 0 0 0 .76.43l7.7-4.8a.5.5 0 0 0 0-.86l-7.7-4.8A.5.5 0 0 0 3 1.2Z"/></svg>',
}

# key, label(jp), label(en), href (relative to root) / external url
NAV = [
    ("repair", "修繕・メンテナンス", "Repair & Maintenance", "repair/index.html"),
    ("remake", "リメイク・制作", "Remake & Custom-made", "remake/index.html"),
    ("addition", "応援コスプレイヤー", "Supported Cosplayers", "addition/index.html"),
    ("shop", "オンラインショップ", "Online Shop", SHOP_URL),
    ("news", "お知らせ", "News", "news/index.html"),
    ("faq", "よくある質問", "FAQ", "faq/index.html"),
    ("contact", "お問い合わせ", "Contact", "contact/index.html"),
]

PAGES = [
    dict(src="home.html", out="index.html", key="home", title=None,
         desc="コスプレ衣装の修繕・メンテナンス、リメイク・製作のプロフェッショナル I-style（アイスタイル）。繊維製品品質管理士の資格を持つ担当者が窓口となり、作品やキャラクターへの愛情をたっぷり込めた、こだわりのコスプレライフを応援します。新潟。"),
    dict(src="repair.html", out="repair/index.html", key="repair", title="修繕・メンテナンス",
         desc="色落ちや色むら、破れ、ごわつき、縮み、装飾品の脱落、ファスナーの故障まで。コスプレ衣装の修繕・メンテナンスはI-styleにお任せください。"),
    dict(src="remake.html", out="remake/index.html", key="remake", title="リメイク・制作",
         desc="デザインの再現性はもちろん、長く着続けられる耐久性とお手入れのしやすさを兼ね備えたコスチュームのリメイク・製作。コスプレ雑貨やステージ衣装もご相談ください。"),
    dict(src="addition.html", out="addition/index.html", key="addition", title="応援コスプレイヤー",
         desc="I-styleはコスプレイヤーを応援しています。I-styleが応援するコスプレイヤーをご紹介します。"),
    dict(src="faq.html", out="faq/index.html", key="faq", title="よくある質問",
         desc="修理・製作期間、生地の持ち込み、著作権についてなど、I-styleへよく寄せられるご質問にお答えします。"),
    dict(src="contact.html", out="contact/index.html", key="contact", title="お問い合わせ",
         desc="コスプレ衣装の修繕・メンテナンス、リメイク・制作のご相談はこちらのフォームから。", cta=False),
    dict(src="news.html", out="news/index.html", key="news", title="お知らせ",
         desc="I-styleからのお知らせ。イベント出店情報などをお届けします。"),
]


# News entries recovered from the current site (newest first)
NEWS = [
    dict(id=62, date="2025-02-05", tag="EVENT", title="2月23日　アートなHENTAI万博出店します。", body=[]),
    dict(id=61, date="2024-03-23", tag="EVENT", title="3月24日ガタケット177出店します", body=[]),
    dict(id=52, date="2022-10-11", tag="EVENT", title="にいがたBIZ EXPO2022に出店します",
         body=["10月13日、14日新潟市産業振興センターにて開催される、にいがたBIZ EXPO2022に出店します！"]),
    dict(id=44, date="2022-05-22", tag="WORKS", title="ケミカル⇄リアクション、PV公開",
         body=["衣装協力させていただいている、新潟のアイドルグループ、ケミカル⇄リアクションのPVが公開されました。",
               "ダンスがしやすいように、衣装のカスタムを行いました！",
               '<a href="https://youtu.be/YC3GwtcIbVo" target="_blank" rel="noopener">https://youtu.be/YC3GwtcIbVo</a>']),
    dict(id=42, date="2022-04-20", tag="INFO", title="I-style公式サイトを公開致しました。",
         body=["平素よりI-styleをご愛顧いただきまして誠にありがとうございます。",
               "この度、お客さまにより便利にご利用いただけるよう、本サイトを公開致しました。",
               "今後とも皆様へのサービス向上のため、ホームページのコンテンツの充実に努め、様々な情報を皆様に発信して参りますので、どうぞよろしくお願い申し上げます。"]),
]


def news_item(r, n):
    dot = n["date"].replace("-", ".")
    return (f'<li class="news-item"><a href="{r}news/entry-{n["id"]}.html"><time datetime="{n["date"]}">{dot}</time>'
            f'<span class="news-tag">{n["tag"]}</span><span class="news-item__title">{n["title"]}</span>'
            f'<span class="link-arrow__circle">{ICONS["arrow"]}</span></a></li>')


def news_archive(r):
    years = {}
    for n in NEWS:
        years.setdefault(n["date"][:4], []).append(n)
    out = []
    for y, items in years.items():
        out.append(f'<div class="news-year" data-reveal><p class="news-year__label">{y}</p>'
                   f'<ul class="news__list">{"".join(news_item(r, n) for n in items)}</ul></div>')
    return "".join(out)


def entry_page(n, prev_n, next_n):
    dot = n["date"].replace("-", ".")
    body = "".join(f"<p>{b}</p>" for b in n["body"]) or '<p class="muted">詳細は決まり次第、公式Instagram・Xでもお知らせいたします。</p>'
    nav_prev = (f'<a class="prev" href="entry-{prev_n["id"]}.html"><span class="link-arrow__circle">{ICONS["arrow"]}</span>前の記事</a>' if prev_n else "<span></span>")
    nav_next = (f'<a href="entry-{next_n["id"]}.html">次の記事<span class="link-arrow__circle">{ICONS["arrow"]}</span></a>' if next_n else "<span></span>")
    share = f"https://twitter.com/intent/tweet?url={SITE_URL}news/entry-{n['id']}.html"
    return f'''<article class="entry">
  <div class="container--narrow">
    <header class="entry__head">
      <ol class="crumb" aria-label="パンくずリスト"><li><a href="{{{{R}}}}index.html">Home</a></li><li><a href="{{{{R}}}}news/index.html">News</a></li><li aria-current="page">{dot}</li></ol>
      <div class="entry__meta"><time datetime="{n["date"]}">{dot}</time><span class="news-tag">{n["tag"]}</span></div>
      <h1 class="entry__title display">{n["title"]}</h1>
    </header>
    <div class="entry__body">{body}
      <p class="entry__share">Share<a href="{share}" target="_blank" rel="noopener" aria-label="Xでシェアする（外部サイト）">{ICONS["x"]}</a></p>
    </div>
    <nav class="entry__nav" aria-label="記事ナビゲーション">{nav_prev}<a href="index.html">一覧へ戻る</a>{nav_next}</nav>
  </div>
</article>
{{{{CTA}}}}'''


FONTS = ("https://fonts.googleapis.com/css2?family=Josefin+Sans:wght@300;400;600;700"
         "&family=Shippori+Mincho+B1:wght@500;600;700;800"
         "&family=Zen+Kaku+Gothic+New:wght@400;500;700&display=swap")


def ring(uid, text):
    return (f'<svg class="ring" viewBox="0 0 100 100" aria-hidden="true"><defs>'
            f'<path id="{uid}" d="M50,50 m-39,0 a39,39 0 1,1 78,0 a39,39 0 1,1 -78,0"/></defs>'
            f'<text><textPath href="#{uid}" textLength="244" lengthAdjust="spacing">{text}</textPath></text></svg>')


def href(r, link):
    return link if link.startswith("http") else r + link


def is_ext(link):
    return link.startswith("http")


def ext_attrs(link):
    return ' target="_blank" rel="noopener"' if is_ext(link) else ""


def header(r, key):
    items = []
    for k, jp, en, link in NAV:
        if k == "contact":
            continue
        cur = ' aria-current="page"' if k == key else ""
        icon = ICONS["ext"] if is_ext(link) else ""
        sr = '<span class="visually-hidden">（外部サイト）</span>' if is_ext(link) else ""
        items.append(f'<li><a class="gnav__link" href="{href(r, link)}"{ext_attrs(link)}{cur}>{jp}{icon}{sr}</a></li>')
    cur_c = ' aria-current="page"' if key == "contact" else ""
    return f'''<a class="skip" href="#main">本文へスキップ</a>
<header class="site-header" data-header>
  <div class="site-header__inner">
    <a class="site-logo" href="{r}index.html"><img src="{r}assets/img/logo.svg" alt="I-style アイスタイル ホーム" width="170" height="108"></a>
    <div class="site-header__right">
      <nav class="gnav" aria-label="グローバルナビゲーション">
        <ul class="gnav__list">
          {"".join(items)}
        </ul>
      </nav>
      <a class="header-cta" href="{r}contact/index.html"{cur_c}>{ICONS["mail"]}お問い合わせ</a>
      <button class="menu-btn" type="button" aria-expanded="false" aria-controls="drawer" data-menu-btn>
        <span class="menu-btn__label">Menu</span>
        <span class="menu-btn__icon" aria-hidden="true"><i></i><i></i></span>
      </button>
    </div>
  </div>
</header>
<div class="drawer" id="drawer">
  <div class="drawer__inner">
    <nav class="drawer__nav" aria-label="メニュー">
      <ol>
        <li style="--i:0"><a href="{r}index.html"><span class="drawer__no">00</span><span class="drawer__jp">トップ</span><span class="drawer__en">Home</span></a></li>
        {"".join(f'<li style="--i:{i + 1}"><a href="{href(r, link)}"{ext_attrs(link)}><span class="drawer__no">{i + 1:02d}</span><span class="drawer__jp">{jp}{ICONS["ext"] if is_ext(link) else ""}</span><span class="drawer__en">{en}</span></a></li>' for i, (k, jp, en, link) in enumerate(NAV))}
      </ol>
    </nav>
    <div class="drawer__info">
      <span class="eyebrow">Tel</span>
      <a class="drawer__tel" href="tel:0120298354">0120-298-354</a>
      <span>TEL/FAX 025-284-1157</span>
      <div class="drawer__sns">
        <a href="{IG_URL}" target="_blank" rel="noopener" aria-label="Instagram（外部サイト）">{ICONS["ig"]}</a>
        <a href="{X_URL}" target="_blank" rel="noopener" aria-label="X（外部サイト）">{ICONS["x"]}</a>
      </div>
    </div>
  </div>
  <img class="drawer__chara" src="{r}assets/img/chara-brick.webp" alt="" width="517" height="722" loading="lazy" decoding="async">
</div>
<aside class="sns-rail" aria-label="SNS">
  <a href="{IG_URL}" target="_blank" rel="noopener" aria-label="Instagram（外部サイト）">{ICONS["ig"]}</a>
  <a href="{X_URL}" target="_blank" rel="noopener" aria-label="X（外部サイト）">{ICONS["x"]}</a>
  <span class="sns-rail__label" aria-hidden="true">Follow us</span>
</aside>'''


def cta(r):
    return f'''<section class="cta field field--plum" aria-labelledby="cta-title">
  <div class="container grid12 cta__grid">
    <div class="cta__chara" data-reveal="fade"><img src="{r}assets/img/chara-butler.webp" alt="" width="493" height="731" loading="lazy" decoding="async"></div>
    <div class="cta__body">
      <h2 class="sec-head" id="cta-title"><span class="sec-head__en" lang="en">Contact</span><span class="sec-head__jp">ご相談・お問い合わせ</span></h2>
      <p class="cta__lead display lines"><span class="line"><span>お気に入りの一着のこと、</span></span><span class="line"><span>お気軽にご相談ください。</span></span></p>
      <p class="cta__text" data-reveal>フォームにご相談内容を記載してお送りください。後日、I-styleよりメールにてご連絡いたします。必要に応じてZoomやテレビ通話でのお打ち合わせも可能です。</p>
      <div class="cta__actions" data-reveal>
        <a class="btn btn--paper btn--lg" href="{r}contact/index.html">お問い合わせフォーム<span class="btn__arrow">{ICONS["arrow"]}</span></a>
        <a class="btn btn--line btn--lg" href="{r}faq/index.html">よくある質問<span class="btn__arrow">{ICONS["arrow"]}</span></a>
      </div>
      <div class="cta__tel" data-reveal>
        <small>お電話でのお問い合わせ</small>
        <a href="tel:0120298354">0120-298-354 <small>フリーダイヤル</small></a>
        <span>TEL/FAX 025-284-1157</span>
      </div>
    </div>
  </div>
</section>'''


def footer(r):
    links = "".join(f'<li><a href="{href(r, link)}"{ext_attrs(link)}>{jp}{ICONS["ext"] if is_ext(link) else ""}</a></li>' for k, jp, en, link in NAV)
    return f'''<footer class="site-footer">
  <div class="container grid12 footer__grid">
    <div class="footer__brand">
      <a href="{r}index.html" class="footer__logo"><img src="{r}assets/img/logo.svg" alt="I-style アイスタイル" width="170" height="108" loading="lazy"></a>
      <p class="footer__name">I-style［三弘舎クリーニング］</p>
      <address class="footer__addr">〒950-0951 新潟市鳥屋野1-33-14</address>
      <p class="footer__tel"><a href="tel:0120298354">0120-298-354</a><span>TEL/FAX 025-284-1157</span></p>
      <a class="footer__map" href="{MAP_URL}" target="_blank" rel="noopener">{ICONS["pin"]}Google マップで見る</a>
    </div>
    <nav class="footer__nav" aria-label="フッターメニュー">
      <span class="eyebrow">Menu</span>
      <ul><li><a href="{r}index.html">トップ</a></li>{links}</ul>
    </nav>
    <div class="footer__sns">
      <span class="eyebrow">Follow us</span>
      <div>
        <a href="{IG_URL}" target="_blank" rel="noopener" aria-label="Instagram（外部サイト）">{ICONS["ig"]}</a>
        <a href="{X_URL}" target="_blank" rel="noopener" aria-label="X（外部サイト）">{ICONS["x"]}</a>
      </div>
    </div>
  </div>
  <div class="container footer__bottom">
    <span>Costume Repair &amp; Remake — Niigata</span>
    <small>Copyright &copy; Sankousya-Cleaning</small>
  </div>
</footer>
<a class="pagetop" href="#top" data-pagetop aria-label="ページの先頭へ戻る"><img src="{r}assets/img/pagetop.png" alt="" width="93" height="117" loading="lazy"></a>'''


def jsonld():
    data = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": SITE_NAME,
        "alternateName": ["I-style", "アイスタイル", "三弘舎クリーニング"],
        "description": "コスプレ衣装の修繕・メンテナンス、リメイク・製作",
        "url": SITE_URL,
        "image": SITE_URL + "assets/img/share.jpg",
        "telephone": "0120-298-354",
        "faxNumber": "025-284-1157",
        "address": {"@type": "PostalAddress", "postalCode": "950-0951", "addressRegion": "新潟県",
                    "addressLocality": "新潟市", "streetAddress": "鳥屋野1-33-14", "addressCountry": "JP"},
        "sameAs": [IG_URL, X_URL],
    }
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + "</script>"


def render(page):
    depth = page["out"].count("/")
    r = "../" * depth
    body = page["raw"] if page.get("raw") else open(os.path.join(SRC, page["src"]), encoding="utf-8").read()
    body = body.replace("{{NEWS_HOME}}", "".join(news_item(r, n) for n in NEWS[:3]))
    body = body.replace("{{NEWS_ARCHIVE}}", news_archive(r))

    body = body.replace("{{CTA}}", cta(r) if page.get("cta", True) else "")
    body = re.sub(r"\{\{RING:([\w-]+):([^}]+)\}\}", lambda m: ring(m.group(1), m.group(2)), body)
    body = re.sub(r"\{\{I:(\w+)\}\}", lambda m: ICONS[m.group(1)], body)
    body = body.replace("{{R}}", r)
    # flex headings: wrap their text so inline spans don't become separate flex items
    body = re.sub(r'(<(?:span|p|h1)[^>]*class="(?:sec-head__jp|page-hero__title)"[^>]*>)(.*?)(</(?:span|p|h1)>)',
                  lambda m: m.group(1) + "<span>" + m.group(2) + "</span>" + m.group(3), body)
    # keep the brand name from breaking at its hyphen inside Japanese running text
    body = re.sub(r">([^<]*)<", lambda m: ">" + m.group(1).replace("I-style", '<span class="nowrap">I-style</span>').replace("⇄", '<span class="sym">⇄</span>') + "<", body)

    title = f'{SITE_NAME}｜コスプレ衣装の修繕・リメイク' if page["title"] is None else f'{page["title"]}｜{SITE_NAME}'
    canonical = SITE_URL + page["out"].replace("index.html", "")
    is_home = page["key"] == "home"
    html_out = f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{page["desc"]}">
{'<meta name="robots" content="noindex, nofollow">' + chr(10) if PREVIEW else ""}<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{"website" if is_home else "article"}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{page["desc"]}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE_URL}assets/img/share.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F6F1E7">
<link rel="icon" href="{r}assets/img/favicon.png">
<link rel="apple-touch-icon" href="{r}assets/img/apple-touch-icon-180x180.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{r}assets/css/style.css">
{'<link rel="preload" as="image" href="' + r + 'assets/img/mv1.webp" media="(min-aspect-ratio: 4/5)"><link rel="preload" as="image" href="' + r + 'assets/img/mv1-sp.webp" media="(max-aspect-ratio: 4/5)">' if is_home else ''}
<script>document.documentElement.classList.add('js')</script>
{jsonld() if is_home else ''}
</head>
<body id="top" class="{"is-home" if is_home else "is-sub page-" + page["key"]}">
{header(r, page["key"])}
<main id="main">
{body}
</main>
{footer(r)}
<script src="{r}assets/js/main.js" defer></script>
</body>
</html>
'''
    out_path = os.path.join(OUT, page["out"])
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_out)
    leftover = re.findall(r"\{\{[^}]*\}\}", html_out)
    print(f"built {page['out']:<22} {len(html_out):>7} bytes" + (f"  !! unresolved {leftover}" if leftover else ""))


if __name__ == "__main__":
    for _i, _n in enumerate(NEWS):
        PAGES.append(dict(src=None, out=f"news/entry-{_n['id']}.html", key="news", title=f"{_n['title']}｜お知らせ",
                          desc=(_n["body"][0] if _n["body"] else _n["title"]).replace('"', "&quot;")[:120],
                          raw=entry_page(_n, NEWS[_i + 1] if _i + 1 < len(NEWS) else None, NEWS[_i - 1] if _i > 0 else None)))
    for p in PAGES:
        render(p)
