// The user's everyday actions. Every action: do it, wait for its real effect, note when it came, put things back.
import AppKit

let box = "/tmp/gg-uiperf"
let refresh: Double = { let m = CGDisplayCopyDisplayMode(CGMainDisplayID()); let r = m?.refreshRate ?? 0; return 1000 / (r > 0 ? r : 60) }()

/// Runs `act`, then waits for a window that was not on screen before and satisfies `want`.
func opened(_ step: String, limit: Double = 10000, want: (Win) -> Bool = { $0.frame.width * $0.frame.height > 3000 }, area: CGRect = everything,
            _ act: () throws -> Double) throws -> (window: Win?, times: [String: Double]) {
    let before = Set(windows().keys)
    marker.notice("BEGIN \(step, privacy: .public)")
    let t0 = try act(); var t: [String: Double] = [:], found: Win?
    while now() < t0 + limit, found == nil {
        found = windows().values.filter { !before.contains($0.id) && $0.owner != "Window Server" && want($0) }.max { $0.frame.width * $0.frame.height < $1.frame.width * $1.frame.height }
        if found == nil { pause(1) }
    }
    if found != nil { t["cua_so_hien"] = now() - t0 }
    let r = found.map { $0.frame.intersection(everything) } ?? area
    let seenAt = t0 + (t["cua_so_hien"] ?? 0), look = r.isNull ? area : r
    if let s = screen.settle(since: t0, from: seenAt, in: look, share: 1) { t["hinh_dau_tien"] = s.first; t["hinh_dung_yen"] = s.last }
    traces[step] = Array(screen.timeline(since: t0, in: look).prefix(400)); report.put("khung_hinh", traces)
    marker.notice("END \(step, privacy: .public) \(found?.owner ?? "none", privacy: .public)")
    return (found, t)
}
var traces: [String: [[Double]]] = [:]   // step -> changed frames
func waitGone(_ id: Int, limit: Double = 4000) -> Double? { let t = now(); while now() < t + limit { if windows()[id] == nil { return now() - t }; pause(1) }; return nil }
func add(_ into: inout [String: [Double]], _ t: [String: Double]) { for (k, v) in t { into[k, default: []].append(v) } }

// ---------------------------------------------------------------- 1. control: a native window of our own
final class Pad: NSView {
    var hit: Double = 0, on = false, ticks: [Double] = [], link: CADisplayLink?
    override func mouseDown(with e: NSEvent) { hit = now(); on.toggle(); needsDisplay = true; displayIfNeeded() }
    override func acceptsFirstMouse(for e: NSEvent?) -> Bool { true }
    override func draw(_ r: NSRect) { (on ? NSColor.systemRed : .systemBlue).setFill(); bounds.fill() }
    @objc func tick(_ l: CADisplayLink) { ticks.append(l.timestamp * 1000); on.toggle(); needsDisplay = true }
    func animate(_ go: Bool) { if go { ticks = []; link = displayLink(target: self, selector: #selector(tick)); link!.add(to: .main, forMode: .common) } else { link?.invalidate(); link = nil } }
}
var pad: Pad!, padWindow: NSWindow!
func showPad() {
    DispatchQueue.main.sync {
        let s = NSScreen.screens[0].frame
        padWindow = NSWindow(contentRect: NSRect(x: s.midX - 300, y: s.maxY - 340, width: 600, height: 260), styleMask: [.titled], backing: .buffered, defer: false)
        padWindow.title = "uiperf"; pad = Pad(); padWindow.contentView = pad; padWindow.level = .floating; padWindow.makeKeyAndOrderFront(nil); NSApp.activate()
    }
    pause(600)
}
func hidePad() { DispatchQueue.main.sync { padWindow?.orderOut(nil); padWindow = nil } }
func padFrame() -> CGRect { frameOf(DispatchQueue.main.sync { padWindow.windowNumber }) ?? .zero }

func nativeClick() throws {
    showPad(); defer { hidePad() }
    let f = padFrame(), p = CGPoint(x: f.midX, y: f.midY); var out: [String: [Double]] = [:]
    for _ in 0..<15 {
        let t0 = try click(p); pause(60)
        let h = DispatchQueue.main.sync { pad.hit }; if h > t0 { add(&out, ["app_nhan_click": h - t0]) }
        if let s = screen.settle(since: t0, in: f, quiet: 120, limit: 1500) { add(&out, ["hinh_dau_tien": s.first]) }
    }
    report.timings("doi_chung_click", out, note: "native x86_64 window: input and WindowServer only, no HAO translation")
}
func nativeMotion() {
    showPad(); defer { hidePad() }
    let f = padFrame(), t0 = now()
    DispatchQueue.main.sync { pad.animate(true) }; pause(3000); DispatchQueue.main.sync { pad.animate(false) }; pause(200)
    let ticks = DispatchQueue.main.sync { pad.ticks }, gaps = zip(ticks.dropFirst(), ticks).enumerated().filter { $1.0 - $1.1 > refresh * 1.5 }.map { ["sau_ms": (ticks[$0] - ticks[0]).rounded(), "dai_ms": ($1.0 - $1.1).rounded()] }
    report.put("doi_chung_khoang_dung", gaps)
    showMotion("doi_chung_chuyen_dong", DispatchQueue.main.sync { pad.ticks }, screen.working ? screen.changes(since: t0, in: f) : [])
}
func showMotion(_ name: String, _ app: [Double], _ seen: [Double]) {
    let a = motion(app, refresh: refresh), s = motion(seen, refresh: refresh)
    report.put(name, ["app": a, "man_hinh": s, "refresh_ms": refresh])
    for (n, m) in [("app", a), ("man hinh", s)] where m["fps"] != nil { report.say(name, n, "\(m["fps"]!) hinh/giay   giat \(m["hitch_ms_per_s"]!) ms/giay   dung lau nhat \(m["worst_gap"]!) ms") }
}

// ---------------------------------------------------------------- 2. menu bar
/// The Control Center icon, found by accessibility in the processes that draw it on Tahoe and on Golden Gate; else the person points at it.
func controlCenterIcon() -> CGPoint? {
    for b in ["com.apple.controlcenter", "com.apple.MenuBarAgent", "com.apple.menubaragent"] {
        for p in pids(b) {
            let hit = axFind(axApp(p), budget: 2500) { e in
                let id = axText(e, kAXIdentifierAttribute).lowercased(), d = axText(e, kAXDescriptionAttribute).lowercased()
                return (id.contains("controlcenter") || id.contains("bentobox") || d == "control center" || d == "control centre" || d == "trung tâm điều khiển") && (axFrame(e).map { $0.minY < 40 && $0.width > 8 && $0.width < 90 } ?? false)
            }
            if let f = hit.first.flatMap(axFrame) { return CGPoint(x: f.midX, y: f.midY) }
        }
    }
    print("\n>> Hay tro chuot vao icon Control Center (KHONG bam), roi nhan Enter o cua so Terminal nay."); _ = readLine()
    let c = cursor(); expected = c; return c.y < 40 ? c : nil
}
func popover(_ name: String, at p: CGPoint, times n: Int) throws {
    var out: [String: [Double]] = [:], missed = 0, owner = ""
    for i in 0..<n {
        let r = try opened("\(name) \(i)", limit: 6000) { try click(p) }
        guard let w = r.window else { missed += 1; key(escape); pause(800); continue }
        owner = w.owner; add(&out, r.times); pause(300)
        try guardPointer(); key(escape); let gone = waitGone(w.id, limit: 1500)
        if let g = gone { add(&out, ["dong_lai": g]) } else { try click(p); _ = waitGone(w.id) }
        pause(500)
    }
    if out.isEmpty { report.skip(name, "khong thay bang hien ra sau \(n) lan click") } else { report.timings(name, out, note: "owner \(owner), missed \(missed)") }
}

// ---------------------------------------------------------------- 3. apps
func launch(_ bundle: String, _ name: String, times n: Int) throws {
    guard let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundle) else { return report.skip(name, "khong co app") }
    guard pids(bundle).isEmpty else { return report.skip(name, "app dang mo san; hay thoat app roi do lai") }
    var out: [String: [Double]] = [:]
    for i in 0..<n {
        try guardPointer(); var app: NSRunningApplication?, created: Double?
        let r = try opened("\(name) \(i)", limit: 30000, want: { w in w.layer == 0 && w.frame.width > 150 && w.frame.height > 100 && w.pid == app?.processIdentifier }) {
            let c = NSWorkspace.OpenConfiguration(); c.createsNewApplicationInstance = false; c.addsToRecentItems = false
            let t = now(); NSWorkspace.shared.openApplication(at: url, configuration: c) { a, _ in created = now() - t; app = a }; return t
        }
        var t = r.times; t["hinh_dau_tien"] = nil   // changes before the window appears belong to what lies behind it
        if let c = created { t["tien_trinh_chay"] = c }
        if let w = r.window {   // answers a question on its main thread: usable, not only visible
            let a = now(); while now() < a + 10000, ax(axApp(w.pid), kAXWindowsAttribute) == nil { pause(5) }
            t["app_tra_loi"] = (t["cua_so_hien"] ?? 0) + now() - a
        }
        add(&out, t); pause(700)
        app?.terminate(); let q = now(); while now() < q + 8000, !pids(bundle).isEmpty { pause(20) }
        if !pids(bundle).isEmpty { break }
        pause(700)
    }
    report.timings(name, out)
}

func settingsPanes() throws {
    let id = "com.apple.systempreferences"
    guard pids(id).isEmpty, let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: id) else { return report.skip("settings_doi_muc", "System Settings dang mo san") }
    NSWorkspace.shared.openApplication(at: url, configuration: NSWorkspace.OpenConfiguration()); defer { NSRunningApplication.runningApplications(withBundleIdentifier: id).forEach { $0.terminate() } }
    let s = now(); var win: Win?
    while now() < s + 30000, win == nil { win = windows().values.first { w in w.layer == 0 && w.frame.width > 400 && pids(id).contains(w.pid) }; pause(50) }
    guard let w = win else { return report.skip("settings_doi_muc", "khong thay cua so") }
    pause(2500); let app = axApp(w.pid)
    func title() -> String { (ax(app, kAXWindowsAttribute) as? [AXUIElement])?.first.map { axText($0, kAXTitleAttribute) } ?? "" }
    let rows = axFind(app, limit: 60, budget: 8000) { axText($0, kAXRoleAttribute) == "AXRow" }.compactMap(axFrame)
        .filter { $0.height > 15 && $0.height < 60 && $0.minY > w.frame.minY + 60 && $0.maxY < w.frame.maxY - 10 && $0.midX < w.frame.midX }
    guard rows.count > 4 else { return report.skip("settings_doi_muc", "khong doc duoc danh sach ben trai (\(rows.count) dong)") }
    let content = CGRect(x: w.frame.minX + 260, y: w.frame.minY + 60, width: w.frame.width - 270, height: w.frame.height - 70); var out: [String: [Double]] = [:]
    for r in rows.suffix(9) + rows.suffix(9).reversed().dropFirst() {
        let old = title(); marker.notice("BEGIN settings row")
        let t0 = try click(CGPoint(x: r.minX + 60, y: r.midY)); var changed: Double?
        while now() < t0 + 6000, changed == nil { if title() != old { changed = now() - t0 } else { pause(3) } }
        guard let c = changed else { continue }
        add(&out, ["tieu_de_doi": c]); if let p = screen.settle(since: t0, from: t0 + c, in: content, share: 1) { add(&out, ["hinh_dau_tien": p.first, "hinh_dung_yen": p.last]) }
        marker.notice("END settings row"); pause(300)
    }
    report.timings("settings_doi_muc", out)
    try scroll("settings_cuon", in: content)
}

/// Two seconds of wheel events, 120 a second: down, up, down, up, 480 points each way.
func scroll(_ name: String, in area: CGRect) throws {
    guard screen.working else { return report.skip(name, "can quyen Screen Recording: \(screen.problem)") }
    try moveTo(CGPoint(x: area.midX, y: area.midY)); let t0 = now(); marker.notice("BEGIN \(name, privacy: .public)")
    var next = now()
    for i in 0..<240 {
        CGEvent(scrollWheelEvent2Source: source, units: .pixel, wheelCount: 1, wheel1: (i / 60) % 2 == 0 ? -8 : 8, wheel2: 0, wheel3: 0)!.post(tap: .cghidEventTap)
        next += 1000 / 120; let w = next - now(); if w > 0 { pause(w) }
    }
    let end = now(); pause(500); marker.notice("END \(name, privacy: .public)")
    showMotion(name, [], screen.changes(since: t0, in: area).filter { $0 < end })
}

// ---------------------------------------------------------------- 4. dragging
/// Drags along a path at 125 events a second and watches the window's frame. lag: how far behind the pointer, in ms.
func drag(_ name: String, window id: Int, from a: CGPoint, by d: CGVector, resize: Bool = false) throws {
    guard let f0 = frameOf(id) else { return report.skip(name, "khong thay cua so") }
    try moveTo(a); var sent: [(Double, CGFloat)] = [], seen: [(Double, CGFloat)] = []; let lock = NSLock(); var run = true
    let watcher = Thread { var last = CGFloat.nan
        while (lock.withLock { run }) { if let f = frameOf(id) { let x = resize ? f.width - f0.width : f.minX - f0.minX; if x != last { last = x; let t = now(); lock.withLock { seen.append((t, x)) } } }; usleep(1000) } }
    watcher.qualityOfService = .userInteractive; marker.notice("BEGIN \(name, privacy: .public)"); let t0 = now()
    mouse(.leftMouseDown, a); pause(60); watcher.start()
    let steps = 250; var next = now()
    for i in 1...steps {   // there and back
        let k = CGFloat(i) / CGFloat(steps), s = k < 0.5 ? k * 2 : 2 - k * 2, p = CGPoint(x: a.x + d.dx * s, y: a.y + d.dy * s)
        let t = mouse(.leftMouseDragged, p); sent.append((t, d.dx * s)); next += 8; let w = next - now(); if w > 0 { pause(w) }
    }
    let end = now(); pause(400); mouse(.leftMouseUp, a); pause(200); lock.withLock { run = false }; marker.notice("END \(name, privacy: .public)")
    // outward half only: each position is reached once
    let half = sent.prefix(steps / 2), path = lock.withLock { seen }; var lag: [Double] = []
    let peak = path.max { $0.1 < $1.1 }?.0 ?? 0   // after the farthest point the window is on its way back
    for (t, x) in path where t > t0 && x > 8 && x < d.dx - 8 && t <= peak { if let s = half.first(where: { $0.1 >= x }) { lag.append(max(0, t - s.0)) } }
    let moves = lock.withLock { seen }.map(\.0).filter { $0 > sent[0].0 && $0 < end }
    guard moves.count > 5 else { return report.skip(name, "cua so khong di theo chuot (\(moves.count) lan doi vi tri)") }
    let m = motion(moves, refresh: refresh), l = stats(lag)
    report.put(name, ["cham_sau_chuot": l, "chuyen_dong": m, "man_hinh": motion(screen.changes(since: sent[0].0, in: everything).filter { $0 < end }, refresh: refresh)])
    report.say(name, "cham sau chuot", "giua \(l["median"] ?? "?")  p90 \(l["p90"] ?? "?") ms   \(m["fps"] ?? "?") lan/giay   dung lau nhat \(m["worst_gap"] ?? "?") ms")
}
/// A native scroll view: shows how even scrolling can be with these events on this machine.
final class Stripes: NSView {
    override var isFlipped: Bool { true }
    override func draw(_ r: NSRect) { for i in Int(r.minY / 40)...Int(r.maxY / 40) { (i % 2 == 0 ? NSColor.systemTeal : .systemOrange).setFill(); NSRect(x: 0, y: CGFloat(i) * 40, width: bounds.width, height: 40).fill() } }
}
func nativeScroll() throws {
    showPad(); defer { hidePad() }
    DispatchQueue.main.sync { let v = NSScrollView(frame: pad.bounds); v.documentView = Stripes(frame: NSRect(x: 0, y: 0, width: 600, height: 3000)); padWindow.contentView = v }
    pause(400); try scroll("doi_chung_cuon", in: padFrame())
}
func nativeDrag() throws { showPad(); defer { hidePad() }; let f = padFrame(); try drag("doi_chung_keo_cua_so", window: DispatchQueue.main.sync { padWindow.windowNumber }, from: CGPoint(x: f.midX + 120, y: f.minY + 12), by: CGVector(dx: 300, dy: 60)) }

func testWindow(_ pid: Int32) -> AXUIElement? {
    (ax(axApp(pid), kAXWindowsAttribute) as? [AXUIElement] ?? []).first { axText($0, kAXTitleAttribute) == "gg-uiperf" || axText($0, kAXDocumentAttribute).contains("/gg-uiperf") }
}
func finder() throws {
    let fm = FileManager.default
    try fm.createDirectory(atPath: box + "/dich", withIntermediateDirectories: true); fm.createFile(atPath: box + "/tep-thu.txt", contents: Data("uiperf\n".utf8))
    guard let pid = pids("com.apple.finder").first else { return report.skip("finder", "Finder khong chay") }
    if testWindow(pid) != nil { _ = closeMine(); pause(500) }   // left by an earlier run
    for old in ["/dich/tep-thu.txt"] { try? fm.removeItem(atPath: box + old) }
    var times: [String: [Double]] = [:], mine: Win?
    /// Closes the window of our own test folder and nothing else; false if it is still there.
    func closeMine() -> Bool {
        guard let x = testWindow(pid) else { return true }
        var r = -1; if let b = ax(x, kAXCloseButtonAttribute) { r = Int(AXUIElementPerformAction(b as! AXUIElement, kAXPressAction as CFString).rawValue) }
        let s = now(); while now() < s + 1500 { if testWindow(pid) == nil { return true }; pause(20) }
        if NSWorkspace.shared.frontmostApplication?.processIdentifier == pid, let f = ax(axApp(pid), kAXFocusedWindowAttribute), CFEqual(f, x) { key(13, .maskCommand) }   // Cmd-W
        let q = now(); while now() < q + 1500 { if testWindow(pid) == nil { return true }; pause(20) }
        report.put("finder_dong_loi", ["ma_loi_AX": r]); return false
    }
    for i in 0..<5 {
        let r = try opened("finder_mo_cua_so \(i)", limit: 15000, want: { $0.layer == 0 && $0.pid == pid && $0.frame.width > 200 }) { let t = now(); NSWorkspace.shared.open(URL(fileURLWithPath: box)); return t }
        guard let w = r.window else { break }
        add(&times, r.times); pause(700); mine = w; if i < 4 { guard closeMine() else { break }; pause(500); mine = nil }
    }
    if times.isEmpty { report.skip("finder_mo_cua_so", "khong thay cua so moi") } else { report.timings("finder_mo_cua_so", times) }
    guard let w = mine, let f = frameOf(w.id) else { return report.skip("finder_keo", "khong co cua so Finder de keo") }
    let right = everything.width - f.maxX, dx: CGFloat = 250
    try drag("finder_keo_cua_so", window: w.id, from: CGPoint(x: f.midX, y: f.minY + 8), by: CGVector(dx: dx, dy: 40)); pause(500)
    if right > 60, let g = frameOf(w.id) { try drag("finder_doi_co_cua_so", window: w.id, from: CGPoint(x: g.maxX - 2, y: g.maxY - 2), by: CGVector(dx: min(200, right), dy: 0), resize: true); pause(500) }
    try dragFile(pid); _ = closeMine()
}
func dragFile(_ pid: Int32) throws {
    func item(_ name: String) -> CGPoint? {
        axFind(testWindow(pid) ?? axApp(pid), budget: 5000) { e in
            guard let f = axFrame(e), f.width > 8, f.width < 700, f.height < 200 else { return false }
            return axText(e, "AXFilename") == name || (axText(e, kAXURLAttribute).hasSuffix(name)) || ["AXTextField", "AXImage", "AXStaticText"].contains(axText(e, kAXRoleAttribute)) && (axText(e, kAXValueAttribute) == name || axText(e, kAXTitleAttribute) == name || axText(e, kAXDescriptionAttribute) == name)
        }.first.flatMap(axFrame).map { CGPoint(x: $0.minX + min($0.width / 2, 30), y: $0.midY) }
    }
    let from = box + "/tep-thu.txt", to = box + "/dich/tep-thu.txt"; var out: [String: [Double]] = [:]
    for i in 0..<5 {
        guard let a = item("tep-thu.txt") ?? item("tep-thu"), let b = item("dich") else { if out.isEmpty { report.skip("keo_tha_file", "khong tim thay file trong cua so Finder") }; break }
        try moveTo(a); marker.notice("BEGIN keo_tha_file \(i)"); let before = Set(windows().keys); mouse(.leftMouseDown, a); pause(150); let t0 = now(); var lifted: Double?
        for k in 1...60 { let s = CGFloat(k) / 60; mouse(.leftMouseDragged, CGPoint(x: a.x + (b.x - a.x) * s, y: a.y + (b.y - a.y) * s))
            if lifted == nil, windows().values.contains(where: { !before.contains($0.id) }) { lifted = now() - t0 }; pause(12) }
        pause(250); let up = mouse(.leftMouseUp, b); while now() < up + 6000, !FileManager.default.fileExists(atPath: to) { pause(1) }
        let ok = FileManager.default.fileExists(atPath: to); marker.notice("END keo_tha_file")
        if let l = lifted { add(&out, ["anh_file_nhac_len": l]) }
        if ok { add(&out, ["file_chuyen_xong": now() - up]); pause(500); try? FileManager.default.moveItem(atPath: to, toPath: from) }
        pause(1500); if !ok { if out["file_chuyen_xong"] == nil { report.skip("keo_tha_file", "tha file nhung file khong chuyen") }; break }
    }
    if out["file_chuyen_xong"] != nil { report.timings("keo_tha_file", out) }
}

// ---------------------------------------------------------------- 5. typing, Dock, Spotlight
func typing() throws {
    let id = "com.apple.TextEdit", file = box + "/go-chu.txt"
    guard pids(id).isEmpty, let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: id) else { return report.skip("go_chu", "TextEdit dang mo san") }
    try? FileManager.default.createDirectory(atPath: box, withIntermediateDirectories: true); FileManager.default.createFile(atPath: file, contents: Data())
    NSWorkspace.shared.open([URL(fileURLWithPath: file)], withApplicationAt: url, configuration: NSWorkspace.OpenConfiguration()); defer { NSRunningApplication.runningApplications(withBundleIdentifier: id).forEach { $0.terminate() } }
    let s = now(); var area: AXUIElement?
    while now() < s + 20000, area == nil { area = pids(id).first.flatMap { axFind(axApp($0), budget: 1500) { axText($0, kAXRoleAttribute) == "AXTextArea" }.first }; pause(100) }
    guard let t = area, let f = axFrame(t) else { return report.skip("go_chu", "khong thay o van ban") }
    pause(1200); try click(CGPoint(x: f.midX, y: f.minY + min(60, f.height / 2))); pause(400); var out: [String: [Double]] = [:]
    for _ in 0..<30 {   // the digit 1: no input method changes it
        guard NSWorkspace.shared.frontmostApplication?.bundleIdentifier == id else { throw Aborted(why: "TextEdit khong con o truoc") }
        try guardPointer(); let n = axText(t, kAXValueAttribute).count, t0 = key(18)
        while now() < t0 + 2000, axText(t, kAXValueAttribute).count <= n { pause(1) }
        if axText(t, kAXValueAttribute).count > n { add(&out, ["chu_vao_van_ban": now() - t0]) }
        if let p = screen.settle(since: t0, in: f, quiet: 60, limit: 700) { add(&out, ["hinh_dau_tien": p.first]) }
        pause(60)
    }
    if out.isEmpty { report.skip("go_chu", "chu khong vao duoc") } else { report.timings("go_chu", out) }
    if NSWorkspace.shared.frontmostApplication?.bundleIdentifier == id { key(1, .maskCommand); pause(500) }
}
func dockHover() throws {
    guard screen.working else { return report.skip("dock_re_chuot", "can quyen Screen Recording: \(screen.problem)") }
    let y = everything.height - 30, strip = CGRect(x: 0, y: everything.height - 140, width: everything.width, height: 140), mid = everything.midX
    try moveTo(CGPoint(x: mid, y: everything.midY)); pause(500); let t0 = now(); try moveTo(CGPoint(x: mid - 250, y: y))
    // 250 positions a second, same speed as before. The Dock can only draw as often as the pointer moves, so slower events look like a hitch on a 100 Hz display.
    let begin = now(); var next = begin
    for i in 0..<540 { mouse(.mouseMoved, CGPoint(x: mid - 250 + CGFloat(i) * 500 / 540, y: y)); next += 4; let w = next - now(); if w > 0 { pause(w) } }
    let end = now(), rate = 540000 / (end - begin); report.put("dock_chuot_moi_giay", ["events": rate.rounded()])
    if rate < 1300 / refresh { return report.skip("dock_re_chuot", "chuot phat qua cham (\(Int(rate)) lan/giay), so do khong dung") }
    let c = screen.changes(since: t0, in: strip); try moveTo(CGPoint(x: mid, y: everything.midY))
    let d = UserDefaults(suiteName: "com.apple.dock"); report.put("dock_cai_dat", ["magnification": d?.bool(forKey: "magnification") ?? false, "tilesize": d?.double(forKey: "tilesize") ?? 0, "largesize": d?.double(forKey: "largesize") ?? 0])
    if c.count < 6 { report.skip("dock_re_chuot", "Dock gan nhu khong doi hinh khi re chuot (\(c.count) hinh)") } else { showMotion("dock_re_chuot", [], c.filter { $0 < end }) }
}
func spotlight() throws {
    var out: [String: [Double]] = [:]
    for i in 0..<6 {
        try guardPointer(); let r = try opened("spotlight \(i)", limit: 4000, want: { $0.frame.width > 300 && $0.layer > 0 }) { key(49, .maskCommand) }
        guard let w = r.window else { break }
        add(&out, r.times); pause(300); key(escape); if waitGone(w.id, limit: 1000) == nil { key(escape); _ = waitGone(w.id, limit: 1000) }; pause(500)
    }
    if out.isEmpty { report.skip("spotlight", "Cmd-Space khong mo Spotlight") } else { report.timings("spotlight", out) }
}
