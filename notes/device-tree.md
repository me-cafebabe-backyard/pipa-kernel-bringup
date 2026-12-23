# Device-tree overlay design (arch/arm64/boot/dts/vendor/qcom/xiaomi)

Follows `kernel-making-overlayed-dts`. Target: overlayed DTs for all 13 SM8250 boards.

## Xiaomi's DT model = CAF kona.dtb base + per-device dtbo (NO device base dtb)

- Top file `<dev>-sm8250-overlay.dts` is `/dts-v1/; /plugin/;`, sets model/compatible/
  `qcom,board-id`, and includes `<dev>-sm8250.dtsi` (+ camera-sensor dtsi).
- `<dev>-sm8250.dtsi` is the big device file (pipa = 4172 lines) written as overlay content:
  `&firmware`, `&soc { ... }`, `&label { ... }` referencing kona.dtb nodes.
- dtbo applies to CAF base: `<dev>-sm8250-overlay.dtbo-base := kona.dtb kona-v2.dtb kona-v2.1.dtb`.
- => We produce ONLY the dtbo side. The base dtb is the untouched CAF `kona.dtb` already built
  by qcom/Makefile (CONFIG_ARCH_KONA). So there is NO `base/` side for us.

## Structure decision (dtbo-only case; skill doesn't spell this out)

Since we build only device dtbos on the CAF base (no device-specific base dtb), put device
dirs directly under the overlay dir, shared fragments beside them (by analogy to the skill's
"when there is no dtbo" rule — here there is no base side to separate from):

```
arch/arm64/boot/dts/vendor/qcom/xiaomi/
    xiaomi-sm8250-common.dtsi        # shared across the 13 boards (dtbo side)
    <shared fragments>.dtsi          # any other still-shared files
    pipa/
        pipa-sm8250-overlay.dts      # /plugin/ top file (the built dtbo)
        pipa-sm8250.dtsi
        pipa-pinctrl.dtsi
        pipa-audio-overlay.dtsi
        pipa-sm8250-camera-board.dtsi
        pipa-sm8250-camera-sensor-mtp.dtsi
        fg-gen4-batterydata-pipa-sunwoda-8840mah.dtsi
        jeita-step-cfg-pipa.dtsi
    <other 12 boards>/...
```
(If a board later needs a compile-time base amendment, introduce base/ + dtbo/ then.)

## Include mechanism (VERIFIED empirically with the build's exact CPP flags)

The DTS preprocessor gets `-nostdinc -I scripts/dtc/include-prefixes -undef -D__DTS__` and, for
quoted includes, the directory of the including file. It does NOT add `-I $(src)`. Confirmed:
- bare `#include "kona-pmic-overlay.dtsi"` from `qcom/xiaomi/` -> FAILS (file is in parent qcom/).
- `#include "arm64/vendor/qcom/kona-pmic-overlay.dtsi"` -> WORKS (existing include-prefix symlink
  `arm64 -> ../../../arch/arm64/boot/dts`).

DECISION: reference CAF files in the parent `qcom/` via the existing `arm64` include-prefix:
`#include "arm64/vendor/qcom/<caf-file>.dtsi"`. No `../`, no new symlink, no CAF-file edits.
Sibling xiaomi files (same dir) keep bare `#include "<file>.dtsi"`.
NOTE: qcom/ has BOTH `kona-sde-display.dtsi` and `display/kona-sde-display.dtsi`; Xiaomi's bare
include resolves to the FLAT `qcom/kona-sde-display.dtsi`, so use `arm64/vendor/qcom/kona-sde-display.dtsi`.

## CAF files Xiaomi DTs include — already in base (newer CAF), include via prefix

kona-pmic-overlay.dtsi, kona-sde-display.dtsi (flat qcom/), kona-thermal-overlay.dtsi,
kona-audio-overlay.dtsi, smb1390.dtsi, fg-gen4-batterydata-alium-3600mah.dtsi,
fg-gen4-batterydata-ascent-3450mah.dtsi. (All present in lineage-20 base.)

## Xiaomi files to IMPORT per board (not in base)

Shared: xiaomi-sm8250-common.dtsi (835 lines).
Per board (pipa example): <dev>-sm8250-overlay.dts, <dev>-sm8250.dtsi, <dev>-pinctrl.dtsi,
<dev>-audio-overlay.dtsi, <dev>-sm8250-camera-board.dtsi, <dev>-sm8250-camera-sensor-mtp.dtsi,
fg-gen4-batterydata-<dev>-*.dtsi, jeita-step-cfg-<dev>.dtsi. Enumerate each board when importing.

## Makefile wiring (additions-only to qcom/Makefile)

Add a Xiaomi block (do NOT edit the kona reference block) gated per-device:
```
ifeq ($(CONFIG_BUILD_ARM64_DT_OVERLAY),y)
dtbo-$(CONFIG_MACH_XIAOMI_PIPA) += xiaomi/pipa/pipa-sm8250-overlay.dtbo
xiaomi/pipa/pipa-sm8250-overlay.dtbo-base := kona.dtb kona-v2.dtb kona-v2.1.dtb
... (one pair per board, gated by its CONFIG_MACH_XIAOMI_<DEV>) ...
endif
```
Build rule `$(obj)/%.dtbo: $(src)/%.dts` with `$(src)=qcom/` matches `xiaomi/pipa/...`. Per-device
gating (CONFIG_MACH_XIAOMI_<DEV>) satisfies "build only the device this config selects".
VERIFY: dtbo target with a subdir path builds and lands at qcom/xiaomi/pipa/*.dtbo.

## Style requirements to apply while importing

- Tabs only for indent (fix any spaces from the drop).
- One comment line above each block naming the source OEM file (or "new").
- Enter CAF nodes by &label; add labels to CAF nodes only if unavoidable (mechanical).
- Do NOT edit CAF files except labels/guards.
- Keep model/compatible/qcom,board-id in the top overlay file.
- "Prove the overlay matches the OEM drop" (decompile both, diff ignoring phandles) is a later
  verification step; task only skips kernel-rebasing's "prove the DROP", not this.


---

# Appendix: per-board DT replication checklist (from dt-replication.md)

# DT replication checklist for the other 12 boards

pipa is DONE and is the reference (see its commit + the design above). Replicate the
same process per board. Shared `xiaomi/xiaomi-sm8250-common.dtsi` is ALREADY imported+fixed.

## Process per board (mirrors pipa)

1. Extract the board's files from the DT drop `623dd5bf821e:qcom/<file>` into
   `arch/arm64/boot/dts/vendor/qcom/xiaomi/<dev>/`.
2. Rewrite `#include "X"`:
   - X in the board's OWN file set (sibling, same dir) -> keep bare `"X"`.
   - X == `xiaomi-sm8250-common.dtsi` -> `"arm64/vendor/qcom/xiaomi/xiaomi-sm8250-common.dtsi"`.
   - X is a CAF/base file (in base `qcom/`) -> `"arm64/vendor/qcom/X"`.
   - X is a subset-shared Xiaomi file (see quirks) -> decide location, prefix accordingly.
3. `unexpand --first-only -t 8` each file (leading spaces -> tabs); then hand-fix any leftover
   4/7-space sub-blocks to proper tab nesting (pipa needed ~5 such blocks).
4. Add a one-line provenance header at top: `/* From the pipa-t-oss OEM drop: qcom/<file> */`.
5. Add to qcom/Makefile Xiaomi block (additions-only):
   `dtbo-$(CONFIG_MACH_XIAOMI_<DEV>) += xiaomi/<dev>/<dev>-sm8250-overlay.dtbo`
   `xiaomi/<dev>/<dev>-sm8250-overlay.dtbo-base := kona.dtb kona-v2.dtb kona-v2.1.dtb`
6. Build: enable CONFIG_MACH_XIAOMI_<DEV> (fragment), `make ... dtbs`, confirm the dtbo.

## Per-board file inventory (from the drop's qcom/; `<dev>-sm8250-overlay.dts` is the /plugin/ top)

Every board has: `<dev>-sm8250-overlay.dts`, `<dev>-sm8250.dtsi`, `<dev>-pinctrl.dtsi`,
`<dev>-audio-overlay.dtsi`, `<dev>-sm8250-camera-sensor-mtp.dtsi`. Plus:

| board | camera-board | battery data | jeita | extra |
|-------|--------------|--------------|-------|-------|
| alioth | YES | fg-gen4-batterydata-alioth-{FMT-4520mah,GY-4520mah,sun-5000mah} | - | - |
| apollo | - | fg-gen4-batterydata-apollo-sun-5000mah | - | - |
| cas | - | batterydata-picasso-G7A{DEFAULT,NVTBM4P,SIBM4P}-4500mah | jeita-step-cfg-j1t | uses picasso-NAMED battery files |
| cmi | - | - | jeita-step-cfg-j1 | cmi-kona-camera-overlay.dtsi |
| dagu | YES | - | jeita-step-cfg-dagu | - |
| elish | YES | - | jeita-step-cfg-k81 | shares k81 with enuma |
| enuma | YES | - | jeita-step-cfg-k81 | shares k81 with elish |
| lmi | - | fg-gen4-batterydata-lmi-sun-4700mah | - | - |
| munch | YES | - | jeita-step-cfg-munch | - |
| psyche | - | - | jeita-step-cfg-psyche | - |
| thyme | - | - | - | - |
| umi | - | fg-gen4-batterydata-umi-{NVTBM4N-4780mah,gybm-4780mah} | - | - |

VERIFY each board's actual includes when importing (this table is from a first pass; the overlay
top file may also pull camera-sensor-mtp which pulls camera-board, etc.). Skip any dead file
(like pipa's unused jeita-step-cfg-pipa.dtsi).

## Quirks / decisions

- Subset-shared files (elish+enuma `jeita-step-cfg-k81`): put in a shared dir both include
  (e.g. `xiaomi/` beside the common dtsi), prefix `arm64/vendor/qcom/xiaomi/...`. Or duplicate
  into each board dir if simpler — prefer shared per the skill ("share what is still shared").
- cas's `batterydata-picasso-*`: battery profiles named "picasso" but used by cas; treat as cas
  siblings (cas/), NOT the sm7250 picasso board.
- EXCLUDE sm7250 boards (monet, picasso, vangogh) and their files (`xiaomi-sm7250-common.dtsi`,
  `picasso-*`, `monet-*`). The "cas" substring matches "piCASso" — use exact `<dev>-` prefixes.
- Other-SoC CAF files seen in the raw include scan (bengal*, lagoon*, lito*, scuba*, kona.dtsi,
  kona-v2.dtsi, kona-rumi.dtsi) come from over-broad matching or CAF internals; the sm8250 boards
  build on kona.dtb (via .dtbo-base) and include kona-pmic/sde/thermal/audio-overlay + smb1390/
  smb1398 + pm8008 + msm-audio-lpass + fg-gen4-batterydata-{alium,ascent} as needed (all CAF, in base).

## After all 13 dtbos build

Optionally do the skill's "Prove the overlay matches the OEM drop": decompile our dtbo and the
drop's dtbo (build the drop's DT with its own toolchain), diff ignoring phandles/__symbols__.
NOTE: dtc decompile of these overlays can hit `Assertion 'generate_fixups' failed` — a dtc quirk
with overlay local-fixups, not a bad blob (the kernel's own dtc build succeeds). Use the skill's
`-s -@ -A` flags; if it still asserts, compare via the build instead.
