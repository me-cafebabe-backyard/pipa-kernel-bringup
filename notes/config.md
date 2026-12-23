# Config delta analysis (pipa)

Source of truth: `git diff <drop>:arch/arm64/configs/vendor/kona-perf_defconfig
<drop>:arch/arm64/configs/vendor/pipa_user_defconfig` (both on the SAME CAF base, so this is
purely pipa's config intent, no CAF-version noise). Full delta saved at `data/pipa_cfg_delta.txt`
(raw +/- lines, 186 lines).

## The drop ships ONLY pipa's defconfig

- Kernel drop configs: only `vendor/pipa_user_defconfig` is device-specific.
- No `umi/alioth/...`_defconfig in the drop.
- BUT the drop's kernel Kconfig has per-device charger symbols for a subset:
  `QPNP_SMB5_{CAS,DAGU,MUNCH,PIPA,POUSSIN,PSYCHE}`, `QPNP_FG_GEN4_PIPA`,
  `BQ2597X_CHARGE_PUMP_{DAGU,PIPA,STANDALONE}`. (Note `poussin` = a device with NO DT in the
  drop; ignore.) Most other devices have no dedicated symbol here.
- GAP: per-device kernel config SELECTIONS for the other 12 devices are not in this drop.
  Only their DTs are. -> QUESTION for user (see STATUS "Open questions"):
  For the 12 non-pipa devices, derive their `.config` fragments from where?
  (a) existing mikona project fragments, (b) each device's own OEM drop, (c) leave them as
  MACH-select stubs for now. pipa gets full enablement from this drop regardless.

## pipa delta classification (preliminary)

Xiaomi-common (candidates for `sm8250-common.config`):
- Touch/feature: TOUCHSCREEN_XIAOMI_TOUCHFEATURE, LAST_TOUCH_EVENTS, TOUCHSCREEN_*_DEBUG_FS,
  MMHARDWARE_OTHER_DETECTION, HWCONF_MANAGER
- Platform/misc: SF_BINDER, XLOGCHAR, BOOTUP_RECLAIM, USB_SPEEDUP, PERF_CRITICAL_RT_TASK,
  DAGU_PORT_ALIASES(?), FIRE_WATCHDOG, DUMP_ALL_STACKS, IOMMU_DEBUG_TRACKING
- FS/security: F2FS_FS_COMPRESSION, EROFS_FS, SECURITY_PERF_EVENTS_RESTRICT, PSTORE*,
  CRYPTO_CHACHA20POLY1305
- Debug/logging off: DEBUG_FS off, DYNAMIC_DEBUG, TTY_PRINTK, LOG_BUF_SHIFT=21
- Module signing off: MODULE_SIG / MODULE_SIG_SHA512 "is not set" (custom-ROM friendly)

pipa-specific (candidates for `pipa.config`):
- CONFIG_MACH_XIAOMI_PIPA=y (new symbol we define)
- Charger/fuel-gauge/battery: QPNP_SMB5_PIPA, QPNP_FG_GEN4_PIPA, BQ2597X_CHARGE_PUMP_PIPA,
  ONEWIRE_GPIO_PIPA, BATT_VERIFY, BATT_VERIFY_BY_DS28E16_PIPA, DUAL_BQ2597X, JEITA (DT)
- Display/backlight: BACKLIGHT_KTZ8866
- Touch panel: TOUCHSCREEN_HIMAX_* (HX83121 = pipa panel), TOUCHSCREEN_NVT_*,
  NT36532_HOSTDL_SPI, TOUCHSCREEN_SUPPORT_NEW_GAME_MODE, NEW_PEN_CONNECT_STRATEGY
- Serial: SERIAL_MSM_GENI_ELISH (shared w/ elish), SERIAL_MSM_GENI_CONSOLE
- USB: USB_DAGU, USB_PD_POLICY_DAGU, NO_PS_USB3 (the dagu usb subsystem — see drivers.md)
- Input misc: INPUT_AW8697_HAPTIC, IRKEY/IR_SPI/LIRC/RC_* (IR blaster), HID_WACOM (pen),
  KEYBOARD_NANO_8030_V2 (keyboard accessory), AIROHA_GPS
- Wireless: CNSS_QCA6390

Ambiguous / needs care (verify against base + DT):
- SERIAL_MSM_GENI: base has `=y`; pipa comments it and uses `SERIAL_MSM_GENI_ELISH`. Confirm.
- Many `-CONFIG_x=y` removals are Xiaomi disabling CAF/XR features not on these devices
  (WIL6210, MSM_11AD, WIGIG, XR_SMRTVWR, MEMORY_HOTPLUG, NVM_PBLK, APPARMOR, ESOC,
  HID_PLAYSTATION/SONY_FF, USB_SERIAL_*, AQFWD, DM_CRYPT, PINCTRL_SX150X, CH101_I2C,
  ADS7052, ARM_DSU_PMU, QCOM_MEM_OFFLINE, OVERRIDE_MEMORY_LIMIT, TOUCHSCREEN_FTS,
  INPUT_QTI_HAPTICS, VIDEO_V4L2_VIDEOBUF2_CORE). In fragment form these become
  `# CONFIG_x is not set` or `=n`.
- CONFIG_CMDLINE differs (base "cgroup_disable=pressure" vs pipa "ramoops_memreserve=4M");
  LineageOS sets cmdline elsewhere — verify we don't fight the device tree's BOARD_CMDLINE.

NOTE: fragments express deltas; a `# CONFIG_x is not set` line in a fragment DISABLES a base
`=y`. merge_config.sh applies fragments over the base .config.
