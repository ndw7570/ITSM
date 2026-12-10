# ITSM

IT 지원요청 티켓 발행 시스템 프론트엔드. Vite + React 19 + TypeScript 위에 Astryx(Meta 디자인 시스템, MIT) 를 올렸다.

## 안에 있는 것

| 자리 | 무엇 |
|---|---|
| `src/main.tsx` | 진입점. Astryx 기본 CSS 와 테마를 싣고 `Theme` 으로 감싼다 |
| `src/app/page.tsx` | 지금 보이는 화면. Astryx `form-wizard` 템플릿 원본 그대로 |
| `src/themes/interx-theme.ts` | 테마 설정 원본(neutral 상속, 덮어쓴 값 없음). 같은 폴더의 `interx.css` · `interx.js` 는 `theme build` 산출물 |
| `astryx.config.mjs` | Astryx CLI 가 저장한 설정(스킬 위치) |
| `.claude/skills/astryx-project/`, `.agents/skills/astryx-project/` | Astryx 공식 에이전트 스킬. `npx astryx init` 이 관리한다 |

## 어디서 시작하나

```
npm install
npm run dev
```

브라우저로 `http://localhost:5180` (포트는 `vite.config.ts` 에 고정, 점유 중이면 바로 에러). 테마를 바꾸면 `npx astryx theme build src/themes/interx-theme.ts`. 상태 점검은 `npx astryx doctor`.

화면 설계 · 테마 결정 기록은 이 저장소 밖 `P018-itsm/design/` 에 있다(`screens.md`, `tokens/theme.md`).
