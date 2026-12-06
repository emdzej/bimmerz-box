# C6 co-processor firmware update: plan

Status: **planned, not built** (2026-12-06). Replaces the sketch in [firmware.md §11.3](firmware.md#113-c6-radio-firmware-not-yet-implemented).

## Why

The P4 reaches Wi-Fi/BLE through the ESP32-C6 over SDIO (ESP-Hosted). Since the ESP-IDF 6.1 port the P4 side
is ESP-Hosted **3.1.0** (`espressif/esp_hosted >= 2.11`, pulled by `esp_wifi_remote ~1.6.5`). Waveshare boards
ship the C6 with a **1.4.x** co-processor image. ESP-Hosted's compatibility table (`docs/migration.md` in the
component) lists host 3.x + co-processor 1.x/2.x as *back-compatible, upgrade recommended*. So updating the C6 is
not required to boot, but it is the supported pairing, and the dongle (phase 3) needs a way to ship C6 fixes
without a flashing rig.

## Goal

Update the C6 firmware from the P4, over the existing SDIO link, from the settings UI, the same way the P4
firmware is updated today (`POST /settings/ota/firmware`, §11.1). No USB/UART access to the C6 needed.

## How ESP-Hosted does it (3.1.0)

Host API, `eh_host_cp_ota.h` (feature `eh_host_feat_system`):

| Call | Purpose |
|---|---|
| `eh_host_sys_get_cp_fw_version(&ver)` | read the co-processor's ESP-Hosted version (major/minor/patch) |
| `eh_host_cp_ota_begin()` | start an update on the C6 |
| `eh_host_cp_ota_write(data, len)` | send a chunk (the example uses 1500-byte chunks) |
| `eh_host_cp_ota_end()` | finish and verify on the C6 |
| `eh_host_cp_ota_activate()` | switch the C6 to the new image; **co-processor ≥ 2.6.0 only** |

After `activate`, the host must deinit (`eh_host_deinit()`), wait **≥ 2 s** and restart, or the C6's
bootloader rollback reverts the update (the example measures ~600 ms for the C6 to restart). Older co-processors
without `activate` switch image on their own reboot.

Reference implementation: `managed_components/espressif__esp_hosted/examples/ota/coprocessor_ota/`. Its
`mcu_host/components/ota_partition` reads the image from a raw flash partition, checks the ESP image header and
`esp_app_desc_t`, and streams it with the calls above. That "partition" method matches our `c6_fw` slot.

## Design

1. **Image** — the C6 co-processor build from ESP-Hosted's `cp/` (any example, e.g. `examples/wifi/sta/cp`),
   target `esp32c6`, transport SDIO, **built with the OTA partition table** (`cp/partitions_eh_cp_ota_4m.csv` or
   `_2m`, matching the C6's flash size). Same SDIO bus width and packet/streaming mode as the P4 side.
   Published as a release asset next to the P4 bins (CI job: build `cp/` for esp32c6).
2. **Upload** — `POST /settings/ota/c6` (new handler in `ota_manager`), streaming the body into the `c6_fw` data
   partition (`0xe20000`, 1 MB) with `esp_partition_erase_range` + `esp_partition_write`, then checking the
   image header magic and `esp_app_desc_t` before anything is sent to the C6.
3. **Push** — `c6_host_update_from_partition()` (new, in `c6_host`): version check, then
   `eh_host_cp_ota_begin` → `write` (chunked reads from `c6_fw`) → `end` → `activate` (if the C6 is ≥ 2.6.0) →
   `eh_host_deinit` → 2 s delay → `esp_restart()`.
4. **UI** — the settings page shows the C6's version (`eh_host_sys_get_cp_fw_version`) next to the P4's, and an
   upload control for the C6 image. Progress via the existing log bus.
5. **Safety** — refuse when the image magic or target chip is wrong, when `c6_fw` is too small, or when a P4
   update is in progress. Keep the image in `c6_fw` after flashing so a failed push can be retried without a
   re-upload.

## Open questions (check on the bench before building)

- **Does the preflashed 1.4.x C6 accept `begin/write/end` at all, and is its partition table OTA-capable?** If
  not, the **first** update has to be wired (UART/boot pins, `eh.py -p <C6_PORT> flash`, see the troubleshooting
  guide); OTA works from then on.
- **Image size vs `c6_fw` (1 MB).** A Wi-Fi + BLE co-processor image may not fit. If it doesn't, merge `c6_fw`
  with the adjacent `spare` slot (`0xf30000`, 832 KB) into ~1.8 MB. That is a partition-table change, so it needs a
  full wired flash of the P4 once and can't be shipped by OTA.
- **C6 flash size** on the Waveshare DEV-KIT / WiFi6 boards and the dongle (picks the 2 MB vs 4 MB `cp/` table).
- **How the Waveshare boards expose the C6's UART/boot pins** (needed for the wired first flash if the answer
  to the first question is no).
- Signing: the P4 OTA has no signature check yet (§11.2); the C6 path inherits that gap until it's fixed.

## Bench verification

1. Today's firmware (host 3.1.0) against the preflashed 1.4.x C6: Wi-Fi associates, BLE works.
2. Wired flash of a 3.x `cp/` image; repeat 1.
3. OTA a second 3.x build through `POST /settings/ota/c6`; the version changes, Wi-Fi comes back after the
   restart, and a power cycle keeps the new version (no rollback).
4. Upload a corrupt image: refused before anything is sent to the C6.
