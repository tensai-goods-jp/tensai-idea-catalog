"use strict";

// 紹介商品まとめ: products.json を読み、検索＋テーマ絞り込みで表示する。
// テーマ一覧は検索ボックスの下に配置する（index.html の並び順）。

function normalize(s) {
  return (s || "").toLowerCase().replace(/\s+/g, "");
}

// 純粋関数（Nodeでの検証用に export する）
function filterProducts(episodes, query, themeId) {
  const q = normalize(query);
  const out = [];
  for (const ep of episodes) {
    if (themeId && ep.id !== themeId) continue;
    for (const p of ep.products) {
      if (q && !normalize(p.name + ep.theme).includes(q)) continue;
      out.push({ episode: ep, product: p });
    }
  }
  return out;
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { filterProducts, normalize };
}

if (typeof document !== "undefined") {
  const state = { episodes: [], query: "", themeId: null };
  const $ = (id) => document.getElementById(id);

  function renderThemes() {
    const box = $("themes");
    box.innerHTML = "";
    const mk = (label, id) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "theme-chip";
      b.textContent = label;
      b.setAttribute("aria-pressed", String(state.themeId === id));
      b.addEventListener("click", () => {
        state.themeId = state.themeId === id ? null : id;
        renderThemes();
        renderGrid();
      });
      box.appendChild(b);
    };
    mk("すべて", null);
    for (const ep of state.episodes) mk(ep.theme, ep.id);
  }

  function renderGrid() {
    const items = filterProducts(state.episodes, state.query, state.themeId);
    $("count").textContent = items.length + "件の商品";
    $("empty").hidden = items.length > 0;
    const grid = $("grid");
    grid.innerHTML = "";
    const frag = document.createDocumentFragment();
    for (const { episode, product } of items) {
      const card = document.createElement("article");
      card.className = "card";
      if (product.image) {
        const img = document.createElement("img");
        img.src = product.image;
        img.alt = product.name;
        img.loading = "lazy";
        card.appendChild(img);
      }
      const body = document.createElement("div");
      body.className = "card-body";
      const theme = document.createElement("p");
      theme.className = "card-theme";
      theme.textContent = episode.theme;
      const name = document.createElement("p");
      name.className = "card-name";
      name.textContent = product.name;
      const link = document.createElement("a");
      link.className = "card-link";
      link.href = product.url;
      link.target = "_blank";
      link.rel = "sponsored noopener";
      link.textContent = "Amazonで見る";
      body.append(theme, name, link);
      card.appendChild(body);
      frag.appendChild(card);
    }
    grid.appendChild(frag);
  }

  fetch("products.json")
    .then((r) => r.json())
    .then((data) => {
      state.episodes = data.episodes;
      renderThemes();
      renderGrid();
    })
    .catch(() => {
      $("count").textContent = "商品データを読み込めませんでした。";
    });

  $("search").addEventListener("input", (e) => {
    state.query = e.target.value;
    renderGrid();
  });
}
