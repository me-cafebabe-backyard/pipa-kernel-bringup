# Build notes (inline kernel build, NOT AOSP)

Task README: base kernel -> `prebuilts/clang/host/linux-x86/clang-r584948b/`, `LLVM=1 LLVM_IAS=1`.
OEM drop (if needed) -> `prebuilts/clang/kernel/linux-x86/clang-r416183b/`.
Build output under `/t` (tmpfs, high I/O, disposable).

## Env

```
export AOSP=/android/LineageOS/24
export CLANG=$AOSP/prebuilts/clang/host/linux-x86/clang-r584948b
export PATH=$CLANG/bin:$PATH
export KT=/android/common/kernel/xiaomi/sm8250-pipa     # worktree
export OUT=/t/pipa-out                                   # build output
```

clang-r584948b = clang 22.0.1. A 4.19 kernel with a clang-22 toolchain may need
newer-toolchain compat fixes (kernel-general "Keeping deprecated kernels alive"). The
LineageOS base is maintained for current toolchains, so it should build; the OEM drop
(clang-r416183b = clang 12) is the one that needs the old toolchain.

## Config (LineageOS merge_config.sh mechanism)

Base defconfig + fragments, mirroring what BoardConfig's TARGET_KERNEL_CONFIG would do:

```
cd $KT
make O=$OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 kona-perf_defconfig
# then merge fragments:
scripts/kconfig/merge_config.sh -m -O $OUT $OUT/.config \
    arch/arm64/configs/vendor/xiaomi/sm8250-common.config \
    arch/arm64/configs/vendor/xiaomi/pipa.config
make O=$OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
```

(merge_config.sh path is relative to $OUT/.config; run from $KT. Verify exact invocation
against vendor/lineage/build/tasks/kernel.mk lines ~316-336.)

## Targets

- Sanity/fast: `make O=$OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 -j$(nproc) dtbs`
- Modules for one dir: `make ... M=techpack/xiaomi-sm8250/drivers/...` or `make ... <path>.o`
- Full: `make O=$OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 -j$(nproc) Image.gz dtbs modules`
- Verified working: `make O=$OUT ARCH=arm64 LLVM=1 LLVM_IAS=1 vendor/kona-perf_defconfig`
  (NOTE the `vendor/` prefix — the target is `vendor/kona-perf_defconfig`), then `dtbs`
  (85 blobs, exit 0) and object compiles (init/main.o etc.) all succeed with clang 22.
- Do NOT pass `-k 0` to the kernel `make` — plain make parses `0` as a target and errors
  "No rule to make target '0'". `-k 0` is for AOSP `m`/`mka`/ninja only. For kernel make use
  plain `-k` to keep going. `| tee /t/<log>` for live output (no `| tail`).
- Reading a build error log: start at each `FAILED:` line, read only ~20 lines after.

## Notes

- `LLVM=1` sets CC/AR/NM/... to llvm tools; `LLVM_IAS=1` uses clang integrated assembler.
  For ARCH=arm64 the kernel adds `--target=aarch64-linux-gnu`, so CROSS_COMPILE is optional.
  If ld.lld/target errors appear, add `CROSS_COMPILE=aarch64-linux-gnu-` (from
  prebuilts/gcc) — verify only if needed.
- Host is slow; don't poll the shell too often during long builds (user-preferences).
