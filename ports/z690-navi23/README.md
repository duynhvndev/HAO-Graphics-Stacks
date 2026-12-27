# Z690 / i7-12700K / RX 6600 (Navi 23, 1002:73ff) port

Local work for macOS 27.2.1 (26B131) on an ASUS Z690 board, based on `ports/z790-navi21` and the
HAO-X299 tools. Golden Gate boots from USB OpenCore; every system change is a new APFS snapshot.

| Folder | Content |
|---|---|
| `firstboot/` | Only files that are new or differ from `../z790-navi21/firstboot` |
| `snapshot/` | EFI reference and target makers, overlay builder, offline snapshot tool (check, deploy, rollback) |
| `steps/` | Install steps 1-16 and their undo scripts, in the order they were used |
| `renderbox/` | `share-panel.patch`: adds the Share panel and AirDrop window to the RenderBox helper |
| `tools/` | Navi 23 sync, OpenCL, EFI, partition and check tools |
| `tests/`, `ui-perf/` | Graphics and CPU tests, UI timing tool |

`renderbox/share-panel.patch` applies to the source that `tools/stage_amd_family_renderbox.py --variant navi23-73ff
--profile status` stages from HAO-X299 c33adbe.

State on 2026-12-27: snapshots up to step 15 were booted. Step 16 (AirDrop receive, Share panel) is built and
checked on the host only, not booted yet.

**Do not run these scripts on another machine.** They are tied to one disk layout. Disk and snapshot UUIDs were
replaced by `@NAME@`, so scripts that check a UUID stop until real values are filled in. Apple files, EFI configs,
serials and built binaries are not included.

Related branches named `z690-navi23`: the runtime patches in the `hao-runtime` fork and the image target in the
`hao` fork.
