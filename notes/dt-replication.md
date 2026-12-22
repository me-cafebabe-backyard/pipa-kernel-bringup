# DT replication checklist for the other 12 boards

pipa is DONE and is the reference (see its commit + notes/dt-overlay-design.md). Replicate the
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
