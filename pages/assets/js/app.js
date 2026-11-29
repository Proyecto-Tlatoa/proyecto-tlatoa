/**
 * Proyecto Tlatoa — Controlador del Catálogo Estático PWA (GitHub Pages)
 * Búsqueda insensible a acentos, filtros combinados, vistas Tarjetas/Lista, mapa y accesibilidad WCAG.
 */
(function () {
    'use strict';

    const U = window.TlatoaPagesUtils || {};
    const Exp = window.TlatoaPagesExport || {};
    const MapMod = window.TlatoaPagesMap || {};
    const escapeHtml = U.escapeHtml || ((s) => String(s || ''));
    const safeHex = U.safeHexColor || ((c) => (/^#[0-9a-fA-F]{3,8}$/.test(String(c || '')) ? c : '#59616B'));
    const safeUrl = U.safeUrl || ((u) => (String(u || '').startsWith('https://') ? u : '#'));
    const renderAvatar = U.renderAvatarHtml || (() => '');
    const renderPartyBadge = U.renderPartyBadgeHtml || ((p) => escapeHtml(p));
    const normalizeState = MapMod.normalizeStateName || ((e) => String(e || 'México'));

    const CATEGORY_LABELS = {
        todos: 'Todos',
        presidente: 'Presidencia de la República',
        gobernador: 'Gobernatura / Jefatura',
        senador: 'Senado de la República',
        diputado_federal: 'Diputación Federal',
        alcalde: 'Presidencia Municipal / Alcaldía',
        diputado_local: 'Congreso Local',
    };

    const PAGE_SIZE = 60;
    let ALL_DATA = [];
    let CURRENT_FILTERED = [];
    let currentCat = 'todos';
    let currentState = 'todos';
    let currentParty = 'todos';
    let currentStatus = 'todos';
    let currentSort = 'relevancia';
    let viewMode = 'cards';
    let debounceTimer = null;
    let toastTimer = null;
    let lastQuery = '';
    let renderedCount = PAGE_SIZE;
    let bsModalInstance = null;
    let bsDownloadsModal = null;
    let bsMethodologyModal = null;
    let mapController = null;

    const resultsGrid = document.getElementById('resultsGrid');
    const resultsFooter = document.getElementById('resultsFooter');
    const searchInput = document.getElementById('searchInput');
    const btnClearSearch = document.getElementById('btnClearSearch');
    const resultCount = document.getElementById('resultCount');
    const latencyStat = document.getElementById('latencyStat');
    const statusBadge = document.getElementById('statusBadge');
    const stateFilter = document.getElementById('stateFilter');
    const partyFilter = document.getElementById('partyFilter');
    const statusFilter = document.getElementById('statusFilter');
    const sortSelect = document.getElementById('sortSelect');
    const activeFiltersBar = document.getElementById('activeFiltersBar');
    const activeFiltersChips = document.getElementById('activeFiltersChips');
    const mobileFiltersBadge = document.getElementById('mobileFiltersBadge');
    const advancedFiltersRow = document.getElementById('advancedFiltersRow');
    const btnToggleAdvancedFilters = document.getElementById('btnToggleAdvancedFilters');
    const btnViewCards = document.getElementById('btnViewCards');
    const btnViewList = document.getElementById('btnViewList');
    const detailModalEl = document.getElementById('detailModal');
    const downloadsModalEl = document.getElementById('downloadsModal');
    const methodologyModalEl = document.getElementById('methodologyModal');
    const btnTop = document.getElementById('btnTop');
    const toastRegion = document.getElementById('liveToastRegion');

    function normalizeText(str) {
        return String(str || '')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .toLowerCase();
    }

    function showToast(message) {
        if (!toastRegion || !message) return;
        clearTimeout(toastTimer);
        toastRegion.innerHTML = `<div class="tl-toast-pill"><i class="bi bi-check-circle-fill text-success" aria-hidden="true"></i><span>${escapeHtml(message)}</span></div>`;
        toastTimer = setTimeout(() => {
            toastRegion.innerHTML = '';
        }, 3200);
    }

    function applyTheme(theme) {
        const next = theme === 'dark' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-bs-theme', next);
        document.documentElement.setAttribute('data-theme', next);
        try {
            localStorage.setItem('tlatoa-theme', next);
        } catch (_) {}

        const metaTheme = document.querySelector('meta[name="theme-color"]');
        if (metaTheme) metaTheme.setAttribute('content', next === 'dark' ? '#0B1220' : '#005FCC');

        const btn = document.getElementById('btnThemeToggle');
        if (btn) {
            btn.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
            btn.setAttribute('aria-label', next === 'dark' ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro');
            const icon = btn.querySelector('i');
            if (icon) icon.className = next === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
        }
    }

    function initTheme() {
        let saved = 'light';
        try {
            const stored = localStorage.getItem('tlatoa-theme') || localStorage.getItem('tlatoa_theme');
            if (stored === 'dark' || stored === 'light') {
                saved = stored;
            } else if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
                saved = 'dark';
            }
        } catch (_) {}
        applyTheme(saved);
    }

    function applyViewMode(mode, shouldRender) {
        viewMode = mode === 'list' ? 'list' : 'cards';
        try {
            localStorage.setItem('tlatoa_view', viewMode);
        } catch (_) {}

        if (btnViewCards) {
            const isCards = viewMode === 'cards';
            btnViewCards.classList.toggle('active', isCards);
            btnViewCards.setAttribute('aria-pressed', isCards ? 'true' : 'false');
        }
        if (btnViewList) {
            const isList = viewMode === 'list';
            btnViewList.classList.toggle('active', isList);
            btnViewList.setAttribute('aria-pressed', isList ? 'true' : 'false');
        }
        if (resultsGrid) {
            resultsGrid.className = viewMode === 'list'
                ? 'd-flex flex-column gap-2'
                : 'row row-cols-1 row-cols-sm-2 row-cols-lg-3 row-cols-xl-4 g-3';
        }
        if (shouldRender && ALL_DATA.length) {
            renderGridInitial(CURRENT_FILTERED.slice(0, renderedCount), CURRENT_FILTERED.length);
        }
    }

    function updateOnlineStatus() {
        const netBadge = document.getElementById('networkBadge');
        if (!netBadge) return;
        if (navigator.onLine) {
            netBadge.innerHTML = '<i class="bi bi-wifi text-success me-1" aria-hidden="true"></i> En línea';
            netBadge.className = 'badge tl-network-badge rounded-pill px-3 py-2 small';
        } else {
            netBadge.innerHTML = '<i class="bi bi-wifi-off text-accessible-warning me-1" aria-hidden="true"></i> Modo Offline (PWA)';
            netBadge.className = 'badge bg-warning-subtle text-dark border border-warning-subtle rounded-pill px-3 py-2 small';
        }
    }

    function populateKpisAndMetadata() {
        const total = ALL_DATA.length;
        const active = ALL_DATA.filter((d) => d.a === 1).length;
        const withSource = ALL_DATA.filter((d) => d.u && String(d.u).trim().length > 0).length;
        const sourcePct = total ? Math.round((withSource / total) * 100) : 0;

        const heroTotalCount = document.getElementById('heroTotalCount');
        const kpiTotal = document.getElementById('kpiTotal');
        const kpiActivos = document.getElementById('kpiActivos');
        const kpiFuentes = document.getElementById('kpiFuentes');
        const kpiFuentesPct = document.getElementById('kpiFuentesPct');
        const dlMeta = document.getElementById('downloadCatalogMeta');

        if (heroTotalCount) heroTotalCount.textContent = `${total.toLocaleString()} servidores públicos`;
        if (kpiTotal) kpiTotal.textContent = total.toLocaleString();
        if (kpiActivos) kpiActivos.textContent = active.toLocaleString();
        if (kpiFuentes) kpiFuentes.textContent = withSource.toLocaleString();
        if (kpiFuentesPct) kpiFuentesPct.innerHTML = `${sourcePct}% verificables <i class="bi bi-info-circle" aria-hidden="true"></i>`;
        if (statusBadge) {
            statusBadge.innerHTML = `<i class="bi bi-circle-fill me-1 tl-dot-icon" aria-hidden="true"></i> ${total.toLocaleString()} Registros`;
        }
        if (dlMeta) {
            dlMeta.textContent = `${total.toLocaleString()} registros consolidados con enlaces oficiales .gob.mx`;
        }

        // Contadores de píldoras por categoría
        const catCounts = { todos: total };
        for (const item of ALL_DATA) {
            catCounts[item.k] = (catCounts[item.k] || 0) + 1;
        }
        document.querySelectorAll('[data-count-cat]').forEach((el) => {
            const k = el.getAttribute('data-count-cat');
            el.textContent = (catCounts[k] || 0).toLocaleString();
        });
    }

    function populateFilters() {
        if (stateFilter) {
            const stateSet = new Set(ALL_DATA.map((d) => d._state).filter(Boolean));
            const sorted = [...stateSet].sort((a, b) => {
                if (a === 'Nacional') return 1;
                if (b === 'Nacional') return -1;
                return a.localeCompare(b, 'es');
            });
            stateFilter.innerHTML = '<option value="todos">Todas las entidades (32 + Nacional)</option>';
            sorted.forEach((st) => {
                const opt = document.createElement('option');
                opt.value = st;
                opt.textContent = st;
                stateFilter.appendChild(opt);
            });
        }

        if (partyFilter) {
            const counts = {};
            for (const item of ALL_DATA) {
                const p = item.p || 'Sin datos';
                counts[p] = (counts[p] || 0) + 1;
            }
            const sortedParties = Object.keys(counts).sort((a, b) => counts[b] - counts[a] || a.localeCompare(b, 'es'));
            partyFilter.innerHTML = '<option value="todos">Todos los partidos</option>';
            sortedParties.forEach((p) => {
                const opt = document.createElement('option');
                opt.value = p;
                opt.textContent = `${p} (${counts[p].toLocaleString()})`;
                partyFilter.appendChild(opt);
            });
        }
    }

    function createCardNode(p) {
        const color = safeHex(p.c, '#59616B');
        const stateLabel = p._state || p.e || 'México';
        const statusBadgeHtml = p.a
            ? '<span class="badge bg-success-subtle text-success border border-success-subtle rounded-pill">En funciones</span>'
            : '<span class="badge bg-secondary-subtle text-secondary border rounded-pill">Histórico</span>';

        if (viewMode === 'list') {
            const row = document.createElement('article');
            row.className = 'catalog-list-item';
            row.setAttribute('tabindex', '0');
            row.setAttribute('role', 'button');
            row.setAttribute('data-slug', p.s);
            row.setAttribute('aria-label', `Ver expediente de ${p.n}, ${p.r}`);
            row.style.setProperty('--party-accent', color);

            row.innerHTML = (
                `<div class="d-flex align-items-center min-w-0 flex-grow-1">` +
                `  ${renderAvatar(p.n, p.f, color, 44, '')}` +
                `  <div style="min-width:0;flex:1;">` +
                `    <div class="fw-bold text-truncate">${escapeHtml(p.n)}</div>` +
                `    <div class="small text-secondary text-truncate">${escapeHtml(p.r)} &bull; ${escapeHtml(stateLabel)}</div>` +
                `  </div>` +
                `</div>` +
                `<div class="d-flex flex-wrap align-items-center gap-2 flex-shrink-0">` +
                `  ${renderPartyBadge(p.p, color)}` +
                `  ${statusBadgeHtml}` +
                `  <span class="text-primary small fw-semibold">Ver ficha <i class="bi bi-chevron-right" aria-hidden="true"></i></span>` +
                `</div>`
            );
            return row;
        }

        const col = document.createElement('div');
        col.className = 'col';
        col.innerHTML = (
            `<article class="card-pol" tabindex="0" role="button" data-slug="${escapeHtml(p.s)}" style="--party-accent:${color};" aria-label="Ver expediente de ${escapeHtml(p.n)}">` +
            `  <div>` +
            `    <div class="d-flex justify-content-between align-items-center mb-2 gap-2">` +
            `      <div style="min-width:0;max-width:60%;">${renderPartyBadge(p.p, color)}</div>` +
            `      <span class="card-pol-meta d-flex align-items-center gap-1 text-truncate"><i class="bi bi-geo-alt" aria-hidden="true"></i><span class="text-truncate">${escapeHtml(stateLabel)}</span></span>` +
            `    </div>` +
            `    <div class="d-flex align-items-center">` +
            `      ${renderAvatar(p.n, p.f, color, 48, '')}` +
            `      <div style="min-width:0;flex:1;">` +
            `        <div class="card-pol-name" title="${escapeHtml(p.n)}">${escapeHtml(p.n)}</div>` +
            `        <div class="card-pol-role mt-1" title="${escapeHtml(p.r)}">${escapeHtml(p.r)}</div>` +
            `      </div>` +
            `    </div>` +
            `  </div>` +
            `  <div class="mt-3 pt-2 border-top tl-border d-flex justify-content-between align-items-center">` +
            `    ${statusBadgeHtml}` +
            `    <span class="text-primary small fw-semibold">Ver ficha <i class="bi bi-chevron-right" aria-hidden="true"></i></span>` +
            `  </div>` +
            `</article>`
        );
        return col;
    }

    function updatePaginationFooter(totalCount) {
        if (!resultsFooter) return;
        const shown = Math.min(renderedCount, totalCount);
        if (totalCount === 0) {
            resultsFooter.innerHTML = '';
            return;
        }

        const pct = Math.min(100, Math.round((shown / totalCount) * 100));
        const remaining = totalCount - shown;
        const progressHtml = (
            `<div class="tl-progress-wrap">` +
            `  <div class="small text-secondary mb-1">Mostrando ${shown.toLocaleString()} de ${totalCount.toLocaleString()} (${pct}%)</div>` +
            `  <div class="tl-progress-bar" aria-hidden="true"><div class="tl-progress-fill" style="width:${pct}%;"></div></div>` +
            `</div>`
        );

        const loadBtnHtml = remaining > 0
            ? `<button type="button" id="btnLoadMore" class="btn btn-outline-primary rounded-pill px-4 py-2 fw-semibold small btn-touch"><i class="bi bi-plus-circle me-1" aria-hidden="true"></i> Cargar más representantes (+${Math.min(PAGE_SIZE, remaining).toLocaleString()})</button>`
            : `<div class="small text-secondary"><i class="bi bi-check2-all text-success me-1" aria-hidden="true"></i>Fin de los resultados</div>`;

        resultsFooter.innerHTML = progressHtml + loadBtnHtml;
    }

    function renderGridInitial(items, totalCount) {
        if (!resultsGrid) return;
        resultsGrid.innerHTML = '';

        if (!items.length) {
            resultsGrid.innerHTML = (
                '<div class="col-12 tl-grid-full text-center py-5 tl-section-card">' +
                '  <div class="fs-1 mb-2" aria-hidden="true">🦉</div>' +
                '  <h3 class="h5 fw-bold">Sin coincidencias</h3>' +
                '  <p class="text-secondary small mb-3">No se encontraron representantes con la combinación actual de búsqueda y filtros.</p>' +
                '  <button type="button" id="btnEmptyReset" class="btn btn-primary rounded-pill px-4 btn-touch">Restablecer filtros</button>' +
                '</div>'
            );
            updatePaginationFooter(0);
            return;
        }

        const frag = document.createDocumentFragment();
        for (const p of items) {
            frag.appendChild(createCardNode(p));
        }
        resultsGrid.appendChild(frag);
        updatePaginationFooter(totalCount);
    }

    function loadMore() {
        if (!resultsGrid) return;
        const prevCount = renderedCount;
        renderedCount += PAGE_SIZE;
        const nextSlice = CURRENT_FILTERED.slice(prevCount, renderedCount);
        const frag = document.createDocumentFragment();
        for (const p of nextSlice) {
            frag.appendChild(createCardNode(p));
        }
        resultsGrid.appendChild(frag);
        updatePaginationFooter(CURRENT_FILTERED.length);

        if (resultCount) {
            resultCount.textContent = `Mostrando ${Math.min(renderedCount, CURRENT_FILTERED.length).toLocaleString()} de ${CURRENT_FILTERED.length.toLocaleString()} resultados`;
        }
    }

    function updateActiveFilterChips() {
        const chips = [];
        if (lastQuery) chips.push({ key: 'q', label: `Búsqueda: "${lastQuery}"` });
        if (currentCat !== 'todos') chips.push({ key: 'cat', label: `Cargo: ${CATEGORY_LABELS[currentCat] || currentCat}` });
        if (currentStatus !== 'todos') chips.push({ key: 'status', label: `Estatus: ${currentStatus === 'activos' ? 'En funciones' : 'Histórico'}` });
        if (currentState !== 'todos') chips.push({ key: 'state', label: `Entidad: ${currentState}` });
        if (currentParty !== 'todos') chips.push({ key: 'party', label: `Partido: ${currentParty}` });

        const advCount = [currentStatus !== 'todos', currentState !== 'todos', currentParty !== 'todos', currentSort !== 'relevancia'].filter(Boolean).length;
        if (mobileFiltersBadge) {
            mobileFiltersBadge.textContent = String(advCount);
            mobileFiltersBadge.classList.toggle('d-none', advCount === 0);
        }

        if (!activeFiltersBar || !activeFiltersChips) return;
        if (!chips.length) {
            activeFiltersBar.hidden = true;
            activeFiltersChips.innerHTML = '';
            return;
        }
        activeFiltersBar.hidden = false;
        activeFiltersChips.innerHTML = chips.map((c) => (
            `<button type="button" class="tl-active-chip" data-clear-filter="${escapeHtml(c.key)}" aria-label="Quitar filtro ${escapeHtml(c.label)}">` +
            `  <span>${escapeHtml(c.label)}</span>` +
            `  <i class="bi bi-x" aria-hidden="true"></i>` +
            `</button>`
        )).join('');
    }

    function syncControlValues() {
        document.querySelectorAll('.filter-pill[data-cat]').forEach((b) => {
            const active = b.dataset.cat === currentCat;
            b.classList.toggle('active', active);
            b.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        if (stateFilter) stateFilter.value = currentState;
        if (partyFilter) partyFilter.value = currentParty;
        if (statusFilter) statusFilter.value = currentStatus;
        if (sortSelect) sortSelect.value = currentSort;
        if (btnClearSearch && searchInput) btnClearSearch.hidden = searchInput.value.trim().length === 0;
    }

    function resetAllFilters(notify) {
        currentCat = 'todos';
        currentState = 'todos';
        currentParty = 'todos';
        currentStatus = 'todos';
        currentSort = 'relevancia';
        lastQuery = '';
        if (searchInput) searchInput.value = '';
        syncControlValues();
        filterAndRender(true);
        if (notify) showToast('Filtros restablecidos.');
    }

    function filterAndRender(resetPagination) {
        const t0 = performance.now();
        if (resetPagination) renderedCount = PAGE_SIZE;

        let filtered = ALL_DATA;
        if (currentCat !== 'todos') filtered = filtered.filter((item) => item.k === currentCat);
        if (currentState !== 'todos') filtered = filtered.filter((item) => item._state === currentState);
        if (currentParty !== 'todos') filtered = filtered.filter((item) => item.p === currentParty);
        if (currentStatus === 'activos') filtered = filtered.filter((item) => item.a === 1);
        if (currentStatus === 'historicos') filtered = filtered.filter((item) => item.a !== 1);

        if (lastQuery.length > 0) {
            const tokens = normalizeText(lastQuery).split(/\s+/).filter(Boolean);
            if (tokens.length > 0) {
                filtered = filtered.filter((item) => tokens.every((tok) => item._norm.includes(tok)));
            }
        }

        if (currentSort !== 'relevancia') {
            filtered = [...filtered];
            if (currentSort === 'nombre_asc') {
                filtered.sort((a, b) => (a.n || '').localeCompare(b.n || '', 'es'));
            } else if (currentSort === 'nombre_desc') {
                filtered.sort((a, b) => (b.n || '').localeCompare(a.n || '', 'es'));
            } else if (currentSort === 'estado_asc') {
                filtered.sort((a, b) => (a._state || '').localeCompare(b._state || '', 'es') || (a.n || '').localeCompare(b.n || '', 'es'));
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

        syncControlValues();
        updateActiveFilterChips();
        renderGridInitial(filtered.slice(0, renderedCount), filtered.length);
    }

    function getDetailModal() {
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

    function openMethodologyModal() {
        if (!bsMethodologyModal && typeof bootstrap !== 'undefined' && methodologyModalEl) {
            bsMethodologyModal = bootstrap.Modal.getOrCreateInstance(methodologyModalEl);
        }
        if (bsMethodologyModal) bsMethodologyModal.show();
    }

    function openDetails(slug) {
        const p = ALL_DATA.find((item) => item.s === slug);
        if (!p) return;

        window.location.hash = `#/politico/${encodeURIComponent(slug)}`;

        const color = safeHex(p.c, '#005FCC');
        const avatarHtml = renderAvatar(p.n, p.f, color, 88, 'modal-avatar-center');
        const officialHref = safeUrl(p.u, '#');
        const stateLabel = p._state || p.e || 'México';
        const catLabel = CATEGORY_LABELS[p.k] || p.k;

        const titleEl = document.getElementById('detailModalLabel');
        if (titleEl) titleEl.textContent = p.n;

        const modalHeader = document.getElementById('modalPolHeader');
        if (modalHeader) {
            modalHeader.innerHTML = (
                `<div class="text-center w-100 pb-2">` +
                `  ${avatarHtml}` +
                `  <h3 class="h5 fw-bold mb-2">${escapeHtml(p.n)}</h3>` +
                `  <div class="d-flex justify-content-center align-items-center gap-2 flex-wrap">` +
                `    ${renderPartyBadge(p.p, color)}` +
                `    <span class="badge ${p.a ? 'bg-success-subtle text-success border border-success-subtle' : 'bg-secondary-subtle text-secondary border'} rounded-pill px-3 py-1">${p.a ? 'En funciones' : 'Histórico'}</span>` +
                `  </div>` +
                `</div>`
            );
        }

        const modalBody = document.getElementById('modalPolBody');
        if (modalBody) {
            const sourceBtn = officialHref !== '#'
                ? `<a href="${escapeHtml(officialHref)}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-primary flex-grow-1 rounded-pill d-flex align-items-center justify-content-center gap-2 btn-touch"><span>Verificar documento oficial</span><i class="bi bi-box-arrow-up-right" aria-hidden="true"></i></a>`
                : `<span class="btn btn-sm tl-btn-secondary flex-grow-1 rounded-pill disabled">Fuente oficial en revisión</span>`;

            modalBody.innerHTML = (
                `<div class="d-flex flex-column gap-2 text-start small">` +
                `  <div class="p-3 rounded-3 tl-surface-alt">` +
                `    <div class="text-secondary fw-semibold mb-1" style="font-size:0.72rem;">CARGO OFICIAL REGISTRADO</div>` +
                `    <div class="fw-semibold">${escapeHtml(p.r)}</div>` +
                `  </div>` +
                `  <div class="row g-2">` +
                `    <div class="col-12 col-sm-6">` +
                `      <div class="p-3 rounded-3 tl-surface-alt h-100">` +
                `        <div class="text-secondary fw-semibold mb-1" style="font-size:0.72rem;">ENTIDAD</div>` +
                `        <div class="fw-semibold">${escapeHtml(stateLabel)}</div>` +
                `      </div>` +
                `    </div>` +
                `    <div class="col-12 col-sm-6">` +
                `      <div class="p-3 rounded-3 tl-surface-alt h-100">` +
                `        <div class="text-secondary fw-semibold mb-1" style="font-size:0.72rem;">ÁMBITO</div>` +
                `        <div class="fw-semibold">${escapeHtml(catLabel)}</div>` +
                `      </div>` +
                `    </div>` +
                `  </div>` +
                `  <div class="p-3 rounded-3 tl-surface-alt">` +
                `    <div class="text-secondary fw-semibold mb-1" style="font-size:0.72rem;">IDENTIFICADOR CANÓNICO (SLUG)</div>` +
                `    <code class="text-primary text-break">${escapeHtml(p.s)}</code>` +
                `  </div>` +
                `  <div class="d-flex flex-wrap gap-2 pt-1">` +
                `    <button type="button" id="btnModalFilterState" class="btn btn-sm tl-btn-secondary rounded-pill px-3 btn-touch flex-grow-1">Ver más de ${escapeHtml(stateLabel)}</button>` +
                `    <button type="button" id="btnModalFilterParty" class="btn btn-sm tl-btn-secondary rounded-pill px-3 btn-touch flex-grow-1">Ver más de ${escapeHtml(p.p)}</button>` +
                `  </div>` +
                `  <div class="p-3 rounded-3 tl-surface-alt mt-1">` +
                `    <div class="d-flex align-items-center gap-1 text-success fw-bold mb-1">` +
                `      <i class="bi bi-patch-check-fill" aria-hidden="true"></i> Fuente Gubernamental Oficial` +
                `    </div>` +
                `    <p class="text-secondary mb-2">Registro cotejado contra portales oficiales de transparencia:</p>` +
                `    <div class="d-flex gap-2">` +
                `      ${sourceBtn}` +
                `      <button type="button" id="btnShareModalPol" class="btn btn-sm tl-btn-secondary rounded-pill px-3 btn-touch" title="Compartir o copiar ficha" aria-label="Compartir o copiar enlace de ficha"><i class="bi bi-share" aria-hidden="true"></i></button>` +
                `    </div>` +
                `  </div>` +
                `</div>`
            );

            const shareBtn = document.getElementById('btnShareModalPol');
            if (shareBtn && Exp.sharePolitico) {
                shareBtn.addEventListener('click', () => Exp.sharePolitico(p.s, p.n, p.r, shareBtn));
            }

            const btnState = document.getElementById('btnModalFilterState');
            if (btnState) {
                btnState.addEventListener('click', () => {
                    const modal = getDetailModal();
                    if (modal) modal.hide();
                    currentState = stateLabel;
                    currentCat = 'todos';
                    currentParty = 'todos';
                    filterAndRender(true);
                    scrollToCatalog();
                });
            }

            const btnParty = document.getElementById('btnModalFilterParty');
            if (btnParty) {
                btnParty.addEventListener('click', () => {
                    const modal = getDetailModal();
                    if (modal) modal.hide();
                    currentParty = p.p;
                    currentCat = 'todos';
                    filterAndRender(true);
                    scrollToCatalog();
                });
            }
        }

        const modal = getDetailModal();
        if (modal) modal.show();
    }

    function scrollToCatalog() {
        const el = document.getElementById('catalogo');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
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
            scrollToCatalog();
        }
    }

    async function loadData() {
        try {
            const res = await fetch('./data/search_index.json');
            if (!res.ok) throw new Error('HTTP ' + res.status);
            const raw = await res.json();
            ALL_DATA = Array.isArray(raw) ? raw.map((d) => {
                const st = normalizeState(d.e, d.k);
                return {
                    ...d,
                    _state: st,
                    _norm: normalizeText(`${d.n || ''} ${d.e || ''} ${st} ${d.p || ''} ${d.r || ''}`),
                };
            }) : [];

            populateKpisAndMetadata();
            populateFilters();

            const params = new URLSearchParams(window.location.search);
            if (params.has('q') && searchInput) {
                searchInput.value = params.get('q');
                lastQuery = searchInput.value.trim();
            }
            if (params.has('cat')) currentCat = params.get('cat') || 'todos';
            if (params.has('estado')) currentState = normalizeState(params.get('estado'), currentCat);
            if (params.has('partido')) currentParty = params.get('partido') || 'todos';
            if (params.has('estatus')) currentStatus = params.get('estatus') || 'todos';

            if (MapMod.initMapController) {
                mapController = MapMod.initMapController({
                    data: ALL_DATA,
                    onFilterState: (stateName, catHint) => {
                        currentState = stateName || 'todos';
                        if (catHint && catHint !== 'todos') currentCat = catHint;
                        filterAndRender(true);
                        scrollToCatalog();
                    },
                    onOpenPolitico: (slug) => openDetails(slug),
                });
                if (currentState !== 'todos' && mapController) {
                    mapController.selectStateByName(currentState);
                }
            }

            filterAndRender(true);
            updateOnlineStatus();
            handleHashState();
        } catch (_err) {
            if (resultsGrid) {
                resultsGrid.innerHTML = (
                    '<div class="col-12 tl-grid-full text-center py-5 tl-section-card">' +
                    '  <div class="fs-1 mb-2" aria-hidden="true">🦉</div>' +
                    '  <h3 class="h5 fw-bold text-danger">No se pudo cargar el catálogo de datos</h3>' +
                    '  <p class="text-secondary small">Verifica que <code>data/search_index.json</code> esté disponible o revisa tu conexión.</p>' +
                    '</div>'
                );
            }
        }
    }

    initTheme();
    try {
        applyViewMode(localStorage.getItem('tlatoa_view') || 'cards', false);
    } catch (_) {
        applyViewMode('cards', false);
    }

    window.addEventListener('scroll', () => {
        if (btnTop) btnTop.style.display = window.scrollY > 400 ? 'flex' : 'none';
    });

    window.addEventListener('tlatoa:notify', (evt) => {
        if (evt.detail && evt.detail.message) showToast(evt.detail.message);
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

    // Categorías
    document.querySelectorAll('.filter-pill[data-cat]').forEach((btn) => {
        btn.addEventListener('click', () => {
            currentCat = btn.dataset.cat || 'todos';
            filterAndRender(true);
        });
    });

    if (stateFilter) {
        stateFilter.addEventListener('change', (e) => {
            currentState = e.target.value;
            if (mapController) mapController.selectStateByName(currentState === 'todos' ? '' : currentState);
            filterAndRender(true);
        });
    }

    if (partyFilter) {
        partyFilter.addEventListener('change', (e) => {
            currentParty = e.target.value;
            filterAndRender(true);
        });
    }

    if (statusFilter) {
        statusFilter.addEventListener('change', (e) => {
            currentStatus = e.target.value;
            filterAndRender(true);
        });
    }

    if (sortSelect) {
        sortSelect.addEventListener('change', (e) => {
            currentSort = e.target.value;
            filterAndRender(true);
        });
    }

    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            clearTimeout(debounceTimer);
            lastQuery = e.target.value.trim();
            if (btnClearSearch) btnClearSearch.hidden = lastQuery.length === 0;
            debounceTimer = setTimeout(() => filterAndRender(true), 60);
        });
        searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && searchInput.value.length > 0) {
                searchInput.value = '';
                lastQuery = '';
                filterAndRender(true);
            }
        });
    }

    if (btnClearSearch && searchInput) {
        btnClearSearch.addEventListener('click', () => {
            searchInput.value = '';
            lastQuery = '';
            filterAndRender(true);
            searchInput.focus();
        });
    }

    if (activeFiltersBar) {
        activeFiltersBar.addEventListener('click', (e) => {
            const chip = e.target.closest('[data-clear-filter]');
            if (!chip) return;
            const key = chip.getAttribute('data-clear-filter');
            if (key === 'q' && searchInput) {
                searchInput.value = '';
                lastQuery = '';
            } else if (key === 'cat') {
                currentCat = 'todos';
            } else if (key === 'status') {
                currentStatus = 'todos';
            } else if (key === 'state') {
                currentState = 'todos';
                if (mapController) mapController.selectStateBySlug(null);
            } else if (key === 'party') {
                currentParty = 'todos';
            }
            filterAndRender(true);
        });
    }

    const btnResetAllFilters = document.getElementById('btnResetAllFilters');
    if (btnResetAllFilters) btnResetAllFilters.addEventListener('click', () => resetAllFilters(true));

    if (btnToggleAdvancedFilters && advancedFiltersRow) {
        btnToggleAdvancedFilters.addEventListener('click', () => {
            const isHidden = advancedFiltersRow.classList.contains('d-none');
            advancedFiltersRow.classList.toggle('d-none', !isHidden);
            btnToggleAdvancedFilters.setAttribute('aria-expanded', isHidden ? 'true' : 'false');
        });
    }

    if (btnViewCards) btnViewCards.addEventListener('click', () => applyViewMode('cards', true));
    if (btnViewList) btnViewList.addEventListener('click', () => applyViewMode('list', true));

    if (resultsGrid) {
        resultsGrid.addEventListener('click', (e) => {
            const resetBtn = e.target.closest('#btnEmptyReset');
            if (resetBtn) {
                resetAllFilters(true);
                return;
            }
            const card = e.target.closest('[data-slug]');
            if (card) openDetails(card.getAttribute('data-slug'));
        });

        resultsGrid.addEventListener('keydown', (e) => {
            if (e.key !== 'Enter' && e.key !== ' ') return;
            const card = e.target.closest('[data-slug]');
            if (card) {
                e.preventDefault();
                openDetails(card.getAttribute('data-slug'));
            }
        });
    }

    if (resultsFooter) {
        resultsFooter.addEventListener('click', (e) => {
            if (e.target.closest('#btnLoadMore')) loadMore();
        });
    }

    // KPI shortcuts
    const kpiCardTotal = document.getElementById('kpiCardTotal');
    if (kpiCardTotal) kpiCardTotal.addEventListener('click', () => { resetAllFilters(false); scrollToCatalog(); });

    const kpiCardActivos = document.getElementById('kpiCardActivos');
    if (kpiCardActivos) {
        kpiCardActivos.addEventListener('click', () => {
            currentStatus = 'activos';
            filterAndRender(true);
            scrollToCatalog();
        });
    }

    const kpiCardEstados = document.getElementById('kpiCardEstados');
    if (kpiCardEstados) {
        kpiCardEstados.addEventListener('click', () => {
            const p = document.getElementById('panorama');
            if (p) p.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
    }

    const kpiCardFuentes = document.getElementById('kpiCardFuentes');
    if (kpiCardFuentes) kpiCardFuentes.addEventListener('click', openMethodologyModal);

    // Panorama toggle
    const btnTogglePanorama = document.getElementById('btnTogglePanorama');
    const panoramaBody = document.getElementById('panoramaBody');
    if (btnTogglePanorama && panoramaBody) {
        btnTogglePanorama.addEventListener('click', () => {
            const willHide = !panoramaBody.hidden;
            panoramaBody.hidden = willHide;
            btnTogglePanorama.setAttribute('aria-expanded', willHide ? 'false' : 'true');
            btnTogglePanorama.innerHTML = willHide
                ? '<i class="bi bi-chevron-down me-1" aria-hidden="true"></i><span>Mostrar mapa</span>'
                : '<i class="bi bi-chevron-up me-1" aria-hidden="true"></i><span>Ocultar mapa</span>';
        });
    }

    // Footer quick categories
    document.querySelectorAll('[data-quick-cat]').forEach((link) => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            currentCat = link.getAttribute('data-quick-cat') || 'todos';
            filterAndRender(true);
            scrollToCatalog();
        });
    });

    // Modals & Actions
    const btnOpenDownloads = document.getElementById('btnOpenDownloads');
    if (btnOpenDownloads) btnOpenDownloads.addEventListener('click', openDownloadsModal);

    document.querySelectorAll('[data-open-methodology]').forEach((btn) => {
        btn.addEventListener('click', openMethodologyModal);
    });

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

    const mainNavCollapse = document.getElementById('mainNavCollapse');
    if (mainNavCollapse) {
        mainNavCollapse.querySelectorAll('.tl-nav-link').forEach((navItem) => {
            navItem.addEventListener('click', () => {
                if (typeof bootstrap !== 'undefined' && window.innerWidth < 992) {
                    const inst = bootstrap.Collapse.getInstance(mainNavCollapse);
                    if (inst) inst.hide();
                }
            });
        });
    }

    // Global keyboard shortcut `/` or Ctrl/Cmd+K to focus search
    document.addEventListener('keydown', (e) => {
        if (!searchInput) return;
        const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
        const isEditable = tag === 'input' || tag === 'textarea' || tag === 'select' || (e.target && e.target.isContentEditable);
        if ((e.key === '/' && !isEditable) || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k')) {
            e.preventDefault();
            searchInput.focus();
            searchInput.select();
        }
    });

    loadData();
})();
