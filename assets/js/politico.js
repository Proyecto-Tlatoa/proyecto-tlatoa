/* Ficha de Político (/politicos/{slug}) — Compartir e impresión PDF */
(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', function () {
        const UI = window.TlatoaUI || {};

        function actualizarFechaImpresion() {
            const targets = document.querySelectorAll('.print-date-target, #printFechaConsulta');
            const ahora = new Date();
            const str = ahora.toLocaleDateString('es-MX', { day: '2-digit', month: 'short', year: 'numeric' });
            targets.forEach(el => { el.textContent = str; });
        }
        actualizarFechaImpresion();

        const btnPrint = document.getElementById('btnPrintPdf');
        if (btnPrint) {
            btnPrint.addEventListener('click', function () {
                actualizarFechaImpresion();
                window.print();
            });
        }

        const btnShare = document.getElementById('btnShare');
        if (btnShare) {
            btnShare.addEventListener('click', async function () {
                const title = this.dataset.title || document.title;
                const url = window.location.href;
                if (navigator.share) {
                    try {
                        await navigator.share({ title, url });
                        return;
                    } catch (_) {}
                }
                const origHtml = this.innerHTML;
                let ok = false;
                if (UI.safeCopyText) {
                    ok = await UI.safeCopyText(url);
                } else if (navigator.clipboard && navigator.clipboard.writeText) {
                    try {
                        await navigator.clipboard.writeText(url);
                        ok = true;
                    } catch (_) {}
                }
                this.innerHTML = ok
                    ? '<i class="bi bi-check-lg text-success" aria-hidden="true"></i><span>¡Enlace copiado!</span>'
                    : '<i class="bi bi-link-45deg" aria-hidden="true"></i><span>Copia el URL de la barra</span>';
                setTimeout(() => { this.innerHTML = origHtml; }, 2200);
            });
        }
    });
})();
