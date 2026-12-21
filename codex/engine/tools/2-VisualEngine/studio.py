"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 将已审核候选映射到视觉审阅与矩形修订界面，只写独立人工决定。
# @Command: py -3 engine/workflows/clean-class/run.py CONFIG.yaml visual
"""
import base64
import hashlib
import io
import webbrowser
from pathlib import Path

from PIL import Image, ImageDraw

from http_view import make_server
from visual_engine import image_path


class Studio:
    def __init__(self, session):
        self.session = session
        self.files = {}
        self.groups = {}
        for key, row in session.rows.items():
            name = row["image"]
            self.files.setdefault(name, image_path(session.root, row))
            self.groups.setdefault(name, []).append(key)
        self.hashes = {n: hashlib.sha256(p.read_bytes()).digest() for n,p in self.files.items()}

    def read(self, name):
        data = self.files[name].read_bytes()
        if hashlib.sha256(data).digest() != self.hashes[name]:
            raise ValueError("图片已变化，请重新核对数据")
        return data

    def item(self, key):
        row = self.session.rows[key]
        choice = self.session.state["choices"].get(key, {})
        action = choice.get("action", "pending")
        return dict(id=key, name=row["image"], index=self.groups[row["image"]].index(key),
                    origin="pseudo", label=row["label"], decision=row["decision"],
                    reason=row["reason"], box=choice.get("xyxy", row["xyxy"]),
                    status="keep" if action == "revise" else action)

    def handle(self, route, form):
        state = self.session.state
        op = form["op"]
        if form.get("layer") != "bbox":
            raise ValueError("只支持矩形框")
        if route == "/edit":
            return self.editor(form)
        if op == "list":
            return dict(items=[self.item(k) for k in self.session.rows], dataset=self.session.root.name,
                        report=True, revision=state["revision"], complete=state["complete"])
        if form.get("revision") != state["revision"]:
            raise ValueError("结果已变化，请刷新")
        if op == "finish":
            self.session.persist(state["choices"], True)
            return True
        batch = form["items"]
        if not 1 <= len(batch) <= 60 or len({x["id"] for x in batch}) != len(batch):
            raise ValueError("请检查所选目标")
        items = [self.item(x["id"]) for x in batch]
        if any(x["name"] != y["name"] or x["status"] != y["status"] for x,y in zip(batch,items)):
            raise ValueError("目标已变化，请刷新")
        if op in ("thumb", "full"):
            return [render_picture(Image.open(io.BytesIO(self.read(x["name"]))), dict(x, points=[]),
                                   op == "full") for x in items]
        if op != "save":
            raise ValueError("不支持此操作")
        actions = form["outcomes"] if form["status"] == "page" else [form["status"]] * len(items)
        if len(actions) != len(items):
            raise ValueError("决定数量不符")
        choices = state["choices"].copy()
        for x, action in zip(items, actions):
            key = x["id"]
            if action == "pending":
                choices.pop(key, None)
            elif action in ("keep","remove"):
                if action != "keep" or x["status"] != "keep":
                    choices[key] = dict(action=action)
            else:
                raise ValueError("未知决定")
        self.session.persist(choices)
        return self.session.state["revision"]

    def editor(self, form):
        state = self.session.state
        if form["op"] == "list":
            return dict(names=list(self.groups), marked=[Path(n).stem.casefold() for n in self.groups])
        name = form["name"]
        data = self.read(name)
        items = [self.item(k) for k in self.groups[name]]
        if form["op"] == "load":
            with Image.open(io.BytesIO(data)) as im:
                src = "data:" + Image.MIME[im.format] + ";base64," + base64.b64encode(data).decode()
                shapes = [dict(label=x["label"], shape_type="rectangle", description="pseudo",
                               points=[x["box"][:2], x["box"][2:]], flags={}, candidate=x["id"])
                          for x in items]
                return dict(src=src, w=im.width, h=im.height, shapes=shapes, deleted=[], rev=state["revision"])
        if form["op"] != "write" or form["rev"] != state["revision"]:
            raise ValueError("结果已变化，请刷新")
        if len(form["shapes"]) != len(items):
            raise ValueError("类别清洗只允许修订已有矩形，请在审阅页处理误检")
        choices = state["choices"].copy()
        for x, shape in zip(items, form["shapes"]):
            if x["id"] != shape.get("candidate") or shape["label"] != x["label"]:
                raise ValueError("类别清洗不可替换目标或类别")
            (a,b),(c,d) = shape["points"]
            box = [min(a,c), min(b,d), max(a,c), max(b,d)]
            if box != x["box"]:
                choices[x["id"]] = dict(action="revise", xyxy=box)
            elif shape.get("flags",{}).get("human_class_confirmed") and x["status"] != "keep":
                choices[x["id"]] = dict(action="keep")
        self.session.persist(choices)
        return dict(rev=self.session.state["revision"])


def launch(session, browser):
    with make_server(Path(__file__).with_name("web"), Studio(session).handle) as server:
        url = f"http://127.0.0.1:{server.server_port}/review"
        print(url, flush=True)
        if browser:
            webbrowser.open(url)
        server.serve_forever()


# Adapted from VLLabel review.py, render_picture.
def render_picture(image,item,full):
    x, y, a, b = item['box']
    pad = max(10, max(a-x, b-y)*.32)
    left, top, right, bottom = (0, 0, *image.size) if full else (
        max(0, int(x-pad)), max(0, int(y-pad)), min(image.width, int(a+pad)), min(image.height, int(b+pad)))
    if right <= left or bottom <= top:
        raise ValueError('目标在图像外')
    crop = image.crop((left, top, right, bottom)).convert('RGB')
    size = 1920 if full else 420
    crop.thumbnail((size, size))
    def point(u, v):
        return ((u-left)*crop.width/(right-left), (v-top)*crop.height/(bottom-top))
    draw = ImageDraw.Draw(crop)
    style = dict(outline='#00edfc', width=3 if full else 1)
    if item['points']:
        draw.polygon([point(*p) for p in item['points']], **style)
    else:
        draw.rectangle([point(x,y), point(a,b)], **style)
    stream = io.BytesIO()
    crop.save(stream, 'JPEG', quality=91)
    return 'data:image/jpeg;base64,' + base64.b64encode(stream.getvalue()).decode()
