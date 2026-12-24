"use strict";
/* Moving around without repainting the app: a link or a form fetches the next page and only the
   content is replaced; the menu and the top bar stay. While it waits: a thin bar, a skeleton, busy
   buttons that cannot be pressed twice (the delays live in feedback.css: a fast answer shows none).
   Whatever cannot be swapped is a normal page load, and so is everything without JavaScript.
   Loaded last: its window listeners run after every other handler, and see whether one of them
   cancelled the click or the submit.
   After each swap the document gets "lc:page"; per-page setup code listens to it. */
(function () {
  var doc = document, root = doc.documentElement, giveUp = null, requests = 0, turn = 0;
  var MENUS = "#notif-menu, #jobs-menu, #help-menu, #settings-pop";
  var scrolls = {}, shown = here(), canSwap = !!(window.fetch && window.htmx && doc.getElementById("main"));
  if (window.htmx) window.htmx.config.historyCacheSize = 0; // Back is handled here, always with fresh data

  function here() { return location.pathname + location.search; }
  function main() { return doc.getElementById("main"); }
  /* pages whose script sets itself up once, at load, and changes that redraw the menu: a normal page load */
  function plain(path) { return /^\/(assistant|enrich|login|logout|opt-out|settings\/language|workflows\/[^/]+$)/.test(path); }
  /* files download without leaving the page */
  function isFile(url) { return /\.(csv|ics|json|zip)$/.test(url.pathname) || /^\/(static|api)\//.test(url.pathname) && url.pathname !== "/api/docs"; }

  /* ---- waiting ---- */
  function wait(link) {
    root.classList.add("loading", "leaving");
    if (main()) main().setAttribute("aria-busy", "true");
    doc.querySelectorAll(".going").forEach(function (a) { a.classList.remove("going"); });
    if (link && link.matches(".nav-link, .nav-phone")) link.classList.add("going");
    clearTimeout(giveUp);
    giveUp = setTimeout(settle, 30000); // the server never answered, or it sent a file
  }
  function settle() {
    clearTimeout(giveUp);
    root.classList.remove("leaving");
    root.classList.toggle("loading", requests > 0);
    if (main()) main().removeAttribute("aria-busy");
    doc.querySelectorAll(".going").forEach(function (a) { a.classList.remove("going"); });
    doc.querySelectorAll("[data-sending]").forEach(free);
  }
  window.addEventListener("pageshow", function (e) { if (e.persisted) settle(); });

  /* ---- the visit ---- */
  /* opts: link (what was pressed), replace, back (Back or Forward), body (makes it a POST) */
  function visit(href, opts) {
    opts = opts || {};
    var url = new URL(href, location.href), mine = ++turn;
    if (!canSwap || url.origin !== location.origin || plain(url.pathname) || plain(location.pathname)) return load(url.href, opts);
    wait(opts.link);
    if (!opts.back) scrolls[here()] = window.scrollY;
    fetch(url.href, { method: opts.body ? "POST" : "GET", body: opts.body, credentials: "same-origin", headers: { Accept: "text/html" } }).then(function (r) {
      return r.text().then(function (html) {
        if (mine !== turn) return; // another click came first
        var next = new DOMParser().parseFromString(html, "text/html"), at = new URL(r.url);
        at.hash = at.hash || url.hash;
        if (next.getElementById("main") && !plain(at.pathname) && sameMenu(next)) swap(next, at, opts);
        else if (!opts.body || r.redirected) load(at.href, opts);
        else { settle(); toast(T("Something went wrong ({0}).", r.status)); }
      });
    }).catch(function () {
      if (mine !== turn) return;
      if (!opts.body) return load(url.href, opts);
      settle(); toast(T("No answer from the server. Check before you try again."));
    });
  }
  function load(href, opts) {
    wait(opts.link);
    if (opts.back) location.reload(); else if (opts.replace) location.replace(href); else location.href = href;
  }
  function toast(message) { doc.body.dispatchEvent(new CustomEvent("toast", { detail: { message: message, kind: "error" } })); }
  function side(d) { return d.getElementById("sidebar"); }
  function sameMenu(next) { return side(doc) && side(next) && side(doc).className === side(next).className; }

  function swap(next, at, opts) {
    if (!opts.back) history[opts.replace || at.href === location.href ? "replaceState" : "pushState"]({}, "", at.href);
    shown = here();
    settle();
    doc.querySelectorAll("dialog[open]").forEach(function (d) { d.close(); });
    doc.querySelectorAll(".topbar details[open]").forEach(function (d) { d.open = false; });
    doc.querySelectorAll(MENUS).forEach(function (m) {
      m.hidden = true;
      var b = doc.querySelector('[aria-controls="' + m.id + '"]'); if (b) b.setAttribute("aria-expanded", "false");
    });
    var d = doc.getElementById("drawer"); if (d) d.innerHTML = "";
    doc.title = next.title;
    doc.querySelector(".app").className = next.querySelector(".app").className;
    var links = side(next).querySelectorAll("a, button, .nav-group");
    side(doc).querySelectorAll("a, button, .nav-group").forEach(function (a, i) {
      if (!links[i]) return;
      if (links[i].hasAttribute("aria-current")) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
      a.classList.toggle("has-active", links[i].classList.contains("has-active"));
    });
    var group = side(doc).querySelector("[data-set-group] [aria-current]"); // settings: open the section's group
    if (group) group.closest("[data-set-group]").querySelector(".set-group-btn").setAttribute("aria-expanded", "true");
    ["#main", "#page-dialogs"].forEach(function (id) {
      window.htmx.swap(id, next.querySelector(id).outerHTML, { swapStyle: "outerHTML", swapDelay: 0, settleDelay: 0 });
    });
    var target = at.hash && doc.getElementById(decodeURIComponent(at.hash.slice(1)));
    if (target) target.scrollIntoView(); else window.scrollTo(0, opts.back ? scrolls[shown] || 0 : 0);
    doc.dispatchEvent(new CustomEvent("lc:page"));
    main().focus({ preventScroll: true });
  }
  window.lcVisit = visit;

  /* registered before htmx's own handler, which it replaces */
  window.addEventListener("popstate", function (e) {
    e.stopImmediatePropagation();
    if (location.hash && here() === shown) return; // a jump inside the page
    visit(location.href, { back: true });
  });
  doc.addEventListener("htmx:pushedIntoHistory", function () { shown = here(); });

  window.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    if ((a.target && a.target !== "_self") || a.hasAttribute("download") || a.origin !== location.origin || isFile(a)) return;
    if (a.getAttribute("href").charAt(0) === "#" || (a.hash && a.pathname + a.search === here())) return;
    e.preventDefault();
    visit(a.href, { link: a });
  });

  /* ---- one POST at a time ---- */
  function busy(el, on) {
    if (!el) return;
    el.toggleAttribute("data-sending", on);
    if (on) el.setAttribute("aria-busy", "true"); else el.removeAttribute("aria-busy");
  }
  function free(el) { busy(el, false); }
  function block(e) {
    var el = e.type === "submit" ? e.target : e.target.closest && e.target.closest("[data-sending]:not(form)");
    if (!el || !el.hasAttribute("data-sending")) return;
    e.preventDefault(); e.stopImmediatePropagation();
  }
  window.addEventListener("click", block, true);
  window.addEventListener("submit", block, true);

  window.addEventListener("submit", function (e) {
    var f = e.target, by = e.submitter;
    function attr(name) { return by && by.getAttribute("form" + name) || f.getAttribute(name) || ""; }
    var method = attr("method").toLowerCase() || "get", url = new URL(attr("action") || location.href, location.href);
    if (e.defaultPrevented || method === "dialog" || (attr("target") && attr("target") !== "_self")) return;
    if (isFile(url) || !canSwap || plain(url.pathname) || plain(location.pathname) || url.origin !== location.origin) {
      busy(f, true); busy(by, true);
      if (isFile(url)) setTimeout(function () { free(f); free(by); }, 1500); // nothing tells us that a file arrived
      else wait();
      return;
    }
    var data = new FormData(f);
    if (by && by.name) data.append(by.name, by.value);
    e.preventDefault();
    if (method === "get") { url.search = new URLSearchParams(data); return visit(url.href); }
    busy(f, true); busy(by, true);
    visit(url.href, { body: attr("enctype") === "multipart/form-data" ? data : new URLSearchParams(data) });
  });

  /* ---- htmx requests; background polling stays silent ---- */
  doc.addEventListener("htmx:beforeSend", function (e) {
    var d = e.detail, c = d.requestConfig, ev = c.triggeringEvent, el = d.elt, write = c.verb !== "get";
    var target = d.target && d.target.id === "workspace" ? d.target : null;
    if (!write && !target && (!ev || /^(load|intersect|revealed|palette-fetch|load-jobs)$/.test(ev.type))) return;
    var by = write ? ev && ev.submitter : null;
    if (write) { busy(el, true); busy(by, true); }
    if (target) target.setAttribute("aria-busy", "true");
    requests++;
    root.classList.add("loading");
    d.xhr.addEventListener("loadend", function () {
      requests--;
      free(el); free(by);
      if (target) target.removeAttribute("aria-busy");
      if (!requests && !root.classList.contains("leaving")) root.classList.remove("loading");
    });
  });
  /* "go there" and "refresh" answers use the same path; the message that came along is shown */
  doc.addEventListener("htmx:beforeOnLoad", function (e) {
    var x = e.detail.xhr, to = x.getResponseHeader("HX-Redirect"), said = x.getResponseHeader("HX-Trigger");
    if (!to && x.getResponseHeader("HX-Refresh") !== "true" || !canSwap || plain(location.pathname) || to && plain(new URL(to, location.href).pathname)) return;
    e.preventDefault();
    if (said && said.charAt(0) === "{") Object.entries(JSON.parse(said)).forEach(function (t) {
      doc.body.dispatchEvent(new CustomEvent(t[0], { detail: t[1] }));
    });
    visit(to || location.href);
  });

  /* ---- a normal page load: the menu keeps its scroll position (base.html restores it) ---- */
  window.addEventListener("pagehide", function () {
    var s = side(doc);
    try { if (s) sessionStorage.setItem("lc-side", (s.querySelector("nav") || s).scrollTop); } catch (e) { /* unavailable */ }
  });
})();
