/**
 * Proyecto Tlatoa — Spotlight Search Controller (Ctrl+K)
 * Modal accesible con trampa de foco, restauración de foco en móvil, teclado ↑/↓ y AbortController.
 */
(function () {
    'use strict';

    const modal = document.getElementById('spotlightModal');
    const input = document.getElementById('spotlightInput');
    const resultsContainer = document.getElementById('spotlightResults');
    const btnOpen = document.getElementById('btnOpenSpotlight');
    const btnClose = document.getElementById('btnCloseSpotlight');

    if (!modal || !input || !resultsContainer) return;

    const UI = window.TlatoaUI || {
        escapeHtml: (s) => String(s || ''),
        safeUrl: (u) => (u && String(u).startsWith('/') ? u : '#'),
    };

    let previousFocusEl = null;
    let activeController = null;
    let debounceTimer = null;

    function getFocusableInsideModal() {
        return Array.from(
            modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])')
        ).filter((el) => el.offsetParent !== null);
    }

    function openSpotlight(triggerEl) {
        previousFocusEl = triggerEl || document.activeElement;
        modal.style.display = 'flex';
        modal.setAttribute('aria-hidden', 'false');
        input.value = '';
        resultsContainer.innerHTML = '<div class="text-center text-muted p-4 small">Comienza a escribir para buscar...</div>';
        setTimeout(() => input.focus(), 30);
    }

    function closeSpotlight() {
        if (activeController) {
            activeController.abort();
            activeController = null;
        }
        modal.style.display = 'none';
        modal.setAttribute('aria-hidden', 'true');
        if (previousFocusEl && typeof previousFocusEl.focus === 'function' && previousFocusEl.offsetParent !== null) {
            previousFocusEl.focus();
        } else if (btnOpen && btnOpen.offsetParent !== null) {
            btnOpen.focus();
        }
    }

    if (btnOpen) btnOpen.addEventListener('click', () => openSpotlight(btnOpen));
    document.querySelectorAll('[data-open-spotlight]').forEach((btn) => {
        btn.addEventListener('click', () => openSpotlight(btn));
    });
    if (btnClose) btnClose.addEventListener('click', closeSpotlight);

    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeSpotlight();
    });

    document.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
            e.preventDefault();
            if (modal.style.display === 'flex') closeSpotlight();
            else openSpotlight(document.activeElement);
            return;
        }
        if (modal.style.display !== 'flex') return;

        if (e.key === 'Escape') {
            e.preventDefault();
            closeSpotlight();
            return;
        }
        if (e.key === 'Tab') {
            const focusables = getFocusableInsideModal();
            if (!focusables.length) return;
            const first = focusables[0];
            const last = focusables[focusables.length - 1];
            if (e.shiftKey && document.activeElement === first) {
                e.preventDefault();
                last.focus();
            } else if (!e.shiftKey && document.activeElement === last) {
                e.preventDefault();
                first.focus();
            }
            return;
        }
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            const links = Array.from(resultsContainer.querySelectorAll('a[href]'));
            if (!links.length) return;
            e.preventDefault();
            const idx = links.indexOf(document.activeElement);
            if (e.key === 'ArrowDown') {
                links[(idx + 1) % links.length].focus();
            } else {
                if (idx <= 0) input.focus();
                else links[idx - 1].focus();
            }
        }
    });

    input.addEventListener('input', (e) => {
        const query = e.target.value.trim();
        clearTimeout(debounceTimer);
        if (activeController) {
            activeController.abort();
            activeController = null;
        }
        if (query.length < 2) {
            resultsContainer.innerHTML = '<div class="text-center text-muted p-4 small">Escribe al menos 2 caracteres...</div>';
            return;
        }

        debounceTimer = setTimeout(() => {
            activeController = new AbortController();
            fetch(`/api/buscar?q=${encodeURIComponent(query)}`, { signal: activeController.signal })
                .then((r) => {
                    if (!r.ok) throw new Error('HTTP ' + r.status);
                    return r.json();
                })
                .then((data) => {
                    const items = data.resultados || [];
                    if (!items.length) {
                        resultsContainer.innerHTML =
                            `<div class="text-center text-muted p-4 small">No se encontraron resultados para "${UI.escapeHtml(query)}"</div>`;
                        return;
                    }
                    resultsContainer.innerHTML = items
                        .map((item) => {
                            const href = UI.safeUrl(item.url, '#');
                            return `
                                <a href="${UI.escapeHtml(href)}" role="option" class="d-flex align-items-center justify-content-between p-2 rounded text-decoration-none text-dark hover-bg">
                                    <div>
                                        <div class="fw-semibold small">${UI.escapeHtml(item.nombre)}</div>
                                        <span class="badge bg-light text-secondary border" style="font-size: 0.72rem;">${UI.escapeHtml(item.camara || '')} &bull; ${UI.escapeHtml(item.partido || '')}</span>
                                    </div>
                                    <small class="text-muted">${UI.escapeHtml(item.entidad || '')}</small>
                                </a>
                            `;
                        })
                        .join('');
                })
                .catch((err) => {
                    if (err && err.name === 'AbortError') return;
                    resultsContainer.innerHTML = '<div class="text-center text-danger p-4 small">Error al consultar el servicio. Intenta nuevamente.</div>';
                });
        }, 200);
    });
})();
