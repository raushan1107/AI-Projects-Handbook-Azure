/* =========================================================
   Build, Ship, Get Hired — The AI Projects Handbook
   Shared page behaviour. No frameworks, no build step.
   Each page sets: <body data-root="../" data-page="mini-01">
   ========================================================= */

(function () {
  "use strict";

  /* ---------- 1. Site map: the single source of truth for navigation ----------
     status: "live" = written, "soon" = planned in the release plan.            */
  const NAV = [
    { group: "Start here", items: [
      { id: "home", tag: "00", title: "Welcome", href: "index.html", status: "live" },
      { id: "how-to-use", tag: "01", title: "How this handbook works", href: "start/how-to-use.html", status: "live" },
      { id: "story", tag: "02", title: "The RR Project Studio story", href: "start/story.html", status: "live" },
      { id: "ai-assistants", tag: "03", title: "Building with AI coding assistants", href: "start/ai-assistants.html", status: "live" }
    ]},
    { group: "Setup (do this once)", items: [
      { id: "setup", tag: "S0", title: "Setup checklist", href: "setup/index.html", status: "live" },
      { id: "accounts", tag: "S1", title: "Create your accounts", href: "setup/accounts.html", status: "live" },
      { id: "tools", tag: "S2", title: "Install your tools", href: "setup/tools.html", status: "live" },
      { id: "foundry", tag: "S3", title: "Your first Foundry project", href: "setup/foundry.html", status: "live" },
      { id: "costs", tag: "S4", title: "Budget alerts and clean-up", href: "setup/costs.html", status: "live" },
      { id: "publish", tag: "S5", title: "Publish to GitHub and your resume", href: "setup/github-publish.html", status: "live" }
    ]},
    { group: "Mini projects (1–2 hours)", items: [
      { id: "projects", tag: "★", title: "All projects", href: "projects/index.html", status: "live" },
      { id: "mini-01", tag: "M1", title: "Course Advisor Chat", href: "projects/mini-01-course-advisor.html", status: "live" },
      { id: "mini-02", tag: "M2", title: "Product Copy Studio", href: "projects/mini-02-product-copy.html", status: "live" },
      { id: "mini-03", tag: "M3", title: "Shelf Snap image tagger", href: "projects/mini-03-shelf-snap.html", status: "live" },
      { id: "mini-04", tag: "M4", title: "Interview Voice Coach", href: "projects/mini-04-voice-coach.html", status: "live" },
      { id: "mini-05", tag: "M5", title: "Review Radar", href: "projects/mini-05-review-radar.html", status: "live" },
      { id: "mini-06", tag: "M6", title: "Resume Parser", href: "projects/mini-06-resume-parser.html", status: "live" }
    ]},
    { group: "Minor projects (about a day)", items: [
      { id: "minor-01", tag: "N1", title: "Ask BrightPath (RAG)", href: "projects/minor-01-ask-brightpath.html", status: "live" },
      { id: "minor-02", tag: "N2", title: "Order Helper Agent", href: "projects/minor-02-order-helper.html", status: "live" },
      { id: "minor-03", tag: "N3", title: "Safe Campus Assistant", href: "projects/minor-03-safe-campus.html", status: "live" },
      { id: "minor-04", tag: "N4", title: "Career Switch Coach (MCP)", href: "projects/minor-04-career-coach.html", status: "soon" }
    ]},
    { group: "Major projects (3–5 days)", items: [
      { id: "major-01", tag: "P1", title: "ShopNest Support Desk", href: "projects/major-01-support-desk.html", status: "soon" },
      { id: "major-02", tag: "P2", title: "BrightPath Admissions Desk", href: "projects/major-02-admissions-desk.html", status: "soon" }
    ]}
  ];

  const LINKS = {
    agentsBook: "https://raushan1107.github.io/From-AI-to-Agents-Handbook/",
    skillverse: "https://rrskillverse.in",
    ytProjects: "https://www.youtube.com/@engineeringprojectswithraushan",
    ytSkillverse: "https://www.youtube.com/@rrskillverse",
    github: "https://github.com/raushan1107",
    linkedin: "https://www.linkedin.com/in/raushanranjan"
  };

  const body = document.body;
  const root = body.dataset.root || "";
  const pageId = body.dataset.page || "";
  const flat = NAV.flatMap(g => g.items);

  /* ---------- 2. Theme (light default, remembered) ---------- */
  const savedTheme = localStorage.getItem("aiph-theme");
  if (savedTheme) document.documentElement.dataset.theme = savedTheme;
  function toggleTheme() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("aiph-theme", next);
  }

  /* ---------- 3. Top bar + sidebar ---------- */
  function buildChrome() {
    const main = document.querySelector("main");
    if (!main) return;

    const top = document.createElement("header");
    top.className = "topbar";
    top.innerHTML = `
      <button class="icon-btn" id="menu-btn" aria-label="Open menu">☰</button>
      <a class="brand" href="${root}index.html">Build, Ship, <span>Get Hired</span></a>
      <div class="spacer"></div>
      <nav class="top-links" aria-label="External links">
        <a href="${LINKS.agentsBook}" target="_blank" rel="noopener">From AI to Agents ↗</a>
        <a href="${LINKS.ytProjects}" target="_blank" rel="noopener">Build-along videos ↗</a>
        <a href="${LINKS.skillverse}" target="_blank" rel="noopener">RR Skillverse ↗</a>
      </nav>
      <button class="icon-btn" id="theme-btn" aria-label="Toggle light or dark theme" title="Light / dark">◐</button>`;

    const side = document.createElement("aside");
    side.className = "sidebar";
    side.setAttribute("aria-label", "Handbook contents");
    side.innerHTML = NAV.map(g => `
      <div class="group">
        <p class="group-title">${g.group}</p>
        ${g.items.map(i => `
          <a href="${root}${i.href}" class="${i.id === pageId ? "active" : ""} ${i.status === "soon" ? "soon" : ""}"
             ${i.status === "soon" ? 'aria-disabled="true" title="Planned in the release plan"' : ""}>
            <span class="tag">${i.tag}</span><span>${i.title}</span>
          </a>`).join("")}
      </div>`).join("") +
      `<p class="progress-note">Tip: ticks you make in checklists are saved in this browser.</p>`;

    const layout = document.createElement("div");
    layout.className = "layout";
    main.parentNode.insertBefore(top, main);
    main.parentNode.insertBefore(layout, main);
    layout.appendChild(side);
    layout.appendChild(main);

    side.querySelectorAll("a.soon").forEach(a => a.addEventListener("click", e => {
      e.preventDefault();
      alert("This project is planned in the release plan and is not published yet. Start with the live projects first.");
    }));

    document.getElementById("theme-btn").addEventListener("click", toggleTheme);
    document.getElementById("menu-btn").addEventListener("click", () => body.classList.toggle("nav-open"));
    main.addEventListener("click", () => body.classList.remove("nav-open"));
  }

  /* ---------- 4. Previous / next + footer ---------- */
  function buildPageNav() {
    const content = document.querySelector("main .content");
    if (!content || body.dataset.nopager !== undefined) return;
    const live = flat.filter(i => i.status === "live");
    const idx = live.findIndex(i => i.id === pageId);
    if (idx !== -1) {
      const prev = live[idx - 1], next = live[idx + 1];
      const nav = document.createElement("nav");
      nav.className = "page-nav";
      nav.setAttribute("aria-label", "Previous and next page");
      nav.innerHTML =
        (prev ? `<a class="prev" href="${root}${prev.href}"><small>← Previous</small>${prev.title}</a>` : "<span></span>") +
        (next ? `<a class="next" href="${root}${next.href}"><small>Next →</small>${next.title}</a>` : "<span></span>");
      content.appendChild(nav);
    }
    const foot = document.createElement("footer");
    foot.className = "site-footer";
    foot.innerHTML = `
      <p><strong>Build, Ship, Get Hired — The AI Projects Handbook</strong> · Written by Raushan Ranjan (MCT) ·
      <a href="${LINKS.skillverse}" target="_blank" rel="noopener">RR Skillverse</a> ·
      <a href="${LINKS.ytProjects}" target="_blank" rel="noopener">Engineering Projects with Raushan</a> ·
      <a href="${LINKS.ytSkillverse}" target="_blank" rel="noopener">@rrskillverse</a> ·
      <a href="${LINKS.github}" target="_blank" rel="noopener">GitHub</a> ·
      <a href="${LINKS.linkedin}" target="_blank" rel="noopener">LinkedIn</a></p>
      <p>An independent learning resource. Not affiliated with or endorsed by Microsoft. Azure portal labels and prices change over time:
      when the screen differs from this page, trust the linked Microsoft Learn page and check its date.</p>`;
    content.appendChild(foot);
  }

  /* ---------- 5. Copy buttons on every code block ---------- */
  function addCopyButtons() {
    document.querySelectorAll("pre").forEach(pre => {
      if (pre.dataset.nocopy !== undefined) return;
      const btn = document.createElement("button");
      btn.className = "copy-btn";
      btn.type = "button";
      btn.textContent = "Copy";
      btn.addEventListener("click", async () => {
        const code = pre.querySelector("code") || pre;
        const text = code.innerText.replace(/\n$/, "");
        try { await navigator.clipboard.writeText(text); }
        catch {
          const ta = document.createElement("textarea");
          ta.value = text; document.body.appendChild(ta); ta.select();
          document.execCommand("copy"); ta.remove();
        }
        btn.textContent = "Copied ✓"; btn.classList.add("done");
        setTimeout(() => { btn.textContent = "Copy"; btn.classList.remove("done"); }, 1600);
      });
      pre.appendChild(btn);
    });
  }

  /* ---------- 6. Tabs (e.g. Windows / macOS) — choice remembered across pages ---------- */
  function initTabs() {
    const remembered = localStorage.getItem("aiph-os");
    document.querySelectorAll(".tabs").forEach(tabs => {
      const buttons = [...tabs.querySelectorAll(".tab-bar button")];
      const panels = [...tabs.querySelectorAll(".tab-panel")];
      function select(name, save) {
        buttons.forEach(b => b.setAttribute("aria-selected", String(b.dataset.tab === name)));
        panels.forEach(p => { p.hidden = p.dataset.tab !== name; });
        if (save && tabs.dataset.remember !== undefined) localStorage.setItem("aiph-os", name);
      }
      buttons.forEach(b => {
        b.type = "button";
        b.setAttribute("role", "tab");
        b.addEventListener("click", () => {
          select(b.dataset.tab, true);
          if (tabs.dataset.remember !== undefined) {
            document.querySelectorAll(".tabs[data-remember]").forEach(other => {
              if (other !== tabs) other.querySelectorAll(".tab-bar button").forEach(ob => { if (ob.dataset.tab === b.dataset.tab) ob.click(); });
            });
          }
        });
      });
      const start = (tabs.dataset.remember !== undefined && remembered && buttons.some(b => b.dataset.tab === remembered))
        ? remembered : buttons[0] && buttons[0].dataset.tab;
      if (start) select(start, false);
    });
  }

  /* ---------- 7. Checklists that remember ticks ---------- */
  function initChecklists() {
    document.querySelectorAll("ul.checklist").forEach((list, li) => {
      const key = `aiph-check-${pageId}-${list.id || li}`;
      const saved = JSON.parse(localStorage.getItem(key) || "[]");
      list.querySelectorAll("li").forEach((item, i) => {
        const box = document.createElement("input");
        box.type = "checkbox";
        box.checked = !!saved[i];
        item.classList.toggle("done", box.checked);
        const label = document.createElement("span");
        while (item.firstChild) label.appendChild(item.firstChild);
        item.append(box, label);
        box.addEventListener("change", () => {
          saved[i] = box.checked;
          item.classList.toggle("done", box.checked);
          localStorage.setItem(key, JSON.stringify(saved));
        });
      });
    });
  }

  /* ---------- 8. Architecture player ----------
     <figure class="arch" data-arch>
       <svg>... elements with id="n-browser", id="l-1" ...</svg>
       <script type="application/json" class="arch-steps">
         [{"on":["n-browser","l-1"],"text":"<b>1.</b> You type a question"}]
       </script>
     </figure>                                                              */
  function initArch() {
    document.querySelectorAll("figure.arch[data-arch]").forEach(fig => {
      const dataEl = fig.querySelector("script.arch-steps");
      if (!dataEl) return;
      let steps;
      try { steps = JSON.parse(dataEl.textContent); } catch { return; }
      const intro = fig.dataset.intro || "Press <b>Play</b> to follow one request through the system, or step through it yourself.";
      const controls = document.createElement("div");
      controls.className = "arch-controls";
      controls.innerHTML = `
        <button class="btn" type="button" data-act="play">▶ Play</button>
        <button class="icon-btn" type="button" data-act="prev" aria-label="Previous step">◀</button>
        <button class="icon-btn" type="button" data-act="next" aria-label="Next step">▶</button>
        <button class="icon-btn" type="button" data-act="reset" aria-label="Reset">↺</button>
        <div class="arch-caption" aria-live="polite">${intro}</div>`;
      const cap = fig.querySelector("figcaption");
      fig.insertBefore(controls, cap || null);
      const caption = controls.querySelector(".arch-caption");
      const playBtn = controls.querySelector('[data-act="play"]');
      let i = -1, timer = null;

      function clear() { fig.querySelectorAll(".active").forEach(el => el.classList.remove("active")); }
      function show(n) {
        clear();
        i = Math.max(-1, Math.min(n, steps.length - 1));
        if (i === -1) { caption.innerHTML = intro; return; }
        (steps[i].on || []).forEach(id => { const el = fig.querySelector("#" + id); if (el) el.classList.add("active"); });
        caption.innerHTML = `<b>Step ${i + 1} of ${steps.length}.</b> ${steps[i].text}`;
      }
      function stop() { clearInterval(timer); timer = null; playBtn.textContent = "▶ Play"; }
      controls.addEventListener("click", e => {
        const act = e.target.closest("button") && e.target.closest("button").dataset.act;
        if (!act) return;
        if (act === "play") {
          if (timer) { stop(); return; }
          if (i >= steps.length - 1) show(-1);
          playBtn.textContent = "❚❚ Pause";
          show(i + 1);
          timer = setInterval(() => { if (i >= steps.length - 1) stop(); else show(i + 1); }, 3200);
        }
        if (act === "next") { stop(); show(i + 1); }
        if (act === "prev") { stop(); show(i - 1); }
        if (act === "reset") { stop(); show(-1); }
      });
    });
  }

  /* ---------- 9. Tiny Python/shell highlighter (comments + strings only, keeps it readable) ---------- */
  function highlight() {
    document.querySelectorAll("pre code.lang-py, pre code.lang-sh").forEach(code => {
      const isPy = code.classList.contains("lang-py");
      const lines = code.textContent.split("\n");
      let inDoc = false; // inside a """docstring""" block
      code.innerHTML = lines.map(line => {
        const esc = line.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        if (isPy) {
          const quotes = (line.match(/"""/g) || []).length;
          if (inDoc || quotes) {
            const wasIn = inDoc;
            if (quotes % 2 === 1) inDoc = !inDoc;
            if (wasIn || inDoc || /^\s*"""/.test(line)) return `<span class="tok-s">${esc}</span>`;
          }
        }
        const hash = esc.search(/(^|\s)#/);
        let codePart = hash === -1 ? esc : esc.slice(0, hash);
        const comment = hash === -1 ? "" : `<span class="tok-c">${esc.slice(hash)}</span>`;
        // split into string / non-string pieces so keywords inside strings stay uncoloured
        codePart = codePart.split(/(f?"[^"]*"|'[^']*')/g).map((piece, k) => {
          if (k % 2 === 1) return `<span class="tok-s">${piece}</span>`;
          return isPy ? piece.replace(/\b(def|return|import|from|as|if|elif|else|for|in|with|try|except|raise|not|and|or|None|True|False|while|class)\b/g, '<span class="tok-k">$1</span>') : piece;
        }).join("");
        return codePart + comment;
      }).join("\n");
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    buildChrome();
    highlight();
    addCopyButtons();
    initTabs();
    initChecklists();
    initArch();
    buildPageNav();
  });
})();
