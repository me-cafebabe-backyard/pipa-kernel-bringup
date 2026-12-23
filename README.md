# Bringup of Xiaomi SM8250 kernel based on pipa-t-oss OEM drop

## Purpose of this repository

This repository holds these for the task described in a section below:
- Guidelines
- Handover notes
- Notes about important findings
- Requirements
- Reusable temporary files
- Statuses
- Everything else that helps continuing the task in a new host or a new session

You should always keep saving these to this repository.

## Task description

The task is: Make a usable Xiaomi SM8250 kernel tree with some style requirements,
that uses LineageOS's QCOM SM8250 kernel tree as base, with OEM changes from
`pipa-t-oss` branch that are only related to enable the hardware applied on top of it.
Also keep improving the relevant AOSP-related agent skills based on your findings.

You're allowed to build the kernel.

Follow `kernel-rebasing` skill, but skip the "Prove the drop" step written on it.

Also read these skills: `kernel-general`, `oem-xiaomi`, `user-preferences`.

## Task requirements

Recursively read and follow the instructions at `agents/AGENTS.md` from the given AOSP source tree.

Follow the styles in the existing Xiaomi SM8250 kernel, unless this section says otherwise.

The kernel repository should contain everything needed, and should not depend on any additional repositories.

### Kernel config

Use `vendor/kona-perf_defconfig`, but don't modify it.

Put additions into config fragments, like the existing kernel does.

### Device trees

Don't follow the existing kernel for style; We'll do overlayed device trees instead.

Follow the skill `kernel-making-overlayed-dts`.

Put our overlayed device trees at `arch/arm64/boot/dts/vendor/qcom/xiaomi`.

### New source files

Create a new techpack module at `techpack/xiaomi-sm8250` to hold
as many as possible added drivers with its headers.
The directory structure inside it
should follow the kernel's directory structure, for example,
`drivers/...` -> `techpack/xiaomi-sm8250/drivers/...`.

For every added driver, do the import AND the `clang-format` pass in the FIRST
commit (format with the profile `.clang-format` at kernel repository root),
leaving the copyright/attribution headers untouched (never touch those headers).

Make code changes — including build/toolchain-compat fixes — in LATER commits,
not folded into the import commit. Keep the import commit free of code changes
so it stays a clean snapshot of what the drop shipped (post-format).

### Code modifications

Every imported code modifications must be guarded with preprocessor.

Ideally, `git diff` should show only additions, not deletions.

## Hard rules

- Commit every changes, in either the kernel or this repository.
- Do NOT start AOSP build.
- Nothing in this repository should be mentioned in nor imported to the kernel source repository.
- When you're confused about something, save it as note, skip it, and ask the user about it in the end. Correctness is more important.

## Paths on cafe-ws host

- AOSP source tree: `/android/LineageOS/24`
- Kernel 4.19 git repository (use worktrees instead): `/mnt/zpool/nvme-0/workspace/linux-kernel/android-4.19`
- Worktree for existing Xiaomi SM8250 kernel (based on an older OEM drop): `/android/common/kernel/xiaomi/sm8250`
- New git worktrees: `/android/common/kernel/xiaomi/sm8250-<purpose>`
- Temporary files that does not need to keep, including kernel build output: `/t`
- MiCode kernel devicetree repo: `~/android/kernel/dts/micode_kernel_devicetree`
- Directory for cloning/fetching submodules: `~/android/kernel/module`

## How to build

Build it with Clang/LLVM toolchain. Read LineageOS inline kernel building rules when necessary.

For LineageOS base kernel, use `prebuilts/clang/host/linux-x86/clang-r584948b/` from AOSP source tree, and just specify `LLVM=1 LLVM_IAS=1`.

For the OEM kernel drop, use `prebuilts/clang/kernel/linux-x86/clang-r416183b/` from AOSP source tree, and figure out the build parameters by yourself.

When it's not necessary to build the full kernel, build only specific paths instead.
