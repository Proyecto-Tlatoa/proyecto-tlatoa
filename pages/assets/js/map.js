/**
 * Proyecto Tlatoa — Módulo de Mapa Interactivo Nacional (GitHub Pages PWA)
 * Normalización canónica de 32 entidades, capas de poder, radiografía estatal y accesibilidad SVG.
 */
(function (global) {
    'use strict';

    const STATE_ALIASES = {
        'coahuila de zaragoza': 'Coahuila',
        'michoacan de ocampo': 'Michoacán',
        'veracruz de ignacio de la llave': 'Veracruz',
        'distrito federal': 'Ciudad de México',
        'ciudad de mexico': 'Ciudad de México',
        'estado de mexico': 'Estado de México',
        'mexico': 'Estado de México',
    };

    const SLUG_TO_CANONICAL = {
        'aguascalientes': 'Aguascalientes',
        'baja-california': 'Baja California',
        'baja-california-sur': 'Baja California Sur',
        'campeche': 'Campeche',
        'chiapas': 'Chiapas',
        'chihuahua': 'Chihuahua',
        'ciudad-de-mexico': 'Ciudad de México',
        'coahuila': 'Coahuila',
        'colima': 'Colima',
        'durango': 'Durango',
        'estado-de-mexico': 'Estado de México',
        'guanajuato': 'Guanajuato',
        'guerrero': 'Guerrero',
        'hidalgo': 'Hidalgo',
        'jalisco': 'Jalisco',
        'michoacan': 'Michoacán',
        'morelos': 'Morelos',
        'nayarit': 'Nayarit',
        'nuevo-leon': 'Nuevo León',
        'oaxaca': 'Oaxaca',
        'puebla': 'Puebla',
        'queretaro': 'Querétaro',
        'quintana-roo': 'Quintana Roo',
        'san-luis-potosi': 'San Luis Potosí',
        'sinaloa': 'Sinaloa',
        'sonora': 'Sonora',
        'tabasco': 'Tabasco',
        'tamaulipas': 'Tamaulipas',
        'tlaxcala': 'Tlaxcala',
        'veracruz': 'Veracruz',
        'yucatan': 'Yucatán',
        'zacatecas': 'Zacatecas',
    };

    const CANONICAL_TO_SLUG = {};
    Object.keys(SLUG_TO_CANONICAL).forEach((slug) => {
        CANONICAL_TO_SLUG[SLUG_TO_CANONICAL[slug]] = slug;
    });

    const LAYER_META = {
        gobernador: {
            label: 'Gobernadores',
            subtitle: 'Titulares vigentes del Poder Ejecutivo Estatal en las 32 entidades',
        },
        alcalde: {
            label: 'Alcaldías',
            subtitle: 'Presidencias municipales y alcaldías registradas por entidad',
        },
        diputado_local: {
            label: 'Congresos Locales',
            subtitle: 'Integración de diputaciones locales en congresos estatales',
        },
        federal: {
            label: 'Congreso Federal',
            subtitle: 'Diputaciones federales y senadurías por entidad federativa',
        },
    };

    function stripAccents(str) {
        return String(str || '')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .toLowerCase()
            .trim();
    }

    function normalizeStateName(rawState, category) {
        if (category === 'presidente') return 'Nacional';
        const raw = String(rawState || '').trim();
        if (!raw) return 'Nacional';
        const key = stripAccents(raw);
        if (key === 'nacional') return 'Nacional';
        if (STATE_ALIASES[key]) return STATE_ALIASES[key];
        return raw;
    }

    function getSlugForState(canonicalState) {
        return CANONICAL_TO_SLUG[canonicalState] || '';
    }

    function getCanonicalForPath(pathObj) {
        if (!pathObj) return '';
        if (SLUG_TO_CANONICAL[pathObj.slug]) return SLUG_TO_CANONICAL[pathObj.slug];
        return normalizeStateName(pathObj.name, '');
    }

    function computePartyStats(records) {
        const counts = {};
        const colors = {};
        for (const item of records) {
            const p = item.p || 'Sin datos';
            counts[p] = (counts[p] || 0) + 1;
            if (!colors[p] && item.c) colors[p] = item.c;
        }
        const entries = Object.keys(counts)
            .map((party) => ({
                party,
                count: counts[party],
                color: colors[party] || '#59616B',
            }))
            .sort((a, b) => b.count - a.count || a.party.localeCompare(b.party));
        return entries;
    }

    function matchLayer(item, layer) {
        if (layer === 'federal') {
            return item.k === 'diputado_federal' || item.k === 'senador';
        }
        return item.k === layer;
    }

    function initMapController(options) {
        const U = global.TlatoaPagesUtils || {};
        const escapeHtml = U.escapeHtml || ((s) => String(s || ''));
        const safeHex = U.safeHexColor || ((c) => c || '#59616B');
        const renderAvatar = U.renderAvatarHtml || (() => '');
        const renderPartyBadge = U.renderPartyBadgeHtml || ((p) => escapeHtml(p));

        const allData = Array.isArray(options.data) ? options.data : [];
        const onFilterState = typeof options.onFilterState === 'function' ? options.onFilterState : () => {};
        const onOpenPolitico = typeof options.onOpenPolitico === 'function' ? options.onOpenPolitico : () => {};

        const svgEl = document.getElementById('mexicoSvgMap');
        const mapContainer = document.getElementById('mexicoMapContainer');
        const tooltipEl = document.getElementById('mapTooltip');
        const stateSelect = document.getElementById('mapStateSelect');
        const legendEl = document.getElementById('mapPartyLegend');
        const btnClearParty = document.getElementById('btnClearMapParty');
        const layerSubtitleEl = document.getElementById('mapLayerSubtitle');
        const panelLayerLabel = document.getElementById('panelLayerLabel');
        const panelStateName = document.getElementById('panelStateName');
        const panelTotalBadge = document.getElementById('panelTotalBadge');
        const panelTitularBox = document.getElementById('panelTitularBox');
        const panelBreakdown = document.getElementById('panelBreakdown');
        const panelPartyBars = document.getElementById('panelPartyBars');
        const btnFilterState = document.getElementById('btnFilterByMapState');
        const btnFilterLabel = document.getElementById('btnFilterByMapStateLabel');
        const btnResetMap = document.getElementById('btnResetMapSelection');
        const layerButtons = document.querySelectorAll('[data-map-layer]');

        let pathsData = [];
        let currentLayer = 'gobernador';
        let selectedSlug = null;
        let highlightedParty = null;
        const pathElements = {};

        // Pre-indexar registros por entidad canónica
        const byStateAll = {};
        Object.keys(SLUG_TO_CANONICAL).forEach((slug) => {
            byStateAll[SLUG_TO_CANONICAL[slug]] = [];
        });
        for (const item of allData) {
            const st = item._state || normalizeStateName(item.e, item.k);
            if (byStateAll[st]) byStateAll[st].push(item);
        }

        function getLayerRecordsForState(canonicalState, layer) {
            const list = (byStateAll[canonicalState] || []).filter((item) => matchLayer(item, layer));
            const activeOnly = list.filter((item) => item.a === 1);
            return activeOnly.length > 0 ? activeOnly : list;
        }

        function getStateLayerSummary(canonicalState, layer) {
            const allInLayer = (byStateAll[canonicalState] || []).filter((item) => matchLayer(item, layer));
            const activeInLayer = allInLayer.filter((item) => item.a === 1);
            const pool = activeInLayer.length > 0 ? activeInLayer : allInLayer;
            const parties = computePartyStats(pool);
            const top = parties[0] || { party: 'Sin datos', color: '#64748B', count: 0 };
            const titular = activeInLayer[0] || allInLayer[0] || null;

            return {
                total: allInLayer.length,
                activeCount: activeInLayer.length,
                poolCount: pool.length,
                majorParty: top.party,
                majorColor: safeHex(top.color, '#64748B'),
                parties,
                titular,
            };
        }

        function updateTooltip(evt, text) {
            if (!tooltipEl || !mapContainer) return;
            tooltipEl.textContent = text;
            tooltipEl.style.display = 'block';
            const rect = mapContainer.getBoundingClientRect();
            const rawX = evt.clientX - rect.left + 12;
            const rawY = evt.clientY - rect.top - 34;
            const maxX = Math.max(8, rect.width - tooltipEl.offsetWidth - 10);
            const maxY = Math.max(8, rect.height - tooltipEl.offsetHeight - 8);
            tooltipEl.style.left = `${Math.min(Math.max(8, rawX), maxX)}px`;
            tooltipEl.style.top = `${Math.min(Math.max(8, rawY), maxY)}px`;
        }

        function hideTooltip() {
            if (tooltipEl) tooltipEl.style.display = 'none';
        }

        function renderLegend(nationalPartyStats) {
            if (!legendEl) return;
            const topParties = nationalPartyStats.slice(0, 7);
            if (!topParties.length) {
                legendEl.innerHTML = '<span class="small text-secondary">Sin distribución disponible en esta capa.</span>';
                return;
            }
            const label = '<span class="small text-secondary fw-semibold me-1"><i class="bi bi-pie-chart-fill text-primary me-1" aria-hidden="true"></i>Mayorías estatales:</span>';
            const chips = topParties.map((entry) => {
                const color = safeHex(entry.color, '#64748B');
                const activeCls = highlightedParty === entry.party ? ' is-active' : '';
                const pressed = highlightedParty === entry.party ? 'true' : 'false';
                return (
                    `<button type="button" class="tl-legend-chip${activeCls}" data-legend-party="${escapeHtml(entry.party)}" aria-pressed="${pressed}">` +
                    `  <span class="party-dot" style="background-color:${color};" aria-hidden="true"></span>` +
                    `  <span>${escapeHtml(entry.party)}</span>` +
                    `  <span class="tl-legend-count">${entry.count}</span>` +
                    `</button>`
                );
            }).join('');
            legendEl.innerHTML = label + chips;

            if (btnClearParty) {
                btnClearParty.classList.toggle('d-none', !highlightedParty);
            }
        }

        function renderPanel() {
            const meta = LAYER_META[currentLayer] || LAYER_META.gobernador;
            if (panelLayerLabel) panelLayerLabel.textContent = meta.label;
            if (layerSubtitleEl) layerSubtitleEl.textContent = meta.subtitle;

            if (!selectedSlug) {
                const nationalPool = allData.filter((item) => matchLayer(item, currentLayer));
                const activePool = nationalPool.filter((item) => item.a === 1);
                const partyStats = computePartyStats(activePool.length ? activePool : nationalPool);

                if (panelStateName) panelStateName.textContent = 'México (32 Entidades)';
                if (panelTotalBadge) {
                    panelTotalBadge.textContent = `${activePool.length.toLocaleString()} en funciones`;
                }
                if (panelTitularBox) {
                    panelTitularBox.innerHTML = (
                        '<div class="tl-titular-card">' +
                        '  <div class="small text-secondary mb-1 fw-semibold">Vista panorámica nacional</div>' +
                        '  <div class="small text-secondary">Haz clic en cualquier entidad del mapa o usa el selector para consultar su titular, fuerzas políticas y filtrar el catálogo.</div>' +
                        '</div>'
                    );
                }
                renderBreakdownCards(allData);
                renderPartyDistributionBars(partyStats, (activePool.length ? activePool : nationalPool).length);
                if (btnFilterLabel) btnFilterLabel.textContent = `Explorar ${meta.label.toLowerCase()} en el catálogo`;
                if (btnResetMap) btnResetMap.classList.add('d-none');
                return;
            }

            const canonical = SLUG_TO_CANONICAL[selectedSlug];
            const stateRecords = byStateAll[canonical] || [];
            const summary = getStateLayerSummary(canonical, currentLayer);

            if (panelStateName) panelStateName.textContent = canonical;
            if (panelTotalBadge) {
                panelTotalBadge.textContent = `${stateRecords.filter((i) => i.a === 1).length.toLocaleString()} activos / ${stateRecords.length.toLocaleString()} total`;
            }

            if (panelTitularBox) {
                if (currentLayer === 'gobernador' && summary.titular) {
                    const t = summary.titular;
                    const color = safeHex(t.c, '#005FCC');
                    const avatar = renderAvatar(t.n, t.f, color, 50, '');
                    panelTitularBox.innerHTML = (
                        `<div class="tl-titular-card">` +
                        `  <div class="small text-secondary fw-semibold mb-2">Titular del Ejecutivo Estatal</div>` +
                        `  <div class="d-flex align-items-center mb-2">` +
                        `    ${avatar}` +
                        `    <div style="min-width:0;flex:1;">` +
                        `      <div class="fw-bold text-truncate" title="${escapeHtml(t.n)}">${escapeHtml(t.n)}</div>` +
                        `      <div class="small text-secondary text-truncate mb-1" title="${escapeHtml(t.r)}">${escapeHtml(t.r)}</div>` +
                        `      ${renderPartyBadge(t.p, color)}` +
                        `    </div>` +
                        `  </div>` +
                        `  <button type="button" class="btn btn-sm tl-btn-secondary rounded-pill w-100 btn-touch" data-open-pol="${escapeHtml(t.s)}">` +
                        `    <i class="bi bi-person-vcard me-1" aria-hidden="true"></i>Ver ficha oficial` +
                        `  </button>` +
                        `</div>`
                    );
                } else {
                    panelTitularBox.innerHTML = (
                        `<div class="tl-titular-card">` +
                        `  <div class="d-flex align-items-center justify-content-between gap-2">` +
                        `    <div>` +
                        `      <div class="small text-secondary fw-semibold">Fuerza mayoritaria (${escapeHtml(meta.label)})</div>` +
                        `      <div class="mt-1">${renderPartyBadge(summary.majorParty, summary.majorColor)}</div>` +
                        `    </div>` +
                        `    <div class="text-end">` +
                        `      <div class="fw-bold fs-5">${summary.total.toLocaleString()}</div>` +
                        `      <div class="small text-secondary">${summary.activeCount.toLocaleString()} vigentes</div>` +
                        `    </div>` +
                        `  </div>` +
                        `</div>`
                    );
                }
            }

            renderBreakdownCards(stateRecords);
            renderPartyDistributionBars(summary.parties, summary.poolCount || 1);
            if (btnFilterLabel) btnFilterLabel.textContent = `Filtrar catálogo por ${canonical}`;
            if (btnResetMap) btnResetMap.classList.remove('d-none');
        }

        function renderBreakdownCards(records) {
            if (!panelBreakdown) return;
            const counts = {
                gobernador: records.filter((i) => i.k === 'gobernador' && i.a === 1).length || records.filter((i) => i.k === 'gobernador').length,
                alcalde: records.filter((i) => i.k === 'alcalde').length,
                diputado_local: records.filter((i) => i.k === 'diputado_local').length,
                federal: records.filter((i) => i.k === 'diputado_federal' || i.k === 'senador').length,
            };
            panelBreakdown.innerHTML = (
                `<div class="tl-breakdown-grid">` +
                `  <div class="tl-breakdown-cell"><div class="small text-secondary">Gobernatura</div><div class="fw-bold">${counts.gobernador.toLocaleString()}</div></div>` +
                `  <div class="tl-breakdown-cell"><div class="small text-secondary">Alcaldías</div><div class="fw-bold">${counts.alcalde.toLocaleString()}</div></div>` +
                `  <div class="tl-breakdown-cell"><div class="small text-secondary">Congreso Local</div><div class="fw-bold">${counts.diputado_local.toLocaleString()}</div></div>` +
                `  <div class="tl-breakdown-cell"><div class="small text-secondary">Congreso Federal</div><div class="fw-bold">${counts.federal.toLocaleString()}</div></div>` +
                `</div>`
            );
        }

        function renderPartyDistributionBars(parties, totalCount) {
            if (!panelPartyBars) return;
            const top = parties.slice(0, 4);
            if (!top.length || !totalCount) {
                panelPartyBars.innerHTML = '<div class="small text-secondary">Sin distribución partidista registrada en esta capa.</div>';
                return;
            }
            const bars = top.map((entry) => {
                const pct = Math.max(2, Math.round((entry.count / totalCount) * 100));
                const color = safeHex(entry.color, '#64748B');
                return (
                    `<div class="mb-2">` +
                    `  <div class="d-flex justify-content-between small mb-1">` +
                    `    <span class="fw-semibold text-truncate pe-2">${escapeHtml(entry.party)}</span>` +
                    `    <span class="text-secondary text-nowrap">${entry.count.toLocaleString()} (${pct}%)</span>` +
                    `  </div>` +
                    `  <div class="tl-bar-track" aria-hidden="true"><div class="tl-bar-fill" style="width:${pct}%;background-color:${color};"></div></div>` +
                    `</div>`
                );
            }).join('');
            panelPartyBars.innerHTML = `<div class="small fw-semibold text-secondary mb-2">Composición en esta vista</div>${bars}`;
        }

        function refreshMapColorsAndStates() {
            const stateMajorities = [];
            Object.keys(SLUG_TO_CANONICAL).forEach((slug) => {
                const canonical = SLUG_TO_CANONICAL[slug];
                const summary = getStateLayerSummary(canonical, currentLayer);
                stateMajorities.push({
                    slug,
                    party: summary.majorParty,
                    color: summary.majorColor,
                    total: summary.total,
                });

                const pathEl = pathElements[slug];
                if (!pathEl) return;

                pathEl.setAttribute('fill', summary.majorColor);
                pathEl.setAttribute('aria-label', `${canonical}: ${summary.majorParty} (${summary.total.toLocaleString()} registros)`);
                pathEl.setAttribute('aria-pressed', slug === selectedSlug ? 'true' : 'false');
                pathEl.dataset.party = summary.majorParty;
                pathEl.dataset.total = String(summary.total);

                pathEl.classList.toggle('is-selected', slug === selectedSlug);
                if (highlightedParty) {
                    const match = summary.majorParty === highlightedParty;
                    pathEl.classList.toggle('is-highlighted', match);
                    pathEl.classList.toggle('is-dimmed', !match);
                } else {
                    pathEl.classList.remove('is-highlighted', 'is-dimmed');
                }
            });

            // Calcular distribución de mayorías entre las 32 entidades
            const counts = {};
            const colors = {};
            for (const item of stateMajorities) {
                counts[item.party] = (counts[item.party] || 0) + 1;
                colors[item.party] = item.color;
            }
            const legendEntries = Object.keys(counts)
                .map((party) => ({ party, count: counts[party], color: colors[party] }))
                .sort((a, b) => b.count - a.count || a.party.localeCompare(b.party));

            renderLegend(legendEntries);
            renderPanel();
        }

        function selectStateBySlug(slug) {
            selectedSlug = slug && SLUG_TO_CANONICAL[slug] ? slug : null;
            if (stateSelect) stateSelect.value = selectedSlug || '';
            refreshMapColorsAndStates();
        }

        function populateStateSelect() {
            if (!stateSelect) return;
            const entries = Object.keys(SLUG_TO_CANONICAL)
                .map((slug) => ({ slug, name: SLUG_TO_CANONICAL[slug] }))
                .sort((a, b) => a.name.localeCompare(b.name, 'es'));

            stateSelect.innerHTML = '<option value="">México — Panorama Nacional (32)</option>';
            entries.forEach((entry) => {
                const opt = document.createElement('option');
                opt.value = entry.slug;
                opt.textContent = entry.name;
                stateSelect.appendChild(opt);
            });
        }

        function renderSvgPaths(paths) {
            if (!svgEl) return;
            svgEl.innerHTML = '';
            const frag = document.createDocumentFragment();

            paths.forEach((st) => {
                const slug = st.slug;
                if (!SLUG_TO_CANONICAL[slug]) return;
                const canonical = getCanonicalForPath(st);
                const pathEl = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                pathEl.setAttribute('d', st.d);
                pathEl.setAttribute('id', `tl-map-${slug}`);
                pathEl.setAttribute('class', 'tl-state-path');
                pathEl.setAttribute('tabindex', '0');
                pathEl.setAttribute('role', 'button');
                pathEl.dataset.slug = slug;
                pathEl.dataset.name = canonical;

                pathEl.addEventListener('click', () => {
                    selectStateBySlug(slug);
                });
                pathEl.addEventListener('keydown', (evt) => {
                    if (evt.key === 'Enter' || evt.key === ' ') {
                        evt.preventDefault();
                        selectStateBySlug(slug);
                    }
                });
                pathEl.addEventListener('mousemove', (evt) => {
                    const party = pathEl.dataset.party || 'Sin datos';
                    const total = Number(pathEl.dataset.total || 0).toLocaleString();
                    updateTooltip(evt, `${canonical} • ${party} (${total})`);
                });
                pathEl.addEventListener('mouseleave', hideTooltip);
                pathEl.addEventListener('blur', hideTooltip);

                pathElements[slug] = pathEl;
                frag.appendChild(pathEl);
            });

            svgEl.appendChild(frag);
            refreshMapColorsAndStates();
        }

        // Eventos UI
        layerButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                const nextLayer = btn.getAttribute('data-map-layer') || 'gobernador';
                currentLayer = nextLayer;
                highlightedParty = null;
                layerButtons.forEach((b) => {
                    const active = b === btn;
                    b.classList.toggle('active', active);
                    b.setAttribute('aria-pressed', active ? 'true' : 'false');
                });
                refreshMapColorsAndStates();
            });
        });

        if (legendEl) {
            legendEl.addEventListener('click', (evt) => {
                const chip = evt.target.closest('[data-legend-party]');
                if (!chip) return;
                const party = chip.getAttribute('data-legend-party');
                highlightedParty = highlightedParty === party ? null : party;
                refreshMapColorsAndStates();
            });
        }

        if (btnClearParty) {
            btnClearParty.addEventListener('click', () => {
                highlightedParty = null;
                refreshMapColorsAndStates();
            });
        }

        if (stateSelect) {
            stateSelect.addEventListener('change', (evt) => {
                selectStateBySlug(evt.target.value);
            });
        }

        if (panelTitularBox) {
            panelTitularBox.addEventListener('click', (evt) => {
                const btn = evt.target.closest('[data-open-pol]');
                if (!btn) return;
                const slug = btn.getAttribute('data-open-pol');
                if (slug) onOpenPolitico(slug);
            });
        }

        if (btnFilterState) {
            btnFilterState.addEventListener('click', () => {
                const targetState = selectedSlug ? SLUG_TO_CANONICAL[selectedSlug] : 'todos';
                const targetCat = currentLayer === 'federal' ? 'diputado_federal' : (selectedSlug ? 'todos' : currentLayer);
                onFilterState(targetState, targetCat);
            });
        }

        if (btnResetMap) {
            btnResetMap.addEventListener('click', () => {
                highlightedParty = null;
                selectStateBySlug(null);
            });
        }

        populateStateSelect();

        fetch('./data/mexico_paths.json')
            .then((res) => {
                if (!res.ok) throw new Error('HTTP ' + res.status);
                return res.json();
            })
            .then((json) => {
                pathsData = Array.isArray(json) ? json : [];
                renderSvgPaths(pathsData);
            })
            .catch(() => {
                if (mapContainer) {
                    mapContainer.innerHTML = (
                        '<div class="text-center p-4 text-secondary small">' +
                        '  <i class="bi bi-map fs-3 d-block mb-2" aria-hidden="true"></i>' +
                        '  Usa el selector de entidad superior para explorar la radiografía de los 32 estados.' +
                        '</div>'
                    );
                }
                const mobileWrapper = stateSelect ? stateSelect.closest('.d-lg-none') : null;
                if (mobileWrapper) mobileWrapper.classList.remove('d-lg-none');
                refreshMapColorsAndStates();
            });

        return {
            selectStateBySlug,
            selectStateByName: (name) => selectStateBySlug(getSlugForState(normalizeStateName(name, ''))),
        };
    }

    global.TlatoaPagesMap = {
        normalizeStateName,
        getSlugForState,
        SLUG_TO_CANONICAL,
        initMapController,
    };
})(window);
