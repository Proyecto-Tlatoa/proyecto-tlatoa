/**
 * Proyecto Tlatoa — Buscador y filtro por cámara de Comisiones Legislativas.
 */
(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', () => {
        const input = document.getElementById('busquedaComision');
        const btnLimpiar = document.getElementById('btnLimpiarBusqueda');
        const btnRestablecer = document.getElementById('btnRestablecerFiltros');
        const tarjetas = document.querySelectorAll('.tarjeta-comision-wrapper');
        const contador = document.getElementById('contadorResultados');
        const vacio = document.getElementById('estadoVacio');
        const botonesCamara = document.querySelectorAll('#filtroCamara button');

        if (!input || !tarjetas.length) return;
        let camaraActiva = 'todos';

        function filtrar() {
            const query = (input.value || '').trim().toLowerCase();
            let visibles = 0;

            if (btnLimpiar) btnLimpiar.classList.toggle('d-none', query.length === 0);

            tarjetas.forEach((card) => {
                const nombre = card.getAttribute('data-nombre') || '';
                const camara = card.getAttribute('data-camara') || '';
                const show = (query === '' || nombre.includes(query)) && (camaraActiva === 'todos' || camara.includes(camaraActiva));
                card.classList.toggle('d-none', !show);
                if (show) visibles++;
            });

            if (contador) contador.innerHTML = `Mostrando <strong>${visibles}</strong> de <strong>${tarjetas.length}</strong> comisiones`;
            if (vacio) vacio.classList.toggle('d-none', visibles !== 0);
        }

        input.addEventListener('input', filtrar);
        if (btnLimpiar) {
            btnLimpiar.addEventListener('click', () => {
                input.value = '';
                filtrar();
                input.focus();
            });
        }
        if (btnRestablecer) {
            btnRestablecer.addEventListener('click', () => {
                input.value = '';
                camaraActiva = 'todos';
                botonesCamara.forEach((b) => {
                    const isAll = b.getAttribute('data-filtro') === 'todos';
                    b.classList.toggle('btn-primary', isAll);
                    b.classList.toggle('active', isAll);
                    b.classList.toggle('btn-light', !isAll);
                    b.classList.toggle('text-secondary', !isAll);
                    b.setAttribute('aria-pressed', isAll ? 'true' : 'false');
                });
                filtrar();
            });
        }
        botonesCamara.forEach((btn) => {
            btn.addEventListener('click', () => {
                botonesCamara.forEach((b) => {
                    const sel = b === btn;
                    b.classList.toggle('btn-primary', sel);
                    b.classList.toggle('active', sel);
                    b.classList.toggle('btn-light', !sel);
                    b.classList.toggle('text-secondary', !sel);
                    b.setAttribute('aria-pressed', sel ? 'true' : 'false');
                });
                camaraActiva = btn.getAttribute('data-filtro') || 'todos';
                filtrar();
            });
        });
    });
})();
