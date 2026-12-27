import AppKit
setvbuf(stdout, nil, _IOLBF, 0)
var signals: [DispatchSourceSignal] = []
let args = CommandLine.arguments, mode = args.count > 1 ? args[1] : "check", folder = args.count > 2 ? args[2] : "/tmp"
func release() { if buttonDown { mouse(.leftMouseUp, cursor()) } }
for s in [SIGINT, SIGTERM] { signal(s, SIG_IGN); let d = DispatchSource.makeSignalSource(signal: s, queue: .global()); d.setEventHandler { release(); try? report.save(folder); print("DUNG theo yeu cau"); exit(130) }; d.resume(); signals.append(d) }

func check(ask: Bool) -> Bool {
    let a = AXIsProcessTrustedWithOptions([kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: ask] as CFDictionary)
    var s = CGPreflightScreenCaptureAccess(); if ask && !s { s = CGRequestScreenCaptureAccess() }
    var v: [Double] = []; for _ in 0..<100 { let t = now(); _ = windows(); v.append(now() - t) }
    print("Accessibility: \(a ? "co" : "CHUA")   Screen Recording: \(s ? "co" : "CHUA")   man chinh \(Int(everything.width))x\(Int(everything.height)) @ \(Int((1000 / refresh).rounded())) Hz   sai so do cua so ~\(String(format: "%.1f", v.sorted()[50])) ms")
    report.put("moi_truong", ["accessibility": a, "screen_recording": s, "refresh_ms": refresh, "window_poll_ms": stats(v), "width": everything.width, "height": everything.height, "os": ProcessInfo.processInfo.operatingSystemVersionString])
    return a
}
func all() {
    let steps: [(String, () throws -> Void)] = [
        ("doi chung", { try nativeClick(); nativeMotion(); try nativeDrag(); try nativeScroll() }),
        ("control center", { if let p = controlCenterIcon() { try popover("control_center", at: p, times: 11) } else { report.skip("control_center", "khong tim thay icon") } }),
        ("menu Apple", { try popover("menu_apple", at: CGPoint(x: 22, y: 12), times: 8) }),
        ("dong ho", { try popover("trung_tam_thong_bao", at: CGPoint(x: everything.width - 40, y: 12), times: 6) }),
        ("spotlight", spotlight), ("dock", dockHover), ("finder", finder),
        ("Calculator", { try launch("com.apple.calculator", "mo_calculator", times: 5) }),
        ("Settings", { try launch("com.apple.systempreferences", "mo_settings", times: 4) }),
        ("Safari", { try launch("com.apple.Safari", "mo_safari", times: 3) }),
        ("muc trong Settings", settingsPanes), ("go chu", typing)]
    let only = args.count > 3 ? args[3] : ""
    for (n, f) in steps where only.isEmpty || only == n {
        do { try f() } catch let e as Aborted { release(); report.put("dung_som", ["buoc": n, "ly_do": e.why]); print("DUNG: \(e.why)"); return } catch { report.skip(n, "\(error)") }
        try? report.save(folder); pause(500)
    }
}
/// Only repeats Control Center and Settings, so that run.sh can sample the processes meanwhile. No timing is reported.
func load() { guard let p = controlCenterIcon() else { return }; let end = now() + 24000; while now() < end { do { try click(p); pause(900); key(escape); pause(500) } catch { release(); return } } }

NSApplication.shared.setActivationPolicy(.accessory)
Thread { Thread.current.qualityOfService = .userInteractive
    switch mode {
    case "check": exit(!check(ask: args.contains("ask")) ? 3 : CGPreflightScreenCaptureAccess() ? 0 : 4)   // 3: no Accessibility, 4: no Screen Recording
    case "selftest":
        let r = 1000.0 / 75, even = (0..<151).map { Double($0) * r }, late = even.map { $0 >= 100 * r ? $0 + 2 * r : $0 }
        let a = motion(even, refresh: r), b = motion(late, refresh: r), s = stats([900, 100, 300, 200])
        let ok = a["hitch_ms_per_s"] as? Double == 0 && a["fps"] as? Double == 75 && b["worst_gap"] as? Double == 40 && abs((b["hitch_ms_per_s"] as! Double) - 13.2) < 0.2 && s["first"] as? Double == 900 && s["max"] as? Double == 900
        print(ok ? "selftest ok" : "selftest FAIL \(a) \(b) \(s)"); exit(ok ? 0 : 1)
    case "motion": _ = check(ask: false); nativeMotion()
    case "load": load()
    case "all":
        guard check(ask: true) else { print("Can bat Accessibility cho Terminal."); exit(3) }
        screen.start(); report.put("ghi_hinh", screen.working ? "ok" : screen.problem); if !screen.working { print("Khong ghi duoc man hinh (\(screen.problem)); van do bang cua so.") }
        all()
    default: print("uiperf check|motion|load|all THU_MUC"); exit(2)
    }
    try? report.save(folder); exit(0)
}.start()
NSApp.run()
