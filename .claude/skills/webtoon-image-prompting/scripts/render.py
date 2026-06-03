#!/usr/bin/env python3
"""웹툰 컷 렌더러 — OpenAI 이미지 생성 API 래퍼.

캐릭터 레퍼런스가 있으면 images/edits(레퍼런스 기반, 외형 고정에 유리),
없으면 images/generations로 렌더한다. 결과는 PNG로 저장.

사용 전:
    pip install openai
    export OPENAI_API_KEY=sk-...
    # (선택) export OPENAI_IMAGE_MODEL=gpt-image-2   # 접근 가능한 정확한 모델 id

예시:
    # 캐릭터 등장 컷 (레퍼런스로 외형 고정)
    python render.py --prompt-file prompt.txt \
        --out _workspace/06_renders/ep01/ep01_cut_001.png \
        --refs _workspace/03_character_jiwoo_ref.png,_workspace/03_character_minho_ref.png

    # 배경/설정 컷 (레퍼런스 없음)
    python render.py --prompt "wide establishing shot, ..." \
        --out _workspace/06_renders/ep01/ep01_cut_002.png --size 1536x1024
"""
import argparse
import base64
import os
import sys


def load_prompt(args):
    if args.prompt_file:
        with open(args.prompt_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    if args.prompt:
        return args.prompt
    sys.exit("ERROR: --prompt 또는 --prompt-file 중 하나는 필요합니다.")


def load_env_file():
    """프로젝트 루트의 .env를 찾아 환경변수로 로드한다. cwd와 스크립트 위치에서
    각각 상위로 올라가며 탐색하고, 이미 설정된 환경변수는 덮어쓰지 않는다(환경변수 우선)."""
    for start in (os.getcwd(), os.path.dirname(os.path.abspath(__file__))):
        d = start
        while True:
            candidate = os.path.join(d, ".env")
            if os.path.isfile(candidate):
                with open(candidate, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#") or "=" not in line:
                            continue
                        key, _, val = line.partition("=")
                        key = key.strip()
                        val = val.strip().strip('"').strip("'")
                        if key and key not in os.environ:
                            os.environ[key] = val
                return candidate
            parent = os.path.dirname(d)
            if parent == d:
                break
            d = parent
    return None


def main():
    load_env_file()  # .env가 있으면 먼저 로드 (모델 기본값·API 키 체크에 반영)
    p = argparse.ArgumentParser(description="웹툰 컷을 OpenAI 이미지 API로 렌더링")
    p.add_argument("--prompt", help="영문 이미지 프롬프트 (직접 전달)")
    p.add_argument("--prompt-file", help="프롬프트를 담은 텍스트 파일 경로")
    p.add_argument("--out", required=True, help="저장할 PNG 경로")
    p.add_argument("--refs", default="", help="캐릭터 레퍼런스 PNG 경로들 (쉼표 구분). 주면 images/edits 사용")
    p.add_argument("--size", default="1024x1536", help="이미지 크기 (세로 웹툰 기본 1024x1536)")
    p.add_argument("--quality", default="high", choices=["low", "medium", "high", "auto"])
    p.add_argument("--model", default=os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1"),
                   help="이미지 모델 id (env OPENAI_IMAGE_MODEL로도 지정 가능)")
    args = p.parse_args()

    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("ERROR: OPENAI_API_KEY 환경변수가 설정되지 않았습니다. 렌더를 건너뛰고 프롬프트만 보존하세요.")

    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("ERROR: openai 패키지가 없습니다. `pip install openai` 후 다시 실행하세요.")

    prompt = load_prompt(args)
    client = OpenAI()
    refs = [r.strip() for r in args.refs.split(",") if r.strip()]

    try:
        if refs:
            missing = [r for r in refs if not os.path.exists(r)]
            if missing:
                sys.exit(f"ERROR: 레퍼런스 파일 없음: {missing}")
            files = [open(r, "rb") for r in refs]
            try:
                result = client.images.edit(
                    model=args.model, image=files, prompt=prompt,
                    size=args.size, quality=args.quality, n=1,
                )
            finally:
                for f in files:
                    f.close()
        else:
            result = client.images.generate(
                model=args.model, prompt=prompt,
                size=args.size, quality=args.quality, n=1,
            )
    except Exception as e:  # noqa: BLE001 — API 오류는 호출자에게 그대로 보고
        sys.exit(f"ERROR: 렌더 실패 ({type(e).__name__}): {e}")

    b64 = result.data[0].b64_json
    if not b64:
        sys.exit("ERROR: 응답에 이미지 데이터(b64_json)가 없습니다.")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "wb") as f:
        f.write(base64.b64decode(b64))
    print(f"OK: {args.out} ({args.size}, model={args.model}, refs={len(refs)})")


if __name__ == "__main__":
    main()
