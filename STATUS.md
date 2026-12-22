# STATUS — Xiaomi SM8250 kernel bringup (pipa-t-oss drop)

Living document. Read this first in a new session. See `notes/` for details.

## Goal

New kernel tree = **LineageOS `android_kernel_qcom_sm8250` base** + the hardware-enablement
delta from Xiaomi's `pipa-t-oss` OEM drop, curated to LineageOS style
(config fragments, overlayed device trees, `techpack/xiaomi-sm8250`, preprocessor-guarded
additions-only edits). All **13 Xiaomi SM8250 devices** in the drop are in scope
(see `notes/devices.md`), not just pipa.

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
- [x] Drop/base/delta structure analyzed (see `notes/findings.md`, `notes/slices.md`).
- [x] Handover notes written.
- [ ] Verify base builds (defconfig + dtbs sanity).
- [ ] CONFIG_MACH_XIAOMI_* Kconfig for 13 devices + wire into drivers/platform/Kconfig.
- [ ] Config fragments (sm8250-common + per-device) under arch/arm64/configs/vendor/xiaomi.
- [ ] Overlayed DT tree under arch/arm64/boot/dts/vendor/qcom/xiaomi (base/ + dtbo/).
- [ ] dts Makefile wiring with CONFIG_MACH_* gating; dtbs build.
- [ ] Driver delta triage + techpack/xiaomi-sm8250 import (formatted, guarded).
- [ ] Full kernel + modules build.
- [ ] Skill improvements from findings.

## Next immediate step

Verify the base worktree builds: generate `.config` from `kona-perf_defconfig`, then build
`dtbs` (fast sanity) before touching anything. Command template in `notes/build.md`.

## Open questions for the user (ask at end)

- (none yet)
