// What reached the screen, and when: ScreenCaptureKit gives each changed frame's display time and changed areas. No picture is kept.
import AppKit
import CoreMedia
import ScreenCaptureKit

final class Screen: NSObject, SCStreamOutput, SCStreamDelegate {
    struct Frame { let t: Double; let dirty: [CGRect] }
    private var frames: [Frame] = [], stream: SCStream?; private let lock = NSLock()
    private(set) var working = false, problem = "chua bat"
    let size = CGDisplayBounds(CGMainDisplayID()).size

    func start() {
        guard CGPreflightScreenCaptureAccess() else { problem = "chua cho phep Screen Recording"; return }
        let done = DispatchSemaphore(value: 0)
        Task.detached {
            defer { done.signal() }
            do {
                let c = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
                guard let d = c.displays.first(where: { $0.displayID == CGMainDisplayID() }) else { self.problem = "khong thay man chinh"; return }
                let k = SCStreamConfiguration()
                k.width = Int(self.size.width); k.height = Int(self.size.height)   // one pixel per point: changed areas are in points
                k.minimumFrameInterval = .zero; k.queueDepth = 8; k.showsCursor = false; k.capturesAudio = false
                let s = SCStream(filter: SCContentFilter(display: d, excludingWindows: []), configuration: k, delegate: self)
                try s.addStreamOutput(self, type: .screen, sampleHandlerQueue: DispatchQueue(label: "frames", qos: .userInteractive))
                try await s.startCapture(); self.stream = s; self.working = true
            } catch { self.problem = "\(error.localizedDescription)" }
        }
        if done.wait(timeout: .now() + 10) == .timedOut { problem = "ScreenCaptureKit khong tra loi trong 10 giay" }
    }
    func stream(_ s: SCStream, didStopWithError e: Error) { working = false; problem = "dung giua chung: \(e.localizedDescription)" }
    func stream(_ s: SCStream, didOutputSampleBuffer b: CMSampleBuffer, of type: SCStreamOutputType) {
        guard type == .screen, let a = (CMSampleBufferGetSampleAttachmentsArray(b, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]])?.first,
              let raw = a[.status] as? Int, SCFrameStatus(rawValue: raw) == .complete, let t = a[.displayTime] as? UInt64 else { return }
        let rects = (a[.dirtyRects] as? [Any] ?? []).compactMap { r -> CGRect? in
            if let d = r as? NSDictionary { return CGRect(dictionaryRepresentation: d) }
            return (r as? NSValue)?.rectValue
        }
        lock.lock(); frames.append(Frame(t: ms(t), dirty: rects)); if frames.count > 20000 { frames.removeFirst(10000) }; lock.unlock()
    }
    /// Display times after `t0` of frames that changed inside `area`.
    func changes(since t0: Double, in area: CGRect) -> [Double] {
        lock.lock(); defer { lock.unlock() }
        return frames.filter { f in f.t > t0 && f.dirty.contains { let i = $0.intersection(area); return !i.isNull && i.width * i.height >= 16 } }.map(\.t)
    }
    /// [ms after `t0`, share of `area` that changed in %] for every changed frame: kept in the report, to check the numbers later.
    func timeline(since t0: Double, in area: CGRect) -> [[Double]] {
        lock.lock(); defer { lock.unlock() }
        let whole = max(1, area.width * area.height)
        func tenth(_ x: Double) -> Double { (x * 10).rounded() / 10 }
        return frames.filter { $0.t > t0 }.compactMap { f in
            let a = f.dirty.reduce(CGFloat(0)) { sum, d in let i = d.intersection(area); return i.isNull ? sum : sum + i.width * i.height }
            return a >= 16 ? [tenth(f.t - t0), tenth(min(100, Double(a / whole) * 100))] : nil
        }
    }
    /// Waits until `area` has been still for `quiet` ms, and not before `from`. Returns the first change after `t0` and the last one that
    /// touched at least `share` % of the area (a blinking text cursor is not movement).
    func settle(since t0: Double, from: Double = 0, in area: CGRect, share: Double = 0, quiet: Double = 300, limit: Double = 5000) -> (first: Double, last: Double)? {
        guard working else { return nil }
        while true {
            let c = timeline(since: t0, in: area), last = c.last(where: { $0[1] >= share })?[0]
            let over = now() >= max(t0, from) + limit
            if let f = c.first?[0], let l = last, over || now() - max(t0 + l, from) > quiet { return (f, l) }
            if over { return nil }
            pause(15)
        }
    }
}
let screen = Screen()
let everything = CGRect(origin: .zero, size: CGDisplayBounds(CGMainDisplayID()).size)

/// Apple's hitch measure: how late frames were, in ms per second of motion (good < 5, bad >= 10).
func motion(_ times: [Double], refresh: Double) -> [String: Any] {
    guard times.count > 5 else { return ["frames": times.count] }
    let gaps = zip(times.dropFirst(), times).map { $0 - $1 }, span = times.last! - times[0]
    let late = gaps.map { max(0, $0 - refresh * 1.5 > 0 ? $0 - refresh : 0) }.reduce(0, +)
    return ["frames": times.count, "fps": (Double(gaps.count) / span * 10000).rounded() / 10, "hitch_ms_per_s": (late / span * 10000).rounded() / 10, "worst_gap": (gaps.max()! * 10).rounded() / 10]
}
