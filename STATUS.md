# STATUS — Xiaomi SM8250 kernel bringup (pipa-t-oss drop)

Living document. Read this first in a new session. See `notes/` for details.

## Notes map

- `README.md` - the task, its requirements, and the rules (import convention, driver sourcing).
- `STATUS.md` - this file: goal, key refs, progress, decisions, next step.
- `notes/analysis.md` - base kernel + OEM drop + delta structure; device list (appendix).
- `notes/config.md` - pipa config delta and fragment classification; `notes/data/` raw delta.
- `notes/device-tree.md` - overlayed-DT design, include mechanism, per-board replication (appendix).
- `notes/drivers.md` - techpack import pattern, clang-22 compat patterns, slice status, touch
  subsystem status + the 9-board drop gap, remaining slices; initial delta triage (appendix).
- `notes/build.md` - inline kernel build commands (toolchain, config merge, targets).
- `tools/import_dt.py` - the DT import tool used for the 12 boards.

## Goal

New kernel tree = **LineageOS `android_kernel_qcom_sm8250` base** + the hardware-enablement
delta from Xiaomi's `pipa-t-oss` OEM drop, curated to LineageOS style
(config fragments, overlayed device trees, `techpack/xiaomi-sm8250`, preprocessor-guarded
additions-only edits). All **13 Xiaomi SM8250 devices** in the drop are in scope
(see `notes/analysis.md`), not just pipa.

## Key refs (all reachable from the android-4.19 main repo / any worktree)

- Base branch: `losqckona/lineage-20` @ `a9d9833cb512` (CAF `LA.UM.9.12.c25-05200-SMxx50.QSSI13c28.0`)
- Kernel OEM drop: tag `pipa-t-oss-drop` -> `77dc8e2290f3` (branch `micode/pipa-t-oss`)
  - parent (public CAF base of the drop): `743002c163e5` (`LA.UM.9.12.r1-13300-SMxx50.QSSI12.0-1`)
  - OEM delta = `git diff 743002c163e5 77dc8e2290f3` (2544 files: 1864 A, 590 M, 87 D, 3 R)
  - drop defconfig: `arch/arm64/configs/vendor/pipa_user_defconfig` (821 lines)
- Vendor-DT OEM drop: tag `pipa-t-oss-dts-drop` -> `623dd5bf821e` (branch `dts/vendor/pipa-t-oss`)
  - single commit, 4456 files. Real DT content under `qcom/`; the `xiaomi/` dir is only
    symlinks into `../qcom/` (an existing-project artifact, NOT part of raw Xiaomi layout).
- Working worktree: `/android/common/kernel/xiaomi/sm8250-pipa`, branch `pipa/bringup`
  (based on `losqckona/lineage-20`).
- Main repo (worktree source): `/mnt/zpool/nvme-0/workspace/linux-kernel/android-4.19`

## Toolchains (from AOSP tree `/android/LineageOS/24`)

- Base build: `prebuilts/clang/host/linux-x86/clang-r584948b/` (clang 22.0.1), `LLVM=1 LLVM_IAS=1`
- OEM drop build (if ever needed): `prebuilts/clang/kernel/linux-x86/clang-r416183b/`

## Hard rules (from task README)

- Commit EVERY change (kernel worktree AND this bringup repo).
- Do NOT start an AOSP build. Inline kernel build IS allowed.
- Nothing in this bringup repo may be mentioned in / imported into the kernel repo.
- Confused? Save a note, skip, ask user at the end. Correctness > completeness.
- `vendor/kona-perf_defconfig` must NOT be modified; additions go in fragments.
- Overlayed DTs at `arch/arm64/boot/dts/vendor/qcom/xiaomi` (follow `kernel-making-overlayed-dts`).
- New drivers -> `techpack/xiaomi-sm8250` (mirror kernel dir layout inside).
- Imported C: clang-format with kernel-root `.clang-format`, in the SAME commit as import.
- Imported code modifications guarded by preprocessor; `git diff` should show additions only.
- Skip kernel-rebasing's "Prove the drop" step (build+boot raw OEM drop).

## Progress

- [x] Skills loaded.
- [x] Worktree `sm8250-pipa` created on `pipa/bringup` from `losqckona/lineage-20`.
- [x] Provenance tags created (`pipa-t-oss-drop`, `pipa-t-oss-dts-drop`).
- [x] Drop/base/delta structure analyzed (see `notes/analysis.md`, `notes/drivers.md`).
- [x] Handover notes written.
- [x] Base build VERIFIED: `vendor/kona-perf_defconfig` generates (ARCH_KONA=y, DT overlay
      mode on); `dtbs` builds 85 blobs exit 0; core C objects compile with clang 22. (Note:
      defconfig target needs the `vendor/` prefix; do NOT pass `-k 0` to kernel make.)
- [x] COMMITTED `drivers: platform: xiaomi: Add SM8250 board selection Kconfig` (13 boards).
- [x] COMMITTED `arm64: configs: xiaomi: Add sm8250-common and pipa fragments`.
      Merge verified: board select works; driver-dependent symbols correctly drop until
      their drivers are imported (expected).
- [x] DT overlay design RESOLVED + include mechanism empirically verified -> `notes/device-tree.md`.
      Key: Xiaomi model = CAF kona.dtb base + per-device dtbo (no device base dtb). Include CAF
      files from qcom/xiaomi/ via `arm64/vendor/qcom/<file>` include-prefix (no `../`, no CAF edits).
      CAF files Xiaomi includes are already in base; only ~5 Xiaomi files/board need importing.
- [x] COMMITTED `arm64: dts: xiaomi: Add overlayed pipa device tree`. pipa is a COMPLETE,
      VERIFIED reference: overlay dtbo builds (exit 0, valid 545KB blob, 1237 fragment refs,
      carries smb5 charger / bq27z561 FG / novatek+himax touch / ktz8866 backlight / aw8697
      haptic / nuvola wireless). Tabs normalized, provenance headers added, dead
      jeita-step-cfg-pipa.dtsi skipped. Makefile gated by CONFIG_MACH_XIAOMI_PIPA (additions-only).
- [x] Replicate the pipa DT pattern for the other 12 boards — DONE. COMMITTED
      `arm64: dts: xiaomi: Add overlayed DTs for the other 12 SM8250 boards` (78 files).
      ALL 13 dtbos build to valid overlay blobs. Fixed two OEM duplicate-property quirks the
      stricter overlay dtc rejects (psyche+munch pm8150b_charger pinctrl set twice; psyche
      &qupv3_se11_i2c partial dup + &qupv3_se15_i2c status dup). Shared subset fragments
      (jeita-step-cfg-k81, umi battery data) live beside the common dtsi. Import tool:
      `tools/import_dt.py` (this repo). Per-board inventory in `notes/device-tree.md`.
- [x] DRIVER PHASE STARTED. techpack/xiaomi-sm8250 established (Kbuild auto-detect, top-level
      Makefile LINUXINCLUDE for its include/{linux,drm} headers, Kconfig wired from techpack/Kconfig).
      5 driver slices landed and BUILDING (whole techpack = 10 objects + pipa dtbo, exit 0):
      * aw8697 haptic (drivers/input/misc) + mmhardware_others dep (drivers/misc)
      * xlogchar (drivers/char) - builds clean
      * xiaomi touch feature (drivers/input/touchscreen/xiaomi) - (void) compat fix
      * drm_notifier_mi (drivers/gpu/drm) - MI DRM blank notifier, gated by MACH_XIAOMI_SM8250
      * nt36532 panel touch (drivers/input/touchscreen/nt36532) - 3 (void) compat fixes
      Commit rule: import+clang-format first commit, clang-22 compat fixes separate. Patterns in
      driver-phase-plan.md (-Wpointer-to-int-cast, -Wstrict-prototypes ()->(void)).
- [ ] Remaining driver slices: touchscreen (himax/novatek/touchfeature - common+pipa), power/
      supply charger (qcom/ MODIFIED base files -> guarded reconcile; per-device maxim_pipa/
      cas_qcom/ti/maxim dirs -> import), keyboard nano_8030_v2, leds aw2015/aw22xxx, other misc.
- [ ] D1 usb_dagu -> repair into base drivers/usb (last, biggest). D2 camera/display -> keep base
      newer CAF, extract per-device bits.
- [ ] Config fragments for the other 12 boards: PORT from mikona (D3), reconcile symbols as their
      drivers land.
- [ ] Full kernel + modules build (Image.gz + all techpack + base).
- [ ] Skill improvements from findings.

## Next immediate step

TOUCH subsystem (see notes/drivers.md "TOUCH subsystem — status" for the full backlog):
- BUILDING (verified per-board): nt36532 (novatek: pipa/apollo/elish/enuma), xiaomi feature,
  drm_notifier_mi, goodix GTx8 (thyme/umi gt9889), fts_521 (ST I2C: cas/cmi/umi/thyme), fts_spi
  (ST SPI: psyche), focaltech_spi (alioth). Base uapi BTN_INFO added (guarded).
- focaltech_touch (lmi) + focaltech_3658u (munch) DONE (3658u clean; touch needed FTS_FOD + 70
  snprintf sizeof + 1 strlcpy fixes). Base uapi BTN_INFO added (guarded).
- hxchipset (dagu) DONE (repaired CRLF + '+'-Kconfig, 2 (void) fixes). TOUCH SUBSYSTEM COMPLETE:
  all 13 boards' panel drivers imported + building per-board (nt36532, goodix, fts_521, fts_spi,
  focaltech_spi/_touch/_3658u, hxchipset + xiaomi feature + drm_notifier).
- KEY: SUPPORT_NEW_GAME_MODE is PER-BOARD (fts_521 needs OFF, nt36532/fts_spi/focaltech need ON) -
  never build all panel drivers together. Board configs (D3) set each board's touch driver + FOD +
  the matching NEW_GAME_MODE.

Then (NEXT BIG STAGE, deferred to a new session per the user): MODIFICATIONS TO EXISTING drivers -
the audio/camera/display/video techpacks and the 590 modified base files. These are Xiaomi's edits
to drivers the base ALREADY has (reconcile + guarded-add, NOT fresh imports). techpack/* are
normally separate companion repos (LineageOS integrates them in-tree; the pipa drop flattens
camera/display/video but NOT audio). AUDIO is the notable gap: it is NOT in the pipa kernel drop at
all - fetch the companion `vendor_qcom_opensource_audio-kernel` (pipa-t-oss). Full method +
per-component plan in notes/drivers.md "STAGE: modifications to EXISTING drivers". Only after that:
D1 usb_dagu repair, charger qcom/ reconcile, then D3 12-board configs, full kernel build, skills.

## Decisions from the user (RESOLVED)

- D1 (usb_dagu, 830-file copied USB subsystem): **REPAIR into base `drivers/usb`** — diff
  usb_dagu vs base drivers/usb, apply only the real device changes as preprocessor-guarded
  additions. Do NOT keep the copy; do NOT import it into techpack.
- D2 (techpack camera/display/video): **KEEP base newer CAF techpacks; extract only per-device
  panel/sensor bits.** User OK to clone the matching CAF techpack repos (camera-kernel,
  display-devicetree/drivers, video, etc.) and diff to isolate Xiaomi's real device changes.
- D3 (config for the other 12 boards): **PORT from the existing mikona project**
  (android_kernel_xiaomi_sm8250 per-device fragments), reconciling symbol names with this
  drop's kernel. Tree must stay self-contained.

## Open questions for the user (ask at end)

- (all three resolved above; add new ones here as they arise)
