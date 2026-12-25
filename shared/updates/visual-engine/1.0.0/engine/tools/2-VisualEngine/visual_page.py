"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: VisualEngine 的本地审阅界面模板，无外部资源。
# @Command: py -3 visual_engine.py --help
"""
PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>视觉复核</title>
  <style>
    :root {
      --bg: #eef6fb;
      --panel: #ffffff;
      --ink: #1c3344;
      --muted: #5b7384;
      --line: #d5e6f0;
      --blue: #2f7fb8;
      --blue-soft: #d7ecf7;
      --keep: #2a8f6a;
      --reject: #c45c4a;
      --unsure: #b8862a;
      --shadow: 0 8px 24px rgba(47, 90, 120, 0.08);
      --radius: 10px;
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; margin: 0; }
    body {
      font: 13px/1.45 "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      color: var(--ink);
      background: linear-gradient(180deg, #f7fbfe 0%, var(--bg) 100%);
      overflow: hidden;
    }
    .app {
      display: grid;
      grid-template-rows: 48px 1fr;
      height: 100%;
    }
    header {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 0 14px;
      background: var(--panel);
      border-bottom: 1px solid var(--line);
      box-shadow: var(--shadow);
    }
    h1 { font-size: 15px; margin: 0; font-weight: 650; letter-spacing: 0.02em; }
    #demoBanner {
      display: none;
      background: var(--blue-soft);
      color: var(--blue);
      padding: 3px 10px;
      border-radius: 999px;
      font-weight: 600;
    }
    #demoBanner.show { display: inline-flex; }
    .spacer { flex: 1; }
    .status {
      color: var(--muted);
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .layout {
      display: grid;
      grid-template-columns: 1fr 320px;
      min-height: 0;
    }
    .stage {
      min-width: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 14px;
    }
    .canvas-wrap {
      position: relative;
      display: inline-block;
      max-width: 100%;
      max-height: 100%;
      line-height: 0;
      background: #f4f9fc;
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
    }
    #photo {
      display: block;
      max-width: calc(100vw - 348px);
      max-height: calc(100vh - 76px);
      user-select: none;
      -webkit-user-drag: none;
    }
    #overlay {
      position: absolute;
      left: 0;
      top: 0;
      pointer-events: none;
    }
    #overlay.drawing { pointer-events: auto; cursor: crosshair; }
    aside {
      background: var(--panel);
      border-left: 1px solid var(--line);
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      min-height: 0;
      overflow: auto;
    }
    .card {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px;
      background: #fbfdfe;
    }
    .card h2 {
      margin: 0 0 8px;
      font-size: 12px;
      color: var(--muted);
      font-weight: 650;
    }
    .filters { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip {
      border: 1px solid var(--line);
      background: #fff;
      color: var(--ink);
      border-radius: 999px;
      padding: 3px 9px;
      cursor: pointer;
    }
    .chip.active { background: var(--blue-soft); border-color: #b7d7ea; color: var(--blue); font-weight: 650; }
    .counts { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; color: var(--muted); }
    .counts b { color: var(--ink); }
    .meta { display: grid; gap: 6px; }
    .meta-row {
      display: grid;
      grid-template-columns: 36px minmax(0, 1fr);
      gap: 8px;
      align-items: center;
    }
    .k { color: var(--muted); }
    .ellip {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .reason {
      white-space: pre-wrap;
      word-break: break-word;
      min-height: 2.6em;
    }
    .actions, .nav { display: flex; flex-wrap: wrap; gap: 6px; }
    button {
      border: 1px solid var(--line);
      background: #fff;
      color: var(--ink);
      border-radius: 7px;
      padding: 6px 10px;
      cursor: pointer;
    }
    button:hover:not(:disabled) { background: #f3f9fc; }
    button:disabled { opacity: 0.45; cursor: not-allowed; }
    #keep { border-color: #b7e0cf; color: var(--keep); }
    #remove { border-color: #efc4bc; color: var(--reject); }
    #edit, #saveBox { border-color: #c9dceb; color: var(--blue); }
    #finish { background: var(--blue); color: #fff; border-color: var(--blue); }
    .tag {
      display: inline-block;
      padding: 1px 7px;
      border-radius: 999px;
      font-weight: 650;
    }
    .tag.keep { background: #e5f6ee; color: var(--keep); }
    .tag.reject { background: #fbeceb; color: var(--reject); }
    .tag.unsure { background: #f8f0dc; color: var(--unsure); }
    @media (max-width: 720px) {
      .layout {grid-template-columns:1fr;grid-template-rows:42% 58%}
      #photo {max-width:calc(100vw - 32px);max-height:calc(42vh - 54px)}
      aside {border-left:none;border-top:1px solid var(--line)}
      header {gap:5px;padding:0 8px}
      h1,#finish,#demoBanner {white-space:nowrap}
    }
  </style>
</head>
<body>
  <div class="app">
    <header>
      <h1>视觉复核</h1>
      <div id="demoBanner">演示模式</div>
      <div class="spacer"></div>
      <div id="status" class="status"></div>
      <button id="finish" type="button">完成复核</button>
    </header>
    <div class="layout">
      <main class="stage">
        <div class="canvas-wrap" id="wrap">
          <img id="photo" alt="复核图像" />
          <canvas id="overlay"></canvas>
        </div>
      </main>
      <aside>
        <div class="card">
          <h2>筛选建议</h2>
          <div class="filters">
            <button type="button" class="chip active" data-filter="all">全部</button>
            <button type="button" class="chip" data-filter="keep">保留</button>
            <button type="button" class="chip" data-filter="reject">剔除</button>
            <button type="button" class="chip" data-filter="unsure">待定</button>
          </div>
        </div>
        <div class="card">
          <h2>建议分布与审阅进度</h2>
          <div class="counts">
            <div>保留 <b id="cKeep">0</b></div>
            <div>剔除 <b id="cReject">0</b></div>
            <div>待定 <b id="cUnsure">0</b></div>
            <div>已审 <b id="cDone">0</b></div>
          </div>
        </div>
        <div class="card">
          <h2>当前条目</h2>
          <div class="meta">
            <div class="meta-row"><span class="k">编号</span> <span id="rowId" class="ellip"></span></div>
            <div class="meta-row"><span class="k">文件</span> <span id="rowImage" class="ellip"></span></div>
            <div class="meta-row"><span class="k">标签</span> <span id="rowLabel" class="ellip"></span></div>
            <div class="meta-row"><span class="k">建议</span> <span id="rowDecision"></span></div>
            <div class="meta-row"><span class="k">判定</span> <span id="rowChoice"></span></div>
          </div>
        </div>
        <div class="card">
          <h2>原因</h2>
          <div id="rowReason" class="reason"></div>
        </div>
        <div class="card">
          <h2>人工判定</h2>
          <div class="actions">
            <button id="keep" type="button">保留</button>
            <button id="remove" type="button">剔除</button>
            <button id="edit" type="button">改框</button>
            <button id="saveBox" type="button">保存框</button>
          </div>
        </div>
        <div class="nav">
          <button id="prev" type="button">上一张</button>
          <button id="next" type="button">下一张</button>
        </div>
      </aside>
    </div>
  </div>
  <script>
    const reviewHeaderValue = "__REVIEW_TOKEN__";
    const statusEl = document.getElementById("status");
    const wrap = document.getElementById("wrap");
    const photo = document.getElementById("photo");
    const overlay = document.getElementById("overlay");
    const ctx = overlay.getContext("2d");
    let state = { rows: [], choices: {}, revision: 0, complete: false, demo: false };
    let filter = "all";
    let index = 0;
    let drawing = false;
    let drag = null;
    let draftBox = null;
    let writeBusy = false;
    let imageReady = false;

    function setText(el, text) {
      el.textContent = text == null ? "" : String(text);
    }

    function showStatus(text) {
      setText(statusEl, text);
    }

    function currentVisible() {
      const rows = state.rows || [];
      if (filter === "all") return rows;
      return rows.filter((r) => r.decision === filter);
    }

    function currentRow() {
      const vis = currentVisible();
      if (!vis.length) return null;
      if (index < 0) index = 0;
      if (index >= vis.length) index = vis.length - 1;
      return vis[index];
    }

    function choiceOf(id) {
      const map = state.choices || {};
      return map[id] || null;
    }

    function allDecided() {
      const rows = state.rows || [];
      return rows.length > 0 && rows.every((r) => choiceOf(r.id));
    }

    function locked() {
      return !!state.complete;
    }

    function fileName(path) {
      const s = String(path || "");
      const parts = s.replace(/\\/g, "/").split("/");
      return parts[parts.length - 1] || s;
    }

    function applyState(next) {
      state = next;
      const vis = currentVisible();
      if (!vis.length) index = 0;
      else if (index >= vis.length) index = vis.length - 1;
      render();
    }

    async function loadState() {
      const res = await fetch("/state");
      const data = await res.json();
      if (data && data.error) {
        showStatus(data.error);
        return;
      }
      applyState(data);
    }

    async function postJson(url, body) {
      const res = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Review": reviewHeaderValue
        },
        body: JSON.stringify(body)
      });
      let data = null;
      try {
        data = await res.json();
      } catch (err) {
        throw new Error("响应无效");
      }
      if (!res.ok || (data && data.error)) {
        throw new Error((data && data.error) || ("写入失败 " + res.status));
      }
      return data;
    }

    function imageMatches(row) {
      return !!(row && imageReady && photo.getAttribute("data-id") === String(row.id) && photo.naturalWidth > 0);
    }

    async function sendChoice(payload) {
      const row = currentRow();
      if (locked() || writeBusy || !imageMatches(row)) return;
      writeBusy = true;
      showStatus("正在保存…");
      try {
        const next = await postJson("/choice", payload);
        applyState(next);
        showStatus("已保存");
      } catch (err) {
        showStatus(err.message || "写入失败");
      } finally {
        writeBusy = false;
        renderButtons();
      }
    }

    function boxFor(row) {
      if (draftBox) return draftBox;
      const ch = choiceOf(row.id);
      if (ch && ch.action === "revise" && Array.isArray(ch.xyxy) && ch.xyxy.length === 4) return ch.xyxy;
      return row.xyxy;
    }

    function clamp(n, lo, hi) {
      return Math.min(hi, Math.max(lo, n));
    }

    function normalizeBox(xyxy) {
      const nw = photo.naturalWidth;
      const nh = photo.naturalHeight;
      if (!xyxy || xyxy.length !== 4 || !nw || !nh) return null;
      const x1 = clamp(Number(xyxy[0]), 0, nw);
      const y1 = clamp(Number(xyxy[1]), 0, nh);
      const x2 = clamp(Number(xyxy[2]), 0, nw);
      const y2 = clamp(Number(xyxy[3]), 0, nh);
      const left = Math.min(x1, x2);
      const top = Math.min(y1, y2);
      const right = Math.max(x1, x2);
      const bottom = Math.max(y1, y2);
      if (!(right > left) || !(bottom > top)) return null;
      return [left, top, right, bottom];
    }

    function scale() {
      const nw = photo.naturalWidth || 1;
      const nh = photo.naturalHeight || 1;
      const dw = photo.clientWidth || 0;
      const dh = photo.clientHeight || 0;
      return { sx: dw / nw, sy: dh / nh, dw, dh };
    }

    function syncOverlay() {
      const dw = photo.clientWidth || 0;
      const dh = photo.clientHeight || 0;
      overlay.style.left = photo.offsetLeft + "px";
      overlay.style.top = photo.offsetTop + "px";
      overlay.style.width = dw + "px";
      overlay.style.height = dh + "px";
      overlay.width = dw;
      overlay.height = dh;
    }

    function drawBox(xyxy) {
      syncOverlay();
      const { sx, sy, dw, dh } = scale();
      ctx.clearRect(0, 0, dw, dh);
      if (!xyxy || xyxy.length !== 4 || !dw || !dh) return;
      const norm = normalizeBox(xyxy) || xyxy;
      const x1 = Math.min(norm[0], norm[2]) * sx;
      const y1 = Math.min(norm[1], norm[3]) * sy;
      const w = Math.abs(norm[2] - norm[0]) * sx;
      const h = Math.abs(norm[3] - norm[1]) * sy;
      ctx.fillStyle = "rgba(47, 127, 184, 0.16)";
      ctx.fillRect(x1, y1, w, h);
      ctx.strokeStyle = "#2f7fb8";
      ctx.lineWidth = 2;
      ctx.strokeRect(x1 + 0.5, y1 + 0.5, w, h);
    }

    function redraw() {
      const row = currentRow();
      if (row && imageMatches(row)) drawBox(boxFor(row));
    }

    function renderCounts() {
      const rows = state.rows || [];
      let keep = 0, reject = 0, unsure = 0, done = 0;
      for (const r of rows) {
        if (r.decision === "keep") keep += 1;
        else if (r.decision === "reject") reject += 1;
        else if (r.decision === "unsure") unsure += 1;
        if (choiceOf(r.id)) done += 1;
      }
      setText(document.getElementById("cKeep"), keep);
      setText(document.getElementById("cReject"), reject);
      setText(document.getElementById("cUnsure"), unsure);
      setText(document.getElementById("cDone"), done);
    }

    function decisionLabel(d) {
      if (d === "keep") return "保留";
      if (d === "reject") return "剔除";
      if (d === "unsure") return "待定";
      return d || "—";
    }

    function choiceLabel(ch) {
      if (!ch) return "未判定";
      if (ch.action === "keep") return "保留";
      if (ch.action === "remove") return "剔除";
      if (ch.action === "revise") return "改框";
      return ch.action;
    }

    function renderButtons() {
      const row = currentRow();
      const ready = imageMatches(row);
      const disable = !row || locked() || writeBusy || !ready;
      document.getElementById("keep").disabled = disable;
      document.getElementById("remove").disabled = disable || row.decision !== "reject";
      document.getElementById("edit").disabled = disable;
      document.getElementById("saveBox").disabled = disable || !normalizeBox(draftBox);
      document.getElementById("finish").disabled = locked() || writeBusy || !allDecided();
      document.getElementById("prev").disabled = !row || index <= 0;
      const vis = currentVisible();
      document.getElementById("next").disabled = !row || index >= vis.length - 1;
    }

    function clearPhoto() {
      imageReady = false;
      photo.removeAttribute("data-id");
      photo.removeAttribute("src");
      photo.removeAttribute("alt");
      photo.style.display = "none";
      overlay.width = 0;
      overlay.height = 0;
      overlay.style.width = "0px";
      overlay.style.height = "0px";
      ctx.clearRect(0, 0, 1, 1);
    }

    function render() {
      document.getElementById("demoBanner").classList.toggle("show", !!state.demo);
      renderCounts();
      const row = currentRow();
      if (!row) {
        clearPhoto();
        setText(document.getElementById("rowId"), "—");
        document.getElementById("rowId").removeAttribute("title");
        setText(document.getElementById("rowImage"), "");
        document.getElementById("rowImage").removeAttribute("title");
        setText(document.getElementById("rowLabel"), "暂无条目");
        document.getElementById("rowLabel").removeAttribute("title");
        document.getElementById("rowDecision").textContent = "";
        setText(document.getElementById("rowChoice"), "");
        setText(document.getElementById("rowReason"), "");
        overlay.classList.remove("drawing");
        drawing = false;
        draftBox = null;
        renderButtons();
        showStatus("无匹配条目");
        return;
      }
      const vis = currentVisible();
      const idText = String(row.id);
      const idEl = document.getElementById("rowId");
      setText(idEl, idText);
      idEl.title = idText;
      const imageName = fileName(row.image);
      const imgEl = document.getElementById("rowImage");
      setText(imgEl, imageName);
      imgEl.title = String(row.image || imageName);
      const labelEl = document.getElementById("rowLabel");
      setText(labelEl, row.label);
      labelEl.title = row.label == null ? "" : String(row.label);
      const dec = document.getElementById("rowDecision");
      dec.textContent = "";
      const tag = document.createElement("span");
      tag.className = "tag " + (row.decision || "");
      tag.textContent = decisionLabel(row.decision);
      dec.appendChild(tag);
      setText(document.getElementById("rowChoice"), choiceLabel(choiceOf(row.id)));
      setText(document.getElementById("rowReason"), row.reason || "");
      const src = "/image/" + encodeURIComponent(row.id);
      photo.style.display = "block";
      photo.alt = imageName || "复核图像";
      if (photo.getAttribute("data-id") !== String(row.id)) {
        imageReady = false;
        photo.setAttribute("data-id", String(row.id));
        photo.src = src;
      } else if (imageReady) {
        drawBox(boxFor(row));
      }
      overlay.classList.toggle("drawing", drawing && !locked() && imageReady);
      renderButtons();
      showStatus((index + 1) + " / " + vis.length + (state.complete ? " · 已锁定" : ""));
    }

    photo.addEventListener("load", () => {
      const row = currentRow();
      if (row && photo.getAttribute("data-id") === String(row.id) && photo.naturalWidth > 0) {
        imageReady = true;
        drawBox(boxFor(row));
        renderButtons();
      }
    });
    photo.addEventListener("error", () => {
      imageReady = false;
      showStatus("图像加载失败");
      renderButtons();
    });
    window.addEventListener("resize", redraw);
    if (window.ResizeObserver) {
      new ResizeObserver(redraw).observe(wrap);
    }

    document.querySelectorAll(".chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        filter = btn.getAttribute("data-filter");
        document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === btn));
        index = 0;
        draftBox = null;
        drawing = false;
        render();
      });
    });

    document.getElementById("prev").addEventListener("click", () => {
      if (index > 0) {
        index -= 1;
        draftBox = null;
        drawing = false;
        render();
      }
    });
    document.getElementById("next").addEventListener("click", () => {
      const vis = currentVisible();
      if (index < vis.length - 1) {
        index += 1;
        draftBox = null;
        drawing = false;
        render();
      }
    });

    document.getElementById("keep").addEventListener("click", () => {
      const row = currentRow();
      if (!row || locked() || !imageMatches(row)) return;
      draftBox = null;
      drawing = false;
      sendChoice({ id: row.id, action: "keep", revision: state.revision });
    });
    document.getElementById("remove").addEventListener("click", () => {
      const row = currentRow();
      if (!row || locked() || !imageMatches(row) || row.decision !== "reject") return;
      draftBox = null;
      drawing = false;
      sendChoice({ id: row.id, action: "remove", revision: state.revision });
    });
    document.getElementById("edit").addEventListener("click", () => {
      const row = currentRow();
      if (!row || locked() || !imageMatches(row)) return;
      drawing = true;
      overlay.classList.add("drawing");
      showStatus("拖拽绘制新框");
      renderButtons();
    });
    document.getElementById("saveBox").addEventListener("click", () => {
      const row = currentRow();
      const xyxy = normalizeBox(draftBox);
      if (!row || locked() || !imageMatches(row) || !xyxy) return;
      drawing = false;
      draftBox = xyxy;
      sendChoice({ id: row.id, action: "revise", revision: state.revision, xyxy: xyxy.slice() });
      draftBox = null;
    });
    document.getElementById("finish").addEventListener("click", async () => {
      if (locked() || writeBusy || !allDecided()) return;
      if (!window.confirm("全部条目已判定。确认完成复核并锁定？")) return;
      writeBusy = true;
      showStatus("正在提交…");
      try {
        const next = await postJson("/finish", { revision: state.revision });
        applyState(next);
        showStatus("复核已完成，请回到助手对话继续");
      } catch (err) {
        showStatus(err.message || "写入失败");
      } finally {
        writeBusy = false;
        renderButtons();
      }
    });

    function pointerOnOverlay(ev) {
      const rect = overlay.getBoundingClientRect();
      return {
        x: ev.clientX - rect.left,
        y: ev.clientY - rect.top
      };
    }

    overlay.addEventListener("mousedown", (ev) => {
      if (!drawing || locked() || !imageMatches(currentRow())) return;
      drag = pointerOnOverlay(ev);
    });
    overlay.addEventListener("mousemove", (ev) => {
      if (!drawing || !drag || locked()) return;
      const row = currentRow();
      if (!imageMatches(row)) return;
      const p = pointerOnOverlay(ev);
      const { sx, sy } = scale();
      if (!sx || !sy) return;
      draftBox = normalizeBox([
        drag.x / sx,
        drag.y / sy,
        p.x / sx,
        p.y / sy
      ]);
      drawBox(draftBox || [drag.x / sx, drag.y / sy, p.x / sx, p.y / sy]);
      renderButtons();
    });
    function endDrag() {
      if (draftBox) {
        draftBox = normalizeBox(draftBox);
        if (!draftBox) showStatus("框面积无效");
      }
      drag = null;
      renderButtons();
    }
    overlay.addEventListener("mouseup", endDrag);
    window.addEventListener("mouseup", endDrag);

    loadState().catch((err) => showStatus(err.message || "无法加载状态"));
  </script>
</body>
</html>
"""
