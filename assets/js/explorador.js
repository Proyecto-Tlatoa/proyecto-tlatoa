/* Explorador Multidimensional (/explorador) — Filtros, KPIs, columnas y CSV */
(function () {
    'use strict';

    const CONFIG_STORAGE_KEY = 'tlatoa_explorador_columnas_v1';
    let abortCtrl = null;

    document.addEventListener('DOMContentLoaded', function () {
        const UI = window.TlatoaUI || {};
        const escapeHtml = UI.escapeHtml || function (s) {
            return String(s || '')
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#039;');
        };
        const safeUrl = UI.safeUrl || function (u) {
            const s = String(u || '').trim();
            if (s.startsWith('/') || s.startsWith('https://') || s.startsWith('http://')) return s;
            return '#';
        };
        const safeHex = UI.safeHexColor || function (c) {
            return /^#[0-9a-fA-F]{3,8}$/.test(String(c || '').trim()) ? String(c).trim() : '#64748B';
        };
        const debounceFn = UI.debounce || function (fn, delay) {
            let t = null;
            return function (...args) {
                clearTimeout(t);
                t = setTimeout(() => fn.apply(this, args), delay || 300);
            };
        };

        const form = document.getElementById('formFiltros');
        if (!form) return;

        const spinner = document.getElementById('loaderSpinner');
        const errorBanner = document.getElementById('errorExplorador');
        const btnReintentar = document.getElementById('btnReintentarExplorador');

        function toggleColumnaVisual(colClass, visible) {
            document.querySelectorAll('.' + colClass).forEach(el => {
                el.classList.toggle('col-hidden', !visible);
            });
        }

        function guardarConfiguracionColumnas() {
            const cfg = {};
            document.querySelectorAll('.col-toggle').forEach(chk => {
                cfg[chk.dataset.col] = chk.checked;
            });
            try {
                localStorage.setItem(CONFIG_STORAGE_KEY, JSON.stringify(cfg));
            } catch (_) {}
        }

        function actualizarConteoColumnas() {
            const el = document.getElementById('lblColsActivas');
            if (el) el.textContent = String(document.querySelectorAll('.col-toggle:checked').length);
        }

        function cargarConfiguracionColumnas() {
            let columnas = null;
            try {
                const raw = localStorage.getItem(CONFIG_STORAGE_KEY);
                if (raw) columnas = JSON.parse(raw);
            } catch (_) {}

            document.querySelectorAll('.col-toggle').forEach(chk => {
                const colClass = chk.dataset.col;
                if (columnas && Object.prototype.hasOwnProperty.call(columnas, colClass)) {
                    chk.checked = Boolean(columnas[colClass]);
                }
                toggleColumnaVisual(colClass, chk.checked);
                chk.addEventListener('change', () => {
                    toggleColumnaVisual(colClass, chk.checked);
                    guardarConfiguracionColumnas();
                    actualizarConteoColumnas();
                });
            });
            actualizarConteoColumnas();
        }

        function restablecerColumnasDefault() {
            try { localStorage.removeItem(CONFIG_STORAGE_KEY); } catch (_) {}
            const hiddenByDefault = new Set(['col-estudios', 'col-comisiones', 'col-periodo']);
            document.querySelectorAll('.col-toggle').forEach(chk => {
                chk.checked = !hiddenByDefault.has(chk.dataset.col);
                toggleColumnaVisual(chk.dataset.col, chk.checked);
            });
            actualizarConteoColumnas();
        }

        function obtenerParametrosActuales() {
            const formData = new FormData(form);
            const params = new URLSearchParams();
            for (const [k, v] of formData.entries()) {
                if (v && v !== 'todos') {
                    params.set(k, v);
                }
            }
            return params;
        }

        function actualizarKPIs(kpis, total) {
            const setTxt = (id, val) => {
                const node = document.getElementById(id);
                if (node) node.textContent = String(val);
            };
            const safeKpis = kpis || {};
            setTxt('kpiTotal', total);
            setTxt('kpiTransicion', safeKpis.con_transicion || 0);
            setTxt('kpiLicencia', safeKpis.con_licencia || 0);
            setTxt('kpiPluris', safeKpis.plurinominales || 0);
            setTxt('kpiMayoria', safeKpis.mayoria || 0);
            setTxt('kpiReelectos', safeKpis.reelectos || 0);
            setTxt('lblTotal', total);
        }

        function renderAvatarHtml(it) {
            const safeFoto = safeUrl(it.foto_url);
            const name = String(it.nombre || '');
            if (safeFoto && safeFoto !== '#') {
                return `<img src="${escapeHtml(safeFoto)}" alt="Fotografía oficial de ${escapeHtml(name)}" width="36" height="36" class="avatar-sm border" loading="lazy" referrerpolicy="no-referrer" data-avatar-name="${escapeHtml(name)}" data-avatar-size="36">`;
            }
            const initials = UI.getInitials ? UI.getInitials(name) : (name.charAt(0) || '?').toUpperCase();
            return `<div class="avatar-sm border text-secondary fw-bold small" aria-hidden="true">${escapeHtml(initials)}</div>`;
        }

        function renderizarTabla(items) {
            const tbody = document.getElementById('tablaBody');
            const lblMostrados = document.getElementById('lblMostrados');
            if (lblMostrados) lblMostrados.textContent = String(items ? items.length : 0);
            if (!tbody) return;

            if (!items || items.length === 0) {
                tbody.innerHTML = (
                    '<tr><td colspan="16" class="text-center py-5 text-muted">' +
                    '<i class="bi bi-search display-6 d-block mb-2 text-secondary" aria-hidden="true"></i>' +
                    'No se encontraron figuras públicas con los filtros seleccionados.</td></tr>'
                );
                return;
            }

            const rows = [];
            for (const it of items) {
                const profileHref = safeUrl(it.url);
                const entityHref = it.entidad_slug ? '/estados/' + encodeURIComponent(it.entidad_slug) : '#';
                const partyColor = safeHex(it.partido_actual_color);

                let nivelBadge = '<span class="badge bg-warning-subtle text-warning-emphasis border border-warning-subtle rounded-pill">Municipal</span>';
                if (it.nivel === 'Federal') {
                    nivelBadge = '<span class="badge bg-primary-subtle text-primary border border-primary-subtle rounded-pill">Federal</span>';
                } else if (it.nivel === 'Estatal') {
                    nivelBadge = '<span class="badge bg-info-subtle text-info-emphasis border border-info-subtle rounded-pill">Estatal</span>';
                }

                let transicionHtml = `<span class="text-muted small"><i class="bi bi-shield-check text-success me-1" aria-hidden="true"></i>${escapeHtml(it.partido_actual)} (Fiel)</span>`;
                if (it.tiene_transicion && Array.isArray(it.transicion_badges)) {
                    const chain = it.transicion_badges.map((b) => {
                        const bc = safeHex(b.color);
                        return `<span class="party-tag-sm border" style="background-color: ${bc}14; color: ${bc}; border-color: ${bc}40 !important;">${escapeHtml(b.nombre)}</span>`;
                    }).join('<i class="bi bi-arrow-right text-muted" style="font-size: 0.65rem;" aria-hidden="true"></i>');
                    const countPart = Array.isArray(it.transicion_lista) ? it.transicion_lista.length : it.transicion_badges.length;
                    transicionHtml = (
                        `<div class="transition-chain">${chain}</div>` +
                        `<div class="small text-danger fw-semibold" style="font-size: 0.72rem;">` +
                        `<i class="bi bi-arrow-left-right me-1" aria-hidden="true"></i>${countPart} partidos</div>`
                    );
                }

                let principioBadge = `<span class="badge bg-light text-secondary border rounded-pill" style="font-size: 0.72rem;">${escapeHtml(it.principio_eleccion)}</span>`;
                if (it.principio_tipo === 'mayoria') {
                    principioBadge = '<span class="badge bg-success-subtle text-success border border-success-subtle rounded-pill" style="font-size: 0.72rem;"><i class="bi bi-check-circle me-1" aria-hidden="true"></i>Mayoría Relativa</span>';
                } else if (it.principio_tipo === 'plurinominal') {
                    principioBadge = '<span class="badge bg-info-subtle text-info-emphasis border border-info-subtle rounded-pill" style="font-size: 0.72rem;"><i class="bi bi-card-list me-1" aria-hidden="true"></i>Plurinominal</span>';
                } else if (it.principio_tipo === 'primera_minoria') {
                    principioBadge = '<span class="badge bg-secondary-subtle text-dark border border-secondary-subtle rounded-pill" style="font-size: 0.72rem;">Primera Minoría</span>';
                }

                let licenciaSub = '';
                if (it.tiene_licencia && it.suplente_nombre) {
                    const supInner = it.suplente_slug
                        ? `<a href="/politicos/${encodeURIComponent(it.suplente_slug)}" class="fw-semibold text-primary text-decoration-none">${escapeHtml(it.suplente_nombre)} ↗</a>`
                        : `<span class="fw-semibold">${escapeHtml(it.suplente_nombre)}</span>`;
                    licenciaSub = `<div class="small" style="font-size: 0.72rem;"><span class="text-muted">Suplente:</span> ${supInner}</div>`;
                } else if (it.es_suplente && it.titular_nombre) {
                    const titInner = it.titular_slug
                        ? `<a href="/politicos/${encodeURIComponent(it.titular_slug)}" class="fw-semibold text-primary text-decoration-none">${escapeHtml(it.titular_nombre)} ↗</a>`
                        : `<span class="fw-semibold">${escapeHtml(it.titular_nombre)}</span>`;
                    licenciaSub = `<div class="small" style="font-size: 0.72rem;"><span class="text-muted">Cubre a:</span> ${titInner}</div>`;
                }

                let asistHtml = '<span class="text-muted small">-</span>';
                if (it.asistencia_pct !== null && it.asistencia_pct !== undefined) {
                    const badgeClass = it.asistencia_semaforo === 'verde' ? 'bg-success text-white' : (it.asistencia_semaforo === 'amarillo' ? 'bg-warning text-dark' : 'bg-danger text-white');
                    asistHtml = (
                        `<a href="${escapeHtml(profileHref)}#asistencia" class="text-decoration-none">` +
                        `<span class="badge ${badgeClass} rounded-pill px-2" style="font-size: 0.75rem;">${escapeHtml(it.asistencia_pct_fmt)}</span>` +
                        `<div class="text-muted" style="font-size: 0.7rem;">${escapeHtml(it.asistencia_sesiones)}</div></a>`
                    );
                }

                const initTotal = Number(it.iniciativas_total) || 0;
                const initHtml = initTotal > 0
                    ? `<a href="${escapeHtml(profileHref)}#iniciativas" class="badge bg-light text-primary border rounded-pill px-2 text-decoration-none fw-bold" style="font-size: 0.75rem;">${initTotal} ↗</a>`
                    : '<span class="text-muted small">0</span>';

                const licBadge = escapeHtml(it.licencia_badge || 'bg-secondary-subtle text-secondary');
                rows.push(`
                    <tr>
                        <td class="col-foto text-center">${renderAvatarHtml(it)}</td>
                        <td class="col-nombre sticky-col-mobile">
                            <a href="${escapeHtml(profileHref)}" class="fw-bold text-dark text-decoration-none d-block lh-sm hover-primary">${escapeHtml(it.nombre)}</a>
                        </td>
                        <td class="col-nivel">${nivelBadge}</td>
                        <td class="col-cargo"><span class="fw-semibold text-secondary">${escapeHtml(it.cargo)}</span></td>
                        <td class="col-entidad"><a href="${escapeHtml(entityHref)}" class="text-decoration-none text-dark hover-primary">${escapeHtml(it.entidad)}</a></td>
                        <td class="col-municipio"><span class="text-muted small">${escapeHtml(it.municipio || 'Representación Estatal')}</span></td>
                        <td class="col-partido">
                            <span class="party-tag-sm border" style="background-color: ${partyColor}14; color: ${partyColor}; border-color: ${partyColor}40 !important;">${escapeHtml(it.partido_actual)}</span>
                        </td>
                        <td class="col-transicion">${transicionHtml}</td>
                        <td class="col-principio">${principioBadge}</td>
                        <td class="col-licencia">
                            <span class="badge ${licBadge} rounded-pill mb-1 d-inline-block" style="font-size: 0.72rem;">${escapeHtml(it.estatus_licencia)}</span>
                            ${licenciaSub}
                        </td>
                        <td class="col-reeleccion">
                            ${it.es_reelecto ? `<span class="badge bg-dark text-white rounded-pill" style="font-size: 0.72rem;"><i class="bi bi-arrow-repeat me-1" aria-hidden="true"></i>${escapeHtml(it.reeleccion_texto)}</span>` : '<span class="text-muted small">Primer Periodo</span>'}
                        </td>
                        <td class="col-asistencia text-center">${asistHtml}</td>
                        <td class="col-iniciativas text-center">${initHtml}</td>
                        <td class="col-estudios col-hidden">
                            <div class="fw-semibold">${escapeHtml(it.grado_academico)}</div>
                            <small class="text-muted">${escapeHtml(it.disciplina)}</small>
                        </td>
                        <td class="col-comisiones col-hidden">
                            ${it.preside_comision ? `<span class="badge bg-warning-subtle text-dark border border-warning-subtle rounded-pill">Preside: ${escapeHtml(it.presidencias_str)}</span>` : `<span class="text-muted small">${Number(it.comisiones_total) || 0} comisiones</span>`}
                        </td>
                        <td class="col-periodo col-hidden">
                            <span class="badge bg-light text-secondary border">${escapeHtml(it.periodo)}</span>
                        </td>
                    </tr>`);
            }
            tbody.innerHTML = rows.join('');

            document.querySelectorAll('.col-toggle').forEach(chk => {
                toggleColumnaVisual(chk.dataset.col, chk.checked);
            });
        }

        async function ejecutarConsulta() {
            if (abortCtrl) abortCtrl.abort();
            abortCtrl = new AbortController();

            if (spinner) spinner.classList.remove('d-none');
            if (errorBanner) errorBanner.classList.add('d-none');

            const params = obtenerParametrosActuales();
            const queryParams = new URLSearchParams(params);
            queryParams.set('limit', '100');

            try {
                const resp = await fetch(`/api/explorador?${queryParams.toString()}`, {
                    signal: abortCtrl.signal,
                    headers: { 'Accept': 'application/json' }
                });
                if (!resp.ok) throw new Error('HTTP ' + resp.status);
                const data = await resp.json();
                if (!data || !data.ok) throw new Error('Error de respuesta');

                renderizarTabla(data.items);
                actualizarKPIs(data.kpis, data.total_filtrados);

                const cleanQuery = params.toString();
                const nuevaUrl = window.location.pathname + (cleanQuery ? '?' + cleanQuery : '');
                window.history.replaceState({}, '', nuevaUrl);
            } catch (err) {
                if (err.name !== 'AbortError' && errorBanner) {
                    errorBanner.classList.remove('d-none');
                }
            } finally {
                if (spinner) spinner.classList.add('d-none');
            }
        }

        function setVal(id, val) {
            const el = document.getElementById(id);
            if (el) el.value = val;
        }

        function limpiarFiltros(ejecutar = true) {
            setVal('filtroQ', '');
            setVal('filtroNivel', 'todos');
            setVal('filtroCargo', 'todos');
            setVal('filtroEntidad', 'todos');
            setVal('filtroPartido', 'todos');
            setVal('filtroPeriodo', 'todos');
            setVal('filtroEducacion', 'todos');
            setVal('filtroPrincipio', 'todos');
            setVal('filtroTransicion', 'todos');
            setVal('filtroLicencia', 'todos');
            setVal('filtroReeleccion', 'todos');
            if (ejecutar) ejecutarConsulta();
        }

        function aplicarPreset(tipo) {
            limpiarFiltros(false);
            if (tipo === 'actuales') setVal('filtroPeriodo', 'actuales');
            else if (tipo === 'chapulines') setVal('filtroTransicion', 'con_cambio');
            else if (tipo === 'pluris') setVal('filtroPrincipio', 'plurinominal');
            else if (tipo === 'mayoria') setVal('filtroPrincipio', 'mayoria');
            else if (tipo === 'licencias') setVal('filtroLicencia', 'con_licencia');
            else if (tipo === 'suplentes') setVal('filtroLicencia', 'suplentes');
            else if (tipo === 'reelectos') setVal('filtroReeleccion', 'reelecto');
            else if (tipo === 'alcaldes') {
                setVal('filtroNivel', 'municipal');
                setVal('filtroCargo', 'alcalde');
                setVal('filtroLicencia', 'en_funciones');
            } else if (tipo === 'gobernadores') {
                setVal('filtroNivel', 'estatal');
                setVal('filtroCargo', 'gobernador');
                setVal('filtroLicencia', 'en_funciones');
            }
            ejecutarConsulta();
        }

        function descargarReporteCSV() {
            const params = obtenerParametrosActuales();
            const mapCols = {
                'col-nombre': 'nombre',
                'col-nivel': 'nivel',
                'col-cargo': 'cargo',
                'col-entidad': 'entidad',
                'col-municipio': 'municipio',
                'col-partido': 'partido',
                'col-transicion': 'transicion',
                'col-principio': 'principio',
                'col-licencia': 'licencia',
                'col-reeleccion': 'reeleccion',
                'col-asistencia': 'asistencia',
                'col-iniciativas': 'iniciativas',
                'col-estudios': 'estudios',
                'col-comisiones': 'comisiones',
                'col-periodo': 'periodo'
            };
            const colsActivas = [];
            document.querySelectorAll('.col-toggle:checked').forEach(chk => {
                const apiCol = mapCols[chk.dataset.col];
                if (apiCol) colsActivas.push(apiCol);
            });
            params.set('columnas', colsActivas.join(','));
            window.location.href = `/api/explorador/exportar.csv?${params.toString()}`;
        }

        function copiarEnlaceCompartible() {
            const btn = document.getElementById('btnCopiarEnlace');
            const finish = (ok) => {
                if (!btn) return;
                const orig = btn.innerHTML;
                btn.innerHTML = ok
                    ? '<i class="bi bi-check-lg text-success" aria-hidden="true"></i> <span>¡Enlace Copiado!</span>'
                    : '<i class="bi bi-exclamation-circle text-warning" aria-hidden="true"></i> <span>Copia manualmente</span>';
                setTimeout(() => { btn.innerHTML = orig; }, 2000);
            };
            if (UI.safeCopyText) {
                UI.safeCopyText(window.location.href).then(finish);
            } else if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(window.location.href).then(() => finish(true)).catch(() => finish(false));
            } else {
                finish(false);
            }
        }

        const debouncedConsulta = debounceFn(ejecutarConsulta, 300);
        form.querySelectorAll('select, input').forEach(el => {
            if (el.tagName === 'INPUT') el.addEventListener('input', debouncedConsulta);
            else el.addEventListener('change', ejecutarConsulta);
        });

        document.querySelectorAll('[data-preset]').forEach(btn => {
            btn.addEventListener('click', () => aplicarPreset(btn.getAttribute('data-preset')));
        });

        const btnCSV = document.getElementById('btnDescargarCSV');
        if (btnCSV) btnCSV.addEventListener('click', descargarReporteCSV);

        const btnCopy = document.getElementById('btnCopiarEnlace');
        if (btnCopy) btnCopy.addEventListener('click', copiarEnlaceCompartible);

        const btnResetCols = document.getElementById('btnRestablecerColumnas');
        if (btnResetCols) btnResetCols.addEventListener('click', restablecerColumnasDefault);

        const btnClear = document.getElementById('btnLimpiarFiltros');
        if (btnClear) btnClear.addEventListener('click', () => limpiarFiltros(true));

        if (btnReintentar) btnReintentar.addEventListener('click', ejecutarConsulta);

        cargarConfiguracionColumnas();
    });
})();
