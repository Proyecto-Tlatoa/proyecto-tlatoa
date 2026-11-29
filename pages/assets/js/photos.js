/**
 * Proyecto Tlatoa — Módulo de Fotografías Seguras (Sin rastreadores ni proxies de terceros)
 * Utiliza exclusivamente archivos locales empaquetados y fallback de iniciales CSS.
 */
(function (global) {
    'use strict';

    const HEX_RE = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;

    function escapeHtml(str) {
        if (str === null || str === undefined) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    function safeHexColor(color, fallback) {
        const fb = fallback || '#59616B';
        const val = String(color || '').trim();
        return HEX_RE.test(val) ? val : fb;
    }

    function safeUrl(rawUrl, fallback) {
        const fb = fallback || '#';
        const val = String(rawUrl || '').trim();
        if (!val) return fb;
        if (val.startsWith('./') || (val.startsWith('/') && !val.startsWith('//'))) return val;
        if (/^https?:\/\//i.test(val)) return val;
        return fb;
    }

    function resolvePhotoUrl(rawUrl) {
        if (!rawUrl) return '';
        const val = String(rawUrl).trim();
        if (val.startsWith('./assets/photos/')) return val;
        if (val.startsWith('/assets/photos/')) return '.' + val;
        return '';
    }

    function getInitials(name) {
        const words = String(name || 'TL').trim().split(/\s+/).filter(Boolean);
        if (words.length >= 2) return (words[0][0] + words[1][0]).toUpperCase();
        return (words[0] || 'TL').substring(0, 2).toUpperCase();
    }

    function createInitialsAvatarNode(name, color, size, extraClass) {
        const safeColor = safeHexColor(color, '#005FCC');
        const px = Number(size) || 46;
        const div = document.createElement('div');
        div.className = 'avatar-fallback-circle ' + (extraClass || '');
        div.style.width = `${px}px`;
        div.style.height = `${px}px`;
        div.style.minWidth = `${px}px`;
        div.style.fontSize = `${Math.round(px * 0.36)}px`;
        div.style.borderColor = safeColor;
        div.setAttribute('aria-hidden', 'true');
        div.textContent = getInitials(name);
        return div;
    }

    function renderPartyBadgeHtml(party, color) {
        const safeColor = safeHexColor(color, '#59616B');
        const label = escapeHtml(party || 'Sin datos');
        return (
            `<span class="party-pill-badge" title="${label}">` +
            `  <span class="party-dot" style="background-color:${safeColor};" aria-hidden="true"></span>` +
            `  <span class="text-truncate">${label}</span>` +
            `</span>`
        );
    }

    function renderAvatarHtml(name, rawPhotoUrl, color, size, extraClass) {
        const safeColor = safeHexColor(color, '#005FCC');
        const px = Number(size) || 46;
        const localPhoto = resolvePhotoUrl(rawPhotoUrl);
        if (localPhoto) {
            return (
                `<img src="${escapeHtml(localPhoto)}" ` +
                `alt="Fotografía oficial de ${escapeHtml(name)}" ` +
                `width="${px}" height="${px}" loading="lazy" referrerpolicy="no-referrer" ` +
                `class="tlatoa-avatar-img ${escapeHtml(extraClass || '')}" ` +
                `style="width:${px}px;height:${px}px;border-color:${safeColor}55;" ` +
                `data-name="${escapeHtml(name)}" data-color="${escapeHtml(safeColor)}" data-size="${px}" data-class="${escapeHtml(extraClass || '')}">`
            );
        }
        const initials = getInitials(name);
        return (
            `<div class="avatar-fallback-circle ${escapeHtml(extraClass || '')}" ` +
            `style="width:${px}px;height:${px}px;min-width:${px}px;font-size:${Math.round(px * 0.36)}px;border-color:${safeColor};" ` +
            `aria-hidden="true">${escapeHtml(initials)}</div>`
        );
    }

    // Manejador delegado único sin onerror inline
    document.addEventListener(
        'error',
        function (evt) {
            const img = evt.target;
            if (!img || img.tagName !== 'IMG' || !img.classList.contains('tlatoa-avatar-img')) return;
            const node = createInitialsAvatarNode(
                img.getAttribute('data-name') || img.alt || 'TL',
                img.getAttribute('data-color') || '#005FCC',
                img.getAttribute('data-size') || '46',
                img.getAttribute('data-class') || ''
            );
            img.replaceWith(node);
        },
        true
    );

    global.TlatoaPagesUtils = {
        escapeHtml,
        safeHexColor,
        safeUrl,
        resolvePhotoUrl,
        getInitials,
        renderAvatarHtml,
        renderPartyBadgeHtml,
    };
    global.escapeHtml = escapeHtml;
})(window);
