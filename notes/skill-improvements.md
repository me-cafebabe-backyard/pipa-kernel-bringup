# Proposed AOSP agent-skill changes (from the sm8250 pipa bringup)

Suggestions only - not yet applied to `.agents/skills/`. Each entry: the skill, the mechanism
learned (written to cover the whole class, per the skills AGENTS.md), where it fits, and draft
wording. Follow the skills' style when applying: ASCII prose, wrap at 100, section named after
the rule, mechanism not the one example, no build-host paths.

Priority: HIGH = recurred and cost real time; MED = useful; LOW = nice to have.

---

## kernel-making-overlayed-dts

### HIGH - New section: "A dtbo on an untouched SoC base needs no base/ side"
Fits after "Keep the overlay tree in its own directory" (which covers base+dtbo, and the
no-dtbo/base-only case, but not dtbo-only).
Mechanism: many vendors ship the SoC reference dtb (e.g. CAF `kona.dtb`) UNCHANGED as the base
and put the whole device delta in a `/plugin/` dtbo applied to it. There is then no device base
dtb and no `base/` side.
Draft:
> When the device adds only a dtbo on top of an unchanged SoC-vendor base dtb (no compile-time
> base amendment), there is no `base/` side. Put each device directory directly under the overlay
> directory, with the shared dtbo fragments beside them. Do not invent an empty `base/`. The
> Makefile maps each dtbo to the SoC base blobs with `<name>.dtbo-base := <soc>.dtb ...`.

### HIGH - Extend "Include device tree files from an upper directory"
Mechanism: the include-prefix symlinks for each arch already exist (`arm64 -> arch/arm64/boot/dts`),
so a file under `.../qcom/xiaomi/<dev>/` can include a SoC-vendor file in `.../qcom/` through that
existing symlink - no new symlink and no `../`.
Draft (append to that section):
> The per-arch symlink is already there (`arm64` -> `arch/arm64/boot/dts`), so an overlay under
> `arch/arm64/boot/dts/vendor/<soc>/<oem>/` reaches a SoC-vendor file with
> `#include "arm64/vendor/<soc>/<file>"` - no new symlink, no `../`. Add a dedicated symlink only
> when the same upper directory is included often enough to want a short name.

### HIGH - New section: "A newer dtc rejects overlay quirks a flat build tolerated"
Mechanism: building an OEM device tree as a `/plugin/` overlay with a current dtc surfaces defects
the OEM's older/flat build hid. Two recur:
- The OEM source repeats a `&label { ... }` block, or sets one property twice in a node. A flat
  dtc keeps the last; the overlay dtc merges same-target blocks into one fragment and errors
  `duplicate_property_names`.
- Reconcile to the flat result: merge the repeated `&label` blocks into one and drop the earlier
  duplicate of a property (the last one is what the flat build shipped).
Draft:
> ## A newer dtc rejects what the OEM's flat build tolerated
> Building the device tree as an overlay with the current dtc can fail where the OEM's older or
> flat build passed. When one `&label` block appears twice, or a node sets a property twice, the
> overlay dtc merges them into one fragment and errors `duplicate_property_names`. A flat dtc
> kept the last value. Reconcile to that result: fold the repeated `&label` blocks into one, and
> remove the earlier copy of a duplicated property so the merged node equals the flat build.

### MED - note in "Build only the device this config selects"
Mechanism: `dtbo-$(CONFIG_MACH_<BOARD>) += <oem>/<board>/<board>-overlay.dtbo` (a subdir path in
the dtbo target) works; kbuild descends the multi-level path and `.dtbo-base` still resolves.

---

## kernel-rebasing

### HIGH - New section: "OEM edits to drivers the base already has"
Mechanism: the delta is not only new device drivers. A large part is often the OEM's edits to
drivers the newer base ALREADY carries (SoC audio/camera/display/video techpacks, and modified
core/SoC files). That work is reconcile-and-guarded-add onto the newer base, not a fresh import -
a different workflow from importing a new driver directory.
Draft:
> ## Reconcile OEM edits to drivers the base already has
> Split the delta into drivers the new base LACKS (import them) and drivers it ALREADY has (the
> OEM edited an older copy). For the latter - SoC audio/camera/display/video techpacks and modified
> core files - do not import the OEM's older copy wholesale (that downgrades the base). Isolate the
> OEM's real change, then apply it to the base's newer file as a guarded, additions-only edit.
> To isolate it when the drop flattened a whole subsystem: diff the drop's copy against the SAME
> upstream baseline the OEM started from (the matching SoC/companion repo at the drop's tag), then
> carry only that difference. "Favor the side that owns the file" still decides conflicts.

### MED - extend "What tarballs often get wrong" with packaging defects
Mechanism: beyond missing pieces, a drop can ship files that need repair before they parse/build.
Draft (add bullets):
> - Line endings flipped to CRLF on the files the OEM touched, while the rest of the tree is LF.
> - A Kconfig or patch committed with stray leading `+` diff markers, so it will not parse.
> - A dangling `#include` of a file the OEM cleaned out and did not publish.
> Repair these as part of getting a usable import; they are packaging damage, not device delta.

### MED - note on import-then-fix commit split (may be user preference, not universal)
The skill says "Format the imported code in its own commit". This task's convention was: import
AND clang-format in the FIRST commit (copyright headers untouched), then code/build fixes in later
commits. If that is a common preference, soften the skill to "format with the import or right
after; keep behavior/build fixes in their own later commits". Flag for the user - it may belong in
`user-preferences`, not the shared skill.

---

## oem-xiaomi

### HIGH - extend "What a branch contains": a drop is device-centric
Mechanism: one `<codename>-<letter>-oss` drop usually carries the DEVICE TREES for the whole
BSP-sharing family (all siblings), but the device-specific DRIVERS and the defconfig only for the
named device plus siblings that share that exact hardware. Enabling a different board fully needs
that board's own drop.
Draft:
> A drop ships the device trees for every board on its BSP branch, but the device-specific drivers
> and the defconfig usually only for the named board and the siblings that share its hardware. A
> board's own driver (its touch panel, charger, camera) comes from that board's own drop. Enumerate
> what each board actually uses from its device tree, then pull the matching drops.

### MED - some boards have no drop; use the closest sibling
Mechanism: a codename with no `-oss` branch is not necessarily unsupported - its sources may live
in a sibling's drop (a variant shares a family drop). Note it under "Which drops exist".

### MED - companion repos may be flattened inconsistently
Mechanism: `techpack/{audio,camera,display,video}` are each normally a separate companion repo. A
given kernel drop may flatten some of them in-tree and omit others (e.g. camera/display/video
flattened, audio left in `vendor_qcom_opensource_audio-kernel`). Check per component whether the
source is in the kernel drop or only the companion. Reinforces the existing "Companion
repositories" table.

---

## kernel-general

### HIGH - extend "Keeping deprecated kernels alive" with the concrete clang errors
Mechanism: building an older OEM driver with a current clang fails on a small set of checks the
old toolchain allowed. Recurring, with the fix:
Draft (add to that section):
> Current clang rejects constructs an older OEM toolchain allowed. Expect, per driver:
> - `-Wstrict-prototypes`: a definition with an empty `()` parameter list. Write `(void)`.
> - `-Wpointer-to-int-cast`: a truncating `(int)ptr` (often in a debug printk with `%d`). Print the
>   pointer with `%p`, or cast to `uintptr_t`.
> - `-Wfortify-source`: `snprintf`/`sscanf`/`strlcpy` given the SOURCE size or `PAGE_SIZE` for a
>   smaller fixed destination. Pass `sizeof(dest)`. Fix only the flagged sites - a sysfs `.show`
>   callback legitimately passes `PAGE_SIZE` with a `char *buf`.
> - `-Wimplicit-int`: a declaration missing its type (`static flag = false;`). Add the type.
> These are toolchain-compat fixes, not behavior changes; keep them out of the import commit.

### MED - inline-build mechanics (may fit "Inline kernel building support")
Mechanisms learned building a 4.19 QCOM tree inline with a current prebuilt clang:
- A vendor defconfig under `arch/<arch>/configs/vendor/` is selected as `vendor/<name>_defconfig`.
- Config fragments merge with `scripts/kconfig/merge_config.sh -m -O <out> <out>/.config <frags...>`
  then `olddefconfig` - the same mechanism LineageOS `TARGET_KERNEL_CONFIG` uses.
- `-k 0` is for the AOSP `m`/`mka`/ninja wrapper; plain kernel `make` parses `0` as a target and
  errors "No rule to make target '0'". Use plain `-k` for the kernel.

### MED - out-of-tree driver pack under techpack/ (new short section or in kernel-general)
Mechanism: to keep OEM drivers self-contained, put them in a new `techpack/<name>/` mirroring the
in-tree layout. `techpack/Kbuild` auto-globs `techpack/*/` into the build; multi-level
`obj-$(CONFIG) += drivers/<subsys>/<leaf>/` descent works. But the pack's own `<linux/...>` headers
need the pack's `include/` on the GLOBAL include path: add `-I$(srctree)/techpack/<name>/include`
to `LINUXINCLUDE` in the TOP-LEVEL Makefile - a `LINUXINCLUDE +=` or `subdir-ccflags-y` inside the
pack's Makefile does NOT reach a multi-level-descended leaf. Keep infrastructure drivers before the
drivers that register with them in the pack's `obj-*` order (built-in init follows it).

---

## code-style

### LOW - clang-format prebuilt quirk (Formatters section)
Mechanism: a prebuilt `clang-format` binary can ship non-executable; use an executable one from an
adjacent `clang-r*` rather than chmod-ing prebuilts. clang-format leaves copyright/attribution
comment blocks intact (it may strip a stray leading space on the opener) - so "do not touch the
copyright header" survives a format pass.

---

## building-how-to

### LOW - clarify `-k 0` scope
The skill says pass `-k 0` to `make`/`m`/`mka`. That holds for the AOSP build (ninja/siso). A plain
sub-make such as an inline kernel `make` parses `0` as a target. Scope the advice to the AOSP build
commands, not arbitrary `make`.

---

## Cross-cutting (maybe `general`)

### MED - re-check board config against the DT after each driver lands
Mechanism: a leftover config symbol (an OEM defconfig enabled a driver the board's DT does not
describe) is inert while the driver is absent, but goes LIVE the moment its driver/Kconfig is
imported, silently building a driver the board does not use. After importing a driver, re-check
each board fragment against that board's device tree. This is the config side of "keep a driver
only if the device actually uses it (verify via the DT, not the name)".
