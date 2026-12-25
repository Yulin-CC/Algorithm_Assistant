"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 构造带上下文的单目标证据图，严格解析类别判定。
# @Command: 由 clean-class/run.py 调用
"""
import json
import os
import re
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


def render_context(source, row, ratio):
    x, y, right, bottom = row["xyxy"]
    # 贴边的浮点噪声不足 1 像素时收到图像边上，超出 1 像素仍拒绝。
    if -1 < x < 0:
        x = 0
    if -1 < y < 0:
        y = 0
    if source.width < right < source.width + 1:
        right = source.width
    if source.height < bottom < source.height + 1:
        bottom = source.height
    if not (0 <= x < right <= source.width and 0 <= y < bottom <= source.height):
        raise ValueError("目标框越界")
    dx = max(4, (right - x) * (ratio - 1) / 2)
    dy = max(4, (bottom - y) * (ratio - 1) / 2)
    left, top = max(0, int(x - dx)), max(0, int(y - dy))
    crop_right = min(source.width, int(right + dx))
    crop_bottom = min(source.height, int(bottom + dy))
    patch = source.crop((left, top, crop_right, crop_bottom)).convert("RGB")
    rel = (x - left, y - top, right - left, bottom - top)
    ImageDraw.Draw(patch).rectangle(rel, outline="red")
    before = patch.size
    patch.thumbnail((1280, 1280))
    after = patch.size
    scale_x = after[0] / before[0]
    scale_y = after[1] / before[1]
    bbox_in_crop = [rel[0] * scale_x, rel[1] * scale_y, rel[2] * scale_x, rel[3] * scale_y]
    return patch, [left, top, crop_right, crop_bottom], bbox_in_crop


def strip_markdown_fence(raw):
    if not isinstance(raw, str):
        return raw
    text = raw.strip().lstrip("\ufeff")
    if not text.startswith("```"):
        return raw
    body = text[3:].lstrip()
    if body[:1].isalpha():
        end = 0
        while end < len(body) and (body[end].isalnum() or body[end] in "-_"):
            end += 1
        if end and (end == len(body) or body[end].isspace() or body[end] in "{[`"):
            body = body[end:]
    body = body.strip()
    if body.endswith("```"):
        body = body[:-3].rstrip()
    return body.strip()


def extract_json_object(text):
    start = text.find("{")
    payload = text
    offset = start
    if start < 0:
        quoted = re.search(r'"decision"\s*:', text)
        if not quoted:
            return None
        payload = "{" + text[quoted.start():]
        offset = 0
    try:
        data, end = json.JSONDecoder().raw_decode(payload[offset:])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    reason = data.get("reason")
    if isinstance(reason, str) and reason.strip():
        return data
    tail = payload[offset + end:].strip().strip(",; ")
    tail = re.sub(r"\s+", " ", tail).strip(" \n\r\t\"'")
    if tail:
        data = dict(data)
        data["reason"] = tail
        return data
    prose = parse_prose_verdict(text)
    if prose and prose.get("reason"):
        data = dict(data)
        data["reason"] = prose["reason"]
        return data
    return data


def parse_prose_verdict(text):
    match = re.search(r"(?:结论|decision)\s*[:：]\s*(keep|reject|unsure)\b", text, re.I)
    if not match:
        return None
    reason_match = re.search(r"(?:理由|reason)\s*[:：]\s*(.+)", text, re.S | re.I)
    reason = reason_match.group(1).strip() if reason_match else text[match.end():].strip()
    reason = re.sub(r"\s+", " ", reason).strip(" \n\r\t\"'")
    if not reason:
        return None
    return dict(decision=match.group(1).lower(), reason=reason)


def parse_verdict(raw):
    text = strip_markdown_fence(raw)
    if not isinstance(text, str):
        raise ValueError("模型判定无效")
    data = extract_json_object(text) or parse_prose_verdict(text)
    if not isinstance(data, dict) or data.get("decision") not in ("keep", "reject", "unsure"):
        if isinstance(text, str) and text.lstrip()[:1] not in "{[`":
            raise json.JSONDecodeError("模型判定无效", text, 0)
        raise ValueError("模型判定无效")
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("缺少判定依据")
    return dict(decision=data["decision"], reason=reason.strip(), raw=raw)


def review(client, image, row, prompt, ratio, target=None):
    with Image.open(image) as source:
        patch, _crop_bbox, _bbox_in_crop = render_context(source, row, ratio)
    if target is None:
        handle, path = tempfile.mkstemp(suffix=".jpg")
        os.close(handle)
        target = Path(path)
        try:
            patch.save(target)
            raw = client.describe_image(str(target), prompt, temperature=0, max_tokens=320)
        finally:
            target.unlink(missing_ok=True)
        return parse_verdict(raw)
    patch.save(target)
    raw = client.describe_image(str(target), prompt, temperature=0, max_tokens=320)
    return parse_verdict(raw)
