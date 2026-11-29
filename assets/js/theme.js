/**
 * Proyecto Tlatoa — Controlador ligero de Modo Claro / Modo Oscuro accesible.
 */
(function () {
    'use strict';

    const STORAGE_KEY = 'tlatoa-theme';

    function getPreferredTheme() {
        try {
            const saved = localStorage.getItem(STORAGE_KEY) || localStorage.getItem('tlatoa_theme');
            if (saved === 'dark' || saved === 'light') return saved;
        } catch (_err) {
            // Ignorar si storage está bloqueado
        }
        return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
            ? 'dark'
            : 'light';
    }

    function applyTheme(theme) {
        const resolved = theme === 'dark' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', resolved);
        document.documentElement.setAttribute('data-bs-theme', resolved);
        const metaTheme = document.querySelector('meta[name="theme-color"]');
        if (metaTheme) metaTheme.setAttribute('content', resolved === 'dark' ? '#0B1220' : '#005FCC');
        const btn = document.getElementById('btnToggleTheme');
        if (btn) {
            btn.setAttribute('aria-pressed', resolved === 'dark' ? 'true' : 'false');
            btn.setAttribute(
                'aria-label',
                resolved === 'dark' ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'
            );
            const icon = btn.querySelector('i');
            if (icon) {
                icon.className = resolved === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
            }
        }
    }

    applyTheme(getPreferredTheme());

    document.addEventListener('DOMContentLoaded', function () {
        applyTheme(getPreferredTheme());
        const btn = document.getElementById('btnToggleTheme');
        if (btn) {
            btn.addEventListener('click', function () {
                const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
                const next = current === 'dark' ? 'light' : 'dark';
                try {
                    localStorage.setItem(STORAGE_KEY, next);
                } catch (_err) {
                    // Ignorar
                }
                applyTheme(next);
            });
        }
    });
})();
