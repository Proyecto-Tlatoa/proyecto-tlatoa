/**
 * Proyecto Tlatoa — Controlador del Mapa Interactivo SVG y Radiografía 360 (XSS-safe + WCAG AA)
 */
(function () {
    'use strict';

    const UI = window.TlatoaUI || {
        escapeHtml: (s) => String(s || ''),
        safeUrl: (u, fb) => (u && String(u).startsWith('/') ? u : (fb || '#')),
        safeHexColor: (c, fb) => (c && /^#[0-9a-fA-F]{3,8}$/.test(c) ? c : (fb || '#59616B')),
    };

    const map = document.getElementById('mexicoSvgMap');
    const wrapper = document.querySelector('.map-svg-wrapper');
    const tooltip = document.getElementById('mapTooltip');
    const capasDataEl = document.getElementById('capasMapaJson');
    const resumen360El = document.getElementById('resumenEstados360Json');
    const mobileSelect = document.getElementById('selectorEstadoMovil');
    const fuerzaMayoritariaContainer = document.getElementById('fuerzaMayoritariaContainer');
    const capaPills = document.querySelectorAll('.capa-pill');

    let capasData = {};
    try { capasData = JSON.parse((capasDataEl && capasDataEl.textContent) || '{}'); } catch (_e) {}

    let resumen360Data = {};
    try { resumen360Data = JSON.parse((resumen360El && resumen360El.textContent) || '{}'); } catch (_e) {}

    const setTxt = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt ?? ''; };
    const setHtml = (id, htmlStr) => { const el = document.getElementById(id); if (el) el.innerHTML = htmlStr ?? ''; };
    const setHref = (id, href) => { const el = document.getElementById(id); if (el) el.href = UI.safeUrl(href, '#'); };

    let currentCapa = 'gobernadores';
    let selectedSlug = 'baja-california';
    let activeFilteredParty = null;

    const PARTY_SHORT_NAMES = [
        [['USOS Y COSTUMBRES', 'SNI', 'UYC'], 'SNI / UYC'],
        [['CONCEJO'], 'Concejo'],
        [['LITIGIO'], 'En Litigio'],
        [['SIN DATOS'], 'Sin datos'],
        [['MOVIMIENTO CIUDADANO', 'MC'], 'MC'],
        [['VERDE', 'PVEM'], 'PVEM'],
        [['TRABAJO', 'PT'], 'PT'],
        [['INDEPENDIENTE', 'SIN PARTIDO', 'INDEP'], 'Indep.'],
        [['NUEVA ALIANZA', 'PANAL'], 'PANAL'],
        [['REVOLUCIONARIO', 'PRI'], 'PRI'],
        [['ACCION NACIONAL', 'PAN'], 'PAN'],
        [['MORENA'], 'Morena'],
        [['PRD'], 'PRD'],
        [['PES', 'ENCUENTRO'], 'PES'],
    ];

    const PARTY_PALETTE = [
        ['MORENA', '#8B1C3F', '#FFFFFF'],
        ['NUEVA ALIANZA', '#007B6E', '#FFFFFF'],
        ['PANAL', '#007B6E', '#FFFFFF'],
        ['PAN', '#003893', '#FFFFFF'],
        ['VERDE', '#007A38', '#FFFFFF'],
        ['PVEM', '#007A38', '#FFFFFF'],
        ['PRI', '#C8102E', '#FFFFFF'],
        ['REVOLUCIONARIO', '#C8102E', '#FFFFFF'],
        ['PT', '#C62828', '#FFFFFF'],
        ['TRABAJO', '#C62828', '#FFFFFF'],
        ['MC', '#FF8300', '#1A1A1A'],
        ['CIUDADANO', '#FF8300', '#1A1A1A'],
        ['PES', '#582C83', '#FFFFFF'],
        ['PRD', '#FFD100', '#1A1A1A'],
        ['USOS Y COSTUMBRES', '#475569', '#FFFFFF'],
        ['INDEPENDIENTE', '#525B66', '#FFFFFF'],
        ['SIN DATOS', '#59616B', '#FFFFFF'],
    ];

    function getShortPartyName(partido) {
        if (!partido) return '';
        const upper = partido.toUpperCase().trim();
        for (const [tokens, short] of PARTY_SHORT_NAMES) {
            if (tokens.some((t) => upper.includes(t) || upper === t)) return short;
        }
        return partido;
    }

    function getPartyPalette(partido) {
        if (!partido) return { bg: '#59616B', fg: '#FFFFFF' };
        const upper = partido.toUpperCase().trim();
        for (const [key, bg, fg] of PARTY_PALETTE) {
            if (upper.includes(key)) return { bg, fg };
        }
        return { bg: '#59616B', fg: '#FFFFFF' };
    }

    function renderContrastBadge(partido, rawColor, extraCls) {
        const pal = getPartyPalette(partido);
        const bg = UI.safeHexColor(rawColor, pal.bg);
        const fg = (bg.toUpperCase() === '#FFD100' || bg.toUpperCase() === '#FF8300') ? '#1A1A1A' : pal.fg;
        return `<span class="badge rounded-pill ${extraCls || 'px-3 py-1'}" style="background-color: ${bg}; color: ${fg}; font-weight: 600;">${UI.escapeHtml(partido)}</span>`;
    }

    function applyPartyFilter(party) {
        if (!map) return;
        const paths = map.querySelectorAll('.state-path');
        const chips = fuerzaMayoritariaContainer ? fuerzaMayoritariaContainer.querySelectorAll('.party-kpi-chip') : [];
        const btnPartidos = document.getElementById('btnLimpiarFiltroPartidos');
        const hintPartidos = document.getElementById('hintFiltroPartidos');

        if (activeFilteredParty === party) {
            activeFilteredParty = null;
            paths.forEach((p) => p.classList.remove('state-dimmed', 'state-highlighted'));
            chips.forEach((c) => {
                c.classList.remove('chip-active');
                c.setAttribute('aria-pressed', 'false');
            });
            if (btnPartidos) { btnPartidos.classList.add('d-none'); btnPartidos.classList.remove('d-inline-flex'); }
            if (hintPartidos) hintPartidos.classList.remove('d-none');
        } else {
            activeFilteredParty = party;
            const targetShort = getShortPartyName(party).toUpperCase();
            paths.forEach((p) => {
                const pParty = p.getAttribute('data-party') || '';
                const pShort = getShortPartyName(pParty).toUpperCase();
                const matches = (pParty.toUpperCase() === party.toUpperCase()) || (pShort === targetShort);
                p.classList.toggle('state-dimmed', !matches);
                p.classList.toggle('state-highlighted', matches);
            });
            chips.forEach((c) => {
                const cParty = c.getAttribute('data-party') || '';
                const cShort = getShortPartyName(cParty).toUpperCase();
                const matches = (cParty.toUpperCase() === party.toUpperCase()) || (cShort === targetShort);
                c.classList.toggle('chip-active', matches);
                c.setAttribute('aria-pressed', matches ? 'true' : 'false');
            });
            if (btnPartidos) { btnPartidos.classList.remove('d-none'); btnPartidos.classList.add('d-inline-flex'); }
            if (hintPartidos) hintPartidos.classList.add('d-none');
        }
    }

    function selectState(slug) {
        if (!slug) return;
        selectedSlug = slug;
        if (mobileSelect && mobileSelect.value !== slug) mobileSelect.value = slug;
        if (map) {
            map.querySelectorAll('.state-path').forEach((el) => {
                const isSel = el.getAttribute('data-slug') === slug;
                el.classList.toggle('state-selected', isSel);
                el.setAttribute('aria-pressed', isSel ? 'true' : 'false');
            });
        }
        updateCard(slug);
    }

    function updateCard(slug) {
        selectedSlug = slug;
        const capaInfo = capasData[currentCapa];
        if (!capaInfo || !capaInfo.estados || !capaInfo.estados[slug]) return;
        const est = capaInfo.estados[slug];

        setTxt('cardCapaBadge', capaInfo.badge);
        setTxt('cardEstadoNombre', est.nombre);
        setTxt('cardEstadoSubtitulo', est.subtitulo_card);

        const pal = getPartyPalette(est.partido_mayoria);
        const partyColor = UI.safeHexColor(est.color_mayoria, pal.bg);
        const cardTitularNombre = document.getElementById('cardTitularNombre');
        const cardTitularCargo = document.getElementById('cardTitularCargo');

        if (currentCapa === 'gobernadores') {
            setTxt('cardMayoriaTitulo', 'Titular en Funciones:');
            setHtml(
                'cardEstadoMayoriaBadge',
                `<div class="d-flex align-items-center mb-1">${renderContrastBadge(est.partido_mayoria, partyColor)}</div>
                 <div class="text-secondary small d-flex align-items-center gap-1" style="font-size: 0.75rem;">
                    <i class="bi bi-calendar3 text-muted" aria-hidden="true"></i><span>${UI.escapeHtml(est.mayoria_label)}</span>
                 </div>`
            );
            if (cardTitularNombre) { cardTitularNombre.textContent = est.titular || 'Sin registro'; cardTitularNombre.style.display = 'block'; }
            if (cardTitularCargo) { cardTitularCargo.textContent = est.cargo || 'Gobernador(a) Constitucional'; cardTitularCargo.style.display = 'block'; }
            setTxt('cardDesgloseTitulo', 'Filiación Institucional:');
            setHtml('cardEstadoProgressBar', `<div class="progress-bar" style="width: 100%; background-color: ${partyColor};" title="${UI.escapeHtml(est.partido_mayoria)}"></div>`);
            setHtml(
                'cardEstadoPartidosList',
                `<div class="d-flex justify-content-between align-items-center py-1 border-bottom border-light">
                    <span class="d-flex align-items-center gap-2">
                        <span class="rounded-circle d-inline-block" style="width: 8px; height: 8px; background-color: ${partyColor};"></span>
                        <span class="text-dark fw-medium">${UI.escapeHtml(est.partido_mayoria)}</span>
                    </span>
                    <span class="badge bg-light text-dark border font-monospace"><strong>Vigente</strong></span>
                </div>`
            );
        } else {
            const tituloMayoria = currentCapa === 'alcaldias'
                ? 'Fuerza Mayoritaria en Municipios:'
                : (currentCapa === 'congresos_locales' ? 'Mayoría Parlamentaria Local:' : 'Fuerza Mayoritaria en el Congreso:');
            setTxt('cardMayoriaTitulo', tituloMayoria);
            setHtml(
                'cardEstadoMayoriaBadge',
                `<div class="d-flex align-items-center mb-1">${renderContrastBadge(est.partido_mayoria, partyColor)}</div>
                 <div class="text-secondary small d-flex align-items-center gap-1" style="font-size: 0.75rem;">
                    <i class="bi bi-pie-chart-fill text-muted" aria-hidden="true"></i><span>${UI.escapeHtml(est.mayoria_label)}</span>
                 </div>`
            );
            if (cardTitularNombre) cardTitularNombre.style.display = 'none';
            if (cardTitularCargo) cardTitularCargo.style.display = 'none';
            setTxt('cardDesgloseTitulo', 'Composición por Bancadas:');

            const total = est.total_representantes || 1;
            let progressHtml = '';
            let listHtml = '';
            for (const [pName, pCount] of Object.entries(est.conteo_partidos || {})) {
                const pct = Math.max(3, Math.round((Number(pCount) / total) * 100));
                const c = getPartyPalette(pName).bg;
                progressHtml += `<div class="progress-bar" style="width: ${pct}%; background-color: ${c};" title="${UI.escapeHtml(pName)}: ${UI.escapeHtml(pCount)}"></div>`;
                const labelUnit = currentCapa === 'alcaldias' ? (pCount === 1 ? 'alcaldía' : 'alcaldías') : 'curules';
                listHtml += `
                    <div class="d-flex justify-content-between align-items-center py-1 border-bottom border-light">
                        <span class="d-flex align-items-center gap-2">
                            <span class="rounded-circle d-inline-block" style="width: 8px; height: 8px; background-color: ${c};"></span>
                            <span class="text-dark fw-medium">${UI.escapeHtml(pName)}</span>
                        </span>
                        <span class="badge bg-light text-dark border font-monospace"><strong>${UI.escapeHtml(pCount)}</strong> ${labelUnit}</span>
                    </div>`;
            }
            setHtml('cardEstadoProgressBar', progressHtml);
            setHtml('cardEstadoPartidosList', listHtml || '<div class="text-muted small py-1">Sin datos disponibles</div>');
        }

        setHref('btnExplorarEstado', est.boton_url || '#');
        setTxt('btnExplorarText', est.boton_text || 'Explorar detalles');
        updateRadiografia360(slug);
    }

    function updateRadiografia360(slug) {
        const r = resumen360Data[slug];
        if (!r) return;

        setTxt('rad360Abbr', r.abbr || 'MEX');
        setTxt('rad360Nombre', r.nombre);
        setTxt('rad360CargosBadge', `${r.total_cargos} Cargos Auditados`);

        if (r.gobernador) setHtml('rad360GovParty', renderContrastBadge(r.gobernador.partido, r.gobernador.color, 'px-2 py-1'));
        setHref('rad360AlcLink', r.alcaldias_url);
        if (r.alcaldias) {
            setTxt('rad360AlcTotal', r.alcaldias.total);
            setHtml('rad360AlcParty', renderContrastBadge(r.alcaldias.partido, r.alcaldias.color, 'px-2 py-1'));
        }
        if (r.congreso_local) {
            setTxt('rad360LocTotal', r.congreso_local.total);
            setHtml('rad360LocParty', renderContrastBadge(r.congreso_local.partido, r.congreso_local.color, 'px-2 py-1'));
        }
        setHref('rad360FedLink', r.federal_url);
        if (r.federal) {
            setTxt('rad360FedTotal', `${r.federal.total}`);
            setHtml('rad360FedParty', renderContrastBadge(r.federal.partido, r.federal.color, 'px-2 py-1'));
        }
        setHref('rad360EstudiosLink', r.estudios_url);
        if (r.estudios) {
            setTxt('rad360EstudiosPct', `${r.estudios.superiores_pct}%`);
            setTxt('rad360EstudiosDetalle', `${r.estudios.superiores_total} con Licenciatura / Posgrado`);
            setTxt('rad360PosgradosDetalle', `${r.estudios.posgrados_total} cuentan con Posgrado`);
        }
        setHref('rad360ChapulinesLink', r.chapulines_url);
        if (r.chapulines) {
            setTxt('rad360ChapulinesPct', `${r.chapulines.pct}%`);
            setTxt('rad360ChapulinesDetalle', `${r.chapulines.total} con cambio de partido`);
            setTxt('rad360FielesDetalle', `${r.chapulines.fieles_total} han sido fieles a su partido`);
        }
        setHref('rad360BtnFichaEstatal', r.federal_url);
        setHref('rad360BtnExplorador', r.explorador_url);
        setHtml('rad360BtnExplorador', `<span>Ver ficha completa de ${UI.escapeHtml(r.nombre)}</span><i class="bi bi-arrow-right ms-1" aria-hidden="true"></i>`);
    }

    function renderCapa(capaKey) {
        currentCapa = capaKey;
        activeFilteredParty = null;
        const capaInfo = capasData[capaKey];
        if (!capaInfo) return;

        capaPills.forEach((btn) => {
            const isTarget = btn.getAttribute('data-capa') === capaKey;
            btn.classList.toggle('btn-primary', isTarget);
            btn.classList.toggle('text-white', isTarget);
            btn.classList.toggle('btn-light', !isTarget);
            btn.classList.toggle('text-dark', !isTarget);
            btn.classList.toggle('border', !isTarget);
            btn.setAttribute('aria-pressed', isTarget ? 'true' : 'false');
        });

        setTxt('badgeCapaActiva', capaInfo.badge);
        const mapaTituloSpan = document.querySelector('#mapaTitulo span');
        if (mapaTituloSpan) mapaTituloSpan.textContent = capaInfo.titulo;
        setTxt('mapaDescripcion', capaInfo.descripcion);
        setTxt('labelFuerzaMayoritaria', (capaInfo.label_fuerza || 'Fuerza mayoritaria') + ':');

        if (fuerzaMayoritariaContainer && capaInfo.fuerza_nacional) {
            fuerzaMayoritariaContainer.innerHTML = capaInfo.fuerza_nacional
                .map(([pName, count]) => {
                    const color = getPartyPalette(pName).bg;
                    const shortName = getShortPartyName(pName);
                    return `
                        <button type="button" class="party-kpi-chip" data-party="${UI.escapeHtml(pName)}" aria-pressed="false" aria-label="Filtrar entidades por ${UI.escapeHtml(pName)}">
                            <span class="party-kpi-dot" style="background-color: ${color};"></span>
                            <span class="party-kpi-name">${UI.escapeHtml(shortName)}</span>
                            <span class="party-kpi-count">${UI.escapeHtml(count)}</span>
                        </button>`;
                })
                .join('');

            fuerzaMayoritariaContainer.querySelectorAll('.party-kpi-chip').forEach((btn) => {
                btn.addEventListener('click', (e) => {
                    e.preventDefault();
                    applyPartyFilter(btn.getAttribute('data-party'));
                });
            });
        }

        if (map) {
            map.querySelectorAll('.state-path').forEach((p) => {
                p.classList.remove('state-dimmed', 'state-highlighted');
                const slug = p.getAttribute('data-slug');
                const est = capaInfo.estados[slug];
                if (est) {
                    const col = UI.safeHexColor(est.color_mayoria, getPartyPalette(est.partido_mayoria).bg);
                    p.setAttribute('fill', col);
                    p.setAttribute('data-party', est.partido_mayoria);
                    p.setAttribute('data-reps', est.total_representantes);
                    p.setAttribute('data-subtitle', est.subtitulo_card);
                    p.setAttribute('data-label', est.mayoria_label);
                    p.setAttribute('data-url', est.boton_url);
                    p.setAttribute('data-btntext', est.boton_text);
                    p.setAttribute('aria-label', `${est.nombre}: ${est.partido_mayoria}`);
                    if (est.titular) {
                        p.setAttribute('data-titular', est.titular);
                        p.setAttribute('data-cargo', est.cargo);
                        p.setAttribute('data-periodo', est.periodo);
                    } else {
                        p.removeAttribute('data-titular');
                        p.removeAttribute('data-cargo');
                        p.removeAttribute('data-periodo');
                    }
                }
            });
        }

        updateCard(selectedSlug);
    }

    function showTooltipForPath(p, clientX, clientY) {
        if (!tooltip || !wrapper) return;
        const name = p.getAttribute('data-name') || '';
        const party = p.getAttribute('data-party') || '';
        const titular = p.getAttribute('data-titular') || '';
        const reps = p.getAttribute('data-reps') || '0';
        const extra = (currentCapa === 'gobernadores' && titular)
            ? `<small>${UI.escapeHtml(titular)} &bull; ${UI.escapeHtml(party)}</small>`
            : (currentCapa === 'alcaldias'
                ? `<small>${UI.escapeHtml(reps)} alcaldías &bull; ${UI.escapeHtml(party)}</small>`
                : (currentCapa === 'congresos_locales'
                    ? `<small>${UI.escapeHtml(reps)} curules locales &bull; ${UI.escapeHtml(party)}</small>`
                    : `<small>${UI.escapeHtml(reps)} legisladores &bull; ${UI.escapeHtml(party)}</small>`));

        tooltip.innerHTML = `<strong>${UI.escapeHtml(name)}</strong><br>${extra}`;
        tooltip.style.display = 'block';
        tooltip.setAttribute('aria-hidden', 'false');

        const wRect = wrapper.getBoundingClientRect();
        let x;
        let y;
        if (typeof clientX === 'number' && typeof clientY === 'number') {
            x = clientX - wRect.left + 12;
            y = clientY - wRect.top + 10;
        } else {
            const pRect = p.getBoundingClientRect();
            x = pRect.left - wRect.left + pRect.width / 2;
            y = pRect.top - wRect.top - 10;
        }
        const maxLeft = Math.max(8, wRect.width - tooltip.offsetWidth - 12);
        const maxTop = Math.max(8, wRect.height - tooltip.offsetHeight - 8);
        tooltip.style.left = Math.max(8, Math.min(x, maxLeft)) + 'px';
        tooltip.style.top = Math.max(8, Math.min(y, maxTop)) + 'px';
    }

    function hideTooltip() {
        if (!tooltip) return;
        tooltip.style.display = 'none';
        tooltip.setAttribute('aria-hidden', 'true');
    }

    capaPills.forEach((btn) => {
        btn.addEventListener('click', () => {
            const capa = btn.getAttribute('data-capa');
            if (capa && capa !== currentCapa) renderCapa(capa);
        });
    });

    if (mobileSelect) {
        mobileSelect.addEventListener('change', (e) => selectState(e.target.value));
    }

    if (map) {
        const paths = map.querySelectorAll('.state-path');
        paths.forEach((p) => {
            p.addEventListener('mouseenter', (e) => showTooltipForPath(p, e.clientX, e.clientY));
            p.addEventListener('mousemove', (e) => showTooltipForPath(p, e.clientX, e.clientY));
            p.addEventListener('mouseleave', hideTooltip);
            p.addEventListener('focus', () => showTooltipForPath(p));
            p.addEventListener('blur', hideTooltip);

            const handleSelect = () => selectState(p.getAttribute('data-slug'));
            p.addEventListener('click', handleSelect);
            p.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    handleSelect();
                }
            });
        });
    }

    function limpiarTodosLosFiltros() {
        activeFilteredParty = null;
        if (map) map.querySelectorAll('.state-path').forEach((p) => p.classList.remove('state-dimmed', 'state-highlighted'));
        if (fuerzaMayoritariaContainer) {
            fuerzaMayoritariaContainer.querySelectorAll('.party-kpi-chip').forEach((c) => {
                c.classList.remove('chip-active');
                c.setAttribute('aria-pressed', 'false');
            });
        }
        const btnPartidos = document.getElementById('btnLimpiarFiltroPartidos');
        if (btnPartidos) { btnPartidos.classList.add('d-none'); btnPartidos.classList.remove('d-inline-flex'); }
        const hintPartidos = document.getElementById('hintFiltroPartidos');
        if (hintPartidos) hintPartidos.classList.remove('d-none');
        selectState('baja-california');
    }

    const btnLimpiar = document.getElementById('btnLimpiarFiltro');
    if (btnLimpiar) btnLimpiar.addEventListener('click', (e) => { e.preventDefault(); limpiarTodosLosFiltros(); });
    const btnLimpiarPartidos = document.getElementById('btnLimpiarFiltroPartidos');
    if (btnLimpiarPartidos) btnLimpiarPartidos.addEventListener('click', (e) => { e.preventDefault(); limpiarTodosLosFiltros(); });

    if (capasData && capasData.gobernadores) renderCapa('gobernadores');
})();
