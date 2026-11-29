/* Directorio Académico (/estudios) — Carga progresiva y termómetro reactivo */
(function () {
    'use strict';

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
        const debounceFn = UI.debounce || function (fn, delay) {
            let t = null;
            return function (...args) {
                clearTimeout(t);
                t = setTimeout(() => fn.apply(this, args), delay || 250);
            };
        };

        const configEl = document.getElementById('estudiosConfig');
        if (!configEl) return;

        const apiUrl = '/partials/estudios';
        const selectorCategorias = document.getElementById('selectorCategorias');
        const selectorPartidos = document.getElementById('selectorPartidos');
        const buscadorEnVivo = document.getElementById('buscadorEnVivo');
        const btnLimpiarTexto = document.getElementById('btnLimpiarTexto');
        const filtroEstado = document.getElementById('filtroEstado');
        const filtroDisciplina = document.getElementById('filtroDisciplina');
        const filtroInstitucion = document.getElementById('filtroInstitucion');
        const switchActivos = document.getElementById('filtroSoloActivos');
        const btnLimpiarTodo = document.getElementById('btnLimpiarTodo');
        const btnRestablecerVacios = document.getElementById('btnRestablecerVacios');
        const btnDesmarcarCargos = document.getElementById('btnDesmarcarCargos');
        const cargoCheckboxes = document.querySelectorAll('.check-cargo');

        const grid = document.getElementById('gridLegisladores');
        const conteoVisible = document.getElementById('conteoVisible');
        const conteoTotal = document.getElementById('conteoTotal');
        const sinResultados = document.getElementById('sinResultados');
        const errorBanner = document.getElementById('errorCargaEstudios');
        const btnReintentar = document.getElementById('btnReintentarEstudios');
        const contenedorChips = document.getElementById('contenedorChipsActivos');
        const sentinel = document.getElementById('infiniteScrollSentinel');
        const btnCargarMas = document.getElementById('btnCargarMas');
        const loaderSpinner = document.getElementById('loaderSpinner');

        const badgePillTodos = document.getElementById('badgePillTodos');
        const badgePillPosgrados = document.getElementById('badgePillPosgrados');
        const badgePillLicenciaturas = document.getElementById('badgePillLicenciaturas');
        const badgePillMediaTrunca = document.getElementById('badgePillMediaTrunca');

        const termometroBadgeTipo = document.getElementById('termometroBadgeTipo');
        const termometroTitulo = document.getElementById('termometroTitulo');
        const termometroSubtitulo = document.getElementById('termometroSubtitulo');
        const termometroEnlaceEstado = document.getElementById('termometroEnlaceEstado');
        const linkFichaEstado = document.getElementById('linkFichaEstado');
        const termometroLeyendaValores = document.getElementById('termometroLeyendaValores');
        const barraPosgrado = document.getElementById('barraPosgrado');
        const barraLicenciatura = document.getElementById('barraLicenciatura');
        const barraMediaTrunca = document.getElementById('barraMediaTrunca');
        const termometroValPosgrado = document.getElementById('termometroValPosgrado');
        const termometroValLicenciatura = document.getElementById('termometroValLicenciatura');
        const termometroValMediaTrunca = document.getElementById('termometroValMediaTrunca');

        let categoriaActual = configEl.getAttribute('data-categoria') || 'todos';
        let partidoActual = 'todos';
        let currentPage = 1;
        let isLoading = false;
        let hasMore = configEl.getAttribute('data-has-more') === 'true';
        let currentAbortController = null;
        let userHasScrolled = false;
        let lastResetRequest = false;

        function getSelectedCargos() {
            const checked = [];
            cargoCheckboxes.forEach(cb => {
                if (cb.checked) checked.push(cb.value);
            });
            return checked;
        }

        function getParametros(pageNumber = 1) {
            const params = new URLSearchParams();
            params.set('page', pageNumber);
            params.set('limit', '32');

            if (categoriaActual && categoriaActual !== 'todos') {
                params.set('categoria', categoriaActual);
            }
            const q = (buscadorEnVivo && buscadorEnVivo.value || '').trim();
            if (q) params.set('q', q);

            const est = filtroEstado ? filtroEstado.value : 'todos';
            if (est && est !== 'todos') params.set('estado', est);

            if (partidoActual && partidoActual !== 'todos') {
                params.set('partido', partidoActual);
            }

            const disc = filtroDisciplina ? filtroDisciplina.value : 'todas';
            if (disc && disc !== 'todas') params.set('disciplina', disc);

            if (filtroInstitucion && filtroInstitucion.value !== 'todas') {
                params.set('institucion', filtroInstitucion.value);
            }

            const cargos = getSelectedCargos();
            if (cargos.length > 0) {
                params.set('cargos', cargos.join(','));
            }
            if (switchActivos && switchActivos.checked) {
                params.set('activo', '1');
            }
            return params;
        }

        function syncCargoButtonStyles() {
            cargoCheckboxes.forEach(cb => {
                const label = cb.closest('label');
                if (!label) return;
                if (cb.checked) {
                    label.classList.remove('btn-outline-secondary');
                    label.classList.add('btn-primary', 'text-white');
                } else {
                    label.classList.remove('btn-primary', 'text-white');
                    label.classList.add('btn-outline-secondary');
                }
            });
        }

        function buildChip(text, tipo, ariaDesc) {
            return (
                '<span class="badge bg-light text-dark border d-inline-flex align-items-center gap-1 rounded-pill px-2 py-1">' +
                escapeHtml(text) +
                ' <button type="button" class="btn-chip-remove" data-clear-filter="' + escapeHtml(tipo) + '" aria-label="Quitar filtro ' + escapeHtml(ariaDesc) + '">' +
                '<i class="bi bi-x" aria-hidden="true"></i></button></span>'
            );
        }

        function renderChipsActivos() {
            if (!contenedorChips) return;
            const chips = [];
            const q = (buscadorEnVivo && buscadorEnVivo.value || '').trim();
            const est = filtroEstado ? filtroEstado.value : 'todos';
            const disc = filtroDisciplina ? filtroDisciplina.value : 'todas';
            const inst = filtroInstitucion ? filtroInstitucion.value : 'todas';
            const cargos = getSelectedCargos();
            const esActivo = switchActivos && switchActivos.checked;

            if (categoriaActual !== 'todos') {
                const labels = {
                    'posgrados': 'Posgrados',
                    'licenciatura': 'Licenciaturas',
                    'media-trunca': 'Media / Trunca'
                };
                chips.push(buildChip('Nivel: ' + (labels[categoriaActual] || categoriaActual), 'categoria', 'de nivel'));
            }
            if (cargos.length > 0) {
                const cargoLabels = {
                    'senador': 'Senadores',
                    'diputado_federal': 'Dip. Federales',
                    'diputado_local': 'Dip. Locales',
                    'alcalde': 'Alcaldes',
                    'edil': 'Regidores/Síndicos',
                    'gobernador': 'Gobernadores'
                };
                const labelsTxt = cargos.map(c => cargoLabels[c] || c).join(', ');
                chips.push(buildChip('Cargos: ' + labelsTxt, 'cargos', 'de cargos'));
            }
            if (est !== 'todos' && filtroEstado) {
                const opt = filtroEstado.options[filtroEstado.selectedIndex];
                const nomEst = opt ? opt.text.split('(')[0].trim() : est;
                chips.push(buildChip('Estado: ' + nomEst, 'estado', 'de entidad'));
            }
            if (partidoActual !== 'todos') {
                chips.push(buildChip('Partido: ' + partidoActual, 'partido', 'de partido'));
            }
            if (disc !== 'todas') {
                chips.push(buildChip('Disciplina: ' + disc, 'disciplina', 'de disciplina'));
            }
            if (inst !== 'todas') {
                const instMap = { 'publica': 'Univ. Pública', 'privada': 'Univ. Privada', 'mixta': 'Formación Mixta' };
                chips.push(buildChip(instMap[inst] || inst, 'institucion', 'de institución'));
            }
            if (esActivo) {
                chips.push(buildChip('En funciones', 'activo', 'en funciones'));
            }
            if (q) {
                chips.push(buildChip('Búsqueda: "' + q + '"', 'texto', 'de búsqueda'));
            }
            contenedorChips.innerHTML = chips.join('');
        }

        function setBarWidth(el, pct) {
            if (!el) return;
            const num = Math.max(0, Math.min(100, Number(pct) || 0));
            el.style.width = num + '%';
            el.setAttribute('aria-valuenow', String(num));
        }

        async function cargarLote(reset = false) {
            if (isLoading) return;
            if (!reset && !hasMore) return;

            if (currentAbortController) {
                currentAbortController.abort();
            }
            currentAbortController = new AbortController();

            isLoading = true;
            lastResetRequest = reset;
            const targetPage = reset ? 1 : (currentPage + 1);

            if (errorBanner) errorBanner.classList.add('d-none');

            if (reset && grid) {
                grid.innerHTML = '';
                if (sinResultados) sinResultados.classList.add('d-none');
                grid.classList.remove('d-none');
            }

            if (sentinel) {
                sentinel.classList.remove('d-none');
                if (loaderSpinner) loaderSpinner.classList.remove('d-none');
                if (btnCargarMas) btnCargarMas.classList.add('d-none');
            }

            try {
                const params = getParametros(targetPage);
                const response = await fetch(`${apiUrl}?${params.toString()}`, {
                    signal: currentAbortController.signal,
                    headers: { 'Accept': 'application/json' }
                });

                if (!response.ok) throw new Error('HTTP ' + response.status);

                const data = await response.json();
                if (!data || !data.ok) throw new Error('Respuesta inválida del servidor');

                if (data.stats && data.stats.por_categoria) {
                    const pc = data.stats.por_categoria;
                    if (badgePillTodos) badgePillTodos.textContent = Number(pc.todos || 0).toLocaleString();
                    if (badgePillPosgrados) badgePillPosgrados.textContent = Number(pc.posgrados || 0).toLocaleString();
                    if (badgePillLicenciaturas) badgePillLicenciaturas.textContent = Number(pc.licenciatura || 0).toLocaleString();
                    if (badgePillMediaTrunca) badgePillMediaTrunca.textContent = Number(pc['media-trunca'] || 0).toLocaleString();
                }

                if (data.stats) {
                    const st = data.stats;
                    setBarWidth(barraPosgrado, st.pct_posgrados);
                    setBarWidth(barraLicenciatura, st.pct_licenciaturas);
                    setBarWidth(barraMediaTrunca, st.pct_media_trunca);

                    if (termometroLeyendaValores) {
                        termometroLeyendaValores.textContent = `Posgrados: ${st.pct_posgrados}% | Licenciaturas: ${st.pct_licenciaturas}% | Trunca/Media: ${st.pct_media_trunca}%`;
                    }
                    if (termometroValPosgrado) termometroValPosgrado.textContent = `${st.posgrados} (${st.pct_posgrados}%)`;
                    if (termometroValLicenciatura) termometroValLicenciatura.textContent = `${st.licenciaturas} (${st.pct_licenciaturas}%)`;
                    if (termometroValMediaTrunca) termometroValMediaTrunca.textContent = `${st.media_trunca} (${st.pct_media_trunca}%)`;

                    if (data.estado_info && data.estado_info.nombre) {
                        if (termometroBadgeTipo) termometroBadgeTipo.textContent = 'Entidad Federativa';
                        if (termometroTitulo) termometroTitulo.textContent = `${data.estado_info.nombre} (${st.total} representantes)`;
                        if (termometroSubtitulo) termometroSubtitulo.textContent = `Radiografía de preparación académica de los representantes vinculados a ${data.estado_info.nombre}.`;
                        if (linkFichaEstado) {
                            linkFichaEstado.href = '/estados/' + encodeURIComponent(data.estado_info.slug || '');
                            linkFichaEstado.textContent = `Ver expediente de ${data.estado_info.nombre} →`;
                        }
                        if (termometroEnlaceEstado) termometroEnlaceEstado.style.display = 'block';
                    } else {
                        if (termometroBadgeTipo) termometroBadgeTipo.textContent = 'Radiografía Dinámica';
                        if (termometroTitulo) termometroTitulo.textContent = `Distribución Académica (${st.total} figuras)`;
                        if (termometroSubtitulo) termometroSubtitulo.textContent = 'Radiografía de preparación curricular según los filtros de cargo, entidad y partido seleccionados.';
                        if (termometroEnlaceEstado) termometroEnlaceEstado.style.display = 'none';
                    }
                }

                if (grid) {
                    if (data.html && data.html.trim() !== '') {
                        grid.insertAdjacentHTML('beforeend', data.html);
                        if (sinResultados) sinResultados.classList.add('d-none');
                        grid.classList.remove('d-none');
                    } else if (reset) {
                        if (sinResultados) sinResultados.classList.remove('d-none');
                        grid.classList.add('d-none');
                    }
                }

                const totalEnDOM = grid ? grid.querySelectorAll('.politico-card-item').length : 0;
                if (conteoVisible) conteoVisible.textContent = totalEnDOM.toLocaleString();
                if (conteoTotal && data.total_filtrados !== undefined) {
                    conteoTotal.textContent = Number(data.total_filtrados).toLocaleString();
                }

                currentPage = targetPage;
                hasMore = Boolean(data.has_more);
                if (!hasMore && sentinel) {
                    sentinel.classList.add('d-none');
                }
            } catch (err) {
                if (err.name !== 'AbortError' && errorBanner) {
                    errorBanner.classList.remove('d-none');
                }
            } finally {
                isLoading = false;
                if (loaderSpinner) loaderSpinner.classList.add('d-none');
                if (hasMore && btnCargarMas) {
                    btnCargarMas.classList.remove('d-none');
                }
                renderChipsActivos();
            }
        }

        function setCategoriaVisual(cat) {
            if (!selectorCategorias) return;
            selectorCategorias.querySelectorAll('button[data-categoria]').forEach(function (b) {
                if (b.getAttribute('data-categoria') === cat) {
                    b.className = 'btn btn-sm rounded-pill px-3 fw-semibold btn-primary';
                } else {
                    b.className = 'btn btn-sm rounded-pill px-3 fw-semibold btn-light border text-dark';
                }
            });
        }

        function setPartidoVisual(partido) {
            if (!selectorPartidos) return;
            selectorPartidos.querySelectorAll('button[data-partido]').forEach(function (b) {
                if (b.getAttribute('data-partido') === partido) {
                    b.classList.remove('btn-light', 'border');
                    b.classList.add('btn-dark', 'active');
                } else {
                    b.classList.remove('btn-dark', 'active');
                    b.classList.add('btn-light', 'border');
                }
            });
        }

        function quitarFiltro(tipo) {
            if (tipo === 'categoria') {
                categoriaActual = 'todos';
                setCategoriaVisual('todos');
                window.history.replaceState({ categoria: 'todos' }, '', '/estudios');
            } else if (tipo === 'cargos') {
                cargoCheckboxes.forEach(cb => { cb.checked = false; });
                syncCargoButtonStyles();
            } else if (tipo === 'estado' && filtroEstado) {
                filtroEstado.value = 'todos';
            } else if (tipo === 'partido') {
                partidoActual = 'todos';
                setPartidoVisual('todos');
            } else if (tipo === 'disciplina' && filtroDisciplina) {
                filtroDisciplina.value = 'todas';
            } else if (tipo === 'institucion' && filtroInstitucion) {
                filtroInstitucion.value = 'todas';
            } else if (tipo === 'activo' && switchActivos) {
                switchActivos.checked = false;
            } else if (tipo === 'texto' && buscadorEnVivo) {
                buscadorEnVivo.value = '';
                if (btnLimpiarTexto) btnLimpiarTexto.style.display = 'none';
            }
            cargarLote(true);
        }

        function resetearTodosLosFiltros() {
            categoriaActual = 'todos';
            partidoActual = 'todos';
            if (buscadorEnVivo) buscadorEnVivo.value = '';
            if (btnLimpiarTexto) btnLimpiarTexto.style.display = 'none';
            if (filtroEstado) filtroEstado.value = 'todos';
            if (filtroDisciplina) filtroDisciplina.value = 'todas';
            if (filtroInstitucion) filtroInstitucion.value = 'todas';
            if (switchActivos) switchActivos.checked = false;
            cargoCheckboxes.forEach(cb => { cb.checked = false; });
            syncCargoButtonStyles();
            setCategoriaVisual('todos');
            setPartidoVisual('todos');
            window.history.replaceState({ categoria: 'todos' }, '', '/estudios');
            cargarLote(true);
        }

        if (selectorCategorias) {
            selectorCategorias.addEventListener('click', function (e) {
                const btn = e.target.closest('button[data-categoria]');
                if (!btn) return;
                categoriaActual = btn.getAttribute('data-categoria');
                setCategoriaVisual(categoriaActual);
                const nuevaUrl = (categoriaActual === 'todos') ? '/estudios' : '/estudios/' + encodeURIComponent(categoriaActual);
                window.history.replaceState({ categoria: categoriaActual }, '', nuevaUrl);
                cargarLote(true);
            });
        }

        if (selectorPartidos) {
            selectorPartidos.addEventListener('click', function (e) {
                const btn = e.target.closest('button[data-partido]');
                if (!btn) return;
                partidoActual = btn.getAttribute('data-partido');
                setPartidoVisual(partidoActual);
                cargarLote(true);
            });
        }

        if (contenedorChips) {
            contenedorChips.addEventListener('click', function (e) {
                const btn = e.target.closest('button[data-clear-filter]');
                if (!btn) return;
                quitarFiltro(btn.getAttribute('data-clear-filter'));
            });
        }

        cargoCheckboxes.forEach(cb => {
            cb.addEventListener('change', function () {
                syncCargoButtonStyles();
                cargarLote(true);
            });
        });

        if (btnDesmarcarCargos) {
            btnDesmarcarCargos.addEventListener('click', function () {
                cargoCheckboxes.forEach(cb => { cb.checked = false; });
                syncCargoButtonStyles();
                cargarLote(true);
            });
        }

        const debouncedBuscar = debounceFn(() => cargarLote(true), 250);
        if (buscadorEnVivo) {
            buscadorEnVivo.addEventListener('input', function () {
                if (btnLimpiarTexto) btnLimpiarTexto.style.display = this.value ? 'block' : 'none';
                debouncedBuscar();
            });
        }

        if (btnLimpiarTexto) {
            btnLimpiarTexto.addEventListener('click', function () {
                if (buscadorEnVivo) {
                    buscadorEnVivo.value = '';
                    buscadorEnVivo.focus();
                }
                btnLimpiarTexto.style.display = 'none';
                cargarLote(true);
            });
        }

        if (filtroEstado) filtroEstado.addEventListener('change', () => cargarLote(true));
        if (filtroDisciplina) filtroDisciplina.addEventListener('change', () => cargarLote(true));
        if (filtroInstitucion) filtroInstitucion.addEventListener('change', () => cargarLote(true));
        if (switchActivos) switchActivos.addEventListener('change', () => cargarLote(true));

        if (btnLimpiarTodo) btnLimpiarTodo.addEventListener('click', resetearTodosLosFiltros);
        if (btnRestablecerVacios) btnRestablecerVacios.addEventListener('click', resetearTodosLosFiltros);
        if (btnCargarMas) btnCargarMas.addEventListener('click', () => cargarLote(false));
        if (btnReintentar) btnReintentar.addEventListener('click', () => cargarLote(lastResetRequest));

        window.addEventListener('scroll', () => { userHasScrolled = true; }, { passive: true, once: true });

        if ('IntersectionObserver' in window && sentinel) {
            const observer = new IntersectionObserver((entries) => {
                if (entries[0].isIntersecting && userHasScrolled && hasMore && !isLoading) {
                    cargarLote(false);
                }
            }, { root: null, rootMargin: '250px', threshold: 0.1 });
            observer.observe(sentinel);
        }

        syncCargoButtonStyles();
        renderChipsActivos();
    });
})();
