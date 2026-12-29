"""Claude Agent SDK로 주간 판본을 작성한다 (GitHub Actions의 weekly.yml이 실행).

Max 요금제에 포함된 월 API 크레딧은 Claude Agent SDK에는 쓰이고 Claude Code에는 쓰이지 않는다.
그래서 claude-code-action 대신 이 스크립트를 쓴다.

사용: python3 -I scripts/write_edition.py --label 2026-W46 --start 2026-11-09T10:00 --end 2026-11-16T10:00
      python3 -I scripts/write_edition.py --smoke      # 크레딧으로 처리되는지 짧게 확인
필요: 환경 변수 ANTHROPIC_API_KEY. 선택: BRIEF_MODEL (기본 claude-opus-5-5), BRIEF_MAX_TURNS (기본 200)

공개 저장소의 Actions 로그는 누구나 볼 수 있으므로 대화 내용은 출력하지 않고 결과 요약만 남긴다.
"""
import argparse, asyncio, json, os, shutil, subprocess, sys

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get('BRIEF_MODEL') or 'claude-opus-5-5'
MAX_TURNS = int(os.environ.get('BRIEF_MAX_TURNS') or 200)
REVIEW_TURNS = int(os.environ.get('BRIEF_REVIEW_TURNS') or 120)

TOOLS = ['Read', 'Write', 'Edit', 'Glob', 'Grep', 'WebSearch', 'WebFetch',
         'Bash(python3 -I scripts/collect.py:*)', 'Bash(python3 -I scripts/add_edition.py:*)',
         'Bash(python3 -I scripts/build.py:*)', 'Bash(python3 -I scripts/fuel_apply.py --card)', 'Bash(ls:*)', 'Bash(wc:*)', 'Bash(head:*)']


def prompt_for(label, start, end):
    return f"""저장소 루트의 CLAUDE.md 「주간 실행」 절차를 따라 이번 호를 작성하라.
- 기간: {start} ~ {end} (KST), 라벨: {label}
- 1~2단계(기간 계산, 후보 목록)는 이미 끝났다: runs/{label}/candidates.md, runs/{label}/fx.json, runs/{label}/ccsi.json, runs/{label}/outbound.json
- 편집 기준은 .claude/skills/korea-weekly-travel-report/SKILL.md 의 2~4단계와 고정 표기를 따른다. 그 문서의 산출물·발행 절은 무시한다.
- runs/{label}/edition.json 을 쓰고, python3 -I scripts/add_edition.py runs/{label}/edition.json 으로 오류 0건까지 고친 뒤 python3 -I scripts/build.py 가 통과하는지 확인한다.
- 고객사별 보고서(CLAUDE.md 「고객사별 보고서」): 01–03이 아닌 기사에 cl 배치, 0건 고객사는 clientNotes 워치리스트.
- 고객사 18곳 모두 clientNotes.<id>.soDraft 에 시사점 초안을 쓴다. 확정본 so 는 쓰지 않는다. **관광청은 CLAUDE.md 「관광청 보고 기준」의 형식**(첫 줄 = runs/{label}/board-facts.json 의 line 그대로, 그 뒤 문단 1~3개 = 사실(기사 코드)·비교 수치 → 마지막 문장에 그 목적지에 주는 의미, ‘~했다’체 서술문)을 따르고 data/board-guide.json 의 질문에 답한다. **할 일·확인 요청 같은 업무 지시와 내부 메모는 쓰지 않는다.** 호텔·항공은 2~3문장, 문장마다 근거 기사 코드.
- 본문을 연 기사만 출처(src)에 넣는다. 제목이나 검색 요약만 본 기사는 note 에 적고 src 에 넣지 않는다(근거 배지가 src 로 계산된다).
- 관광청마다 한국인 대상 설문·검색·예약 자료를 매주 한 번 찾고, 경쟁 목적지는 clients.comp 와 board-guide.json 의 comp_extra 를 함께 본다.
- 기사 카드 강화(CLAUDE.md 「주간 실행」 5단계 「기사 카드 강화」): kf(핵심 수치 상자)는 쓰지 않는다. 본문에 전년·전월 등 비교 맥락, 출처는 서로 다른 매체 2곳 이상 또는 `<기관명> 보도자료 (1차 출처)`. build.py 가 끝에 출력하는 「기사 카드」 줄(근거 수준 건수)을 report.md 에 옮긴다.
- 지표 CCSI는 한국은행 원자료 기준: runs/{label}/ccsi.json 의 달이 직전 값보다 새 달이면 그 값·공표일·src(한은 보도자료 URL)로 갱신, 아니면 직전 값 유지. ccsi.json 이 실패면 WebSearch 보도 2곳 이상 일치할 때만 갱신. ECOS 호출 금지(CLAUDE.md 「주간 실행」 5단계 ind).
- 기사마다 지역 rg 를 넣는다(CLAUDE.md 「주간 실행」 5단계 rg, 「화면」 「섹션별 지역 탭」). 기사가 실제로 다루는 곳만, 없으면 [] — acc 태그·경쟁 배치를 옮기지 않는다.
- 두바이(2026-12-18 추가): CLAUDE.md 「모니터링 추가 관광청」의 두바이 기준대로 매주 WebSearch로 외교부 UAE 여행경보, 대한항공 인천–두바이 재개, 에미레이트 편수, DET 한국·본사 발표를 확인한다(RSS로 못 받는 출처). 두바이유·두바이 디저트 기사는 두바이 기사로 보지 않는다.
- 지표 출국자: ind 세 번째 카드로 runs/{label}/outbound.json 의 card 를 그대로 넣는다(실패면 직전 호 카드 유지).
- 고객사 브랜드 소식: candidates.md 의 '구글뉴스·<브랜드>' 기사를 먼저 검토한다. 링크가 news.google.com 경유이므로 제목·매체명으로 원문을 찾아 원문 URL을 출처로 쓴다(못 찾으면 채택하지 않고 report.md 에 적는다).
- runs/{label}/report.md 에 보고를 남긴다(고객사별 건수와 시사점 초안 포함). 작성 중 규칙 때문에 품질이 떨어진 점이 있으면 끝에 「규칙 개선 제안」으로 짧게 적는다(규칙은 고치지 않는다).
- git 은 쓰지 않는다(워크플로가 커밋한다). 개인 메일 주소는 어디에도 쓰지 않는다. 작성자 표기는 EJ(meta의 ["작성","EJ"]).
- 끝나면 마지막 답으로 섹션별 채택 건수와 총 건수만 한 줄로 쓴다."""


def review_prompt(label):
    return f"""너는 이 주간 브리프를 쓰지 않은 검수자다. runs/{label}/edition.json 을 CLAUDE.md 「관광청 보고 기준」의 검수 항목으로 점검하고 직접 고쳐라.
- 대상: 관광청 clientNotes.soDraft 의 모든 문단과 거기 인용된 기사(이번 호 코드), 그리고 cl 에 관광청이 있는 기사.
- 인용된 기사는 출처 URL 을 WebFetch 로 열어 수치·용어를 원문과 대조한다. 특히 ① 평균·전체 수치를 한 노선·한 목적지 수치처럼 쓰지 않았는지 ② 지표 용어의 뜻(예: 개런티 준수율 ≠ 출발 확정률) ③ 원문에 없는 인과·전망을 사실처럼 쓰지 않았는지 ④ 기사에 있는데 빠진, 그 관광청에 중요한 수치(설문·만족도·한국인 방문객)가 있는지 본다.
- 본문을 열지 못한 출처는 src 에서 빼고 note 에 적는다(그 기사의 출처가 하나뿐이면 남기고 note 에 적는다). 확인하지 못한 문장은 지우고 review.md 에 적는다. 업무 지시(할 일·확인 요청)가 있으면 목적지에 주는 의미로 고쳐 쓴다. 새 기사를 추가하지 않는다. [고정 지표] 줄은 고치지 않는다.
- 한국어를 고치면 영문(enh·enp)도 같이 고친다.
- 끝나면 python3 -I scripts/add_edition.py runs/{label}/edition.json 이 오류 0건인지 확인하고, runs/{label}/review.md 에 「기사·관광청 | 고치기 전 | 고친 뒤 | 근거 URL」 표와 확인하지 못한 항목을 남긴다. 개인 메일 주소는 쓰지 않는다. git 은 쓰지 않는다.
- 마지막 답은 고친 건수와 확인하지 못한 건수만 한 줄로 쓴다."""


def script(*a):
    return subprocess.run([sys.executable, '-I', *a], cwd=ROOT).returncode


def review(label):
    """작성과 분리된 검수. 실패하면 작성본으로 되돌리고 상태만 남긴다(발행은 막지 않는다 — 화면에 「초안 · 검수 전」 표시)."""
    ed = os.path.join(ROOT, 'runs', label, 'edition.json')
    data = os.path.join(ROOT, 'data', 'brief-data.json')
    if not os.path.exists(ed):
        return {'status': 'skipped', 'reason': 'edition.json 없음'}
    keep = [(p, p + '.bak') for p in (ed, data)]
    for p, bak in keep:
        shutil.copyfile(p, bak)
    out = {}
    try:
        r = asyncio.run(run(review_prompt(label), REVIEW_TURNS, TOOLS))
        ok = r is not None and not r.is_error and script('scripts/add_edition.py', f'runs/{label}/edition.json') == 0
        out = {'status': 'ok' if ok else 'failed', 'num_turns': getattr(r, 'num_turns', None),
               'total_cost_usd': getattr(r, 'total_cost_usd', None), 'result': (getattr(r, 'result', '') or '')[:300]}
    except Exception as e:
        out = {'status': 'failed', 'reason': f'{type(e).__name__}: {e}'[:300]}
    for p, bak in keep:
        if out['status'] != 'ok':
            shutil.copyfile(bak, p)
        os.remove(bak)
    return out


async def run(prompt, max_turns, tools):
    opts = ClaudeAgentOptions(
        cwd=ROOT,
        model=MODEL,
        system_prompt={'type': 'preset', 'preset': 'claude_code'},
        setting_sources=['project'],
        allowed_tools=tools,
        permission_mode='dontAsk',
        max_turns=max_turns,
    )
    result = None
    async for m in query(prompt=prompt, options=opts):
        if isinstance(m, ResultMessage):
            result = m
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--label'); ap.add_argument('--start'); ap.add_argument('--end')
    ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args()
    if a.smoke:
        r = asyncio.run(run('OK 라고만 답하라.', 1, []))
    else:
        if not (a.label and a.start and a.end):
            sys.exit('--label --start --end 가 필요합니다')
        if script('scripts/board_facts.py', '--label', a.label):  # 관광청 고정 지표
            sys.exit('board_facts.py 실패')
        r = asyncio.run(run(prompt_for(a.label, a.start, a.end), MAX_TURNS, TOOLS))
    if r is None:
        sys.exit('결과 메시지를 받지 못했습니다.')
    summary = {'model': MODEL, 'subtype': r.subtype, 'is_error': r.is_error, 'stop_reason': r.stop_reason,
               'num_turns': r.num_turns, 'total_cost_usd': r.total_cost_usd,
               'result': (r.result or '')[:500], 'errors': getattr(r, 'errors', None)}
    if not a.smoke and not r.is_error:
        summary['review'] = review(a.label)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if not a.smoke:
        json.dump(summary, open(os.path.join(ROOT, 'runs', a.label, 'agent-result.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    if r.is_error:
        sys.exit(1)


if __name__ == '__main__':
    main()
