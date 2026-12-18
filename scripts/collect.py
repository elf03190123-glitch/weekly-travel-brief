"""주간 트래블 브리프 기사 수집기 (LLM 없이 동작).

대부분의 RSS는 최근 1~4일치만 보여 주므로, 매일 실행해 data/inbox/ 에 쌓아 두고
주간 발행 때 그 주 기간만 잘라 후보 목록을 만든다.

사용 (프로젝트 폴더에서):
  python -I scripts/collect.py                       # 수집만 (매일 실행)
  python -I scripts/collect.py --window 2026-11-09T10:00 2026-11-16T10:00 --label 2026-W46
                                                      # 수집 + 기간 후보 목록 → runs/<label>/
결과:
  data/inbox/items.jsonl   누적 기사(링크 기준 중복 제거)
  data/inbox/health.jsonl  실행별 소스 상태
  runs/<label>/candidates.md / candidates.json / fx.json / ccsi.json / outbound.json
"""
import argparse, datetime as dt, email.utils, html, json, os, re, sys, time, urllib.parse, urllib.request

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX = os.path.join(ROOT, 'data', 'inbox')
KST = dt.timezone(dt.timedelta(hours=9))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) WeeklyBriefCollector/2.0'}

# (이름, URL, 종류, 메모)  종류: rss / gtn
SOURCES = [
    ('트래블데일리', 'https://www.traveldaily.co.kr/rss/allArticle.xml', 'rss', '약 4일치'),
    ('여행신문', 'https://www.traveltimes.co.kr/rss/allArticle.xml', 'rss', '약 9일치'),
    ('트래비', 'https://www.travie.com/rss/allArticle.xml', 'rss', '약 3주치'),
    ('디스커버리뉴스', 'https://www.discoverynews.kr/rss/allArticle.xml', 'rss', '약 1일치 · 지자체 기사 혼재'),
    ('TTL뉴스', 'https://www.ttlnews.com/rss/allArticle.xml', 'rss', '약 1일치'),
    ('인사이트코리아', 'https://www.insightkorea.co.kr/rss/allArticle.xml', 'rss', '1일 미만'),
    ('이데일리', 'http://rss.edaily.co.kr/edaily_news.xml', 'rss', '약 1시간치 · 전체 뉴스'),
    ('연합뉴스', 'https://www.yna.co.kr/rss/economy.xml', 'rss', '경제'),
    ('연합뉴스', 'https://www.yna.co.kr/rss/industry.xml', 'rss', '산업'),
    ('연합뉴스', 'https://www.yna.co.kr/rss/culture.xml', 'rss', '문화'),
    ('뉴시스', 'https://newsis.com/RSS/economy.xml', 'rss', '경제'),
    ('뉴시스', 'https://newsis.com/RSS/culture.xml', 'rss', '문화'),
    ('세계여행신문', 'https://www.gtn.co.kr/home/news/news.asp', 'gtn', 'RSS 없음 · 목록(날짜 없음)'),
    ('Rio Times Online', 'https://riotimesonline.com/feed/', 'rss', '남미'),
    ('Further Africa', 'https://furtherafrica.com/feed/', 'rss', '아프리카'),
    ('호텔앤레스토랑', 'https://www.hotelrestaurant.co.kr/rss/allArticle.xml', 'rss', '호텔 업계 (2026-11-15 추가)'),
    ('Hospitality Net', 'https://www.hospitalitynet.org/news/global.xml', 'rss', '글로벌 호텔 업계 · 고객사 관련만'),
    ('Skift', 'https://skift.com/feed/', 'rss', '글로벌 여행 업계 · 고객사 관련만'),
]
# 고객사 브랜드 뉴스 (2026-11-28 EJ 승인): 호텔·항공 고객사 자체 소식이 업계지 RSS에 잘 안 잡혀 E칸이 비는 문제를 막는다.
# 구글 뉴스 검색 RSS — (이름, 검색어, 언어, 제목에 있어야 하는 말). 링크는 news.google.com 경유 주소라 정독 때는 제목으로 원문을 찾는다.
GNEWS = [
    ('구글뉴스·Regal', '"Regal Hotel" OR "Regal Hotels" Hong Kong', 'en', ['Regal']),
    ('구글뉴스·Ascott', '"Ascott" OR Citadines OR "Somerset Serviced" OR "lyf" (hotel OR residence OR serviced OR opening)', 'en',
     ['Ascott', 'Citadines', 'Somerset Serviced', 'Oakwood Suites', 'lyf']),
    ('구글뉴스·Renaissance Honolulu', '"Renaissance Honolulu" OR "Renaissance Ala Moana"', 'en', ['Renaissance']),
    ('구글뉴스·Halekulani Okinawa', '"Halekulani Okinawa"', 'en', ['Halekulani']),
    ('구글뉴스·Mandarin Oriental', '"Mandarin Oriental"', 'en', ['Mandarin Oriental']),
    ('구글뉴스·American Airlines', '"American Airlines" (Korea OR Korean OR Seoul OR Incheon)', 'en', ['American']),
    ('구글뉴스·Airlink', 'Airlink airline South Africa', 'en', ['Airlink', 'AirLink']),
    ('구글뉴스·Azul', 'Azul airline Brazil', 'en', ['Azul']),
    ('구글뉴스·호텔 고객사', '리갈 호텔 OR 어스콧 OR 할레쿨라니 OR "만다린 오리엔탈" OR "르네상스 호놀룰루"', 'ko',
     ['리갈', '어스콧', '서머셋', '시타딘', '할레쿨라니', '만다린', '르네상스']),
    ('구글뉴스·항공 고객사', '아메리칸항공 OR 에어링크 OR 아줄항공', 'ko', ['아메리칸항공', '에어링크', '아줄']),
    # 2026-12-18 관광청 추가(두바이·유타·독일). 두바이 검색어는 2026-12-18 조사에서 14일 25건 모두 관련 기사로 확인
    ('구글뉴스·두바이', 'intitle:두바이 (여행 OR 관광 OR 항공 OR 에미레이트 OR 취항 OR 관광청)', 'ko', ['두바이']),
    ('구글뉴스·Dubai Korea', 'Dubai (Korea OR Korean OR Seoul OR Incheon) (tourism OR visitors OR flights OR Emirates)', 'en',
     ['Dubai', 'Emirates']),
    ('구글뉴스·유타', 'intitle:유타 (여행 OR 관광 OR 국립공원 OR 스키 OR 솔트레이크)', 'ko', ['유타', '솔트레이크']),
    ('구글뉴스·독일', 'intitle:독일 (여행 OR 관광 OR 관광청 OR 항공 OR 루프트한자)', 'ko', ['독일']),
]
GNEWS_MUST = {n: m for n, _, _, m in GNEWS}


def gnews_url(q, lang):
    p = {'q': q + ' when:7d', 'hl': 'ko', 'gl': 'KR', 'ceid': 'KR:ko'} if lang == 'ko' else         {'q': q + ' when:7d', 'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'}
    return 'https://news.google.com/rss/search?' + urllib.parse.urlencode(p)


SOURCES += [(n, gnews_url(q, l), 'gnews', '고객사 브랜드 · 구글 뉴스 검색 7일') for n, q, l, _ in GNEWS]

# 걸프 매체 (2026-12-18, 두바이 관광청 모니터링). curl 확인: 모두 당일 항목 있음. 전체 피드라 GULF 필터를 거친다
SOURCES += [
    ('The National 여행', 'https://www.thenationalnews.com/arc/outboundfeeds/rss/category/travel/?outputType=xml', 'rss', 'UAE · 여행'),
    ('The National 항공', 'https://www.thenationalnews.com/arc/outboundfeeds/rss/category/business/aviation/?outputType=xml', 'rss', 'UAE · 항공'),
    ('Khaleej Times', 'https://www.khaleejtimes.com/stories.rss', 'rss', 'UAE · 전체 피드'),
    ('Gulf News', 'https://gulfnews.com/feed', 'rss', 'UAE · 전체 피드'),
]
GULF = {'The National 여행', 'The National 항공', 'Khaleej Times', 'Gulf News'}
GULF_PLACE = ['dubai', 'uae', 'emirates', 'abu dhabi', 'etihad', 'dxb', 'flydubai', 'qatar', 'doha', 'gulf', 'sharjah',
              'middle east', 'oman']
GULF_TRAVEL = ['touris', 'visitor', 'travel', 'flight', 'airline', 'airport', 'hotel', 'resort', 'korea', 'seoul', 'incheon',
               'festival', 'shopping', 'route', 'passenger', 'airspace', 'stopover', 'cruise', 'advisory', 'flying']
# 두바이 잡음 (2026-12-18 조사): '두바이유'는 원유 지표, 두바이 디저트 유행(두쫀쿠 등)·부동산·스포츠·범죄 기사는 관광과 무관.
# 이런 제목에서는 '두바이'를 키워드로 세지 않는다(제목 자체는 다른 조건으로 남을 수 있다)
DUBAI_NOISE = re.compile(r'두쫀쿠|쫀득|쿠키|초콜릿|디저트|도넛|머랭|부동산|금융허브|투자사|한우|상공회의소|송환|검거|징역|축구|골프|DP월드|테니스|농구|GITEX|경찰')


def match_title(title):
    """키워드 대조용 제목: '두바이유'·유가 기사와 두바이 잡음 제목에서는 두바이를 지운다."""
    t = title.replace('두바이유', '')
    if DUBAI_NOISE.search(t):
        t = t.replace('두바이', '').replace('Dubai', '')
    return t


# 종합지(연합·뉴시스·이데일리)는 여행·항공 관련 키워드가 제목에 있을 때만 보관
GENERAL = {'연합뉴스', '뉴시스', '이데일리', 'Rio Times Online', 'Further Africa'}
# 글로벌 업계지는 고객사·고객사 목적지·한국 관련 제목만 보관
STRICT = {'Hospitality Net', 'Skift'}
EN_DEST = ['Hong Kong', 'Vietnam', 'Indonesia', 'Bali', 'Jakarta', 'Okinawa', 'Honolulu', 'Waikiki', 'Hawaii', 'New York',
           'San Francisco', 'Las Vegas', 'Spain', 'Madrid', 'Barcelona', 'Tahiti', 'French Polynesia', 'South Africa',
           'Johannesburg', 'Cape Town', 'Brazil', 'Sao Paulo', 'São Paulo', 'Korea', 'Korean',
           'Dubai', 'Utah', 'Salt Lake', 'Germany', 'Frankfurt', 'Munich', 'Berlin']
TRAVEL_KW = ['여행', '관광', '항공', '공항', '출국', '해외', '면세', '호텔', '크루즈', '환율', '유가', '유류할증료', '비자', '여권',
             '노선', '취항', '증편', '운항', '소비자심리', 'CCSI', '소비자동향', 'OTA', '숙박', '패키지', '하나투어', '모두투어',
             'airline', 'airport', 'tourism', 'travel', 'route', 'flight', 'Airways', 'Air ', 'LATAM', 'Azul', 'Gol', 'Avianca',
             'Copa', 'Ethiopian', 'Kenya Airways', 'safari', 'hotel', 'cruise']

# 제목에 있으면 후보 목록에서 절대 빠지면 안 되는 키워드 (skill 「누락 방지 스캔」)
MUST = {
    '대상사': ['하나투어', '모두투어', '참좋은여행', '노랑풍선', '롯데관광', '교원투어', '롯데JTB', '한진관광', '홈앤쇼핑',
             '놀유니버스', '마이리얼트립', '트립닷컴', '여기어때', '클럽로뎀', '타이드스퀘어', '레드캡'],
    '계정': ['뉴욕', '샌프란시스코', '하와이', '라스베가스', '라스베이거스', '스페인', '바르셀로나', '마드리드', '타히티',
            '폴리네시아', 'Hawaii', 'New York', 'San Francisco', 'Las Vegas', 'Spain', 'Tahiti',
            '두바이', '유타', '솔트레이크', '독일', '프랑크푸르트', '뮌헨', '베를린', 'Dubai', 'Utah', 'Germany'],
    '계정 캐리어': ['에어프레미아', '아웃리거', '팜투어', '하와이안항공', '알래스카항공', '에어타히티누이', '이베리아', '델타',
              '유나이티드', '아메리칸항공', '트리니티항공', '티웨이', '에미레이트항공', '에티하드', '루프트한자'],
    '아프리카·남미': ['아프리카', '남미', 'LATAM', '아줄', 'Azul', '아비앙카', 'Avianca', '코파항공', 'Copa', '에티오피아항공',
                'Ethiopian', '케냐항공', 'Kenya Airways', '남아공', '사파리', '케이프타운', '상파울루', '부에노스아이레스', '리우',
                'Africa', 'South America'],
    '지표': ['소비자심리지수', 'CCSI', '소비자동향조사', '환율', '원·달러', '원/달러'],
}
DROP_KW = ['인사', '승진', '부고', '수상', '시상', '채용', '봉사', '기부', '축제']  # 표시만, 지우지 않음

# 고객사(호텔·항공 포함) 브랜드·목적지 키워드는 data/brief-data.json 의 clients 에서 읽는다 (고객사 목록과 항상 일치)
try:
    _D = json.load(open(os.path.join(ROOT, 'data', 'brief-data.json'), encoding='utf-8'))
    CLIENT_KW = sorted({k for c in _D.get('clients', []) for k in (c.get('kw') or []) + (c.get('dest') or [])})
except Exception:
    CLIENT_KW = []
MUST['고객사'] = CLIENT_KW


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    for enc in ('utf-8', 'euc-kr', 'cp949'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', 'ignore')


def clean(t):
    t = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', t or '', flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


def parse_date(s):
    s = (s or '').strip()
    if not s:
        return None
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$', s)
    if m:  # 국내 뉴스 솔루션(ndsoft) 형식: KST 로 간주
        y, mo, d, h, mi, se = (int(x or 0) for x in m.groups())
        return dt.datetime(y, mo, d, h, mi, se, tzinfo=KST)
    try:
        d = email.utils.parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=KST)
    except Exception:
        return None


def parse_rss(xml):
    out = []
    for it in re.findall(r'<item\b.*?</item>', xml, re.S):
        g = lambda tag: (re.search(r'<' + tag + r'\b[^>]*>(.*?)</' + tag + '>', it, re.S) or [None, ''])[1]
        link = clean(g('link')) or clean(g('guid'))
        out.append({'title': clean(g('title')), 'link': link, 'date': parse_date(clean(g('pubDate')) or clean(g('dc:date'))),
                    'desc': clean(g('description'))[:300]})
    return out


def parse_gtn(page):
    out = []
    for seq, title in re.findall(r"news_view\.asp\?news_seq=(\d+)'\">\s*<div class=\"title\">(.*?)</div>", page, re.S):
        out.append({'title': clean(title), 'link': f'https://www.gtn.co.kr/home/news/news_view.asp?news_seq={seq}',
                    'date': None, 'desc': ''})
    return out


def flags(title):
    title = match_title(title)
    f = [g for g, kws in MUST.items() if any(k.lower() in title.lower() for k in kws)]
    return f


def load_inbox():
    items = {}
    p = os.path.join(INBOX, 'items.jsonl')
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            if line.strip():
                x = json.loads(line)
                items[x['link']] = x
    return items


def collect():
    os.makedirs(INBOX, exist_ok=True)
    items = load_inbox()
    now = dt.datetime.now(KST)
    health, new = [], 0
    for name, url, kind, memo in SOURCES:
        try:
            if kind == 'gnews':
                time.sleep(3)  # 연속 호출 시 429 방지
            body = fetch(url)
            got = parse_gtn(body) if kind == 'gtn' else parse_rss(body)
            kept = 0
            for x in got:
                if not x['link'] or not x['title']:
                    continue
                tl = match_title(x['title']).lower()
                if name in GULF and not (any(k in tl for k in GULF_PLACE) and any(k in tl for k in GULF_TRAVEL)):
                    continue
                if name in GENERAL and not any(k.lower() in tl for k in TRAVEL_KW + CLIENT_KW):
                    continue
                if name in STRICT and not any(k.lower() in tl for k in CLIENT_KW + EN_DEST):
                    continue
                if kind == 'gnews' and not any(k.lower() in tl for k in GNEWS_MUST[name]):
                    continue
                kept += 1
                if x['link'] in items:
                    continue
                items[x['link']] = {
                    'source': name, 'title': x['title'], 'link': x['link'],
                    'date': x['date'].astimezone(KST).isoformat(timespec='minutes') if x['date'] else None,
                    'seen': now.isoformat(timespec='minutes'), 'desc': x['desc'], 'flags': flags(x['title']),
                    'drop_hint': [k for k in DROP_KW if k in x['title']],
                }
                new += 1
            dates = [x['date'] for x in got if x['date']]
            health.append({'source': name, 'url': url, 'ok': True, 'items': len(got), 'kept': kept,
                           'oldest': min(dates).astimezone(KST).isoformat(timespec='minutes') if dates else None})
        except Exception as e:
            health.append({'source': name, 'url': url, 'ok': False, 'error': f'{type(e).__name__}: {str(e)[:120]}'})
    with open(os.path.join(INBOX, 'items.jsonl'), 'w', encoding='utf-8') as f:
        for x in sorted(items.values(), key=lambda x: x.get('date') or x['seen']):
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
    with open(os.path.join(INBOX, 'health.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': now.isoformat(timespec='minutes'), 'new': new, 'sources': health}, ensure_ascii=False) + '\n')
    bad = [h for h in health if not h['ok']]
    print(f'수집 {now:%Y-%m-%d %H:%M} · 새 기사 {new}건 · 누적 {len(items)}건 · 실패 소스 {len(bad)}개')
    for h in bad:
        print('  실패:', h['source'], h['error'])
    return items, health


def fx():
    try:
        j = json.loads(fetch('https://open.er-api.com/v6/latest/USD'))
        return {'krw': j['rates']['KRW'], 'updated': j.get('time_last_update_utc'), 'src': 'https://open.er-api.com/v6/latest/USD'}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {e}'}


BOK_MAIN = 'https://www.bok.or.kr/portal/main/main.do'


def ccsi():
    """한국은행 홈페이지 메인의 최신 「소비자동향조사 결과」 요약에서 CCSI를 읽는다(ECOS는 쓰지 않음)."""
    try:
        t = fetch(BOK_MAIN)
        m = re.search(r'(\d{4})년\s*(\d{1,2})월\s*소비자동향조사\s*결과', t)
        if not m:
            return {'error': '메인 페이지에 소비자동향조사 결과 없음', 'src': BOK_MAIN}
        seg = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t[m.start():m.start() + 3000])))
        v = re.search(r'CCSI\)?는\s*(\d{1,2})월\s*중\s*([\d.]+)\s*로\s*전월\s*대비\s*([\d.]+)\s*p\s*(상승|하락)', seg)
        if not v:
            v0 = re.search(r'CCSI\)?는\s*(\d{1,2})월\s*중\s*([\d.]+)\s*로\s*전월과\s*(동일|같)', seg)
        d = re.search(r'(20\d\d\.\d\d\.\d\d)', seg)
        back = t[max(0, m.start() - 2500):m.start()]
        ids = re.findall(r'B0000501/view\.do\?nttId=(\d+)', back)
        url = f'https://www.bok.or.kr/portal/bbs/B0000501/view.do?nttId={ids[-1]}&menuNo=201264' if ids else BOK_MAIN
        out = {'year': int(m.group(1)), 'month': int(m.group(2)), 'released': d.group(1) if d else None, 'src': url}
        if v:
            out.update(value=float(v.group(2)), change=float(v.group(3)) * (1 if v.group(4) == '상승' else -1))
        elif v0:
            out.update(value=float(v0.group(2)), change=0.0)
        else:
            out['error'] = 'CCSI 문구를 읽지 못함'
        return out
    except Exception as e:
        return {'error': f'{type(e).__name__}: {e}', 'src': BOK_MAIN}


OUTBOUND_JSON = 'https://elf03190123-glitch.github.io/market-data/data/korea-outbound.json'
MON_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def outbound():
    """market-data 사이트(관광공사 데이터랩 기준)의 최신 월 국민 해외 출국자 → 주간 지표 카드(ind 항목 그대로)."""
    try:
        j = json.loads(fetch(OUTBOUND_JSON))
        D, M = j['data'], j['meta']
        months, tot = D['months'], D['total']
        i = max(k for k, v in enumerate(tot) if v)
        ym = months[i]; y, m = int(ym[:4]), int(ym[5:])
        cur = tot[i]
        prev = tot[i - 12] if i >= 12 else None
        k19 = months.index(f'2019-{m:02d}') if f'2019-{m:02d}' in months else None
        v19 = tot[k19] if k19 is not None else None
        yoy = (cur / prev - 1) * 100 if prev else None
        r19 = cur / v19 * 100 if v19 else None
        sub = [f'{y}년 {m}월']
        suben = [f'{MON_EN[m - 1]} {y}']
        if yoy is not None:
            sub.append(f'전년 동월 대비 {yoy:+.1f}%'); suben.append(f'{yoy:+.1f}% YoY')
        if r19 is not None:
            sub.append(f'2019년 같은 달의 {r19:.0f}%'); suben.append(f'{r19:.0f}% of {MON_EN[m - 1][:3]} 2019')
        card = {'k': '국민 해외 출국자', 'ken': 'Korean Outbound Departures', 'v': f'{cur / 10000:,.1f}', 'u': '만 명',
                've': f'{cur / 1e6:.2f}M', 'ue': '', 'sub': ' · '.join(sub), 'suben': ' · '.join(suben),
                'src': ['한국관광공사 데이터랩 (법무부 국민 출국자)', (M.get('source_posted') or M.get('updated_at') or '').replace('-', '.'),
                        M.get('source_post') or M.get('source_url') or OUTBOUND_JSON]}
        return {'month': ym, 'value': cur, 'yoy': yoy, 'vs2019': r19, 'card': card, 'src': OUTBOUND_JSON}
    except Exception as e:
        return {'error': f'{type(e).__name__}: {e}', 'src': OUTBOUND_JSON}


def window(items, start, end, label):
    s = dt.datetime.fromisoformat(start).replace(tzinfo=KST)
    e = dt.datetime.fromisoformat(end).replace(tzinfo=KST)
    sel, undated = [], []
    for x in items.values():
        d = dt.datetime.fromisoformat(x['date']) if x.get('date') else None
        if d is None:
            seen = dt.datetime.fromisoformat(x['seen'])
            if s <= seen <= e + dt.timedelta(days=1):
                undated.append(x)
        elif s <= d < e:
            sel.append(x)
    for x in sel + undated:  # 키워드 목록(고객사 등)이 바뀌어도 후보 목록은 항상 최신 기준으로 표시
        x['flags'] = flags(x['title'])
    sel.sort(key=lambda x: (x['source'], x['date']))
    out = os.path.join(ROOT, 'runs', label)
    os.makedirs(out, exist_ok=True)
    json.dump({'window': [start, end], 'items': sel, 'undated': undated}, open(os.path.join(out, 'candidates.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    f = fx()
    json.dump(f, open(os.path.join(out, 'fx.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = ccsi()
    json.dump(c, open(os.path.join(out, 'ccsi.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ob = outbound()
    json.dump(ob, open(os.path.join(out, 'outbound.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    must = [x for x in sel + undated if x['flags']]
    lines = [f'# {label} 후보 기사', '', f'- 기간: {start} ~ {end} (KST)', f'- 후보 {len(sel)}건 + 날짜 없음 {len(undated)}건 (GTN 목록 등)',
             f'- 누락 금지 키워드 매칭 {len(must)}건 — 채택하지 않더라도 검토 기록을 남길 것',
             f"- 환율: {f.get('krw', '실패')} ({f.get('updated', f.get('error', ''))})",
             f"- CCSI(한국은행): " + (f"{c['year']}년 {c['month']}월 {c['value']} (전월 대비 {c['change']:+.1f}p, {c.get('released')} 공표) {c['src']}"
                                     if 'value' in c else f"실패 — {c.get('error')}"),
             f"- 출국자(관광공사): " + (f"{ob['month']} {ob['value']:,}명 ({ob['card']['sub']})" if 'card' in ob else f"실패 — {ob.get('error')}"), '']
    by = {}
    for x in sel:
        by.setdefault(x['source'], []).append(x)
    for src, xs in by.items():
        lines += [f'## {src} ({len(xs)})', '', '| 날짜 | 제목 | 플래그 |', '|---|---|---|']
        for x in xs:
            fl = ', '.join(x['flags']) + (' · 제외후보:' + ','.join(x['drop_hint']) if x['drop_hint'] else '')
            lines.append(f"| {x['date'][5:16].replace('T', ' ')} | [{x['title'].replace('|', '/')}]({x['link']}) | {fl} |")
        lines.append('')
    if undated:
        lines += ['## 날짜 없음 (발행일 확인 필요)', '', '| 출처 | 제목 | 플래그 |', '|---|---|---|']
        for x in undated:
            lines.append(f"| {x['source']} | [{x['title'].replace('|', '/')}]({x['link']}) | {', '.join(x['flags'])} |")
    open(os.path.join(out, 'candidates.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    cover = {}
    for x in sel:
        cover.setdefault(x['source'], []).append(x['date'])
    print(f'{label}: 후보 {len(sel)}건 · 날짜 없음 {len(undated)}건 · 필수 키워드 {len(must)}건 → runs/{label}/candidates.md')
    for src, ds in sorted(cover.items()):
        print(f'  {src}: {len(ds)}건 ({min(ds)[5:10]} ~ {max(ds)[5:10]})')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--window', nargs=2, metavar=('START', 'END'), help='KST, 예: 2026-11-09T10:00 2026-11-16T10:00')
    ap.add_argument('--label', help='예: 2026-W46')
    ap.add_argument('--no-fetch', action='store_true', help='새로 수집하지 않고 쌓인 기사만 사용')
    a = ap.parse_args()
    items = load_inbox() if a.no_fetch else collect()[0]
    if a.window:
        window(items, a.window[0], a.window[1], a.label or a.window[1][:10])
