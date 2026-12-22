# Devices in scope (Xiaomi SM8250, from pipa-t-oss drop)

All 13 are to be imported (user directive: every xiaomi sm8250 device in the pipa drop).

| codename | CONFIG_MACH_XIAOMI_* | market name(s) | class |
|----------|----------------------|----------------|-------|
| alioth | ALIOTH | Redmi K40 / POCO F3 / Mi 11X | phone |
| apollo | APOLLO | Mi 10T / Mi 10T Pro / Redmi K30S Ultra | phone |
| cas | CAS | Mi 10 Ultra | phone |
| cmi | CMI | Mi 10 Pro | phone |
| dagu | DAGU | Xiaomi Pad 5 Pro 12.4 | tablet |
| elish | ELISH | Xiaomi Pad 5 Pro Wi-Fi | tablet |
| enuma | ENUMA | Xiaomi Pad 5 Pro 5G | tablet |
| lmi | LMI | Redmi K30 Pro / POCO F2 Pro | phone |
| munch | MUNCH | Redmi K40S / POCO F4 | phone |
| pipa | PIPA | Xiaomi Pad 6 | tablet |
| psyche | PSYCHE | Xiaomi 12X | phone |
| thyme | THYME | Mi 10S | phone |
| umi | UMI | Mi 10 | phone |

Market names for alioth..umi confirmed from the existing project's
`drivers/platform/xiaomi/Kconfig`. pipa = Xiaomi Pad 6 (Snapdragon 870 = SM8250-AC).

## Excluded (present in drop but not SM8250)

- monet, picasso, vangogh = SM7250 devices -> out of scope for this sm8250 tree.

## Per-device DT files available in the vendor-DT drop (qcom/)

For each `<dev>`: `<dev>-sm8250.dtsi`, `<dev>-sm8250-overlay.dts`, `<dev>-pinctrl.dtsi`.
Most also have `<dev>-audio-overlay.dtsi`, `<dev>-sm8250-camera-board.dtsi`,
`<dev>-sm8250-camera-sensor-mtp.dtsi`, and battery/charger dtsi
(`fg-gen4-batterydata-*`, `jeita-step-cfg-*`). Shared: `xiaomi-sm8250-common.dtsi`.
Exact per-device file inventory to be enumerated when building the overlay tree.
