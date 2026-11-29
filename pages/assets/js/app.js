/**
 * Proyecto Tlatoa — Controlador del Catálogo Estático PWA (GitHub Pages)
 * Búsqueda insensible a acentos, paginación con DocumentFragment, delegación de eventos y modo oscuro.
 */
(function () {
    'use strict';

    const U = window.TlatoaPagesUtils || {};
    const Exp = window.TlatoaPagesExport || {};
    const escapeHtml = U.escapeHtml || ((s) => String(s || ''));
    const safeHex = U.safeHexColor || ((c) => (/^#[0-9a-fA-F]{3,8}$/.test(String(c || '')) ? c : '#59616B'));
    const safeUrl = U.safeUrl || ((u) => (String(u || '').startsWith('https://') ? u : '#'));
    const renderAvatar = U.renderAvatarHtml || (() => '');

    const PAGE_SIZE = 60;
    let ALL_DATA = [];
    let CURRENT_FILTERED = [];
    let currentCat = 'todos';
    let currentState = 'todos';
    let debounceTimer = null;
    let lastQuery = '';
    let renderedCount = PAGE_SIZE;
    let bsModalInstance = null;
    let bsDownloadsModal = null;

    const resultsGrid = document.getElementById('resultsGrid');
    const searchInput = document.getElementById('searchInput');
    const resultCount = document.getElementById('resultCount');
    const latencyStat = document.getElementById('latencyStat');
    const statusBadge = document.getElementById('statusBadge');
    const stateFilter = document.getElementById('stateFilter');
    const detailModalEl = document.getElementById('detailModal');
    const downloadsModalEl = document.getElementById('downloadsModal');
    const btnTop = document.getElementById('btnTop');
    const heroTotalCount = document.getElementById('heroTotalCount');

    function normalizeText(str) {
        return String(str || '')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .toLowerCase();
    }

    function applyTheme(theme) {
        const next = theme === 'dark' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-bs-theme', next);
        try {
            localStorage.setItem('tlatoa_theme', next);
        } catch (_) {}
        const icon = document.querySelector('#btnThemeToggle i');
        if (icon) {
            icon.className = next === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
        }
    }

    function initTheme() {
        let saved = 'light';
        try {
            const stored = localStorage.getItem('tlatoa_theme');
            if (stored === 'dark' || stored === 'light') {
                saved = stored;
            } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
                saved = 'dark';
            }
        } catch (_) {}
        applyTheme(saved);
    }

    function getModalInstance() {
        if (!bsModalInstance && typeof bootstrap !== 'undefined' && detailModalEl) {
            bsModalInstance = bootstrap.Modal.getOrCreateInstance(detailModalEl);
        }
        return bsModalInstance;
    }

    function openDownloadsModal() {
        if (!bsDownloadsModal && typeof bootstrap !== 'undefined' && downloadsModalEl) {
            bsDownloadsModal = bootstrap.Modal.getOrCreateInstance(downloadsModalEl);
        }
        if (bsDownloadsModal) bsDownloadsModal.show();
    }

    function updateOnlineStatus() {
        const netBadge = document.getElementById('networkBadge');
        if (!netBadge) return;
        if (navigator.onLine) {
            netBadge.innerHTML = '<i class="bi bi-wifi text-success me-1" aria-hidden="true"></i> En línea';
            netBadge.className = 'badge bg-success-subtle text-success border border-success-subtle rounded-pill px-2 py-1 small';
        } else {
            netBadge.innerHTML = '<i class="bi bi-wifi-off text-warning me-1" aria-hidden="true"></i> Modo Offline (PWA)';
            netBadge.className = 'badge bg-warning-subtle text-warning-emphasis border border-warning-subtle rounded-pill px-2 py-1 small';
        }
    }

    function createCardColumn(p) {
        const color = safeHex(p.c, '#59616B');
        const col = document.createElement('div');
        col.className = 'col';
        const avatarHtml = renderAvatar(p.n, p.f, color, 46, '');

        col.innerHTML = (
            `<div class="card-pol" tabindex="0" role="button" data-slug="${escapeHtml(p.s)}" aria-label="Ver expediente de ${escapeHtml(p.n)}">` +
            `  <div>` +
            `    <div class="d-flex justify-content-between align-items-center mb-2 gap-1">` +
            `      <span class="badge rounded-pill fw-semibold" style="background-color:${color}18;color:${color};border:1px solid ${color}40;font-size:0.75rem;">${escapeHtml(p.p)}</span>` +
            `      <span class="text-secondary small d-flex align-items-center gap-1 text-truncate" style="font-size:0.78rem;"><i class="bi bi-geo-alt" aria-hidden="true"></i>${escapeHtml(p.e)}</span>` +
            `    </div>` +
            `    <div class="d-flex align-items-center">` +
            `      ${avatarHtml}` +
            `      <div style="overflow:hidden;flex-grow:1;">` +
            `        <div class="fw-bold text-dark text-truncate" style="font-size:0.92rem;" title="${escapeHtml(p.n)}">${escapeHtml(p.n)}</div>` +
            `        <div class="text-secondary small text-truncate" style="font-size:0.8rem;" title="${escapeHtml(p.r)}">${escapeHtml(p.r)}</div>` +
            `      </div>` +
            `    </div>` +
            `  </div>` +
            `  <div class="mt-2 pt-2 border-top d-flex justify-content-between align-items-center">` +
            `    <span class="badge ${p.a ? 'bg-success-subtle text-success' : 'bg-secondary-subtle text-secondary'} rounded-pill" style="font-size:0.7rem;">` +
            `      ${p.a ? 'En funciones' : 'Histórico'}` +
            `    </span>` +
            `    <span class="text-primary small fw-semibold" style="font-size:0.78rem;">` +
            `      Ver ficha <i class="bi bi-chevron-right" style="font-size:0.7rem;" aria-hidden="true"></i>` +
            `    </span>` +
            `  </div>` +
            `</div>`
        );
        return col;
    }

    function updateLoadMoreFooter(totalCount) {
        if (!resultsGrid) return;
        const oldFooter = document.getElementById('loadMoreFooter');
        if (oldFooter) oldFooter.remove();

        if (totalCount > renderedCount) {
            const remaining = totalCount - renderedCount;
            const wrap = document.createElement('div');
            wrap.id = 'loadMoreFooter';
            wrap.className = 'col-12 text-center py-4';
            wrap.innerHTML = (
                `<button type="button" id="btnLoadMore" class="btn btn-outline-primary rounded-pill px-4 py-2 shadow-2xs fw-semibold small btn-touch">` +
                `  <i class="bi bi-plus-circle me-1" aria-hidden="true"></i> Cargar más representantes (+${Math.min(PAGE_SIZE, remaining).toLocaleString()})` +
                `</button>` +
                `<div class="text-muted mt-2" style="font-size:0.75rem;">Quedan ${remaining.toLocaleString()} resultados por mostrar.</div>`
            );
            resultsGrid.appendChild(wrap);
        }
    }

    function renderGridInitial(items, totalCount) {
        if (!resultsGrid) return;
        resultsGrid.innerHTML = '';

        if (!items.length) {
            resultsGrid.innerHTML = (
                '<div class="col-12 text-center py-5">' +
                '  <div style="font-size:3rem;margin-bottom:8px;" aria-hidden="true">🦉</div>' +
                '  <h2 class="h5 fw-bold text-dark">Sin coincidencias</h2>' +
                '  <p class="text-muted small">No se encontraron representantes para tu búsqueda o filtros seleccionados.</p>' +
                '</div>'
            );
            return;
        }

        const frag = document.createDocumentFragment();
        for (const p of items) {
            frag.appendChild(createCardColumn(p));
        }
        resultsGrid.appendChild(frag);
        updateLoadMoreFooter(totalCount);
    }

    function loadMore() {
        if (!resultsGrid) return;
        const prevCount = renderedCount;
        renderedCount += PAGE_SIZE;
        const nextSlice = CURRENT_FILTERED.slice(prevCount, renderedCount);
        const frag = document.createDocumentFragment();
        for (const p of nextSlice) {
            frag.appendChild(createCardColumn(p));
        }
        const footer = document.getElementById('loadMoreFooter');
        if (footer) footer.remove();
        resultsGrid.appendChild(frag);
        updateLoadMoreFooter(CURRENT_FILTERED.length);

        if (resultCount) {
            resultCount.textContent = `Mostrando ${Math.min(renderedCount, CURRENT_FILTERED.length).toLocaleString()} de ${CURRENT_FILTERED.length.toLocaleString()} resultados`;
        }
    }

    function filterAndRender(resetPagination) {
        const t0 = performance.now();
        if (resetPagination) renderedCount = PAGE_SIZE;

        let filtered = ALL_DATA;
        if (currentCat !== 'todos') filtered = filtered.filter((item) => item.k === currentCat);
        if (currentState !== 'todos') filtered = filtered.filter((item) => item.e === currentState);

        if (lastQuery.length > 0) {
            const tokens = normalizeText(lastQuery).split(/\s+/).filter(Boolean);
            if (tokens.length > 0) {
                filtered = filtered.filter((item) => tokens.every((tok) => item._norm.includes(tok)));
            }
        }

        CURRENT_FILTERED = filtered;
        const elapsed = (performance.now() - t0).toFixed(1);

        if (latencyStat) {
            latencyStat.innerHTML = `Latencia: <strong class="text-success">${elapsed} ms</strong>`;
        }
        if (resultCount) {
            resultCount.textContent = `Mostrando ${Math.min(renderedCount, filtered.length).toLocaleString()} de ${filtered.length.toLocaleString()} resultados`;
        }

        renderGridInitial(filtered.slice(0, renderedCount), filtered.length);
    }

    function openDetails(slug) {
        const p = ALL_DATA.find((item) => item.s === slug);
        if (!p) return;

        window.location.hash = `#/politico/${encodeURIComponent(slug)}`;

        const color = safeHex(p.c, '#005FCC');
        const avatarHtml = renderAvatar(p.n, p.f, color, 84, 'modal-avatar-center');
        const officialHref = safeUrl(p.u, '#');

        const modalHeader = document.getElementById('modalPolHeader');
        if (modalHeader) {
            modalHeader.innerHTML = (
                `<div class="text-center w-100 pb-2">` +
                `  ${avatarHtml}` +
                `  <h3 class="h5 fw-bold text-dark mb-1">${escapeHtml(p.n)}</h3>` +
                `  <div class="d-flex justify-content-center gap-2 mt-2 flex-wrap">` +
                `    <span class="badge rounded-pill fw-semibold" style="background-color:${color}20;color:${color};border:1px solid ${color}40;padding:4px 12px;">${escapeHtml(p.p)}</span>` +
                `    <span class="badge ${p.a ? 'bg-success-subtle text-success border border-success-subtle' : 'bg-secondary-subtle text-secondary border'} rounded-pill px-3 py-1">` +
                `      ${p.a ? 'En funciones' : 'Histórico'}` +
                `    </span>` +
                `  </div>` +
                `</div>`
            );
        }

        const modalBody = document.getElementById('modalPolBody');
        if (modalBody) {
            const sourceBtn = officialHref !== '#'
                ? `<a href="${escapeHtml(officialHref)}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-primary flex-grow-1 rounded-pill d-flex align-items-center justify-content-center gap-2 btn-touch"><span>Verificar documento oficial</span><i class="bi bi-box-arrow-up-right" aria-hidden="true"></i></a>`
                : `<span class="btn btn-sm btn-outline-secondary flex-grow-1 rounded-pill disabled">Fuente oficial en revisión</span>`;

            modalBody.innerHTML = (
                `<div class="d-flex flex-column gap-2 text-start small">` +
                `  <div class="p-2 rounded-3 bg-light border">` +
                `    <div class="text-muted" style="font-size:0.74rem;">CARGO OFICIAL REGISTRADO</div>` +
                `    <div class="fw-semibold text-dark">${escapeHtml(p.r)}</div>` +
                `  </div>` +
                `  <div class="p-2 rounded-3 bg-light border">` +
                `    <div class="text-muted" style="font-size:0.74rem;">ENTIDAD FEDERATIVA</div>` +
                `    <div class="fw-semibold text-dark">${escapeHtml(p.e)}</div>` +
                `  </div>` +
                `  <div class="p-2 rounded-3 bg-light border">` +
                `    <div class="text-muted" style="font-size:0.74rem;">IDENTIFICADOR CANÓNICO (SLUG)</div>` +
                `    <code class="text-primary">${escapeHtml(p.s)}</code>` +
                `  </div>` +
                `  <div class="p-3 rounded-3 border mt-1 bg-light">` +
                `    <div class="d-flex align-items-center gap-1 text-success fw-bold mb-1">` +
                `      <i class="bi bi-patch-check-fill" aria-hidden="true"></i> Fuente Gubernamental Oficial` +
                `    </div>` +
                `    <p class="text-muted mb-2" style="font-size:0.8rem;">Registro cotejado contra portales oficiales de transparencia:</p>` +
                `    <div class="d-flex gap-2">` +
                `      ${sourceBtn}` +
                `      <button type="button" id="btnShareModalPol" class="btn btn-sm btn-outline-secondary rounded-pill px-3 btn-touch" title="Compartir ficha cívica" aria-label="Compartir ficha cívica"><i class="bi bi-share" aria-hidden="true"></i></button>` +
                `    </div>` +
                `  </div>` +
                `</div>`
            );

            const shareBtn = document.getElementById('btnShareModalPol');
            if (shareBtn && Exp.sharePolitico) {
                shareBtn.addEventListener('click', () => Exp.sharePolitico(p.s, p.n, p.r, shareBtn));
            }
        }

        const modal = getModalInstance();
        if (modal) modal.show();
    }

    function handleHashState() {
        const h = window.location.hash || '';
        if (h.startsWith('#/politico/')) {
            const slug = decodeURIComponent(h.replace(/^#\/politico\//, ''));
            if (slug) openDetails(slug);
        } else if (h.startsWith('#q=') && searchInput) {
            const val = decodeURIComponent(h.slice(3));
            searchInput.value = val;
            lastQuery = val.trim();
            filterAndRender(true);
        }
    }

    async function loadData() {
        try {
            const res = await fetch('./data/search_index.json');
            if (!res.ok) throw new Error('HTTP ' + res.status);
            const raw = await res.json();
            ALL_DATA = Array.isArray(raw) ? raw.map((d) => ({
                ...d,
                _norm: normalizeText(`${d.n || ''} ${d.e || ''} ${d.p || ''} ${d.r || ''}`),
            })) : [];

            if (statusBadge) {
                statusBadge.innerHTML = `<i class="bi bi-circle-fill me-1" style="font-size:0.5rem;" aria-hidden="true"></i> Catálogo Activo • ${ALL_DATA.length.toLocaleString()} Registros`;
            }
            if (heroTotalCount) {
                heroTotalCount.textContent = ALL_DATA.length.toLocaleString() + ' servidores públicos';
            }

            if (stateFilter) {
                const states = [...new Set(ALL_DATA.map((d) => d.e).filter(Boolean))].sort();
                states.forEach((st) => {
                    const opt = document.createElement('option');
                    opt.value = st;
                    opt.textContent = st;
                    stateFilter.appendChild(opt);
                });
            }

            const params = new URLSearchParams(window.location.search);
            if (params.has('q') && searchInput) {
                searchInput.value = params.get('q');
                lastQuery = searchInput.value.trim();
            }
            if (params.has('cat')) {
                currentCat = params.get('cat');
                document.querySelectorAll('.filter-pill').forEach((b) => {
                    b.classList.toggle('active', b.dataset.cat === currentCat);
                });
            }
            if (params.has('estado') && stateFilter) {
                currentState = params.get('estado');
                stateFilter.value = currentState;
            }

            filterAndRender(true);
            updateOnlineStatus();
            handleHashState();
        } catch (_err) {
            if (resultsGrid) {
                resultsGrid.innerHTML = (
                    '<div class="col-12 text-center py-5">' +
                    '  <div style="font-size:3rem;margin-bottom:8px;" aria-hidden="true">🦉</div>' +
                    '  <h2 class="h5 fw-bold text-danger">No se pudo cargar el catálogo de datos</h2>' +
                    '  <p class="text-muted small">Verifica que <code>data/search_index.json</code> esté disponible o revisa tu conexión.</p>' +
                    '</div>'
                );
            }
        }
    }

    initTheme();

    window.addEventListener('scroll', () => {
        if (btnTop) btnTop.style.display = window.scrollY > 400 ? 'flex' : 'none';
    });

    if (detailModalEl) {
        detailModalEl.addEventListener('hidden.bs.modal', () => {
            if (window.location.hash.startsWith('#/politico/')) {
                history.replaceState(null, '', window.location.pathname + window.location.search);
            }
        });
    }

    window.addEventListener('hashchange', handleHashState);
    window.addEventListener('online', updateOnlineStatus);
    window.addEventListener('offline', updateOnlineStatus);

    if ('serviceWorker' in navigator && window.location.protocol.startsWith('http')) {
        window.addEventListener('load', () => {
            navigator.serviceWorker.register('./sw.js').catch(() => {});
        });
    }

    document.querySelectorAll('.filter-pill').forEach((btn) => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.filter-pill').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            currentCat = btn.dataset.cat || 'todos';
            filterAndRender(true);
        });
    });

    if (stateFilter) {
        stateFilter.addEventListener('change', (e) => {
            currentState = e.target.value;
            filterAndRender(true);
        });
    }

    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            clearTimeout(debounceTimer);
            lastQuery = e.target.value.trim();
            debounceTimer = setTimeout(() => filterAndRender(true), 60);
        });
    }

    if (resultsGrid) {
        resultsGrid.addEventListener('click', (e) => {
            const loadBtn = e.target.closest('#btnLoadMore');
            if (loadBtn) {
                loadMore();
                return;
            }
            const card = e.target.closest('.card-pol[data-slug]');
            if (card) openDetails(card.getAttribute('data-slug'));
        });

        resultsGrid.addEventListener('keydown', (e) => {
            if (e.key !== 'Enter' && e.key !== ' ') return;
            const card = e.target.closest('.card-pol[data-slug]');
            if (card) {
                e.preventDefault();
                openDetails(card.getAttribute('data-slug'));
            }
        });
    }

    document.querySelectorAll('[data-quick-cat]').forEach((link) => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const cat = link.getAttribute('data-quick-cat');
            const targetPill = document.querySelector(`.filter-pill[data-cat="${CSS.escape(cat)}"]`);
            if (targetPill) targetPill.click();
            window.scrollTo({ top: 360, behavior: 'smooth' });
        });
    });

    const btnOpenDownloads = document.getElementById('btnOpenDownloads');
    if (btnOpenDownloads) btnOpenDownloads.addEventListener('click', openDownloadsModal);

    const btnExportCSV = document.getElementById('btnExportCSV');
    if (btnExportCSV && Exp.exportCurrentCSV) {
        btnExportCSV.addEventListener('click', () => Exp.exportCurrentCSV(CURRENT_FILTERED, currentCat, currentState));
    }

    const btnExportJSON = document.getElementById('btnExportJSON');
    if (btnExportJSON && Exp.exportCurrentJSON) {
        btnExportJSON.addEventListener('click', () => Exp.exportCurrentJSON(CURRENT_FILTERED, currentCat, currentState));
    }

    if (btnTop) {
        btnTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
    }

    const btnThemeToggle = document.getElementById('btnThemeToggle');
    if (btnThemeToggle) {
        btnThemeToggle.addEventListener('click', () => {
            const cur = document.documentElement.getAttribute('data-bs-theme') || 'light';
            applyTheme(cur === 'dark' ? 'light' : 'dark');
        });
    }

    loadData();
})();
