"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 构造带上下文的单目标证据图，严格解析类别判定。
# @Command: 由 clean-class/run.py 调用
"""
import json
from PIL import Image, ImageDraw


def review(client, image, row, prompt, ratio, target):
    x, y, right, bottom = row["xyxy"]
    with Image.open(image) as source:
        if not (0 <= x < right <= source.width and 0 <= y < bottom <= source.height):
            raise ValueError("目标框越界")
        dx = max(4, (right - x) * (ratio - 1) / 2)
        dy = max(4, (bottom - y) * (ratio - 1) / 2)
        left, top = max(0, int(x - dx)), max(0, int(y - dy))
        patch = source.crop((left, top, min(source.width, int(right + dx)),
                             min(source.height, int(bottom + dy)))).convert("RGB")
    ImageDraw.Draw(patch).rectangle((x-left, y-top, right-left, bottom-top), outline="red")
    patch.thumbnail((1280, 1280))
    patch.save(target)
    raw = client.describe_image(str(target), prompt, temperature=0, max_tokens=160)
    payload = raw.strip()
    lines = payload.splitlines()
    if len(lines) >= 3 and lines[0].lower() in ("```json", "```") and lines[-1] == "```":
        payload = "\n".join(lines[1:-1])
    data = json.loads(payload)
    if not isinstance(data, dict) or data.get("decision") not in ("keep", "reject", "unsure"):
        raise ValueError("模型判定无效")
    if not isinstance(data.get("reason"), str) or not data["reason"].strip():
        raise ValueError("缺少判定依据")
    return dict(decision=data["decision"], reason=data["reason"], raw=raw)
