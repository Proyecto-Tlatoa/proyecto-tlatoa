/**
 * Proyecto Tlatoa — Copiado accesible de bloques de comandos para desarrolladores.
 */
(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', () => {
        const UI = window.TlatoaUI;
        document.querySelectorAll('.btn-copy-block').forEach((btn) => {
            btn.addEventListener('click', async () => {
                const targetId = btn.getAttribute('data-target');
                const el = targetId ? document.getElementById(targetId) : null;
                if (!el) return;
                const ok = UI ? await UI.safeCopyText(el.innerText) : false;
                const original = btn.innerHTML;
                btn.innerHTML = ok
                    ? '<i class="bi bi-check2 me-1" aria-hidden="true"></i>¡Copiado!'
                    : '<i class="bi bi-exclamation-circle me-1" aria-hidden="true"></i>Copia manual';
                setTimeout(() => { btn.innerHTML = original; }, 1800);
            });
        });
    });
})();
