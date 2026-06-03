#!/usr/bin/env python3
"""렌더된 컷들을 세로 스크롤 웹툰 한 줄(strip)로 이어붙인다.

cut_id 알파벳 순으로 정렬해 위→아래로 쌓는다. 컷 사이 여백(gutter)을 둔다.

사용 전: pip install pillow
예시:
    python stitch.py --dir _workspace/06_renders/ep01 \
        --out _workspace/06_renders/ep01_strip.png --gutter 24
"""
import argparse
import glob
import os
import sys


def main():
    p = argparse.ArgumentParser(description="컷 PNG들을 세로로 이어붙여 웹툰 strip 생성")
    p.add_argument("--dir", required=True, help="컷 PNG들이 있는 디렉토리")
    p.add_argument("--out", required=True, help="저장할 strip PNG 경로")
    p.add_argument("--gutter", type=int, default=24, help="컷 사이 세로 여백(px)")
    p.add_argument("--bg", default="white", help="여백 배경색")
    args = p.parse_args()

    try:
        from PIL import Image
    except ImportError:
        sys.exit("ERROR: pillow 패키지가 없습니다. `pip install pillow` 후 다시 실행하세요.")

    paths = sorted(glob.glob(os.path.join(args.dir, "*.png")))
    if not paths:
        sys.exit(f"ERROR: {args.dir} 에 PNG가 없습니다.")

    imgs = [Image.open(pth).convert("RGB") for pth in paths]
    width = max(im.width for im in imgs)
    total_h = sum(im.height for im in imgs) + args.gutter * (len(imgs) - 1)

    strip = Image.new("RGB", (width, total_h), args.bg)
    y = 0
    for im in imgs:
        x = (width - im.width) // 2  # 가운데 정렬
        strip.paste(im, (x, y))
        y += im.height + args.gutter

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    strip.save(args.out)
    print(f"OK: {args.out} ({len(imgs)}컷, {width}x{total_h})")


if __name__ == "__main__":
    main()
