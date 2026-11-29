/**
 * Proyecto Tlatoa — Módulo de Exportación Segura y Compartición Cívica (GitHub Pages)
 */
(function (global) {
    'use strict';

    function neutralizeCsvCell(value) {
        let s = String(value === null || value === undefined ? '' : value).replace(/\r?\n/g, ' ');
        if (/^[=+\-@\t\r]/.test(s)) {
            s = "'" + s;
        }
        return '"' + s.replace(/"/g, '""') + '"';
    }

    function sanitizeFilenamePart(str) {
        return String(str || 'todos')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .replace(/[^a-zA-Z0-9_-]/g, '_')
            .slice(0, 48);
    }

    function triggerBlobDownload(content, filename, mimeType) {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    function emitNotify(message) {
        try {
            global.dispatchEvent(new CustomEvent('tlatoa:notify', { detail: { message } }));
        } catch (_) {}
    }

    function exportCurrentCSV(items, cat, state) {
        if (!items || !items.length) {
            emitNotify('No hay resultados para exportar en CSV.');
            return;
        }
        const headers = ['Nombre', 'Cargo', 'Entidad', 'Partido', 'Estatus', 'Fuente_URL', 'Slug'];
        const rows = items.map((p) => [
            neutralizeCsvCell(p.n || ''),
            neutralizeCsvCell(p.r || ''),
            neutralizeCsvCell(p._state || p.e || ''),
            neutralizeCsvCell(p.p || ''),
            neutralizeCsvCell(p.a ? 'Activo' : 'Histórico'),
            neutralizeCsvCell(p.u || ''),
            neutralizeCsvCell(p.s || ''),
        ]);
        const csvContent = '\uFEFF' + [headers.map(neutralizeCsvCell).join(','), ...rows.map((r) => r.join(','))].join('\r\n');
        const fname = `tlatoa_${sanitizeFilenamePart(cat)}_${sanitizeFilenamePart(state)}.csv`;
        triggerBlobDownload(csvContent, fname, 'text/csv;charset=utf-8;');
        emitNotify(`Exportados ${items.length.toLocaleString()} registros a CSV.`);
    }

    function exportCurrentJSON(items, cat, state) {
        if (!items || !items.length) {
            emitNotify('No hay resultados para exportar en JSON.');
            return;
        }
        const cleanItems = items.map(({ _norm, _state, ...rest }) => rest);
        const jsonContent = JSON.stringify(cleanItems, null, 2);
        const fname = `tlatoa_${sanitizeFilenamePart(cat)}_${sanitizeFilenamePart(state)}.json`;
        triggerBlobDownload(jsonContent, fname, 'application/json;charset=utf-8;');
        emitNotify(`Exportados ${items.length.toLocaleString()} registros a JSON.`);
    }

    async function sharePolitico(slug, name, cargo, feedbackBtn) {
        const fullUrl = `${window.location.origin}${window.location.pathname}#/politico/${encodeURIComponent(slug || '')}`;
        if (navigator.share) {
            try {
                await navigator.share({
                    title: `${name} — Proyecto Tlatoa`,
                    text: `Consulta la ficha oficial de ${name} (${cargo}) en Proyecto Tlatoa:`,
                    url: fullUrl,
                });
                return;
            } catch (_) {}
        }
        let copied = false;
        if (navigator.clipboard && navigator.clipboard.writeText) {
            try {
                await navigator.clipboard.writeText(fullUrl);
                copied = true;
            } catch (_) {}
        }
        emitNotify(copied ? 'Enlace de ficha copiado al portapapeles.' : 'Enlace actualizado en la barra de direcciones.');
        if (feedbackBtn) {
            const orig = feedbackBtn.innerHTML;
            feedbackBtn.innerHTML = copied
                ? '<i class="bi bi-check-lg text-success" aria-hidden="true"></i> <span class="small">Copiado</span>'
                : '<i class="bi bi-link-45deg" aria-hidden="true"></i> <span class="small">Enlace listo</span>';
            setTimeout(() => { feedbackBtn.innerHTML = orig; }, 2000);
        }
    }

    global.TlatoaPagesExport = {
        neutralizeCsvCell,
        exportCurrentCSV,
        exportCurrentJSON,
        sharePolitico,
    };
})(window);
