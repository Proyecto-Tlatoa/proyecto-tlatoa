/**
 * Proyecto Tlatoa — Controlador del Directorio de Servidores Públicos
 * Filtrado facetado via /partials/politicos, scroll infinito, URL query sync y manejo de errores.
 */
(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', () => {
        const apiUrl = '/partials/politicos';
        const inputTexto = document.getElementById('filtroTexto');
        const selectLeg = document.getElementById('filtroLegislatura');
        const selectCargo = document.getElementById('filtroCargo');
        const selectEstado = document.getElementById('filtroEstado');
        const selectPartido = document.getElementById('filtroPartido');
        const switchActivos = document.getElementById('filtroSoloActivos');
        const numMostrados = document.getElementById('numMostrados');
        const numTotales = document.getElementById('numTotales');
        const btnLimpiar = document.getElementById('btnLimpiarFiltros');
        const btnReset = document.getElementById('btnResetTodos');
        const noResultados = document.getElementById('noResultados');
        const errorBanner = document.getElementById('errorCargaPoliticos');
        const btnReintentar = document.getElementById('btnReintentarPoliticos');
        const grid = document.getElementById('gridPoliticos');
        const sentinel = document.getElementById('infiniteScrollSentinel');
        const btnCargarMas = document.getElementById('btnCargarMas');
        const loaderSpinner = document.getElementById('loaderSpinner');

        if (!grid) return;

        let currentPage = 1;
        let isLoading = false;
        let hasMore = grid.getAttribute('data-initial-has-more') === 'true';
        let currentAbortController = null;

        function parseDisplayedCount(el) {
            if (!el) return 0;
            const raw = String(el.textContent || '0').replace(/[^\d]/g, '');
            return parseInt(raw, 10) || 0;
        }

        function syncFromQueryString() {
            const qs = new URLSearchParams(window.location.search);
            if (qs.get('q') && inputTexto && !inputTexto.value) inputTexto.value = qs.get('q');
            if (qs.get('cargo') && selectCargo) selectCargo.value = qs.get('cargo');
            if (qs.get('estado') && selectEstado) selectEstado.value = qs.get('estado');
            if (qs.get('partido') && selectPartido) selectPartido.value = qs.get('partido');
            if (qs.get('leg') && selectLeg) selectLeg.value = qs.get('leg');
            if (qs.get('activo') && switchActivos) switchActivos.checked = qs.get('activo') === '1';
        }

        function getParametros(pageNumber) {
            const params = new URLSearchParams();
            params.set('page', String(pageNumber));
            params.set('limit', '32');
            const texto = (inputTexto ? inputTexto.value : '').trim();
            if (texto) params.set('q', texto);
            if (selectLeg && selectLeg.value !== 'todas') params.set('leg', selectLeg.value);
            if (selectCargo && selectCargo.value !== 'todos') params.set('cargo', selectCargo.value);
            if (selectEstado && selectEstado.value !== 'todos') params.set('estado', selectEstado.value);
            if (selectPartido && selectPartido.value !== 'todos') params.set('partido', selectPartido.value);
            if (switchActivos && switchActivos.checked) params.set('activo', '1');
            return params;
        }

        function hayFiltrosActivos() {
            return (inputTexto && inputTexto.value.trim() !== '')
                || (selectLeg && selectLeg.value !== 'todas')
                || (selectCargo && selectCargo.value !== 'todos')
                || (selectEstado && selectEstado.value !== 'todos')
                || (selectPartido && selectPartido.value !== 'todos')
                || (switchActivos && switchActivos.checked);
        }

        async function cargarLote(reset) {
            if (isLoading && !reset) return;
            if (!reset && !hasMore) return;

            if (currentAbortController) currentAbortController.abort();
            currentAbortController = new AbortController();

            isLoading = true;
            const targetPage = reset ? 1 : currentPage + 1;

            if (errorBanner) {
                errorBanner.classList.add('d-none');
                errorBanner.classList.remove('d-flex');
            }
            if (reset) {
                if (noResultados) noResultados.classList.add('d-none');
                grid.classList.remove('d-none');
            }
            if (sentinel) {
                sentinel.classList.remove('d-none');
                if (loaderSpinner) loaderSpinner.classList.remove('d-none');
                if (btnCargarMas) btnCargarMas.classList.add('d-none');
            }
            if (btnLimpiar) btnLimpiar.classList.toggle('d-none', !hayFiltrosActivos());

            try {
                const params = getParametros(targetPage);
                const response = await fetch(`${apiUrl}?${params.toString()}`, {
                    signal: currentAbortController.signal,
                    headers: { Accept: 'application/json' },
                });
                if (!response.ok) throw new Error('HTTP ' + response.status);

                const data = await response.json();
                if (reset) grid.innerHTML = '';

                if (data.html && data.html.trim() !== '') {
                    grid.insertAdjacentHTML('beforeend', data.html);
                    if (noResultados) noResultados.classList.add('d-none');
                    grid.classList.remove('d-none');
                } else if (reset) {
                    if (noResultados) noResultados.classList.remove('d-none');
                    grid.classList.add('d-none');
                }

                const totalEnDOM = grid.querySelectorAll('.politico-card-item').length;
                if (numMostrados) numMostrados.textContent = totalEnDOM.toLocaleString();
                if (numTotales && data.total_filtrados !== undefined) {
                    numTotales.textContent = Number(data.total_filtrados).toLocaleString();
                }

                currentPage = targetPage;
                hasMore = Boolean(data.has_more);
                if (!hasMore && sentinel) sentinel.classList.add('d-none');
            } catch (err) {
                if (err && err.name === 'AbortError') return;
                if (errorBanner) {
                    errorBanner.classList.remove('d-none');
                    errorBanner.classList.add('d-flex');
                }
            } finally {
                isLoading = false;
                if (loaderSpinner) loaderSpinner.classList.add('d-none');
                if (hasMore && btnCargarMas) btnCargarMas.classList.remove('d-none');
            }
        }

        function resetearFiltros() {
            if (inputTexto) inputTexto.value = '';
            if (switchActivos) switchActivos.checked = false;
            if (selectLeg) selectLeg.value = 'todas';
            if (selectCargo) selectCargo.value = 'todos';
            if (selectEstado) selectEstado.value = 'todos';
            if (selectPartido) selectPartido.value = 'todos';
            cargarLote(true);
        }

        const debouncedReload = (window.TlatoaUI && window.TlatoaUI.debounce)
            ? window.TlatoaUI.debounce(() => cargarLote(true), 220)
            : (() => cargarLote(true));

        let userHasScrolled = false;
        window.addEventListener('scroll', () => { userHasScrolled = true; }, { once: true, passive: true });

        if (btnCargarMas) {
            btnCargarMas.addEventListener('click', () => {
                userHasScrolled = true;
                cargarLote(false);
            });
        }
        if (btnReintentar) btnReintentar.addEventListener('click', () => cargarLote(true));

        if (sentinel && 'IntersectionObserver' in window) {
            const observer = new IntersectionObserver(
                (entries) => {
                    if (entries[0] && entries[0].isIntersecting && hasMore && !isLoading && userHasScrolled) {
                        cargarLote(false);
                    }
                },
                { rootMargin: '100px 0px' }
            );
            observer.observe(sentinel);
        }

        if (inputTexto) inputTexto.addEventListener('input', debouncedReload);
        if (selectLeg) selectLeg.addEventListener('change', () => cargarLote(true));
        if (selectCargo) selectCargo.addEventListener('change', () => cargarLote(true));
        if (selectEstado) selectEstado.addEventListener('change', () => cargarLote(true));
        if (selectPartido) selectPartido.addEventListener('change', () => cargarLote(true));
        if (switchActivos) switchActivos.addEventListener('change', () => cargarLote(true));
        if (btnLimpiar) btnLimpiar.addEventListener('click', resetearFiltros);
        if (btnReset) btnReset.addEventListener('click', resetearFiltros);

        function abrirReporteDesdeFiltros() {
            const texto = (inputTexto ? inputTexto.value : '').trim();
            const legText = selectLeg && selectLeg.options[selectLeg.selectedIndex] ? selectLeg.options[selectLeg.selectedIndex].text : '';
            const cargoText = selectCargo && selectCargo.options[selectCargo.selectedIndex] ? selectCargo.options[selectCargo.selectedIndex].text : '';
            const estadoText = selectEstado && selectEstado.options[selectEstado.selectedIndex] ? selectEstado.options[selectEstado.selectedIndex].text : '';
            const partidoText = selectPartido && selectPartido.options[selectPartido.selectedIndex] ? selectPartido.options[selectPartido.selectedIndex].text : '';
            const soloActivos = switchActivos ? switchActivos.checked : false;

            const cardsVisibles = Array.from(grid.querySelectorAll('.politico-card-item')).slice(0, 15);
            const politicosVisibles = cardsVisibles.map((card) => {
                const heading = card.querySelector('h2 a, h2');
                const nombre = heading ? heading.textContent.trim() : '';
                const badgeCargo = card.querySelector('.badge');
                const cargo = badgeCargo ? badgeCargo.textContent.trim() : '';
                return { nombre, cargo };
            }).filter((p) => p.nombre);

            const totalMostrados = parseDisplayedCount(numMostrados);
            const totalRegistros = parseDisplayedCount(numTotales);

            const payload = {
                filtros_activos: {
                    busqueda_texto: texto || '(ninguna)',
                    legislatura: selectLeg ? selectLeg.value : '',
                    cargo: selectCargo ? selectCargo.value : '',
                    entidad_federativa: selectEstado ? selectEstado.value : '',
                    partido_politico: selectPartido ? selectPartido.value : '',
                    solo_en_funciones: soloActivos,
                },
                resultados_obtenidos: {
                    total_filtrados: totalRegistros,
                    mostrados_en_pantalla: totalMostrados,
                    muestra_primeros_representantes: politicosVisibles,
                },
                meta: {
                    url_consulta: window.location.href,
                    fecha_reporte: new Date().toISOString(),
                },
            };

            const resumenHumano = `Filtros aplicados — Cargo: ${cargoText} | Estado: ${estadoText} | Partido: ${partidoText} | Legislatura: ${legText}${soloActivos ? ' | Solo en funciones' : ''}. Resultados: ${totalRegistros} (${politicosVisibles.length} en muestra).`;

            if (typeof window.abrirModalReporte === 'function') {
                window.abrirModalReporte({
                    tipo: 'filtro_directorio',
                    id: 'filtro_' + (selectCargo ? selectCargo.value : '') + '_' + (selectEstado ? selectEstado.value : ''),
                    nombre: `Directorio: ${cargoText} (${estadoText})`,
                    url: window.location.href,
                    filtrosJson: payload,
                    filtrosHumano: resumenHumano,
                    categoriaDefault: 'falso_positivo',
                });
            }
        }

        ['btnReportarFiltros', 'btnReportarBanner', 'btnReportarSinResultados'].forEach((id) => {
            const btn = document.getElementById(id);
            if (btn) btn.addEventListener('click', abrirReporteDesdeFiltros);
        });

        syncFromQueryString();
    });
})();
