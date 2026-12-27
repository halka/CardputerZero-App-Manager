/**
 * @file Theme switching (Auto / Light / Dark).
 */
"use strict";

// Auto follows the OS setting; the chosen theme is remembered by the browser
const themes = [...document.querySelectorAll("#theme input")];
const applyTheme = value => { document.documentElement.style.colorScheme = value; };
const saved = themes.find(t => t.value === localStorage.getItem("cz-theme")) || themes[0];
saved.checked = true;
applyTheme(saved.value);
for (const t of themes) t.onchange = () => { localStorage.setItem("cz-theme", t.value); applyTheme(t.value); };
