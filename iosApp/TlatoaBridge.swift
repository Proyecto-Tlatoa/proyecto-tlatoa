import Foundation
import TlatoaCore
import TlatoaShared

final class TlatoaBridge: IosNativeBridge {
    private var ready = false

    func initialize() -> Bool {
        if ready {
            return true
        }
        guard let bundledDb = Bundle.main.url(forResource: "tlatoa", withExtension: "db") else {
            return false
        }

        let fm = FileManager.default
        guard let appSupport = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else {
            return false
        }

        let targetDir = appSupport.appendingPathComponent("tlatoa", isDirectory: true)
        let targetDb = targetDir.appendingPathComponent("tlatoa.db")

        do {
            try fm.createDirectory(at: targetDir, withIntermediateDirectories: true)
            let versionStamp = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "1"
            let metaUrl = targetDir.appendingPathComponent("tlatoa_db.meta")
            let currentMeta = (try? String(contentsOf: metaUrl, encoding: .utf8))?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""

            if !fm.fileExists(atPath: targetDb.path) || currentMeta != versionStamp {
                if fm.fileExists(atPath: targetDb.path) {
                    try fm.removeItem(at: targetDb)
                }
                try fm.copyItem(at: bundledDb, to: targetDb)
                try versionStamp.write(to: metaUrl, atomically: true, encoding: .utf8)
            }
        } catch {
            return false
        }

        ready = targetDb.path.withCString { cPath in
            tlatoa_init(cPath)
        }
        return ready
    }

    func searchJson(query: String, limit: Int32) -> String {
        let ptr = query.withCString { cQuery in
            tlatoa_search_json(cQuery, limit)
        }
        return takeAndFreeCString(ptr, fallback: "[]")
    }

    func listInitialJson(limit: Int32) -> String {
        let ptr = tlatoa_list_initial_json(limit)
        return takeAndFreeCString(ptr, fallback: "[]")
    }

    func getPoliticoJson(slug: String) -> String {
        let ptr = slug.withCString { cSlug in
            tlatoa_get_politico_json(cSlug)
        }
        return takeAndFreeCString(ptr, fallback: "null")
    }

    func totalRecords() -> Int32 {
        return tlatoa_total_records()
    }

    func isNativeReady() -> Bool {
        return ready
    }

    private func takeAndFreeCString(_ ptr: UnsafeMutablePointer<CChar>?, fallback: String) -> String {
        guard let ptr = ptr else {
            return fallback
        }
        defer { tlatoa_free_string(ptr) }
        return String(cString: ptr)
    }
}
