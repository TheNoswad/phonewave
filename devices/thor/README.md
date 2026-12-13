# Amazon Kindle Fire HDX 7 (thor)

The 2013 Kindle Fire HDX 7 (C9R6QM), on APQ8074, runs linux-perpetua as a
32-bit (arm) device. The kernel is RAM-booted with `fastboot boot`; the root
filesystem is on `userdata` (mmcblk0p23). The device is being brought up on
Arch Linux ARM (armv7h) ahead of a Denial build for armv7: the files here are
what that image installs, in the paths the phonewave image uses.

Private inputs live in the vault, `${PHONEWAVE_VAULT:-device-vault}/thor`
(next to phonewave): firmware/rootfs/ the firmware installed under
/usr/lib/firmware, SHA256SUMS-pinned, its origin in ORIGIN.txt.

## Partitions

Nothing is flashed. Never write aboot, sbl1, rpm, tz, dbi or DDR, and keep
persist, persistbackup, modemst1, modemst2 and fsg: they are this unit's
calibration and cannot be recreated.

## Wi-Fi

An Atheros AR6004 (hw 3.0) on the SoC's HSIC port, driven by mainline
ath6kl_usb. The kernel powers it (pm8941 GPIO 33, L19 at 3.3 V) and
enumerates it at boot.

Firmware, from the vault's firmware/rootfs/ into /usr/lib/firmware:

- `ath6k/AR6004/hw3.0/bdata.bin`: the stock FCC board data, unchanged.
- `ath6k/AR6004/hw3.0/fw-4.bin`: the stock `fw.ram.bin` (3.5.0.574) wrapped
  by `tools/mkfw-ath6kl.py fw.ram.bin fw-4.bin 3.5.0.574 16,17`. Raw, mainline
  loads it without capabilities and the 4-way handshake never completes;
  the script says why each capability is needed.

MAC address: the chip has none of its own; the bootloader passes the one
Amazon assigned in the IDME node of the device tree. `thor-wifi-mac.service`
(sysinit) writes it to /run/thor-wifi/softmac.bin, which
`/usr/lib/firmware/updates/ath6k/AR6004/hw3.0/softmac.bin` points at, and
ath6kl writes it into the board data (a linux-perpetua ath6kl change). Without
it every unit has the board data's shared 00:03:7f:20:a2:74. radio-addr does
not apply: ath6kl cannot change its address after the firmware boots.

Regulatory domain: wireless-regdb's /etc/conf.d/wireless-regdom names none,
so the card stays on the world domain until a country is set there.

Networking is NetworkManager with wpa_supplicant, as in the image. Boot to
connected takes about 25 s. Unloading and loading ath6kl_usb works, also
while connected.

Known: about one connection in five, the access point repeats message 3 of
the 4-way handshake and then deauthenticates (reason 15); the next attempt
connects, about 7 s later. The tablet's message 4 reaches the driver every
time. On the test access point it happened with NetworkManager and with iwd,
not with a bare wpa_supplicant (0 in 70), and no driver-side change to the
order or timing of key installation, data frames or the connect parameters
removed it. The firmware sometimes takes 30 to 140 ms to accept data frames
right after association, about as often as the failures happen, so the
current explanation is a late first message 4, after which every
retransmission goes out encrypted.
