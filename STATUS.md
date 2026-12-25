# STATUS — Xiaomi SM8250 kernel bringup (pipa-t-oss drop)

Living document. Read this first in a new session. See `notes/` for details.

## Notes map

- `README.md` - the task, its requirements, and the rules (import convention, driver sourcing).
- `STATUS.md` - this file: goal, key refs, progress, decisions, next step.
- `notes/analysis.md` - base kernel + OEM drop + delta structure; device list (appendix).
- `notes/config.md` - pipa config delta and fragment classification; `notes/data/` raw delta.
- `notes/device-tree.md` - overlayed-DT design, include mechanism, per-board replication (appendix).
- `notes/drivers.md` - techpack import pattern, clang-22 compat patterns, slice status, touch
  subsystem status + the 9-board drop gap, session-2 non-touch slices (landed + verified skips +
  gaps), remaining slices; initial delta triage (appendix).
- `notes/audio.md` - AUDIO mod-stage plan: companion sources fetched, board->PA map, Xiaomi
  build gating to convert, 66-file M reconcile list, slice order, mikona as reference.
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
- [x] TOUCH SUBSYSTEM COMPLETE (all 13 boards' panel drivers, see notes/drivers.md).
- [x] SESSION 2: every remaining ADDED non-touch driver landed + building EXCEPT the charger
      per-device dirs: nanosic v1+v2, xiaomi_keyboard, aw86927, leds aw2015/aw22xxx
      (+led-class.c guarded base edit), ktz8866/dualktz8866, airoha, misc five (perf_helper,
      spi-xiaomi-tp, gpio-testing-mode, drv8846+akm09970 w/ uapi headers), fragmention,
      mi-reclaim, msm_geni_serial_elish (+base serial wiring commit). Verified skips and new
      gaps (goodix fingerprint, aw882xx smartpa) documented in notes/drivers.md session-2
      sections. Whole techpack + base edits + pipa dtbo verified with a fresh merged config.
- [x] SESSION 2b: Q4 serial rework - msm_geni_serial_elish.c was an intermediate-CAF FORK;
      its real delta (FASTBOOT_CMD_CTRL_UART + guarded baud-derived RX stale-wait) reconciled
      into the stock base driver, fork dropped, ELISH is now a bool tweak flag (tablets:
      GENI=y+ELISH=y; pipa.config updated). FINGERPRINT gap closed: all 5 goodix variants +
      fpc_fod imported from munch-s-oss (newest w/ all), drm_notifier.h shim for the drops'
      dangling drm_register_client API, guarded drm_bridge.h base additions - all 6 build
      clean. elish-r-oss fetched. AUDIO companion fetched + delta surveyed (238 files) ->
      notes/audio.md (stage NOT started).
- [ ] CHARGER stage (was "remaining driver slices"; ALL other ADDED-driver imports are DONE):
      the 4 per-device dirs (maxim_pipa/, cas_qcom/, ti/, maxim/) + the power_supply.h/sysfs
      enum reconcile (~105 missing props - dirs do NOT build without it) + qcom/ reconcile
      (per-device full-file forks go INTO base qcom/ as additions). One stage; full board ->
      symbol map + method in notes/drivers.md "Session-2 charger survey".
- [ ] D1 usb_dagu -> repair into base drivers/usb (last, biggest; includes drivers/usb/pd's 4
      added files). D2 camera/display/video -> keep base newer CAF, extract per-device bits.
- [ ] Config fragments for the other 12 boards: PORT from mikona (D3), reconcile symbols as their
      drivers land.
- [ ] Full kernel + modules build (Image.gz + all techpack + base), fresh O= dir.
- [ ] Skill improvements from findings.

## Next immediate step

AUDIO MOD STAGE (plan fully surveyed in notes/audio.md - start there): import the A components
into base techpack/audio (aw882xx for pipa - mikona lacks it; cs35l41{,_k81}; tfa98xx/tfa9874;
elliptic; mius; mmhardware; msm-cirrus-playback; includes), convert Xiaomi's TARGET_PRODUCT
Kbuild gating to CONFIG_MACH_XIAOMI_* (mikona shows the way), then reconcile the 66 M files
(kona.c + msm-pcm-routing-v2.c are the heart; use subagents for the big ones). Sources:
~/android/kernel/module/audio-kernel micode/pipa-t-oss (delta = 8af806ff..a703071d), mikona at
/android/common/kernel/xiaomi/sm8250 as the community reference.

Then (per plan): CAMERA/DISPLAY/VIDEO mod stages (display lands the dsi_bridge_interface_enable
impl the goodix FOD drivers call + drm_internal_mi.h), the remaining 590 M base-file triage
(millet in freezer/binder/ptrace, mm/vmscan.c mi_reclaim user), D1 usb_dagu repair (+ the 4
drivers/usb/pd A files), CHARGER stage (4 dirs + power_supply.h/sysfs enum reconcile + qcom/
reconcile as ONE stage - survey done, see notes/drivers.md), D3 12-board configs (incl. lmi:
AW2015/DRV8846/AKM09970; munch: AW22XXX/GPIO_TESTING + MACH gating for aw86927; dagu:
NANO_8030/DUALKTZ8866; elish/enuma: XIAOMI_KEYBOARD+GOODIX_TA; apollo: spi-xiaomi-tp automatic
via NT36532; one goodix fp variant per board), full kernel build (fresh O=, incl. `modules` for
fragmentize + audio), skills.
- Build gotcha: fragment symbols inert at merge time need a merge_config RE-RUN after their
  driver's Kconfig lands (olddefconfig alone won't re-add them).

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

- (all resolved so far; add new ones here as they arise)

## Decisions from the user (session 2, RESOLVED)

- Q4 (elish serial): **Separate the device delta from the copied driver, apply it to the stock
  driver, drop msm_geni_serial_elish.c.** DONE: FASTBOOT_CMD_CTRL_UART feature + the guarded
  baud-derived RX stale-wait carried into base msm_geni_serial.c (ELISH is now a bool tweak
  flag; tablets set GENI=y + ELISH=y). Details in notes/drivers.md.
- Q5 (goodix fingerprint, 11 boards): **Pull from the latest Xiaomi sm8250 drop branch that has
  it** (not necessarily each board's own branch - newest wins).
- Q6 (aw22xxx, munch config-only evidence): fine to keep.
- Q7: elish-r-oss FETCHED into the kernel repo (micode/elish-r-oss).
- Audio PA (aw882xx smartpa gap): drivers might belong to **techpack/audio** (base in-tree
  audio techpack), not techpack/xiaomi-sm8250 - check the audio companion drop for them.
