/* Mathix site: color scheme picker (repaints the page and swaps the screenshot), Portuguese /
   English switch, and the download card that matches the visitor's system. No libraries. */
(function () {
  'use strict';
  var root = document.documentElement;
  var themeColor = { 'gruvbox-light': '#fbf1c7', catppuccin: '#1e1e2e', 'e-ink': '#f4f3ef', 'ecology-green': '#222c26' };
  var shots = { 'gruvbox-light': 'gruvbox-light', catppuccin: 'catppuccin', 'e-ink': 'e-ink', 'ecology-green': 'ecology-green' };
  var alts = {
    pt: { 'gruvbox-light': 'Gruvbox, claro', catppuccin: 'Catppuccin, escuro', 'e-ink': 'E-Ink, claro', 'ecology-green': 'Ecology Green, escuro' },
    en: { 'gruvbox-light': 'Gruvbox, light', catppuccin: 'Catppuccin, dark', 'e-ink': 'E-Ink, light', 'ecology-green': 'Ecology Green, dark' }
  };
  var state = { scheme: 'gruvbox-light', lang: 'pt' };

  function read(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function write(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* ignore */ } }

  var savedScheme = read('scheme');
  if (savedScheme && themeColor[savedScheme]) state.scheme = savedScheme;
  root.dataset.scheme = state.scheme;

  function setScheme(name) {
    state.scheme = name;
    root.dataset.scheme = name;
    write('scheme', name);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = themeColor[name];
    document.querySelectorAll('.shot-img').forEach(function (shot) {
      shot.src = 'images/' + shots[name] + '.webp';
      shot.alt = (state.lang === 'en' ? 'Mathix window, ' : 'Janela do Mathix, ') + alts[state.lang][name];
    });
    document.querySelectorAll('#schemes button').forEach(function (b) {
      b.setAttribute('aria-checked', b.dataset.scheme === name ? 'true' : 'false');
    });
  }

  /* Elements keep their Portuguese text; the English text sits in data-en. */
  function setLang(lang) {
    state.lang = lang;
    root.lang = lang === 'en' ? 'en' : 'pt-BR';
    document.querySelectorAll('[data-en]').forEach(function (n) {
      if (n.dataset.pt === undefined) n.dataset.pt = n.innerHTML;
      n.innerHTML = lang === 'en' ? n.dataset.en : n.dataset.pt; /* our own static text, may hold <em> */
    });
    document.getElementById('lang').textContent = lang === 'en' ? 'PT' : 'EN';
    setScheme(state.scheme);
  }

  document.addEventListener('DOMContentLoaded', function () {
    var lang = read('lang');
    if (!lang) lang = /^pt/i.test(navigator.language || 'pt') ? 'pt' : 'en';
    setScheme(state.scheme);
    if (lang === 'en') setLang('en');

    document.getElementById('lang').addEventListener('click', function () {
      var next = state.lang === 'en' ? 'pt' : 'en';
      write('lang', next);
      setLang(next);
    });
    document.getElementById('schemes').addEventListener('click', function (event) {
      var button = event.target.closest('button[data-scheme]');
      if (button) setScheme(button.dataset.scheme);
    });

    /* Highlight the download card for the visitor's system. */
    var agent = (navigator.userAgent || '') + ' ' + (navigator.platform || '');
    var os = /Win/i.test(agent) ? 'win' : (/Linux|X11/i.test(agent) && !/Android/i.test(agent) ? 'linux' : '');
    var card = os ? document.querySelector('.dl article[data-os="' + os + '"]') : null;
    if (card) card.classList.add('you');
  });
})();
