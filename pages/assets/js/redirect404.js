/**
 * Proyecto Tlatoa — Redirección accesible y tema para 404.html (GitHub Pages)
 * Cumple CSP estricta (sin scripts inline).
 */
(function () {
    'use strict';

    try {
        var stored = localStorage.getItem('tlatoa-theme') || localStorage.getItem('tlatoa_theme');
        var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        var theme = (stored === 'dark' || stored === 'light') ? stored : (prefersDark ? 'dark' : 'light');
        document.documentElement.setAttribute('data-bs-theme', theme);
        document.documentElement.setAttribute('data-theme', theme);
    } catch (_) {}

    var segs = window.location.pathname.split('/').filter(Boolean);
    var last = segs.length ? segs[segs.length - 1] : '';
    var base = window.location.pathname.indexOf('/proyecto-tlatoa/') !== -1 ? '/proyecto-tlatoa/' : './';
    var btn = document.getElementById('btnHome');
    if (btn) btn.href = base;

    if (last && last !== '404' && last !== '404.html') {
        var targetBase = window.location.pathname.indexOf('/proyecto-tlatoa/') !== -1 ? '/proyecto-tlatoa/' : '/';
        window.location.replace(targetBase + '#q=' + encodeURIComponent(last));
    }
})();
