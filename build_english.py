"""Build an English mirror of the I-style renewal demo after the Japanese build."""
from html import escape
from html.parser import HTMLParser
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
SITE = ROOT / 'site'
EN = 'en-shop'
JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff]')
PREVIEW = 'https://nextrayllc.github.io/istyle-renewal/'
ATTRS = {'alt','aria-label','title','placeholder','content','value','data-label'}
ROUTES = ['index.html'] + [f'{k}/index.html' for k in ('repair','remake','addition','faq','contact','news')]
ROUTES += [p.relative_to(SITE).as_posix() for p in sorted((SITE/'news').glob('entry-*.html'))]
CANONICAL = 'https://www.istyle-fun.com/'
MISSING = {}
EXTRA = {
 'コスプレ衣装の修繕・メンテナンス、リメイク・製作のプロフェッショナル I-style（アイスタイル）。繊維製品品質管理士の資格を持つ担当者が窓口となり、作品やキャラクターへの愛情をたっぷり込めた、こだわりのコスプレライフを応援します。新潟。': 'I-style is a Niigata atelier for cosplay costume repair, care, alterations and custom making. A certified textile quality specialist will help you care for the costumes that bring your favorite characters to life.',
 'I-style（アイスタイル）｜コスプレ衣装の修繕・リメイク': 'I-style | Cosplay Costume Repair & Remakes',
 '色落ちや色むら、破れ、ごわつき、縮み、装飾品の脱落、ファスナーの故障まで。コスプレ衣装の修繕・メンテナンスはI-styleにお任せください。':'From fading, uneven color and tears to stiff fabric, shrinkage, loose decorations and broken zippers, I-style helps repair and care for cosplay costumes.',
 'デザインの再現性はもちろん、長く着続けられる耐久性とお手入れのしやすさを兼ね備えたコスチュームのリメイク・製作。コスプレ雑貨やステージ衣装もご相談ください。':'Costume remakes and custom pieces that stay true to the design and are made to last and be easy to care for. Ask us about cosplay accessories and stage costumes, too.',
 'I-styleはコスプレイヤーを応援しています。I-styleが応援するコスプレイヤーをご紹介します。':'Meet the cosplayers supported by I-style.',
 '修理・製作期間、生地の持ち込み、著作権についてなど、I-styleへよく寄せられるご質問にお答えします。':'Answers to common questions about turnaround times, supplying your own fabric, copyright and more.',
}

def translate(s, mapping, route):
    key=s.strip()
    if not JP.search(key): return s
    if key not in mapping:
        if key.endswith('｜I-style（アイスタイル）'):
            val=translate(key.removesuffix('｜I-style（アイスタイル）'),mapping,route) + ' | I-style'
        else:
            MISSING.setdefault(key,set()).add(route)
            return s
    else: val = mapping[key]
    lead=len(s)-len(s.lstrip()); tail=len(s)-len(s.rstrip())
    return s[:lead] + val + (s[-tail:] if tail else '')

class Mirror(HTMLParser):
    def __init__(self, mapping, route):
        super().__init__(convert_charrefs=False)
        self.mapping=mapping; self.route=route; self.parts=[]; self.script=False; self.canonical=False
        self.back='../'*(route.count('/')+1)
    def loc(self, s): return translate(s,self.mapping,self.route)
    def attrs(self, tag, attrs):
        d=dict(attrs)
        for k,v in attrs:
            if v is None: yield k,v; continue
            if tag=='html' and k=='lang': v='en'
            elif k in ATTRS: v=self.loc(v)
            if k in {'href','src','srcset'}:
                if 'assets/' in v and not v.startswith(('https:','http:')):
                    v=re.sub(r'(?<!\S)((?:\.\./)*)assets/',r'\1../assets/',v)
                if k=='src' and v.endswith('assets/js/main.js'):
                    v=self.back+EN+'/ui.js'
                elif k=='src' and v.endswith('assets/img/mv-logo.svg'):
                    v=self.back+EN+'/assets/mv-logo-en.svg'
                if k=='href' and v.startswith('https://twitter.com/intent/tweet?url='+CANONICAL):
                    v=v.replace(CANONICAL, PREVIEW+EN+'/', 1)
            if ((tag=='link' and d.get('rel')=='canonical' and k=='href') or
                (tag=='meta' and d.get('property')=='og:url' and k=='content')):
                v=PREVIEW+EN+'/'+self.route.removesuffix('index.html')
            if tag=='meta' and d.get('property')=='og:image' and k=='content':
                v=PREVIEW+'assets/img/share.jpg'
            yield k,v
    def start(self, tag, attrs, close):
        if tag=='script': self.script=True
        out=''.join(f' {k}="{escape(v,quote=True)}"' if v is not None else f' {k}' for k,v in self.attrs(tag,attrs))
        self.parts.append('<'+tag+out+close+'>')
        if tag=='div' and dict(attrs).get('class')=='site-header__right':
            self.parts.append('<a class="language-ja" hreflang="ja" href="'+self.back+self.route+'" aria-label="View this page in Japanese">日本語</a>')
    def handle_starttag(self,tag,attrs): self.start(tag,attrs,'')
    def handle_startendtag(self,tag,attrs): self.start(tag,attrs,' /')
    def handle_endtag(self,tag):
        if tag=='script': self.script=False
        if tag=='head': self.parts.append(STYLES)
        self.parts.append(f'</{tag}>')
    def handle_data(self,data):
        if self.script and data.lstrip().startswith('{'):
            obj=json.loads(data); obj.update(name='I-style',alternateName=['I-style','Sankousya Cleaning'],description='Cosplay costume repair, maintenance, remakes and custom making',url=PREVIEW+EN+'/',image=PREVIEW+'assets/img/share.jpg'); obj['address'].update(addressRegion='Niigata Prefecture',addressLocality='Niigata',streetAddress='1-33-14 Toyano'); self.parts.append(json.dumps(obj,ensure_ascii=False)); return
        val=self.loc(data)
        self.parts.append(val if val==data or self.script else escape(val,quote=False))
    def handle_entityref(self,name): self.parts.append('&'+name+';')
    def handle_charref(self,name): self.parts.append('&#'+name+';')
    def handle_comment(self,data): self.parts.append('<!--'+data+'-->')
    def handle_decl(self,decl): self.parts.append('<!'+decl+'>')

STYLES='''<style>
.language-ja{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 .7rem;background:var(--paper);color:var(--ink);border:1px solid currentColor;border-radius:999px;font:700 .75rem/1 var(--f-jp,sans-serif);white-space:nowrap}.language-ja:focus-visible{outline:2px solid currentColor;outline-offset:3px}
[lang=en] .drawer__en,[lang=en] .choice__en{display:none}
[lang=en] .gnav__link{font-size:clamp(.69rem,.79vw,.82rem);letter-spacing:0}
[lang=en] .sec-head__jp,[lang=en] .page-hero__title,[lang=en] .line,[lang=en] .line>span{white-space:normal;overflow-wrap:break-word}
[lang=en] .sec-head__jp{letter-spacing:.02em}
[lang=en] .display{overflow-wrap:break-word}
[lang=en] .news-item__title{min-width:0;overflow-wrap:anywhere}
@media(max-width:680px){[lang=en] .news-year{grid-template-columns:minmax(0,1fr);gap:8px}[lang=en] .entry__nav{flex-wrap:wrap;gap:12px}[lang=en] .entry__nav a{min-width:0;overflow-wrap:anywhere}}
@media(max-width:420px){[lang=en] .site-header__inner,[lang=en] .site-header__right{gap:8px}[lang=en] .menu-btn{padding-left:11px;gap:8px}}
</style>'''

UI = {
 '`${idx + 1}枚目 / 全${slides.length}枚：${cur.dataset.name}`':'`Slide ${idx + 1} of ${slides.length}: ${cur.dataset.name}`',
 'スライドショーを再生':'Play slideshow', 'スライドショーを一時停止':'Pause slideshow',
 'ご相談の種類を選択してください。':'Select the type of inquiry.',
 'お名前を入力してください。':'Enter your name.',
 'メールアドレスを入力してください。':'Enter your email address.',
 'メールアドレスの形式が正しくありません。':'Enter a valid email address.',
 '電話番号を入力してください。':'Enter your phone number.',
 '電話番号の形式が正しくありません（例：025-284-1157）。':'Enter a valid phone number (e.g. 025-284-1157).',
 'プライバシーポリシーへの同意が必要です。':'Accept the privacy policy to continue.',
 '（未入力）':'(Not provided)',
}

def english_hero_logo():
    # The flattened SVG stores Japanese glyphs as outlines; retain the artwork.
    src=(SITE/'assets/img/mv-logo.svg').read_bytes()
    expected='8eaaf92f3f2fc22f44694ed2c85eed31199fa15646feb22011544f47e837a679'
    if sha256(src).hexdigest()!=expected:
        raise ValueError('Review hero logo path positions before rebuilding its English version.')
    ns='http://www.w3.org/2000/svg'
    ET.register_namespace('',ns)
    svg=ET.fromstring(src)
    g=svg.find(f'.//{{{ns}}}g/{{{ns}}}g')
    assert g is not None
    nodes=list(svg.iter())
    for index in (*range(105,119),*range(126,132)):
        g.remove(nodes[index])
    g.append(ET.fromstring(f'''<g xmlns="{ns}" font-family="Arial,sans-serif" text-anchor="middle" fill="#000">
      <defs><path id="service-arc" d="M 47,78 Q 194,-54 342,78"/></defs>
      <text font-size="13" font-weight="700" letter-spacing="1.25"><textPath href="#service-arc" startOffset="50%">COSPLAY REPAIR &amp; REMAKES</textPath></text>
      <text x="194.8" y="292" font-size="12" letter-spacing="4">NIIGATA ATELIER</text>
    </g>'''))
    return ET.tostring(svg,encoding='utf-8')

def build():
    mapping = {}
    for file in ['shared_en.json','home_en.json','service_en.json','extra_en.json']:
        path=ROOT/'src/i18n'/file
        if path.exists(): mapping.update(json.loads(path.read_text()))
    mapping.update(EXTRA)
    outputs={}
    for route in ROUTES:
        html=(SITE/route).read_text().replace('<span class="nowrap">I-style</span>', 'I-style').replace('<span class="sym">⇄</span>', '⇄')
        m=Mirror(mapping,route); m.feed(html); m.close()
        outputs[route]=''.join(m.parts)
    if MISSING:
        print(json.dumps({k:sorted(v) for k,v in MISSING.items()},ensure_ascii=False,indent=2)); raise SystemExit(f'{len(MISSING)} untranslated strings')
    ui=(SITE/'assets/js/main.js').read_text()
    for jp,en in UI.items():
        assert jp in ui,jp
        ui=ui.replace(jp,en)
    out=SITE/EN
    for route,html in outputs.items():
        path=out/route; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(html)
    (out/'ui.js').write_text(ui)
    (out/'assets').mkdir(exist_ok=True)
    (out/'assets/mv-logo-en.svg').write_bytes(english_hero_logo())
    for legacy in ('ivory-layer.html','midnight-coat.html','vermilion-wrap.html'):
        (out/legacy).write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="0; url=./"><title>I-style English site</title><p>The storefront preview has been replaced by the <a href="./">I-style English website preview</a>.</p></html>\n')
    print(f'Built {len(outputs)} English pages and 3 legacy redirects.')

if __name__=='__main__': build()
