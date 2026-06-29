# Case Triage

Microsoft 엔터프라이즈 지원 케이스 하나에 **CSS(기술)·CSA(아키텍처) 관점을 병렬로 종합**해, CSAM이 결정할 수 있는 한 장짜리 브리프를 만드는 보좌 봇. 봇은 **보좌만 하고 결정하지 않는다** — 단일 추천 대신 항상 2개 이상의 옵션을 트레이드오프·신뢰도와 함께 제시한다.

> 도메인 용어집은 [CONTEXT.md](./CONTEXT.md), 개발 하니스(스킬 기반 프로세스) 가이드는 [docs/harness/README.md](./docs/harness/README.md) 참고.

## 빠른 시작

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .

cp .env.example .env          # AZURE_OPENAI_ENDPOINT / API_KEY / DEPLOYMENT 채우기
set -a && . ./.env && set +a

case-triage samples/case.json # 케이스 JSON → 마크다운 브리프
```

테스트: `pytest` (13개 green).

## 아키텍처

하나의 **deep module** `triage(CaseInput, ChatModel) -> Brief` 뒤에 CSS·CSA 병렬 평가와 종합기를 숨긴다. 호출자는 함수 하나만 안다.

- **ChatModel port** — 유일한 외부 의존(Azure OpenAI)을 작은 포트로 감춘다. 프로덕션은 Azure 어댑터(Responses API, `api-key` 헤더), 테스트는 in-memory Fake.
- **병렬 평가** — `asyncio.gather`로 CSS technical / CSA architecture 동시 실행 → 종합기가 병합.
- **Graceful degradation** — 한쪽 에이전트가 실패하면 살아남은 평가로 브리프를 만들고, 빠진 관점을 GAP으로 표시하며 해당 섹션 신뢰도를 낮춘다(중단 없음).

```
CaseInput ─▶ triage() ─┬─ assess_technical (CSS) ─┐
                       ├─ assess_architecture (CSA)┘─▶ synthesize ─▶ Brief ─▶ render → markdown
                       └─ ChatModel(Azure | Fake)
```

레이아웃: `src/case_triage/{models,chat,agents,triage,render,cli}.py`. 결정 기록은 [docs/adr/](./docs/adr/).

## 샘플 브리프 출력 (한국어)

`case-triage samples/case.json` 결과 발췌 — 섹션 제목과 H/M/L은 영어, 본문·사유는 한국어, AKS·CNI 등 기술용어는 원문 유지:

```markdown
# Situation
West Europe의 3개 AKS 클러스터(약 200 nodes)에서 Kubernetes 1.29 업그레이드 이후
부하 시 약 30%의 nodes가 NotReady로 전환되고 pod eviction이 반복됩니다. ...
_Confidence: High — 두 평가 모두 업그레이드 직후·부하 연동·다중 클러스터에 수렴._

# Top Risks
NotReady·eviction 반복으로 healthy pool까지 연쇄 압박, 장애 범위 확대 가능. ...
_Confidence: High — 생산 영향과 blast radius가 서로 보강._

# Action Options
1. **변경 동결·안정화: 업그레이드 중단, node pool 격리, healthy capacity 확충** —
   추가 악화 억제에 강하나 근본 원인 파악 지연. _Confidence: High — ..._
2. **증적 중심 원인 분리: kubelet/containerd/Azure CNI 로그·VMSS health 비교** —
   다음 단계 정확도↑, 분석 시간 소요. _Confidence: High — ..._

# Open Questions
모든 pool이 같은 node image·OS SKU·VM size를 공유하는지, IP/SNAT exhaustion 여부 등.
_Confidence: Medium — 원인 확정 데이터 부족(GAP)._
```

## Harness 5요소

| 요소 | 구현 |
|------|------|
| **Guides** | [AGENTS.md](./AGENTS.md) — 에이전트 운영 규칙·문서 우선순위 |
| **Tools** | CSS 평가 · CSA 평가 · synthesizer (CSAM 보좌, 결정X) |
| **Permissions** | 스킬/툴 allowlist (`.agents/skills`) |
| **Sensors** | pytest 13개 + graceful degradation(GAP 표시) |
| **Feedback** | [ADR 5건](./docs/adr/) — 결정 기록·문서 갱신 루프 |
