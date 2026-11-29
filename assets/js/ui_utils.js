/**
 * Proyecto Tlatoa — Utilidades UI compartidas, sanitización XSS y carga segura de avatares.
 */
(function (global) {
    'use strict';

    const HEX_COLOR_RE = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;

    function escapeHtml(value) {
        if (value === null || value === undefined) return '';
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    function safeUrl(url, fallback) {
        const fb = fallback || '#';
        if (!url) return fb;
        const val = String(url).trim();
        if (!val) return fb;
        if (val.startsWith('/') && !val.startsWith('//')) return val;
        if (/^https?:\/\//i.test(val)) return val;
        return fb;
    }

    function safeHexColor(color, fallback) {
        const fb = fallback || '#59616B';
        if (!color) return fb;
        const val = String(color).trim();
        return HEX_COLOR_RE.test(val) ? val : fb;
    }

    function debounce(fn, waitMs) {
        let timer = null;
        return function (...args) {
            clearTimeout(timer);
            timer = setTimeout(() => fn.apply(this, args), waitMs || 250);
        };
    }

    function getInitials(nombre) {
        const parts = String(nombre || 'TL').trim().split(/\s+/).filter(Boolean);
        if (!parts.length) return 'TL';
        if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
        return (parts[0][0] + parts[1][0]).toUpperCase();
    }

    function createInitialsAvatarElement(nombre, sizePx) {
        const span = document.createElement('span');
        span.className = 'avatar-initials';
        if (sizePx) {
            span.style.width = `${sizePx}px`;
            span.style.height = `${sizePx}px`;
        }
        span.setAttribute('aria-hidden', 'true');
        span.textContent = getInitials(nombre);
        return span;
    }

    async function safeCopyText(text) {
        const value = String(text || '');
        if (navigator.clipboard && navigator.clipboard.writeText) {
            try {
                await navigator.clipboard.writeText(value);
                return true;
            } catch (_err) {
                // Continuar al fallback textarea si el contexto no es HTTPS
            }
        }
        try {
            const ta = document.createElement('textarea');
            ta.value = value;
            ta.setAttribute('readonly', '');
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            const ok = document.execCommand('copy');
            document.body.removeChild(ta);
            return ok;
        } catch (_err2) {
            return false;
        }
    }

    // Manejador delegado único para fallbacks de imágenes sin onerror inline ni bucles infinitos
    document.addEventListener(
        'error',
        function (evt) {
            const img = evt.target;
            if (!img || img.tagName !== 'IMG') return;
            if (img.dataset.fallbackApplied === '1') {
                const name = img.dataset.avatarName || img.alt || 'Tlatoa';
                const size = parseInt(img.dataset.avatarSize || String(img.width || 48), 10) || 48;
                if (img.parentNode) {
                    img.parentNode.replaceChild(createInitialsAvatarElement(name, size), img);
                }
                return;
            }
            img.dataset.fallbackApplied = '1';
            const nextSrc = safeUrl(img.dataset.fallbackSrc, '');
            if (nextSrc && img.getAttribute('src') !== nextSrc) {
                img.setAttribute('src', nextSrc);
            } else if (img.dataset.avatarName && img.parentNode) {
                const size = parseInt(img.dataset.avatarSize || String(img.width || 48), 10) || 48;
                img.parentNode.replaceChild(createInitialsAvatarElement(img.dataset.avatarName, size), img);
            } else {
                img.style.display = 'none';
            }
        },
        true
    );

    global.TlatoaUI = {
        escapeHtml,
        safeUrl,
        safeHexColor,
        debounce,
        getInitials,
        createInitialsAvatarElement,
        safeCopyText,
    };
})(window);
