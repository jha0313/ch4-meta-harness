---
name: webtoon-image-prompting
description: 웹툰 콘티 컷을 OpenAI 이미지 생성용 영문 프롬프트로 변환하고, 캐릭터 외형 고정 토큰·레퍼런스 시트·스타일 앵커를 주입해 일관성 있게 실제 이미지를 렌더링하는 스킬. 컷별 프롬프트 작성, 캐릭터 일관성 유지, OpenAI images API 호출(generations/edits), 세로 웹툰 비율 처리, 컷 strip 조립을 다룬다. '컷 렌더링', '웹툰 컷 이미지 생성', '작화', '컷 이미지 프롬프트 만들어줘', '웹툰 그림 뽑아줘', '다시 렌더', '이 컷만 재생성' 같은 요청에 반드시 트리거할 것. 단, 웹툰 맥락이 아닌 일반 이미지 생성 요청에는 트리거하지 말 것. webtoon-visual-producer 에이전트가 사용.
---

# 웹툰 이미지 프롬프팅 & 렌더링

콘티의 각 컷을 **일관성 있는 이미지**로 만든다. 가장 어려운 문제는 "같은 캐릭터가 컷마다 다르게 보이는 것"이며, 이 스킬의 모든 규칙은 그 일관성을 지키기 위해 존재한다.

## 프롬프트 = 4개 블록의 조합

모든 컷 프롬프트는 아래 순서로 조립한다. 앞 두 블록은 **고정**(컷마다 동일), 뒤 두 블록은 **변수**(컷마다 변함):

```
[1. 스타일 앵커]  +  [2. 외형 고정 토큰(등장 캐릭터 전부)]  +  [3. 컷 변수]  +  [4. 포맷 지시]
```

1. **스타일 앵커 (고정):** 기획서 아트 디렉션에서 가져온 전역 화풍. 예: `Korean webtoon style, clean digital line art, soft cell shading, bright flat colors, web-comic aesthetic`. 모든 컷에 **글자 그대로 동일하게** 넣는다 — 이게 흔들리면 화풍이 컷마다 달라진다.
2. **외형 고정 토큰 (고정):** 디자이너가 캐릭터 spec에 정의한 문자열을 **복사**한다. 절대 의역·요약·재작성하지 않는다. 등장 캐릭터가 여럿이면 모두 나열하되, 누가 누구인지 명확히(`Jiwoo (round face, ...)`, `Minho (...)`).
3. **컷 변수 (변함):** 콘티가 지정한 그 컷만의 것 — 샷 종류, 표정, 포즈, 시선, 동작, 배경, 시간대, 조명, 감정.
4. **포맷 지시 (거의 고정):** 세로 비율, 그리고 **"no text, no speech bubbles, leave clear space for dialogue at {위치}"**. 한글 텍스트는 모델이 깨뜨리므로 반드시 텍스트를 빼고 대사 공간만 비운다.

> Why "토큰을 그대로 복사"인가: 이미지 모델은 같은 입력 토큰에 대해서만 같은 외형을 재현한다. "검은 단발"을 어떤 컷은 "black bob", 어떤 컷은 "dark short hair"로 쓰면 모델은 다른 사람으로 그린다. 문자열 동일성이 곧 캐릭터 동일성이다.

## 캐릭터 일관성 — 레퍼런스 주입

토큰만으로는 부족하다. 캐릭터가 등장하는 컷은 **그 캐릭터의 레퍼런스 시트 이미지를 같이 넣어** 렌더한다 (`images/edits`). 모델이 레퍼런스의 외형에 앵커링한다.

- 컷에 등장하는 캐릭터의 `_workspace/03_character_{name}_ref.png`를 `--refs`로 전달.
- 캐릭터 없는 순수 배경/설정 컷은 레퍼런스 없이 생성(`images/generations`).
- 여러 캐릭터가 한 컷에 있으면 레퍼런스를 쉼표로 여러 개 전달.

## 렌더 실행 — `scripts/render.py`

번들된 스크립트를 사용한다 (직접 API 코드를 작성하지 말 것 — 멱등성·에러 처리가 이미 들어있다).

```bash
# 의존성은 프로젝트 루트 venv(.venv)에 설치한다 (Homebrew 파이썬의 전역 설치 제한 회피):
#   python3 -m venv .venv && .venv/bin/pip install openai pillow   # 최초 1회
# 이후 render.py/stitch.py는 .venv/bin/python 으로 실행한다(전역에 깔았다면 그냥 python).
# 항상 프로젝트 루트에서 실행하고, 스크립트는 .claude/skills/webtoon-image-prompting/scripts/ 경로로 호출한다.
# 키 주입: 프로젝트 루트 .env에 OPENAI_API_KEY=... 를 넣으면 render.py가 자동 로드한다.
# (.env가 우선 탐색되며, 이미 export된 환경변수가 있으면 그쪽이 우선)

# 캐릭터 등장 컷 (레퍼런스로 외형 고정)
.venv/bin/python .claude/skills/webtoon-image-prompting/scripts/render.py --prompt-file /tmp/p.txt \
  --out _workspace/06_renders/ep01/ep01_cut_001.png \
  --refs _workspace/03_character_doha_ref.png --size 1024x1536 --quality medium

# 배경 컷 (레퍼런스 없음, 와이드)
.venv/bin/python .claude/skills/webtoon-image-prompting/scripts/render.py --prompt "wide establishing shot ..." \
  --out _workspace/06_renders/ep01/ep01_cut_002.png --size 1536x1024
```

기본 사이즈는 `1024x1536`(세로). 와이드 설정샷만 `1536x1024`.

## 병렬 렌더링

컷 렌더는 서로 독립적이므로 **동시에** 처리해 시간을 줄인다. 컷 묶음을 백그라운드로 띄우거나, 여러 컷을 한 번에 렌더 호출한다. 단, OpenAI rate limit을 고려해 한 번에 4~8개 정도로 묶는다.

## 출력 보존

- 컷별 최종 영문 프롬프트와 사용한 레퍼런스를 `_workspace/05_prompts_ep{NN}.md`에 cut_id별로 기록한다. **렌더가 실패해도 프롬프트는 반드시 남긴다** — 키 주입 후 재실행 시 그대로 재사용한다.
- 멱등성: 이미 존재하는 컷 PNG는 다시 렌더하지 않는다. 누락·실패·수정 요청된 cut_id만 렌더한다.

## 조립 (선택)

회차 컷이 다 렌더되면 `scripts/stitch.py`로 세로 strip을 만들어 미리보기를 제공한다:

```bash
.venv/bin/python .claude/skills/webtoon-image-prompting/scripts/stitch.py --dir _workspace/06_renders/ep01 --out _workspace/06_renders/ep01_strip.png
```

## 한글 식자 한계 — 반드시 알릴 것

이미지 모델은 한글 텍스트를 안정적으로 렌더하지 못한다. 따라서 **말풍선/대사는 이미지에 넣지 않고** 빈 공간만 확보한다. 최종 식자(레터링)는 별도 단계(수작업 또는 전용 도구)가 필요하며, 이 점을 산출물 보고에 명시한다.
