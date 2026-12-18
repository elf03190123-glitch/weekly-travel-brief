"""Claude Agent SDK로 주간 판본을 작성한다 (GitHub Actions의 weekly.yml이 실행).

Max 요금제에 포함된 월 API 크레딧은 Claude Agent SDK에는 쓰이고 Claude Code에는 쓰이지 않는다.
그래서 claude-code-action 대신 이 스크립트를 쓴다.

사용: python3 -I scripts/write_edition.py --label 2026-W46 --start 2026-11-09T10:00 --end 2026-11-16T10:00
      python3 -I scripts/write_edition.py --smoke      # 크레딧으로 처리되는지 짧게 확인
필요: 환경 변수 ANTHROPIC_API_KEY. 선택: BRIEF_MODEL (기본 claude-opus-5-5), BRIEF_MAX_TURNS (기본 200)

공개 저장소의 Actions 로그는 누구나 볼 수 있으므로 대화 내용은 출력하지 않고 결과 요약만 남긴다.
"""
import argparse, asyncio, json, os, sys

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get('BRIEF_MODEL') or 'claude-opus-5-5'
MAX_TURNS = int(os.environ.get('BRIEF_MAX_TURNS') or 200)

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
- 고객사 18곳 모두 clientNotes.<id>.soDraft 에 시사점 초안(2~3문장, 문장마다 근거 기사 코드)을 쓴다. 확정본 so 는 쓰지 않는다(CLAUDE.md 「주간 실행」 5단계).
- 기사 카드 강화(CLAUDE.md 「주간 실행」 5단계 「기사 카드 강화」): kf(핵심 수치 상자)는 쓰지 않는다. 본문에 전년·전월 등 비교 맥락, 출처는 서로 다른 매체 2곳 이상 또는 `<기관명> 보도자료 (1차 출처)`. build.py 가 끝에 출력하는 「기사 카드」 줄(근거 수준 건수)을 report.md 에 옮긴다.
- 지표 CCSI는 한국은행 원자료 기준: runs/{label}/ccsi.json 의 달이 직전 값보다 새 달이면 그 값·공표일·src(한은 보도자료 URL)로 갱신, 아니면 직전 값 유지. ccsi.json 이 실패면 WebSearch 보도 2곳 이상 일치할 때만 갱신. ECOS 호출 금지(CLAUDE.md 「주간 실행」 5단계 ind).
- 기사마다 지역 rg 를 넣는다(CLAUDE.md 「주간 실행」 5단계 rg, 「화면」 「섹션별 지역 탭」). 기사가 실제로 다루는 곳만, 없으면 [] — acc 태그·경쟁 배치를 옮기지 않는다.
- 두바이(2026-12-18 추가): CLAUDE.md 「모니터링 추가 관광청」의 두바이 기준대로 매주 WebSearch로 외교부 UAE 여행경보, 대한항공 인천–두바이 재개, 에미레이트 편수, DET 한국·본사 발표를 확인한다(RSS로 못 받는 출처). 두바이유·두바이 디저트 기사는 두바이 기사로 보지 않는다.
- 지표 출국자: ind 세 번째 카드로 runs/{label}/outbound.json 의 card 를 그대로 넣는다(실패면 직전 호 카드 유지).
- 고객사 브랜드 소식: candidates.md 의 '구글뉴스·<브랜드>' 기사를 먼저 검토한다. 링크가 news.google.com 경유이므로 제목·매체명으로 원문을 찾아 원문 URL을 출처로 쓴다(못 찾으면 채택하지 않고 report.md 에 적는다).
- runs/{label}/report.md 에 보고를 남긴다(고객사별 건수와 시사점 초안 포함). 작성 중 규칙 때문에 품질이 떨어진 점이 있으면 끝에 「규칙 개선 제안」으로 짧게 적는다(규칙은 고치지 않는다).
- git 은 쓰지 않는다(워크플로가 커밋한다). 개인 메일 주소는 어디에도 쓰지 않는다. 작성자 표기는 EJ(meta의 ["작성","EJ"]).
- 끝나면 마지막 답으로 섹션별 채택 건수와 총 건수만 한 줄로 쓴다."""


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
        r = asyncio.run(run(prompt_for(a.label, a.start, a.end), MAX_TURNS, TOOLS))
    if r is None:
        sys.exit('결과 메시지를 받지 못했습니다.')
    summary = {'model': MODEL, 'subtype': r.subtype, 'is_error': r.is_error, 'stop_reason': r.stop_reason,
               'num_turns': r.num_turns, 'total_cost_usd': r.total_cost_usd,
               'result': (r.result or '')[:500], 'errors': getattr(r, 'errors', None)}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if not a.smoke:
        json.dump(summary, open(os.path.join(ROOT, 'runs', a.label, 'agent-result.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    if r.is_error:
        sys.exit(1)


if __name__ == '__main__':
    main()
