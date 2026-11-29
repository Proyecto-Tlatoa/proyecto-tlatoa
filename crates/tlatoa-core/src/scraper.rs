use mlua::{Lua, LuaOptions, Result as LuaResult, StdLib};
use std::fs;
use std::path::{Component, Path, PathBuf};
use std::time::{Duration, Instant};

/// Motor de ejecución de Scrapers en Lua en entorno aislado (Sandbox).
/// Restringe StdLib a TABLE | STRING | MATH, HTTP a 15s timeout y escritura a storage/staging/.
pub struct LuaScraperEngine {
    lua: Lua,
}

fn validate_relative_under(raw_path: &str, allowed_root: &str) -> Option<PathBuf> {
    let p = Path::new(raw_path);
    if p.is_absolute() {
        return None;
    }
    let mut normalized = PathBuf::new();
    for comp in p.components() {
        match comp {
            Component::Normal(seg) => normalized.push(seg),
            Component::CurDir => {}
            Component::ParentDir | Component::RootDir | Component::Prefix(_) => return None,
        }
    }
    if !normalized.starts_with(allowed_root) {
        return None;
    }
    Some(normalized)
}

impl LuaScraperEngine {
    pub fn new() -> LuaResult<Self> {
        let libs = StdLib::TABLE | StdLib::STRING | StdLib::MATH;
        let lua = Lua::new_with(libs, LuaOptions::default())?;
        Self::register_tlatoa_module(&lua)?;
        Ok(Self { lua })
    }

    fn register_tlatoa_module(lua: &Lua) -> LuaResult<()> {
        let globals = lua.globals();
        let tlatoa_mod = lua.create_table()?;

        let log_fn = lua.create_function(|_, msg: String| {
            println!("[TLATOA-LUA] {}", msg);
            Ok(())
        })?;
        tlatoa_mod.set("log", log_fn)?;

        let http_get_fn = lua.create_function(|_, url: String| {
            if !(url.starts_with("https://") || url.starts_with("http://")) {
                return Ok((String::new(), 0i32));
            }
            let config = ureq::Agent::config_builder()
                .timeout_global(Some(Duration::from_secs(15)))
                .build();
            let agent: ureq::Agent = config.into();
            match agent.get(&url).call() {
                Ok(mut res) => {
                    let status = res.status().as_u16() as i32;
                    let body = res.body_mut().read_to_string().unwrap_or_default();
                    Ok((body, status))
                }
                Err(err) => {
                    eprintln!("[TLATOA-LUA] Error en GET {}: {}", url, err);
                    Ok((String::new(), 0i32))
                }
            }
        })?;
        tlatoa_mod.set("http_get", http_get_fn)?;

        let read_file_fn = lua.create_function(|_, path: String| {
            let Some(safe_path) = validate_relative_under(&path, "storage") else {
                eprintln!("[TLATOA-LUA] Lectura bloqueada fuera de storage/: {}", path);
                return Ok(String::new());
            };
            Ok(fs::read_to_string(&safe_path).unwrap_or_default())
        })?;
        tlatoa_mod.set("read_file", read_file_fn)?;

        let write_file_fn = lua.create_function(|_, (path, content): (String, String)| {
            let Some(safe_path) = validate_relative_under(&path, "storage/staging") else {
                eprintln!(
                    "[TLATOA-LUA] Escritura bloqueada fuera de storage/staging/: {}",
                    path
                );
                return Ok(false);
            };
            if let Some(parent) = safe_path.parent() {
                let _ = fs::create_dir_all(parent);
            }
            match fs::write(&safe_path, content) {
                Ok(_) => Ok(true),
                Err(err) => {
                    eprintln!("[TLATOA-LUA] Error guardando {}: {}", safe_path.display(), err);
                    Ok(false)
                }
            }
        })?;
        tlatoa_mod.set("write_file", write_file_fn)?;

        let slugify_fn = lua.create_function(|_, text: String| {
            let mut slug = String::new();
            let mut last_dash = true;
            for c in text.to_lowercase().chars() {
                let mapped = match c {
                    'á' | 'à' | 'ä' => 'a',
                    'é' | 'è' | 'ë' => 'e',
                    'í' | 'ì' | 'ï' => 'i',
                    'ó' | 'ò' | 'ö' => 'o',
                    'ú' | 'ù' | 'ü' => 'u',
                    'ñ' => 'n',
                    other => other,
                };
                if mapped.is_alphanumeric() {
                    slug.push(mapped);
                    last_dash = false;
                } else if !last_dash {
                    slug.push('-');
                    last_dash = true;
                }
            }
            if slug.ends_with('-') {
                slug.pop();
            }
            Ok(slug)
        })?;
        tlatoa_mod.set("slugify", slugify_fn)?;

        globals.set("tlatoa", tlatoa_mod)?;
        Ok(())
    }

    pub fn run_script_file(&self, script_path: &Path) -> LuaResult<()> {
        let code = fs::read_to_string(script_path).map_err(|e| {
            mlua::Error::RuntimeError(format!("No fue posible leer {}: {}", script_path.display(), e))
        })?;

        println!("Ejecutando scraper Lua (sandbox): {}", script_path.display());
        let t_start = Instant::now();
        self.lua
            .load(&code)
            .set_name(script_path.to_string_lossy())
            .exec()?;
        println!("Scraper completado en: {:.2?}", t_start.elapsed());
        Ok(())
    }
}
