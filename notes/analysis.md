# Findings — pipa-t-oss drop, LineageOS base, and the delta

## Base kernel (losqckona/lineage-20)

- CAF SM8250 (`kona`) tree, tag `LA.UM.9.12.c25-05200-SMxx50.QSSI13c28.0` merged in.
- Already contains the SoC techpacks as REAL in-tree files (not separate repos):
  `techpack/{audio,camera,camera-bengal,data,display,video,stub}` and `drivers/usb`.
- `arch/arm64/configs/vendor/kona-perf_defconfig` (729 lines) is the board base defconfig.
- `.clang-format` exists at repo root (use it for imported C).
- DT: `arch/arm64/boot/dts/vendor/qcom/` holds real CAF kona DTs (`kona.dts`, `kona.dtsi`,
  `kona-v2*.dtsi`, `Makefile`, ...). No `xiaomi/` subdir yet — we create it.
  `arch/arm64/boot/dts/vendor/qcom/Makefile` gates kona boards with `CONFIG_ARCH_KONA`
  and `CONFIG_BUILD_ARM64_DT_OVERLAY`; dtbo->base map via `<name>.dtbo-base := kona.dtb ...`.
- `drivers/platform/xiaomi/` does NOT exist in the base; base `drivers/platform/Kconfig`
  sources x86/mips/goldfish/chrome/mellanox/msm (no xiaomi). We add it.
- Base dts Makefile logic: if `arch/arm64/boot/dts/vendor/Makefile` exists it is used as the
  single vendor subdir; otherwise upstream per-vendor subdirs are built. The vendor/qcom
  Makefile is what lists kona dtbs/dtbos.

## OEM kernel drop (pipa-t-oss, commit 77dc8e2290f3)

- Based on CAF `LA.UM.9.12.r1-13300-SMxx50.QSSI12.0-1` (older than LineageOS base).
- Xiaomi delta is the single import commit; `git diff <parent> <import>` = the delta.
- Delta size 2544 files. Big all-ADDITION dirs (Xiaomi re-added CAF techpacks that live in
  separate repos on the CAF parent, so they show as pure adds here):
  - `drivers/usb_dagu` 830 A  -> a COPIED usb subsystem (ODM "dagu"). kernel-rebasing says
    repair/drop copied subsystems; prefer base `drivers/usb`. Investigate what pipa truly needs.
  - `techpack/camera` 386 A, `techpack/display` 289 A, `techpack/video` 52 -> base already has
    NEWER CAF versions. Do NOT import wholesale; only extract device-specific bits (sensors,
    panels) if needed. Separating Xiaomi's real edits needs a diff vs the matching CAF techpack.
  - `drivers/input` 173, `drivers/usb` 161, `drivers/power` 154 -> mixed; hold real device
    drivers (touchscreen, charger/fuel-gauge). These are the prime carry candidates.
- Config: drop adds `vendor/pipa_user_defconfig` (821 lines) and only ONE change to
  `vendor/kona-perf_defconfig`: `CONFIG_MODULE_SIG_FORCE` y -> "is not set".
  pipa config delta vs kona-perf (same CAF base) captured in `notes/config.md`.

## OEM vendor-DT drop (dts/vendor/pipa-t-oss, commit 623dd5bf821e)

- 13 Xiaomi SM8250 device DTs live under `qcom/`:
  alioth, apollo, cas, cmi, dagu, elish, enuma, lmi, munch, pipa, psyche, thyme, umi.
  Each has `<dev>-sm8250.dtsi` (base, e.g. pipa = 4172 lines) + `<dev>-sm8250-overlay.dts`.
  Plus shared/derived: `<dev>-pinctrl.dtsi`, `<dev>-audio-overlay.dtsi`,
  `<dev>-sm8250-camera-board.dtsi`, `<dev>-sm8250-camera-sensor-mtp.dtsi`,
  `fg-gen4-batterydata-*`, `jeita-step-cfg-*`, `xiaomi-sm8250-common.dtsi`.
- sm7250 devices (monet, picasso, vangogh) are in the drop too but are NOT sm8250 -> exclude.
- The repo's `xiaomi/` dir = symlinks into `../qcom/` (existing-project convenience), and it
  also lists the same 13 sm8250 devices. Confirms device set.
- pipa DT include chain (top of `qcom/pipa-sm8250.dtsi`):
  `pipa-pinctrl.dtsi`, `xiaomi-sm8250-common.dtsi`, `pipa-audio-overlay.dtsi`,
  `<dt-bindings/phy/qcom,kona-qmp-usb3.h>`; then `&firmware`, `&soc { ... }` overrides.

## Existing project (android_kernel_xiaomi_sm8250 / mikona) — style reference

- Config fragments: `arch/arm64/configs/vendor/xiaomi/sm8250-common.config` (shared) +
  `<device>.config` (sets `CONFIG_MACH_XIAOMI_<DEVICE>=y`). Merged by LineageOS
  `vendor/lineage/build/tasks/kernel.mk` via `scripts/kconfig/merge_config.sh`, driven by
  BoardConfig `TARGET_KERNEL_CONFIG := kona-perf_defconfig xiaomi/sm8250-common.config xiaomi/<dev>.config`.
  (AndroidKernel.mk in-tree is UNUSED per user.)
- Kconfig `drivers/platform/xiaomi/Kconfig`: `MACH_XIAOMI` (dep ARCH_QCOM) <- `MACH_XIAOMI_SM8250`
  (select MACH_XIAOMI) <- `menu "Xiaomi board selection"` with per-device `MACH_XIAOMI_<DEV>`
  (select MACH_XIAOMI_SM8250). Sourced from `drivers/platform/Kconfig`.
- Existing DTs are FLAT under `arch/arm64/boot/dts/vendor/qcom/` (we do overlayed instead,
  per task). DT Makefile gated by `CONFIG_MACH_XIAOMI` + `CONFIG_MACH_XIAOMI_SM8250`
  (builds ALL xiaomi sm8250 dtbos at once — not per-device). We prefer per-device CONFIG_MACH_*
  gating per kernel-making-overlayed-dts ("build only the device this config selects").

## Layering model (kernel-rebasing)

base ACK/CAF (lineage-20) <- SoC techpacks (already in base) <- Xiaomi device delta (curate).
We replay only still-useful Xiaomi device slices onto the LineageOS base.


---

# Appendix: devices in scope (from devices.md)

# Devices in scope (Xiaomi SM8250, from pipa-t-oss drop)

All 13 are to be imported (user directive: every xiaomi sm8250 device in the pipa drop).

| codename | CONFIG_MACH_XIAOMI_* | market name(s) | class |
|----------|----------------------|----------------|-------|
| alioth | ALIOTH | Redmi K40 / POCO F3 / Mi 11X | phone |
| apollo | APOLLO | Mi 10T / Mi 10T Pro / Redmi K30S Ultra | phone |
| cas | CAS | Mi 10 Ultra | phone |
| cmi | CMI | Mi 10 Pro | phone |
| dagu | DAGU | Xiaomi Pad 5 Pro 12.4 | tablet |
| elish | ELISH | Xiaomi Pad 5 Pro Wi-Fi | tablet |
| enuma | ENUMA | Xiaomi Pad 5 Pro 5G | tablet |
| lmi | LMI | Redmi K30 Pro / POCO F2 Pro | phone |
| munch | MUNCH | Redmi K40S / POCO F4 | phone |
| pipa | PIPA | Xiaomi Pad 6 | tablet |
| psyche | PSYCHE | Xiaomi 12X | phone |
| thyme | THYME | Mi 10S | phone |
| umi | UMI | Mi 10 | phone |

Market names for alioth..umi confirmed from the existing project's
`drivers/platform/xiaomi/Kconfig`. pipa = Xiaomi Pad 6 (Snapdragon 870 = SM8250-AC).

## Excluded (present in drop but not SM8250)

- monet, picasso, vangogh = SM7250 devices -> out of scope for this sm8250 tree.

## Per-device DT files available in the vendor-DT drop (qcom/)

For each `<dev>`: `<dev>-sm8250.dtsi`, `<dev>-sm8250-overlay.dts`, `<dev>-pinctrl.dtsi`.
Most also have `<dev>-audio-overlay.dtsi`, `<dev>-sm8250-camera-board.dtsi`,
`<dev>-sm8250-camera-sensor-mtp.dtsi`, and battery/charger dtsi
(`fg-gen4-batterydata-*`, `jeita-step-cfg-*`). Shared: `xiaomi-sm8250-common.dtsi`.
Exact per-device file inventory to be enumerated when building the overlay tree.
