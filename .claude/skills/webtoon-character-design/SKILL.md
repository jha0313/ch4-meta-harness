---
name: webtoon-character-design
description: 웹툰 등장인물의 외형을 컷마다 동일하게 재현하도록 "외형 고정 토큰"(영문, 재현 가능한 구체어)을 정의하고 캐릭터 레퍼런스 시트를 OpenAI 이미지 API로 렌더링하는 스킬. 캐릭터 디자인, 캐릭터 시트, 인물 비주얼 설정, 외형 일관성 토큰 작성을 다룬다. '캐릭터 디자인', '캐릭터 시트 만들어줘', '인물 외형 잡아줘', '레퍼런스 만들어줘', '이 캐릭터 외형 바꿔줘' 같은 요청에 반드시 트리거할 것. webtoon-character-designer 에이전트가 사용.
---

# 웹툰 캐릭터 디자인

캐릭터가 **모든 컷에서 같은 사람으로 보이게** 하는 것이 목표다. 두 산출물을 만든다: ① 외형 고정 토큰(텍스트), ② 레퍼런스 시트(이미지).

## 외형 고정 토큰 — 가장 중요

모든 컷 프롬프트에 **그대로 복사**되어 들어가는 영문 문자열. 모델은 동일한 토큰에만 동일 외형을 재현하므로, 토큰은 재현 가능한 구체어로 못박는다.

**나쁜 예:** `pretty girl with nice hair` (매번 다르게 그려짐)
**좋은 예:** `Jiwoo: 17yo girl, round face, fair skin, large almond-shaped dark-brown eyes, straight black shoulder-length hair with blunt bangs, slim build, wears oversized navy school cardigan over white shirt, small mole under left eye`

반드시 포함:
- 성별 · 연령대
- 헤어: 색 / 길이 / 스타일
- 눈: 색 / 형태
- 얼굴형 / 피부톤
- 체형 / 키 인상
- **시그니처 의상** (기본 복장)
- 식별 표식 (점·흉터·안경·액세서리 등 — 있으면 일관성에 큰 도움)

**토큰에 넣지 않는 것:** 표정·포즈·의상 변형 — 이건 컷마다 달라지는 변수다. 토큰은 "항상 같은 것"만.

토큰은 spec 파일에 **한 줄 코드블록**으로 넣어 비주얼 프로듀서가 복사하기 쉽게 한다.

## 스타일 앵커는 공통

화풍(스타일 앵커)은 기획서 아트 디렉션을 따른다. 캐릭터마다 다른 화풍을 쓰지 않는다 — 한 작품은 한 화풍.

## 레퍼런스 시트 렌더링

`webtoon-image-prompting` 스킬의 `scripts/render.py`로 캐릭터 기준 이미지를 1회 렌더한다:
- 단일 캐릭터, **정면 + 상반신**, **중립 표정**, 깔끔한 흰/단색 배경.
- 프롬프트 = 스타일 앵커 + 그 캐릭터의 외형 고정 토큰 + `character reference sheet, neutral expression, front view, plain white background, full character visible`.
- 저장: `_workspace/03_character_{name}_ref.png`

이 이미지는 이후 모든 컷 렌더에서 `--refs`로 주입되어 외형을 고정한다 — 그래서 레퍼런스 자체의 품질이 중요하다. 마음에 안 들면 토큰을 다듬어 재렌더한다.

## 출력

캐릭터별로:
- `_workspace/03_character_{name}_spec.md` — 한국어 성격·배경·관계 + `## Locked Appearance Tokens` 코드블록(영문)
- `_workspace/03_character_{name}_ref.png` — 레퍼런스 시트

## 렌더 실패 시

`OPENAI_API_KEY` 미설정 등으로 렌더가 안 되면 **토큰 텍스트만이라도 완성**해 저장한다. 토큰만 있어도 비주얼 프로듀서가 작화를 시작할 수 있다. 실패는 spec 상단에 명시하고 리더에게 보고한다.

## 토큰 변경 시 주의

이미 렌더된 컷이 있는 상태에서 토큰을 바꾸면 그 캐릭터가 나온 모든 컷의 외형이 어긋난다. 토큰 변경 시 반드시 비주얼 프로듀서·QA에게 통지해 영향 컷 재렌더를 판단하게 한다.
