# AUDIO mod-stage plan (techpack/audio) — surveyed, NOT started

Decision from the user: audio components (incl. the smart-PA drivers) belong to the BASE
`techpack/audio` (in-tree), NOT techpack/xiaomi-sm8250. Audio is the one techpack the pipa
kernel drop does NOT contain; its source is the companion repo.

## Sources (all fetched, local)

- Xiaomi audio: `~/android/kernel/module/audio-kernel`, branch `micode/pipa-t-oss`
  (fetched via `https://gh-proxy.org/https://github.com/MiCode/vendor_qcom_opensource_audio-kernel`;
  the repo's `micode` remote URL is ssh-github and may not work behind GFW - use the proxy URL).
  Tip `a703071d` "Kernel: Xiaomi kernel changes for Xiaomi Pad 6" = single Xiaomi commit;
  parent `8af806ff` sits at CAF `LA.UM.9.12.r1-13200-SMxx50.0` (the tag is in the repo).
- Xiaomi audio delta: `git diff 8af806ff a703071d` = 238 files (172 A, 66 M).
  Regenerate the name-status list: `/t/audio_delta.txt` (tmpfs - rerun after reboot).
- OUR base: lineage-20 in-tree `techpack/audio` (NEWER CAF, no Kconfig; built via
  `techpack/audio/Makefile`: `ifeq ($(CONFIG_ARCH_KONA),y)` -> include+export
  `config/konaauto.conf` (the CONFIG_SND_SOC_* are make vars, NOT kernel Kconfig!).
- REFERENCE: mikona `/android/common/kernel/xiaomi/sm8250` techpack/audio - the community
  already integrated the xiaomi audio (from an OLDER drop) for 12 boards: has cs35l41,
  cs35l41_k81, tfa9874, tfa98xx, elliptic, mius, apr_*. LACKS aw882xx (pipa, newer) and
  dsp/mmhardware. Its wiring: asoc/codecs/Kbuild ifeq on CONFIG_MACH_XIAOMI_* (k81 ->
  DAGU/ELISH/ENUMA; tfa9874 -> MUNCH; else cs35l41+tfa98xx), dsp/Kbuild Q6_OBJS +=
  apr_elliptic/elliptic/* etc. PORT mikona's approach, cross-checked against the newer
  pipa-t-oss delta (mikona predates pipa; where they differ, prefer pipa-t-oss content +
  mikona wiring style). Credit mikona per the general skill's referencing rules.

## Board -> smart PA map (from the imported overlay DTs + mikona)

- awinic,aw882xx_smartpa: pipa (4 nodes) -> asoc/codecs/aw882xx (26 A files; ONLY in
  pipa-t-oss, mikona lacks it).
- cirrus,cs35l41 (34 nodes): alioth apollo cas cmi dagu elish enuma psyche thyme umi ->
  cs35l41 (14 A) / cs35l41_k81 (14 A; mikona: dagu+elish+enuma use the k81 variant).
- nxp,tfa98xx (3 nodes): lmi, munch -> tfa98xx (34 A) / tfa9874 (38 A; mikona: munch=tfa9874,
  lmi=tfa98xx).
- elliptic (12 A) / mius (12 A): DSP ultrasound (speaker-based proximity etc.); no DT nodes,
  no board defconfig symbols found yet - gating TBD from mikona + the companion's Kbuild/conf.
  (The iio us_prox.c driver skipped earlier is a DIFFERENT thing.)
- dsp/mmhardware (3 A: mmhardware_sysfs.c) + dsp/msm-cirrus-playback.c (CONFIG_MSM_CSPL)
  + include/{elliptic,mius,dsp,uapi} additions.

## Xiaomi's build gating to convert (asoc/Kbuild delta)

The companion uses TARGET_PRODUCT env ifeq (like the haptic Makefiles):
- `-DAUDIO_SM8250_FLAG` for all 13 boards -> convert to CONFIG_MACH_XIAOMI_SM8250.
- `-DTFA_ADSP_SUPPORTED` for lmi/munch -> CONFIG_MACH_XIAOMI_LMI/MUNCH.
- per-board `-DCONFIG_TARGET_PRODUCT_<DEV>` -> CONFIG_MACH_XIAOMI_<DEV>.
- konaauto.conf delta: +CS35L41=m +TFA9874=m +AW882XX=m +MSM_CSPL=y, -TDM_DISABLE
  -AUXPCM_DISABLE (the two removals are DELETIONS in a shared SoC conf - decide: keep base
  lines (favor the SoC owner) unless a xiaomi board needs them gone; check mikona's conf).
  Gate the additions with `ifeq ($(CONFIG_MACH_XIAOMI_SM8250),y)` if the conf mechanism
  allows (it is make include - conditionals work), else follow mikona.

## M-file reconcile list (66; Xiaomi edits to CAF audio files)

Big groups: asoc/codecs/bolero/* (7), wcd938x/* (5), wcd-mbhc*/wcd-irq/wcd9xxx-irq (4),
wsa881x/wsa883x (4), asoc/kona.c (machine driver - per-board PA/codec selection!),
msm-pcm-routing-v2.{c,h}, msm-{compress,dai-fe,dai-q6,pcm-loopback,pcm-q6,lsm-client},
dsp/q6{adm,afe,asm,core,lsm,voice,audio-v2,_init}.c, dsp/{adsp_err,audio_cal_utils,
audio_calibration,msm_audio_ion{,_vm},rtac}.c, ipc/apr.c, soc/{swr-mstr-ctrl.{c,h},
pinctrl-lpi.c}, include/{asoc/wcd-mbhc-v2.h,dsp/*.h(5),uapi/sound/lsm_params.h},
Makefile, Android.mk, asoc/Kbuild, asoc/codecs/Kbuild, bolero/Kbuild, wcd938x+wsa883x
Kbuilds, dsp/Kbuild, ipc/Kbuild, config/kona{auto.conf,autoconf.h}, config/litoauto.*
(lito = sm7250 - IGNORE, wrong SoC), include/uapi A(3), include/dsp A(3).
Method per file: `git diff 8af806ff a703071d -- <file>` = pure Xiaomi edit; apply onto our
base file as guarded additions (#if IS_ENABLED(CONFIG_MACH_XIAOMI_SM8250) or per-board);
when the base moved on (newer CAF), adapt - mikona's version of the same file shows the
community-adapted form. Use subagents for the big ones (kona.c, msm-pcm-routing-v2.c, q6*).

## Suggested slice order

1. konaauto.conf + Kbuild/Makefile wiring skeleton (so new dirs can gate).
2. A-components, self-contained first: aw882xx (pipa), cs35l41{,_k81}, tfa98xx/tfa9874,
   msm-cirrus-playback, elliptic, mius, mmhardware, include/ additions. Import+clang-format
   per the usual rule; the audio tree uses the SAME kernel .clang-format? (check the
   companion's style vs kernel .clang-format - audio files may already be formatted).
3. M reconcile, low-risk first (headers, apr.c, q6*), then kona.c + msm-pcm-routing-v2.c
   (the machine/routing per-board logic - the heart).
4. Build: `make O=$OUT ... techpack/audio/` won't work as a dir target? (audio Makefile is
   module-oriented: SND_SOC objs). Verify via `make ... M=techpack/audio` or the full
   `modules` target with CONFIG_SND_SOC=y from kona-perf. Figure out at stage start;
   mikona builds audio as modules.
5. Per-board audio verification comes with D3 configs + the imported audio-overlay DTs
   (already in the dtbos).

## Also pending in the MOD stage (after audio)

- CAMERA (386 A flattened in the kernel drop; base newer CAF in-tree; baseline = CLO
  camera-kernel at the drop's tag; check ~/android/kernel/module/{camera-legacy,
  compare-camera_v2} first) - extract xiaomi sensor/per-device bits.
- DISPLAY (289 A; same method; ~/android/kernel/module/display is a git repo, no remotes -
  check its tags; the dsi_bridge_interface_enable IMPLEMENTATION (dsi_drm.c) lands here -
  the goodix fingerprint drivers call it, header decl already added guarded).
- VIDEO (52 A; mostly CAF; extract only real xiaomi deltas).
- The 590 M base-kernel files triage (drivers/usb is D1; include/linux 40; staging/erofs;
  gpu; f2fs; soc; sched (millet: kernel/freezer.c + binder + ptrace + include/linux/millet.h
  + include/dum/*); mm/vmscan.c (mi_reclaim.h user); net; selinux; ...). See drivers.md
  "STAGE: modifications to EXISTING drivers" for the per-path census.
- drm_internal_mi.h (drop A, display-side users) - with DISPLAY.
