# Driver phase plan (the core hardware-enablement work)

Decisions: D1 repair usb_dagu into base drivers/usb; D2 keep base newer CAF techpacks and
extract per-device bits (may clone matching CAF techpack repos to isolate Xiaomi's delta);
D3 port the 12 boards' config from mikona (reconciled - see below).

## Target layout

- New Xiaomi drivers -> `techpack/xiaomi-sm8250/` mirroring kernel paths
  (`techpack/xiaomi-sm8250/drivers/power/supply/...`, `.../drivers/input/touchscreen/...`).
  Needs its own Kbuild/Kconfig wired into the build (follow an existing techpack, e.g.
  techpack/audio or techpack/video, for the Kbuild/Makefile pattern + how techpack/Kconfig
  sources it). Verify how techpack dirs are pulled into the 4.19 build.
- Edits to base files (drivers/usb, include/linux, etc.) -> preprocessor-guarded,
  additions-only (`#if defined(CONFIG_MACH_XIAOMI_SM8250)` or per-board), git diff shows adds.
- Imported C: clang-format with kernel-root `.clang-format`, in the SAME commit as import.
  Initial import commit = no behavioral change; behavior fixes as separate commits.

## Slice triage (from notes/slices.md; process one slice per commit)

CARRY into techpack/xiaomi-sm8250 (device-specific Xiaomi drivers):
- drivers/power/supply (148): per-board charger (QPNP_SMB5_<DEV>), fuel gauge
  (QPNP_FG_GEN4_<DEV>, BQ27Z561), charge pump (BQ2597X_<DEV>), batt verify (ds28e16),
  onewire, jeita, fuda/nuvola wireless. THE core carry. Config references these heavily.
- drivers/input/touchscreen (98 A, 82 D, renames): himax, novatek/nt36xxx, focaltech,
  xiaomi touchfeature. Xiaomi DELETED 82 CAF input files + renamed nt36xxx->nt36532 -
  decide per file (prefer base + guarded add; only drop a CAF file if truly replaced).
- drivers/input/misc (40): aw8697 haptic, hall, us-proximity.
- drivers/input/keyboard (33): nano_8030_v2 keyboard accessory, gpio-keys.
- drivers/leds (5 M), drivers/misc (11): xiaomi misc (hwconf manager, xlogchar).

REPAIR into base (D1): drivers/usb_dagu (830 A) + drivers/usb (157 M) - diff usb_dagu vs
base drivers/usb, apply only real device changes as guarded additions to base drivers/usb.
Big reverse-engineer; do last, one sub-slice at a time.

KEEP BASE / EXTRACT per-device (D2): techpack/camera (386), display (289), video (52) -
base has NEWER CAF. Clone matching CAF techpack repos at the drop's tag to diff Xiaomi's real
delta; carry only per-device panel/sensor nodes (mostly DT, already in the overlay dtbos) and
any driver the base lacks. Do NOT import wholesale.

VERIFY-then-mostly-DROP (base likely newer): drivers/staging/erofs (27 A, renames),
fs/f2fs (22 M), include/linux (40 M), drivers/gpu (25 M), drivers/soc (19 M), kernel/sched
(14 M), net/*, security/selinux (8 M), fs/fuse, lib/lz4, fs/pstore. These are Xiaomi
backports/tweaks; check each against base before carrying - most DROP or minimal guarded add.

DROP (kernel-rebasing "leave out"): CAF/XR features not on these boards, framework-only
optimizations, verbose logging, style-only churn, debug-only, sm7250 (monet/picasso/vangogh).

## Config reconciliation (D3) - do WITH the driver import

Our `sm8250-common.config` (from the pipa drop) DIFFERS from mikona's. mikona's per-device
`<dev>.config` assume mikona's common, so do NOT copy verbatim. For each of the 12 boards:
- Start from mikona `<dev>.config` (community-vetted device hardware list).
- Remove anything already in our sm8250-common.config (e.g. TOUCHSCREEN_XIAOMI_TOUCHFEATURE).
- Keep CONFIG_MACH_XIAOMI_<DEV>=y + device-specific hardware (touch panel, charger/FG,
  fingerprint, haptic, camera-techpack select).
- Reconcile symbol names to the pipa-drop kernel (e.g. mikona dagu uses
  TOUCHSCREEN_NT36523_HOSTDL_SPI; the pipa drop uses NT36532 - verify against the imported
  driver's Kconfig). Symbols stay inert (dropped by olddefconfig) until their driver lands.
- pipa.config is already done from the drop and is the reference for style/content.

## Order of work

1. Establish techpack/xiaomi-sm8250 (Kbuild/Kconfig wired) with ONE clear driver slice
   (suggest drivers/power/supply charger/FG) as the reference, clang-formatted, building.
2. Replicate for the other carry slices; reconcile each board's config as its drivers land.
3. D2 techpack extraction (clone CAF techpack repos, diff, carry per-device bits).
4. D1 usb_dagu repair into base drivers/usb (last, biggest, sub-slice by sub-slice).
5. Full kernel + modules build; then the optional overlay-matches-drop DT verification.
