// ==UserScript==
// @name         價目表：原價屋自動選品
// @namespace    https://pomeloouo.github.io/price-list/
// @version      1.0
// @description  從價目表後台帶入品項，在原價屋估價頁自動選好品項與數量，並把原價屋即時價格回傳給價目表。只選選單，不改原價屋頁面上的任何價格。
// @match        https://www.coolpc.com.tw/evaluate.php*
// @grant        none
// @run-at       document-idle
// ==/UserScript==

(function () {
  "use strict";
  const PARENT = "https://pomeloouo.github.io";   // 只回傳給自己的價目表
  const m = location.hash.match(/[#&]pl=([^&]+)/);
  if (!m) return;
  let list;
  try { list = JSON.parse(decodeURIComponent(m[1])); } catch (e) { return; }
  if (!Array.isArray(list) || !list.length) return;

  const norm = s => String(s).normalize("NFKC").replace(/\s+/g, " ").trim();
  const nameOf = t => { const r = norm(t).match(/^(.*?),\s*\$\d/); return r ? r[1] : null; };
  const num = el => el ? (+String(el.textContent).replace(/[^\d]/g, "") || 0) : 0;
  const selects = [...document.querySelectorAll("select")].filter(s => /^n\d+$/.test(s.name));

  // 先清空（保險：避免原價屋保留上次選擇）
  selects.forEach(s => { if (s.selectedIndex > 0) { s.selectedIndex = 0; s.dispatchEvent(new Event("change", { bubbles: true })); } });

  const used = new Set(), result = [];
  for (const it of list) {
    const want = norm(it.n);
    let hit = null;
    for (const s of selects) {
      const o = [...s.options].find(o => !o.disabled && nameOf(o.text) === want);
      if (o) { hit = { s, o }; break; }
    }
    if (!hit) { result.push({ id: it.id, n: it.n, found: false }); continue; }
    const j = hit.s.name.slice(1);
    if (used.has(j)) { result.push({ id: it.id, n: it.n, found: true, dup: true }); continue; }  // 同一大類只有一個選單
    used.add(j);
    hit.s.value = hit.o.value;
    hit.s.dispatchEvent(new Event("change", { bubbles: true }));
    const u = document.querySelector(`select[name=u${j}]`), q = Math.max(1, Math.min(10, it.q | 0));
    if (u) { u.value = String(q); u.dispatchEvent(new Event("change", { bubbles: true })); }
    const row = hit.s.closest("tr");
    if (row) row.style.outline = "3px solid #f0a000";
    result.push({ id: it.id, n: it.n, found: true, j, q, qCut: (it.q | 0) > 10,
      unit: num(document.getElementById("p" + j)), sub: num(document.getElementById("t" + j)) });
  }
  const total = +(document.title.match(/\$\s*([\d,]+)/) || [, "0"])[1].replace(/,/g, "");

  // 浮動清單：點一下跳到該列，方便人工核對
  const box = document.createElement("div");
  box.style.cssText = "position:fixed;right:8px;top:8px;z-index:99999;background:#fffbe6;border:2px solid #f0a000;border-radius:8px;padding:8px 10px;font:13px/1.5 sans-serif;max-width:360px;max-height:70vh;overflow:auto;box-shadow:0 4px 14px rgba(0,0,0,.25)";
  box.innerHTML = `<b>價目表自動選品</b>（原價屋合計 $${total.toLocaleString()}）<br>` + result.map(r =>
    r.found && !r.dup ? `<a href="#" data-j="${r.j}" style="color:#06c">✔ ${r.n.slice(0, 40)}</a> ×${r.q}${r.qCut ? "（超過10，只選10）" : ""} $${r.unit.toLocaleString()}`
      : `<span style="color:#c00">✘ ${r.n.slice(0, 40)}${r.dup ? "（同類第2項，請手動加選）" : "（找不到，可能下架或改名）"}</span>`).join("<br>");
  box.onclick = e => {
    const a = e.target.closest("a[data-j]"); if (!a) return; e.preventDefault();
    document.querySelector(`select[name=n${a.dataset.j}]`).scrollIntoView({ block: "center", behavior: "smooth" });
  };
  document.body.appendChild(box);

  if (window.parent !== window) window.parent.postMessage({ type: "coolpc-live", items: result, total, at: Date.now() }, PARENT);
})();
