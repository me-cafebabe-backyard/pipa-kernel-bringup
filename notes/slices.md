# OEM delta slice triage (kernel drop 743002c163e5 -> 77dc8e2290f3)

Delta = 2544 files: 1864 Added, 590 Modified, 87 Deleted, 3 Renamed.
Raw name-status list saved at `/t/pipa_delta_namestatus.txt` (regenerate with the git diff above).
This is a WORKSHEET: fill decisions as slices are processed. Decision = CARRY / REWRITE / DROP.

## Method (kernel-rebasing "read one slice at a time")

- A slice = one component as paths name it (one driver dir, one DT+its dtsi, one fragment).
- Decide from the file list first, not the hunks. Use subagents for big diffs (return
  decision + 1 line why, never the diff). This session lands commits in order on one tree.
- Added (A) files -> new drivers -> `techpack/xiaomi-sm8250/<kernel-path>` (clang-formatted).
- Modified (M) base files -> preprocessor-guarded, additions-only edits in place.
- Deleted (D) base files -> usually Xiaomi replaced a CAF driver; prefer base + guard, or
  drop the CAF file only if truly unused (record it).

## Big all-ADDITION dirs — mostly NOT device delta

| dir | files | verdict | why |
|-----|-------|---------|-----|
| techpack/camera | 386 A | DROP wholesale / extract device bits only | base already has NEWER CAF camera techpack (393 files). Xiaomi's are the old CAF + sensor/DT additions. Importing wholesale = downgrade. Extract only pipa-family sensor drivers if the base lacks them. |
| techpack/display | 289 A | DROP wholesale / extract panel bits | same: base has newer CAF display (278). Panels usually live in DT + display driver; extract per-device panel only. |
| techpack/video | 52 A | DROP (base newer) | SoC video, not device delta. |
| drivers/usb_dagu | 830 A | DECISION NEEDED (see Q2) | A COPIED usb subsystem (ODM "dagu"). Config selects `USB_DAGU=y`, `USB_PD_POLICY_DAGU=y`, so the drop USES it instead of stock `drivers/usb`. kernel-rebasing says repair copied subsystems (apply real changes to base `drivers/usb`) — but that's an 830-file reverse-engineer. Alternative: import as `techpack/xiaomi-sm8250/drivers/usb_dagu`. |

## Real device-delta candidates (drivers) — CARRY into techpack/xiaomi-sm8250

| dir | files | notes |
|-----|-------|-------|
| drivers/power/supply | 148 A/M | charger (SMB5 per-device), fuel gauge (FG_GEN4), bq2597x charge pump, battery verify (ds28e16), onewire, jeita. Per-device `_PIPA/_DAGU/...` symbols. Core carry. |
| drivers/input/touchscreen | 98 A (+82 D, +renames) | Himax (HX83121 etc), NVT/nt36532, FTS, xiaomi touchfeature. Xiaomi DELETED 82 CAF input files + renamed nt36xxx->nt36532. Carry Xiaomi touch; decide on CAF deletions. |
| drivers/input/misc | 40 | haptics (aw8697), etc. |
| drivers/input/keyboard | 33 | nano_8030_v2 keyboard accessory, gpio keys. |
| drivers/leds | 5 M | wled/led tweaks. |
| drivers/misc | 11 | xiaomi misc (hwconf manager?). |

## Modified base files (guarded-edit candidates) — judge per slice

drivers/usb 157M (tied to usb_dagu decision), include/linux 40M, drivers/staging 25M
(erofs version churn — base likely newer; verify), drivers/gpu 25M, fs/f2fs 22M
(compression feature — base may have it), drivers/soc 19M, kernel/sched 14M,
arch/arm64 13M, security/selinux 8M, net/ipv4 10M, fs/fuse 6M, lib/lz4 4M, fs/pstore 4M.
Many of these are Xiaomi backports/tweaks already present (newer) in the LineageOS base ->
verify each against base before carrying; most will be DROP or minimal guarded add.

## Drop candidates — VERIFY against the DT, do NOT judge by name (user correction)

Method (corrected): default to BLIND IMPORT first, then fix/prune later. Never drop a driver
or feature just because its name looks unused. KEEP a driver whenever it is actually used in
ANY way AND relates to hardware enablement. "Used" is not limited to the device tree - the DT
is one example; also count config selection, userspace/sysfs/DT-node references, another driver
calling into it, etc. Importing something unused is cheap and reversible; wrongly dropping
something the device needs is a correctness bug. So: import the drop's drivers, then reconcile.

- CAF/XR-ish features (WIL6210, MSM_11AD, WIGIG, XR_SMRTVWR, MEMORY_HOTPLUG, NVM_PBLK,
  APPARMOR, ESOC, HID_PLAYSTATION, USB_SERIAL_*, AQFWD, PINCTRL_SX150X, CH101_I2C, ADS7052,
  ARM_DSU_PMU): Xiaomi's own pipa_user_defconfig disables these, which is evidence, but still
  confirm per board via DT/config before treating any as dropped. Config-level disables live in
  the fragments (done for common/pipa); they are not a reason to skip importing a driver.
- sm7250 bits (monet/picasso/vangogh): the ONE firm exclusion — wrong SoC for this sm8250 tree
  (excluded by SoC, not by a name guess).
- "framework-only optimizations / verbose logging / style-only / debug-only": do NOT pre-drop
  these by category. Import, then judge against the DT/behavior during the fix pass.

## Open decisions -> questions for user (STATUS.md)

- Q1: config source for the 12 non-pipa devices (drop ships only pipa_user_defconfig).
- Q2: usb_dagu — repair into base drivers/usb, or import as techpack/xiaomi-sm8250/drivers/usb_dagu?
- Q3: techpack camera/display — confirm "use base newer CAF, extract only per-device
  panel/sensor" vs "import Xiaomi's version".
