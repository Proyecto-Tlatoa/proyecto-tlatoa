/**
 * Proyecto Tlatoa — Controlador del Modal de Reporte Ciudadano de Anomalías.
 */
(function () {
    'use strict';

    const modalEl = document.getElementById('modalReporteAnomalia');
    const formEl = document.getElementById('formReporteAnomalia');
    const alertaEl = document.getElementById('reporteAlerta');
    const exitoEl = document.getElementById('reporteExito');
    const btnSubmit = document.getElementById('rep_btn_submit');
    const btnText = document.getElementById('rep_btn_text');
    const btnSpinner = document.getElementById('rep_btn_spinner');

    if (!modalEl || !formEl) return;

    function prepareAndShowModal(config) {
        const tipo = config.tipo || 'politico';
        const id = config.id || '';
        const nombre = config.nombre || 'Expediente';
        const url = config.url || window.location.href;
        const subtituloPrefix = config.subtituloPrefix || 'Expediente: ';

        document.getElementById('rep_origen_tipo').value = tipo;
        document.getElementById('rep_origen_id').value = id;
        document.getElementById('rep_origen_nombre').value = nombre;
        document.getElementById('rep_origen_url').value = url;

        document.getElementById('rep_badge_nombre').textContent = nombre;
        document.getElementById('rep_badge_tipo').textContent = tipo.toUpperCase();
        document.getElementById('modalReporteSubtitulo').textContent = subtituloPrefix + nombre;

        formEl.reset();
        formEl.classList.remove('d-none');
        if (exitoEl) exitoEl.classList.add('d-none');
        alertaEl.className = 'alert d-none mb-3';
        alertaEl.textContent = '';

        const boxFiltros = document.getElementById('rep_box_filtros');
        const inputFiltros = document.getElementById('rep_filtros_activos');
        const txtTecnico = document.getElementById('rep_contexto_tecnico');
        const txtHumano = document.getElementById('rep_filtros_resumen_humano');

        if (config.filtrosJson && boxFiltros) {
            const jsonStr =
                typeof config.filtrosJson === 'string'
                    ? config.filtrosJson
                    : JSON.stringify(config.filtrosJson, null, 2);
            boxFiltros.classList.remove('d-none');
            inputFiltros.value = jsonStr;
            txtTecnico.value = jsonStr;
            txtHumano.textContent = config.filtrosHumano || 'Filtros aplicados en la búsqueda ciudadana.';
        } else if (boxFiltros) {
            boxFiltros.classList.add('d-none');
            inputFiltros.value = '';
            txtTecnico.value = '';
            txtHumano.textContent = '';
        }

        if (config.categoriaDefault) {
            document.getElementById('rep_categoria').value = config.categoriaDefault;
        }
        if (config.prellenarDetalle) {
            document.getElementById('rep_detalle').value = config.prellenarDetalle;
        }

        bootstrap.Modal.getOrCreateInstance(modalEl).show();
    }

    document.addEventListener('click', function (e) {
        const btn = e.target.closest('.btn-reportar-anomalia');
        if (!btn) return;
        e.preventDefault();
        prepareAndShowModal({
            tipo: btn.getAttribute('data-origen-tipo') || 'politico',
            id: btn.getAttribute('data-origen-id') || '',
            nombre: btn.getAttribute('data-origen-nombre') || 'Expediente',
            url: btn.getAttribute('data-origen-url') || window.location.href,
            filtrosJson: btn.getAttribute('data-filtros-json'),
            filtrosHumano: btn.getAttribute('data-filtros-humano'),
            categoriaDefault: btn.getAttribute('data-categoria-default'),
        });
    });

    window.abrirModalReporte = function (config) {
        prepareAndShowModal(Object.assign({ tipo: 'filtro_directorio', subtituloPrefix: 'Auditoría: ' }, config || {}));
    };

    formEl.addEventListener('submit', async function (e) {
        e.preventDefault();
        alertaEl.className = 'alert d-none mb-3';
        alertaEl.textContent = '';

        const categoria = document.getElementById('rep_categoria').value;
        const detalle = document.getElementById('rep_detalle').value.trim();

        if (!categoria) {
            alertaEl.className = 'alert alert-danger mb-3';
            alertaEl.textContent = 'Por favor selecciona la categoría de la anomalía.';
            return;
        }
        if (detalle.length < 5) {
            alertaEl.className = 'alert alert-danger mb-3';
            alertaEl.textContent = 'La descripción debe tener al menos 5 caracteres.';
            return;
        }

        btnSubmit.disabled = true;
        btnText.textContent = 'Enviando...';
        btnSpinner.classList.remove('d-none');

        try {
            const resp = await fetch('/api/reportar-anomalia', {
                method: 'POST',
                body: new FormData(formEl),
                headers: { Accept: 'application/json' },
            });
            const data = await resp.json().catch(() => ({}));
            if (!resp.ok || !data.ok) {
                alertaEl.className = 'alert alert-danger mb-3';
                alertaEl.textContent = data.error || data.detail || 'Error al registrar el reporte.';
                return;
            }
            formEl.classList.add('d-none');
            document.getElementById('rep_folio_exito').textContent = data.ticket_id || 'REP-OK';
            if (exitoEl) {
                exitoEl.classList.remove('d-none');
                exitoEl.focus();
            }
        } catch (_err) {
            alertaEl.className = 'alert alert-danger mb-3';
            alertaEl.textContent = 'Error de conexión con el servidor. Inténtalo de nuevo.';
        } finally {
            btnSubmit.disabled = false;
            btnText.textContent = 'Enviar reporte';
            btnSpinner.classList.add('d-none');
        }
    });
})();
