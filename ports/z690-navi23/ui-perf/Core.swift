// uiperf: times what a user sees after a click, drag, key press or launch. Same program on Tahoe and Golden Gate (x86_64, native on both).
import AppKit
import ApplicationServices
import os

struct Win { let id: Int, pid: Int32, owner: String, layer: Int, frame: CGRect }
struct Aborted: Error { let why: String }

let timebase: Double = { var t = mach_timebase_info(); mach_timebase_info(&t); return Double(t.numer) / Double(t.denom) / 1e6 }()
func ms(_ ticks: UInt64) -> Double { Double(ticks) * timebase }
func now() -> Double { ms(mach_absolute_time()) }
func pause(_ milliseconds: Double) { usleep(UInt32(max(0, milliseconds) * 1000)) }

/// Marks in the system log, so each step can be lined up with what the system's own processes logged.
let marker = Logger(subsystem: "gg.uiperf", category: "step")

// ---- windows: numbers, frames and owners need no Screen Recording permission
func windows() -> [Int: Win] {
    guard let raw = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] else { return [:] }
    var out: [Int: Win] = [:]
    for d in raw {
        guard let id = d[kCGWindowNumber as String] as? Int, let pid = d[kCGWindowOwnerPID as String] as? Int32,
              let b = d[kCGWindowBounds as String] as? NSDictionary, let r = CGRect(dictionaryRepresentation: b) else { continue }
        if let a = d[kCGWindowAlpha as String] as? Double, a <= 0.01 { continue }
        out[id] = Win(id: id, pid: pid, owner: d[kCGWindowOwnerName as String] as? String ?? "?", layer: d[kCGWindowLayer as String] as? Int ?? 0, frame: r)
    }
    return out
}
func frameOf(_ id: Int) -> CGRect? {
    guard let raw = CGWindowListCopyWindowInfo([.optionIncludingWindow], CGWindowID(id)) as? [[String: Any]], let d = raw.first,
          let b = d[kCGWindowBounds as String] as? NSDictionary else { return nil }
    return CGRect(dictionaryRepresentation: b)
}

// ---- input
let source: CGEventSource? = { let s = CGEventSource(stateID: .hidSystemState); s?.localEventsSuppressionInterval = 0; return s }()   // the person's own mouse keeps working, so it can stop the run
var expected: CGPoint?            // where the last event left the pointer
var buttonDown = false
func cursor() -> CGPoint { CGEvent(source: nil)?.location ?? .zero }

/// Stops the run when a person moves the mouse: clicking on at a wrong place could touch their work.
func guardPointer() throws {
    if let e = expected { let c = cursor(); if hypot(c.x - e.x, c.y - e.y) > 40 { throw Aborted(why: "chuot bi nguoi dung di chuyen") } }
}
@discardableResult func mouse(_ type: CGEventType, _ p: CGPoint, clicks: Int64 = 1) -> Double {
    let e = CGEvent(mouseEventSource: source, mouseType: type, mouseCursorPosition: p, mouseButton: .left)!
    if type != .mouseMoved { e.setIntegerValueField(.mouseEventClickState, value: clicks) }
    let t = now(); e.post(tap: .cghidEventTap); expected = p
    if type == .leftMouseDown { buttonDown = true }
    if type == .leftMouseUp { buttonDown = false }
    return t
}
func moveTo(_ p: CGPoint) throws { try guardPointer(); mouse(.mouseMoved, p); pause(120) }
/// A 40 ms click; the time returned is when the button went down.
@discardableResult func click(_ p: CGPoint) throws -> Double {
    try moveTo(p); let t = mouse(.leftMouseDown, p); pause(40); mouse(.leftMouseUp, p); return t
}
@discardableResult func key(_ code: CGKeyCode, _ flags: CGEventFlags = []) -> Double {
    let d = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true)!, u = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: false)!
    d.flags = flags; u.flags = flags
    let t = now(); d.post(tap: .cghidEventTap); pause(25); u.post(tap: .cghidEventTap); return t
}
let escape: CGKeyCode = 53

// ---- accessibility
func ax(_ e: AXUIElement, _ name: String) -> AnyObject? { var v: AnyObject?; return AXUIElementCopyAttributeValue(e, name as CFString, &v) == .success ? v : nil }
func axText(_ e: AXUIElement, _ name: String) -> String { ax(e, name) as? String ?? "" }
func axFrame(_ e: AXUIElement) -> CGRect? {
    guard let p = ax(e, kAXPositionAttribute), let s = ax(e, kAXSizeAttribute) else { return nil }
    var a = CGPoint.zero, b = CGSize.zero
    AXValueGetValue(p as! AXValue, .cgPoint, &a); AXValueGetValue(s as! AXValue, .cgSize, &b)
    return CGRect(origin: a, size: b)
}
func axApp(_ pid: Int32) -> AXUIElement { let a = AXUIElementCreateApplication(pid); AXUIElementSetMessagingTimeout(a, 1.5); return a }
/// Elements below `root` that satisfy `match`, breadth first; stops after `budget` ms.
func axFind(_ root: AXUIElement, limit: Int = 1, budget: Double = 4000, _ match: (AXUIElement) -> Bool) -> [AXUIElement] {
    let end = now() + budget; var queue = [root], out: [AXUIElement] = [], i = 0
    while i < queue.count, now() < end, out.count < limit {
        let e = queue[i]; i += 1
        if match(e) { out.append(e) }
        queue += ax(e, kAXChildrenAttribute) as? [AXUIElement] ?? []
        if CFEqual(e, root), let x = ax(e, "AXExtrasMenuBar") { queue.append(x as! AXUIElement) }
    }
    return out
}
func pids(_ bundle: String) -> [Int32] { NSRunningApplication.runningApplications(withBundleIdentifier: bundle).map(\.processIdentifier) }

// ---- results
func stats(_ v: [Double]) -> [String: Any] {
    guard !v.isEmpty else { return ["n": 0] }
    let s = v.sorted(); func q(_ p: Double) -> Double { s[min(s.count - 1, Int((Double(s.count - 1) * p).rounded()))] }
    func r(_ x: Double) -> Double { (x * 10).rounded() / 10 }
    return ["n": s.count, "first": r(v[0]), "median": r(q(0.5)), "p90": r(q(0.9)), "max": r(s.last!), "all": v.map(r)]
}
final class Report {
    private var body: [String: Any] = [:]; private var lines: [String] = []; private let lock = NSLock()
    func put(_ name: String, _ value: Any) { lock.lock(); body[name] = value; lock.unlock() }
    /// A set of timings of one action; the first run is kept apart because it includes loading.
    func timings(_ name: String, _ v: [String: [Double]], note: String = "") {
        var o: [String: Any] = v.mapValues(stats); if !note.isEmpty { o["note"] = note }
        put(name, o)
        for (k, x) in v.sorted(by: { $0.key < $1.key }) where !x.isEmpty {
            let s = stats(x), warm = stats(Array(x.dropFirst()))
            say(name, k, x.count > 1 ? String(format: "lan dau %6.0f   giua %6.0f   cham nhat %6.0f ms", x[0], warm["median"] as! Double, s["max"] as! Double) : String(format: "%6.0f ms", x[0]))
        }
    }
    func say(_ a: String, _ b: String, _ c: String) {
        let l = a.padding(toLength: 22, withPad: " ", startingAt: 0) + b.padding(toLength: 20, withPad: " ", startingAt: 0) + c
        lock.lock(); lines.append(l); lock.unlock(); print(l)
    }
    func skip(_ name: String, _ why: String) { put(name, ["skipped": why]); say(name, "BO QUA", why) }
    func save(_ folder: String) throws {
        lock.lock(); defer { lock.unlock() }
        try JSONSerialization.data(withJSONObject: body, options: [.prettyPrinted, .sortedKeys]).write(to: URL(fileURLWithPath: folder + "/ui.json"))
        try (lines.joined(separator: "\n") + "\n").write(toFile: folder + "/ui.txt", atomically: true, encoding: .utf8)
    }
}
let report = Report()
