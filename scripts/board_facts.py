"""관광청별 고정 지표 한 줄을 만든다 (뉴스가 없는 주에도 보고할 숫자, 2026-12-29 EJ 승인).

사용: python3 -I scripts/board_facts.py --label 2026-W52   → runs/<라벨>/board-facts.json
- 항공 여객: market-data 사이트(항공정보포털, 국내 5개 공항 국제선 출발 여객, 환승·외국인 포함)
- 유류할증료: data/brief-data.json 의 fuelTab·fuelTabNext (대한항공 편도, 최신 발권월과 직전 달)
- 운항 현황·현지 통계: data/board-guide.json 의 access·local (사람이나 주간 작성이 확인한 날짜 표시)
값을 못 구하면 그 항목만 빠지고 errors 에 남는다. 손으로 값을 만들지 않는다.
"""
import argparse, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://elf03190123-glitch.github.io/market-data/data/'
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass


def load(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def get(name):
    r = urllib.request.Request(BASE + name, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(r, timeout=40).read().decode('utf-8'))


def pct(a, b):
    return f'{(a / b - 1) * 100:+.1f}%' if b else '전년 없음'


def air(ALL, cities):
    """도시들의 월별 합계 → 최신 월·누계 문장."""
    months = ALL['months']; n = len(months); tot = [0] * n
    for c in cities:
        for al, v in ALL['routeAirline'][c]['series'].items():
            for i, x in enumerate(v):
                tot[i] += x or 0
    k = n - 1
    y, m = months[k][:4], int(months[k][4:])
    cur = sum(tot[i] for i in range(n) if months[i][:4] == y)
    prev = sum(tot[i] for i in range(n) if months[i][:4] == str(int(y) - 1) and int(months[i][4:]) <= m)
    return {'month': f'{y}-{m:02d}', 'pax': tot[k], 'pax_prev_year': tot[k - 12], 'ytd': cur, 'ytd_prev_year': prev,
            'text': f'한국 출발 여객 {y}년 {m}월 {tot[k]:,}명(전년 동월 대비 {pct(tot[k], tot[k - 12])}), '
                    f'1~{m}월 {cur:,}명({pct(cur, prev)})'}


def fuel(D, sid):
    """(연도, 월, 금액) 을 이어 붙여 마지막 두 달을 비교."""
    seq = []
    for tab in ('fuelTab', 'fuelTabNext'):
        t = D.get(tab)
        if not t:
            continue
        for s in t['series']:
            if s['id'] == sid:
                seq += [(int(t['year']), i + 1, v) for i, v in enumerate(s['vals']) if v]
    if len(seq) < 2:
        return None
    (y0, m0, a), (y, m, b) = seq[-2:]
    return {'month': f'{y}-{m:02d}', 'krw': b, 'prev': a,
            'text': f'대한항공 유류할증료 {y}년 {m}월 발권 편도 {b:,}원({m0}월 {a:,}원 대비 {pct(b, a)})'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--label', required=True); a = ap.parse_args()
    G, D, errors = load('data/board-guide.json'), load('data/brief-data.json'), []
    try:
        ALL = get('airport-routes.json')['data']['ALL']
    except Exception as e:
        ALL = None; errors.append(f'airport-routes: {type(e).__name__}: {e}')
    out = {}
    for bid, g in G.items():
        if bid.startswith('_'):
            continue
        r, parts = {}, []
        if g.get('air') and ALL:
            try:
                r['air'] = air(ALL, g['air']); parts.append(r['air']['text'])
            except KeyError as e:
                errors.append(f'{bid}: 항공 도시 이름 없음 {e}')
        if g.get('local'):
            r['local'] = g['local']; parts.append(g['local']['text'])
        if g.get('fuel'):
            r['fuel'] = fuel(D, g['fuel'])
            if r['fuel']:
                parts.append(r['fuel']['text'])
        if g['access']['text']:
            r['access'] = g['access']; parts.append(f"{g['access']['text']}({g['access']['asof']} 확인)")
        r['line'] = '[고정 지표] ' + ' / '.join(parts)
        out[bid] = r
    d = os.path.join(ROOT, 'runs', a.label); os.makedirs(d, exist_ok=True)
    json.dump({'basis': '항공 여객 = 항공정보포털 국제선 출발(인천·김해·김포·청주·대구), 환승객·외국인 포함이라 한국인 방문객 수가 아니다.',
               'boards': out, 'errors': errors}, open(os.path.join(d, 'board-facts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print(k, v['line'])
    for e in errors:
        print('주의:', e)


if __name__ == '__main__':
    main()
