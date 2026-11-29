use serde_json::Value;
use slint::{Color, ModelRc, SharedString, VecModel};
use std::path::PathBuf;
use std::rc::Rc;
use std::sync::Arc;
use tlatoa_core::{PoliticoSummary, TlatoaEngine};

slint::include_modules!();

fn find_database_path() -> PathBuf {
    let args: Vec<String> = std::env::args().collect();
    for i in 0..args.len() {
        if args[i] == "--db" && i + 1 < args.len() {
            let p = PathBuf::from(&args[i + 1]);
            if p.exists() {
                return p;
            }
        }
    }

    if let Ok(env_db) = std::env::var("TLATOA_DB_PATH") {
        let p = PathBuf::from(env_db);
        if p.exists() {
            return p;
        }
    }

    if let Ok(exe_path) = std::env::current_exe() {
        if let Some(exe_dir) = exe_path.parent() {
            let exe_candidates = [
                exe_dir.join("tlatoa.db"),
                exe_dir.join("storage").join("tlatoa.db"),
                exe_dir.join("..").join("tlatoa.db"),
                exe_dir.join("..").join("storage").join("tlatoa.db"),
                exe_dir.join("../..").join("storage").join("tlatoa.db"),
                exe_dir.join("../../..").join("storage").join("tlatoa.db"),
            ];
            for candidate in &exe_candidates {
                if candidate.exists() {
                    return candidate.clone();
                }
            }
        }
    }

    let cwd_candidates = [
        PathBuf::from("storage/tlatoa.db"),
        PathBuf::from("tlatoa.db"),
        PathBuf::from("../storage/tlatoa.db"),
        PathBuf::from("../../storage/tlatoa.db"),
    ];
    for c in &cwd_candidates {
        if c.exists() {
            return c.clone();
        }
    }

    if let Ok(home) = std::env::var("HOME") {
        let user_db = PathBuf::from(home).join(".local/share/tlatoa/tlatoa.db");
        if user_db.exists() {
            return user_db;
        }
    }
    if let Ok(appdata) = std::env::var("APPDATA") {
        let win_db = PathBuf::from(appdata).join("tlatoa").join("tlatoa.db");
        if win_db.exists() {
            return win_db;
        }
    }

    PathBuf::from("storage/tlatoa.db")
}

fn parse_hex_color(raw: &str) -> Color {
    let trimmed = raw.trim().trim_start_matches('#');
    if trimmed.len() == 6 {
        if let (Ok(r), Ok(g), Ok(b)) = (
            u8::from_str_radix(&trimmed[0..2], 16),
            u8::from_str_radix(&trimmed[2..4], 16),
            u8::from_str_radix(&trimmed[4..6], 16),
        ) {
            return Color::from_rgb_u8(r, g, b);
        }
    }
    Color::from_rgb_u8(0x59, 0x61, 0x6B)
}

fn clean_text(raw: &str) -> String {
    let t = raw.trim();
    if t.is_empty() || t.eq_ignore_ascii_case("null") {
        "Sin datos".to_string()
    } else {
        t.to_string()
    }
}

fn json_str(obj: &Value, key: &str) -> Option<String> {
    obj.get(key)
        .and_then(|v| v.as_str())
        .map(str::trim)
        .filter(|s| !s.is_empty() && !s.eq_ignore_ascii_case("null"))
        .map(ToOwned::to_owned)
}

fn to_slint_item(p: &PoliticoSummary) -> PoliticoItem {
    PoliticoItem {
        slug: SharedString::from(p.slug.as_str()),
        nombre: SharedString::from(clean_text(&p.nombre_completo)),
        partido: SharedString::from(clean_text(&p.partido)),
        partido_color: parse_hex_color(&p.partido_color),
        cargo: SharedString::from(clean_text(&p.cargo)),
        camara: SharedString::from(clean_text(&p.camara)),
        entidad: SharedString::from(clean_text(&p.entidad)),
    }
}

fn build_detail_data(summary: &PoliticoSummary, raw_json: Option<&str>) -> PoliticoDetailData {
    let parsed = raw_json.and_then(|s| serde_json::from_str::<Value>(s).ok());
    let principio = parsed
        .as_ref()
        .and_then(|v| json_str(v, "principio_eleccion"))
        .unwrap_or_else(|| "Sin datos".to_string());
    let periodo = parsed
        .as_ref()
        .and_then(|v| {
            json_str(v, "periodo")
                .or_else(|| json_str(v, "fecha_toma_protesta"))
                .or_else(|| json_str(v, "fecha_inicio"))
        })
        .unwrap_or_else(|| "Sin datos".to_string());
    let suplente = parsed
        .as_ref()
        .and_then(|v| json_str(v, "suplente_nombre"))
        .unwrap_or_else(|| "Sin datos".to_string());
    let escolaridad = parsed
        .as_ref()
        .and_then(|v| {
            json_str(v, "ultimo_grado_estudios")
                .or_else(|| json_str(v, "preparacion_academica"))
        })
        .unwrap_or_else(|| "Sin datos".to_string());
    let fuente_url = parsed
        .as_ref()
        .and_then(|v| {
            v.get("metadata")
                .and_then(|m| json_str(m, "fuente_url"))
                .or_else(|| json_str(v, "fuente_url"))
        })
        .unwrap_or_default();
    let has_valid_url = fuente_url.starts_with("https://") || fuente_url.starts_with("http://");

    PoliticoDetailData {
        has_selection: true,
        slug: SharedString::from(summary.slug.as_str()),
        nombre: SharedString::from(clean_text(&summary.nombre_completo)),
        partido: SharedString::from(clean_text(&summary.partido)),
        partido_color: parse_hex_color(&summary.partido_color),
        cargo: SharedString::from(clean_text(&summary.cargo)),
        camara: SharedString::from(clean_text(&summary.camara)),
        entidad: SharedString::from(clean_text(&summary.entidad)),
        principio: SharedString::from(principio),
        periodo: SharedString::from(periodo),
        suplente: SharedString::from(suplente),
        escolaridad: SharedString::from(escolaridad),
        fuente_url: SharedString::from(fuente_url),
        has_valid_url,
    }
}

fn load_items(engine: &TlatoaEngine, query: &str) -> Vec<PoliticoSummary> {
    let trimmed = query.trim();
    if trimmed.is_empty() {
        engine.list_initial(60).unwrap_or_default()
    } else {
        engine.search(trimmed, 60).unwrap_or_default()
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.iter().any(|a| a == "--software") {
        std::env::set_var("SLINT_BACKEND", "winit-software");
    }

    let db_path = find_database_path();
    let engine = match TlatoaEngine::open_or_fallback(db_path.to_str().unwrap_or("storage/tlatoa.db"))
    {
        Ok(e) => Arc::new(e),
        Err(err) => {
            eprintln!("Error crítico al inicializar SQLite: {}", err);
            std::process::exit(1);
        }
    };

    if args.iter().any(|a| a == "--headless-check") {
        println!(
            "tlatoa-desktop OK | db={} | fallback={} | records={}",
            db_path.display(),
            engine.is_fallback(),
            engine.total_records()
        );
        return;
    }

    let app = AppWindow::new().expect("No se pudo inicializar la ventana Slint");
    let total = engine.total_records();
    app.set_is_fallback(engine.is_fallback());
    app.set_status_text(SharedString::from(format!(
        "{} registros indexados",
        total
    )));

    let current_items = Rc::new(std::cell::RefCell::new(load_items(&engine, "")));
    let initial_ui_items: Vec<PoliticoItem> =
        current_items.borrow().iter().map(to_slint_item).collect();
    app.set_results(ModelRc::new(VecModel::from(initial_ui_items)));

    {
        let app_weak = app.as_weak();
        let engine_ref = Arc::clone(&engine);
        let items_ref = Rc::clone(&current_items);
        app.on_search_changed(move |query| {
            let Some(ui) = app_weak.upgrade() else {
                return;
            };
            let found = load_items(&engine_ref, query.as_str());
            let ui_items: Vec<PoliticoItem> = found.iter().map(to_slint_item).collect();
            *items_ref.borrow_mut() = found;
            ui.set_results(ModelRc::new(VecModel::from(ui_items)));
        });
    }

    {
        let app_weak = app.as_weak();
        let engine_ref = Arc::clone(&engine);
        let items_ref = Rc::clone(&current_items);
        app.on_select_politico(move |slug| {
            let Some(ui) = app_weak.upgrade() else {
                return;
            };
            let target = slug.as_str();
            let list = items_ref.borrow();
            if let Some(summary) = list.iter().find(|p| p.slug == target) {
                let raw = engine_ref.get_by_slug(target).ok().flatten();
                ui.set_selected_slug(SharedString::from(target));
                ui.set_detail(build_detail_data(summary, raw.as_deref()));
            }
        });
    }

    app.on_open_source_url(move |url| {
        let u = url.as_str().trim();
        if u.starts_with("https://") || u.starts_with("http://") {
            let _ = webbrowser::open(u);
        }
    });

    if let Err(err) = app.run() {
        eprintln!("Error al ejecutar interfaz Slint: {}", err);
        std::process::exit(1);
    }
}
