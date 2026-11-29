use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use std::sync::Mutex;

#[cfg(feature = "scraper")]
pub mod scraper;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PoliticoSummary {
    pub slug: String,
    pub nombre_completo: String,
    pub partido: String,
    pub partido_color: String,
    pub cargo: String,
    pub camara: String,
    pub entidad: String,
    pub foto_url: String,
}

pub struct TlatoaEngine {
    conn: Connection,
    fallback_mode: bool,
}

/// Sanitiza cualquier entrada del usuario para evitar errores de sintaxis en SQLite FTS5
/// (como guiones, paréntesis, dos puntos, comillas o palabras reservadas AND/OR/NOT/NEAR).
pub fn build_fts5_query(raw: &str) -> Option<String> {
    let mut tokens = Vec::new();
    for word in raw.split_whitespace() {
        let cleaned: String = word
            .chars()
            .filter(|c| c.is_alphanumeric())
            .collect();
        if cleaned.is_empty() {
            continue;
        }
        let upper = cleaned.to_uppercase();
        if matches!(upper.as_str(), "AND" | "OR" | "NOT" | "NEAR") {
            continue;
        }
        tokens.push(format!("\"{}\"*", cleaned));
    }
    if tokens.is_empty() {
        None
    } else {
        Some(tokens.join(" "))
    }
}

impl TlatoaEngine {
    pub fn open(db_path: &str) -> Result<Self, rusqlite::Error> {
        let conn = Connection::open(db_path)?;
        let _ = conn.execute_batch(
            "PRAGMA query_only = 1;
             PRAGMA mmap_size = 268435456;
             PRAGMA cache_size = -8000;",
        );
        // Verificar que la tabla principal exista
        let count: i64 = conn.query_row("SELECT count(*) FROM politicos", [], |r| r.get(0))?;
        if count == 0 {
            return Err(rusqlite::Error::QueryReturnedNoRows);
        }
        Ok(Self {
            conn,
            fallback_mode: false,
        })
    }

    /// Fallback resiliente en memoria cuando `tlatoa.db` no existe o está dañado,
    /// evitando que la aplicación de escritorio o móvil colapse al iniciar.
    pub fn open_in_memory_fallback() -> Result<Self, rusqlite::Error> {
        let conn = Connection::open_in_memory()?;
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS politicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                nombre_completo TEXT NOT NULL,
                partido TEXT NOT NULL,
                partido_color TEXT NOT NULL,
                cargo TEXT NOT NULL,
                camara TEXT NOT NULL,
                entidad TEXT NOT NULL,
                es_activo INTEGER NOT NULL DEFAULT 1,
                foto_url TEXT,
                datos_json TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS politicos_fts USING fts5(
                slug UNINDEXED,
                nombre,
                partido,
                cargo,
                entidad,
                tokenize = 'unicode61 remove_diacritics 2'
            );",
        )?;
        Ok(Self {
            conn,
            fallback_mode: true,
        })
    }

    pub fn open_or_fallback(db_path: &str) -> Result<Self, rusqlite::Error> {
        match Self::open(db_path) {
            Ok(engine) => Ok(engine),
            Err(_) => Self::open_in_memory_fallback(),
        }
    }

    pub fn is_fallback(&self) -> bool {
        self.fallback_mode
    }

    pub fn total_records(&self) -> usize {
        self.conn
            .query_row("SELECT count(*) FROM politicos", [], |r| r.get::<_, i64>(0))
            .unwrap_or(0) as usize
    }

    pub fn list_initial(&self, limit: usize) -> Result<Vec<PoliticoSummary>, rusqlite::Error> {
        let safe_limit = limit.clamp(1, 200);
        let mut stmt = self.conn.prepare(
            "SELECT slug, nombre_completo, partido, partido_color, cargo, camara, entidad, foto_url
             FROM politicos
             ORDER BY es_activo DESC, nombre_completo ASC
             LIMIT ?1",
        )?;
        let rows = stmt.query_map(params![safe_limit as i64], Self::map_summary_row)?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn search(&self, query: &str, limit: usize) -> Result<Vec<PoliticoSummary>, rusqlite::Error> {
        let clean_q = query.trim();
        if clean_q.is_empty() {
            return Ok(Vec::new());
        }
        let safe_limit = limit.clamp(1, 200);

        // 1. Intento primario ultrarrápido con índice invertido FTS5
        if let Some(fts_query) = build_fts5_query(clean_q) {
            if let Ok(mut stmt) = self.conn.prepare(
                "SELECT p.slug, p.nombre_completo, p.partido, p.partido_color, p.cargo, p.camara, p.entidad, p.foto_url
                 FROM politicos_fts f
                 JOIN politicos p ON f.slug = p.slug
                 WHERE politicos_fts MATCH ?1
                 ORDER BY rank
                 LIMIT ?2",
            ) {
                if let Ok(rows) = stmt.query_map(params![fts_query, safe_limit as i64], Self::map_summary_row) {
                    let results: Vec<PoliticoSummary> = rows.filter_map(Result::ok).collect();
                    if !results.is_empty() {
                        return Ok(results);
                    }
                }
            }
        }

        // 2. Fallback automático con búsqueda SQL LIKE (subcadenas intermedias o caracteres especiales)
        self.search_like_fallback(clean_q, safe_limit)
    }

    fn search_like_fallback(
        &self,
        clean_q: &str,
        limit: usize,
    ) -> Result<Vec<PoliticoSummary>, rusqlite::Error> {
        let pattern = format!("%{}%", clean_q.replace('%', "").replace('_', ""));
        let mut stmt = self.conn.prepare(
            "SELECT slug, nombre_completo, partido, partido_color, cargo, camara, entidad, foto_url
             FROM politicos
             WHERE nombre_completo LIKE ?1
                OR partido LIKE ?1
                OR entidad LIKE ?1
                OR cargo LIKE ?1
             ORDER BY es_activo DESC, nombre_completo ASC
             LIMIT ?2",
        )?;

        let rows = stmt.query_map(params![pattern, limit as i64], Self::map_summary_row)?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    fn map_summary_row(row: &rusqlite::Row<'_>) -> Result<PoliticoSummary, rusqlite::Error> {
        Ok(PoliticoSummary {
            slug: row.get(0)?,
            nombre_completo: row.get(1)?,
            partido: row.get(2)?,
            partido_color: row.get(3)?,
            cargo: row.get(4)?,
            camara: row.get(5)?,
            entidad: row.get(6)?,
            foto_url: row.get::<_, Option<String>>(7)?.unwrap_or_default(),
        })
    }

    pub fn get_by_slug(&self, slug: &str) -> Result<Option<String>, rusqlite::Error> {
        let mut stmt = self
            .conn
            .prepare("SELECT datos_json FROM politicos WHERE slug = ?1 LIMIT 1")?;
        let mut rows = stmt.query(params![slug.trim()])?;
        if let Some(row) = rows.next()? {
            let json_str: String = row.get(0)?;
            Ok(Some(json_str))
        } else {
            Ok(None)
        }
    }
}

// -----------------------------------------------------------------------------
// Singleton Thread-safe Engine instance for JNI & C-ABI
// -----------------------------------------------------------------------------
static GLOBAL_ENGINE: Mutex<Option<TlatoaEngine>> = Mutex::new(None);

pub fn init_engine(db_path: &str) -> Result<(), String> {
    let engine = TlatoaEngine::open(db_path).map_err(|e| e.to_string())?;
    let mut lock = GLOBAL_ENGINE
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    *lock = Some(engine);
    Ok(())
}

pub fn list_initial_json(limit: usize) -> Result<String, String> {
    let lock = GLOBAL_ENGINE
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let engine = lock.as_ref().ok_or("TlatoaEngine no ha sido inicializado")?;
    let results = engine.list_initial(limit).map_err(|e| e.to_string())?;
    serde_json::to_string(&results).map_err(|e| e.to_string())
}

pub fn total_records_global() -> usize {
    let lock = GLOBAL_ENGINE
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    lock.as_ref().map(|e| e.total_records()).unwrap_or(0)
}

pub fn search_json(query: &str, limit: usize) -> Result<String, String> {
    let lock = GLOBAL_ENGINE
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let engine = lock.as_ref().ok_or("TlatoaEngine no ha sido inicializado")?;
    let results = engine.search(query, limit).map_err(|e| e.to_string())?;
    serde_json::to_string(&results).map_err(|e| e.to_string())
}

pub fn get_politico_json(slug: &str) -> Result<String, String> {
    let lock = GLOBAL_ENGINE
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let engine = lock.as_ref().ok_or("TlatoaEngine no ha sido inicializado")?;
    match engine.get_by_slug(slug).map_err(|e| e.to_string())? {
        Some(json) => Ok(json),
        None => Ok("null".to_string()),
    }
}

// -----------------------------------------------------------------------------
// JNI Exports for Android Kotlin Bridge (org.tlatoa.core.TlatoaEngine)
// -----------------------------------------------------------------------------
pub mod jni_exports {
    use super::*;
    use jni::objects::{JClass, JString};
    use jni::sys::{jboolean, jint, jstring, JNI_FALSE, JNI_TRUE};
    use jni::JNIEnv;

    #[no_mangle]
    pub extern "C" fn Java_org_tlatoa_core_TlatoaEngine_nativeInit(
        mut env: JNIEnv,
        _class: JClass,
        path: JString,
    ) -> jboolean {
        let path_str: String = match env.get_string(&path) {
            Ok(s) => s.into(),
            Err(_) => return JNI_FALSE,
        };
        match init_engine(&path_str) {
            Ok(_) => JNI_TRUE,
            Err(_) => JNI_FALSE,
        }
    }

    #[no_mangle]
    pub extern "C" fn Java_org_tlatoa_core_TlatoaEngine_nativeSearch(
        mut env: JNIEnv,
        _class: JClass,
        query: JString,
        limit: jint,
    ) -> jstring {
        let query_str: String = match env.get_string(&query) {
            Ok(s) => s.into(),
            Err(_) => String::new(),
        };
        let limit_val = if limit <= 0 { 25 } else { limit as usize };
        let json_result = search_json(&query_str, limit_val).unwrap_or_else(|_| "[]".to_string());
        match env.new_string(json_result) {
            Ok(js) => js.into_raw(),
            Err(_) => std::ptr::null_mut(),
        }
    }

    #[no_mangle]
    pub extern "C" fn Java_org_tlatoa_core_TlatoaEngine_nativeListInitial(
        env: JNIEnv,
        _class: JClass,
        limit: jint,
    ) -> jstring {
        let limit_val = if limit <= 0 { 40 } else { limit as usize };
        let json_result = list_initial_json(limit_val).unwrap_or_else(|_| "[]".to_string());
        match env.new_string(json_result) {
            Ok(js) => js.into_raw(),
            Err(_) => std::ptr::null_mut(),
        }
    }

    #[no_mangle]
    pub extern "C" fn Java_org_tlatoa_core_TlatoaEngine_nativeTotalRecords(
        _env: JNIEnv,
        _class: JClass,
    ) -> jint {
        total_records_global() as jint
    }

    #[no_mangle]
    pub extern "C" fn Java_org_tlatoa_core_TlatoaEngine_nativeGetPolitico(
        mut env: JNIEnv,
        _class: JClass,
        slug: JString,
    ) -> jstring {
        let slug_str: String = match env.get_string(&slug) {
            Ok(s) => s.into(),
            Err(_) => String::new(),
        };
        let json_result = get_politico_json(&slug_str).unwrap_or_else(|_| "null".to_string());
        match env.new_string(json_result) {
            Ok(js) => js.into_raw(),
            Err(_) => std::ptr::null_mut(),
        }
    }
}

// -----------------------------------------------------------------------------
// C-ABI Exports for iOS (XCFramework / Swift) & FFI consumers
// -----------------------------------------------------------------------------
pub mod c_api {
    use super::*;
    use std::ffi::{CStr, CString};
    use std::os::raw::{c_char, c_int};

    fn into_c_string_ptr(value: String) -> *mut c_char {
        let sanitized = value.replace('\0', "");
        match CString::new(sanitized) {
            Ok(c_str) => c_str.into_raw(),
            Err(_) => std::ptr::null_mut(),
        }
    }

    unsafe fn read_c_str<'a>(ptr: *const c_char) -> Option<&'a str> {
        if ptr.is_null() {
            return None;
        }
        CStr::from_ptr(ptr).to_str().ok()
    }

    #[no_mangle]
    pub unsafe extern "C" fn tlatoa_init(db_path: *const c_char) -> bool {
        let Some(path) = read_c_str(db_path) else {
            return false;
        };
        init_engine(path).is_ok()
    }

    #[no_mangle]
    pub extern "C" fn tlatoa_total_records() -> c_int {
        total_records_global() as c_int
    }

    #[no_mangle]
    pub unsafe extern "C" fn tlatoa_search_json(query: *const c_char, limit: c_int) -> *mut c_char {
        let query_str = read_c_str(query).unwrap_or("");
        let limit_val = if limit <= 0 { 40 } else { limit as usize };
        let payload = search_json(query_str, limit_val).unwrap_or_else(|_| "[]".to_string());
        into_c_string_ptr(payload)
    }

    #[no_mangle]
    pub extern "C" fn tlatoa_list_initial_json(limit: c_int) -> *mut c_char {
        let limit_val = if limit <= 0 { 40 } else { limit as usize };
        let payload = list_initial_json(limit_val).unwrap_or_else(|_| "[]".to_string());
        into_c_string_ptr(payload)
    }

    #[no_mangle]
    pub unsafe extern "C" fn tlatoa_get_politico_json(slug: *const c_char) -> *mut c_char {
        let slug_str = read_c_str(slug).unwrap_or("");
        let payload = get_politico_json(slug_str).unwrap_or_else(|_| "null".to_string());
        into_c_string_ptr(payload)
    }

    #[no_mangle]
    pub unsafe extern "C" fn tlatoa_free_string(ptr: *mut c_char) {
        if !ptr.is_null() {
            drop(CString::from_raw(ptr));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::ffi::{CStr, CString};

    fn seed_test_engine() -> TlatoaEngine {
        let engine = TlatoaEngine::open_in_memory_fallback().expect("in-memory sqlite");
        engine
            .conn
            .execute(
                "INSERT INTO politicos (slug, nombre_completo, partido, partido_color, cargo, camara, entidad, es_activo, foto_url, datos_json)
                 VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, 1, '', ?8)",
                params![
                    "ana-lopez-test",
                    "Ana López Prueba",
                    "IND",
                    "#2563EB",
                    "Diputada Federal",
                    "Diputados",
                    "Jalisco",
                    r#"{"slug":"ana-lopez-test","nombre_completo":"Ana López Prueba","metadata":{"fuente_url":"https://www.gob.mx/ejemplo"}}"#
                ],
            )
            .expect("insert row");
        engine
            .conn
            .execute(
                "INSERT INTO politicos_fts (slug, nombre, partido, cargo, entidad)
                 VALUES (?1, ?2, ?3, ?4, ?5)",
                params![
                    "ana-lopez-test",
                    "Ana López Prueba",
                    "IND",
                    "Diputada Federal",
                    "Jalisco"
                ],
            )
            .expect("insert fts");
        engine
    }

    #[test]
    fn test_build_fts5_query_sanitizes_operators() {
        assert_eq!(
            build_fts5_query("Ana OR López-Test!").as_deref(),
            Some("\"Ana\"* \"LópezTest\"*")
        );
        assert_eq!(build_fts5_query("AND OR NOT NEAR"), None);
        assert_eq!(build_fts5_query("   "), None);
    }

    #[test]
    fn test_engine_search_list_and_detail() {
        let engine = seed_test_engine();
        assert_eq!(engine.total_records(), 1);

        let initial = engine.list_initial(10).expect("list_initial");
        assert_eq!(initial.len(), 1);
        assert_eq!(initial[0].slug, "ana-lopez-test");

        let hits = engine.search("Lopez Jalisco", 10).expect("search");
        assert_eq!(hits.len(), 1);
        assert_eq!(hits[0].nombre_completo, "Ana López Prueba");

        let detail = engine.get_by_slug("ana-lopez-test").expect("get_by_slug");
        assert!(detail.is_some());
        assert!(detail.unwrap().contains("gob.mx"));
    }

    #[test]
    fn test_c_api_null_safety_and_roundtrip() {
        unsafe {
            assert!(!c_api::tlatoa_init(std::ptr::null()));
            let empty_ptr = c_api::tlatoa_search_json(std::ptr::null(), 10);
            assert!(!empty_ptr.is_null());
            let empty_str = CStr::from_ptr(empty_ptr).to_string_lossy().into_owned();
            c_api::tlatoa_free_string(empty_ptr);
            assert_eq!(empty_str, "[]");

            let engine = seed_test_engine();
            {
                let mut lock = GLOBAL_ENGINE
                    .lock()
                    .unwrap_or_else(|poisoned| poisoned.into_inner());
                *lock = Some(engine);
            }

            assert_eq!(c_api::tlatoa_total_records(), 1);
            let q = CString::new("Ana").unwrap();
            let res_ptr = c_api::tlatoa_search_json(q.as_ptr(), 5);
            let res_str = CStr::from_ptr(res_ptr).to_string_lossy().into_owned();
            c_api::tlatoa_free_string(res_ptr);
            assert!(res_str.contains("ana-lopez-test"));

            let slug = CString::new("ana-lopez-test").unwrap();
            let det_ptr = c_api::tlatoa_get_politico_json(slug.as_ptr());
            let det_str = CStr::from_ptr(det_ptr).to_string_lossy().into_owned();
            c_api::tlatoa_free_string(det_ptr);
            assert!(det_str.contains("Ana López Prueba"));

            c_api::tlatoa_free_string(std::ptr::null_mut());
        }
    }
}
