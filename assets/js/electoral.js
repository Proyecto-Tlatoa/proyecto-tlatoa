/**
 * Proyecto Tlatoa — Controlador de subida y sanitización de actas electorales.
 */
(function () {
    'use strict';

    const form = document.getElementById('formActa');
    const fileInput = document.getElementById('fileInput');
    const previewContainer = document.getElementById('previewContainer');
    const imgPreview = document.getElementById('imgPreview');
    const btnSubmit = document.getElementById('btnSubmit');
    const resultadoBox = document.getElementById('resultadoBox');
    const errorBox = document.getElementById('errorActaBox');
    const resHash = document.getElementById('resHash');
    const resMensaje = document.getElementById('resMensaje');

    if (!form || !fileInput) return;

    let currentObjectUrl = null;

    function showError(msg) {
        if (!errorBox) return;
        errorBox.textContent = msg;
        errorBox.classList.remove('d-none');
        errorBox.focus();
    }

    function hideError() {
        if (!errorBox) return;
        errorBox.textContent = '';
        errorBox.classList.add('d-none');
    }

    fileInput.addEventListener('change', function () {
        hideError();
        if (currentObjectUrl) {
            URL.revokeObjectURL(currentObjectUrl);
            currentObjectUrl = null;
        }
        const file = this.files && this.files[0];
        if (file) {
            currentObjectUrl = URL.createObjectURL(file);
            imgPreview.src = currentObjectUrl;
            previewContainer.classList.remove('d-none');
        } else {
            previewContainer.classList.add('d-none');
        }
    });

    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        hideError();
        if (resultadoBox) resultadoBox.classList.add('d-none');

        btnSubmit.disabled = true;
        btnSubmit.innerHTML =
            '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Procesando y eliminando metadatos EXIF...';

        try {
            const res = await fetch('/api/electoral/actas', {
                method: 'POST',
                body: new FormData(form),
            });
            const data = await res.json().catch(() => ({}));
            if (res.ok) {
                if (resultadoBox) resultadoBox.classList.remove('d-none');
                if (resHash) resHash.textContent = data.hash_sha256 || '';
                if (resMensaje) resMensaje.textContent = data.mensaje || 'Acta asegurada.';
                form.reset();
                if (currentObjectUrl) {
                    URL.revokeObjectURL(currentObjectUrl);
                    currentObjectUrl = null;
                }
                if (previewContainer) previewContainer.classList.add('d-none');
            } else {
                showError(data.detail || 'No se pudo validar ni sanitizar el archivo enviado.');
            }
        } catch (_err) {
            showError('Error de conexión con el nodo receptor. Verifica tu red.');
        } finally {
            btnSubmit.disabled = false;
            btnSubmit.innerHTML =
                '<i class="bi bi-cloud-arrow-up-fill me-1" aria-hidden="true"></i>Subir y Asegurar Criptográficamente';
        }
    });
})();
