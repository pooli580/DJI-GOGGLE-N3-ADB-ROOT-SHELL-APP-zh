/* 自绘下拉：原生 <select> 仍是唯一数据源，只替换弹层外观。
   原生菜单在 Windows 深色主题下是黑底，无法用 CSS 改变，
   所以拦截 mousedown 自己画一层浅色列表，选完照常派发 change。 */
(function () {
  "use strict";
  if (window.__appleSelect) return;
  window.__appleSelect = true;

  var menu = null;
  var owner = null;
  var rowEls = [];
  var cursor = -1;

  function closeMenu() {
    if (!menu) return;
    menu.remove();
    menu = null;
    owner = null;
    rowEls = [];
    cursor = -1;
    document.removeEventListener("mousedown", onDocDown, true);
    document.removeEventListener("keydown", onKey, true);
    window.removeEventListener("resize", closeMenu);
    window.removeEventListener("scroll", closeMenu, true);
  }

  function onDocDown(e) {
    if (menu && !menu.contains(e.target)) closeMenu();
  }

  function onKey(e) {
    if (!menu) return;
    if (e.key === "Escape") {
      e.preventDefault();
      var o = owner;
      closeMenu();
      if (o) o.focus();
      return;
    }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!rowEls.length) return;
      var step = e.key === "ArrowDown" ? 1 : -1;
      cursor = (cursor + step + rowEls.length) % rowEls.length;
      highlight();
      return;
    }
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (cursor >= 0 && rowEls[cursor]) pick(rowEls[cursor]);
    }
  }

  function highlight() {
    rowEls.forEach(function (el, i) {
      el.classList.toggle("is-active", i === cursor);
    });
    var el = rowEls[cursor];
    if (el && el.scrollIntoView) el.scrollIntoView({ block: "nearest" });
  }

  function pick(row) {
    var sel = owner;
    var value = row.getAttribute("data-value");
    closeMenu();
    if (!sel) return;
    sel.value = value;
    sel.dispatchEvent(new Event("input", { bubbles: true }));
    sel.dispatchEvent(new Event("change", { bubbles: true }));
    sel.focus();
  }

  function openMenu(sel) {
    closeMenu();
    owner = sel;
    cursor = -1;

    var box = document.createElement("div");
    box.className = "select-menu";
    box.setAttribute("role", "listbox");

    Array.prototype.forEach.call(sel.options, function (opt, i) {
      var row = document.createElement("div");
      row.className = "select-menu-item";
      row.setAttribute("data-value", opt.value);
      row.setAttribute("role", "option");
      row.textContent = opt.textContent;
      if (opt.selected) {
        row.classList.add("is-selected");
        cursor = i;
      }
      if (opt.disabled) row.classList.add("is-disabled");
      else row.addEventListener("mousedown", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        pick(row);
      });
      box.appendChild(row);
      rowEls.push(row);
    });

    document.body.appendChild(box);

    var r = sel.getBoundingClientRect();
    box.style.minWidth = Math.max(120, Math.round(r.width)) + "px";
    box.style.left = Math.round(r.left) + "px";
    var top = Math.round(r.bottom + 6);
    var h = box.offsetHeight;
    if (top + h > window.innerHeight - 8) top = Math.max(8, Math.round(r.top - h - 6));
    box.style.top = top + "px";

    menu = box;
    if (cursor >= 0) highlight();

    document.addEventListener("mousedown", onDocDown, true);
    document.addEventListener("keydown", onKey, true);
    window.addEventListener("resize", closeMenu);
    window.addEventListener("scroll", closeMenu, true);
  }

  document.addEventListener("mousedown", function (e) {
    var t = e.target;
    var sel = t && t.closest ? t.closest("select") : null;
    if (!sel || sel.disabled || sel.multiple) return;
    try {
      openMenu(sel);
    } catch (err) {
      closeMenu();
      return; /* 自绘失败就交回原生弹层 */
    }
    e.preventDefault();
    sel.focus();
  }, true);

  /* 键盘打开也能接管（Tab 聚焦后按空格/回车） */
  document.addEventListener("keydown", function (e) {
    if (menu) return;
    var sel = document.activeElement;
    if (!sel || sel.tagName !== "SELECT" || sel.disabled || sel.multiple) return;
    if (e.key === " " || e.key === "Enter" || e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      openMenu(sel);
    }
  }, true);
})();
