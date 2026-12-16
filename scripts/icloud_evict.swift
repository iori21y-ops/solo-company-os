// icloud_evict.swift — "Remove Download" (evict the local copy) for iCloud Drive files whose upload is CONFIRMED done.
// The iCloud copy is never touched: FileManager.evictUbiquitousItem only drops the local bytes (the file stays in
// iCloud and in Finder as a cloud item, and downloads again when opened). Nothing is deleted.
// Owner request 2026-12-12: icloud_backup.sh writes 15-40 GB archives into iCloud Drive every night and the local
// copies filled the Mac's internal disk.
//
// Usage: swift icloud_evict.swift status|evict <file>...
// Output: one TSV line per file: name, action, bytes freed (evict) / local bytes (status), detail.
//   action = evicted | already-cloud | skip-uploading | skip-not-uploaded | skip-upload-error | skip-not-icloud | error
// A file is evicted only when: it is an iCloud item, isUploaded == true, isUploading == false, no upload error,
// and it is currently downloaded (local bytes present). Anything else is left exactly as it is.
import Foundation

let args = Array(CommandLine.arguments.dropFirst())
guard let mode = args.first, mode == "status" || mode == "evict" else {
    FileHandle.standardError.write("usage: icloud_evict.swift status|evict <file>...\n".data(using: .utf8)!)
    exit(2)
}
let keys: Set<URLResourceKey> = [.isUbiquitousItemKey, .ubiquitousItemIsUploadedKey, .ubiquitousItemIsUploadingKey,
                                 .ubiquitousItemDownloadingStatusKey, .ubiquitousItemUploadingErrorKey,
                                 .totalFileAllocatedSizeKey]
var failed = false
for p in args.dropFirst() {
    let u = URL(fileURLWithPath: p)
    let name = u.lastPathComponent
    do {
        let v = try u.resourceValues(forKeys: keys)
        let local = Int64(v.totalFileAllocatedSize ?? 0)
        let dl = v.ubiquitousItemDownloadingStatus
        var action: String
        if v.isUbiquitousItem != true { action = "skip-not-icloud" }
        else if let e = v.ubiquitousItemUploadingError { action = "skip-upload-error"; print("\(name)\t\(action)\t0\t\(e.localizedDescription)"); continue }
        else if v.ubiquitousItemIsUploading == true { action = "skip-uploading" }
        else if v.ubiquitousItemIsUploaded != true { action = "skip-not-uploaded" }
        else if dl == .notDownloaded || local == 0 { action = "already-cloud" }
        else if mode == "status" { action = "evictable" }
        else {
            do {
                try FileManager.default.evictUbiquitousItem(at: u)
                print("\(name)\tevicted\t\(local)\t-")
                continue
            } catch { action = "error"; failed = true; print("\(name)\t\(action)\t0\t\(error.localizedDescription)"); continue }
        }
        print("\(name)\t\(action)\t\(local)\t-")
    } catch {
        failed = true
        print("\(name)\terror\t0\t\(error.localizedDescription)")
    }
}
exit(failed ? 1 : 0)
