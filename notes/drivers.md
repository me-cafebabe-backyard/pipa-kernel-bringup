# Driver phase plan (the core hardware-enablement work)

## CONFIRMED techpack import pattern (aw8697_haptic + mmhardware is the landed reference)

COMMIT RULE (per user, in README.md): for every added driver, the FIRST commit
= import + clang-format together (copyright/attribution headers left untouched
- clang-format preserves them, verified), with NO code changes. Code changes,
INCLUDING build/toolchain-compat fixes, go in LATER separate commits.
Landed: `techpack: xiaomi-sm8250: Add techpack and import aw8697 haptic`
(techpack wiring + aw8697_haptic + mmhardware_others.c/.h, imported+formatted)
then `...: aw8697: Fix pointer-to-int cast for clang` (the build fix, separate).

Confirmed mechanics (reuse for every driver slice):
- Driver dirs go at `techpack/xiaomi-sm8250/drivers/<subsys>/<...>` mirroring the
  kernel path. The leaf keeps its own imported `Kconfig` + `Makefile`.
- `techpack/Kbuild` auto-globs `techpack/*/` into obj-y, so the new dir is picked
  up automatically. `techpack/xiaomi-sm8250/Makefile` descends with
  `obj-$(CONFIG_<driver>) += drivers/<...>/<leaf>/` (MULTI-LEVEL obj-y descent
  WORKS - kbuild compiles the leaf; no intermediate Makefiles needed).
- `techpack/xiaomi-sm8250/Kconfig` does `source "techpack/xiaomi-sm8250/drivers/<...>/<leaf>/Kconfig"`;
  `techpack/Kconfig` sources `techpack/xiaomi-sm8250/Kconfig` (additions-only).
- Headers the drivers include as `<linux/foo.h>` are mirrored under
  `techpack/xiaomi-sm8250/include/linux/foo.h`. The include path is added in the
  TOP-LEVEL Makefile right after the `LINUXINCLUDE :=` block (line ~444):
  `LINUXINCLUDE += -I$(srctree)/techpack/xiaomi-sm8250/include`.
  IMPORTANT: `subdir-ccflags-y`/`LINUXINCLUDE +=` inside the techpack Makefile do
  NOT propagate to the multi-level-descended leaf; only the top-level Makefile
  edit works (same mechanism the msm8937/sdm439 xiaomi techpacks use). It is
  unconditional (CONFIG_* is not loaded until auto.conf at Makefile:638, after
  LINUXINCLUDE at 439); an unused -I is a harmless no-op.
- clang-format: use `prebuilts/clang/host/linux-x86/clang-r584948/bin/clang-format`
  (the r584948b one is NOT executable - packaging quirk; do not chmod prebuilts).
  Run `clang-format -i --style=file <c/h files>` (kernel-root .clang-format).
  Format .c AND .h. Macro backslash continuations survive (get re-aligned).
- Expect clang-22 toolchain-compat errors on these older OEM drivers (OEM built
  with clang-12/r416183b). Fix each as its OWN commit (after the import+format
  commit). Patterns seen so far:
  * `-Wpointer-to-int-cast`: `(int)ptr` + `%d` in a printk -> `ptr` + `%p`
    (aw8697.c). Truncating pointer cast is an error in clang-22.
  * `-Wstrict-prototypes`: a function DEFINITION with an empty `()` parameter
    list -> `(void)` (xiaomi_touch.c get_xiaomi_touch_class/dev; the header
    already declared `(void)`). VERY common on older drivers - expect it in
    nearly every slice. Only the definitions error; match the header.
  Both are non-behavioral; the module builds after the fix.

## Slices landed so far (all building; import+format commit, then compat-fix commit)

- drivers/input/misc/aw8697_haptic (+ drivers/misc/mmhardware_others.c/.h dep) - haptic.
- drivers/char/xlogchar - log char dev (builds clean, no compat fix needed).
- drivers/input/touchscreen/xiaomi - Xiaomi touch feature layer (TOUCHFEATURE +
  NEW_PEN_CONNECT_STRATEGY; common to all boards). Needed the (void) compat fix.
- drivers/gpu/drm/drm_notifier_mi (+ include/drm/drm_notifier_mi.h) - MI DRM blank
  notifier the panel touch drivers register with; gated by CONFIG_MACH_XIAOMI_SM8250;
  builds clean. Part of core drm-y in the drop; base lacks the symbols.
- drivers/input/touchscreen/nt36532 - Novatek panel touch (pipa; NT36532_HOSTDL_SPI +
  SUPPORT_NEW_GAME_MODE). 4 objects. Needed 3 (void) compat fixes. Uses the touch
  feature layer via "../xiaomi/xiaomi_touch.h" (resolves via mirrored layout) and
  drm_notifier_mi via <drm/drm_notifier_mi.h> under CONFIG_DRM_PANEL. NOTE: the
  #elif CONFIG_DRM_MSM branch's <linux/msm_drm_notify.h> is dead (CONFIG_DRM_PANEL=y).

VERIFIED (session 1): whole techpack/xiaomi-sm8250 (10 objects) + pipa dtbo build together, exit 0.
VERIFIED (session 2, non-touch slices): whole techpack + the base serial/led-class edits +
pipa dtbo build together with a freshly merged pipa config, exit 0. (Stale leaf objects from
temporary per-slice configs linger in the O= dir; a final full build should use a fresh O=.)

- Build one slice: `make O=$OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 -j$(nproc) \
  techpack/xiaomi-sm8250/drivers/<...>/<leaf>/` after enabling its CONFIG via the
  board fragment + olddefconfig.
- MAKEFILE OBJ ORDER MATTERS (user rule): built-in init order follows the techpack Makefile
  obj-* order, and some drivers expect state an earlier driver left. Keep INFRA before CONSUMERS.
  Applied order: char (xlogchar) -> gpu/drm (drm_notifier_mi notifier) -> misc (mmhardware_others:
  its module_init creates mm_sysfs_kobj that register_otherkobj_under_mmsysfs needs, called by
  aw8697 probe + touch) -> input/touchscreen/xiaomi (feature layer panels register with) ->
  input/misc/aw8697_haptic -> panel drivers (nt36532, goodix, fts_521). When adding a driver,
  place it after whatever it registers with / calls into.
  Session-2 placements: fragmention (obj-m), mi-reclaim, airoha, tty/serial (elish), keyboard
  (nanosic) sit between misc and input; xiaomi_keyboard after aw8697; leds + video/backlight
  after the panel drivers. nanosic registers with drm_notifier_mi (already before it).

## Slices landed (session 2: the remaining non-touch ADDED drivers)

All from the pipa-t-oss drop unless noted; pattern = import+clang-format commit, compat-fix
commit when needed, per-slice build verification. Board attribution verified via the imported
overlay DTs + the boards' own drop defconfigs (micode remote branches), not names.

- drivers/misc: perf_helper (obj-y in drop; PERF_HELPER symbol typeless/decorative -> kconfig
  warns "config symbol defined without type", kept faithful), BOOTUP_RECLAIM stanza (used via
  #ifdef in perf_helper; sm8250-common already set =y, now live), spi-xiaomi-tp + mirrored
  include/linux/spi-xiaomi-tp.h (binds "xiaomi,spi-for-tp" - apollo's DT; exports
  tmp_hold_ts_xsfer used by nt36672c in OTHER drops; drop's "default y if
  TOUCHSCREEN_NT36xxx_HOSTDL_SPI" is a DEAD symbol - fixed to NT36532, so novatek boards get it),
  gpio-testing-mode (enuma+munch DT "modem,md-testing-mode"; drop defines GPIO_TESTING_MODE
  TWICE and wires the object twice - carried once), drv8846 (lmi "ti,drv8846" pop-up cam motor;
  uapi include/uapi/linux/drv8846.h mirrored as techpack include/linux/drv8846.h), akm09970
  (lmi "akm,akm09970" hall; uapi header mirrored same way). Drop builds drv8846/akm09970 obj-y
  with PROMPTLESS "default n" symbols (lmi's defconfig =y lines are no-ops there); we gave both
  a bool prompt and gate the objects (lmi.config sets them at D3). ALL FIVE BUILD CLEAN.
- drivers/fragmention (fragmentize.c): CAF memory-fragmentation sysfs tool; obj-m in drop, no
  Kconfig - carried as obj-m descent. Builds as module.
- drivers/staging/mi-reclaim: MI_RECLAIM bool "default y" -> built on every board. Local
  mi_reclaim.h != include/linux/mi_reclaim.h (both carried; .c includes the local one). The
  include/linux one serves mm/vmscan.c -> the vmscan guarded edit is a MOD-STAGE item.
- drivers/input/keyboard/nanosic_driver{,_v2}: dagu KEYBOARD_NANO_8030 (v1, per dagu-s-oss
  defconfig), pipa KEYBOARD_NANO_8030_V2 (v2, per pipa_user_defconfig). BOTH bind
  "nanosic,803" at the same i2c addr -> per-board configs must never enable both. ALL nano_*.c/.h
  carry UTF-8 BOMs in the drop (repaired at import, like hxchipset CRLF). Compat fix: implicit-int
  xiaomi_keyboard_init -> int (decl in nano_macro.h + def in nano_driver.c, both variants).
  The drop's "SDK版本记录/release_note.txt" vendor doc dirs stay out (not source).
  v2 registers with drm_notifier_mi (keyboard_drm_notifier_callback).
- drivers/input/misc/xiaomi_keyboard: "xiaomi,keyboard" - elish+enuma DTs (their keyboard
  accessory; pipa/dagu defconfigs carry a malformed "# CONFIG_XIAOMI_KEYBOARD=y" comment = not
  set). Builds clean.
- drivers/input/misc/aw86927_haptic: munch (DT "awinic,awinic_haptic"; the other boards' aw8697
  nodes use "awinic,aw8697_haptic"). ALL-CRLF in the drop (repaired). Defines the SAME
  INPUT_AW8697_HAPTIC symbol as aw8697_haptic (Kconfig kept unsourced as snapshot). The drop's
  drivers/input/misc/Makefile picks haptic dirs by TARGET_PRODUCT env (poussin->l10a, munch->86927,
  else 8697); our techpack Makefile expresses the munch split via CONFIG_MACH_XIAOMI_MUNCH ifeq.
  Builds clean (no compat fixes needed).
- drivers/leds/leds-aw2015.c (lmi DT "awinic,aw2015_led") + leds-aw22xxx.c (munch defconfig
  LEDS_AW22XXX=y; NO DT node found in the imported munch DT - config-only evidence, imported
  anyway) + include/linux/leds-aw2015.h, leds-aw22xxx{,-reg}.h mirrored. Both build clean.
  BASE EDIT (separate commit): drivers/leds/led-class.c max_brightness_store guarded with
  IS_ENABLED(CONFIG_MACH_XIAOMI_SM8250), #else keeps stock (additions-only diff, verified).
- drivers/video/backlight/ktz8866.c ("ktz,ktz8866": pipa/elish/enuma) + dualktz8866.c
  ("ktz,ktz8866a"+"ktz,ktz8866b": dagu) + platform_data headers mirrored. sm8250-common already
  sets BACKLIGHT_KTZ8866=y (now live; harmless on phones - no node). DUALKTZ8866 -> dagu.config
  at D3. Both build clean.
- drivers/airoha (airoha_gps_driver.c): UART GPS binding "bcm4775" - elish DT active (dagu/pipa
  commented out). Drop Kconfig says "config CONFIG_AIROHA_GPS" (so defconfig CONFIG_AIROHA_GPS=y
  lines never matched; obj-y built it anyway) -> renamed symbol to AIROHA_GPS (kept default y),
  descent gated. pipa.config's line now live. Builds clean.
- drivers/tty/serial: **REWORKED per user (Q4)** - the drop's msm_geni_serial_elish.c is an
  intermediate-CAF-era FORK of msm_geni_serial.c, not a device variant to import. Evidence:
  elish-r-oss ships the same elish file (1-line diff = a copyright line); vs era files
  (alioth-r/umi-q/dagu-s + base), the fork's differences split into CAF drift (uart_error
  reporting machinery, bypass_flow_control, qwork dump, STALE_DELAY loop, WAIT_XFER 150/100 vs
  10000/9000, probe irq blocks - all newer-CAF features the fork predates) and a SMALL real
  delta. Carried into the base driver (commit `serial: msm_geni: Reconcile the drop's elish
  serial variant`, additions-only):
  * FASTBOOT_CMD_CTRL_UART feature ('fastboot oem uart-enable'): earlycon.c flag + serial_core.h
    extern + console_register/unregister/probe guards (drop's own #ifdefs) + Kconfig stanza
    (depends SERIAL_EARLYCON && SERIAL_MSM_GENI_CONSOLE && !CONSOLE_POLL).
  * stop_rx_sequencer RX stale-wait: baud-derived (2*STALE_COUNT*SEC_TO_USEC/cur_baud +
    SYSTEM_DELAY(500)) udelay instead of the fixed ~10ms loop, guarded by
    CONFIG_SERIAL_MSM_GENI_ELISH - now a BOOL tweak flag (depends SERIAL_MSM_GENI), NOT a
    separate driver. Tablets: SERIAL_MSM_GENI=y + ELISH=y (pipa.config updated; other tablet
    fragments follow at D3).
  * Dropped from the fork: verbose CTS/RX debug dump + cts-counter IPC log (base has
    geni_se_dump_dbg_regs), old WAIT_XFER timeouts, and the drop's non-console irq hunks (base
    runtime PM supersedes). NO techpack tty/ dir anymore; NO base Kconfig depends edits needed
    (CONSOLE/HALF_SAMPLING reverted - tablets have GENI=y). HALF_SAMPLING=y resolves via the
    base's duplicate 1st stanza (kona-perf_defconfig sets it; drop-pipa also =y - matches).
  Verified: msm_geni_serial.o + earlycon.o build with ELISH on AND off, clang 22, rc=0.
  (Earlier session-2 approach - importing elish.c into the techpack - was reset/replaced by the
  above; the link-order caveat is moot since the tablets now use the in-tree driver.)
  Both paths build clean: tablet config (ELISH=y) and phone config (GENI=y, FASTBOOT=y).

## Verified skips (session 2) - by DT+config evidence, not names

- mi_gamekey ("xm,gamekey"): no DT node in any of the 13; munch defconfig explicitly not-set;
  absent from all other available defconfigs. (Like ndt_button.)
- us_prox (US_PROXIMITY, "us_prox" platform dev): no DT node, no defconfig enables it.
- xm_power_debug (XM_POWER_DEBUG default n): no DT, no defconfig enables it.
- aw8697_haptic_l10a: drop Makefile gates it on TARGET_PRODUCT=poussin; poussin has NO DT among
  the 13 boards (config.md) -> out of scope.
- drivers/staging/rtmm (RTMM default n) + cam-reclaim (CAM_RECLAIM default n): no defconfig sets
  them, no DT. rtmm.h/millet.h users are kernel-side M files -> revisit at MOD stage if needed.
- drivers/staging/{misysinfofreader,kperfevents}: the drop's staging Kconfig SOURCES them but the
  DIRECTORIES DO NOT EXIST in the drop (only include/dum/*.h headers) - dangling tarball damage;
  nothing to import. (kernel-rebasing "What tarballs often get wrong" case.)
- HWCONF_MANAGER: symbol in drop's arch/arm64/Kconfig (default y) + pipa defconfig, but NO source
  anywhere in the drop (dead symbol). Our sm8250-common.config line stays inert (no Kconfig).

## Gaps found (session 2) - drivers the boards need that NO drop here provides

- GOODIX FINGERPRINT: **RESOLVED (session 2b)** - imported ALL variants from munch-s-oss
  (newest branch carrying them, per the user): goodix/TA (elish/enuma), goodix_fod (cas/cmi/
  umi), goodix_fod_lmi (lmi), goodix_fod_psy (psyche), goodix_fod_thy (thyme) + fpc_fod (umi
  enables FINGERPRINT_FPC_FOD; 1127 lines diverged from base fpr_FingerprintCard copy).
  fpc_tee SKIPPED (no board defconfig enables it; base fpr_FingerprintCard covers the
  plain fpc,fpc1020 TEE binding for alioth/apollo/elish/enuma/munch). All 6 build clean.
  The FOD variants call drm_register_client() from a <drm/drm_notifier.h> NO drop publishes
  (dangling OEM cleanup; idtp9415 wireless charger calls it too!) -> shipped an inline-wrapper
  shim (techpack include/drm/drm_notifier.h -> mi_drm_*). Parent INPUT_FINGERPRINT menuconfig
  defined in the techpack fingerprint/Kconfig (base lacks it). Base include/drm/drm_bridge.h:
  guarded additions (struct mutex lock + is_dsi_drm_bridge members, dsi_bridge_interface_enable
  decl - impl comes with the DISPLAY mod stage; until then fp-enabled configs compile but a
  full vmlinux link would miss it). Board rule: exactly ONE goodix variant per board (same
  "goodix,fingerprint" compatible). apollo has no fetched drop: likely GOODIX_FOD (umi-gen) -
  confirm at D3. munch/alioth defconfigs enable NO goodix symbol despite DT nodes (OEM
  defconfig gap) - D3 must pick (munch: FOD? alioth: FOD?) from mikona/DT evidence.
- AW882XX SMARTPA: **FOUND (session 2b)** - in the AUDIO companion (micode/pipa-t-oss of
  vendor_qcom_opensource_audio-kernel), 26 files under asoc/codecs/aw882xx; import at the
  AUDIO mod stage into base techpack/audio (user: PA drivers belong there). Board PA map +
  full audio plan in notes/audio.md.
- drivers/gpu/drm/drm_internal_mi.h (A in drop, not imported; drm_notifier_mi.c does NOT use it)
  -> belongs to the display-side callers, MOD stage.
- drivers/usb/pd/{policy_engine_dagu.c,policy_engine_munch.c,ps5169.c/h} (A) -> part of the USB
  story (USB_PD_POLICY_DAGU in pipa.config); handle with D1 usb_dagu repair.

## Build-verification gotcha (session 2)

Fragment symbols that were INERT at merge time (driver Kconfig landed later) are NOT re-added by
plain `olddefconfig` - re-run merge_config.sh with the fragments (or scripts/config -e) after new
Kconfig symbols land, else the driver silently stays off in the test .config.

## Driver interdependencies (discovered)

- aw8697_haptic -> `register_otherkobj_under_mmsysfs()` (EXPORT_SYMBOL) from
  `drivers/misc/mmhardware_others.c` (CONFIG_MMHARDWARE_OTHER_DETECTION, already
  =y in sm8250-common.config) + its header mmhardware_others.h. LANDED: both
  aw8697_haptic and mmhardware_others are imported and building.

## power/supply (charger) slice — COMPLEX, do carefully (biggest device slice)

`git diff <parent> <drop> -- drivers/power/supply` shape:
- `qcom/` (46 A + many M): the MAIN charger tree. Xiaomi MODIFIED CAF base files
  here (battery.c, qpnp-smb5.c, qpnp-fg-gen4.c, smb5-lib.c/.h, smb5-reg.h,
  fg-core.h, fg-util.c, pmic-voter.c, step-chg-jeita.c/.h, Kconfig, Makefile) and
  added per-device variants. `QPNP_SMB5_PIPA` / `QPNP_FG_GEN4_PIPA` are defined in
  `qcom/Kconfig`. => The M files are guarded-edit work (like D1): diff Xiaomi's
  qcom/ vs the base NEWER qcom/ and apply only real device changes as guarded
  additions. Do NOT import Xiaomi's qcom/ wholesale (base is newer CAF).
- `maxim_pipa/` (17 A): pipa-specific maxim charger/FG, self-contained dir.
- `cas_qcom/` (28 A): cas-specific, self-contained dir (qpnp-smb5, smb5-lib,
  bq27z561_fg, idtp9415, rx1619, smb1398, step-chg-jeita, ...).
- `ti/` (29 A), `maxim/` (12 A): other vendor charger/FG dirs.
- Also MODIFIED: drivers/power/supply/{Kconfig,Makefile,power_supply_sysfs.c}.

Plan for charger: (1) import the self-contained per-device dirs (maxim_pipa,
cas_qcom, ti, maxim) into techpack/xiaomi-sm8250/drivers/power/supply/<dir>;
(2) for the qcom/ M files, reconcile Xiaomi's changes onto the base newer qcom/
as guarded additions (this is the hard part - the per-device QPNP_SMB5_<DEV>
variants live here). Verify each board's charger CONFIG resolves.

### Session-2 charger survey (DEFERRED as one stage - here is the full map)

BLOCKER found: the 4 per-device dirs use ~105 POWER_SUPPLY_PROP_* symbols that the
BASE include/linux/power_supply.h lacks (list: compare the drop dirs' grep vs base -
regenerate with the same comm/grep). The drop ADDS them to power_supply.h (M, some
under its own #ifdef, e.g. BATTERY_SLAVE_TEMP under CONFIG_BATT_VERIFY_BY_DS28E16_PIPA)
AND to the power_supply_sysfs.c name array (M - the enum/name arrays are positionally
coupled, both must get the same guarded entries in the same order). So the dirs CANNOT
build before the power_supply.h/sysfs reconcile => do dirs + header/sysfs + qcom/
reconcile as ONE charger stage (per STATUS order: after the MOD stage / with the
charger reconcile). Base is NEWER CAF, so insertion contexts differ from the drop's -
reproduce the drop's enum order relative to its neighbors, guarded, mirrored in sysfs.

Drop wiring (for the stage): drivers/power/supply/Kconfig (M) sources the 4 dirs'
Kconfigs + adds `config ARCH_CAS_QCOM tristate "supprort cas qcom"` (OEM typo);
Makefile (M) descends obj-$(CONFIG_ARCH_QCOM) into ti/, maxim/, maxim_pipa/ and
obj-$(CONFIG_ARCH_CAS_QCOM) into cas_qcom/. NOTE dup: SMB1398_CHARGER is defined by
BOTH base qcom/Kconfig (:165) and cas_qcom/Kconfig (the drop lived with the same dup).
ti/ also builds poussin variants (BQ2597X_CHARGE_PUMP_STANDALONE -> *_poussin.o) -
out of scope, stays inert.

Board -> charger symbol map (from each board's OWN drop defconfig; GOLDEN for the
charger stage + D3). "generic" = symbol with no _DEV suffix:
- pipa: QPNP_SMB5_PIPA, QPNP_FG_GEN4_PIPA, FUDA_1665 (qcom/); BQ2597X_CHARGE_PUMP_PIPA,
  DUAL_BQ2597X (ti/); ONEWIRE_GPIO_PIPA, BATT_VERIFY_BY_DS28E16_PIPA (maxim_pipa/); BATT_VERIFY.
- dagu: QPNP_SMB5_DAGU, DUAL_FUEL_GAUGE_BQ27Z561_DAGU (qcom/); BQ2597X_CHARGE_PUMP_DAGU,
  DUAL_BQ2597X (ti/). NO ds28e16/onewire.
- munch: QPNP_SMB5_MUNCH, FUEL_GAUGE_BQ27Z561_MUNCH (qcom/); BQ2597X_CHARGE_PUMP_STANDALONE_MUNCH
  (ti/; pulls ln8000_charger_munch too). BATT_VERIFY=y but no DS28E16.
- psyche: QPNP_SMB5_PSYCHE, FUEL_GAUGE_BQ27Z561_PSYCHE (qcom/); CHARGER_LN8000_PSYCHE (ti/).
- cas: ARCH_CAS_QCOM + the whole cas_qcom/ stack (QPNP_SMB5_CAS, SMB1398_CHARGER, IDT_P9415_CAS,
  RX1619_TRIM_CAS, RX1619_CAS, FUEL_GAUGE_BQ28Z610, CHARGER_BQ25790, WATCHDOG_MAX28200,
  CP_MAX77932). No qcom/ smb5 for cas.
- lmi, alioth: STOCK QPNP_SMB5 + QPNP_FG_GEN4 (base qcom!), generic BQ2597X_CHARGE_PUMP (ti/),
  generic ONEWIRE_GPIO + BATT_VERIFY_BY_DS28E16 (maxim/), BATT_VERIFY.
- umi: stock QPNP_SMB5 + QPNP_FG_GEN4, generic BQ2597X_CHARGE_PUMP, IDT_P9415 + RX1619 +
  RX1619_TRIM + BQ_PUMP_WIRELESS_CHARGE (wireless; qcom/ symbols + ti/ wireless obj), maxim/ auth.
- cmi: stock QPNP_SMB5, FUEL_GAUGE_BQ27Z561 (qcom/), generic BQ2597X_CHARGE_PUMP +
  BQ_PUMP_WIRELESS_CHARGE, IDT_P9415/RX1619/RX1619_TRIM. No maxim auth.
- thyme/enuma/apollo/elish: NO own defconfig available (thyme shares alioth's drop; enuma shares
  elish; elish-r-oss NOT fetched yet). thyme~umi-family (bq27z561?), tablets likely pipa-like -
  fetch elish-r-oss + check thyme in alioth-r-oss at the charger stage / D3.

qcom/ per-device variants are FULL-FILE forks (qpnp-smb5-{pipa,dagu,psyche,munch,poussin}.c,
smb5-lib-*.c, step-chg-jeita-*.c, qpnp-fg-gen4-pipa.c - the 46 A files) including qcom-local
headers ("smb5-lib.h" etc.) => they must sit IN base drivers/power/supply/qcom/ as additions
(techpack placement would need every qcom-local header mirrored; base placement keeps the diff
additions-only: new files + guarded hunks in the M files + Kconfig/Makefile stanzas).

## TOUCH drivers for the other 9 boards - pulled from each board's newest OEM drop

Fetched into android-4.19 (micode remote): alioth-r-oss, lmi-q-oss, munch-s-oss, cas-q-oss,
psyche-r-oss, dagu-s-oss (+ already had cmi-r-oss, umi-q-oss, pipa-t-oss). No dedicated MiCode drop for thyme or enuma: per the user, thyme's
sources are in alioth-r-oss, and enuma's are in elish (elish-r-oss). enuma=novatek (covered by
nt36532); thyme's st+goodix come from alioth-r-oss.

Board -> DT compatible -> driver dir (in that board's drop) -> drop:
- dagu  -> himax,hxcommon   -> touchscreen/hxchipset (16 files, 19k lines; has himax_ic_HX83121) -> dagu-s-oss
- lmi   -> focaltech,focal  -> touchscreen/focaltech_touch (31) -> lmi-q-oss
- alioth-> focaltech,fts    -> touchscreen/focaltech_spi (25) [focaltech_touch matches "focal" not "fts"] -> alioth-r-oss
- munch -> focaltech,fts    -> focaltech_spi OR focaltech_3658u (both match "fts") -> munch-s-oss; CONFIRM via munch defconfig which CONFIG it sets
- cas/cmi/umi/thyme -> st,fts -> st (30) OR fts_521 (30) (both match "st,fts") -> each board's drop; CONFIRM via defconfig
- psyche-> st,spi           -> fts_spi (30) -> psyche-r-oss
- thyme/umi -> goodix,gt9889 -> goodix_driver_gt9886 (12; its of_match has gt9886 AND gt9889 AND gt5863) -> umi-q-oss/cmi-r-oss/psyche-r-oss

Deps for these panel drivers: <drm/drm_notifier_mi.h> (IMPORTED) and "../xiaomi/xiaomi_touch.h"
(IMPORTED, resolves via mirrored layout). Same import pattern as nt36532 (blind import +
clang-format commit, then clang-22 compat-fix commit; expect -Wstrict-prototypes heavily).
Resolve the st/fts_521 and focaltech_spi/3658u ambiguity per board by checking that board's
drop defconfig for which CONFIG_TOUCHSCREEN_* it enables (do this at import time).

Drop quality VERIFIED (sampled every .c/.h + Kconfig): all clean LF with valid Kconfig EXCEPT
hxchipset (dagu-s-oss) which is CRLF throughout AND its Kconfig has 22 literal '+'-prefixed
lines (sloppy OEM cleanup) - hxchipset needs dos2unix + strip leading '+' from Kconfig config
lines before it will parse. File counts: focaltech_spi 18, focaltech_touch 23, focaltech_3658u 18,
st 27, fts_521 27, fts_spi 27, goodix_driver_gt9886 10, hxchipset 16 (19k lines).
NOTE goodix,gt9889 (thyme/umi): umi-q-oss has NO goodix dir; goodix_driver_gt9886 lives in
cmi-r-oss/alioth-r-oss/psyche-r-oss and its of_match covers gt9886+gt9889+gt5863 - confirm the
right source drop for thyme/umi's gt9889 at import time (thyme has no drop of its own).

COMPLICATIONS found when starting the panel-driver imports (plan for these):
- DUPLICATE Kconfig SYMBOLS across touch drivers: TOUCHSCREEN_SUPPORT_NEW_GAME_MODE is defined
  by BOTH nt36532/Kconfig (already imported) and focaltech_spi/Kconfig (and likely st/goodix).
  Sourcing several of them -> "symbol redefined". FIX: when importing 2+ panel drivers, hoist the
  shared symbols into ONE place (e.g. the xiaomi touch-feature Kconfig or a shared touch Kconfig)
  and strip the duplicate `config` stanzas from the per-driver Kconfigs (keep only each driver's
  own unique symbols). Verify with a merge_config + olddefconfig (redefinition warns).
- focaltech_spi has NESTED subdirs (multiple Makefiles: focaltech_test/, firmware dirs, .i fw
  files) and builds one focaltech_touch.o from many objects - more wiring than nt36532.
- Each panel driver still needs the clang-22 compat pass (expect many -Wstrict-prototypes).
- alioth defconfig confirms CONFIG_TOUCHSCREEN_FOCALTECH=y (focaltech_spi builds focaltech_touch.o
  gated by it) - so the symbol is TOUCHSCREEN_FOCALTECH even though the dir is focaltech_spi.

## TOUCH subsystem — status (verified via per-board DT compatibles, not names)

IMPORT STATUS (this session):
- LANDED + BUILDING: nt36532 (novatek: pipa/apollo/elish/enuma), xiaomi touch feature,
  drm_notifier_mi, goodix_driver_gt9886 (gt9889: thyme/umi variant), fts_521 (ST FTS V521:
  cas/cmi/umi/thyme st,fts). fts_521 needed: BTN_INFO added to BASE uapi input-event-codes.h
  (guarded, additions-only - commit `uapi: input-event-codes: Add BTN_INFO`), fortify fixes
  (sscanf %100s->%99s into char[100], snprintf PAGE_SIZE->sizeof(buff)), strict-prototypes
  (getDev/getClient ()->(void)), and CONFIG_TOUCHSCREEN_FOD enabled (fod_down field + FOD/gesture
  code are guarded by it; st,fts boards are all FOD phones so their configs must set both
  TOUCHSCREEN_ST_FTS_V521 and TOUCHSCREEN_FOD).
- PATTERN for ST/input drivers: expect the BTN_INFO-style base-uapi additions (check the drop's
  include/uapi/linux/input-event-codes.h diff vs base, add missing BTN_*/KEY_*/SW_* guarded),
  -Wfortify-source (sscanf/snprintf sizing) and -Wstrict-prototypes (() -> (void)).
- LANDED too: fts_spi (psyche st,spi; needed same fortify/prototype fixes + an implicit-int
  `static bool expert_mode`; needs FOD + SUPPORT_NEW_GAME_MODE), focaltech_spi (alioth focaltech,fts;
  nested focaltech_flash//focaltech_test//include/firmware; 1 (void) fix; its Kconfig re-defines
  SUPPORT_NEW_GAME_MODE identically to nt36532 -> kconfig merges silently, NO dedup needed).
- LANDED too: focaltech_touch (lmi; needed FTS_FOD + 70 snprintf sizeof fixes + 1 strlcpy-size fix),
  focaltech_3658u (munch; builds CLEAN as imported - newer munch-s-oss drop), hxchipset (dagu himax
  HX83121; repaired CRLF + stripped stray '+' from its Kconfig, then 2 (void) fixes; needs
  SUPPORT_NEW_GAME_MODE + the parent TOUCHSCREEN_HIMAX_CHIPSET which we define in the techpack
  Kconfig since the drop's shared touchscreen/Kconfig isn't imported).
- TOUCH SUBSYSTEM COMPLETE: all 13 boards' panel drivers imported + building per-board. st/
  (TOUCHSCREEN_ST_I2C) NOT used by our boards - skipped (verified via DT compatible, not name).
- IMPORTED, gated OFF, NEED FIXES: focaltech_touch (lmi, CONFIG_TOUCHSCREEN_FTS) + focaltech_3658u
  (munch, CONFIG_TOUCHSCREEN_FOCALTECH_3658U). Fix backlog:
  * Need CONFIG_TOUCHSCREEN_FTS_FOD enabled (fod_status/finger_in_fod/fod_finger_skip/
    point_id_changed struct fields are guarded by it) - lmi/munch are FOD phones.
  * ~20+ -Wfortify-source errors EACH: `snprintf(<small local array>, PAGE_SIZE, ...)` where the
    array is 25/30/128/256 bytes (focaltech_ex_fun.c ~150/866/912, focaltech_flash.c ~1599,
    focaltech_test/focaltech_test.c ~1564/1670, focaltech_test/focaltech_test_detail_threshold.c
    many). FIX each flagged site to sizeof(<dest>) - DO NOT blanket-replace snprintf(...,PAGE_SIZE,)
    because sysfs .show callbacks legitimately pass PAGE_SIZE with a pointer buf (sizeof would be 8
    and truncate). Only the fortify-flagged sites (known-size small arrays) are bugs.
  * focaltech_core.c ~865 unused variable 'reg_value' (-Wunused-variable).
  * focaltech_spi (alioth) by contrast built with just 1 (void) fix - the FTS/3658u variants are
    the messier ones.
- Kconfig dedup: nt36532 + focaltech define TOUCHSCREEN_SUPPORT_NEW_GAME_MODE. fts_521/goodix do
  NOT. When focaltech lands, hoist SUPPORT_NEW_GAME_MODE to one Kconfig (or it warns on redefine).
- Board configs (D3) must set each board's touch CONFIG (ST_FTS_V521, ST_FTS_V521_SPI, FOCALTECH,
  GOODIX_GTX8, NT36532_HOSTDL_SPI, TOUCHSCREEN_FOD/FTS_FOD, etc.) - none set yet except pipa
  (NT36532); the others are gated off until D3.
- CRITICAL per-board constraint: CONFIG_TOUCHSCREEN_SUPPORT_NEW_GAME_MODE flips the enum MODE_TYPE
  in xiaomi_touch.h between {Touch_Aim_Sensitivity,Tap_Stability,Expert_Mode} (ON) and
  {Touch_Wgh_Min,Max,Step} (OFF). Different panel drivers use different branches:
  fts_521 (cas, from cas-q-oss) uses Touch_Wgh_* -> needs it OFF; fts_spi (psyche), nt36532 (pipa),
  focaltech_spi (alioth) use Touch_Aim_* -> need it ON. So it is a PER-BOARD setting: never enable
  all panel drivers + NEW_GAME_MODE in one config (fts_521 then fails on Touch_Wgh_*). A real
  board build enables only its own panel driver + the matching NEW_GAME_MODE. VERIFIED: the pipa
  config (common+pipa) builds exactly pipa's 10 objects + dtbo, exit 0. Each other driver was
  verified to build individually with its own correct config (see per-slice commits).

Per-board touch controller from the overlay DTs:
- novatek,NVT-ts-spi -> nt36532 driver: apollo, elish, enuma, pipa. DONE (nt36532 imported).
- focaltech,fts / focaltech,focal: alioth, lmi, munch.
- st,fts / st,spi: cas, cmi, psyche, thyme, umi.
- goodix,gt9889: thyme, umi. (goodix,fingerprint on most boards = FINGERPRINT, separate slice.)
- himax,hxcommon: dagu.

DROP GAP (verified by whole-drop search): the pipa-t-oss drop ships touchscreen SOURCE for
ONLY nt36532/ + xiaomi/ (+ loose ndt_button.c). There is NO focaltech / st(downstream fts,spi) /
goodix(gt9889) / himax source anywhere in the drop - Xiaomi deleted the CAF st/, focaltech_touch/,
synaptics_*/, nt36xxx/ dirs and republished no replacements. The generic upstream stmfts.c
(compatible "st,stmfts") and goodix.c do NOT match the boards' "st,fts"/"goodix,gt9889"
compatibles. The leftover TOUCHSCREEN_HIMAX_* Kconfig entries have NO source (dead).
=> Touch is COMPLETE for what this drop provides (the 4 novatek boards). The other 9 boards'
touch needs their OWN OEM drops (e.g. umi-q-oss) - out of scope for pipa-t-oss. This mirrors the
config gap (D3): the drop is pipa-centric (all 13 DTs from the shared BSP, but device-specific
drivers/config only for pipa + what shares pipa's novatek touch).
- ndt_button.c (INPUT_PRESS_NDT): in the drop but referenced by NO board DT/config -> verified
  unused, skipped (not a name-based drop).
- pipa.config carries leftover TOUCHSCREEN_HIMAX_* symbols (OEM pipa_user_defconfig had them) but
  pipa's DT uses novatek; they are inert (no Kconfig imported) - harmless, note for cleanup.

## STAGE: modifications to EXISTING drivers (audio / camera / display / base) - NOT YET STARTED

This is a first-class stage, separate from the new-driver techpack imports above. The delta has
590 MODIFIED base files plus the wholesale-re-added techpacks; these are Xiaomi's edits to
drivers the base ALREADY has, so they are reconcile-and-guarded-add work, not fresh imports.
Do this in a dedicated session. Approach per component:

Method to isolate Xiaomi's real changes (the drop mixes them with an OLD CAF baseline):
NOTE: techpack/{audio,camera,display,video} are each normally SEPARATE companion repos
(`vendor_qcom_opensource_{audio,camera}-kernel`, display/video equivalents). LineageOS integrates
them into the kernel repo (base lineage-20 has all four in-tree). The pipa kernel drop flattens
camera/display/video in-tree but NOT audio (audio stays in its companion). So the source of
Xiaomi's changes per component is either the drop's flattened copy or the companion repo.
1. Get the CAF baseline for the component at the drop's tag (LA.UM.9.12.r1-13300-SMxx50): clone the
   matching CLO/CAF or MiCode companion repo (user approved cloning whatever is needed).
2. `git diff <CAF baseline> <drop's or companion's version>` -> Xiaomi's device delta for it.
3. Apply that delta onto OUR base's NEWER in-tree version (lineage-20) as preprocessor-guarded,
   additions-only edits (keep base newer CAF per D2; do NOT downgrade to the drop's old CAF).
4. Much per-device config already lives in the imported overlay DTs (audio/camera/display dtsi).

- AUDIO: NOT in the pipa kernel drop (0 files). Xiaomi's audio is in the COMPANION repo
  `vendor_qcom_opensource_audio-kernel` (branch pipa-t-oss) - FETCH it (that is the source of both
  Xiaomi's audio and, at the CAF tag, the baseline). Base lineage-20 has techpack/audio in-tree
  (456 files, newer CAF). Extract Xiaomi's audio driver changes and apply guarded to base audio.
  pipa's audio DT (xiaomi/pipa/pipa-audio-overlay.dtsi) is ALREADY imported; other boards' audio
  overlays too.
- CAMERA: flattened in the kernel drop (techpack/camera 386 A = old CAF + Xiaomi sensor/per-device
  bits). Base has newer CAF camera in-tree (393). Baseline = camera-kernel companion at the CAF tag.
  Diff, extract Xiaomi's per-device sensor drivers + tweaks, apply guarded to base camera.
  Per-device camera DT (pipa-sm8250-camera-board/sensor-mtp.dtsi etc.) ALREADY imported.
- DISPLAY: flattened in the drop (techpack/display 289 A). Base newer CAF display in-tree (278).
  Baseline = display companion at the CAF tag. Same method. Panel config is in the imported DTs.
  Xiaomi display driver changes (e.g. the mi_drm_notifier_call_chain callers, panel/backlight
  tweaks) go here - drm_notifier_mi (imported) is the notifier the display side must call.
- VIDEO: flattened in the drop (techpack/video 52 A). Base newer CAF video in-tree. Likely mostly
  CAF; extract only real Xiaomi deltas (baseline = video companion at the CAF tag).
- OTHER MODIFIED base files (guarded-edit candidates; diff drop-vs-parent, keep what base lacks):
  drivers/usb 157 (= D1 usb_dagu repair), include/linux 40, drivers/staging 25 (erofs - base newer),
  drivers/gpu 25, fs/f2fs 22, drivers/soc 19, drivers/power 19 (charger qcom/ - see charger slice),
  kernel/sched 14, arch/arm64 13, drivers/media 11, net/ipv4 10, include/uapi 9 (BTN_INFO done;
  check for others), drivers/scsi 9, drivers/input 9, security/selinux 8, fs/fuse 6, drivers/tty 6,
  drivers/char 6, drivers/android 6, lib/lz4 4, fs/pstore 4, drivers/cpufreq 4. Many are CAF-version
  noise or backports the base already has newer - verify each against base before carrying.

STATUS: NOT STARTED (deferred to a new session per the user). Touch (new-driver imports) is done;
this modification stage is the next big one, then D1 usb_dagu, then charger, then D3 configs.

## Remaining slices (non-touch), same import pattern

- power/supply charger (BIGGEST, the only remaining ADDED-driver slice): qcom/ MODIFIED base
  files -> reconcile onto base newer qcom/ as guarded additions; per-device self-contained dirs
  maxim_pipa/ (17 A), cas_qcom/ (28 A), ti/ (29 A), maxim/ (12 A) -> import. Verify each board's
  charger/FG via DT (pipa: smb5 + bq27z561 FG + bq2597x pump + ds28e16 batt-verify + onewire +
  fuda/nuvola wireless).
- DONE session 2 (see "Slices landed (session 2)"): keyboard nanosic v1+v2, xiaomi_keyboard,
  leds aw2015/aw22xxx (+led-class.c base edit), misc akm09970/drv8846/gpio-testing-mode/
  perf_helper/spi-xiaomi-tp, fragmention, mi-reclaim, airoha, msm_geni_serial_elish (+base
  serial wiring), ktz8866/dualktz8866, aw86927. fpc fingerprint = base (nothing to do).
- FINGERPRINT goodix: GAP - pull from the boards' own drops (see "Gaps found (session 2)").
- D2 techpack camera/display/video: keep base newer CAF, extract per-device bits (+ the
  aw882xx smartpa and drm_internal_mi.h questions).
- D1 usb_dagu: repair into base drivers/usb (last, biggest reverse-engineer; includes the 4
  drivers/usb/pd A files).
- Config for the other 12 boards (D3) as their drivers land.


## Xiaomi-added include/ headers still to import (as slices need them)

From the drop's 15 added include/linux headers, only mmhardware_others.h is in so far. Still to
mirror under techpack/xiaomi-sm8250/include/ when a slice needs them: input/touch_common_info.h,
leds-aw2015.h, leds-aw22xxx{,-reg}.h, mi_reclaim.h, millet.h, mmhardware_sysfs.h,
pinctrl/pinctrl_mi.h, platform_data/{dualktz8866,ktz8866}.h, power/ln8282.h, power_debug.h,
rtmm.h, spi-xiaomi-tp.h. Plus include/drm/drm_notifier_mi.h (Xiaomi-added, for panel touch).
NOTE: mmhardware_others.h's __MMHW macro references mm_register_show/store (static in
mmhardware_others.c) - fine since aw8697 only calls register_otherkobj_under_mmsysfs().

---

## Original plan (still current)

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

VERIFY-then-decide (base likely newer; do NOT drop by name - blind import or diff the base,
then reconcile): drivers/staging/erofs (27 A, renames), fs/f2fs (22 M), include/linux (40 M),
drivers/gpu (25 M), drivers/soc (19 M), kernel/sched (14 M), net/*, security/selinux (8 M),
fs/fuse, lib/lz4, fs/pstore. Many are Xiaomi backports/tweaks the base may already have newer -
diff against base, carry as guarded additions what the device needs.

DROP-candidates (kernel-rebasing "leave out") - but per the user correction, VERIFY against the
DT/config first and prefer blind-import-then-fix over pre-dropping by name/category: CAF/XR
features, framework-only optimizations, verbose logging, style-only churn, debug-only code. The
one firm exclusion is sm7250 (monet/picasso/vangogh) - wrong SoC, not a name guess.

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


---

# Appendix: initial OEM-delta slice triage (from slices.md)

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

## Audit vs the later corrections (done after touch completion)

- FIXED: pipa.config carried leftover TOUCHSCREEN_HIMAX_* from pipa_user_defconfig. Inert while no
  himax driver existed; once hxchipset was imported they made pipa build himax, but pipa's DT is
  novatek-only. Removed (commit `arm64: configs: xiaomi: Drop leftover himax symbols from pipa`).
  Lesson: a leftover config symbol can turn live when its driver lands - re-check board configs
  against the DT after each driver import.
- OK: every C driver import follows import+clang-format first, code/build fixes in later commits.
- OK: clang-format preserved copyright/attribution headers (verified aw8697, goodix; goodix only
  lost a stray leading space on the comment opener, text intact).
- OK: driver skips were verified via DT/config, not names (st/ST_I2C unused; ndt_button unused).
- DEVIATION (predates the convention, DT not a driver): the 12-board DT commit folded the
  psyche/munch duplicate-property BUILD fixes into the import commit. The corrected convention
  (build fixes in later commits) was stated for drivers; the DT overlay conversion arguably
  includes making it build. Flagged - can split if strict separation is wanted.
- MINOR: DT files got `/* From the pipa-t-oss OEM drop: ... */` provenance headers (per the
  overlay skill's "name the source"); C drivers instead record provenance in commit messages.
- MINOR: fts_521 taken from cas-q-oss; it is shared by cas/cmi/umi/thyme and thyme's copy also
  lives in alioth-r-oss (per the user). Assumed identical shared ST driver - verify if thyme misbehaves.
