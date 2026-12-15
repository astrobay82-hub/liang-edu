"""產生靜態網站：首頁、每篇獨立文章頁、醫師介紹、看診手記、sitemap。
用法：python3 build_site.py  （輸出到上一層網站根目錄）"""
import json, re, os, html, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refs import refs_for
from checklists import checklist_for
from sys_icons import ICONS as SYS_ICONS
from topics import TOPICS, SLUG_NAME, topics_for, qr_svg
import media as MEDIA
from visual_sets import VISUAL_SETS
from daily_sets import DAILY_SETS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
SITE = 'https://liang.ialdsm.com'
UPDATED = '2026-10-30'
LINE_BOT = 'https://lin.ee/P1qhxUq'
LINE_DR = 'https://lin.ee/WiNimzB'
REG = 'https://reg-prod.tzuchi-healthcare.org.tw/tchw/HIS5OpdReg/DtQuery?Loc=TC&Doc=30226'
SYS_COLOR = {'teal': 'c-teal', 'amber': 'c-amber', 'rose': 'c-rose', 'indigo': 'c-indigo', 'emerald': 'c-emerald', 'purple': 'c-purple', 'coral': 'c-coral', 'sky': 'c-sky'}
# 成人系統（婦科、內科）：急診提醒與受眾用成人版
ADULT_SYS = ('S07', 'S08')
ER_CHILD = '若出現呼吸困難、意識不清、抽搐不止、持續高燒或精神活動力明顯變差，請直接就醫或撥打 119。'
ER_ADULT = '若出現胸痛、呼吸困難、意識不清、昏厥、大量出血，或突然單側無力、說話不清，請直接就醫或撥打 119。'

themes = json.load(open(os.path.join(HERE, 'themes_final.json')))
for _th in themes:
    for _t in _th['topics']:
        _t['tcm_view'] = _t['tcm_view'].replace('中醫在這題', '中醫在這個問題上')
        for _s in _t['custom_detailed_sections']:
            _s['body'] = _s['body'].replace('這反而是這題最值得家長注意的地方', '這反而是最值得家長注意的地方')
notes = json.load(open(os.path.join(HERE, 'notes50.json')))
e = lambda s: html.escape(str(s), quote=True)
import hashlib
def _ver(name):
    return hashlib.md5(open(os.path.join(OUT, 'assets', name), 'rb').read()).hexdigest()[:8]
V_CSS, V_JS, V_BP = _ver('site.css'), _ver('site.js'), _ver('blueprint.js')
V_AV = _ver('avatar.webp')
V_GC = _ver('growth-curve.js')

# ---------------- content cleanup ----------------
META_CUT = re.compile(r'\s*(#+\s*)?(這一題最值得留下|醫療內容定位|診間一句話收尾|家長最好記的一句話|醫師一句話|診間價值標註|這題我會標成|把核心記憶點|這一篇的醫療邏輯|這題也可以和|這題的核心數字)')


def clean_flag(s):
    m = META_CUT.search(s)
    if m:
        s = s[:m.start()]
    return s.strip()


MARK = re.compile(r'⚠️|⚠|🔸|🚩|🔹|[①②③④⑤⑥⑦⑧⑨⑩⑪⑫]')


def split_top(s, seps):
    out, depth, buf = [], 0, ''
    for ch in s:
        if ch in '（(「':
            depth += 1
        elif ch in '）)」':
            depth = max(0, depth - 1)
        if depth == 0 and ch in seps:
            out.append(buf); buf = ''
        else:
            buf += ch
    out.append(buf)
    return [x.strip(' 。・\n') for x in out if x.strip(' 。・\n')]


def parse_flag(s):
    """回傳 groups=[(label, [items])], paras=[str]"""
    s = clean_flag(s)
    s = re.sub(r'#+\s*', '', s).replace('**', '')
    groups, paras = [], []
    if MARK.search(s):
        first = MARK.search(s).start()
        intro = s[:first].strip()
        rest = s[first:]
        chunks = [c for c in MARK.split(rest) if c.strip()]
        items = []
        for k, c in enumerate(chunks):
            c = c.strip()
            if k == len(chunks) - 1 and re.search(r'\s{2,}', c):
                c, outro = re.split(r'\s{2,}', c, maxsplit=1)
                paras_tail = outro.strip()
            else:
                paras_tail = ''
            items.append(c.strip(' 。'))
        if len(items) == 1 and not intro:
            return parse_flag(items[0])
        groups.append((intro, items))
        if paras_tail:
            paras.append(paras_tail)
        return groups, paras
    for sent in split_top(s, '。'):
        m = re.match(r'^([^：:]{2,40})[：:](.+)$', sent)
        if m:
            body = m.group(2)
            items = []
            for x in split_top(body, '；;'):
                for y in split_top(x, '、'):
                    y = re.sub(r'^或', '', y)
                    if items and len(y) <= 3:
                        items[-1] += '、' + y
                    else:
                        items.append(y)
            if len(items) >= 3:
                groups.append((m.group(1).strip() + '：', items)); continue
        if re.search(r'[；;]', sent) and len(split_top(sent, '；;')) >= 3:
            groups.append(('', split_top(sent, '；;'))); continue
        paras.append(sent + '。')
    return groups, paras


def item_html(x):
    m = re.match(r'^(\S{2,22}?)\s+(\S.*)$', x)
    if m and re.search(r'[\u4e00-\u9fff]$', m.group(1)) and re.match(r'[\u4e00-\u9fff（]', m.group(2)):
        return f'<b>{e(m.group(1))}</b>　{e(m.group(2))}'
    return e(x)


def prose(text):
    text = text.replace('**', '').strip()
    out, ul = [], []
    def flush():
        if ul:
            out.append('<ul>' + ''.join(f'<li>{e(x)}</li>' for x in ul) + '</ul>')
            ul.clear()
    for para in re.split(r'\n\s*\n', text):
        lines = [l.strip() for l in para.split('\n') if l.strip()]
        buf = []
        for l in lines:
            if re.match(r'^[・•\-]\s*', l):
                if buf:
                    flush(); out.append('<p>' + '<br>'.join(e(x) for x in buf) + '</p>'); buf = []
                ul.append(re.sub(r'^[・•\-]\s*', '', l))
            elif l.startswith('>'):
                flush()
                if buf:
                    out.append('<p>' + '<br>'.join(e(x) for x in buf) + '</p>'); buf = []
                out.append('<blockquote>' + e(l.lstrip('> ')) + '</blockquote>')
            else:
                flush(); buf.append(l)
        flush()
        if buf:
            out.append('<p>' + '<br>'.join(e(x) for x in buf) + '</p>')
    return '\n'.join(out)


def first_sents(s, n=90):
    s = re.sub(r'\s+', '', s)
    out = ''
    for x in re.split(r'(?<=[。！？])', s):
        if len(out) + len(x) > n and out:
            break
        out += x
    return out[:n + 30]


CTA = '中醫師整理在家照護重點與就醫時機，點開看完整說明。'


def desc_of(t):
    d = t['subtitle'] if len(t['subtitle']) > 12 else first_sents(t['ext_reading_500'], 60)
    d = re.sub(r'\s+', ' ', d).strip(' 。')
    if len(d) > 62:
        d = d[:62].rstrip('，、：；') + '…'
    return d + '。' + CTA


def read_min(t):
    n = len(t['ext_reading_500']) + sum(len(x['body']) for x in t['custom_detailed_sections']) + len(t['tcm_view'])
    return max(2, round(n / 450))


# ---------------- shared shell ----------------
ICON = {
    'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    'home': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
    'grid': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>',
    'note': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M5 3h10l4 4v14H5z"/><path d="M9 11h6M9 15h6"/></svg>',
    'user': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg>',
    'sprout': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21v-9"/><path d="M12 12C12 7 8.5 4.5 4 4.5 4 9 7 12 12 12z"/><path d="M12 14c0-4 3-6.5 8-6.5 0 4-3 6.5-8 6.5z"/></svg>',
    'bookmark': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M6 3h12v18l-6-4-6 4z"/></svg>',
    'share': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="m8.2 10.8 7.6-4.4M8.2 13.2l7.6 4.4"/></svg>',
    'print': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M6 9V3h12v6M6 18H4v-7h16v7h-2M7 14h10v7H7z"/></svg>',
    'image': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-8 9"/></svg>',
}


def shell(title, desc, path, body, active='', head_extra='', og_image='/assets/og-default.jpg', og_type='website'):
    canon = SITE + path
    nav = [('/', '首頁', 'home'), ('/#topics', '文章分類', 'topics'), ('/growth', '成長手帳', 'growth'), ('/notes', '看診手記', 'notes'), ('/doctor', '醫師介紹', 'doctor')]
    topnav = ''.join(f'<a href="{h}"{" class=on" if k == active else ""}>{n}</a>' for h, n, k in nav)
    bn = [('/', '首頁', 'home', 'home'), ('/#topics', '分類', 'grid', 'topics'), ('/growth', '成長手帳', 'sprout', 'growth'), ('/notes', '手記', 'note', 'notes'), ('/doctor', '醫師', 'user', 'doctor')]
    bnav = ''.join(f'<a href="{h}"{" class=on" if k == active else ""}>{ICON[i]}<span>{n}</span></a>' for h, n, i, k in bn)
    return f'''<!doctype html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="梁雅淳醫師｜婦兒中醫衛教專欄">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}{og_image}">
<meta property="og:locale" content="zh_TW">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#3A6356">
<link rel="icon" type="image/png" href="/assets/favicon-64.png?v={V_AV}">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v={V_AV}">
<link rel="stylesheet" href="/assets/site.css?v={V_CSS}">
{head_extra}
</head>
<body>
<a class="sr" href="#main">跳到主要內容</a>
<header class="topbar"><div class="in">
  <a class="brand" href="/" aria-label="回首頁"><img src="/assets/avatar.webp?v={V_AV}" width="40" height="40" alt=""><span><b>梁雅淳醫師</b><small>婦兒中醫衛教專欄</small></span></a>
  <nav class="topnav" aria-label="主選單">{topnav}</nav>
  <a class="icon-btn" href="/#search" aria-label="搜尋文章">{ICON['search']}</a>
  <a class="line-btn" href="{LINE_BOT}" target="_blank" rel="noopener">LINE 問小幫手</a>
</div></header>
<main id="main">
{body}
</main>
<footer class="site"><div class="wrap">
  <div class="cols"><a href="/">首頁</a><a href="/#topics">文章分類</a><a href="/growth">雅淳醫師成長手帳</a><a href="/notes">看診手記</a><a href="/doctor">醫師介紹與門診</a><a href="/media">媒體報導與影音</a><a href="/adhd/">ADHD 圖文專區</a><a href="/emotion/">孩子情緒與 EQ 圖文專區</a><a href="/sleep/">睡眠圖文專區</a><a href="/verify">官方身分查證</a><a href="{REG}" target="_blank" rel="noopener">網路掛號</a><a href="{LINE_DR}" target="_blank" rel="noopener">雅淳醫師官方 LINE</a></div>
  <p>本網站內容為一般衛教資訊，不能取代醫師面對面診察。孩子精神活動力明顯變差、呼吸困難、意識改變或持續高燒等情況，請立即就醫。</p>
  <p>相關網站：<a href="https://chen.ialdsm.com/" target="_blank" rel="noopener">陳相如中醫師｜中醫傷科・運動照護</a>　<a href="https://ialdsm.com/" target="_blank" rel="noopener">國際全齡發展與運動醫學協會</a></p>
  <p>© 梁雅淳醫師｜台中慈濟醫院中醫部中醫兒科　內容更新：{UPDATED}</p>
</div></footer>
<nav class="bnav" aria-label="快速選單">{bnav}</nav>
<script src="/assets/site.js?v={V_JS}" defer></script>
</body>
</html>
'''


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'


DR_PERSON = {'@type': 'Physician', 'name': '梁雅淳', 'jobTitle': '中醫兒科主任', 'url': SITE + '/doctor',
             'image': SITE + '/assets/dr-liang.webp', 'worksFor': {'@type': 'Hospital', 'name': '台中慈濟醫院'},
             'medicalSpecialty': 'Pediatric', 'sameAs': ['https://www.facebook.com/dr.lyc/', 'https://www.instagram.com/kids_health_tcm', 'https://www.threads.com/@kids_health_tcm']}

DOCBOX = f'''<aside class="card docbox">
  <img src="/assets/avatar.webp?v={V_AV}" width="64" height="64" alt="梁雅淳醫師Q版頭像" loading="lazy">
  <div><b>梁雅淳 醫師</b><p>台中慈濟醫院中醫部中醫兒科主任｜藥師＋中醫師雙專業</p>
  <div class="row"><a class="btn pri" href="{REG}" target="_blank" rel="noopener">網路掛號</a><a class="btn" href="/doctor">門診時間</a><a class="btn" href="{LINE_DR}" target="_blank" rel="noopener">官方 LINE</a></div></div>
</aside>'''

# ---------------- article pages ----------------
SEO_T = json.load(open(os.path.join(HERE, 'seo_titles.json')))
# 主題相近的文章互相連結（避免搜尋時互搶，也讓讀者一次看完整個主題）
CLUSTERS = [
    ['S02-21', 'S02-04', 'S02-13', 'S02-24', 'S02-29', 'S02-22'],
    ['S02-09', 'S02-32', 'S02-30', 'S02-31'],
    ['S04-04', 'S04-33', 'S04-27', 'S04-34', 'S04-22'],
    ['S04-03', 'S04-42'],
    ['S04-14', 'S04-31', 'S04-23', 'S06-21'],
    ['S05-21', 'S05-33', 'S05-28'],
    ['S05-04', 'S05-27', 'S05-38'],
    ['S05-11', 'S05-25', 'S05-22', 'S05-34', 'S05-35', 'S05-36'],
    ['S02-33', 'S02-34', 'S02-28', 'S02-36'],
    ['S01-06', 'S04-29', 'S01-24', 'S01-22'],
    ['S04-26', 'S05-30', 'S05-05'],
    ['S02-05', 'S02-26', 'S02-08', 'S02-06', 'S06-07'],
    ['S06-23', 'S06-18', 'S04-11', 'S06-07'],
    # 婦科與女性健康
    ['S07-01', 'S07-05', 'S07-02', 'S05-18'],
    ['S07-02', 'S07-03', 'S07-06', 'S07-18'],
    ['S07-04', 'S07-06', 'S08-17', 'S07-20'],
    ['S07-07', 'S07-08', 'S07-19', 'S07-09'],
    ['S07-10', 'S07-05', 'S07-11', 'S08-11'],
    ['S07-11', 'S07-12', 'S07-13', 'S07-10'],
    ['S07-14', 'S07-15', 'S07-16', 'S07-17'],
    ['S07-18', 'S07-19', 'S07-20', 'S08-13', 'S08-14'],
    # 成人內科
    ['S08-01', 'S08-02', 'S08-03', 'S08-04'],
    ['S08-04', 'S08-05', 'S08-02'],
    ['S08-06', 'S08-07', 'S08-08', 'S08-09', 'S08-10'],
    ['S08-11', 'S08-12', 'S08-17', 'S08-18'],
    ['S08-14', 'S08-15', 'S08-16', 'S07-03'],
    ['S08-20', 'S08-13', 'S08-19'],
]
all_topics = []
for th in themes:
    for t in th['topics']:
        all_topics.append((th, t))

flat_index = []
card_jobs = []
nlm_dir = os.path.join(OUT, 'cards', 'nlm')
os.makedirs(os.path.join(OUT, 'a'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'cards'), exist_ok=True)

for th in themes:
    tops = th['topics']
    for i, t in enumerate(tops):
        tid = t['id']
        path = f'/a/{tid}'
        groups, fparas = parse_flag(t['red_flag'])
        flat_items = [x for _, its in groups for x in its]
        refs, tcm_refs = refs_for(t)
        # card image: NotebookLM override first
        nlm = None
        for ext in ('png', 'jpg', 'jpeg', 'webp'):
            if os.path.exists(os.path.join(nlm_dir, f'{tid}.{ext}')):
                nlm = f'/cards/nlm/{tid}.{ext}'
        card_src = nlm or f'/cards/{tid}.jpg'
        card_view = nlm or (f'/cards/{tid}.webp' if os.path.exists(os.path.join(OUT, 'cards', f'{tid}.webp')) else card_src)
        card_jobs.append({'id': tid, 'title': t['title'], 'focus': t['focus'], 'flags': flat_items, 'flag_raw': ' '.join(fparas),
                          'tcm': first_sents(t['tcm_view'], 110), 'sys': th['name'], 'color': th['color']})

        secs = ''.join(f'<section class="sub-sec"><h3>{e(s["heading"])}</h3><div class="prose">{prose(s["body"])}</div></section>' for s in t['custom_detailed_sections'])
        flag_html = ''.join((f'<p>{e(lab)}</p>' if lab else '') + '<ul>' + ''.join(f'<li>{item_html(x)}</li>' for x in its) + '</ul>' for lab, its in groups) + ''.join(f'<p>{e(p)}</p>' for p in fparas)
        ref_html = '<div class="grp">醫學指引與研究</div><ol>' + ''.join(
            f'<li>{e(r["text"])}' + (f' <a href="{e(r["url"])}" target="_blank" rel="noopener">查閱</a>' if r['url'] else '') + '</li>' for r in refs) + '</ol>'
        ref_html += '<div class="grp">中醫觀點出處</div><ol start="%d">' % (len(refs) + 1) + ''.join(f'<li>{e(r["text"])}</li>' for r in tcm_refs) + '</ol>'
        prev_t = tops[i - 1] if i > 0 else None
        next_t = tops[i + 1] if i + 1 < len(tops) else None
        pn = '<nav class="pn" aria-label="上下篇">' + (f'<a href="/a/{prev_t["id"]}"><small>← 上一篇</small>{e(prev_t["title"])}</a>' if prev_t else '<span></span>') + (f'<a class="nx" href="/a/{next_t["id"]}"><small>下一篇 →</small>{e(next_t["title"])}</a>' if next_t else '<span></span>') + '</nav>'
        cl = [c for c in CLUSTERS if tid in c]
        cl_ids = [x for x in (cl[0] if cl else []) if x != tid]
        topic_by = {x['id']: x for _, x in all_topics}
        related = [topic_by[x] for x in cl_ids if x in topic_by]
        related += [x for x in tops if x['id'] != tid and x['id'] not in cl_ids][max(0, i - 2):max(0, i - 2) + max(0, 4 - len(related))]
        related = related[:6]
        rel_html = '<ul class="alist">' + ''.join(f'<li><a class="arow" href="/a/{x["id"]}"><div class="t">{e(x["title"])}</div><div class="s">{e(x["subtitle"])}</div></a></li>' for x in related) + '</ul>'
        vs = VISUAL_SETS.get(tid)
        ds = DAILY_SETS.get(tid, [])
        visual_html = ''
        if vs or ds:
            parts = []
            if vs:
                figs = ''.join(
                    f'<figure class="vcard"><a href="/cards/visual/{tid}-{c["n"]}.webp" target="_blank" rel="noopener" aria-label="放大看：{e(c["title"])}">'
                    f'<img src="/cards/visual/{tid}-{c["n"]}.webp" width="1920" height="1035" alt="{e(c["title"])}圖卡：{e(c["points"][0])}" loading="lazy" decoding="async"></a>'
                    f'<figcaption><b>{e(c["title"])}</b><ul>' + ''.join(f'<li>{e(x)}</li>' for x in c['points']) + '</ul></figcaption></figure>'
                    for c in vs['cards'])
                parts.append(f'<h2><span class="tag">圖解</span>{e(vs["heading"])}</h2><p class="note">{e(vs["intro"])}點圖可放大。</p>{figs}')
            for k, d in enumerate(ds):
                figs = ''.join(
                    f'<figure class="vcard"><a href="/cards/visual/{tid}-{d["slug"]}-{c["n"]}.webp" target="_blank" rel="noopener" aria-label="放大看：{e(c["title"])}">'
                    f'<img src="/cards/visual/{tid}-{d["slug"]}-{c["n"]}.webp" width="1080" height="1350" alt="{e(c["title"])}圖卡：{e(c["points"][0])}" loading="lazy" decoding="async"></a>'
                    f'<figcaption><b>{e(c["title"])}</b><ul>' + ''.join(f'<li>{e(x)}</li>' for x in c['points']) + '</ul></figcaption></figure>'
                    for c in d['cards'])
                h = 'h2' if (k == 0 and not vs) else 'h3'
                tag = '<span class="tag">圖解</span>' if h == 'h2' else ''
                parts.append(f'<{h}>{tag}{e(d["heading"])}</{h}><p class="note">{e(d["intro"])}點圖可放大。</p><div class="vgrid">{figs}</div>')
            line_html = (f'<a class="card vline" href="{LINE_DR}" target="_blank" rel="noopener"><span class="ic">LINE</span><div>'
                         + (f'<b>想把整組 {vs["total"]} 張高解析圖卡存在手機？</b><p>加入雅淳醫師官方 LINE，輸入「{e(vs["line_kw"])}」即可領取（含網站上沒有的{e(vs.get("line_extra", "就醫備忘卡"))}）。</p>'
                            if vs and vs.get('line_kw') else '<b>想收到更多圖解衛教？</b><p>加入雅淳醫師官方 LINE，掌握新圖卡、新文章與門診公告。</p>')
                         + '</div></a>')
            visual_html = f'<section class="block visual" id="visual">{"".join(parts)}{line_html}</section>\n'
        checks = checklist_for(t)
        check_html = ''.join(f'<label><input type="checkbox" value="{e(c)}"><span>{e(c)}</span></label>' for c in checks)
        desc = desc_of(t)
        ld = jsonld({'@context': 'https://schema.org', '@graph': [
            {'@type': 'MedicalWebPage', 'headline': t['title'], 'description': desc, 'url': SITE + path, 'inLanguage': 'zh-Hant-TW',
             'image': SITE + card_src, 'datePublished': UPDATED, 'dateModified': UPDATED, 'author': DR_PERSON,
             'publisher': {'@type': 'Organization', 'name': '梁雅淳醫師婦兒中醫衛教專欄', 'logo': SITE + '/assets/apple-touch-icon.png'},
             'about': t['tag'], 'audience': {'@type': 'PeopleAudience', 'audienceType': '成人' if th['id'] in ADULT_SYS else '家長'},
             'citation': [r['text'] for r in refs]},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': '首頁', 'item': SITE + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': th['name'], 'item': SITE + '/#' + th['id']},
                {'@type': 'ListItem', 'position': 3, 'name': t['title'], 'item': SITE + path}]}]})
        body = f'''<article class="narrow art">
<nav class="crumb" aria-label="導覽路徑"><a href="/">首頁</a>›<a href="/#{th['id']}">{e(th['name'])}</a>›<span>{tid}</span></nav>
<h1>{e(t['title'])}</h1>
<p class="sub">{e(t['subtitle'])}</p>
<div class="meta"><span class="chip">{e(th['name'])}</span><span class="chip gray">適用 {e(t['age'])}</span><span class="chip gray">約 {read_min(t)} 分鐘</span></div>
<div class="tagrow">{''.join(f'<a class="tag" href="/t/{s}">#{e(SLUG_NAME[s])}</a>' for s in topics_for(t))}</div>
<div class="actions">
  <button class="btn" type="button" data-save="{tid}">{ICON['bookmark']}<span>收藏</span></button>
  <button class="btn" type="button" data-share="{SITE}{path}">{ICON['share']}<span>分享</span></button>
  <a class="btn" href="#card">{ICON['image']}<span>衛教圖卡</span></a>
  <button class="btn" type="button" data-print>{ICON['print']}<span>列印</span></button>
</div>
<p class="focus"><small>醫師叮嚀</small>{e(t['focus'])}</p>
{('<p class="note" style="margin:-6px 0 18px">' + e(t['notice']) + '</p>') if t.get('notice') else ''}
<nav class="toc" aria-label="本文段落"><a href="#quick">重點速讀</a>{'<a href="#visual">圖解重點</a>' if (vs or ds) else ''}<a href="#detail">詳細衛教</a><a href="#tcm">中醫觀點</a><a href="#flag">何時就醫</a><a href="#card">衛教圖卡</a><a href="#refs">參考資料</a></nav>
<section class="block" id="quick"><h2><span class="tag">3 分鐘</span>重點速讀</h2><div class="prose">{prose(t['ext_reading_500'])}</div></section>
{visual_html}<section class="block" id="detail"><h2><span class="tag">深入</span>詳細衛教</h2>{secs}</section>
<section class="block" id="tcm"><h2><span class="tag">中醫</span>中醫怎麼看</h2><div class="tcm"><dl><dt>相關臟腑</dt><dd>{e(t['tcm_organ'])}</dd><dt>常見證型</dt><dd>{e(t['pattern'])}</dd></dl><div class="prose">{prose(t['tcm_view'])}</div></div></section>
<section class="block" id="flag"><div class="flag"><h2>何時應該就醫評估？</h2>{flag_html}<p class="er">{ER_ADULT if th['id'] in ADULT_SYS else ER_CHILD}</p></div></section>
<section class="block infocard" id="card"><h2><span class="tag">可存圖</span>衛教圖卡</h2>
  <img src="{card_view}" width="1080" height="1350" alt="{e(t['title'])}衛教圖卡" loading="lazy">
  <div class="row"><a class="btn pri" href="{card_src}" download="{tid}-{e(t['title'][:16])}.jpg">{ICON['image']}<span>下載圖卡</span></a><a class="btn" href="https://social-plugins.line.me/lineit/share?url={SITE}{path}" target="_blank" rel="noopener">分享到 LINE</a></div>
</section>
<section class="block noprint"><h2><span class="tag">看診用</span>看診前 30 秒小抄</h2>
  <div class="checklist" id="visit-note" data-title="{e(t['title'])}">{check_html}
    <textarea placeholder="其他想補充的觀察（例如：體溫紀錄、照片、症狀變化）" aria-label="補充觀察"></textarea>
    <textarea id="visit-out" readonly aria-label="小抄預覽" rows="6"></textarea>
    <button class="btn pri" type="button" data-copy="visit-out" data-msg="已複製，可貼到手機備忘錄">複製看診小抄</button>
  </div>
</section>
<section class="block refs" id="refs"><h2><span class="tag">可信度</span>參考資料</h2>{ref_html}
  <p class="note">本文依據上列國際指引、系統性回顧與中醫典籍整理，並以台灣臨床情境改寫為家長易讀的衛教內容；文中提及的個別研究可依關鍵字於 PubMed 查詢。最後更新：{UPDATED}。衛教內容不能取代個別診療，用藥（含中藥）請先與醫師、藥師討論。</p>
</section>
{DOCBOX}
{pn}
<h2 style="font-size:19px;margin:8px 0 12px">{'同主題延伸閱讀' if cl_ids else '同系列延伸閱讀'}</h2>
{rel_html}
</article>'''
        page = shell(f'{SEO_T.get(tid, t["title"])} - 梁雅淳醫師', desc, path, body, active='topics', head_extra=ld, og_image=card_src, og_type='article')
        open(os.path.join(OUT, 'a', f'{tid}.html'), 'w', encoding='utf-8').write(page)
        flat_index.append({'id': tid, 'title': t['title'], 'subtitle': t['subtitle'], 'age': t['age'], 'tag': t['tag'], 'kw': t['pattern'] + ' ' + t['tcm_organ']})

json.dump(card_jobs, open(os.path.join(HERE, 'card_jobs.json'), 'w'), ensure_ascii=False)

# ---------------- home ----------------
th_index = [{'id': th['id'], 'name': th['name']} for th in themes]
first = th_index[0]['id']
sys_btns = ''.join(f'<button class="sys" type="button" data-sys="{th["id"]}" aria-pressed="false"><span class="ic ic-img">{SYS_ICONS.get(th["id"], "")}</span><span><b>{e(th["name"])}</b><small>{len(th["topics"])} 篇<i>・{e(th["subtitle"])}</i></small></span></button>' for th in themes)
# no-JS fallback list (also good for crawlers)
noscript = ''.join(f'<h3>{e(th["name"])}</h3><ul>' + ''.join(f'<li><a href="/a/{t["id"]}">{e(t["title"])}</a></li>' for t in th['topics']) + '</ul>' for th in themes)
idx_json = json.dumps({'themes': th_index, 'topics': flat_index}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
total = len(flat_index)
home_ld = jsonld({'@context': 'https://schema.org', '@type': 'WebSite', 'name': '梁雅淳醫師｜婦兒中醫衛教專欄', 'url': SITE + '/',
                  'potentialAction': {'@type': 'SearchAction', 'target': SITE + '/?q={search_term_string}', 'query-input': 'required name=search_term_string'}})
home_body = f'''<div class="wrap">
<a class="vbar" href="/verify"><b>防詐提醒</b><span>近期有人冒用雅淳醫師育兒群組。加入群組、報名課程前，請先到「官方身分查證中心」核對 →</span></a>
<section class="hero">
  <p class="eyebrow">婦兒中醫衛教專欄・{total} 篇</p>
  <h1>台中中醫兒科衛教：孩子過敏、腸胃、睡眠與長高照護</h1>
  <p class="lead"><b>孩子不舒服的時候，先在這裡找到方向。</b>整理國際兒科指引與研究重點，加上中醫兒科的臨床觀點：今晚在家能做什麼、什麼情況要就醫，一篇看懂。也收錄媽媽與家人需要的<a href="/#S07">婦科</a>與<a href="/#S08">內科</a>衛教。</p>
  <div class="search" id="search"><label class="sr" for="q">搜尋衛教文章</label>{ICON['search']}<input id="q" type="search" placeholder="輸入症狀，例如：鼻塞、便秘、長高" autocomplete="off" enterkeyhint="search"></div>
  <div class="quick" aria-label="熱門搜尋"><button type="button">鼻過敏</button><button type="button">咳嗽</button><button type="button">發燒</button><button type="button">便秘</button><button type="button">長高</button><button type="button">睡眠</button><button type="button">ADHD</button><button type="button">產後</button><button type="button">月經</button><button type="button">更年期</button><button type="button">失眠</button></div>
  <a class="card doc-mini" href="/doctor" style="color:inherit;text-decoration:none"><img src="/assets/avatar.webp?v={V_AV}" width="56" height="56" alt=""><div><b>梁雅淳 醫師</b><p>台中慈濟醫院中醫兒科主任｜過敏免疫・兒童生長・脊椎側彎</p></div><span class="btn go">醫師介紹</span></a>
  <a class="card bp-promo" href="/growth"><span class="ic">🌱</span><div><b>雅淳醫師成長手帳（免費試用）</b><p>依孩子年齡看發展觀察重點、記錄生活與身高體重，回診前一鍵整理摘要。</p></div></a>
  <a class="card bp-promo" href="/adhd/"><span class="ic">🧠</span><div><b>ADHD 圖文專區</b><p>兒童、青少年、成人 ADHD，安靜型的 ADD，AuDHD 與 ASD，用圖卡一則一個主題看懂。</p></div></a>
  <a class="card bp-promo" href="/emotion/"><span class="ic">💛</span><div><b>孩子情緒與 EQ 圖文專區</b><p>情緒爆炸前中後、情緒粒度、挫折容忍度、學齡前暴怒安撫，用圖卡陪孩子練情緒。</p></div></a>
  <a class="card bp-promo" href="/sleep/"><span class="ic">🌙</span><div><b>睡眠圖文專區</b><p>寶寶夜醒、孩子打呼張口睡、夜驚、考前失眠，用圖卡看懂睡眠卡在哪。</p></div></a>
</section>
<section id="saved" hidden><div class="sec-title"><h2>我的收藏</h2></div><ul class="alist" id="saved-list"></ul></section>
<section id="topics"><div class="sec-title"><h2>依身體系統瀏覽</h2></div><div class="systems">{sys_btns}</div></section>
<section><div class="sec-title"><h2>熱門主題</h2></div><div class="tagrow">{''.join(f'<a class="tag" href="/t/{s}">#{e(n)}</a>' for s, n, _, _ in TOPICS)}</div></section>
<section><div class="listhead" id="listhead"><h2 id="listhead-title">文章</h2><span class="count" id="listhead-count"></span></div>
<ul class="alist" id="alist"><li class="empty">載入中…</li></ul>
<noscript>{noscript}</noscript></section>
<section><div class="sec-title"><h2>看診手記</h2><a href="/notes">看全部 50 篇 →</a></div>
<a class="card arow" href="/notes"><div class="t">{e(notes[0]['title'])}</div><div class="s">{e(notes[0]['insight'][:80])}…</div></a></section>
</div>
<script type="application/json" id="topic-index">{idx_json}</script>'''
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(
    shell('台中中醫兒科衛教｜兒童過敏長高腸胃照護 - 梁雅淳醫師', f'孩子鼻過敏、咳嗽、便秘、睡不好、長不高怎麼辦？台中慈濟中醫兒科主任梁雅淳醫師整理 {total} 篇國際指引與中醫觀點的居家照護重點，立即搜尋你的問題。', '/', home_body, active='home', head_extra=home_ld))

# ---------------- notes ----------------
cats = []
for n in notes:
    if n['category'] not in cats:
        cats.append(n['category'])
pills = '<button class="on" type="button" data-cat="ALL">全部（50）</button>' + ''.join(f'<button type="button" data-cat="{e(c)}">{e(c)}</button>' for c in cats)
nlist = ''.join(f'''<article class="card nt" data-cat="{e(n['category'])}" id="{n['id']}"><span class="chip">{e(n['category'])}</span><h3>{e(n['title'])}</h3>
<div class="lab">診間場景</div><p>{e(n['scene'])}</p><div class="lab">醫師觀察</div><p>{e(n['insight'])}</p><p class="take"><b>帶回家的一句話：</b>{e(n['takeaway'])}</p></article>''' for n in notes)
notes_body = f'''<div class="narrow"><section class="hero"><p class="eyebrow">看診手記・50 篇</p><h1>中醫兒科看診手記：診間裡常被問的那些事</h1><p class="lead">從真實看診情境整理出來的觀察筆記，一則一個重點。</p></section>
<div class="pills" id="note-pills" role="toolbar" aria-label="分類">{pills}</div><div class="notes">{nlist}</div></div>'''
open(os.path.join(OUT, 'notes.html'), 'w', encoding='utf-8').write(shell('中醫兒科看診手記50篇 - 梁雅淳醫師', '發燒手腳冰冷、半夜鼻塞、孩子越累越亢奮？梁雅淳醫師整理 50 則診間真實觀察，一則一個居家照護重點，點開看看你家是否也遇過。', '/notes', notes_body, active='notes'))

# ---------------- doctor ----------------
VIDS = [(v, t, d) for v, t, d in MEDIA.DAAI[:6]]
NEWS = [(t, u, src) for d, t, u, src, _ in MEDIA.NEWS[:4]]
vid_html = ''.join(f'<a class="vid" href="https://www.youtube.com/watch?v={v}" target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi_webp/{v}/hqdefault.webp" alt="" loading="lazy" width="480" height="270"><div>{e(t)}<small>大愛學漢醫・{d}</small></div></a>' for v, t, d in VIDS)
news_html = ''.join(f'<a class="lk" href="{u}" target="_blank" rel="noopener"><span class="ic" style="background:#8a6d3b">新聞</span><span><b>{e(t)}</b><small>{s}</small></span></a>' for t, u, s in NEWS)
H = {('一', '早'): ('228診', '第一院區'), ('三', '早'): ('178診', '第二院區'), ('六', '早'): ('178診', '第二院區'),
     ('四', '午'): ('228診', '第一院區'), ('二', '晚'): ('178診', '第二院區'), ('五', '晚'): ('178診', '第二院區')}
rows = ''
for sl, lab in (('早', '上午<br><small>9:00–12:00</small>'), ('午', '下午<br><small>13:30–17:00</small>'), ('晚', '夜間<br><small>17:00–21:00</small>')):
    rows += f'<tr><th>{lab}</th>' + ''.join((f'<td class="on">{H[(d, sl)][1]}<small>{H[(d, sl)][0]}</small></td>' if (d, sl) in H else '<td></td>') for d in '一二三四五六') + '</tr>'
dr_ld = jsonld({'@context': 'https://schema.org', **DR_PERSON, 'description': '台中慈濟醫院中醫部中醫兒科主任，藥師與中醫師雙專業，專長過敏免疫調節、小兒脊椎側彎與骨架調整、性早熟與青春期成長調養。'})
dr_body = f'''<div class="wrap">
<section class="dr-hero">
  <div class="dr-photo"><img src="/assets/dr-liang.webp" width="400" height="654" alt="梁雅淳醫師" fetchpriority="high"><img class="q" src="/assets/avatar.webp?v={V_AV}" width="72" height="72" alt="梁雅淳醫師Q版頭像"></div>
  <div>
    <p class="eyebrow">醫師介紹</p>
    <h1>梁雅淳醫師｜台中慈濟醫院中醫兒科</h1>
    <p class="title">台中慈濟醫院 中醫部 中醫兒科主任／主治醫師</p>
    <p class="prose" style="margin:0">藥師與中醫師雙專業，擅長中西醫整合治療、婦兒結構治療與內科調理。看診時重視把「為什麼會這樣」說清楚，讓家長回家知道怎麼照顧、什麼時候要回診。</p>
    <div class="tags"><span class="chip">過敏及免疫調節</span><span class="chip">小兒脊椎側彎・骨架調整</span><span class="chip">小兒運動傷害</span><span class="chip">性早熟</span><span class="chip">青春期成長調養・體重管理</span><span class="chip">兒童青少年皮膚調理</span><span class="chip">睡眠障礙</span><span class="chip">頭暈頭痛</span></div>
    <div class="actions"><a class="btn pri" href="{REG}" target="_blank" rel="noopener">網路掛號（醫師代碼 30226）</a><a class="btn" href="{LINE_DR}" target="_blank" rel="noopener">加入官方 LINE</a></div>
  </div>
</section>
<div class="grid2">
  <section class="card panel"><h2>學歷</h2><ul><li>中國醫藥大學 藥學系</li><li>義守大學 學士後中醫學系 醫學士</li><li>國防醫學院 藥學研究所 臨床藥學組 碩士</li></ul>
  <h2 style="margin-top:16px">經歷</h2><ul><li>台中慈濟醫院 中醫部 實習醫師、住院醫師</li><li>現任 台中慈濟醫院 中醫部 中醫兒科主任／主治醫師</li></ul>
  <h2 style="margin-top:16px">學會</h2><ul><li>台灣中醫兒童暨青少年科醫學會</li><li>中醫兒科醫學會</li><li>台灣中醫皮膚科醫學會</li></ul></section>
  <section class="card panel"><h2>門診時間</h2>
  <div style="overflow-x:auto"><table class="hours"><thead><tr><th></th><th>一</th><th>二</th><th>三</th><th>四</th><th>五</th><th>六</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="note">台中慈濟醫院（台中市潭子區豐興路一段 66 號）。門診時間可能因休診、代診或院區調整而異動，請以<a href="{REG}" target="_blank" rel="noopener">醫院網路掛號系統</a>公告為準。</p></section>
</div>
<div class="sec-title"><h2>追蹤雅淳醫師</h2><a href="/verify">官方身分查證 →</a></div>
<div class="links">
  <a class="lk" href="https://www.facebook.com/dr.lyc/" target="_blank" rel="noopener"><span class="ic" style="background:#1877F2">FB</span><span><b>雅淳醫師</b><small>Facebook 粉絲專頁</small></span></a>
  <a class="lk" href="https://www.threads.com/@kids_health_tcm" target="_blank" rel="noopener"><span class="ic" style="background:#111">@</span><span><b>@kids_health_tcm</b><small>Threads・每天的育兒共感短文</small></span></a>
  <a class="lk" href="https://www.instagram.com/kids_health_tcm" target="_blank" rel="noopener"><span class="ic" style="background:linear-gradient(45deg,#f09433,#dc2743,#bc1888)">IG</span><span><b>kids_health_tcm</b><small>Instagram</small></span></a>
  <a class="lk" href="{LINE_DR}" target="_blank" rel="noopener"><span class="ic" style="background:#06C755">LINE</span><span><b>雅淳醫師官方 LINE</b><small>掛號連結、最新文章與門診公告</small></span></a>
  <a class="lk" href="{LINE_BOT}" target="_blank" rel="noopener"><span class="ic" style="background:#06C755">AI</span><span><b>LINE 衛教小幫手</b><small>查詢本專欄衛教內容</small></span></a>
  <a class="lk" href="https://taichung.tzuchi.com.tw/index.php/dan-wei-jie-shao/2023-08-01-07-33-11/liang-ya-chun-yi-shi" target="_blank" rel="noopener"><span class="ic" style="background:#3A6356">院</span><span><b>台中慈濟醫院・醫師介紹頁</b><small>醫院官網</small></span></a>
</div>
<div class="sec-title"><h2>相關網站</h2></div>
<div class="links">
  <a class="lk" href="https://chen.ialdsm.com/" target="_blank" rel="noopener"><span class="ic" style="background:#3F5E7A">陳</span><span><b>陳相如中醫師｜中醫傷科・運動照護</b><small>台中慈濟醫院中醫部傷科門診、動作解碼與水墨衛教影音</small></span></a>
  <a class="lk" href="https://ialdsm.com/" target="_blank" rel="noopener"><span class="ic" style="background:#8a6d3b">協</span><span><b>國際全齡發展與運動醫學協會</b><small>全齡發展與運動醫學的推廣與交流</small></span></a>
</div>
<div class="sec-title"><h2>大愛電視《大愛學漢醫》節目</h2><a href="/media#daai">全部 {len(MEDIA.DAAI)} 集 →</a></div>
<div class="vids">{vid_html}</div>
<div class="sec-title"><h2>新聞報導</h2><a href="/media">媒體報導與影音總覽 →</a></div>
<div class="links">{news_html}</div>
</div>'''
open(os.path.join(OUT, 'doctor.html'), 'w', encoding='utf-8').write(shell('台中慈濟中醫兒科主任 門診時間與掛號 - 梁雅淳醫師', '想找台中中醫兒科？梁雅淳醫師專長兒童過敏、脊椎側彎、性早熟與青春期長高調理。查看最新門診時間，線上掛號或加入官方 LINE 諮詢。', '/doctor', dr_body, active='doctor', head_extra=dr_ld, og_image='/assets/dr-liang.webp', og_type='profile'))

# ---------------- media ----------------
def _ymd(d):
    y, m, dd = d.split('-')
    return f'{y}.{m}.{dd}'
m_news = ''.join(f'<a class="lk" href="{u}" target="_blank" rel="noopener"><span class="ic" style="background:#8a6d3b">新聞</span><span><b>{e(t)}</b><small>{e(src)}・{_ymd(d)}｜{e(sm)}</small></span></a>' for d, t, u, src, sm in MEDIA.NEWS)
m_daai = ''.join(f'<a class="vid" href="https://www.youtube.com/watch?v={v}" target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" loading="lazy" width="480" height="270"><div>{e(t)}<small>大愛學漢醫・{_ymd(d)}</small></div></a>' for v, t, d in MEDIA.DAAI)
m_shorts = ''.join(f'<a class="vid" href="https://www.youtube.com/shorts/{v}" target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" loading="lazy" width="480" height="270"><div>{e(t)}<small>YouTube 短片</small></div></a>' for v, t in MEDIA.SHORTS)
m_events = ''.join(f'<a class="lk" href="{u}" target="_blank" rel="noopener"><span class="ic" style="background:#3A6356">慈</span><span><b>{e(t)}</b><small>{e(src)}・{_ymd(d)}｜{e(sm)}</small></span></a>' for d, t, u, src, sm in MEDIA.EVENTS)
media_body = f"""<div class="wrap">
<section class="hero"><p class="eyebrow">媒體報導・影音・慈濟活動</p><h1>梁雅淳醫師的媒體報導與衛教影音</h1>
<p class="lead">整理梁醫師在大愛電視、台中慈濟醫院與個人頻道的新聞報導、節目與衛教短片，以及參與慈濟志工、社區與院內活動的紀錄。每一則都連到原始出處，點開就能看。</p>
<div class="pills" role="navigation" aria-label="跳到分類"><a class="chip" href="#news">新聞報導（{len(MEDIA.NEWS)}）</a><a class="chip" href="#daai">大愛學漢醫（{len(MEDIA.DAAI)}）</a><a class="chip" href="#shorts">衛教短片（{len(MEDIA.SHORTS)}）</a><a class="chip" href="#events">慈濟活動（{len(MEDIA.EVENTS)}）</a></div></section>
<div class="sec-title" id="news"><h2>新聞報導</h2></div>
<div class="links">{m_news}</div>
<div class="sec-title" id="daai"><h2>大愛電視《大愛學漢醫》節目</h2><a href="https://www.youtube.com/results?search_query=%E6%A2%81%E9%9B%85%E6%B7%B3+%E5%A4%A7%E6%84%9B%E5%AD%B8%E6%BC%A2%E9%86%AB" target="_blank" rel="noopener">在 YouTube 搜尋 →</a></div>
<p class="msub" style="color:var(--muted);margin:-6px 0 12px;font-size:14px">每集約 11 分鐘，兒童保健與婦科兩個系列，含居家穴位按摩與動作示範。</p>
<div class="vids">{m_daai}</div>
<div class="sec-title" id="shorts"><h2>雅淳醫師衛教短片</h2><a href="{MEDIA.CHANNEL}" target="_blank" rel="noopener">前往 YouTube 頻道 →</a></div>
<p class="msub" style="color:var(--muted);margin:-6px 0 12px;font-size:14px">一分鐘內的居家照護小技巧：推拿、食療、睡眠與專注力。</p>
<div class="vids">{m_shorts}</div>
<div class="sec-title" id="events"><h2>慈濟活動與院區紀事</h2></div>
<div class="links">{m_events}</div>
<p class="note" style="margin-top:18px">影片與報導內容版權屬原發布單位；本頁僅提供連結。媒體採訪或講座邀約，請透過<a href="{LINE_DR}" target="_blank" rel="noopener">雅淳醫師官方 LINE</a>聯繫。</p>
{DOCBOX}
</div>"""
media_ld = jsonld({'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': '梁雅淳醫師媒體報導與衛教影音', 'url': SITE + '/media', 'about': DR_PERSON,
                   'hasPart': [{'@type': 'NewsArticle', 'headline': t, 'url': u, 'datePublished': d} for d, t, u, _, _ in MEDIA.NEWS]
                   + [{'@type': 'VideoObject', 'name': t, 'url': f'https://www.youtube.com/watch?v={v}', 'uploadDate': d, 'thumbnailUrl': f'https://i.ytimg.com/vi/{v}/hqdefault.jpg', 'description': f'大愛學漢醫：{t}（主講：梁雅淳醫師）'} for v, t, d in MEDIA.DAAI]})
open(os.path.join(OUT, 'media.html'), 'w', encoding='utf-8').write(shell('媒體報導與衛教影音 - 梁雅淳醫師', '大愛新聞、大愛學漢醫節目、台中慈濟醫院報導與慈濟活動紀錄一次看。兒童過敏、睡眠、腸胃、婦科保養影片，點開立即觀看。', '/media', media_body, active='doctor', head_extra=media_ld))

# ---------------- growth tool ----------------
art_titles = {x['id']: x['title'] for x in flat_index}
gr_body = f'''<div class="wrap">
<section class="hero" style="padding-bottom:4px"><p class="eyebrow">免費試用版・資料只存在你的裝置</p><h1>雅淳醫師成長手帳：兒童發展觀察與成長紀錄</h1>
<p class="lead">梁雅淳醫師為家長設計的成長觀察工具：依孩子年齡看「觀察什麼、在家怎麼陪」，記下生活與身高體重，回診前一鍵整理成摘要。不是測驗，也不是診斷。</p></section>
<div id="bp-app"><noscript><p class="empty">這個工具需要開啟 JavaScript。</p></noscript></div>
</div>
<script type="application/json" id="bp-articles">{json.dumps(art_titles, ensure_ascii=False)}</script>
<script src="/assets/blueprint.js?v={V_BP}" defer></script>
<script src="/assets/growth-curve.js?v={V_GC}" defer></script>'''
open(os.path.join(OUT, 'growth.html'), 'w', encoding='utf-8').write(shell('兒童發展觀察與成長紀錄工具 - 雅淳醫師成長手帳', '孩子幾個月該會什麼？依年齡看發展觀察重點與在家互動點子，記錄身高體重與生活變化，回診前一鍵整理摘要。免費使用，立即開始記錄。', '/growth', gr_body, active='growth'))

# ---------------- topic pages & QR cards ----------------
os.makedirs(os.path.join(OUT, 't'), exist_ok=True)
topic_members = {s: [] for s, _, _, _ in TOPICS}
for th0, t0 in all_topics:
    for s0 in topics_for(t0):
        topic_members[s0].append(t0)
for slug, name, _, tdesc in TOPICS:
    mem = topic_members[slug]
    url = f'{SITE}/t/{slug}'
    items = ''.join(f'<li><a class="arow" href="/a/{x["id"]}"><div class="t">{e(x["title"])}</div><div class="s">{e(x["subtitle"])}</div></a></li>' for x in mem)
    others = ''.join(f'<a class="tag" href="/t/{s2}">#{e(n2)}</a>' for s2, n2, _, _ in TOPICS if s2 != slug)
    body = f'''<div class="narrow">
<nav class="crumb" aria-label="導覽路徑"><a href="/">首頁</a>›<span>主題</span></nav>
<section class="hero" style="padding-top:8px"><p class="eyebrow">主題整理・{len(mem)} 篇</p><h1>{e(name)}：家長衛教文章整理</h1><p class="lead">{e(tdesc)}</p></section>
<div class="card qrbox"><div>{qr_svg(url, 132)}</div><div><b>門診帶回家看</b><p>用手機掃描，就能隨時打開這個主題的所有文章。可以截圖存起來，或分享給家人。</p><button class="btn" type="button" data-share="{url}">分享這個主題</button></div></div>
<ul class="alist" style="margin-top:16px">{items}</ul>
<div class="sec-title"><h2>其他主題</h2></div><div class="tagrow">{others}</div>
{DOCBOX}
</div>'''
    ld = jsonld({'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'{name}衛教文章', 'url': url,
                 'hasPart': [{'@type': 'MedicalWebPage', 'name': x['title'], 'url': f'{SITE}/a/{x["id"]}'} for x in mem]})
    open(os.path.join(OUT, 't', f'{slug}.html'), 'w', encoding='utf-8').write(
        shell(f'{name}衛教文章整理（{len(mem)}篇） - 梁雅淳醫師', f'{tdesc}梁雅淳醫師整理 {len(mem)} 篇{name}相關衛教，掃描或點開就能看。', f'/t/{slug}', body, active='topics', head_extra=ld))
# printable QR sheet for the clinic (not indexed)
qcards = ''.join(f'''<div class="qcard">{qr_svg(f"{SITE}/t/{slug}", 120)}<div><b>{e(name)}</b><small>{len(topic_members[slug])} 篇衛教文章</small><span>liang.ialdsm.com/t/{slug}</span></div></div>''' for slug, name, _, _ in TOPICS)
qcards += f'''<div class="qcard">{qr_svg(f"{SITE}/growth", 120)}<div><b>雅淳醫師成長手帳</b><small>兒童發展觀察與成長紀錄（免費）</small><span>liang.ialdsm.com/growth</span></div></div>'''
qbody = f'''<div class="wrap qrsheet"><section class="hero noprint"><p class="eyebrow">門診用</p><h1>主題 QR 卡列印頁</h1><p class="lead">每個主題一張 QR 卡，門診時給家長掃描，回家就能看同類文章。按「列印」用 A4 印出後裁切，或截圖傳給家長。</p><button class="btn pri" type="button" data-print>列印 QR 卡</button></section>
<div class="qgrid">{qcards}</div><p class="qfoot">梁雅淳醫師｜台中慈濟醫院中醫兒科　婦兒中醫衛教專欄 liang.ialdsm.com</p></div>'''
open(os.path.join(OUT, 'qr.html'), 'w', encoding='utf-8').write(shell('主題 QR 卡列印頁 - 梁雅淳醫師', '門診用主題 QR 卡。', '/qr', qbody, head_extra='<meta name="robots" content="noindex">'))

# ---------------- 圖文專區（社群「已發」圖卡；與兒科文章分開） ----------------
# 每個專區一個資料夾：/<dir>/ 首頁 + /<dir>/<slug> 單則頁；圖檔 /cards/<dir>/<slug>-<序號>.webp
from adhd_sets import SERIES as ADHD_SERIES
from zones import ZONES as EXTRA_ZONES
ADHD_NOTE = ('圖卡描述的狀況很多人都會遇到，單一表現不代表 ADHD，也不能用來自我診斷。'
             '若這些困擾長期影響工作、生活、情緒或關係，建議到身心科（精神科）由專業評估；'
             '已在治療的人，用藥與治療調整請和主治醫師討論。')
ZONE_LIST = [{
    'dir': 'adhd', 'name': 'ADHD 圖文專區', 'about': 'ADHD', 'series': ADHD_SERIES, 'note': ADHD_NOTE,
    'h1': 'ADHD 圖文專區：用圖卡看懂大腦卡在哪裡',
    'lead': '梁雅淳醫師在社群分享的 ADHD 系列圖卡，依主題整理在這裡。每一則都附文字重點，可以直接看、存圖，或分享給需要的人。',
    'line': '想收到下一則 ADHD 圖卡？',
    'title': 'ADHD圖卡整理｜兒童・青少年・成人 - 梁雅淳醫師',
    'desc': '兒童、青少年、成人 ADHD、注意力不足型 ADD、AuDHD 與 ASD 的啟動、情緒、社交、感覺敏感、寫作業與親師溝通，梁雅淳醫師整理 {n} 則圖卡與文字重點，點開找到卡住的地方。',
}] + EXTRA_ZONES
zone_urls = []


def build_zone(z):
    d, zname, series, note = z['dir'], z['name'], z['series'], z['note']
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
    zone_urls.append(f'/{d}/')
    for ser in series:
        posts = ser['posts']
        for i, p in enumerate(posts):
            slug, path = p['slug'], f'/{d}/{p["slug"]}'
            w, h = p.get('w', 1080), p.get('h', 1350)
            sizes = p.get('sizes', {})
            def wh(k):
                return sizes.get(k, (w, h))
            figs = ''.join(
                f'<figure class="vcard"><a href="/cards/{d}/{slug}-{k}.webp" target="_blank" rel="noopener" aria-label="放大看：{e(c["title"])}">'
                f'<img src="/cards/{d}/{slug}-{k}.webp" width="{wh(k)[0]}" height="{wh(k)[1]}" style="aspect-ratio:{wh(k)[0]}/{wh(k)[1]}" alt="{e(c["title"])}圖卡：{e(c["points"][0])}" loading="{"eager" if k == 1 else "lazy"}" decoding="async"></a>'
                f'<figcaption><b>{k}. {e(c["title"])}</b><ul>' + ''.join(f'<li>{e(x)}</li>' for x in c['points']) + '</ul></figcaption></figure>'
                for k, c in enumerate(p['cards'], 1))
            toc = ''.join(f'<li>{e(c["title"])}</li>' for c in p['cards'])
            prev_p = posts[i - 1] if i > 0 else None
            next_p = posts[i + 1] if i + 1 < len(posts) else None
            pn = '<nav class="pn" aria-label="上下篇">' + (f'<a href="/{d}/{prev_p["slug"]}"><small>← 上一則</small>{e(prev_p["title"])}</a>' if prev_p else '<span></span>') + (f'<a class="nx" href="/{d}/{next_p["slug"]}"><small>下一則 →</small>{e(next_p["title"])}</a>' if next_p else '<span></span>') + '</nav>'
            others = ''.join(f'<li><a class="arow" href="/{d}/{x["slug"]}"><div class="t">{e(x["title"])}</div><div class="s">{len(x["cards"])} 張圖卡・{e(x["topic"])}</div></a></li>' for x in posts if x is not p)
            desc = re.sub(r'\s+', '', p['lead'])
            desc = (desc[:60].rstrip('，、：；') + '…' if len(desc) > 62 else desc) + '點開看完整圖解。'
            ld = jsonld({'@context': 'https://schema.org', '@graph': [
                {'@type': 'MedicalWebPage', 'headline': p['title'], 'description': desc, 'url': SITE + path, 'inLanguage': 'zh-Hant-TW',
                 'image': [f'{SITE}/cards/{d}/{slug}-{k}.webp' for k in range(1, len(p['cards']) + 1)],
                 'datePublished': p['date'], 'dateModified': p['date'], 'author': DR_PERSON,
                 'publisher': {'@type': 'Organization', 'name': '梁雅淳醫師婦兒中醫衛教專欄', 'logo': SITE + '/assets/apple-touch-icon.png'},
                 'about': ser.get('about', z['about']), 'audience': {'@type': 'PeopleAudience', 'audienceType': ser['audience']}},
                {'@type': 'BreadcrumbList', 'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': '首頁', 'item': SITE + '/'},
                    {'@type': 'ListItem', 'position': 2, 'name': zname, 'item': f'{SITE}/{d}/'},
                    {'@type': 'ListItem', 'position': 3, 'name': p['title'], 'item': SITE + path}]}]})
            pnote = ser.get('note', note)
            body = f"""<article class="narrow art">
<nav class="crumb" aria-label="導覽路徑"><a href="/">首頁</a>›<a href="/{d}/">{e(zname)}</a>›<a href="/{d}/#{ser['id']}">{e(ser['short'])}</a>›<span>{i + 1}</span></nav>
<h1>{e(p['title'])}</h1>
<div class="meta"><span class="chip">{e(ser['name'])} {i + 1}</span><span class="chip gray">{len(p['cards'])} 張圖卡</span><span class="chip gray">{p['date'].replace('-', '/')}</span></div>
<div class="actions">
  <button class="btn" type="button" data-share="{SITE}{path}">{ICON['share']}<span>分享</span></button>
  <a class="btn" href="https://social-plugins.line.me/lineit/share?url={SITE}{path}" target="_blank" rel="noopener">分享到 LINE</a>
</div>
<p class="focus"><small>這一則在說</small>{e(p['lead'])}</p>
<section class="block"><h2><span class="tag">目錄</span>這組圖卡的重點</h2><ol class="prose">{toc}</ol></section>
<section class="block visual" id="visual"><h2><span class="tag">圖解</span>{len(p['cards'])} 張圖卡一次看</h2><p class="note">點圖可放大，也可以長按存到手機。</p><div class="vgrid">{figs}</div>
<a class="card vline" href="{LINE_DR}" target="_blank" rel="noopener"><span class="ic">LINE</span><div><b>{e(z['line'])}</b><p>加入雅淳醫師官方 LINE，掌握新圖卡、新文章與門診公告。</p></div></a></section>
<section class="block"><div class="flag"><h2>看圖卡之前，先知道這件事</h2><p>{e(pnote)}</p></div></section>
{DOCBOX}
{pn}
<h2 style="font-size:19px;margin:8px 0 12px">{e(ser['name'])}其他主題</h2>
<ul class="alist">{others}</ul>
</article>"""
            open(os.path.join(OUT, d, f'{slug}.html'), 'w', encoding='utf-8').write(
                shell(f'{p["seo"]} - 梁雅淳醫師', desc, path, body, head_extra=ld, og_image=f'/cards/{d}/{slug}-1.webp', og_type='article'))
            zone_urls.append(path)
    hub_secs = ''
    for ser in series:
        items = ''.join(f"""<li><a class="arow" href="/{d}/{p['slug']}" style="display:flex;gap:12px;align-items:center"><img src="/cards/{d}/{p['slug']}-1.webp" width="72" height="90" alt="" loading="lazy" style="flex:none;width:72px;height:90px;object-fit:cover;border-radius:8px"><div><div class="t">{k}. {e(p['title'])}</div><div class="s">{len(p['cards'])} 張圖卡・{p['date'].replace('-', '/')}</div></div></a></li>""" for k, p in enumerate(ser['posts'], 1))
        hub_secs += f'<section id="{ser["id"]}"><div class="sec-title"><h2>{e(ser["name"])}（{len(ser["posts"])} 則）</h2></div><p class="note">{e(ser["intro"])}</p><ul class="alist">{items}</ul></section>'
    n = sum(len(s['posts']) for s in series)
    jump = ''
    if len(series) > 2:
        jump = '<p class="note" style="margin-bottom:14px">' + '・'.join(f'<a href="#{s["id"]}">{e(s["short"])}</a>' for s in series) + '</p>'
    hub_body = f"""<div class="narrow">
<nav class="crumb" aria-label="導覽路徑"><a href="/">首頁</a>›<span>{e(zname)}</span></nav>
<section class="hero" style="padding-top:8px"><p class="eyebrow">{e(zname)}・{n} 則</p><h1>{e(z['h1'])}</h1>
<p class="lead">{e(z['lead'])}</p></section>
<div class="flag" style="margin-bottom:18px"><p>{e(note)}</p></div>
{jump}
{hub_secs}
{DOCBOX}
</div>"""
    hub_ld = jsonld({'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': zname, 'url': f'{SITE}/{d}/',
                     'hasPart': [{'@type': 'MedicalWebPage', 'name': p['title'], 'url': f'{SITE}/{d}/{p["slug"]}'} for s in series for p in s['posts']]})
    open(os.path.join(OUT, d, 'index.html'), 'w', encoding='utf-8').write(
        shell(z['title'], z['desc'].format(n=n), f'/{d}/', hub_body, head_extra=hub_ld, og_image=f'/cards/{d}/{series[0]["posts"][0]["slug"]}-1.webp'))


for _z in ZONE_LIST:
    build_zone(_z)

# ---------------- redirects for merged articles ----------------
_rd = json.load(open(os.path.join(HERE, 'merged_redirects.json')))
# ADHD 專區下架的頁面導到同主題頁（kid-11 0818 青春期大腦操作手冊與 kid-10 重複，2026-12-07 陳醫師決定拿掉）
ADHD_REMOVED = {'kid-11': 'kid-10'}
open(os.path.join(OUT, '_redirects'), 'w').write(''.join(f'/a/{a} /a/{b} 301\n/a/{a}.html /a/{b} 301\n' for a, b in _rd.items()) + ''.join(f'/adhd/{a} /adhd/{b} 301\n/adhd/{a}.html /adhd/{b} 301\n' for a, b in ADHD_REMOVED.items()))
for a in _rd:
    for f in (os.path.join(OUT, 'a', a + '.html'), os.path.join(OUT, 'cards', a + '.jpg')):
        if os.path.exists(f):
            os.remove(f)

# ---------------- 官方身分查證中心 /verify ----------------
# 官方育兒群組資料：拿到梁醫師確認的正式資訊後填入；None 時頁面顯示「以官方 LINE 公告為準」
VERIFY_GROUP = {'name': '雙執照中醫媽咪｜結構×神經×發育・安心育兒避風港', 'url': 'https://reurl.cc/mzWdXW'}
YT_CH = 'https://www.youtube.com/channel/UCVB7AiJIsFHC0nxxF2DYEmw'
V_STYLE = '''<style>
.vtop{background:#FFF4E5;border:1px solid #F1D3A8;border-radius:var(--r);padding:16px 18px;margin:4px 0 18px}
.vtop p{margin:0;color:#7A4A12;font-size:16px;line-height:1.7}.vtop p+p{margin-top:6px}
.vtop a{color:#9A3412;font-weight:700}
.vnav{display:grid;gap:10px;margin:0 0 8px}
@media (min-width:760px){.vnav{grid-template-columns:1fr 1fr}}
.vnav a{display:flex;gap:12px;align-items:center;padding:14px;background:#fff;border:1px solid var(--line);border-radius:14px;color:var(--ink)}
.vnav a:hover{border-color:var(--green);text-decoration:none}
.vnav .n{width:34px;height:34px;border-radius:50%;background:var(--green-l);color:var(--green-d);display:grid;place-items:center;font-weight:700;flex:none}
.vnav a.rep .n{background:var(--red-l);color:var(--red-d)}
.vnav b{display:block;font-size:15.5px;line-height:1.4}.vnav small{display:block;color:var(--muted);font-size:13px;line-height:1.45}
.vsec{padding:18px;margin-top:14px;scroll-margin-top:76px}
.vsec h2{font-size:20px;margin-bottom:10px}
.vsec p{margin:0 0 10px}.vsec ul{margin:0 0 10px;padding-left:20px}.vsec li{margin:3px 0}
.vkv{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0 0 12px;font-size:15.5px}
.vkv dt{color:var(--muted)}.vkv dd{margin:0;font-weight:600;word-break:break-all}
.vtip{background:var(--soft);border-radius:12px;padding:10px 14px;font-size:14.5px;color:var(--ink2)}
.v165{text-align:center;padding:22px 18px;margin-top:18px;background:var(--red-l);border:1px solid #F2DCD4;border-radius:var(--r)}
.v165 p{margin:0 0 8px;color:#6B3A2A;font-size:16.5px;font-weight:600}
.v165 .btn{margin:4px}
</style>'''
_vg = f'''<dl class="vkv"><dt>正式名稱</dt><dd>{e(VERIFY_GROUP["name"])}</dd><dt>入群網址</dt><dd><a href="{VERIFY_GROUP["url"]}" target="_blank" rel="noopener">{VERIFY_GROUP["url"].replace("https://", "")}</a></dd><dt>入群問題</dt><dd>孩子幾歲、想了解什麼問題</dd><dt>管理員</dt><dd>梁雅淳醫師本人</dd></dl>
<div class="row" style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px"><a class="btn pri" href="{VERIFY_GROUP["url"]}" target="_blank" rel="noopener">由官方網址加入育兒群組</a></div>
<p class="vtip"><b>辨認管理員：</b>群組管理員只有梁醫師本人，名稱旁有<b>皇冠符號</b>。沒有皇冠符號、自稱梁醫師或管理員的帳號，都是假冒的。</p>'''
verify_body = f'''<div class="narrow">
<nav class="crumb" aria-label="導覽路徑"><a href="/">首頁</a>›<span>官方身分查證</span></nav>
<section class="hero" style="padding-top:8px"><p class="eyebrow">防詐騙・官方資訊核對</p><h1>梁雅淳醫師｜官方身分查證中心</h1>
<p class="lead">請由此確認官方帳號及活動資訊。近期有不明人士冒用雅淳醫師的育兒群組名義，加入群組、報名課程或付款前，請先在這裡核對。</p></section>
<div class="vtop"><p><b>梁醫師不會邀請您參與任何投資理財活動。</b></p><p>如疑似遭遇詐騙，請撥打 <a href="tel:165">165</a> 反詐騙諮詢專線。</p></div>
<nav class="vnav" aria-label="查證項目">
  <a href="#group"><span class="n">1</span><span><b>確認官方育兒群組</b><small>正式群組名稱、入群方式及管理員資訊</small></span></a>
  <a href="#line"><span class="n">2</span><span><b>確認官方 LINE</b><small>正式 LINE ID 及聯絡入口</small></span></a>
  <a href="#social"><span class="n">3</span><span><b>確認官方社群帳號</b><small>Facebook、Threads、IG、YouTube</small></span></a>
  <a href="#events"><span class="n">4</span><span><b>確認正式課程與活動</b><small>核對活動名稱、報名及付款管道</small></span></a>
  <a class="rep" href="#report"><span class="n">!</span><span><b>回報疑似冒名詐騙</b><small>透過官方 LINE 提供可疑訊息截圖</small></span></a>
</nav>
<section class="card vsec" id="group"><h2>1. 確認官方育兒群組</h2>
{_vg}
<p>在群組裡遇到下列情況，請先停下來，私訊官方 LINE 確認：</p>
<ul><li>有人以「梁醫師」「助理」「管理員」名義私訊您，但沒有皇冠符號</li><li>要求您加入其他 LINE 帳號、群組，或下載 App</li><li>推薦投資、理財、代操、高報酬方案</li><li>要求轉帳、提供帳戶或信用卡資料</li></ul>
<p class="vtip">群組名稱和頭像都可以被複製，名稱看起來一樣，不代表是官方群組。請只從上方官方網址加入。</p>
</section>
<section class="card vsec" id="line"><h2>2. 確認官方 LINE</h2>
<dl class="vkv"><dt>帳號名稱</dt><dd>梁雅淳中醫師</dd><dt>LINE ID</dt><dd>@ftf2780r</dd><dt>加入連結</dt><dd><a href="{LINE_DR}" target="_blank" rel="noopener">{LINE_DR.replace("https://", "")}</a></dd></dl>
<div class="row" style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px"><a class="btn pri" href="{LINE_DR}" target="_blank" rel="noopener">加入雅淳醫師官方 LINE</a><a class="btn" href="{LINE_BOT}" target="_blank" rel="noopener">LINE 衛教小幫手</a></div>
<p class="vtip">搜尋 LINE ID 時，請逐字核對「@ftf2780r」。帳號名稱可以被模仿，ID 不會重複。LINE 衛教小幫手只用來查詢本站衛教內容。</p>
</section>
<section class="card vsec" id="social"><h2>3. 確認官方社群帳號</h2>
<p>雅淳醫師的官方社群只有以下帳號，請比對網址是否完全相同：</p>
<div class="links" style="margin-bottom:12px">
  <a class="lk" href="https://www.facebook.com/dr.lyc/" target="_blank" rel="noopener"><span class="ic" style="background:#1877F2">FB</span><span><b>雅淳醫師</b><small>facebook.com/dr.lyc</small></span></a>
  <a class="lk" href="https://www.threads.com/@kids_health_tcm" target="_blank" rel="noopener"><span class="ic" style="background:#111">@</span><span><b>@kids_health_tcm</b><small>Threads</small></span></a>
  <a class="lk" href="https://www.instagram.com/kids_health_tcm" target="_blank" rel="noopener"><span class="ic" style="background:linear-gradient(45deg,#f09433,#dc2743,#bc1888)">IG</span><span><b>kids_health_tcm</b><small>Instagram</small></span></a>
  <a class="lk" href="{YT_CH}" target="_blank" rel="noopener"><span class="ic" style="background:#FF0000">▶</span><span><b>雅淳醫師衛教短片</b><small>YouTube 頻道</small></span></a>
</div>
<p class="vtip">冒名帳號常用相似的名稱，例如多一個底線、點或數字。不在上方清單裡的帳號，都不是雅淳醫師的官方帳號。</p>
</section>
<section class="card vsec" id="events"><h2>4. 確認正式課程與活動</h2>
<p class="vtop" style="margin:0 0 12px"><b>目前沒有任何公開報名的課程，也沒有任何付款管道。</b>凡是以雅淳醫師名義要求報名付費、轉帳或提供付款資料，都不是官方活動。</p>
<p>日後若有正式課程或活動，只會透過<b>本網站、官方 LINE 及上方的官方社群帳號</b>公告。看到相關訊息時，請先私訊官方 LINE 核對活動名稱與報名網址。</p>
<p>門診看診請使用<a href="{REG}" target="_blank" rel="noopener">台中慈濟醫院網路掛號系統</a>，門診時間見<a href="/doctor">醫師介紹與門診</a>。</p>
</section>
<section class="card vsec" id="report"><h2>回報疑似冒名詐騙</h2>
<p>如果您看到冒用雅淳醫師名義的帳號、群組或訊息，請透過官方 LINE 提供：</p>
<ul><li>可疑訊息截圖</li><li>對方的帳號名稱或 ID、群組名稱</li><li>收到訊息的時間</li></ul>
<a class="btn pri" href="{LINE_DR}" target="_blank" rel="noopener">透過官方 LINE 回報</a>
</section>
<div class="v165"><p>梁醫師不會邀請您參與任何投資理財活動。<br>如疑似遭遇詐騙，請撥打 165。</p><a class="btn pri" href="tel:165">撥打 165 反詐騙專線</a><a class="btn" href="https://165.npa.gov.tw/" target="_blank" rel="noopener">165 全民防騙網</a></div>
{DOCBOX}
</div>'''
verify_ld = jsonld({'@context': 'https://schema.org', '@type': 'WebPage', 'name': '梁雅淳醫師官方身分查證中心', 'url': SITE + '/verify', 'about': DR_PERSON})
open(os.path.join(OUT, 'verify.html'), 'w', encoding='utf-8').write(shell(
    '官方帳號查證・防詐騙 - 梁雅淳醫師', '梁雅淳醫師官方育兒群組、LINE、Facebook、Threads、IG、YouTube 查證。目前沒有公開收費課程，梁醫師不會邀請您投資理財，疑似詐騙請撥 165，加入前先來核對。',
    '/verify', verify_body, active='doctor', head_extra=verify_ld + V_STYLE))

# ---------------- 404, sitemap, robots ----------------
open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(shell('找不到頁面｜梁雅淳醫師婦兒中醫衛教', '找不到這個頁面。', '/404', '<div class="narrow"><section class="hero"><h1>找不到這個頁面</h1><p class="lead">網址可能已更新。可以回首頁用搜尋找文章。</p><a class="btn pri" href="/">回首頁</a></section></div>'))
urls = [('/', '1.0'), ('/doctor', '0.8'), ('/growth', '0.8'), ('/notes', '0.7'), ('/media', '0.7'), ('/verify', '0.8')] + [(f'/t/{s}', '0.7') for s, _, _, _ in TOPICS] + [(f'/a/{x["id"]}', '0.6') for x in flat_index] + [(u, '0.7' if u.endswith('/') else '0.6') for u in zone_urls]
open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{UPDATED}</lastmod><priority>{p}</priority></url>\n' for u, p in urls) + '</urlset>\n')
open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
print('pages', len(flat_index), 'notes', len(notes))
