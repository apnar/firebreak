# Unlocking

firebreak takes an Echo from stock Fire OS 6 to a rooted one. It polls
the Echo every 2 seconds, does the stage for the state it finds, and stops when
the Echo is in the state its optional target names. The table gives the stages
for the default, `unlock fireos6`; [Targets](#targets) has the
others, and [Back to stock](#back-to-stock-the-stock-target) the `stock` target.
[Each device](#each-device) holds what is true of one device alone.

| state | how it is recognized | what the run does |
| --- | --- | --- |
| stock-booted | `adb get-state` says `unauthorized`, or Fire OS 6 without root | prints the fastboot gesture, and the + gesture for a Dot already on amonet v2.0.0 |
| stock-fastboot | `unlock_status` is `false`, and `lk_build_desc` is none of the two below | the device's fastbrick |
| stock-fireos5-fastboot | `unlock_status` is `false`, and `lk_build_desc` is the device's Fire OS 5 chain's, `f379dba-20170906_000423` on a Dot, which that chain keeps: Fire OS 5's own fastboot, locked, on a stock Dot or one on the chain. A device that declares no chain cannot reach it | the same |
| bootrom | no adb or fastboot, and USB holds `0e8d:0003` | nothing: a chain goes in through the payload there, which `unlock` and `stock` write |
| preloader | no adb or fastboot, and USB holds `0e8d:2000` | waits: every boot passes through this for about 0.8 s. One that never leaves it needs the test point |
| emos | no adb or fastboot, and one serial port with USB ID `1949:2007` | `/init recovery` at emOS's serial console |
| no-system | adb answers as `device`, and `adb shell` fails with `exec '/system/bin/sh' failed` | `adb reboot recovery`, for every target |
| unlocked-booted | Fire OS 6, and `id` or `su -c id` answers uid 0 | `adb reboot recovery`, or on a donut `boot-recovery` in `misc` and a plain reboot, into the device's own TWRP; ends an `unlock fireos6` run |
| unlocked-twrp | unlocked, `lk_build_desc` is not the device's Fire OS 5 chain's, `mtp` in `sys.usb.config` | moves boot in the table to make room for that chain, then reboots so the kernel rereads it |
| amonet-twrp-boot-moved | unlocked-twrp, and `sgdisk --print` lists `boot_a_x`, the boot moved layout's name | writes the Fire OS 5 chain and Fire OS 5.5.5.4, preloader last |
| unlocked-fastboot | unlocked, `lk_build_desc` is not the device's Fire OS 5 chain's | starts the device's own TWRP where the bootloader is the one its unlock declares, and downgrades to its Fire OS 5 chain through the bootrom where it is not |
| amonet-fireos5-fastboot | `unlock_status` is `true`, and `lk_build_desc` is the Fire OS 5 chain's | that chain's TEE and its TWRP, 3.7.0_9-bboe2 on a Dot, then recovery |
| amonet-fireos5-twrp | recovery, the Fire OS 5 chain's `lk_build_desc`, a `ro.twrp.version` that is not the chain's, `mtp` in `sys.usb.config` | writes the chain's TWRP to `recovery`, reboots into it |
| amonet-fireos5-bboe-twrp | recovery, the Fire OS 5 chain's `lk_build_desc` and its `ro.twrp.version`, `mtp` in `sys.usb.config` | Fire OS 5.5.5.4, boot and /system patches, Magisk 17.3 |
| amonet-fireos5-bboe-booted, rooted | `sys.boot_completed` is 1 and `id` or `su -c id` answers uid 0; `recovery` hashes as the Fire OS 5 chain's TWRP, or as anything else | the target's state: hides the updater and checks it; another: writes the target's TWRP to `recovery` |

- The four amonet-fireos5 states and stock-fireos5-fastboot are a device's Fire
  OS 5 chain, which only biscuit declares: its LK, the TWRP it installs, that
  TWRP's hash, and the unlock that writes it. No state names an amonet version,
  because a version is only unique to one device: biscuit's chain is amonet
  v1.1.0 and radar has no v1.1.0 at all. The probe asks the chain of the device
  the target names, or of every device that declares one where no target has
  named it yet, as in a `report` before it says which Echo this is. A device
  without one, radar and crown, reads the amonet states instead, and a locked
  one reads stock-fastboot rather than stock-fireos5-fastboot.
- A probe can land part way through a boot. TWRP answers adb before it sets
  `ro.twrp.version`, and while USB drops for MTP, `adb shell` answers with
  adb's error text. Either would read as amonet v2.0.0's and start a downgrade.
  So an `lk_build_desc` not shaped like `f379dba-20170906_000423`, or a version
  not starting with a digit, reads as `starting`. The downgrade checks the
  shape too.
- An empty `lk_build_desc` would read as amonet v2.0.0's and repeat the
  downgrade, `boot0` erase included. So an empty or timed-out fastboot read,
  and any poll that times out, reads as `starting` too.
- A rooted Fire OS 6 Dot is on amonet v2.0.0, because Fire OS 6 has no root
  without the unlock. Its root is Magisk's `su`, or an `adbd` that runs as
  root and no `su` at all, which the XDA thread's `boot-root.zip` leaves. So
  the probe asks both. A rooted Fire OS 5 is asked both too: the Echo Spot's
  root is an `adbd` that runs as root, with no `su`.
- A Dot unlocked with amonet v2.0.0 that boots Fire OS 6 without root also
  answers `unauthorized`, so it reads as stock-booted. amonet v2.0.0 removes
  stock fastboot, and the action-button gesture on an amonet v2.0.0 Dot was
  never tried. So the message also names + at power-on, which starts v2.0.0's
  TWRP.
- On a stock Dot with LK `63cb91b`, 2026-10-12, the gesture on one USB port
  of a Mac laptop left a solid blue ring, and the Dot showed nothing on USB.
  On another port the same gesture gave a green ring and fastboot. The same
  day, from stock 8149, the gesture on the first port went green, so the
  cause is not known. The gesture's message says to try again or try another
  port when the ring stays solid blue.
- `su` answers about 27 seconds into Fire OS 5's first boot, while
  `dumpsys package` still answers `Can't find service: package`. So rooted
  also needs `sys.boot_completed` to be 1.
- A Dot whose `/system` write stopped part way starts Fire OS 5's kernel, and
  the ramdisk's adbd answers as `device`. There is no shell, so `adb shell`
  fails with `exec '/system/bin/sh' failed`, and Fire OS never finishes. A run
  that waited for it as `booted` stopped after 10 minutes. So that answer reads
  as no-system, and the run reboots the Dot into recovery. adbd does that with
  no shell, and the rerun's TWRP stage writes `/system` again. Within one run
  it cannot happen: the write that stops part way stops the run.
- A sound boot does not give that answer. Fire OS 5's `init.rc` runs
  `mount_all` in `on fs`, and starts adbd later, with `class_start core` in
  `on boot`. Fire OS 6's adbd is `disabled` and starts from the
  `sys.usb.config` triggers, which run after `late-init`, and `init.aosp.rc`
  has `/system` mounted by the end of its `fs` stage.
- adbd's other wording of the failure, if one exists, reads as booted, as
  before. That costs the 10-minute wait, not a wrong reboot.
- Each state is acted on at most once per run, so a stale read cannot repeat a
  stage. The downgrade ends with amonet-fireos5-fastboot's stage, and counts as
  both.
- That stage needs amonet's fastboot, and the bootrom step does not always
  leave the Dot in it. On a resumed run reported from Windows the step wrote
  v1.1.0 and the Dot came back in v1's own **locked** fastboot: a solid green
  ring, `unlock_status` `false`, and `restricted on locked hw` from the first
  `fastboot flash`, which is all a locked LK answers. So the stage reads
  `unlock_status` first and returns where it is `false`, and a stage that
  returns that way counts none of the states it would otherwise pass. That
  leaves stock-fireos5-fastboot's own stage to unlock the Dot again, where the
  once-per-run rule would otherwise have the run wait out its 10 minutes on a
  state already counted. The chain then goes in from v2.0.0's TWRP, which is
  the route a rerun took to rooted Fire OS 5 in 7 min 45 s.
- Why the Dot came back locked is not known. Its table already held
  `boot_a_x`, so the surgery had finished, and the preloader and LK were
  v1.1.0's. What that leaves is the microloader in amonet's own `boot_a` and
  `boot_b`, or the boot control block.
- The script waits without limit for an Echo and for the fastboot gesture. Any
  other state unchanged for 10 minutes stops it, and the next run redoes that
  stage.
- Rooting formats userdata. A registered Echo loses its Wi-Fi and its Alexa
  registration, and finishes in setup mode.
- After boot0 is erased the Echo shows up only as the bootrom's serial port,
  which no probe sees. A run that erases boot0 records that for itself, in
  memory, from just before the erase until boot0 is written back: amonet's
  `Reboot to unlocked fastboot`, or the Echo seen booted or in fastboot, which
  only a preloader in boot0 reaches. TWRP does not count, because it keeps
  running from RAM after the restore to stock clears boot0. Nothing is written
  to the cache, so the next run starts over and reads the Echo instead.
- Which chain the bootrom writes follows the target, and nothing else.
  `unlock fireos5` takes amonet v1.1.0's, which is its goal. `stock` and
  `unlock fireos6` take amonet v2.0.1's and continue from v2's TWRP, which saves
  them the hop: v1.1.0's chain bought nothing but a recovery, on the boot-moved
  table a restore then has to undo, and the one reported Dot that came back
  **locked** from a bootrom step came back from that chain.
- The short does not come into that choice. It decides how the bootrom is
  reached, and every part of it -- the port listing, the countdown, the missed
  shorts -- is done before the payload runs, where the chain is a plan the
  payload carries out with the short already off. The one thing the two share
  is the boot0 header clear, which `short` leans on for its marker below and
  which both chains have in front.
- v2.0.1's chain from the bootrom is amonet's own `bootrom-step.sh`, which runs
  `modules/main.py`: the table reverted to stock, the RPMB zeroed, `tz.img` to
  `tee2`, `lk.bin` to both slots, kaeru to `expdb`, `tee-payload.bin` to
  `tee1`, the preloader to boot0, `FASTBOOT_PLEASE` in `misc`, then a reboot.
  That is `UNLOCK_TO_FIREOS6`'s plan step for step. **Read from amonet's
  script, not measured through firebreak's own payload.**
- The one step firebreak adds in front is the boot0 header clear. biscuit's
  script writes the preloader late and leaves the old one in place until then,
  so a stop part way through leaves a Dot that starts a preloader its chain
  cannot follow, and only the eMMC short reaches that. With the header gone
  first, the same stop leaves the bootrom, which is what every other route
  here rests on. amonet-crown v2.0.1's `main.py` added that step for this
  reason -- "should the script stall" -- with the same `EMMC_BOOT` and zeros
  over 8 sectors that `ClearBoot0Header` writes, so the step is amonet's own
  fix carried back to biscuit.
- After v2.0.1's chain the run waits for any fastboot rather than for a
  bootloader version. amonet v2 patches the stock LK and keeps its build
  string, so `lk_build_desc` cannot tell its fastboot from a locked stock one;
  `unlock_status` can, and the stage that follows reads it. A Dot that comes
  back locked there is left to the fastbrick, as it is on v1.1.0's chain.
- That stage writes amonet v2's own TWRP to `recovery` and restarts into it,
  which is what v2.0.1's `fastboot-step.sh` does. A restore leaves whatever
  `recovery` already held, so the Echo cannot be trusted to have a TWRP there.
- Measured on a Dot, 2026-10-26, from `stock 5.5.0.3`, which parked it in its
  bootrom in 3 min 49 s over 19 steps: `unlock fireos6` joined that payload and
  wrote amonet v2.0.1's chain through it in 38 s. boot0's header cleared first,
  the RPMB was already zero and skipped, the table was already stock and
  needed no action, and the writes took `tee2` 10 s, both LK slots 5 s, kaeru
  2 s, `tee1` 6 s and the preloader 8 s. amonet's fastboot answered 8 s after
  the reboot, the gate matched, v2's TWRP went in, and TWRP was up 19 s later.
  The whole root to Fire OS 6 8146 took 5 min 16 s, against 6 min 05 s for the
  same pair through amonet v1.1.0.
- That run measures the gate's string. An amonet v2 Dot in its own fastboot
  reported `63cb91b-20221007_072309`, which the step that follows proves,
  because it wrote the TWRP rather than restarting alone.
- A run that finds no Echo runs the bootrom step again, without the erase. A
  run stopped inside amonet's payload leaves the Echo there, and the payload
  never restarts. The resume used to send every MediaTek port the payload's
  reboot command, `0xf00dd00d` then `0x3000`, and the Dot came back as its
  bootrom within 5 seconds; it now joins that payload instead, which costs no
  reboot and works whatever boot0 holds.
- On macOS, a run stopped 12 seconds into amonet's `tz` write resumed this
  way: amonet found the bootrom 4 seconds after the run started, and the root
  finished.
- From Linux, with boot0 erased, the resume continued after 30 seconds, twice,
  with no one touching the Dot. From macOS the bootrom gives one window per
  power-on: after `adb reboot` from TWRP it appeared 4 s later, stayed 40 s,
  and then showed nothing on USB for the 2.5 minutes watched. Only a replug
  opened another window.
- So a resume started inside that window needs no replug: a Dot was
  replugged, and a resume started 8 s after its bootrom appeared took that
  port. The reset command had reached the bootrom first, and the handshake
  still went through. A resume started after the window closes asks for the
  replug.
- A run stopped while amonet sends its payload, before the payload runs,
  leaves the bootrom inside its write command, waiting for the rest of the
  payload's words. The reset command reaches it as data. amonet's handshake
  sends `0xa0` and waits for `0x5f` with no limit, and the bootrom echoes a
  word only after 4 bytes, so 3 reads in 4 wait out amonet's 5-second
  timeout. Stopped 0.3 s into a 0.8 s send, about 12 KB were left: 12 hours
  of handshake. The run had disabled the watchdog, so only a power cycle
  clears it.
- So the handshake gives up after 10 seconds without `0x5f`, where a live
  bootrom answers in about 2 ms. The run then asks for a replug, waits for
  the port to go and come back, and tries again. Under `short` it stops
  instead: a replug without the short brings up the preloader, and the
  Enter that ends amonet's short prompt has already been sent, so a second
  short would get no countdown. On a Dot stopped that way, the resume asked
  for the replug 10 s after it took the port, and the same run finished the
  root to the bboe TWRP in 9 min 6 s.
- The replug gets its own 10 minutes for the port to return, and the step
  stops 30 minutes after it starts. Without that cap, a bootrom that answers
  `0x5f` and nothing more is reopened every 10 seconds for good: a probe run
  reached 51 handshakes. On the erase route nothing else ends the run.

## Which device is plugged in

- Before a run that installs a target, firebreak names the device and refuses
  a target made for another one, before it downloads anything. `report`
  prints the same, and does not refuse. `write-test` does not check: it
  writes only `cache`, by name, on any device.
- It counts every USB device from MediaTek (`0e8d`) and Lab126 (`1949`), and
  from Google and HTC only the IDs an Echo uses: TWRP's `18d1:d001` and
  `18d1:4ee2`, and fastboot's `0bb4:0c01`. A phone in Android's generic
  `mtp,adb`, `18d1:4ee2`, still counts.
- Two Echo devices that name two different devices name none. A run stops
  before that matters, since it stops whenever more than one Echo is on USB.
- In fastboot it asks `getvar product`, which needs no authorization:
  `BISCUIT` or `RADAR`.
- Elsewhere it reads the USB product string, `iProduct`, which the host has
  even when adb answers `unauthorized`. Fire OS sets it to
  `ro.product.model`, and TWRP to its own model. biscuit is `AEOBC` in Fire
  OS 5 and 6, `Echo Dot (2nd Gen)` in v2.0.0's TWRP and bboe2, and `Echo Dot
  2nd Gen` in v1.1.0's TWRP 3.2.3. radar is `AEORD` and `Echo (2nd Gen)`.
  The vendor and product IDs are the same on both, so they cannot tell them
  apart.
- macOS reads `ioreg -a -l -p IOUSB`, Linux `/sys/bus/usb/devices`, and
  Windows `DEVPKEY_Device_BusReportedDeviceDesc` through PowerShell, which
  gives no manufacturer. Each read `AEOBC` from a Dot on Fire OS 6, the macOS
  one with adb `unauthorized`, where `adb devices -l` gives no model. The
  read took about 0.05 s on macOS and 0.8 s on Windows. radar's strings are
  read from its images, not from a radar.
- When no USB product names the device and adb answers in a recovery or in
  Fire OS, it asks `ro.product.device`. One radar's TWRP 3.7.0_9-0 gave only
  `Echo` on USB, so without this a run on it waited for a name that never
  came. The Echo Spot's Fire OS 5 gives `Alexa` on USB, so a rooted Spot is
  named only over adb. An Echo whose adb is `unauthorized` is not asked.
- A device that matches nothing, or no device, is let through: the checks
  before each write still guard it. The bootrom and the preloader name no
  product, so an Echo that shows no light is left to the bootrom step's own
  check.
- Two devices can have a target of the same name: `stock`, `fireos5`,
  `fireos6`, and the default when no target is named. Then the device found
  chooses which one runs. Until one is found, the run waits, as it waits for
  an Echo, and says once that an Echo that shows no light never names one. It
  never guesses: each unlock writes a preloader made for its own device, and
  nothing here has run one device's preloader on another. A target name that
  only one device has is checked as above.
- An Echo in its bootrom names no device on USB, and carries the answer in
  its own flash: `lk_a` and `lk_b` hold `product`. So where the target name is
  one two devices share, a run that reads `bootrom` reads that bootloader
  before it chooses the target. It joins a payload that
  already holds the bootrom, and starts one where none does. Such a run was
  going to exploit that bootrom anyway, so the read costs nothing: the chain
  step joins the same payload rather than starting another. The read happens
  before the target is chosen, so a run that ends in a refusal, as `unlock
  fireos5` on a radar does, has run the payload before it refuses.
- Nothing in the cache names the Echo any more, and nothing on the command
  line does either: `--device` is `short`'s alone. A bootloader that names no
  product, or a partition table that does not read, leaves a run with no name,
  and it stops rather than take one from the person running it. A read that
  failed says why, as a warning that names the read: the user area, the
  table, its checksums, or `lk_a` or `lk_b`, with the read's own error. A run
  that already knows the device from a USB product or a marker prints the
  same warning and carries on. On 2026-11-19 a user's Dot, dark after an
  unlock that did not finish, stopped this way from its bootrom with only
  "skip" against the step, and nothing said whether the table or the USB link
  failed. Two Echo devices swapped between runs are each named by their own
  flash. `short` is the exception because where the test point is differs by
  device, and the run has to say that before any bootrom answers.
- In fastboot, the report also prints `antirback_pl_version`,
  `antirback_tee_version` and `antirback_lk_version`.
- The report copies what follows its request for help to the clipboard,
  where the computer has one: `pbcopy` on macOS, `clip` on Windows, and on
  Linux `wl-copy` under Wayland or `xclip` or `xsel` under X. `clip` takes
  UTF-16LE with no byte order mark; the others take UTF-8. Measured on
  Windows 11 by reading the clipboard back: with a mark, `clip` keeps it as a
  character at the start, and UTF-8 garbles any character past ASCII. Over
  ssh it copies nothing, because the tools there fill the remote computer's
  clipboard, not the user's. A failed copy says nothing: the report is on
  screen either way. The copy cannot hold the output of the run that failed,
  which came from another command, so the report asks for that as well.
- The report shows only the first 4 characters of a serial number. Amazon's
  start with a prefix that may name the device type: `G090` on every biscuit
  seen here.
- The report reads the eMMC's wear from its raw EXT_CSD in debugfs, at
  `mmc0/mmc0:*/ext_csd`, because the biscuit's kernel has no `rev` in sysfs.
  TWRP does not mount debugfs, though its kernel has it, so the report mounts
  its own copy in `/tmp` for the read and takes it down after. It decodes
  the revision, byte 192, and the wear fields, bytes 267 to 269, which eMMC
  5.0, revision 7, defined. On an older card
  those bytes are reserved, and the kernel's `life_time` shows `0x00 0x00`
  whatever they hold, so the report labels them as such rather than as wear.
  Measured on 2026-11-25 over network adb on eight Echoes, from Fire OS: the
  read works on biscuit, radar and donut. Five Samsung cards are revision 7,
  with pre-EOL 1 and life estimates from 1 to 3. Three Micron cards are
  revision 6 and hold 1 there, then 4 and 2, 8 and 5, and 9 and 7; the
  highest are on a test biscuit and a radar in daily use, which fits those bytes
  being Micron's own counters, but no standard says so. The donut's SK Hynix
  card is revision 6 and holds 0 in all three. None of these predicts a card
  whose firmware locks it read-only.

## A Dot on emOS

- EchoMuse's emOS replaces Fire OS's boot image with its own init. It runs no
  adbd, so adb and fastboot see nothing. Its init offers a root shell on a
  USB serial port instead: `1949:2007`, named `EchoMuse` and `emOS`, with the
  Dot's serial number. Measured on a Dot with emOS 0.10 on amonet v2.0.0.
- That shell's `/init recovery` reboots into the bootloader's TWRP, and the
  port goes away within a second. From v2.0.0's TWRP, 20 s later, the root
  continues as from unlocked-twrp. `stock` takes the same path: from emOS
  0.10 on amonet v1.1.0 with TWRP 3.7.0_9-bboe2 it restored 8146 in 3 min
  3 s.
- Finding the port by USB ID needs pyserial, so the probe runs a child that
  imports it. It runs only when adb lists no Dot.
- A port that will not open, as on Linux without the udev `tty` line, stops
  the run with the rules and the commands that add them.
- A program that has the port open keeps firebreak out. On macOS, with
  EchoMuse's wizard tab still open in Chrome after it installed emOS 0.10,
  2026-10-12, pyserial's open failed with errno 16, `EBUSY`. The run had
  printed Linux's udev commands, which do not apply. So `EBUSY` reads as
  busy. The udev commands are Linux's only, so any failed open off Linux
  reads as busy too. Windows was not measured. The message names the
  wizard's tab.
- The child opens the port and sends a newline. A prompt ending in `#` gets
  `/init recovery`. One ending in `password:` stops the run: EchoMuse's
  dashboard sets that password, and the user types the command or clears
  it. Nothing that matches in 5 seconds stops the run too.
- pyserial opens a port raw. A port left to echo, as a terminal opens one,
  feeds the shell its own output and every command returns 127.

## An Echo that shows no light

- A Dot whose preloader runs but never starts LK shows no light and offers
  no fastboot: only `0e8d:2000`, the preloader, for about a second every
  30 seconds. That cadence is biscuit's. Its boot0 is intact, so only the eMMC
  test-point short reaches the bootrom. `short` runs the bootrom step for
  it, with no erase.
- The preloader port is not only a failure sign. Measured on a radar on
  2026-10-27, every ordinary boot offers `0e8d:2000` for about 0.8 seconds
  before LK takes over, on three boots, one of them with a button held. It
  enumerates as `MediaTek` `MT65xx Preloader`, with no serial number, so the
  port tells one Echo from another no better than it tells a radar from a
  biscuit.
- Holding mic-mute at power-on latches that radar into a preloader loop: the
  same 0.8 second window every 3.74 seconds, over 41 appearances in 150
  seconds, with a dark ring and no adb. The button is read at start-up only,
  so the loop continues after it is released, and a power cycle with nothing
  held ends it. amonet v2.0.0 added this as its "Preloader USBDL recovery
  mode". The radar it was measured on runs amonet's own preloader, not
  Amazon's, so whether a stock Echo offers it is unread.
- Neither the gesture nor `FACTFACT` sent to the preloader reached fastboot.
  mtkclient's four ways to crash a preloader into the bootrom all failed on
  Amazon's: each came back as the preloader. Its register writes echoed but
  took no effect.
- The bootrom step takes only a port it can identify as the bootrom,
  `0e8d:0003`, vendor and product both, and skips a stock preloader's, which
  `short` reports as a missed short. amonet would otherwise take whichever
  port appears first.
- Before it resolves its plan, the step reads the first 512 KiB of `lk_a` and
  `lk_b` over the payload, so the wrong device hears that first. Each LK
  names its fastboot product as `\0product\0NAME\0`: `BISCUIT` in every
  biscuit LK, stock Fire OS 5.5.0.3 to 8149 and amonet v1.1.0's and v2.0.0's,
  and `RADAR` in every radar LK, each by 0x4c000. The step refuses an LK that
  names another product, and refuses when neither names `BISCUIT`. One LK is
  enough, because the plan writes `lk_a`, then `lk_b`, so a run cut short
  leaves the other whole. It looks only on a table whose CRCs pass; a torn
  table continues to the plan, which refuses it.
- Nothing else in this step can tell a biscuit from an Echo (2nd Generation):
  its table has biscuit's 16 partitions and the same bootrom answers. Without
  the check, `short` on a radar that shows no light would write biscuit's
  amonet v1.1.0 chain, preloader included.
- A radar reached its bootrom on 2026-10-27, so the sentence above is no
  longer read from the code alone. Both are MT8163, and amonet ships one
  `brom-payload/build/payload.bin` for both, 20060 bytes, byte for byte the
  same. That payload ran on the radar and reported `BROM USBDL is enabled`,
  which `check_brom` reads from devinfo at `0x10206060`, bit 8. Not every Echo
  is said to have that bit clear: the Echo Show 5 of either generation, and the
  Dot 3rd Generation, are reported to have no bootrom USBDL at all, which would
  make a brick on those permanent. The fuse is per product, so a shared SoC
  settles nothing on its own.
- That report does not hold for the Dot 3rd Generation as written.
  kamakiri-donut v1.0.0 drives `0e8d:0003` over raw USB, and its own
  `main.py` clears boot0's header before it writes anything so that a stalled
  run reaches the bootrom without a short. A bootrom that answers is a brick
  that can be undone. Nothing here has read a donut's fuse, so what the bit
  says on that device is still unknown, and the claim is kept above rather
  than deleted.
- kamakiri-donut v1.0.0 starts its payload through USB control transfers, not
  through the bootrom's write-words command. It sends a CDC `SET_LINE_CODING`
  of 11 bytes where the descriptor declares 7, reads nine bytes of the
  configuration descriptor to trigger it, and repeats the pair to walk a saved
  pointer one byte at a time. That gives it the bootrom's `cmd_da` as an
  arbitrary read and write, which places its stage1 at `0x100A00`. A serial
  port sends no control transfer, so pyserial cannot carry this step whatever
  else is reshaped. The GCPU route is no way around it: a donut refuses the
  engine's own registers, measured in
  [measurements.md](measurements.md#an-echo-dot-3rd-generation-in-its-bootrom).
- Its payload is two stages, where amonet ships one. stage1 answers
  `\xa1\xa2\xa3\xa4` and takes two framed commands: `0x4000` loads stage2 at
  `0x201000`, and `0x4001` jumps to it. stage2 then answers
  `\xb1\xb2\xb3\xb4` and speaks amonet's payload protocol, including
  biscuit's `0x1003`, `0x1004` and `0x5000`. It adds `0x3001` to kick the
  watchdog and `0x6000` to set the fastboot flag. So the two stages cost a
  loader, not a protocol.
- One write of `0x22000000` to `0x10007000` does not hold donut's watchdog as
  it holds biscuit's. The kit writes `0x1971` to `0x10007008` every second
  before the exploit, and kicks through `0x3001` after every batch of blocks.
- `bin/lk-donut.bin` holds `DONUT\0` at `0x2c0c4`, after an RSA exponent, and
  holds no `\0product\0DONUT\0` anywhere. So the product check above would
  refuse a donut rather than name it, where amonet's own `bin/lk.bin` holds
  `\0product\0BISCUIT\0` for biscuit and `\0product\0RADAR\0` for radar. The
  kit writes this LK byte for byte for 4769 and later, so it is a stock donut
  LK. All four readings are from v1.0.0's files on 2026-11-02; no donut ran
  them.
- It reads ports from pyserial's USB list and opens only the bootrom's, where
  amonet opened every port to see it. On Linux the preloader's
  `/dev/ttyACM*` is `dialout`'s, and the udev rule covers only `0e8d:0003`,
  so amonet's way would never see a missed short.
- It remembers each port by name and USB ID, and checks every port on each
  poll. The bootrom usually reuses the preloader's name: on Linux both are
  `/dev/ttyACM0`, and macOS names a port by its USB location. A port whose ID
  cannot be read yet, or that will not open yet, is looked at again on the
  next poll.
- The probe reads those two first from pyserial's port list and from libusb,
  then from the USB list the device names come from: `ioreg` on macOS,
  `/sys/bus/usb/devices` on Linux and `Get-PnpDevice -PresentOnly` on Windows,
  asked for Echo IDs alone. The USB list sees a bootrom that has no serial
  driver and no libusb. It is kept for a second, and for 10 on Windows, where
  it starts PowerShell and takes about 0.4 s on nether. A donut's bootrom
  stays on USB for about 4.6 s, whether the button is held for 1, 3 or 10 s,
  so a 10-second read hides it. On a Windows 11 host on 2026-11-29, a probe
  that read only the USB list missed 3 bootroms out of 3 with MediaTek's
  `cdc-acm.inf` installed. With it removed, Windows' own serial driver still
  gave the bootrom a port, and the probe caught a fourth bootrom only because
  its read happened to come just after the bootrom appeared. It then named
  that bootrom 5.6 s after it left. The port list and libusb each saw all 4
  within 60 ms. The two fast reads are not kept, and a preloader on the port
  list is believed before a bootrom the kept USB list still shows.
- A run that starts before the Echo is plugged in waits for it to say which
  device it is, and a bootrom says nothing until a handshake reaches it. That
  wait reads the port list and libusb every 0.25 s, and runs the full probe,
  with `fastboot devices` and the USB list, every 2 s. The quick reads leave
  out the USB list, whose PowerShell read on Windows can stall them for
  seconds; a bootrom only that list sees is still found by the full probe.
  Nothing checks during a full probe, so a probe's own length is still blind.
  The wait once slept 2 s and ran the full probe before each bootrom check, so
  on a slow Windows host the bootrom could be seen 4 s after it appeared. The
  handshake that names it came after one more full probe, and a donut's
  bootrom had left by then. Its button was still held, so it went on to
  fastboot. A user reported this on 1.6.1 in 2026-11 with 7 donuts in a row;
  plugging the donut in before starting firebreak got past it. A held donut
  that a handshake reaches stays in its bootrom, so only the time to that
  first handshake counts.
- The Windows USB list asks `Get-PnpDevice` for the Echo IDs alone: vendor
  `0e8d` or `1949`, and `0bb4:0c01`, `18d1:4ee2` and `18d1:d001`. It once
  listed every present device and asked PowerShell for each USB device's
  product string, one call each, about 0.1 s apiece on nether. On the same
  user's host in 2026-12 that read took 13 to 14 s, and a full probe holds one
  or two of them. Each time, the donut was plugged in during one, and its
  bootrom came and left unseen. On nether the narrower read takes about 0.4 s
  with no Echo attached, against about 1.1 s before. Every caller wanted only
  Echo IDs anyway.
- A preloader is not a failure. Every ordinary boot offers `0e8d:2000` for
  about 0.8 seconds before the bootloader takes over, so a run that polls
  through a reboot sees it in passing, and a 2-second poll misses it as often
  as not. What it says is that boot0 holds a preloader, which is true of a
  healthy Echo. Only a preloader that keeps coming back and never starts a
  bootloader is the failure, and nothing can tell those apart in one read. So
  `preloader` is a state a walk waits through, and a walk stuck in it for 10
  minutes is what names the test point.
- Which Echo a bootrom belongs to comes from the Echo, not from the cache.
  Once the payload runs, `bootrom` reads the partition table and up to 512 KiB
  of `lk_a` and `lk_b` over it, and takes the device whose product the
  bootloader names, as the chain write already does before it writes anything.
  Measured on a Dot, 2026-10-29: 2 s, against 5 s for the handshake and the
  payload before it.
  A run that finds a payload already holding the bootrom takes the same read,
  so a hold is reported by what the bootloader says rather than by what the
  last run wrote down. A marker's name is then a fallback for the words a
  message uses before any read, and nothing more: it never becomes the device
  the run believes in, so the bootloader read corrects it rather than arguing
  with it. A device the run was **given**, by a USB product or by `short`'s
  `--device`, is another matter: a bootloader that names a different one stops
  the run with nothing written, because something it was told is wrong. Two
  Echoes
  with erased boot0s and one marker between them land here, and the swapped one
  is named by its own bootloader. A torn table names no Echo, and the run
  carries on with what it had.
- Knowing a payload is already running is not in the probe, because that needs
  the port opened and its signature read. `bootrom` does that itself, and the
  markers keep their own job, which is to say what boot0 holds.
- A payload is asked what only a payload can answer: `bootrom` switches the
  eMMC to the user area through it and reads block 0, which has to end
  `55 aa`. No shorter question tells a payload from a bare bootrom, because a
  bootrom answers payload bytes of its own: measured on 2026-10-29, it
  returns each byte sent, plus one.

  ```text
  sent      f0 0d d0 0d | 00 00 50 00 | 00 20 10 00 | 00 00 00 04
  received  f1 0e d1 0e | 01 01 51 01 | 01 21 11 01 | 01 01 01 05
  ```

  A running payload answers that same read with `14 00 9f e5`, the first word
  of payload.bin, twice over. So a check on the length or the shape of an
  answer passes on a bare bootrom, and the handshake's own rule, that a
  bootrom echoes a byte as it is, does not hold before the handshake.
- Switching that area is not only how the probe asks. `bootrom.read` switches
  no area of its own, so a payload another run parked can be sitting on boot0,
  where a read of the partition table would read boot0's first sectors
  instead. The probe leaves every payload it finds on the user area, as the
  join that reads a table has always done.
- The probe takes 1.07 s where a payload answers and 5.03 s where none does,
  both measured. The bootrom pays the port's own 5 second timeout, because
  the read waits for a block that never comes.
- A whole payload frame sent at a bare bootrom costs the handshake behind it.
  Three runs on 2026-10-29 did that and then failed their first handshake, `no
  0x5f answered 0xa0 within 10 seconds`, taking 76 s, 79 s and one power cycle
  where a handshake alone takes about 5 s. The cost was time, not corruption:
  each frame asks for 516 bytes a bootrom never sends, so it waits out the 5
  second read timeout, and a bare bootrom only answers for about 40 seconds
  per power-on. `handshake()` already flushes the port on every attempt, so
  the bytes themselves were never the problem.
- One byte costs nothing, which is what the run sends. A payload frame starts
  with the magic `f0 0d d0 0d`, so `0xf0` is the first byte of a real command.
  A bare bootrom echoes it as `0xf1` and the frame is abandoned there; a
  payload is still waiting for the other three magic bytes and says nothing,
  so the run writes the rest and the command completes. Either way the port
  sits on a frame boundary and neither state is left mid-command.
- Measured on a radar on 2026-10-30. At a bare bootrom `0xf0` came back as
  `0xf1` in 0.0002 s, five times out of five, and the handshake straight after
  those five probes took under 0.01 s. At a payload holding the bootrom
  nothing came back for the full 0.5 s window, the completed frame read block
  0 correctly, and a normal join after it still worked, so the hold survived.
  0.2 ms against a 0.5 s window is a margin of 2500, which is why calling a
  live payload dead is not a practical worry.
- The short is `firebreak short` alone. A target run never asks for
  a short: an Echo that shows no light is parked in its bootrom by
  `firebreak short` first, and the target run that follows joins the
  payload waiting there, by the same hold a `stock 5.5.0.3` restore leaves. So
  one command asks for the test point, and a run that writes firmware never
  waits on an operator with a wire in hand.
- `short` reads better with `--device`. Nothing on USB says which Echo is
  dark, and the run has to name the test point before the owner shorts it, so
  that name can only come from the command line.
- Where the test point is can differ by device, and nothing else about the
  short does: both are MT8163, both answer the same bootrom, and amonet ships
  one payload for the two. So `short` refuses nothing. A device whose test
  point no one has found, and a run that names no device at all, are both told
  that firebreak cannot say where to short it, and the run waits for a bootrom
  anyway. Nothing is written while it waits, and the bootloader read names the
  Echo afterwards, so `--device` only picks whose test point to describe.
- radar's test point is where biscuit's is, the passive between R60 and C52
  beside the eMMC. Rortiz2's amonet-radar instructions short it, and a photo
  of a radar board, `30-002527 REV 01`, read on 2026-11-17, shows the same
  parts. firebreak has not run `short` on a radar itself.
- The row between R60 and C52 is the eMMC's CMD, CLK and DAT0, in that order
  from R60, and C52 sits on its VCC. Grounding any of the three breaks the
  preloader's read, which is all the short needs; grounding C52 shorts the
  eMMC's supply instead, which is why both devices' gestures exclude it.
  Labeled on biscuit's board, `30-002148 REV 01`, in Moran and Hyde's
  [OSDFCon 2017 slides](https://www.osdfcon.org/presentations/2017/Moran_Hyde-Alexa-are-you-skynet.pdf),
  slide 25. No source labels radar's row.
- The short does not apply to a donut, and `short` refuses one. Its action
  button, held from before the cable goes in, stops its bootrom in download
  mode, `0e8d:0003`, before any preloader runs, so a broken preloader does
  not keep it out. Nothing here has shorted one. Giese and Noubir's WiSec
  2021 paper maps a donut's eMMC lines for reading the flash with the SoC
  held off, not for a bootrom short.
- amonet takes any port that appears after it lists the ports at start. So
  `short` asks for the short only once amonet logs that it is waiting, and
  sends no reset first: an Echo plugged in earlier would be in that list and
  never count as new.
- The short must be off before the payload starts the eMMC, its first act.
  Nothing before that touches the eMMC, and the handshake disables the
  watchdog. So the run holds amonet at its "Remove the short" prompt, counts
  down 5 seconds, then lets it continue.
- amonet's first write clears boot0's header. Under `short` its bootrom step
  notes boot0 as erased just before each write, after amonet's first boot0
  check, as the erase path notes it before the erase. A run that stops before
  that leaves boot0 intact. A run that fails after it is resumed by a plain
  rerun, which reads the bootrom it finds rather than any record of it.
- The bootrom step logs the error for a port it still cannot open after 1
  second, once, and the run shows it at once. udev can set a new port's mode
  a moment after it appears, so a first failure alone means nothing. A
  missing udev rule or ModemManager would otherwise hold a `short` run
  silent for 10 minutes.
- The payload starts the eMMC once. With the short still on, either it never
  comes up and amonet times out waiting for it, or the bootrom step's first
  read, the partition table's `55 AA`, fails. Both stop the run before amonet
  writes anything, and a new short starts over.
- A payload whose eMMC sends nothing answers a block read with only the
  4-byte flush, `14 00 9f e5`, and the read waits out its 5 second timeout.
  amonet's
  [payload](https://github.com/xyzz/amonet/blob/master/brom-payload/main.c)
  sends a block only when `mmc_read` succeeds, and a write's `d0 d0 d0 d0`
  only when `mmc_write` does; a failure prints to the UART alone.
  The client that biscuit and radar share names that, "amonet's payload
  answered, but the eMMC sent no data", rather than giving the bare count of
  bytes. A write that gets nothing back says "amonet's payload sent no
  acknowledgement". It does not say the payload answered, because nothing
  after the write shows that the payload still runs. Reported on a Dot on
  2026-11-24, with no short held: amonet v2.0.1's payload and v1.1.0's both
  started, and every read of the user area, boot0 and boot1, and an 8-block
  write to boot0, came back with nothing, while the payload answered every
  ping between them. That eMMC had run TWRP before, and it is a Samsung part,
  whose firmware can lock such a chip as it ages.

## One command per entry point

`firebreak reboot`, `firebreak fastboot`, `firebreak twrp` and
`firebreak bootrom` reach one state and stop there. A target walks from
wherever the Echo is to a goal, which makes testing a single stage mean
reaching its state by hand first.

- Each walks the states it can act on and waits out the rest. Where adb
  answers, that is a reboot; where it does not, the device's own gesture, which
  it waits for without a limit as a target run does. Any other state stops the
  run rather than guessing: `twrp` refuses a booted Echo with no root, because
  the recovery a reboot would reach is Amazon's, not a TWRP.
- A locked donut has no fastbrick, so `twrp`, and `backup` and `restore`
  through it, unlock it from its bootrom as `unlock` does: the prompt, then
  sudo before the button hold, then the hold, then kamakiri-donut's chain
  and kaeru's fastboot, which writes TWRP to `swdl` and starts it. Before
  this a locked donut asked for the fastboot gesture and then stopped,
  because its locked fastboot has no way to a TWRP. A donut already unlocked
  restarts into the TWRP it holds without a write, unless `--force` asks for
  one. The simulator ran `stock 8344`, which locks a donut, then `restore`,
  to the end.
- A donut already in its bootrom when `restore` starts names nothing, since
  only the bootrom's one handshake reports its hardware code. So `restore`
  takes the device from `backup.json` there, and the unlock's own check of
  the hardware code and the CID check in TWRP still guard the Echo.
  Measured on a donut on 2026-11-10: a `restore` lost USB while it pushed
  userdata and left the donut in its bootrom, boot0's header cleared. Three
  runs then stopped with "cannot tell which Echo this is". After the fix, a
  power cycle and one run took it from the bootrom to TWRP in 56 s, through
  the kamakiri unlock and TWRP written to `swdl`, and restored it in 4 min
  46 s. It booted rooted 8349, still signed in to Amazon, with the boot
  count carried over and slot a back at priority 14.
- That fix took the device from `backup.json` only if the donut read as its
  bootrom when `restore` started. A donut with boot0's header cleared does
  not stay there: on 2026-11-12 one read as nothing on USB for 39 s, then as
  its bootrom, over and over, and three runs that started in the gap stopped
  the same way. So `restore` now hands the backup's device to the TWRP
  entry, which uses it only when it reaches the bootrom with the Echo still
  unnamed, and asks first unless `--force` answers. An Echo that names
  itself first, in a fastboot or a recovery, keeps its own name. An
  unnamed bootrom is taken to be the backup's donut until the unlock's
  hardware-code check, which stops a biscuit or radar before it writes.
  With it the same donut was restored from its bootrom, every area
  already written reading back as `skip`, and booted its backup's 8349.
- A state that does not move for 10 minutes stops the run, as it does for a
  target. The gesture, and a locked fastboot waiting for a person to start
  its bootrom, are the exceptions, because they wait on a person.
- Nothing on USB is a wait, because that is what a reboot reads as. In a run
  that erased boot0 itself it is not: that Echo starts nothing but its bootrom,
  so no fastboot and no recovery can ever appear, and `fastboot` and `twrp`
  stop rather than wait for a state they cannot reach. A later run has no
  record of the erase and waits instead, until the bootrom appears and says so
  itself. The way out of a bootrom is a chain, which `unlock` and `stock`
  write.
- The macOS read is not always steady. On 2026-10-29 the IOUSB plane left a
  live bootrom out of three reads over about 30 seconds and then listed it
  again by itself, 207,395 bytes against the 210,142 that hold it. **Why is
  not known**: opening and closing its port, `fastboot devices` and
  `adb get-state` were each tried afterwards and none of them reproduced it. A
  run that reads `none` where a bootrom is plugged in has met this.
- `fastboot` writes nothing. `twrp` writes nothing either where the bootloader
  is already unlocked: it restarts into the recovery that is there and takes
  it where a TWRP answers, because an unlocked Echo usually holds one. No TWRP
  in 90 s means that recovery is not one, and the run says to power cycle and
  come back with `--force`, which writes the device's own TWRP as the unlock
  route does. A locked Echo has no such hope: `twrp` runs the fastbrick there,
  which unlocks it by rewriting its bootloaders, its TEE and its recovery. The
  prompt says that and no more, because whether userdata survives is read on
  one device only, in its own section. `bootrom` clears boot0's header, or
  erases boot0 from fastboot, which is what leaves an Echo startable from its
  bootrom alone. Its prompt says that only amonet's payload can write a
  preloader back, because nothing checks that payload against the eMMC before
  the erase: the Echo Dot (2nd Generation)'s `No payload check before the
  erase` says why.
- `twrp` does not stop in amonet-twrp-boot-moved. That state is amonet v2's
  bootloader on amonet v1.1.0's table, which only a target passes through.
  `unlock fireos5` leaves a Dot on v1.1.0's chain, and that chain's fastboot
  reads as locked, so `twrp` runs the fastbrick there. The fastbrick writes
  v2's chain and leaves the table. 1.10.0's `twrp` stopped there, and
  a wizard that needs v2's table refused the Dot. Now `twrp` asks, then
  carries out v2's plan from that TWRP, as `unlock fireos6` does, and stops
  in unlocked-twrp. `backup` and `restore` reach TWRP through the same
  entry, but stop in amonet-twrp-boot-moved: a backup reads the Echo as it
  is, and a restore writes the backup's table and chain over it.
- Measured on a Dot on 2026-12-11: `unlock fireos5`, then `fastboot`, read
  `unlock_status` `false`, and 1.10.0's `twrp` stopped in
  amonet-twrp-boot-moved after the fastbrick. From there the fix took 24 s
  to unlocked-twrp, with the table stock. A file in `/data` was kept, and
  the filesystem mounted at its old size in the larger userdata. Fire OS
  5.5.5.4 does not boot on v2's chain: `reboot` then showed nothing on USB,
  and the ring stayed solid blue. So after `twrp` on such a Dot, `unlock`
  or `restore` is the way on, and + at power-on reaches its TWRP again.
- `reboot` is the way back out, and writes nothing. It reboots a TWRP with
  `adb reboot` and any fastboot with `fastboot reboot`, and any state that
  runs the firmware is its goal, `stock-booted` among them. It does not leave
  a bootrom: with boot0 intact a power cycle starts the firmware, and with
  boot0 erased nothing does, so it says to power cycle and names `unlock` and
  `stock` for the erased case. On a rooted
  donut on Linux on 2026-11-04 it reached the firmware from TWRP in 24 s and
  from kaeru's fastboot in 24 s, and a second run on the booted Echo did
  nothing. So the `bootonce-bootloader` that reached that fastboot does not
  bring the Echo back to it.
- A locked fastboot takes the same command. On 2026-11-04 a radar on its
  stock Fire OS 6 LK, `63cb91b-20221007_073612`, restarted from stock
  fastboot at `fastboot reboot`, and then showed nothing on USB for 576 s,
  when the run was stopped. The likely reason is adb: stock Fire OS turns it
  off once an Echo is registered, and this radar was second-hand. An Echo
  that runs its firmware with adb off reads as `none`, the same as one
  rebooting, so `reboot` stops after 2 minutes of nothing on USB and says
  that, where a wait of 10 minutes would have sent the user to the test
  point.
- An empty system reads as `no-system`, which `reboot` cannot leave, so it
  says that `unlock` or `stock` installs one.
- A kamakiri device that runs stock Fire OS with adb off, such as a donut on
  a stock build, has no way to a TWRP but its bootrom. `none` used to name
  nothing, so a run that waited for a TWRP or a bootrom there waited in
  silence. Now `none` names the Echo from its USB product, as every state but
  the bootrom and the preloader does, but only where one Echo is on USB. With
  two, the one shown may not be the one the run is working on: the Echo it
  waits for may be off USB while it restarts, and another be plugged in.
- A kamakiri device named that way, in a wait for a TWRP or a bootrom, is
  told at once that it may still be booting, and that if it is booted with
  adb off it has to start in its bootrom. Then comes sudo's
  prompt, then its bootrom hold. sudo comes before the hold so that nobody
  types a password while holding the button. The question the unlock asks
  before it rewrites the bootloaders comes in the bootrom step, once the
  watchdog is off, as below. `firebreak
  bootrom` gives no such advice: it is amonet's, and it refuses a kamakiri
  device in its bootrom.
- Measured on a rooted donut on 2026-12-19, with adb turned off by
  `setprop sys.usb.config mtp`: its init maps that to `0e8d:2008` with no adb
  function, the ID a stock donut shows with adb off, and a power cycle
  restores adb. `bootrom` named it from `AEODN` and only waited. `twrp` gave
  the advice, the password, the question and the hold, in that order, and
  reached TWRP in 1 min 33 s; each bootloader write was skipped, since the
  donut already held them. With sudo's password cached, `twrp` gave the
  advice, no prompt, and the question after the wait, and a `no` wrote
  nothing. Ctrl+C at the password gave `sudo: a password is required`, then
  the line that says it was skipped, and no hold steps.
- An Echo that is only restarting, or booting when the run starts, also reads
  as `none` with its USB product shown until adb answers, and it needs no
  password and no hold. So the prompt can be skipped: Ctrl+C ends it, and the
  run ends it by itself when the Echo reads as a state with adb. A bootrom or
  preloader does not end it, because a user who holds the button at once
  still has to give the password. A skipped prompt gives no hold steps, and
  the bootrom step asks for the password again if the Echo reaches it. A
  prompt skipped by Ctrl+C is asked once more if the Echo still has no adb
  30 seconds later, since a booting Echo answers well before that; a second
  Ctrl+C leaves the run to wait out its 10-minute limit. Once the Echo reads
  as a state with adb, the skip is forgotten: the route restarts it later, and
  that restart must not be taken for an Echo with adb off. A
  timed-out probe reads as `starting`, which does not end the prompt, because
  it does not show that adb answers. Where no prompt is asked, on Linux and
  Windows or with sudo's password already given, nothing guards the hold
  steps, so they come only once the Echo has read as `none` for 30 seconds.
  A restarting Echo answers adb well before that. The run's 10-minute limit
  on one state starts again when the advice ends, so a prompt left open
  does not use it up. sudo
  prints `sudo: a password is required` as it closes, so the run then says
  that the password was skipped. On 2026-12-19 on macOS the prompt closed
  both ways, by Ctrl+C and by the run, and the terminal echoed input again
  after each. The advice is given once a run. A run with no terminal, such
  as `ssh` without `-t`, gets no advice and only waits: sudo cannot ask
  there and exits 1, which would stop a run whose Echo is only booting.
- No command but `short` takes `--device`, and a run that cannot name the Echo
  stops rather than ask for one. Every state these commands write from names
  the device itself: a fastboot answers `getvar product`, a TWRP gives its
  model on USB or `ro.product.device` over adb, and a bootrom carries the
  answer in `lk_a` and `lk_b`. One radar's TWRP 3.7.0_9-0 gave only `Echo` on
  USB and that prop named it, which is the nearest any device here has come to
  saying nothing. So an Echo in one of those states that still names nothing
  is one nothing here has measured, and a name off the command line would
  write to it on a guess. `short` is the exception because the Echo it is for
  shows no light and names nothing until its bootrom answers. Where the name
  is only wording, as it is for a hold that writes nothing, a run says `Echo`
  and carries on.
- The one exception is a bootrom whose hardware code more than one device
  reports, which names none of them. There the run asks, or takes the answer
  from `--device`, and the IDME check before any write stands behind the
  answer: see [Naming it](#naming-it).
- Every message names the Echo from what the run has read, which for these
  commands is a device and never a target: a run with no target says `Echo`
  where it knows the name, as `firebreak short --device biscuit`
  did. A prompt also names it when the question is asked, not when the table
  of states is built, because `twrp` builds that table before `walk` reads
  the Echo at all.
- A run probes a bootrom port before it handshakes at one, because a payload
  holding the bootrom answers no handshake: the run would spend the 10 second
  limit and then ask for a replug, which on an intact boot0 starts the
  firmware instead. `write-test` probes for the same reason, since it meets a
  live payload where the short always met a bare bootrom.
- A test that joined a hold leaves it held. The bootrom write test reboots
  the payload at the end, which is right where it started one, and wrong
  where another run was holding the bootrom: with boot0 intact that reboot
  starts the firmware, and the next run would find no hold to join.
- Guessing the wrong state first is what used to be expensive, and it is why
  there was a marker at all. Measured on a radar on 2026-10-30: a handshake
  sent at a payload holding the bootrom fails after its 10 seconds, and the
  join that follows fails too, so the hold is gone and only a power cycle
  brings the bootrom back. The split frame above never makes that guess. It
  reads the state off the wire in one byte and is harmless in both
  directions, so there is nothing left for a marker to say.
- `bootrom-held` is gone, and the measurement above is what removed it.
  Removing it had been tried on 2026-10-29 and put back, because the probe of
  the day sent a whole frame and cost the handshake behind it. A file that
  says which of two states an Echo is in is only as good as the last run that
  wrote it, and a stale one changed what a run did to an Echo; the wire does
  not go stale.
- Nothing passive tells the two apart. Both answer `0e8d:0003`, because the
  payload keeps the bootrom's own USB stack, so no id, string or descriptor
  differs. The one passive signal is the watchdog: a bare bootrom's serial
  port goes away about 40 seconds after a power-on, where a payload's stays,
  which a run could only use by waiting those 40 seconds every time.
- That radar recovered itself. The run was already waiting when its first
  handshake failed, and the bootrom came back 405 s later, so the chain went
  through with nothing typed again.
- `bootrom` waits for the Echo as the other two do, rather than reading the
  state once. Nothing on USB is what a reboot reads as, and an erased boot0
  only answers for 40 seconds per power-on, so a run that is already waiting
  catches that window where a run that refused would have to be typed again
  inside it. It says what it is waiting for: boot0 erased means power it on.
- A target run waits through a preloader too, and `route.py` had to be taught
  it: on an ordinary boot the preloader shows for about 0.8 s, which closed
  the open progress line mid-wait, reset the restart counter that catches a
  boot loop, and read as a state the run had reached. A preloader that is
  still there after 10 minutes names the test point instead.
- Neither write runs on a device firebreak cannot write a chain back through.
  `bootrom` clears boot0 only where a bootrom unlock exists, and `twrp`
  unlocks only where a fastbrick does, both checked before the question is
  asked. An Echo Show 8 is the case that matters: it has no chain and no
  fastbrick, and firebreak names it from its TWRP, so without the check
  `bootrom` would clear its boot0 and leave nothing able to put a preloader
  back.
- An erase has to be called, not passed. `await_bootrom_port` takes the erase
  only as a flag, to tell a preloader that appears from a failure, so the
  caller runs it before it waits, as the unlock route does. A run that passes
  the erase and never calls it waits for a bootrom on a Dot still sitting in
  fastboot: measured on 2026-10-29, 133 seconds with nothing erased and
  nothing restarted. The wait after an erase is a minute, as the route
  allows, not the half hour a run that waits on a person gets.
- The restart is `restart_refusals()` and nothing else, the same two commands
  the unlock route sends after its write, so no image is sent. Calling the
  unlock stage with `carries_twrp=False` would not do: that argument means the
  route carried no TWRP into `recovery`, so it writes one without reading the
  bootloader at all.
- Nothing can read `recovery` from fastboot to settle it in advance, so trying
  the restart is the only cheap way to find out: see
  [Unlock: amonet v2](#unlock-amonet-v2) for what that fastboot does and does
  not answer. The unlock route writes instead, because it needs a known TWRP
  rather than any TWRP.
- So each asks before it writes, says what the write does, and stops when the
  answer is not `yes`. Ctrl-C at the question stops it too, and leaves the Echo
  as it was. `--force` answers in advance. Nothing else in firebreak
  asks a question, so a run whose input is not a terminal cannot be answered:
  it stops and names `--force` rather than waiting on a prompt no one sees.
- `bootrom` reaches a TWRP first where adb answers, as `twrp` does, and clears
  boot0's header from there. So a rooted Echo takes one command rather than
  two, and the only states it refuses are the ones no route runs from: a locked
  fastboot, which cannot erase boot0, and a booted Echo with no root, whose
  recovery is Amazon's.
- `bootrom` ends with amonet's payload holding the bootrom, and nothing in the
  cache records that. The next run probes the port and joins the payload it
  finds, so a second `bootrom` run reports the hold rather than reaching the
  bootrom again, as `fastboot` and `twrp` report a state they are already in.
  Which device it is does not come into holding a bootrom -- one payload runs
  on both, byte for byte -- so a run reads the name out of the bootloader in
  flash rather than asking anyone for it.
- `boot0-erased` is gone too, and with it the last thing firebreak believed
  about an Echo it had not read. It said what boot0 holds, which an Echo that
  is powered off cannot be asked, so it could only ever be a claim about the
  last Echo some earlier run touched. What it bought was a name and a wording
  before the Echo was reachable, not a decision: a bootrom that appears
  answers for itself, on its USB id and then in its flash. A run keeps the
  fact in memory for as long as it is the run that erased boot0, so its own
  errors still say `Only boot0 was erased.`
- `bootrom` reads which Echo it holds from the bootloader in flash, and a
  target run reads the same way before it chooses its target:
  [Which device is plugged in](#which-device-is-plugged-in) says why, and what
  that read costs.
- `write-test` takes the bootrom route when one of those markers is there,
  rather than asking for a short of its own.
- The three stages `twrp` reuses read their device from the target, which these
  commands do not have. They read `current_device()` instead: the target's
  device where a target names one, and the name read off the Echo where none
  does.
  `tests/test_needs.py` resolves that call, so a stage's downloads are still
  checked against its code.

## Recording a run

- [The simulator](simulator.md) runs firebreak against a simulated Dot, and
  records every command for a diff.
- `--verbose` prints each `adb` and `fastboot` command and its exit status
  with the time, and each state the run sees. The 2-second polls are not
  printed.
- In verbose mode, or when the output is not a terminal, a stage prints a line
  when it starts and when it ends, with no running count. In verbose mode
  both lines start with the time. Output that is not a terminal also gets
  no download meter. Either would fill a log with `\r`
  frames.
- A running stage shows a Braille spinner where its mark will go, and a
  finished stage prints ✅. Where the output's encoding cannot represent them,
  the spinner is `|/-\` and the mark is `done`. On Windows that is output
  redirected to a file: since Python 3.6 a console reports UTF-8 whatever its
  code page.
- A finished line is at most 79 columns, so it does not wrap on an 80-column
  terminal. That caps a stage label at 36 characters.
- Steps are numbered from 1 in each run, against the total that
  [Targets](#targets) says how the run counts. The restore stage is 16 of
  them, and 17 from a rooted Echo, with the reboot into recovery. A restore
  write whose target already reads back the right md5 ends `skip`, in place
  of its seconds.
- A plan carried out from TWRP prints one line per stage, not one per write,
  so a root from stock prints 11. The boot0 clear, the table and every write
  but TWRP and the preloader share one line, such as
  `write amonet v1.1.0-bboe`. TWRP and the preloader keep their own lines,
  the preloader because a stop after it cannot be undone. Other writes in a
  row that share a label share a line, such as the table's primary and
  backup. A shared line ends `skip` only when every write in it was skipped.
  `--verbose` still prints every command. The bootrom step still prints one
  line per write.
- Each stage's estimate is an upper bound: the slowest time measured for it on
  any host, plus 5%, rounded up to the next 15 seconds, or the next 5 seconds
  under a minute, over roots on macOS, Linux and Windows 11. An estimate is
  only ever raised. It is in seconds, as the time beside it is. On 2026-10-12
  Fire OS 5's first boot took 319 s on Linux against 240 s, and its /system
  108 s on Windows 11 against 100 s. A Fire OS 6 slot took 119 s on Linux, 1 s
  under its 120 s. A Mac took 272 s, 41 s and 85 s. One case is left out: a
  first run on a computer that finds the Dot already in TWRP waits up to 35 s
  more for the system image.

## Backing up an Echo

`backup` reads enough of the eMMC to put every partition back byte for byte.
It reaches TWRP the way `twrp` does, so a locked Echo is unlocked first, after
the same prompt. That unlock writes boot0, lk_a, lk_b, the TEE and the
recovery before anything is read, so on a locked Echo those come back as the
unlock's, not the stock bytes.

- A named directory that already holds files stops the run before TWRP is
  reached, so a locked Echo is not unlocked for a backup that cannot be kept.
- The backup records the Echo's serial and its eMMC's CID. The CID must read
  as 32 hex digits, because a restore's check of the Echo rests on it alone.
  A serial can be empty, and an empty CID would match any other Echo whose CID
  also reads empty.
- It reads every partition in the primary table, both boot areas and both
  copies of the table. boot1 holds IDME and kb holds a key blob. In the
  backups read so far, each differed between Echoes, and no stock image
  can rebuild them. The table copies hold the disk and partition GUIDs.
- Everything is unmounted first, because a mounted userdata changes during
  the read.
- A partition is read with `adb pull` of its `mmcblk0pN` node. On a Dot in
  amonet v2.0.0's TWRP on 2026-10-18, `adb pull` of a block node moved 25 to
  31 MB/s, where `adb exec-out dd` moved 1.6 MB/s. The by-name node can be a
  RAM decoy, so the numbered node is used. The table copies are 17 KB each
  and lie outside every partition, so they are read with `dd`.
- Before the pull, the Echo says each node's size and md5 in one line that
  ends with a marker, because `adb shell` can cut the end of its output. A
  pull is kept only when its size and md5 match that line. The size of a
  partition must also match the table, which shows that `mmcblk0pN` is the
  partition the table names.
- A partition that begins with an image from an OTA in `BUILDS` names that
  image rather than copying it. The images are the rows of
  `firebreak/devices/<device>-partitions.csv`, the hashes `survey` reads. The
  longest image that matches a prefix wins. When several builds hold that
  image, as lk and the TEE often do, the backup names the build that also
  holds the most other partitions. A restore then downloads fewer OTAs. The
  rest of the partition is copied, because `dd` leaves the old bytes past an
  image's end. On the radars backed up on 2026-10-21, lk_a was amonet's
  `lk.bin` for 356,856 bytes and the earlier contents after that.
- A partition that matches no image whole, but whose bytes hold a
  `ro.build.version.number` that names an OTA in the cache, is compared with
  that OTA's image of the same name. The cached OTA must match its sha256, so
  a backup never downloads one, and an OTA left out of the cache, or one that
  is cut short, leaves the partition copied whole. Its bytes can hold more
  than one number: a biscuit's rooted 8888 `system_a` also held a stale
  `build.prop` with `4503599627548804` in a block the OTA's image does not
  have. So each image a number names is tried in turn. Where less than half of
  one differs, the backup names that image and keeps only the 4 KiB blocks
  that differ, in `<area>.patch.gz` with their offsets in `backup.json`. An
  image whose OTA cannot be read, or whose bytes do not match the catalog's
  sha256, is passed over in the same way. A restore rebuilds the image, writes
  those blocks over it, and checks the sha256 as for any area. This is for a
  `/system` that an unlock patched in place: the Show's and the Spot's unlocks
  add the update hosts to `/etc/hosts`, and a mount alone rewrites the ext4
  superblock. The image is read from the OTA as it is compared, as a restore
  reads it, so the comparison leaves nothing in the cache.
- Measured on 2026-12-14 against the Show's and a Spot's backups, rebuilt on
  the Mac with no Echo attached: the Show's `/system`, 3,253,731,328 bytes
  that took 1,310 MiB copied, differs from 8892's image in 8 blocks in 4
  runs, kept in 778 bytes. The Spot's, 1,744,830,464 bytes that took 788 MiB,
  differs from 690918120's image in 24 blocks in 11 runs, kept in 5,147
  bytes, and its 106,496 bytes past the image's end in 145. Each rebuilt to
  the sha256 its backup read. The Show's took 11 s to compare and 7 s to
  rebuild.
- On 2026-12-14 a rooted 8888 biscuit was backed up with this in 20 steps and
  4 min 20 s, from the Linux container. Each `/system` slot named 8888's image
  and kept 327 blocks in 19 runs, in 549,567 and 549,584 bytes, and the backup
  took 65 MiB against 312 MiB two days before. `restore` then rebuilt both
  slots from the OTA and the patches to the bytes the backup read, and found
  every partition already holding them, so it wrote only boot0. The Dot booted
  rooted on 8888 and rejoined its Wi-Fi.
- The manifest is format 2 from then on, and a restore reads formats 1 and 2.
  A firebreak that reads only format 1 refuses a format 2 backup rather than
  write it without its patches.
- A reference names the OTA by its file name, URL and sha256, not by a build
  number. A restore can then download it after the build leaves `BUILDS`, for
  as long as Amazon serves it. The OTAs are not mirrored. Only a build in
  `BUILDS` is matched, because a restore must be able to download the OTA.
- Each copy is gzip. Most tails are zeros, and gzip makes them small without
  a kind of extent of their own.
- The gaps between partitions are listed in `backup.json` and not read.
  Nothing reads a sector outside a partition: the preloader reads boot0, and
  LK and the kernel find everything else through the table. A restore writes
  the same table back, so the gaps stay unreachable. **What they hold is not
  known.** On a radar, 8 gaps hold 113,629 sectors, about 55 MiB, and nothing
  has read them. They can hold what an earlier table, such as amonet v1's
  boot-moved layout, put there. The donut's one gap, the 2,014 sectors before
  kb, read as zeros on 2026-11-02.
- The RPMB cannot be read from TWRP, so it is not in a backup.
- Measured on every device and host: a donut on macOS, 2026-11-08; biscuits on
  Windows, Linux and macOS and a radar on Linux, 2026-11-09. A biscuit's
  backup took 669 MiB and a radar's 403 MiB.
- Each partition is read twice, once by the Echo's `md5sum` and once by the
  pull, then hashed and compressed on the computer. So a step runs well
  under the 20 MiB/s of a pull alone, and the estimate uses 5.5 MiB/s.
  Measured on a biscuit with rooted Fire OS 5.5.5.4 on macOS, 2026-11-16:
  3,600 MiB over its eight largest partitions took 648 s, 5.6 MiB/s, and each
  ran at 4.6 to 6.9 MiB/s. None matched an OTA, so all were compressed. The
  whole backup took 11 min 05 s.
- An Echo Spot reads about three times as fast, so its estimate uses 15
  MiB/s. Measured on a Spot with rooted Fire OS 690918120 on macOS,
  2026-12-12: `system`, 1,664 MiB, took 111 s, 15.0 MiB/s; `cache` 25.6
  MiB/s, and `userdata`, 5,476 MiB on a userdata wiped that day, 19.6
  MiB/s. At 5.5
  MiB/s its `userdata` showed ~995 s and took 279 s. The whole backup took 7
  min 12 s.

### Restoring a backup

- `restore` writes a backup only onto the Echo it was read from: the device
  must match, and so must the eMMC's CID. boot1 and kb hold that Echo's IDME
  and keys, and a copy of them on another Echo would give it a second
  identity.
- The serial that adb or fastboot gives is checked against the backup's
  before TWRP. Reaching TWRP unlocks a locked Echo, which rewrites its
  bootloaders, TEE and recovery, so a check made only in TWRP would come after
  those writes on the wrong Echo. The CID can be read only in TWRP, and it is
  checked there too. An Echo in its bootrom gives no serial, and only the CID
  check covers it.
- Every area is rebuilt on this computer, and its size and sha256 must match
  the backup's, before anything is written. An OTA the backup names is downloaded
  from its URL, as `stock` downloads one, and checked by its sha256. Its
  image is checked too, over the length the backup gives. So a bad download
  or a damaged copy stops the run while the Echo is still as it was.
- Each image is read straight from the OTA's zip as its area is rebuilt, and
  hashed on the way: a block OTA's transfer list and `new.dat`, or a
  `payload.bin`'s operations, decompressed one at a time. Nothing is extracted
  to the cache, where the images of a few builds ran to tens of GB: on
  2026-12-14 this Mac's cache held 48 GB of them, 18 from the Show's builds
  alone at 1.3 GB each. An image read short, or whose bytes over the backup's
  length do not match its sha256, stops the run before anything is written.
- Reading in one pass needs each image's blocks in the order they sit in the
  partition. On 2026-12-14 every OTA in `BUILDS`, 133 of them, was checked:
  the 59 in the cache whole, and the other 74 by their transfer list or
  payload manifest alone, fetched with HTTP range requests of 79 to 132 KiB
  each. Every transfer list's `new` ranges rise, and every payload operation
  writes one extent past the one before. Streaming every catalog image of the
  59, 293 in all, gave the sha256 the catalog holds, over its length: a block
  OTA pads `boot`, `lk` and `tee` with zeros to a whole 4 KiB, and the
  catalog's length leaves the padding out. One pass over a `/system` took 3 to
  16 s on the Mac. An OTA whose blocks come out of order stops the run, rather
  than build the image in a file. On 2026-12-14 a rooted 8888 biscuit was
  backed up and restored this way from the Linux container: the backup's
  `/system` slots kept the same 327 blocks in the same runs as one taken that
  morning by extracting, in 4 min 27 s in all, and the restore rebuilt every
  area from the stream to the bytes the backup read. The cache's existing
  `stock-biscuit-8888` was left as it was.
- A partition the backup holds as one gzip copy, with no OTA image in it, is not
  rebuilt to a file. Its copy is unpacked in memory, and its size and sha256
  must match the backup's as for any other area. Then the copy itself is the
  image: its gzip goes over adb's standard input into `gunzip | dd` on the
  partition's node, as the `/system` stream does, under [What adb shell
  carries](#what-adb-shell-carries), and the partition is read back by md5 over
  the backup's length. A stream that does not end in its marker is sent again,
  up to three times, from the backup's own file, which the run never deletes. In
  one biscuit's 8888 backup, read 2026-12-09, that was every partition but
  `lk_a`, `lk_b` and `tee2`, whose starts matched the OTA.
- The other areas are rebuilt to files, and those take room on this computer.
  Before the change above they took as much as the whole eMMC, 3.6 GiB for a
  biscuit. On 2026-11-09 a Windows host with 1.6 GiB free filled its disk part
  way through the rebuild. `restore` checks for the room before it starts TWRP.
  The OTAs the backup names are downloaded before that check, and the check adds
  each image not yet extracted, at the length the backup gives. So a full disk
  stops the run before TWRP. A TWRP whose standard input does not carry the
  probe streams nothing, so then the copies are rebuilt to files too. The room
  for every area is then checked again in TWRP, before anything is written. The
  rebuilt areas are deleted when the run ends, whether it wrote them or stopped.
- The writes go in the order `stock` uses. boot0's header is cleared first,
  for the reason given under [The writes](#the-writes): a run cut part way
  leaves an Echo that its bootrom can reach without opening the case. boot0 is
  written last, after every other area.
- The table goes in next, the backup copy before the primary, for the reason
  given under [The partition table](#the-partition-table). Then
  `blockdev --rereadpt` makes the kernel read it, because each partition is
  written to its `mmcblk0pN` node. `/proc/partitions` must then list each of
  the backup's partitions at its size. A kernel that kept an older table, or a
  node that is not there yet, stops the run before a partition is written. A
  push to a missing node would make a plain file in TWRP's RAM and not touch
  the eMMC.
- boot1 keeps the Echo's own `bootcount`. IDME holds a boot counter, an
  8-byte field of decimal digits that the bootloader raises at each boot, and
  a backup's copy of it is as old as the backup. On the donut on 2026-11-08,
  writing back a dump from 2026-11-02 took it from 550 to 278. The rebuilt
  boot1 is checked against the backup first, then the Echo's current count
  replaces the backup's, and the write is checked against that image. A
  boot1 with no such field, or one that does not read as digits, is written
  as backed up.
- A partition or boot area that already holds the backup's bytes is skipped,
  as a `stock` write is. The check covers its whole length. boot1 holds IDME,
  and no image can rebuild it, so it is not rewritten without cause. A boot
  area is pushed to `/tmp` and checked by md5 there before `dd` writes it, and
  a failed push is retried as other pushes are.
- The gaps between partitions are not written, so they keep what they held.
- `restore --only-userdata` writes only userdata, which holds the Echo's setup.
  It does not clear boot0, and it writes no table, boot area or other partition.
  So a run cut part way leaves the bootloaders as they were. This is the restore
  for an Echo with no bootrom path, such as the Echo Spot (1st Generation) and
  the Echo Show 5 (2nd Generation). A whole restore of a backup of either is
  refused before anything is downloaded or written, until a restore that never
  clears boot0 exists. The Echo's own table must be the backup's: the run makes
  the kernel read the table again and checks each partition's size before the
  write, and the write checks the start sector of userdata. The rest of the
  Echo, its build too, stays as it is. Measured on an Echo Spot on macOS,
  2026-12-09, after two factory resets: 6 min 38 s, the Spot's 3 saved Wi-Fi
  networks back at the next boot.
- Measured on a biscuit in the Linux container, 2026-12-09:
  `restore --only-userdata` of a 1.27 GB userdata held as a 36.5 MB gzip.
  Streamed, the write took 109 s and the read-back 21 s. The raw push it
  replaced took 112 s and 21 s on the same Dot. Both wrote at about 11 MB/s, so
  the eMMC sets the time, not USB. The stream saves the room and the USB
  traffic, not the time. A whole `restore` on a radar on Linux, 2026-12-09, from
  its own backup of two days before, took 3 min 12 s over 21 steps: boot0's
  header cleared first, the areas that still held the backup's bytes skipped,
  cache and userdata streamed in 43 s and 68 s, and boot0 written last. The
  radar then booted rooted 8888.
- The run ends in TWRP. `reboot` starts the Echo from there.
- Measured on a biscuit on Windows, 2026-11-09: a backup, `stock` 5.5.5.4
  over it, then `restore`, which wrote every area back and kept the boot
  count. Measured on a donut on macOS, 2026-11-09: the Echo stayed signed in
  to Amazon, and its boot count went from 559 to 560 at the next boot.
  Measured on a radar on Linux, 2026-11-09: `stock` 5.5.5.4, then `restore`
  in 6m 20s, which wrote both boot and system slots, cache, userdata and
  boot0 and kept the boot count at 237. The Echo booted 8149, stayed signed
  in to Amazon past the clock sync, and kept the adb key list and update
  blocks the backup held.

## Reporting a problem

- `report` collects firebreak's version, the host, the state, the build,
  the eMMC, the partition table with each name's node, and the kernel's own
  mmc lines. The version matters because `uvx firebreak@latest` can run a
  newer firebreak than the run that failed.
- Only a recovery answers all of that, so it starts one. An Echo already in a
  recovery is left alone: the one a failed run left is the safe place to be.
- From fastboot it asks with `fastboot oem reboot-recovery`, then with
  `fastboot reboot-recovery`. Measured 2026-10-25 on a Dot unlocked with amonet
  v2, LK `63cb91b-20221007_072309`: the oem command answers
  `FAILED (remote: 'unknown command')`, and `fastboot reboot-recovery` answers
  `Rebooting into recovery OKAY`, in TWRP 20 seconds later. Every `short` run
  measures the oem command on amonet v1.1.0's LK, `f379dba-20170906_000423`.
  The oem command goes first because a MediaTek LK can carry `reboot-recovery`
  out by writing `misc`'s boot control block, where the slot's priority and
  tries live, and nothing here measures whether this one does. A `stock` run
  that followed one skipped its `misc` write, which a write skips only when the
  partition already matches the image, so that Dot's `misc` still held what
  stock holds. That is as far as this is measured.
- The two spellings are one command. `fastboot reboot recovery` and
  `fastboot reboot-recovery` both send `reboot-recovery`: the host validates
  the target itself and rejects an unknown one without sending anything, read
  on fastboot 37.0.0, which answers `usage: unknown reboot target xyzzy`. So
  the radar's reading, `OKAY` in 0.076 s on `63cb91b-20221007_073612` with the
  recovery up 24 s later, and the Dot's, 0.463 s on
  `63cb91b-20221007_072309`, measure the same device command on two devices.
- Both arrived in the same fastboot. Android 9's `fastboot.cpp` takes
  `reboot [bootloader|emergency]` and holds no `reboot-recovery` at all;
  Android 10's takes `bootloader`, `recovery` and `fastboot` as targets and
  carries the command as well. So this step needs a fastboot from
  platform-tools r29 or newer, where the start-up check asks only for `-S`,
  which every release back to r19 has. An older host fails the command itself,
  and the stage reads that like a refusal from the device: the message then
  names the + button, and says the Echo's fastboot took neither command, for
  what is the host's age.
- A refusal the next command recovers from is dropped; `lk_build_desc`, which
  every report names, says which commands a bootloader has. Both failing prints
  what each said and asks for the + button. Ignoring those statuses cost that
  Dot's report: 3 minutes of waiting, then "most likely in Amazon's recovery"
  for a Dot still in fastboot. A non-zero `adb reboot recovery` is reported but
  stops nothing, since a reboot over adb can lose its reply after the Echo acted.
- The device is named again once the recovery answers, when nothing named it
  before. On Windows, 2026-12-13, a biscuit in TWRP 3.7.0_9-0 gave only `Echo`
  on USB, and its adb did not answer yet, as TWRP was still starting. The
  report then read its recovery but skipped the system image, as if it could
  not tell which Echo it was, and its own `ro.product.device` said `biscuit`.
- `system_a` is the reason it exists. Fire OS 5's image is 805,257,216 bytes
  against a 805,306,368-byte partition, so the write has 48 KiB of headroom
  and nothing checks it. Build 8149's report showed only a mismatched md5.
- Wear comes from the EXT_CSD, and from sysfs's `life_time` and
  `pre_eol_info` only when that read fails: where both arrive they repeat the
  same bytes, or show `0x00 0x00` beside an older card's reserved ones. The
  erase count comes only from the kernel log, which reaches back about 3,000
  seconds, so uptime is printed beside it. `cid` and `serial` are left
  unread, and GUIDs and the Echo's serial are masked: the run sets
  `ANDROID_SERIAL` to the Echo it picks, and the mask reads it.
- The kernel log's mmc lines are its last 60, and the card's first line is
  read on its own, so a log that still reaches the boot says so even after
  60 later lines. A filesystem's `mounted filesystem with` line and its
  `SELinux: initialized` line are left out: TWRP mounted `system_a` three
  times in one biscuit's report, and those lines were 10 of its 28, enough on
  a busier boot to push the card's errors past the 60. A mount that fails, or
  a journal it replays, still shows.
- Each answer the report parses into claims comes behind a marker of its own,
  because adb cuts the tail: `sgdisk`'s table, `/proc/partitions`, the `by-name`
  listing and the kernel log's two reads. One that does not arrive whole is
  printed as it came, or not matched at all, rather than parsed into claims
  about which names point nowhere. The other answers are printed as they came. A
  failed system write discards the image's first slice and keeps the record of
  its size, which is the number a report is run for.
- The report reads the Echo's state without the root run's probe, which stops
  on a partition table it cannot read: a damaged table is the case a report
  is run for. Any recovery is left alone, and one that is not TWRP stops the
  report rather than being restarted. An Echo that runs Fire OS without root
  is not restarted either, because its recovery is Amazon's. An unlocked
  fastboot is restarted into its recovery, which holds Amazon's until a root
  run writes TWRP; when no adb recovery answers within 3 minutes, the report
  says that is the likely reason. The Echo is left
  in its recovery afterwards, and the report ends by saying so.
- `write-test` separates the card, the cable and the host, which a failed
  install's md5 cannot. It writes one pattern over two paths that share no
  hardware: into `/tmp`, which is RAM, for adb and the cable with no eMMC in
  it; and from the Echo to its own `cache`, for the card with no USB in it.
  The eMMC leg writes the file the USB leg verified, so both carry the same
  bytes, and it is skipped when the USB leg proved nothing.
- It writes over `cache`, which holds nothing the Echo needs, so a
  part-written `system_a` stays as evidence. `unlock fireos5` does not format
  `cache`, so the filesystem this test leaves is the one the Echo boots with.
  The pattern is not zeros, because a card that writes nothing passes a zero
  test. It is every byte value followed by a
  word, so nothing a transport mangles goes unnoticed, and its odd length makes
  a slice written at the wrong offset hash differently.
- `cache` is formatted **first**, and small enough that its own blocks end well
  before the pattern starts, so the writes stay raw, like the `/system` write
  they stand in for, nothing is mounted while they land, and a run stopped part
  way leaves an Echo that still boots. The layout is pinned rather than inherited,
  because the boundary has to be an input: `-J size=4 -N 8192` with `-O
  ^sparse_super,^resize_inode -E packed_meta_blocks=1` puts the primary
  superblock, the group descriptors, the bitmaps, the inode tables and the
  journal inside the first 6.11 MiB of a 784 MiB cache, measured, against a 16
  MiB margin. `^sparse_super` also puts a backup superblock in every block
  group, at 128, 256 and up to 768 MiB (mke2fs 1.47), and the pattern overwrites
  those. The filesystem still mounts on its primary, and the last format writes
  all of it again: a filesystem over all of `cache` but its last 1 MiB.
- A write that does not answer in 30 minutes leaves `cache` as it is.
  `dd` may still be writing on the Echo, and a format under it could leave a
  filesystem that reads as fresh and is not. The one already there ends
  before the pattern starts, so the Echo still boots, and a rerun formats it
  first.
- `e2fsck` will not catch it if that boundary is wrong. With the default
  layout the journal is one extent at 12.33-28.33 MiB, and after overwriting
  from 16 MiB `e2fsck -fn` passed all five passes on a filesystem missing
  12.3 MiB of its 16 MiB journal: the journal's superblock survived, and its
  body is not checked on a clean filesystem. A mount, a write, an unmount and
  a second `e2fsck` are what prove a journal works.
- A test that cannot run must not read as a card that failed. So the digest
  comes back behind a marker, the writing `dd`'s errors are kept, and a
  refused `umount`, a target that is not a block device and a format that did
  not happen each say so: the read-back names the node it wrote, and a file in
  TWRP's RAM `/dev` would match itself. The reverse holds too: a `dd` that
  cannot write the card ends with a marker of its own, which blames the card.
  Each skip says which of its four reasons it was. The whole command is one
  line with no quotes, or Windows loses it.
- Measured on bryce in TWRP 3.7.0_9-bboe2: 128 MiB over USB at 20 MiB/s, then
  768 MiB written and read back at 18 MiB/s, both digests matching.

### A cache with no filesystem

- An Echo whose `cache` holds no filesystem roots fine and then cannot boot.
  `fs_mgr_mount_all` fails in init's `on fs`, so `post-fs-data` and
  `class_start main` never run: `zygote`, `netd` and `installd` have no
  `init.svc.*` property at all, while every `class core` service is up. So the
  Echo answers adb as root, `su` works, `/system` is mounted and read correctly
  -- and `sys.boot_completed` never arrives. It reads like a bad `/system` or a
  slow first boot. The reason is in dmesg, not logcat: `e2fsck: Bad magic
  number in super-block`, then `fs_mgr: Failed to mount an un-encryptable or
  wiped partition`, then `fs_mgr_mount_all returned unexpected error 255`.
- `unlock fireos6` wipes cache and `stock` formats it. `unlock fireos5`
  formats userdata
  only, so a cache damaged before a run survives it.
- `write-test` runs the test through the bootrom instead where a marker says
  a bootrom holds the Echo. `firebreak short` is how to reach that
  on one that shows no light and so has no recovery. It reads the last 64
  blocks of `cache` three times, then writes 1, 34 and 64 blocks and reads each
  back, then writes the first read back. 34 is the partition table, the first
  bootrom write of a short run; 64 is the most one command carries.
- v2.0.0's payload answers a block write only when the eMMC took it, and the
  same silence follows when the bytes never all arrive. So after a write with
  no answer the test sends a 4-byte memory read, `0x5000`. A payload that
  answers took the whole write and refused it, which blames the card; one that
  answers with the write's own acknowledgement was slow; one that stays silent
  is still waiting for bytes, or for the card.
- After a write the card refused or answered late, the test puts `cache`'s
  blocks back. After one the payload lost track of, it cannot, and says to
  unplug the Echo: the pattern stays at the end of `cache`, which holds nothing
  the Echo needs.
- A late answer is followed by the ping's own 4 bytes. When they do not come,
  the ping filled the end of a write that lost bytes on USB, so that blames
  USB, not the card.
- It reads the table first and skips a table that is not intact, so a stale
  `cache` entry cannot point the writes at another partition.
- Measured on a Dot from Windows 11, with boot0's header cleared so no short
  was needed: three reads agreed, writes of 1, 34 and 64 blocks read back
  unchanged, and `cache` read back as it was.

## The host

- Python 3.12 or later. Every documented way to run firebreak goes through
  uvx, which downloads a Python where none that new is installed, on macOS,
  Linux and Windows alike, so the floor costs a user one download at most.
  3.9 and 3.10 are past their end of life, and 3.12 has security fixes until
  October 2028. The floor was Apple's `/usr/bin/python3`, 3.9.6, before.
- The standard library and three pinned dependencies, so one uvx command
  runs it on macOS, Linux and Windows. adb and fastboot are the only external
  tools.
- A Python from the Microsoft Store writes under `%LOCALAPPDATA%` into its
  own `Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache`
  copy, and the processes it starts do not see that copy. Measured on Windows
  11 with Store Python 3.13.14, alone and under a uv environment: Python saw a
  file it wrote, and a `cmd` it started in that folder did not, by a relative
  or an absolute path. The fastbrick's `fastboot` loads its image from the
  cache, which fits one user's run on that Python: each of its 10 flashes
  exited 1 at once.
  The run stops when its Python, or the one its environment was made from,
  is under `WindowsApps`. It names `uvx --managed-python` or a python.org
  install. It does not name `py`: the launcher lists the Store
  Python too, and `py -3.13` ran it on that host.
- uvx does not pass its own options to firebreak, so a run cannot see
  `--managed-python`. A command that firebreak prints for a uvx run adds it
  when `sys.base_prefix` is a uv-managed Python's folder, such as
  `cpython-3.13.7-windows-x86_64-none`. uv can pick its own Python without
  the option, and the option then picks the same Python. Measured on
  Windows 11, 2026-11-24: with and without the option, uvx ran firebreak on
  uv's 3.13.7 and the check matched. With `--no-managed-python` it ran on a
  python.org 3.9 and the check did not match.
- Do not pipe a `fastboot` read into `head`. The closed pipe stops the host
  part way through the transfer and leaves the rest of the device's answers
  queued, so the next command reads the previous one's output: after a cut
  `getvar all`, 2026-10-29, `fastboot fetch` printed `partition-size` lines
  and `getvar product` answered with bytes that decode to nothing. The queue
  drains by itself over the commands that follow, and the link then answers
  in step again. No reboot and no replug were needed.
- On a terminal, `ERROR:` lines are red and warnings yellow. `NO_COLOR`,
  `TERM=dumb`, a pipe or a file turns that off. On Windows only Windows
  Terminal (`WT_SESSION`) gets color; the old console prints the escape codes
  as text. A blank line separates one kind of message from another.
- adb must be 1.0.36 (platform-tools r24) or newer: 1.0.32 answers
  `wait-for-recovery` with `unknown host service` and passes `shell -n` to the
  device. Ubuntu 22.04 and 24.04 ship 1.0.41. fastboot must accept `-S`, as
  every release back to r19 does. Every run checks `adb version` and
  `fastboot --help` for `-S`, the stock target included, because a route to
  stock can pass through fastboot. Old releases, run with no device, set
  these floors.
- Downloads go to `$XDG_CACHE_HOME/firebreak` (default `~/.cache/firebreak`), or
  `%LOCALAPPDATA%\firebreak` on Windows. The script moves what the old
  `overdub-firmware`, `overdub-root` and `overdub-stock` directories hold into
  it before it reads the cache, so an interrupted downgrade's marker survives. A
  name already in the new directory stays in the old. Each is checked against a
  pinned SHA-256 before use and on every run. `stock` extracts its build's
  images into a `stock-<serial>` folder in the cache and deletes it when the run
  ends, even a run that fails or is stopped, and before it extracts, for a run
  killed before it could: kept, the images came to about 1 GB a build, and
  nothing read them again but a second `stock` to that build, which can extract
  them again. A fresh folder also cannot hand one device's image to another:
  biscuit's OTAs and radar's share build numbers while shipping different
  firmware, and a block-style OTA keeps a `system.img` whose sidecar hash
  matches, so a folder named only by its build once could. The
  `stock-<device>-<build>` and `stock-<build>` folders of earlier releases are
  never read again and hold their images until the cache is cleared. The amonet
  trees unpacked from the two zips are not, and neither is the system image
  built from Fire OS's.
- The system image's directory is named after the zip's hash, so a new zip
  builds a new image. Its `md5` file is written last and synced with the
  slices before the directory is renamed into place. It names the image's
  md5, its 4 KiB blocks and its slice count, and the script trusts a directory
  only when all three are there and every slice starts with the gzip magic. It
  rebuilds otherwise, so a directory from a firebreak that wrote one
  `system.img.gz` is rebuilt, and one from overdub's `dot_firmware.py`, which
  writes the same slices, is used as it is. If the md5 read back still fails
  after the last try, the script deletes the first slice, which works even
  when another process holds the rest open.
- Each stage names the downloads it uses. A run fetches those of the stages
  on the route from the Echo's state to the target's goal, and no others. A
  `stock` run that finds TWRP fetches only the build. A run to
  `unlock fireos6` from v1.1.0's TWRP does not fetch Fire OS 5.
- `tests/test_needs.py` checks each stage's downloads against its code, for
  every target. It reads the source of the stage and of each firebreak
  function it calls, and collects the downloads passed to `fetch` and
  `unpack`. It runs nothing. It decides an `if` only when the condition has
  no call, such as a check on the target's goal; otherwise it takes both
  branches. A stage must name every download its code always makes, and
  nothing else. The one exception is v1.1.0's zip in the LK check, below,
  which a stage may name.
- amonet v1.1.0's zip is a need only where the Dot still runs v1.1.0's LK.
  On amonet v2's TWRP the LK check matches v2's `lk.bin` first, so a run to
  `unlock fireos6` from stock fastboot does not fetch it. Were `lk_a`
  to match neither, the check would fetch it itself.
- Every unlock from stock fetches amonet v2.0.1's zip, because the fastbrick
  payload for the Echo's bootloader is in it. The bootrom step names it too:
  an Echo whose `boot0` is erased cannot be revived without it. amonet publishes
  it only as an XDA attachment, which refuses an unattended download, so the
  zip has a second source that a run takes first, and the thread in a browser
  is the fallback. That keeps the route unattended while the first source
  answers.
- The first source gets 8 seconds, where a source of last resort gets 60. The
  60 is a socket timeout rather than a deadline for the whole transfer, so it
  bounds a stall and not a slow link. A refusal, a 403 and a 404 all come back
  at once; only a network that drops the packets waits out the timeout, and
  that wait lands in front of the browser the run falls back to.
- A zip's unpacked tree lives under the name its `Download` carries, and
  `unpack` rebuilds it only when that directory is missing. Re-pinning a zip
  that keeps its old directory name therefore downloads the new archive and
  continues using the old tree. v2.0.1's name carries a `-2` for that reason.
- A download sends firebreak's own `User-Agent`. Cloudflare answers
  `Python-urllib` with a 403 and the body `error code: 1010`, which bans a
  request by its browser signature. Amazon's CDN, GitHub and PyPI all serve
  that agent as well, so every download sends it rather than only the ones
  that need it.
- The run downloads nothing while it waits for an Echo it has not seen. That Echo
  can be another device, or can need nothing. An Echo that waits where the next
  state is known starts the downloads in a background thread: an unmodified
  Echo, booted, comes back in its own fastboot after the gesture, and amonet
  v2.0.0's fastboot comes back as its TWRP. So the downloads overlap the
  gesture.
- `boot-root.zip` may come through the browser, so the background thread never
  fetches it. The main thread fetches it before the other downloads, so the
  one step that can need the user comes first and does not land in the
  gesture's instructions. The ordering still holds now that the browser is
  only a fallback: it stops mattering when no download needs a browser at all.
- The run names the device before it starts that thread, and again before the
  first stage. A device plugged in after the run started is then refused
  before the route's downloads. The probe of a rooted Fire OS 5 Dot downloads
  nothing: it compares `recovery` against TWRP 3.7.0_9-bboe2's pinned size and
  SHA-256, and a recovery that is not that one needs no name of its own.
- The main thread waits for that thread's locks half a second at a time.
  On Windows, Ctrl-C does not interrupt a blocking lock wait, so one long wait
  would ignore it until a 397 MB download ended.
- The downloads are at most about 476 MB. With the unpacked trees and the system
  image, the cache holds about 1.3 GB.
- Before each stage, the script waits for every download on the route and
  checks it. A bad download then stops the run with the Echo unchanged, except
  on a donut in its bootrom or kamakiri's fastboot, as the next bullet says. A
  route can end before the goal: emOS reboots into a recovery the run names
  only when it sees it. The next stage then downloads the rest.
- A donut's bootrom answers for about 40 seconds before its watchdog restarts
  it, and a fastboot left sitting stops answering. So in its bootrom and in
  kamakiri's fastboot the main thread waits only for what that stage needs,
  kamakiri's archive, and the rest, the Fire OS OTA first, comes once TWRP is
  up. Measured in the simulator, 2026-12-07: with the OTA not yet in the
  cache, a run that fetched it before the bootrom stage missed the bootrom,
  and its watchdog restarted the donut into stock. On hardware the same day, a
  donut on stock 8349 with neither 8888's OTA nor its images in the cache: the
  bootrom answered 16 s in, and the OTA downloaded and verified after TWRP
  came up, 1m 27s in. A bad OTA then stops the run in TWRP rather than with
  the donut unchanged.
- The downloads run one at a time, in the route's order, so the first stage's
  come first: amonet v2.0.0's zip for the fastbrick. Fire OS is 397 MB of the
  476, and one download filled the line at about 40 MB/s, so parallel
  downloads would only delay that zip.
- Nothing deletes a download, so a later run downloads nothing. A rooted run
  prints the cache's path and size and says it is safe to delete.
- The emOS probe and the bootrom step need pyserial, which the wheel and the
  source install both declare as a pinned dependency. Nothing downloads it: a
  run that cannot import it is a broken install, not a case to recover from.
- A run asks PyPI once whether a newer firebreak exists, through
  update_checker, after it refuses root and before it starts adb, so a root
  run cannot leave a root-owned `~/.cache`. It prints a notice only when one
  does, with the way to upgrade, `uvx firebreak@latest`, as the README gives
  it. The command goes on a line of its own, outside the 79-column wrap, so a
  copied line holds all of it.
- The check keeps each answer for an hour. `--no-update-check` skips it. A
  child never checks.
- Each request has a 1 s timeout: with PyPI unreachable through a dead proxy,
  a run that stopped at the adb check took 1.2 s. The timeout does not cover
  DNS: with a resolver that never answers, the same run took 8.8 s. A failed
  check is also kept for an hour. The check catches every exception, so it
  cannot stop a run.
- firebreak's version is `__version__` in `firebreak/__init__.py`. hatchling
  reads the package's version from there too, and a test checks the installed
  one equals it.
- The one child left is emOS's, `python -m firebreak _child emos`, with
  `site-packages` on its `PYTHONPATH`. A path to re-run would not do: the
  wheel's Windows launcher is an `.exe`.
- `-m` puts a child's working directory first on its import path, so a child
  runs in the cache or amonet's `modules`, never where the run started. A
  `firebreak` directory there would replace the package, and a `serial.py` the
  pinned wheel. The child drops that entry before it does anything else. It
  checks the entry first: under `PYTHONSAFEPATH` Python adds no such directory.
- `adb get-state` reports `unauthorized` on stderr, so the script reads both
  streams.
- The run uses the one Echo on USB in `adb devices -l`, and ignores network
  adb: a rooted Echo with tcp/5555 open would make `adb get-state` answer
  `more than one device/emulator`. The run sets `ANDROID_SERIAL` to that
  Echo's serial, which fastboot follows too, and picks again on every poll,
  because each reboot drops the Echo off USB.
- firebreak works on one Echo at a time, and every poll stops the run when
  more than one is on USB, in any mode: it counts the devices the USB scan
  above lists, and names their products. It counts only what an Echo shows:
  a product an Echo names itself by, a TWRP model on TWRP's ID, or the
  bootrom, preloader or fastboot IDs. The scan's vendors also cover MediaTek
  Wi-Fi adapters and Amazon's Kindles, and its Google IDs a phone in
  `mtp,adb`, and none of them may stop a run on that count. Raw USB that
  finds two bootroms stops the run as well, rather than read as no bootrom.
  adb and fastboot stop on a second device of their own too, and so do both
  ways into a bootrom, raw USB and a serial port, which would otherwise take
  the first they found. A count across the modes is needed because each
  probe sees only its own: one Echo in Fire OS and another in its bootrom
  each give their probe one device.
- adb's pick passes over a device that `adb devices -l` names as something
  else: its `device:` field, without `_puffin`, is no Echo's codename, and
  its `model:` is no Echo's model. Otherwise a phone with USB debugging, on
  USB while the Echo has no adb, would be read as the Echo, and a rooted
  one as `rooted`, which the donut's route to TWRP answers by writing that
  device's `misc`. An `unauthorized` device lists neither field, so it still
  counts: an Echo locked to another key shows that way. On 2026-12-19 a
  donut in TWRP listed `model:Echo_Dot__3rd_Gen_ device:donut`.
- A user's `ANDROID_SERIAL` is dropped at the start of a run, with a
  warning, because it cannot pick an Echo in every mode: a bootrom and a
  preloader give USB no serial, so a run pinned to one would lose its Echo
  at the step that writes its bootloaders, or not tell it from another. It
  is dropped from the environment, too, so that no adb or fastboot the run
  starts follows it.
- Windows 11's adb prints no `usb:` field, so there a line counts as USB unless
  its serial is `host:port` or `emulator-*`.

### What adb shell carries

- Binary from the host goes by `adb push`, binary from the Echo by
  `adb exec-out`, and `adb shell` carries only text whose shape is checked.
  The one exception is the `/system` write, which puts the image on `adb
  shell`'s stdin where a probe has shown that this host's adb carries 1 KiB
  holding 0x1a unchanged, and pushes it in pieces where it has not.
- A Windows adb reads its own stdin in text mode, where 0x1a ends the file, so
  `adb shell` truncates a stream there. Every other byte survives: NUL, CR, LF
  and EOT all arrive. Fire OS 5's system image holds 1,421,626 of them and the
  first is at offset 238, so 238 of 385,745,930 bytes reach the Dot and
  `gunzip` writes 12.
- Nothing reports it. A pipeline carries its last command's status, so `gunzip`
  fails, `dd` exits 0, and the only symptom is an md5 that does not match --
  which reads as a failing eMMC. On Fire OS 6, which has no `gunzip` at all,
  the same stream also exited 0 having written nothing. So each such command
  ends in a word of its own, `gunzip` touches a file when it fails, and `dd`'s
  own status ends the pipeline. The word is what the host accepts: silence is
  a failure, because `adb shell` can exit 0 whatever happened remotely, and a
  `dd` that cannot write the card would otherwise read the same as a stream
  that arrived.
- `gunzip` reports a damaged gzip but not a missing one. toybox 0.7.6 exits 1
  on a stream cut at 0x1a (`gzclose: Illegal seek`) and on a corrupted body
  (`gzread: incorrect data check`), so the marker appears for both. On input
  with no gzip magic it exits 0 and behaves like `cat`: 17,000 bytes in,
  17,000 straight out, which `dd` would then write to the partition. So each
  slice is checked for the gzip magic on the host before the cache is used.
  A build that did not finish never reaches the cache: it is renamed into
  place only after its `md5` file is written.
- A slice that arrived intact, by its md5 on the Echo, and still did not unpack
  can only be bad on the host. The sliced route deletes it and stops, so the
  next run rebuilds the image rather than failing the same way. The stream
  route cannot tell which slice failed, so it unpacks each on the host and
  deletes the ones that fail there too.
- Outbound is the same class. `adb shell` on Windows expands LF to CRLF, so the
  partition table, its backup copy and `misc`'s boot control block come off
  the Echo by `exec-out`, and each read checks its own length.
- `exec-in` is not the way round it. It is binary-safe, but it returns before
  the Echo has finished -- 4.7 MB still in flight at 16 MiB, complete and
  identical 5 s later -- and reports no status at all: `exec-in 'exit 7'`
  answers 0. On amonet v2.0.0's TWRP a pipeline through it either fails at once
  or hangs with nothing started on the Dot.
- Measured on one Dot from two hosts minutes apart, same recovery: Windows 11
  with adb 36.0.1 against macOS with adb 37.0.0.

### Linux permissions

- adb, fastboot and the bootrom's serial port need the Echo's USB devices open
  to the user. Ubuntu's `android-sdk-platform-tools-common` and
  android-udev-rules, which LineageOS points to, list other Lab126 products
  but not a booted Fire OS 5, `1949:0110`. Fire OS 6 is MediaTek's
  `0e8d:201c`, which Ubuntu's package marks as an adb device and a
  distribution without it leaves to root. Other guides for this Dot use
  `sudo`.
  These rules, in `/etc/udev/rules.d/51-echo-dot.rules`, cover every state,
  the serial port included:

  ```text
  SUBSYSTEM=="usb", ATTR{idVendor}=="1949", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", ATTR{idProduct}=="4ee2", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", ATTR{idProduct}=="d001", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="usb", ATTR{idVendor}=="0bb4", ATTR{idProduct}=="0c01", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="usb", ATTR{idVendor}=="0e8d", ATTR{idProduct}=="0003", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="usb", ATTR{idVendor}=="0e8d", ATTR{idProduct}=="201c", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="tty", ATTRS{idVendor}=="0e8d", ATTRS{idProduct}=="0003", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  SUBSYSTEM=="tty", ATTRS{idVendor}=="1949", ATTRS{idProduct}=="2007", MODE="0660", GROUP="plugdev", TAG+="uaccess"
  ```

  Then `sudo udevadm trigger`. A rooted Fire OS 5 is `1949:0110` (adb alone, set
  in its boot image; the `mtp,adb` Fire OS 5 otherwise runs is `1949:0112`),
  a rooted Fire OS 6 8146 `0e8d:201c` (adb alone, one interface), TWRP
  `18d1:d001` and `18d1:4ee2`, fastboot `0bb4:0c01`, the bootrom
  `0e8d:0003`, and emOS's serial console `1949:2007`. The `usb` line for `1949`
  covers emOS's USB device but not its `/dev/ttyACM*` node, which is `dialout`'s
  without the `tty` line.
- `uaccess` covers a user at the machine; over SSH the user must be in
  `plugdev`. A new group reaches only new processes, and a running adb server
  keeps its old permissions: with the group added and the old server up,
  `adb devices` listed nothing. So after `adb kill-server`, `sg plugdev -c`
  runs a script with the group, without a new login.
- The script refuses to run as root: the downloads would belong to root, and
  the rules make `sudo` needless.
- It checks at start that the process has `plugdev`, even for a desktop user
  covered by `uaccess`, so the check is one question. A user not in the group
  gets the rules and the commands to add them, starting with `groupadd -f
  plugdev` because Fedora and Arch have no such group. A user in `/etc/group`
  whose shell predates that gets `adb kill-server` and the `sg` line. The `sg`
  line repeats the command as run, interpreter, path and flags included,
  because a bare relative path is wrong from another directory.
- The process has `plugdev` when it is among its supplementary groups or is
  its effective group. `sg plugdev` sets the effective group and leaves the
  supplementary ones as they were, so a check of the supplementary groups
  alone refused the very `sg` line it had printed. Found on 2026-11-28 by the
  simulator's tests on GitHub's Ubuntu runners, which ran them under `sg
  plugdev` after adding the runner user to the group.
- Without the rules adb lists the Echo as `no permissions`. When that lasts 5
  seconds and nothing else listed is usable, the run stops and prints
  the same rules and commands. A shorter spell is udev still setting
  permissions. A phone the user cannot open, beside an Echo that answers, does
  not stop them.

## Unlock: amonet v2

- A Dot in v2's unlocked fastboot reaches its TWRP with
  `fastboot reboot-recovery`, so every target starts it from there rather than
  asking for the + button, which is left for a bootloader that takes neither
  that command nor the oem one. Both are asked for, in that order, because
  `State.UNLOCKED_FASTBOOT` is any unlocked LK that is not v1.1.0's: biscuit's
  older ones and radar's, where neither command is measured. The transition
  sits beside v1.1.0's fastboot in the table every target shares.
- The stage writes the device's own TWRP to `recovery` first, as amonet's
  `fastboot-step.sh` does, but only where `lk_build_desc` is the one the
  device's unlock declares as its own. Nothing else promises a TWRP is there:
  a `stock` run writes no `recovery`, and a chain write stopped between its
  reboot and its TWRP leaves whatever was there before. Nothing can read it
  back from there either, so the write is what makes the restart safe:
  measured on amonet v2's LK `63cb91b-20221007_072309`, 2026-10-29,
  `fastboot oem help` and `fastboot get_staged` both answer
  `unknown command`, and `fastboot fetch` reports no `max-fetch-size` at all.
  `getvar` gives each partition's size and type, which says nothing about its
  contents. The gate is what makes
  the write safe, because a recovery image must match the execution state its
  LK starts a kernel in, and that state is a property of the chain: see
  [Which TWRP each route needs](#which-twrp-each-route-needs). An unlocked
  bootloader the device does not declare takes the restart alone, as before.
- Only biscuit declares one, `63cb91b-20221007_072309`, which amonet v2's
  `lk.bin` reports because it patches Fire OS 6's LK and keeps its build
  string. A locked stock 8146 reports it too, so the string alone proves
  nothing; read in the unlocked branch, where a stock Dot cannot be, it does.
- What that fastboot reports, read whole on 2026-10-29 from a Dot on amonet
  v2.0.1: `unlock_status` `true`, `lk_build_desc`
  `63cb91b-20221007_072309`, `pl_build_desc` `531fa14-20170929_175430`,
  `kaeru-version` `2.0.0-gab93750`, `brom-cmd-dis` `0`, `rpmb_state` `1`,
  `unlock_code` `0x16aab1acfcfd6bec`, `max-download-size` `0x6d00000`,
  `boot-reason` `BCB`, `current-slot` `a`, `slot-count` `2`, `kernel` `lk`,
  `prod` `1`, `warranty` `no`, `secure` `yes`, the three anti-rollback
  versions, the serial, and a size and type for each of the 16 partitions.
  `secure` stays `yes` on an unlocked Dot, so it says nothing about the
  unlock.
- Two of those are leads nothing here has followed. `kaeru-version` names the
  payload amonet v2 writes to `expdb`, so a bootloader that reports one is
  amonet's rather than a stock LK that shares its build string, which is what
  the gate above works around. And `brom-cmd-dis` looks like the bootrom USBDL
  fuse that `check_brom` reads from devinfo over the payload, which would tell
  a device whose bootrom is reachable from plain fastboot. **A stock LK reports
  neither**, read on 2026-11-01 from a radar left in fastboot by `stock 8349`:
  each `getvar` printed the name with nothing after it and finished, which is
  how fastboot reports a variable a bootloader does not know. So the
  `kaeru-version` gate holds on the one stock bootloader it has been asked,
  and an amonet LK is the only one measured to answer. **Neither is read from
  amonet v1.1.0's LK, or from a device whose fuse is set**, so the values
  themselves are still one reading on one bootloader.
- `unlock fireos5` overrides the stage, because for that target v2's fastboot
  can be the way into the bootrom. Where the bootloader is the declared one,
  the run writes that TWRP and continues from v2's TWRP to write v1.1.0's
  chain in place, which is the route the section below prefers anyway, and
  boot0 is never erased. The erase and the bootrom are for an unlocked
  bootloader that is not amonet's, where no TWRP can be written safely and
  the bootrom does not care which LK is there.

- The unlock that holds a device's fastbrick payloads maps an
  `lk_build_desc` to its image, and `fastbrick.img` takes any other. On
  biscuit the map is `fastbrick-20221007.img` for `63cb91b-20221007_072309`
  and `41fb3ce-20221007_151724`, and `fastbrick-20260617.img` for
  `2c3569d-20260617_045829`. amonet's own map lists only the first of the
  20221007 pair; the second ships in 4310, 4313 and 4315, takes that image
  from the release below, and the default image does not unlock it. On radar
  the map is amonet-radar's own: `fastbrick-20220524.img` for
  `59779ca-20220524_183401`, Fire OS 5.5.5.4's LK, `fastbrick-20221007.img`
  for `63cb91b-20221007_073612`, `fastbrick-20260617.img` for
  `2c3569d-20260617_051433`, and the default for `41fb3ce-20221007_153017`.
  The stage unpacks the archive the map names for the
  bootloader in front of it, which is the unlock's own unless `payloads` say
  otherwise, so an Echo takes amonet-radar v1.0.1's payloads rather than a
  biscuit zip's.
- A `lk_build_desc` that is not one of the LKs the device's module lists, and
  is dated no earlier than the newest it does list, stops the stage before the
  flash. The fallback is a payload built for an older bootloader, which is
  sound for an older LK that ships no payload of its own and is a guess on one
  Amazon has not shipped yet: the flash goes to the `brick` target, which runs
  the payload rather than storing it, so a wrong one runs wrong code. The
  threshold is the newest date the device's own LKs carry, so adding an LK
  moves it, and an unknown LK on that same date is refused too: 4315's LK and
  8338's share a date with another, so one date can carry two bootloaders. A
  description the stage cannot read is refused as well, where an LK that
  reports none at all is the oldest kind and keeps the fallback. A device that
  lists no LK of its own refuses every bootloader, which is what a device
  whose payloads nobody has mapped should do.
- Each payload's tail is byte-derived from the LK it targets, which is how a
  mapping can be checked without a Dot. Of the 33,951 distinct 16-byte windows
  in `fastbrick-20260617.img`'s last 137,684 bytes, read at a **4-byte
  stride**, 33,950 appear in 8338's `lk.img`, against 30,851 in 8149's.
  `fastbrick-20221007.img`'s tail is the mirror of that. The stride is what
  makes these numbers reproducible: at every offset the same comparison gives
  135,411 and 135,403, which say the same thing in different units.
- The layout behind that, read on 2026-10-31 from the images alone, because
  both kits ship prebuilt images with no builder and no source. A specialised
  Fire OS 6 payload is a constant 114,294,904-byte sled, then the target LK
  from its offset 632, cut so the image ends at the hook. The hook is the only
  place the copy differs from the LK: 8 bytes at LK `0x21bec` on biscuit, where
  `01 46 02 48 78 44 ff f7` becomes `00 4c 20 47 84 ff ca 4b`, an
  `ldr r4,[pc,#0]; bx r4` and the literal `0x4bcaff84`. Nothing else in the
  137,596-byte tail changes. The Thumb-2 reading is by eye from the bytes.
- So rebuilding for a new LK is: slice the new LK, apply the same patch.
  biscuit's `63cb91b-20221007` and `2c3569d-20260617` LKs take the same offset
  over the same original bytes with the same replacement and the same branch
  target, four years and two LK sizes apart. radar's two do the same at its own
  offset. So within a device the hook is tied to Amazon's LK source rather than
  to a build.
- **A hook does not carry between devices.** radar's `2c3569d` payload patches
  **4** bytes at LK `0x21866`, `04 f0 d1 fa` becoming `8e f7 8e ec`, a
  retargeted `bl` rather than biscuit's load and branch. Different offset,
  length and shape. The byte pattern biscuit hooks occurs twice in every LK
  here and radar's second occurrence shares 30 of the 32 bytes that follow
  biscuit's, which is enough to look conclusive and is not. The sleds do not
  carry either: biscuit's and radar's specialised images agree for 16 bytes.
  Only the sled's length is shared.
- `fastbrick-20220524.img`, radar's for 5.5.5.4, is laid out the other way
  round: 5.5.5.4's LK sits at image offset 712, verbatim for 356,224 bytes to
  the end of the LK's own content, and the sled follows it. So the layout above
  is the Fire OS 6 one rather than the only one.
- The payload checks the device itself, and it is an IDME check rather than a
  USB one. It switches the eMMC to BOOT1, reads IDME and compares
  `device_type_id` against a literal of its own: `A3S5BH2HU6VAYF` in every
  biscuit image, `A7WXQPH584YP` in every radar one, the default included. Its
  strings are `Device type check:`, `Actual device type ID: %s`,
  `Expected device type ID: %s` and `Device mismatch, aborting!`, the last of
  which `stage_fastbrick` reads for. So the check guards
  against the wrong device and not at all against the wrong LK.
- The payload has no fastboot channel of its own. Its log goes to
  `video_printf`, and an Echo has no display. To fail, it overwrites two of
  LK's strings in memory, `the command you input is restricted on locked hw`
  and `This partition doesn't exist`, with its message, and LK's own failure
  sends that message as the `FAIL` reason. The copy does not check length, so
  a message longer than the string it replaces overruns it. On a mismatch the
  payload formats `Expected %s` and `Actual %s` and passes them to the
  function that sets the LED ring's color, which does not use them. So no
  route sends the device type to the host. This is read by disassembly of
  biscuit's v2.0.1 `fastbrick.img`, 2026-11-08. The payload region of
  `fastbrick-20221007.img` is byte for byte the same.
- A missing ID gives the same refusal. When IDME holds no `device_type_id`,
  the payload goes straight to `Device mismatch, aborting!`. So the refusal
  does not prove that the IDs differ. An IDME that cannot be read at all
  stops the payload earlier, with `Failed to read IDME`, on another path.
- On 2026-11-08, from Windows, radar's default `fastbrick.img` went to a
  biscuit on `beb022a-20211202_231918`. The exploit started, and the payload
  refused the Dot with `FAILED (remote: 'Device mismatch, aborting!')`, with
  no `(bootloader)` line before it. So the default image crosses devices as
  well as LKs.
- No other route reads the device type from a locked Echo. On the same Dot,
  stock 5.5.5.4 showed nothing on USB for 3 minutes after `fastboot reboot`,
  the locked LK's `getvar all` gave only `serialno` and `product`, and
  `oem idme ?` answered `restricted on locked hw`. A user's biscuit on
  `63cb91b-20221007_072309`, which reports `BISCUIT` in fastboot, was
  refused on 2026-11-07 from Windows. The same flash by hand afterwards
  answered `restricted on locked hw` after the send: the exploit did not
  start, so the payload did not run its check that time.
- Every image carries both `Mode: VBAR overwrite (%s handler)` and
  `Mode: PTR overwrite (func @ 0x%08lX)`. A specialised image has the LK copy
  and the function patch, so it takes the second; the default carries no
  bootloader at all, so it takes the first, overwriting the exception vector
  table instead, which is tied to no one build. That is a mechanism for the
  default crossing LKs, and it fits the default unlocking radar's `63cb91b`
  while failing biscuit's `41fb3ce`.
- Two things are still missing to build one here. The branch target
  `0x4bcaff84` is an absolute DRAM address that depends on where the overrun
  lands, so another device's needs its LK load address read or measured. And a
  wrong payload runs wrong code at the `brick` target, so trying one needs a
  device that can be recovered, which means the short.
- `fastbrick-20260617.img` unlocked a Dot on `2c3569d-20260617_045829`,
  2026-10-25, on the first flash of the run: a `stock 8344` left that
  bootloader, and the run that followed rooted the Dot. So the mapping that
  payload's tail predicted holds on a Dot.
- `41fb3ce-20221007_151724` takes its payload from amonet v2.0.0, where
  every other bootloader takes the unlock's own v2.0.1. v2.0.1 rebuilt
  `fastbrick-20221007.img` for the bootloader it is named after: 135,408 of
  the 135,416 distinct 16-byte windows in its last 137,684 bytes are in
  8149's `lk.img`, against 107,166 in 4315's, where v2.0.0's tail is close
  to neither. Measured: v2.0.0's unlocked a 4315 Dot on 2026-10-05 and
  again on 2026-10-25, one flash each; v2.0.1's left it to boot stock
  twice, after a flash that ran past 8 seconds as a started exploit does.
  The default image is no way out of that bootloader, which refused it 10
  times and by hand answers `the command you input is restricted on locked
  hw` after the send.
- v2.0.1 rebuilt the default `fastbrick.img` too, 129,517 bytes of the same
  114,294,816, and that one still unlocks: `beb022a-20211202_231918` on
  2026-10-25, rooted by `unlock fireos5` in 8 min 6 s. Its tail carries no
  bootloader, where a specialised payload's is a copy of one: 383 of its
  31,400 windows are in 5.5.5.4's `lk.img`, in either release. Fire OS 5's
  other three LKs take it too, last measured on v2.0.0's copy.
- A payload archive is unpacked once the stage knows the bootloader, so only
  a Dot on 4310, 4313 or 4315 fetches v2.0.0's 56 MB, and it does so while
  the Dot waits in fastboot. It is on the XDA thread like v2.0.1's, so it
  takes `browser=True`, the prefetch leaves it alone and the mirror answers
  first. That download is unmeasured: the run that took it had the archive
  cached.
- An LK older than Fire OS 5.5.0.3 reports no `lk_build_desc` at all, and no
  `pl_build_desc` either. The stage reads both and takes `bin/fastbrick.img`
  where neither answers, as amonet's own script does on an empty field.
  `pl_build_desc` is absent before 5.5.0.3 and present in every build after
  it, so an Echo that gives it without `lk_build_desc` is not an old
  bootloader, and the stage stops there without writing. `getvar` returns an
  empty string alike for a timed-out read, a variable the LK does not
  implement, and one it implements but leaves blank, so the stage cannot tell
  those apart. It reads both strictly, and a read that times out stops the
  run. A fastboot that answers an error without naming the variable still
  reads as an LK that does not implement it; nothing here measures what such
  a read looks like.
- The unlocked branch of `probe` still reads an empty `lk_build_desc` as
  `starting`, because amonet's own LK reports the field: an empty read there
  is an Echo part way through a boot, not an old bootloader.
- On a stock Dot that reported neither field, 2026-10-24: rooted Fire OS
  5.5.5.4 in 8m06s.
- A flash that returns means the exploit did not start, so it is retried, up to
  10 times. A flash still running after 8 seconds means the exploit is running:
  the script stops fastboot and leaves the Echo to reach TWRP.
- After 10 returns no other image is tried, because a wrong payload runs wrong
  code. The bootrom does not care which LK is there, so a device with a test
  point is pointed at `short`, with `--device` so that `short` can say where
  the point is, and at its XDA thread when it has one.
- `eMMC-RO` or `Device mismatch` means the payload refused, and the Echo is
  unchanged.
- `fastbrick.img` unlocked a stock radar on its Fire OS 6 LK,
  `63cb91b-20221007_073612`, on the second flash of that run.

## Targets

| target | ends in | stops at |
| --- | --- | --- |
| `unlock fireos5` | amonet v1.1.0, TWRP 3.7.0_9-bboe2, rooted Fire OS 5.5.5.4 | amonet-fireos5-bboe-booted |
| `unlock fireos5 [--factory-reset]` on the Echo Spot | amonet-rook v2.0.0's TWRP, root adb on Fire OS 5.5.6.9-9181 (690918120); its `/system` written only over an older build, or with `--factory-reset` | rooted |
| `unlock fireos6 [--factory-reset]`, the default | amonet v2.0.1's TWRP, `boot-root.zip` on the Fire OS 6 installed; with `--factory-reset`, or no Fire OS 6 installed, on the default build, 8888, in both slots | unlocked-booted |
| `stock [BUILD]` | Amazon's Fire OS 6 `BUILD`, the default build when left out, the whole Echo erased | stock-booted |

- Each poll picks the stage for the state found and the target, so a run
  goes from any state to any target, a rooted Echo included. Every state has
  at most one stage per target, so a table does what a search over the
  stages would.
- Each stage in the table says how many steps it prints and which state it
  leaves the Echo in. Before each stage the run walks the table from the
  current state to the target's and shows that total. A walk that meets a
  state it cannot predict past, such as emOS, whose TWRP depends on the
  chain under it, shows `?`. An Echo that lands somewhere else is walked
  again from there, so the total changes only when the Echo surprised the
  run. Step numbers only go forward.
- amonet v1.1.0's own unlock and the bboe one write the same /system, boot
  image and Magisk. Only `recovery` differs, and the write from amonet v2's
  TWRP puts the target's own TWRP there. A Dot already on amonet's TWRP 3.2.3
  reaches `unlock fireos5` with that one write, from Fire OS through `su`, and needs
  no stock restore.
- Booted Fire OS 5 has no `md5sum`. So the probe and the write read
  `recovery` back through `adb exec-out` and `su`, and hash it on the host.
  On a Dot, 13,953,024 bytes took 2.2 s. One read, at the larger image's
  length, answers for both TWRPs.

### Install: Fire OS 6 with boot-root.zip

- With `--factory-reset`, the XDA procedure: in the device's amonet TWRP it runs
  `twrp wipe cache`, `twrp format data`, and `twrp install` of the OTA twice,
  with a reboot into recovery between, then `twrp install` of
  `boot-root.zip` and a reboot. A run with `--factory-reset` reboots an Echo
  already rooted on Fire OS 6 into TWRP for it. Without the flag, that Echo is
  at the goal and the run changes nothing.
- It pushes the OTA to `/sdcard` before each install. A `/sdcard` on a
  `/data` that did not mount is TWRP's RAM: the push and its read-back pass,
  and the reboot loses the file.
- Each file it pushes to `/sdcard` is deleted once it is no longer needed:
  `boot-root.zip` after its install, and `update.zip` after the second slot's,
  since `/sdcard` keeps it through the reboot between the two. The second
  slot pushes it again only when the copy there no longer has the OTA's md5,
  so the eMMC takes the 109 MB once. Each delete waits until TWRP is done with
  the file: `update.zip`'s until no `update_engine` runs, and
  `boot-root.zip`'s until `recovery.log` shows its updater ended. adb can
  drop while TWRP goes on installing, so the end of `twrp install` is not
  proof. `/sdcard` is
  `/data/media` in userdata, so a file left there stays through every boot and
  goes into every backup. On 2026-11-09 a white biscuit held a 109 MB
  `update.zip` from an unlock on 2026-10-12. The delete ends in a marker that
  only prints once the file is gone. Without it the run warns that the file
  may still be in userdata and goes on, because the Echo is rooted by then.
- The userdata wipe is `twrp format data`, not `twrp wipe data`. In TWRP's
  source, android-9.0, `wipe data` on a `/data` that holds `/data/media`
  deletes every file but `/data/media`, on a `/data` TWRP mounts without
  `discard`, so every freed block keeps its bytes. Measured on a biscuit's
  TWRP 3.7.0_9-0, 2026-12-08: a kept 4 MiB file's 69,905 marker copies were
  all still on its blocks after `twrp wipe data`, in 3 s. `format data`
  formats the whole partition, `/data/media` included, as Amazon's own reset
  does. This TWRP runs `mke2fs -t ext4 -b 4096`, which discards the
  partition first, then `e2fsdroid` for the labels, then makes `/data/media`
  again, labeled, and mounts `/sdcard` on it. Measured on the same biscuit the
  same day: a 4 MiB file on `/sdcard` put 73,584 marker copies on userdata,
  and after `twrp format data`, in 4 s, its blocks read all zeros. Fire OS 6
  8888 then booted from that userdata into its setup. The whole `unlock
  --factory-reset` on that biscuit, 2026-12-09: the wipe step took 5 s with
  no warning, and 6 steps in 4 min 44 s ended on rooted 8888 with no saved
  Wi-Fi and nothing in `map.db`. A radar's and a donut's TWRP, read the same
  day, are 3.7.0_9-0 as well, with the same `mke2fs` 1.43.3, `e2fsdroid` and
  `/sdcard` on `/data`. The whole run on a donut on rooted 8888 took 8 steps
  in 6 min 42 s, the wipe 6 s with no warning, and ended on rooted 8888 with
  no saved Wi-Fi. A TWRP built with
  `make_ext4fs` in place of `mke2fs` discards too: AOSP's `make_ext4fs` passes
  `wipe`, which sends BLKSECDISCARD, then BLKDISCARD.
- A discarded block reads back as whatever the eMMC chooses. So before the
  format the run writes 1 MiB of random bytes to the 256 blocks that end 256
  blocks short of userdata's end, and reads them after it, with the caches
  dropped. Each `dd` has to report 256 records, and each is `toybox dd`, the
  write with `conv=notrunc`, where TWRP has it. The Show's TWRP `dd` answers
  `Invalid argument` at any offset of 2 GiB or more, and its range lies past
  that, so on 2026-12-13 its plain `dd` stopped the wipe before the format,
  first at the write and then at the read. With `toybox dd`, `unlock
  --factory-reset` then passed the same day on a biscuit and a radar on rooted
  8888, the wipe taking 8 s and 4 s. `mke2fs` zeroes the filesystem's last
  blocks itself, so blocks at the very end would read zeros whether the
  discard took or not. Where the last block group is too small, `mke2fs`
  leaves it out and discards only up to the shorter end, so the range and the
  old blocks around it keep their bytes, and the warning is right there too.
  The run counts the blocks as `blockdev --getsz` over 8, not `--getsize64`
  over 4096: the Spot's shell is 32-bit, and its `userdata` byte count,
  5,742,313,984, wraps there, so the 1 MiB landed at block 352,844 of
  1,401,932 rather than at 1,401,420. In TWRP 3.7.0_9-0 on a radar and a
  biscuit and in 3.7.0_9-bboe2 on the same biscuit, 2026-12-12, `blockdev` is
  toybox's, and both counts gave the same block: 323,067, 325,115 and, on Fire
  OS 5's table, 268,672. Zeros mean the discard took. Anything else gets a
  warning that what userdata held may still be readable, naming TWRP's version
  and kernel and asking for `report`'s output, which names the eMMC, and the
  run goes on as before. A file the run leaves on `/data` before the format
  has to be gone after it, and `/sdcard` mounted, or the run stops before it
  installs. The eMMCs here all zero a discarded block, an FJ25AB and a P1J94M
  biscuit, an H4G2a donut and a P1J94M radar, read on 2026-12-08 and
  2026-11-10, so nothing overwrites userdata where the discard did not take.
  Each advertises secure erase and trim, `0x55` in EXT_CSD byte 231, and reads
  an erase as zeros, byte 181. Those bits say what the eMMC supports, not what
  a plain discard, which `mke2fs` sends, returns, so the run reads instead.
  Writing zeros over a biscuit's 1.27 GB of userdata, tried by hand with the
  check forced to fail, took 115 s.
- After the wipe in the same run, each file the run pushes to `/sdcard` is
  zeroed before the delete. A deleted file's blocks still hold its bytes, TWRP
  does not discard them, and a backup reads the whole partition. The wipe
  leaves userdata reading as zeros, so the zeros put it back as the wipe left
  it. Measured on a radar on 2026-11-10: a 4 MiB file in `/data/local/tmp` put
  220,753 copies of a marker on userdata, and after `unlock fireos6
  --factory-reset`, which then ran `twrp wipe data`, none were left; after
  Fire OS 6's first boot, 89% of userdata's 4 KiB blocks read as zeros. That
  run read only after the first boot, so it does not say whether the radar's
  TWRP discarded. Without a wipe the blocks held old bytes before the push,
  and zeroing them would only add a write.
- ext4 overwrites a file's own blocks in place, so `dd` from `/dev/zero` over
  the file's length reaches them. It writes through the shell's `1<>`, which
  opens the file without truncating it. amonet's TWRP builds toybox with
  `conv` turned off: `conv=notrunc` prints "dd: conv option disabled" and
  writes nothing. Measured on a biscuit on 2026-11-09: 123,362 copies of a
  marker in a 4 MiB file read back from userdata, and none after the zeroing
  and delete. The reads dropped the kernel's caches first; without that, a
  second read returned the first read's stale blocks.
- No TRIM runs outside the wipe: `fstrim` and `blkdiscard` are not in these
  TWRPs, and the wipe's check is what makes a discard safe to rely on.
- The XDA procedure flips the active slot with `bcbtool` between the two
  installs. The run does not: a TWRP install of an A/B OTA writes the
  inactive slot and makes it active, so the flip would make the second
  install write the same slot again. The run reads `bcbtool get_active`
  before and after each install, and stops unless it changed.
- A USB drop during `twrp install` ends `adb shell` with 255, but TWRP continues
  installing. On a radar, an install that lost adb 17 seconds in finished
  about 80 seconds later and changed the slot. So the run reads the slot only
  once adb answers and no `update_engine` runs, for up to 10 minutes. TWRP's
  `ps` is toybox, whose `CMD` column is the kernel's `comm`, cut to 15
  characters: `update_engine_sideload` prints as `update_engine_s`, so a
  count of the full name is always 0 and only the shorter name counts the
  install. Measured on a radar, 2026-10-17: each install lost adb, the first
  for about 3 minutes, and the run continued after each.
- The reboot into the rooted system is tried again only while `adb get-state`
  still says `recovery`. A dropped reply can arrive after the Echo has already
  acted on the reboot, and a second `adb reboot` then lands on a system that
  is starting. That interrupts the boot before it marks itself good, and each
  interrupted boot spends one of the boot control block's tries: after an
  `unlock fireos6` install a Dot's `misc` read 3 tries on slot b, so three of
  them would hand the Echo back to the other slot.
  `get-state` saying `device` means the reboot took, so the run continues. Two
  minutes of no answer at all is not a boot that is working, since the
  measured first boot is 24 seconds, so the run tries the reboot again.
- `boot-root.zip` patches both slots. It is an XDA attachment, and XDA sends
  a script a JavaScript challenge in place of the file. So before it touches
  the Echo, the run opens it in the user's browser and waits up to 2 minutes
  for it in `~/Downloads`, matched by size and sha256 `de49cc88...`. With no
  graphical browser, the run stops and says where to get the file.
- Once the cache holds the file, the run deletes its copies from
  `~/Downloads`. A new file with other bytes is deleted only when the browser
  recorded the attachment as its source.
- Safari unpacks a zip into `~/Downloads` and moves the zip to the Trash. So on
  macOS the run also looks in `~/.Trash`. When it opened the browser and took
  the file from there, it also deletes a new directory that holds exactly the
  zip's files.
- `boot-root.zip` goes the same way. On that radar it lost adb 2 seconds in
  and printed nothing, yet TWRP's log shows it patched both slots. So the run
  reads TWRP's log until the last `Installing zip file` is `boot-root.zip`'s
  and the `Updater process ended with RC=` line after it, and continues only on
  `RC=0`. The `adb reboot` after it also found no device and left the Echo in
  TWRP, so the reboot is tried 3 times, each after `adb wait-for-recovery`.
- `RC=0` alone does not show that the zip patched anything: it skips a slot
  with no `default.prop` and still ends with 0. The run also needs the zip's
  `slot _a: neutering ota updates` line, for the active slot, in TWRP's log.
- Without `--factory-reset` the run skips the wipes. It mounts the active
  slot's `system` read-only and reads `ro.build.version.name`. The target's
  build, or a newer one, gets `boot-root.zip` over what is there. The zip
  finds its targets in any build: the adbd site by a byte pattern, the
  SELinux policy through `magiskpolicy`. A build no older than the target's
  with no OTA in firebreak's list stops the run with nothing written. The
  fastbrick takes only the LKs the listed builds ship, so the kernel boots
  under the amonet LK it was built beside. An older build that is not listed
  is upgraded as below, because the target's OTA replaces its kernel. Three
  donuts on builds that were not listed then stopped there before this was
  so: 6.5.4.1 (2966), 6.5.5.8 (4521) and 6.5.7.3 (7577). Measured on the 2966
  donut, 2026-12-02: the next run gave it 8349 over its data in 6 steps,
  5 min 33 s, and the rooted 8349 still held the Wi-Fi network saved in
  its `wpa_supplicant.conf`. It had never been registered, so its `map.db`
  was empty before and after.
- An older build gets the target's OTA in both slots, over userdata, then
  `boot-root.zip`. Amazon's own update installs over userdata, and its server
  offered donut 8349 straight to 1895, 6176 and 8344, so a jump of many
  builds is the path it takes. A rooted Echo on an older build goes to TWRP
  for this; on the target's build it stays as it is. Measured 2026-11-12 on
  a radar and a biscuit, each restored to rooted 8149 with saved Wi-Fi, then
  given 8349 over it in 6 steps: 3 min 16 s and 4 min 16 s. On each, a
  marker file and `wpa_supplicant.conf`'s md5 survived, it was online after
  the boot, and `/sdcard` held no zip.
- The install writes the OTA's system image to both slots, so whatever was added
  to `/system` since the last install is gone, while `/data` keeps its side.
  overdub puts its init `.rc` and a CA certificate in `/system` and its program
  in `/data`. Measured 2026-12-06: on a biscuit upgraded from 8349 to 8888,
  overdub no longer started, and installing it again fixed it. On another,
  booted from a slot without overdub's `/system` files, Alexa's endpoint, kept
  in `/data`, still named overdub's relay on `127.0.0.1:8443`, and Alexa did not
  reach its cloud until overdub was installed on that slot.
- So a run asks before that install, as the move does, and `--force` answers
  for it. It asks once, before the reboot into TWRP when the Echo starts in
  rooted Fire OS, or in TWRP when it starts there. It does not ask when the
  same run found the Echo in its locked fastboot and unlocked it: only a stock
  bootloader answers there, so nothing can have been added to `/system`. Nor
  does it ask for a move this run asked about or carries out, because the
  bridge in `/system` is firebreak's own. Nothing before TWRP proves stock
  otherwise: adb reads `unauthorized` on a rooted Echo locked to another
  computer's key, and a rooted Fire OS reads as stock until Magisk's `su`
  answers. So in TWRP the run reads the installed slot's `system` too, as it
  reads the build. A slot that firebreak rooted holds `/adb_keys`, since
  1.2.0, or Amazon's update hosts in its `hosts`, since 1.1.0: in `etc/hosts`
  on Fire OS 5's `system`, and in `system/etc/hosts` on Fire OS 6's, which
  holds the root. Stock `system` holds neither, read on biscuit 8149's. A slot
  with neither was never rooted by those, so nothing can have been added to
  it, and the run does not ask. That is the stock donut's case: it is unlocked
  through its bootrom, never its locked fastboot, and with 8888 its target
  every stock donut would otherwise be asked about a `/system` nobody changed.
  A slot rooted by firebreak before 1.1.0 and not since reads as stock too.
  Read on hardware, 2026-12-07: a donut on stock 8349, unlocked through its
  bootrom, was not asked, and the same donut restored to rooted 8349 was.
- A slot with neither Fire OS 5 nor Fire OS 6 leaves nothing to keep, so the
  run installs the target's build as `--factory-reset` does. A slot with Fire
  OS 5 takes the move below, or stops. The OTA downloads in the background
  either way. A read without its `build-ok` marker stops the run: a USB drop
  must not lead to a wipe.
- Patching in place keeps userdata, and `boot-root.zip`'s own
  `init.fosflags.sh` keeps adb on where stock's turns it off once the Echo is
  registered. Measured 2026-10-18 on stock 8149 set up in the Alexa app: 78 s
  to rooted 8149, its saved Wi-Fi online 30 s after boot, still taking
  changes from the app. Its voice was not tested.
- Root adb listens on Wi-Fi port 5555. Amazon's ramdisk sets
  `service.adb.tcp.port 5555`, and `boot-root.zip` starts adbd with
  `ro.adb.secure=0`. Measured on a donut on 8349, 2026-11-09: any computer
  on its network got a root shell.
- So the run locks adb to this computer's key unless `--insecure-adb` asks
  otherwise. Each Fire OS 6 slot gets `ro.adb.secure=1` in `/default.prop`
  and the key as `/adb_keys`, in the TWRP pass that blocks updates, and must
  read back `adb-` before the reboot. On 7.1.2, `/` is the slot's `system`, adbd
  reads `/adb_keys`, and `init.aosp.rc` restorecons it. Outside `/data`, the
  key survives `--factory-reset`.
- The key is the public half of `~/.android/adbkey`, the private key the adb
  server signs with. adb 1.0.41 reads only `$HOME`, or the Windows profile,
  not `ANDROID_USER_HOME` or `ANDROID_SDK_HOME`. With no key yet, the run
  starts the adb server, which writes one.
- The run derives the public key from `adbkey` and does not take it from
  `adbkey.pub`. adb 28.0.3, which Touch Portal ships, writes `adbkey` and no
  `adbkey.pub`: measured on Windows 11, 2026-11-27, where adb 36.0.1 wrote both.
  And an `adbkey.pub` left beside another computer's `adbkey` names a key the
  server does not sign with, so a Dot locked to it would answer `unauthorized`.
  The derived key is adb's own format: on a test key in the PKCS#8 form adb
  writes, adb 28.0.3's as well, it matched `adb pubkey` byte for byte. A key in
  any other form stops the run before it writes. When the first line of
  `adbkey.pub` holds the derived key, that line goes into `/adb_keys` whole,
  with its `user@host` comment, so the Echo names the computer it is locked to.
  adbd reads a line up to its first space, so the comment does not change which
  key gets in. Any other `adbkey.pub` is ignored, and only the base64 goes in.
  From 1.2.0 to 1.5.x the run wrote `adbkey.pub` whole on every route, so the
  2026-11-11 readings on Fire OS 5 and on a donut were of a named line. Measured
  on two biscuits on 8888, 2026-12-06, each from TWRP on Linux: the run wrote
  the named line, `ro.adb.secure` read 1, and the computer's adb got a shell
  after the reboot.
- TWRP's adbd is not locked, so another computer gets in through the gesture
  and TWRP, and its install replaces the key.
- `--insecure-adb` leaves adb open, for a setup that guards port 5555 itself,
  such as a firewall that opens it only on request. Each slot gets
  `ro.adb.secure=0` and no `/adb_keys`, and must read back `adb-` the same
  way. Any computer on USB, or on the Echo's network, then gets a root shell,
  as on 2026-11-09. Measured on a radar and a biscuit on 8888, 2026-12-12,
  each from Linux, and on a donut on 8888 from macOS: after the run,
  `ro.adb.secure` read 0, `/adb_keys` was gone, and an adb server with a new
  key got a uid 0 shell over USB and over Wi-Fi on 5555 with no prompt.
  Before it, that key got `unauthorized` on 5555.
- A run that finds the Echo rooted, with `ro.adb.secure` not what it asks for,
  reboots into TWRP and runs the pass again, as it does for an older build.
  1 reads as locked and anything else as open. So `unlock` locks an Echo that
  `--insecure-adb` opened, or that was rooted before 1.2.0, and
  `unlock --insecure-adb` opens a locked one. On the same build the pass
  writes no Fire OS, so userdata stays. An older build is upgraded first, and
  the upgrade's pass sets adb too. A build firebreak does not know is left as
  it is, since TWRP refuses to patch it. The read of `ro.adb.secure` ends with
  `prop-read`, and a read without it stops the run, so a cut read cannot
  reinstall an Echo. The finish line reads it the same way, and leaves the
  adb note off when the marker is missing, since the run has already
  written. Measured on a radar and a biscuit on 8888, 2026-12-12, each from
  Linux, and on a donut on 8888 from macOS, both ways and each in 4 steps (5
  on the donut) and 58 s to 1 min 09 s:
  `unlock --insecure-adb` opened the locked Echo, and `unlock` then locked it
  again. After the second, the new key got
  `unauthorized` over USB and Wi-Fi, the computer's key got a shell, and
  `/adb_keys` held the computer's key. The cases that keep adb are not yet
  run on hardware.
- Measured on a donut, 2026-11-11, on 8349 and on 1895: `ro.adb.secure` 1,
  `/adb_keys` equal to the Mac's key and labeled `adb_keys_file`. The Mac
  got a root shell over USB and Wi-Fi; a second adb server with a new key
  got `offline`.
- Fire OS 6 has no Android framework: `/system` has no `framework` directory
  and no `app_process`, so `pm` cannot run and the updater cannot be hidden
  as on Fire OS 5. The update client is the native `otad` service. It reads
  `ro.build.version.number`, which `boot-root.zip` raises, and it starts
  `update_engine` with `ctl.start`. Nothing else starts `update_engine`, which
  init declares `disabled`. While an install applies, init clears
  `mmcblk0boot0`'s `force_ro`, so an update writes the preloader too. Read
  from the stock `/system` of biscuit 8149, radar 8349 and donut 8349.
- `boot-root.zip` sets the number to 2^52 plus the stock number's low 20
  bits. Asked on 2026-11-11, Amazon's update server offered nothing to that
  number from donut 1895, 6176, 8344 and 8349 or from biscuit and radar 8149.
  It offered 8349 to each of those stock numbers below 8349, so it compares
  the whole number. That check-in carries no fingerprint or incremental.
  1895's `DeviceSoftwareOTA` posts to another endpoint, which was not asked,
  and `otad`'s own compare on the Echo was not read. So
  after `boot-root.zip` the run mounts each slot's `system` in TWRP, adds
  `disabled` to the `otad` stanza, and points the 6 update hosts at
  `127.0.0.1` in `/system/etc/hosts`. The stanza is in `/init.mt8516.rc` on
  donut and `/init.mt8163_amazon.rc` on biscuit, so the run finds it with
  `grep`. A slot with `/default.prop` and `/system/etc/hosts` is Fire OS 6;
  Fire OS 5's `system` has neither. A slot whose `system` does
  not mount counts as Fire OS 6 that is not edited: every Echo's `system` is
  ext4, so a failed mount is a fault, not another OS. The run continues only
  when the active slot and every other Fire OS 6 slot read back the edits:
  after `--factory-reset` both slots hold Fire OS 6, and a fallback to an
  unedited one would start `otad`. A second run adds nothing. The stanza is
  in the root `/init.mt8163_amazon.rc` of biscuit 8149's and radar 8349's
  stock `/system` too. The edits have run on all three.
- Early builds have no `otad`. donut's 1895 updates through Fire OS 5's
  `DeviceSoftwareOTA` app, whose check-in is `softwareupdates.amazon.com`,
  and an `update_engine` that starts with `class late_start`. So the second
  layer there is `disabled` on the `update_engine` stanza, wherever a slot
  declares it, as 8349's stock already has it. The check reads the whole
  stanza, so 8349 is not edited. Measured on 1895, 2026-11-11: no
  `update_engine` ran after the reboot. Which build first has `otad` was not
  read.
- The 6 hosts, each looked for on 2026-11-06 in the stock `/system` of Fire
  OS 5.5.4.9 and donut's 8349, dex inside APKs included, and resolved in
  DNS. The last was added on 2026-11-08, from Amazon's check-in replies:
  - `softwareupdates.amazon.com` is the system OTA check-in: Fire OS 5's
    `DeviceSoftwareOTA` asks its `/software/inventory`, and it is the one
    update host in Fire OS 6's TLS configuration. Its own hosts entry blocks
    it: a hosts file maps the name asked for before any DNS lookup, so the
    CNAME below is never followed.
  - `updates.amazon.com` serves `/software/inventory/companion`, which Fire OS
    5's `SmartHomeOtaService` and `bluetoothdfu` ask for by that name, for
    the firmware of paired devices. Fire OS 6 does not name it. In DNS,
    `softwareupdates.amazon.com` is a CNAME of it, and both end at
    `origin-updates.amazon.com`.
  - `d1s31zyz7dcc2d.cloudfront.net` serves the OTAs firebreak downloads.
    `prod.ota-cloudfront.net`, which Fire TV moved its downloads to, serves
    the same files at the same paths: biscuit 4315 and 8344, donut 8349 and
    radar 8349 each answered 200 with the same length from both on
    2026-11-06. Neither Fire OS names either host. The device takes its
    download URL from the check-in's reply, so they block a download whose
    check-in got through.
  - `d1s31zyz7dcc2d.cloudfront.prod.ota-cloudfront.net` is the host in the
    URLs the check-in hands out today: all 159 full URLs in a record of
    check-in replies for 185 device types use it, among them biscuit's,
    radar's and donut's 8149 of 2026-09-29 and 8338 of 2026-10-14. On
    2026-11-08 it was a CNAME of `d2jmp5j6kma5v6.cloudfront.net`, as
    `prod.ota-cloudfront.net` is, and served radar's 8338 with 200. A hosts
    file matches whole names, and a random name under
    `prod.ota-cloudfront.net` does not resolve, so this one needs its own
    entry. It was added after the measurements below, which read 5 hosts.
  - `amzdigitaldownloads.edgesuite.net`, a CNAME of `a1910.d.akamai.net`, is
    where a Fire OS 5 biscuit fetched 272.5.6.4 over plain HTTP in a 2016
    capture published on Medium, as
    `/obfuscated-otav3-9/HASH/update-kindle-full_biscuit-272.5.6.4_user_N.bin`
    with the hash and number withheld. With firebreak's own hash and number
    for that file it answers 404 today, with or without the prefix, and its
    HTTPS certificate does not name it.
  - Until 2026-11-06 the list held `amzndigitaldownloads.edgesuite.net`,
    which is NXDOMAIN, and `amzdigital-a.akamaihd.com`, which resolves only
    through Akamai's wildcard, so neither blocked anything. The list was
    copied from Fire TV guides. They name `amzdigital-a.akamaihd.net`, a Fire
    TV download host since 2016. It is not listed: no Echo source names it,
    and it answers 404 for the OTA above.
- Measured on a donut on 8349, 2026-11-06: before the edits, `otad` ran from
  boot and `update_engine` had not started in 21 hours offline. After them,
  `init.svc.otad` stayed empty through a reboot, `ace_otad` still ran,
  `update_engine` did not start, and `softwareupdates.amazon.com` resolved to
  `127.0.0.1`. `sed -i` in TWRP kept the rc file's owner, mode and SELinux
  label. A run that starts on a rooted Fire OS 6 Echo ends at once and does
  not add the edits.
- Measured on the same donut online, 2026-11-06, with its registered
  userdata restored: "Alexa, check for software updates" sent the
  `SoftwareUpdate` `CheckSoftwareUpdate` directive. `PuffinApp` could not
  connect to `com.doppler.OTAUpdate`, the AIPC service that only `otad`
  names, and nothing followed. Alexa said "one moment while I check" and
  then nothing. The voice check asks `otad`, so it never reached the hosts
  file.
- Measured on a biscuit on Windows, 2026-11-07: `stock` wrote 8149, then
  `unlock fireos6` rooted it in 5 steps and 1m 23s, and the run's own
  check passed. Booted on slot a, both slots' `/init.mt8163_amazon.rc` had
  `disabled` under `service otad`, and both hosts files held the 5 hosts.
  The rc file kept `root:shell`, mode 0750 and `u:object_r:rootfs:s0`.
  After a reboot `init.svc.otad` and `init.svc.update_engine` stayed empty,
  `ace_otad` ran, and the update hosts resolved to `127.0.0.1`.
- Measured on a radar on Linux, 2026-11-07, the same way: `stock` wrote
  8149, then `unlock fireos6` went from stock fastboot to rooted 8149 in 5
  steps and 1m 33s. Both slots read back both edits, the rc file kept its
  owner, mode and label, and after a reboot `otad` and `update_engine`
  stayed down.
- Measured on a donut on macOS, 2026-11-07: `stock` wrote 8349 and locked
  it, then `unlock fireos6` went from its bootrom to rooted 8349 in 12
  steps and 3m 04s, with the power cycle after `boot-root.zip`. Booted on
  slot b, both slots' `/init.mt8516.rc` had `disabled` under
  `service otad`, both hosts files held the 5 hosts, and the rc file kept
  `root:shell`, mode 0750 and `u:object_r:rootfs:s0`. After a reboot
  `otad` and `update_engine` stayed down and the update hosts resolved to
  `127.0.0.1`.
- Fire OS 6 without root for a minute after the install means
  `boot-root.zip` did not take, and the run stops. A single such read during
  the first boot does not stop it.
- No target shorts anything. `firebreak short` parks the Echo in
  its bootrom, and the target run after that writes the chain its resume
  writes and continues from that TWRP like any other.

### Install: Fire OS 5 to Fire OS 6, keeping the setup

Read on 2026-11-15 from the OTAs, from the stock `/system` of biscuits
5.5.5.4, 4315 and 8349, and measured the same day on one rooted 5.5.5.4 Dot,
restored from its backup between runs. A whole run took 6 min 35 s, and 4315
moved the setup in 37 s.

- Amazon moves a Dot through one bridge. Its update server offers every Fire
  OS 5 build 5.5.5.4, and 5.5.5.4 the build named `migrate-pill
  (NS6555/4315)`, on biscuit and on radar. 4310 and 4313 are named that way
  too, but the server offers only 4315. Its updater-script asserts
  `ro.product.device` is `biscuit`, Fire OS 5's value, writes the other
  slot's system, boot, LK and TEE and boot0, and does not touch userdata.
- 5.5.5.4 prepares the setup. On every boot, `init.csm.project.rc` starts
  `csm2puffin.sh`, which copies MAP's `map_data_storage_v2.db`, the Wi-Fi
  configuration, the settings, the alarms and the smart home databases into
  `/data/csm2puffin/original`. Then `csm2puffin` converts them into
  `/data/csm2puffin/migrated`, `map.db` among them, and writes one
  `status-reports/*Success` file per part. It also leaves
  `original/rollback_required.txt`. On the rooted Dot, all 12 reports read
  1 and `com.amazon.csm2puffin.INIT` read `MIGRATION_CSM_FINISH`.
- 4315 finishes it. On its first boot, `csm2puffin.sh` sees
  `rollback_required.txt`, runs `csm2puffin` and waits up to 50 seconds for
  `migration_success.txt`. Then it copies `map.db` to
  `/data/ace/kvstorage/map.db`, the registration, deletes `original` and
  `migrated`, and sets `MIGRATION_PUFFIN_FINISH`. On failure it sets
  `MIGRATION_PUFFIN_FAIL`, and its rollback service switches to the other
  slot.
- So without `--factory-reset`, a slot that holds Fire OS 5.5.5.4 takes that
  path. firebreak writes 4315's boot and then its system to both slots,
  installs `boot-root.zip` over them and blocks updates there, starts it, and
  waits up to 10 minutes for `MIGRATION_PUFFIN_FINISH` and a non-empty
  `map.db`. Then it restarts into TWRP and installs the target over userdata
  as for an older Fire OS 6.
- Both slots get 4315, because `boot-root.zip` patches both, and it stops
  with `boot cmdline has no veritykeyid` on a boot image without that
  argument. Fire OS 5's boot has none. Measured on 2026-11-27 on a Dot that
  had only ever run Fire OS 5: slot b still held Fire OS 5's boot, and the zip
  stopped there. After slot a was copied to slot b, the
  zip passed and the run finished. A slot that holds 4315 with the setup
  still to move gets 4315 in its other slot too before the zip, since an
  earlier run may have written the active slot alone. Both were run on that
  Dot from its Fire OS 5 backup the same day: from a run that had stopped at
  the zip, the rerun wrote slot b and finished in 8 min 24 s. A fresh run
  wrote both slots in 3 min and finished in 12 min 51 s. The other slot's Fire
  OS 5 is no loss:
  Fire OS 5 does not start on amonet v2.0.1's chain, which the run has
  already written.
- 4315's LK, TEE and preloader are not written. They would replace amonet's
  chain, and 4315 runs rooted under amonet's LK: the 2026-11-06 restores
  rooted 4310 to 4315 in place.
- `boot-root.zip` goes on before 4315 first starts, for three reasons. Its
  `init.fosflags.sh` keeps adb on, where stock turns it off once the Echo is
  registered, and the migration registers it. Its root adb lets the run read
  the migration's progress. And the update block stops `otad` taking 4315
  to 8349 by itself mid-move. 4315's `otad` is in `/init.mt8163_amazon.rc`,
  where that block looks, and its `update_engine` is `disabled` already.
- With `otad` off, 4315 does not reach Alexa's cloud. Its `PuffinApp` waits
  for setup to complete, and setup asks `otad` for updates every 20 s.
  When `otad` was started by hand, 4315 connected and answered a request.
  Its `RollbackHandler` then set `persist.puffin.verify_migration` to
  `true`, and nothing was downloaded: `update_engine` is `disabled` and the
  update hosts point at `127.0.0.1`.
- 8349 needs that setup finished. Measured on 2026-11-16, twice from the
  Fire OS 5 backup: when 4315 had not connected, 8349's first boot had no
  wake word or earcon assets. Its setup went from `INITIALIZING` to
  `DOWNLOADING_ASSETS`, downloaded them in 4 s, and then asked `otad` for
  updates every 20 s. 8349's `otad` is off too, so setup never finished, the
  cloud stayed `ACL_DISABLED` and the ring spun yellow. A reboot fixed it,
  because the assets were then on disk: setup went straight to
  `SETUP_COMPLETE` and the cloud connected 8 s later. A 4315 that had
  connected first gave an 8349 that connected on its first boot.
- So after the move, firebreak starts `otad` on 4315 and waits up to 5
  minutes for `persist.puffin.verify_migration` to read `true`, then stops
  `otad`. 4315 needs Wi-Fi and Alexa's cloud for that, so a Dot with neither
  stops there, before the target build is written. In TWRP the flag is
  `/data/property/persist.puffin.verify_migration`, and a slot that already
  holds 4315 without it gets the same step. Its `rollback_required.txt` is
  gone, so the run starts 4315 for that and does not wait for a move.
  Measured on the Dot from the Fire OS 5 backup, 2026-11-16: the step took
  73 s and nothing was downloaded. 8349's first boot still passed through
  `DOWNLOADING_ASSETS`, but found the assets on disk in 70 ms, and the cloud
  connected 2 s later. The whole run took 7 min 06 s.
- The move leaves `map.db` without `signature_algorithm`, and 8349 does not
  reach Alexa's cloud without it. Its ring spins yellow. MAP writes that key
  only when it stores a private key: on a registration, or on a reply to
  `getDeviceCredentials`, which `tokend` asks for only when `map.db` has no
  device name, and the move keeps the name. Amazon can also send a
  credential transfer through the Dot's TODO queue, but 4315's queue held
  nothing. MAP reads the key from 7577 on; 4315 to 6813 send
  `SHA256WithRSA:1.0` as a constant. Amazon's server sends 4315 straight to
  8349.
- So in TWRP after the move, firebreak adds the key. It pulls `map.db`,
  adds `SHA256WithRSA:1.0` or `SHA256WithECDSA:1.0` as the device key's type
  says, the value 8349's `SHA256With%s:1.0` gives it, and writes it back
  in place, so the owner and SELinux label stay. Neither Fire OS 6 nor TWRP
  has `sqlite3`, so the edit runs on the computer. A slot that already holds
  4315 gets the same step. On the Dot, 8349 connected 20 s after it started.
- A `map.db-wal` or `map.db-journal` that is not empty beside it is pulled
  too, each checked by md5. SQLite on the computer then does what the Echo
  would on its next open: it applies the WAL's committed pages, and it rolls
  a hot journal's unfinished change back. After the write the run deletes
  them and `map.db-shm`, which SQLite rebuilds, on the Echo, where 8349 would
  otherwise replay a stale one over the edit. A run
  reaches TWRP with no checkpoint, so stopping on them could repeat on every
  run. None was there after 4315 restarted on the Dot.
- The check that the setup is ready runs while the Dot still runs rooted
  Fire OS 5, before the reboot into TWRP. The chain written after that
  reboot is amonet v2.0.1's, and Fire OS 5 does not start on it, so a check
  that failed in TWRP would leave the Dot only an erase. It runs again in
  TWRP, for an Echo that reached TWRP another way.
- That check first waits up to 5 minutes for this boot's copy to end. Read
  from 5.5.5.4's `csm2puffin.sh` on 2026-11-16: the script starts only on
  `amazon.headless.BOOT_COMPLETED`, empties `status-reports`, starts the
  `csm2puffin` service and sets `MIGRATION_CSM_FINISH` at once, before that
  service has written anything. The reports from the boot before stay until
  the script starts, and one minute after a boot only 6 of 12 were back. A
  reboot then would leave `migrated` half written under old reports. So
  the run waits for `com.amazon.csm2puffin.INIT` to read
  `MIGRATION_CSM_FINISH` and `init.svc.csm2puffin` to read `stopped`.
- So a run that finds the Dot already in its Fire OS 5 chain's TWRP, as
  `backup` and `twrp` leave it, writes nothing there unless it passed the
  check from Fire OS 5 itself or has `--factory-reset`. It stops and says to
  run `reboot` first.
- The check also hides `com.amazon.device.software.ota` and deletes
  `/cache/recovery/command` and `/data/ota_package/*.bin`. A queued update
  is 4315 itself, and TWRP could install it on its way in, LK, TEE and
  preloader included. Both come after the question below, so an answer of no
  leaves Fire OS 5 as it was.
- Fire OS 5 other than 5.5.5.4 stops the run before its system and data are
  written. Amazon's
  route from it goes through 5.5.5.4 first, which firebreak does not do yet.
  A 5.5.5.4 whose reports are missing, or not all 1, stops the run too.
- radar stops the run on any Fire OS 5, before its system and data are
  written. A run that reached TWRP through the bootrom has written the unlock
  chain by then, so the next run needs `--factory-reset`. Amazon offers
  radar its own 4315, but the route was measured only on biscuit. radar
  runs amonet-radar's chain, and its 4315 and 5.5.5.4 were not read.
- For these two stops, a run on a terminal asks first whether to erase the
  Echo. A `yes` continues as `--factory-reset` from that point, so the
  unlock chain is not written twice. Two users on Discord, who got only the
  error, asked which command to run. `--force` does not answer the question,
  because the erase loses the setup. Without a terminal, or on any other
  answer, the run stops and prints the whole command with `--factory-reset`.
- Each move is asked for first, as a question to answer yes, or `--force`. It
  takes two more boots and the 4315 write, where `--factory-reset` takes
  neither.
- A run stopped after the 4315 write finds 4315 in the slot. While
  `rollback_required.txt` is still there, it starts 4315 again for the move
  before the upgrade. Boot goes first because the run reads a slot's build
  from its system: a run stopped between the two writes finds Fire OS 5 and
  writes both again, where the other order would start 4315's system on
  Fire OS 5's kernel.
- Both waits on 4315 stop at once when the Echo comes back in TWRP after it
  has left it. Measured on a Dot on 2026-11-16, powered from a laptop's USB
  port while the laptop ran on battery: Fire OS 6 stopped reading its eMMC
  16 to 33 s into a boot, as Wi-Fi and audio started, with `mmc0` timeouts,
  a 3.3 V regulator error and `I/O error` on every `execve`. init restarted
  into recovery once `servicemanager` had died 4 times, and the 10-minute
  wait ran out with the Dot sitting in TWRP. TWRP read the same eMMC clean.
  With the laptop on its charger the Dot booted again, and a run started
  from that TWRP went on and passed. The TWRP the run restarted
  from can still answer for a moment, so recovery counts only when
  `/proc/uptime` is shorter than the time since the run began rooting 4315
  in that TWRP: a recovery that started after it. Counting it only after
  `adb get-state` had read `device` missed the crash itself. Measured on
  the same Dot later that day: 4315 fell into recovery at 30 s, adb never
  saw it booted, and the wait ran its full 10 minutes. The time is taken
  before the read, so a slow reply cannot make the old TWRP look new. An
  uptime that does not read as a number does not count.
- Only a slot whose data shows the move takes these steps:
  `rollback_required.txt` or `migration_success.txt` under `/data/csm2puffin`.
  A 4315 that never ran Amazon's move, from `stock 4315` or on radar, is
  upgraded like any older Fire OS 6. TWRP mounts `/data` for the read, and a
  `/data` that does not mount stops the run.

## Back to stock: the stock target

`firebreak stock <build>` returns an unlocked Echo to stock Fire
OS 6 or Fire OS 5, to test a root from a clean start. `stock` is a target
like the others, so every state has a route to it: a rooted Echo goes to
recovery, amonet v1.1.0's fastboot gets amonet v1.1.0's TWRP, Fire OS 5's
locked fastboot gets the fastbrick, and in any TWRP the restore runs.

- Only `stock` takes a `BUILD`, and without one it installs the default,
  8888. The run downloads the build before it touches the Echo, except a
  donut found in its bootrom or kamakiri's fastboot, which gets TWRP first.
- `stock` takes every OTA ftvdb lists for the device, so an Echo can go back to
  whatever it ran before. A build is **verified** on a device once it has been
  restored to and an `unlock` has run from it on that device, in a run these
  docs or the changelog record. `stock` asks before it restores a
  build that is not, because its LK, its fastbrick or its images have not run
  on hardware, and `--force` answers for it. Verified: every biscuit, radar
  and donut build. 42 of biscuit's were verified on 2026-11-06 and its 8888 on
  2026-11-26, 14 of radar's on
  2026-11-07 and its 8888 on 2026-12-02, and 25 of donut's on 2026-11-07 and
  11-08, and its 8888, 2582 and 2966 on 2026-12-02, each in one run of
  `stock BUILD` then `unlock`, which
  [measurements.md](measurements.md#whole-run-timings) records. For a Fire OS
  5 build that unlock installed 8149, then the default, so the run shows the
  restore and the unlock from its LK, not that its own Fire OS 5 starts.
  radar's 6436 had been unlocked from with amonet-radar v1.0.0 only, and the
  radar run verified it on v1.0.1. `firebreak builds` lists every build
  `stock` takes, newest first, with the Fire OS version named in its OTA's
  `NS` code, and marks any not verified. `stock --help` names only each
  device's default, because the verified list grew to every build, and it
  buried the options.
- `--no-wait` was the flag that started the writes without the 10-second
  countdown. `--force` does that now, and `--no-wait` is a hidden alias for it
  until 2.0, with a warning.
- Each device has its own builds. biscuit's and radar's OTAs share build
  numbers but not firmware, so the run picks the build only after it knows
  the device. radar has 22, and 8888, Fire OS 6575.1, is what both of its
  targets install when no build is named.
- Before it writes anything, the restore checks that the OTA's
  `ro.product.device`, without `_puffin`, names the device. A wrong entry in
  the build table would otherwise write one device's bootloaders on another.

- A restore ends with `adb reboot bootloader`, so the next run needs no button
  held. `--end-in-fireos` starts the Fire OS instead. Only `stock` takes it.
- A device that names a `fastboot_command` ends in the firmware whichever way
  it was asked, because that command is its unlock's bootloader and a restore
  has just written Amazon's over it. donut is the one: `bootonce-bootloader`
  is in `kaeru-donut.bin` and in no stock LK, which holds `boot-recovery`
  alone, and its Android writes no bootloader control block either. So a
  restored donut reaches fastboot only by the button hold its `fastboot_mode`
  describes.
- 5.5.0.3 cannot reach fastboot that way: its restore ends in the bootrom over
  a serial port, so no kernel is left to carry a reboot reason. The preloader's
  own USB handshake takes `FASTBOOT` and answers `TOOBTSAF`, but a stock LK
  boots the Fire OS anyway, and the only boot-mode inputs a stock LK overrides
  on, `misc`'s command field and IDME's `bootmode`, each select recovery alone.
  So the restore instead holds the Dot in the bootrom: the payload writes the
  preloader and stops without its reboot, and the next run probes the port,
  joins that payload where it waits and writes a chain through it: amonet
  v2.0.1's, unless that run is `unlock fireos5`.
  A power cycle starts stock 5.5.0.3
  instead, since boot0 now holds its preloader. `--end-in-fireos` sends the
  reboot and starts Fire OS 5.
- A held payload is joined, never rebooted. Sending the payload's reboot
  command to get a fresh bootrom works only where boot0 holds no preloader. A
  held Dot has one, so that reboot starts Fire OS 5 and loses the hold:
  measured on a Dot, 2026-10-26, where the restore's own run rebooted the
  payload it had just parked. So a run opens each MediaTek bootrom port,
  probes it with a frame's first byte, and joins the one that answers nothing.
  A Dot that was powered off lists no port at all, and the wait for one to
  appear belongs to the step that handshakes, which probes each port it opens
  before it does: a hold whose port shows up late is joined there rather than
  handshaked. `short` skips none of this: a hold means the bootrom is
  already there, so asking for the test point and then handshaking at a live
  payload only ended in advice to unplug, which starts the firmware and loses
  the hold.
- Fire OS 5.5.3.1 to 5.5.5.4 carry Fire OS 6's anti-rollback versions, so
  they restore as Fire OS 6 does.
- 5.5.0.3's PL is 3, below RPMB's 5, so its preloader would stop at
  `version mismatch!`. Its restore leaves boot0 clear and reboots into the
  bootrom. There amonet v2.0.0's payload zeroes RPMB, writes the preloader and
  reboots. A PL 5 preloader that started in between would raise RPMB to 5
  again.
- Stock Fire OS 5 shows nothing on USB once it starts, so a Fire OS 5 restore
  ends after the reboot.
- donut's 1895, 2582 and 2966 start with adb off: their ramdisks set
  `persist.sys.usb.config=none`, where every build from 4655 sets `adb`.
  On 2026-11-07 a restored 1895 came up on USB as `0e8d:2008`, with MTP and HID
  interfaces and no adb, and the restore waited 15 minutes for an adb that
  never came. So a build in `adb_off_builds` ends after the reboot too.
- Stock Fire OS 6 turns adb off during its first boot. On a donut,
  2026-11-08, stock 8344 came up as `unauthorized` on its first boot, and
  after one power cycle showed nothing on USB. TWRP then read `none` in
  `/data/property/persist.sys.usb.config`, which overrides the ramdisk's
  `adb` on every later boot. The ramdisk's `init.fosflags.sh` writes it:
  unless IDME's `fos_flags` turn adb on, it strips `adb` from that property
  whenever `/system/etc/adb_cd.sh` answers `closed`, which that script does
  for any build whose `ro.build.tags` holds `release-keys`, so for every
  retail build. Read on a donut's 8349 and in 2582's and 8888's ramdisks,
  2026-12-02. The same script suspends adb's key check where `fos_flags` or
  a `/data/system/FACTORYMODE` file say to, so the ramdisk's `adb` serves a
  factory's first boot after a flash. So an Echo
  power-cycled during its first boot never shows the restore it finished,
  as 8142 did on 2026-11-08. A restore that sees nothing on USB for 5
  minutes after the reboot into Fire OS ends there: its writes all verified
  before it. A restore left in fastboot still fails, because fastboot shows
  on USB and a silent one means fastboot never came up.
  The unlock is unaffected. Stock sets `ro.adb.secure=1`, so firebreak
  cannot use stock's adb anyway, and every unlock from stock starts with
  the button hold.
- Measured on a Dot, 2026-10-13: each Fire OS 5 build restored in about
  2.5 min, then read locked with its own `lk_build_desc`, and unlocked again.
- Measured on a Dot, 2026-10-14: 5.5.0.3 restored from amonet v2.0.0 in
  3 min 50 s. The bootrom came up 5 s after the reboot, and its RPMB began
  `AMZN`. The Dot read locked with 5.5.0.3's `lk_build_desc`. Its LK does not
  report `antirback_pl_version`. The fastbrick then unlocked it, and the
  default target rooted it in 8 min 4 s.
- The restore ends at stock-booted: the run waits for stock to start, which
  shows as `adb` answering `unauthorized` about 1.5 minutes after the reboot.
  An Echo already stock-booted, or in stock fastboot, has nothing to restore.
  An amonet v2.0.0-unlocked Dot booted into Fire OS 6 without root reads the same.
  So the message says "appears", then names the + gesture, which starts v2.0.0's
  TWRP, for a Dot unlocked with amonet v2.0.0. The condition comes first, so the
  owner of a plain stock Echo can skip it.
- The restore clears boot0 first and writes it back last, and notes boot0 as
  erased in between, as the downgrade does. So a restore stopped in between,
  then rebooted, is resumed through the bootrom step and amonet v2.0.1's TWRP,
  and restored again. The resume reads the bootrom it finds, not a record of
  the run that left it.
- So a stop with boot0 erased tells the user what to do if the next run fails
  the same way: unplug the Echo, run firebreak again, then plug it into another
  port. Moving the Echo cuts its power, and in this window that is a resume,
  not a brick. It asks for a run in place first, because a resume from a power
  cut at every step is not measured. Measured on Windows 11, 2026-11-05: two
  Dots on one USB 2 port dropped off USB during TWRP writes, one of them three
  runs in a row. Moved to a USB 3 port on the same PC, one of them, still with
  boot0 erased, came up in its bootrom and restored stock 8149 in 29 steps,
  then unlocked to rooted 8149. USB 2 promises 500 mA and USB 3 900 mA, which
  fits, but the draw was not measured.
- A resume clears the TWRP states from the run's acted-on set, so a run
  that started in TWRP acts on TWRP again after the bootrom step.
- A bootrom that answers is reason enough on its own: a run resumes through it
  either way, and seeing it says nothing about what boot0 holds. Every other
  state does, since reaching it proves boot0 starts something, and that is
  where a run forgets its own erase.
- Both ways of carrying out a plan group the actions that share a label into
  one step, so a plan reads the same whether a recovery or the bootrom runs it.
  Two writes with one label are one step on purpose: a boot slot takes a header
  and a payload at different offsets, a table takes its primary and its backup,
  and the bootloader goes to both of its slots.
- A resume shows `?` for its first step and the whole total from its second.
  How many steps the chain takes is not known until the plan resolves, and
  that needs the Echo's partition table, which needs the payload the first step
  is joining or starting. So the run tells the bootrom step what follows it,
  and the step sets the total once it has counted the plan: the bars already
  opened, the plan's own, the wait for amonet's fastboot, the stage that
  starts TWRP, and the rest of the route. The erase route adjusts the total
  it was given, because a stage cannot say what follows it.
- Measured on a Dot, 2026-10-04: a restore stopped during the system write,
  then `adb reboot` from TWRP, then a rerun about 20 s later. The bootrom's one
  window was open when the rerun's bootrom step started, and amonet then
  skipped ports already present. The window closed, and nothing showed on USB
  for 9.5 minutes, until the cable was unplugged and plugged back in. The
  bootrom step then found it, and the run continued through amonet v1.1.0's TWRP
  and the whole restore to stock 8146: `[1/19]` to `[19/19]`, 13 min 50 s with
  the wait. The resume now takes a bootrom port already present, and asks for
  the replug only if nothing happens within a minute.
- A restore stopped without a reboot leaves TWRP running, so a rerun restores
  from there.
- The wait for stock to start has the 10-minute limit of any other state.
- A booted Fire OS 5 Dot without root gets `adb reboot recovery`. For the
  other targets that state is a boot still in progress, and the run waits.
- v2.0.0's TWRP mounts by name, under `/dev/block/platform/.../by-name/`, so an
  unmount pattern anchored on `/dev/block/mmcblk0` matched nothing there and
  the writes went to mounted filesystems. What is left mounted is named
  back, because a refused `umount` is otherwise silent and the Echo has no
  screen to look at.
- That TWRP carries two `dd` implementations which do not take the same
  operands: the one on the path answers `conv option disabled`. So the script
  uses `toybox dd` where it exists. TWRP 3.7.0_9-bboe1's `toybox dd`
  truncates at its `seek` offset, and the block device answers `ftruncate:
  Invalid argument`. So the one write with `seek` passes `conv=notrunc` to
  `toybox dd`.
- Measured on a Dot: from amonet-fireos5-bboe-booted in 3 min 11 s, `[1/17]`
  to `[17/17]`, ending when stock started, and 4315 in 4 min 9 s, which rooted
  back in 9 min 8 s. Run again on the stock Dot, it reported nothing to restore
  and downloaded nothing.
- `sgdisk`, `mke2fs`, `blockdev` and `md5sum` are looked for before the
  countdown, because `sgdisk` and `mke2fs` are not reached until after 1.6 GB
  has gone in.
- cache and userdata are formatted with `mke2fs`, which discards each
  partition first. A discarded block reads back as whatever the eMMC chooses,
  so the format gets the check the wipe in
  [Install: Fire OS 6 with boot-root.zip](#install-fire-os-6-with-boot-rootzip)
  has: 1 MiB of random bytes goes to the 256 blocks that end 256 blocks short
  of userdata's end before the format, and is read back after it. Anything
  but zeros gets the same warning, and the run goes on. The write and the
  read each run in a subshell, so only `mke2fs` can stop this step. By then
  boot0 is clear and the table is written, and a check that stopped the run
  there would leave the Echo half restored. A `dd` that fails in either
  subshell, as the Show's plain `dd` does at 2 GiB and past, gets a warning
  that the check did not run, and the run goes on. Before this, the
  format ran with no check, so a stock restore did not show whether the
  discard took.
- 4315 ships a block OTA in place of a `payload.bin`: `system.new.dat`
  with a transfer list, and boot, LK, TZ and the preloader as files in the
  zip. `system.img` is built from the list, which must be version 3 or 4
  and use only `erase`, `zero` and `new`, since the rest patch blocks this
  does not have. Its ranges must cover the image from 0, and no block may
  be written twice: Fire OS 5's own list erases the whole image and then
  writes over it, where 4315's erases only what it does not write. Only
  the `new` ranges are written, because the file is truncated to size
  first, and `system.new.dat` must end where the last of them does. A block OTA
  carries no hash per image, so they rest on the OTA's pinned SHA-256.
- The built `system.img` stays in the build's own directory for the next
  run, which saves the 20 to 30 seconds it takes to build. It is built as
  `system.img.part` and then renamed, and its SHA-256 goes in
  `system.img.sha256`. A run reuses the image only when that hash matches,
  because an older run wrote the image in place, so a stopped run left one
  of full size with blocks missing.
- LK, TZ and boot are padded to a multiple of 4096 bytes. A write is
  checked over whole sectors, `n // 512` of them, and 4315's LK is 241,448
  bytes, so the check left the tail out and failed on a write that had
  gone in. A payload build's images are already whole blocks.
- Each OTA comes from Amazon's CDN, at the URL ftvdb lists for it, and is
  pinned by the SHA-256 of a copy that matched ftvdb's md5. The run does not
  ask ftvdb.
- Each `payload.bin` operation is read where it lies, so peak memory is one
  image plus one operation: about 1 GB, for the 768 MB system image.
- The manifest's own lengths are not trusted. A number cut short, a field cut
  short that returns fewer bytes than it declares, and a field of the wrong
  wire type each stop the run with the reason, rather than ending in a
  traceback or writing a short image.
- A passed check prints `ok` rather than the tick where the console cannot
  encode it, such as a legacy Windows code page, which would otherwise raise
  `UnicodeEncodeError`.

### The partition table

- amonet v1.1.0 renames the stock `boot_a` and `boot_b` to `boot_a_x` and
  `boot_b_x`, and adds its own `boot_a` and `boot_b` as partitions 17 and 18,
  cut from the end of userdata. The stock table is rebuilt from the Dot's own
  rather than from constants, so every offset and size is that Dot's.
- The backup table goes in before the primary: a run cut during the primary's
  write leaves it mixed, and the backup is what the next run reads instead.
- A table with no `_x` name is already stock and is kept: that is what makes a
  stopped run safe to repeat, and why v2.0.0's table needs no surgery.
- The kernel must reread the table before cache and userdata are formatted.
  Against the old one, `mke2fs` would size userdata to amonet's cut.
- The first run on an Echo saves that Echo's own table as
  `current-gpt-<serial>.bin` at the top of the cache, and later runs keep it
  rather than saving the stock table over it. It sits outside the run's
  `stock-<serial>` folder so that it outlives the run. Earlier releases saved it
  in each build's `stock-<device>-<build>` or `stock-<build>` folder. When the
  top of the cache holds none for the Echo, the oldest of those is copied there
  instead of the table the Echo holds now, which an unlock since then may have
  changed.

### The writes

- boot0's header is cleared first. With no valid preloader the bootrom waits
  for a USB host instead of running anything, so a failure anywhere after it
  leaves an Echo that amonet's bootrom step can reach without opening the case.
  Forced on hardware: the bootrom appeared 4 seconds after the reboot and
  waited about 39 seconds, and amonet v2.0.0's bootrom step rewrote the whole
  chain in 22. The order of the bootchain writes is not what makes this
  survivable -- with the header gone, no slot is reachable anyway -- the
  bootrom is.
- `misc` gets zeros and, at 0x360, the boot control block amonet v1.1.0's
  bootrom step writes: `00 41 42 42 01 8f 00`. Slot a is then `prio 15 tries 0
  success 1`, and slot b is unused. Each slot byte packs `priority:4`,
  `tries:3` and `success:1`, low bits first.
- A device whose unlock never writes `misc` is written none of this, and says
  so with `unlock_keeps_misc`. donut is the one: its `misc` read back
  byte-identical to a stock backup after the whole unlock, so there is nothing
  to put back, and the block above is biscuit's rather than a universal one.
  At `0x360` a donut keeps slot state such as `00 41 42 42 01 00 8F 00`, not a
  command, so writing biscuit's seven bytes there would change a slot
  rather than restore one.
- A zeroed `misc` is not safe. Stock's first boot starts slot a with a few
  tries and `success 0`, and each boot cut short spends one. On a Dot, a
  gesture during the first boot and the power-ons after it left slot a at
  `tries 0 success 0`. The preloader then reset about every 30 s with the ring
  dark, never starting LK, so neither the gesture nor `FACTFACT` reached
  fastboot. It did not fall back to slot b, whose tries stayed at 3. It took
  the eMMC short to get back. A slot marked good spends no tries.
- `tee1` and `tee2` are not slot-tied: every slot-tied partition takes a letter
  from `ro.boot.slot_suffix` and TEE takes digits, and amonet's bootrom step
  writes its LK to both slots unconditionally, but its TEE payload only to
  `tee1`. So they go backup first and
  primary last, rather than by slot.
- boot is padded with zeros to the size of `boot_a`, which both slots share, so
  no byte of amonet's boot image survives and the read-back covers the whole
  partition.
- The preloader is padded the same way, to boot0's size, which depends on the
  eMMC chip. [devices.md](devices.md#emmc-chips) has the sizes.
- TWRP answers `ro.product.device` only because amonet's TWRP sets it in its
  `default.prop`; a recovery ramdisk has no reason to carry it otherwise.
- A push and its read-back address different block devices, whose page caches
  are not coherent, so the cache drop between them is what makes the comparison
  mean anything.
- `adb push` to a node that does not exist does not fail: adbd creates a
  regular file in TWRP's RAM-backed `/dev` and reports success. A partition's
  read-back still catches that, because it reads the raw disk at the computed
  offset rather than the node -- but only after 768 MB has gone into a tmpfs on
  a 512 MB device. So the start sector is checked first, which also catches a
  number that means a different partition in the table the kernel still holds.
- That check reads sysfs's `start` and ends with a marker of its own. On
  Windows 11, 2026-11-05, an Echo that dropped off USB mid-restore turned the
  unmarked read into adb's own error, and the run blamed the partition table:
  `/dev/block/mmcblk0p13 starts at adb.ex: device 'SERIAL' not found,
  not 294912`. So an answer without the marker, or without a number before it,
  waits for the Echo to reconnect and is read again, up to 3 times, as the
  table and block-device reads are. Only a whole answer that differs is a
  wrong table.
- A push to a partition's node also gets 3 tries, with a wait for the Echo to
  reconnect between them. On a donut, 2026-11-07, `stock 6009` pushed the
  whole 1 GiB `system` image to `system_b` and then lost adb's reply:
  `failed to read copy response: EOF`. The run stopped, and a rerun wrote the
  same image cleanly. A push that fails part way leaves a partial image, which
  the next try overwrites from its start, and the md5 read-back after the
  last push decides.
- The rest of the write retries the same way, up to 3 times with a wait for
  the Echo to reconnect. Its md5 reads, of the head and of the whole, end with
  a marker of their own, so a cut answer is read again rather than taken for
  different bytes: before, a drop during the first read rewrote a partition
  that already held the image, about 240 s for `system`, and one during the
  read-back stopped the run with "did not verify" after a write that may have
  been whole. The flush is asked again until it answers `flushed`. A write
  through `/tmp` pushes and runs `dd` again together, because a `dd` whose
  answer was lost after its `rm` has no file left to read. The same bytes
  written twice to the same sectors do no harm, and the read-back decides.
  `restore` writes boot0 and boot1 its own way, from a copy in `/tmp` that
  the write leaves in place, so a read-back that answers with the wrong hash
  writes that copy again, up to 3 times, before it stops with "did not
  verify".
- An Echo that does not reconnect within 2 minutes stops the run with the
  retry from another USB port that the TWRP-start stops give, and asks for
  `report`'s output if it fails the same way. On Windows, 2026-12-13, a
  biscuit's first push of `update.zip` after the wipe failed at once, and the
  Echo did not come back in recovery in the wait. The `report` that followed
  found it in a TWRP up for 11 s, which suggests the Echo had restarted. The
  stop said only that it did not reconnect, with nothing to try next.
- Each of those md5 reads waits 30 s plus its size at 5 MiB/s, well under the
  18 MiB/s a read-back ran at on bryce. A fixed 300 s gave the 1 MiB head
  minutes it never needs, and a multi-GiB `userdata` read-back too little: at
  18 MiB/s, 4 GiB takes about 230 s. `md5sum` prints only at the end, so the
  wait cannot watch the read's progress.
- boot0 is the one write whose read-back names the node it wrote, so there a
  regular file would match itself and pass. Hence the check that it is a block
  device. For the same reason the cleared header is counted twice, bytes read
  and bytes left non-zero: a read that returned nothing would otherwise look
  like a header that cleared.
- The skip compares a mebibyte of head first, which costs 0.07 s and is enough
  because a different build differs within a kibibyte or two. Only a partition
  that looks right pays for the full comparison, 13 s against the 80 s a write
  would take.
- The flush before the read-back runs `blockdev --flushbufs` on
  `/dev/block/mmcblk0` as well as `drop_caches`. The write goes through the
  partition's node and the read-back through the whole disk's, which keeps a
  page cache of its own, and the head compare has just read the first mebibyte
  through it. In the simulator, on 2026-12-01, `drop_caches` left some of
  those pages in place: 6 of about 42 `biscuit-routes` jobs stopped with "did
  not verify" on `system_a`, `system_b`, `lk_b` or `tee1`. In the two that
  were traced, the partition's node read the right md5, and so did the whole
  disk once `blockdev --flushbufs` had dropped its cache. On a Dot's TWRP,
  2026-12-01, `blockdev --flushbufs /dev/block/mmcblk0` exited 0, and a
  restore wrote and read back `system_a`, `cache` and `userdata` through it.
  Radar's and donut's TWRPs are unread. Where TWRP has no `blockdev`, the
  flush goes on without it, as before.
- A restore that follows amonet v2.0.1's chain skips more than one of those.
  Measured on a Dot, 2026-10-26, restoring 8149 from the chain the bootrom had
  just written: both table writes skipped, because that chain leaves the table
  stock where v1.1.0's leaves a boot-moved one for the restore to undo, and
  `tee2` skipped as well, because amonet v2.0.1's `bin/tz.img` holds Fire OS 6
  8149's TEE byte for byte over the image's length. Restoring 5.5.0.3 from the
  same chain writes `tee2`, whose TEE that image is not.
- A restored Echo has no Wi-Fi until it is set up in the Alexa app. To root it
  again, skip that setup: on Wi-Fi it can update to a build firebreak does not
  support, or away from the build under test.

## Each device

Every section above is the general process. This one holds what is true of one
device alone: the overrides its route takes, and what was measured on it.
Firmware values -- the builds, the bootloader strings, the eMMC chips and the
partition tables -- are in [devices.md](devices.md).

### Echo Dot (2nd Generation)

biscuit is where most of the process above was measured, and the only device
that declares a Fire OS 5 chain. The sections here are that chain: the three
TWRPs it decides between, the two routes into amonet v1.1.0, and the Fire OS 5
install it ends in. Its `unlock fireos5` is the one route that still roots with
Magisk, so its install is a `FireOs5Magisk`; the Echo Spot's `unlock fireos5`
is not.

#### Which TWRP each route needs

Three TWRPs run on a biscuit, and which one a Dot can run is decided by the
chain under it, not by choice. An LK starts the kernel in one execution state,
and a recovery image carries its own kernel, so the two must agree.

| TWRP | kernel | the LK that starts it | where it comes from |
| --- | --- | --- | --- |
| 3.2.3 | 3.18.19, arm64 `Image` | amonet v1.1.0's, which is Fire OS 5's `f379dba-20170906_000423` | `bin/twrp.img` in v1.1.0's zip |
| 3.7.0_9-bboe2 | 3.18.19-bboe, arm64 `Image` | the same | its own pinned download |
| v2's 3.7.0 | 32-bit `zImage` | amonet v2's, which is Fire OS 6's `63cb91b-20221007_072309` | `bin/twrp.img` in v2.0.1's zip |

- Amazon switched biscuit's kernel between the two: 5.5.0.3 and 5.5.5.4 carry
  an arm64 `Image`, and 8149 a 32-bit `zImage`. Each amonet release's TWRP
  matches the LK it ships with, so v2's cannot run on a v1.1.0 chain and
  neither v1.1.0 TWRP can run on a v2 one. Every LK here is itself 32-bit
  Thumb-2 code, amonet's two included, so the bitness that matters is the
  kernel's, not the bootloader's.
- bboe2 replaces 3.2.3 wherever firebreak can put it there: it moves 21.5
  MB/s against 5.1, and it returns `adb shell`'s exit status, which every
  device-side step of the Fire OS 5 install is judged by. 3.2.3 is left where
  it is for a restore, which needs neither.
- The stage tables in `route.py` decide which TWRP each route runs under and
  writes. They are the source, and a reading of them here would be a second
  thing to keep right, so this says only what they do not: bboe2 is on every
  `unlock fireos5` path, and on one other state, `amonet-fireos5-fastboot`,
  where the LK is v1.1.0's and the recovery there cannot be trusted, so any
  target writes a known arm64 TWRP to reach a TWRP at all.
- `unlocked-twrp` and `amonet-twrp-boot-moved` are a pair, not a loop: a run
  takes one or the other, never both. `unlock fireos5` cuts amonet v1.1.0's
  partitions in, and `unlock fireos6` puts the stock table back on a Dot found
  part way through that. The chain under both is amonet v2's, so only the table
  differs.
- A booted Dot reaches a TWRP by one reboot: `unlocked-booted` into v2's TWRP,
  `amonet-fireos5-bboe-booted` into bboe2's, and `rooted` into whatever
  `recovery` holds, which the route predicts as amonet's 3.2.3. `rooted` is the
  exception to the reboot: `unlock fireos5` writes bboe2 there through `su` and
  is then done.

#### From amonet v1.1.0 to amonet v2.0.0

- From amonet v1.1.0 the run carries out amonet v2.0.0's plan from either
  amonet v1.1.0 TWRP, in place of its zip, the XDA route from amonet v1.1.0.
  A rooted Dot first goes to recovery. The plan resolves against the Dot's
  table before anything is written, so a table that does not fit is refused
  with nothing changed.
- boot0's header is cleared first, and noted as erased, as the zip copy did
  and the restore does. From there to the preloader, any stop lands in the
  bootrom, and the resume writes amonet v1.1.0 and continues from its TWRP. A
  stock table under amonet v1.1.0's LK would not boot, so nothing is
  written before the clear.
- Then the table goes back to stock, as the zip's `restore_gpt` does, by
  the TWRP route below. Only `userdata` and the two appended partitions
  change, so every partition the plan writes keeps its node, and no reboot
  comes between.
- Then the TEE, both LKs, kaeru and the TEE payload are written and read
  back, and `misc` is zeroed, as the zip does. v2.0.0's TWRP comes after
  them, so they share one line, and the preloader is written last. The
  plan's RPMB zero, `FASTBOOT_PLEASE` and reboots are left out, as for
  v1.1.0's chain from v2.0.0's TWRP; the run reboots into recovery itself.
- amonet's own zip writes the preloader first. A stop after that leaves a
  valid preloader in front of a mixed LK and TEE: no bootrom, and maybe no
  LK, so only the eMMC short reaches it. The plan writes it last instead.
- Cut on a Dot after LK and before the preloader, by a reboot from the Dot
  itself: the bootrom appeared 4 s later, the same run's resume took it with
  no one touching the Dot, wrote amonet v1.1.0 and continued to amonet
  v2.0.0, 6 min 43 s in all. This TWRP has no `/proc/sysrq-trigger` and its
  `reboot` takes no `-f`, so the cut was a plain `reboot`.
- A resume without an erase or a short that sees the preloader,
  `0e8d:2000`, takes boot0 as intact: it stops the bootrom step, deletes the
  marker, and continues polling. On a Dot rebooted from Fire OS 6 with the
  marker set by hand, the run said so 2 s later and ended at
  unlocked-booted, with nothing written.
- An amonet v1.1.0 Dot started in fastboot reads as stock-fireos5-fastboot,
  and the fastbrick leaves it in v2.0.0's TWRP on amonet v1.1.0's partition
  table. The probe reads that as amonet-twrp-boot-moved, and for
  `unlock fireos6` the run carries out the plan there first. The amonet v2 install
  itself stops if `boot_a_x` is still there, or if
  `sgdisk` prints no `userdata`.
- Fastboot cannot tell the two tables apart, and a stock Fire OS 5 Dot is the
  common case. So stock-fireos5-fastboot's stage plans for the stock table,
  as stock-fastboot's does. Where the probe then finds amonet v1.1.0's
  table, the step counter plans again from there.
- In v2.0.0's fastboot the run asks for the + button at power-on, which
  starts v2.0.0's TWRP, and waits for it without limit.

#### The TWRP route

Both installs from an amonet TWRP are one route: amonet v2.0.0's plan from
either amonet v1.1.0 TWRP, and amonet v1.1.0's from v2.0.0's TWRP.

- The plan resolves against the table on the disk, less the steps TWRP does
  another way: the RPMB, forcing fastboot, the reboots, and boot0's header,
  which the route clears itself. It writes zeros there, as the v2.0.0 install
  and the stock restore did; amonet v1.1.0's plan writes `EMMC_BOOT` and then
  zeros, and either leaves the bootrom no preloader. A table that does not fit
  is refused with nothing written.
- When the plan's table moves a partition it writes, the table goes in alone
  and the Dot restarts into recovery, because `BLKRRPART` is `EBUSY` while
  TWRP is up. The next run finds the table in place and writes the rest.
  Otherwise every partition the plan writes must be a block device of the size
  the table gives, or the Dot restarts into recovery with nothing written:
  a kernel holding another table would put a write by name in RAM.
- Then boot0's header is cleared, with boot0 noted as erased, then the table, the
  writes but TWRP, TWRP, and the preloader last. amonet v2.0.0's writes end
  with zeroing `misc`, as its zip does. amonet v1.1.0's route installs Fire
  OS 5.5.5.4 between TWRP and the preloader.
- The table is the layout's own bytes, both copies, written by `dd` and read
  back like the rest. The backup copy goes first, so a stop between the two
  leaves the old primary in front and the next run writes whichever copy
  differs.
- The backup copy lies at block 7651295 of `mmcblk0`; every other write goes
  to a partition's own node, near its start. bboe2's and v2.0.0's TWRPs carry
  a `dd` that answers `EINVAL` past block 4194304 beside `toybox dd`, which
  reaches it, and the writes take `toybox dd` where it exists. TWRP 3.2.3 has
  no toybox, and its `dd`, busybox's, reaches it. `losetup -o` reads 0 bytes
  there. So before anything is written, the route reads that block with the
  `dd` it writes with, and refuses a table it cannot reach.
- The layout also wipes `userdata`'s first blocks. This route leaves that out:
  amonet v1.1.0's step formats `userdata`, and amonet v2.0.0's installs wipe
  it.
- Measured on a Dot at TWRP 3.7.0_9-bboe2: `toybox dd` wrote the backup copy
  back over itself at block 7651295, 33 records out, and `sgdisk --verify`
  passed. `sgdisk --load-backup` of a layout's two copies, onto a loop device
  the size of the disk, gave both back byte for byte, but it adds a tool the
  route does not need. Its exit status proves nothing: on a file over 2 GiB it
  read the size wrong, did not write the backup copy, and exited 0.

#### Writing amonet v1.1.0 from v2.0.0's TWRP

- The run writes v1.1.0's chain and Fire OS 5.5.5.4 from v2.0.0's TWRP. The
  bootrom step stays for `short` and for amonet v2.0.0's fastboot, where no
  TWRP is up.
- The fastbrick appears to zero RPMB itself: its payload holds `Zeroing RPMB
  block 0...` and `RPMB block 0 cleared and verified`. If so, a Dot that has
  never seen amonet v1.1.0 needs no bootrom either. **This is read from the
  payload's strings, not measured.** Every Dot here already had a zeroed RPMB,
  and the bootrom step it replaces verified the zero where this route assumes
  it. RPMB is not readable from TWRP, so nothing checks it at run time. A wrong
  assumption here is the one failure on this page that costs the eMMC short.
- The table goes first, then a reboot, then the rest by the TWRP route above.
  Clearing boot0 before that reboot would land there.
- The chain is amonet v1.1.0's plugin plan (`docs/plugins.md`), less the steps
  this route does another way: the RPMB, forcing fastboot, and the reboots. A
  region that already holds its bytes is skipped, so a rerun resumes where the
  last one stopped. Measured from stock 8146: a run stopped during the first
  LK write, and the rerun skipped the four boot writes and `tee1`, wrote the
  rest, and the Dot booted rooted. It skipped the BCB too, which the stock
  install had already written. boot0's header is cleared again on every run
  that writes past the table.
- A run notes boot0 as erased only after the plan resolves and every node
  checks out, so a stop before that leaves the note unset and boot0 intact.
  The note lives in the run that makes it and dies with it, so a later run
  reads the Echo rather than inheriting either answer.
- Its writes use `toybox dd` with `conv=notrunc` where it exists, as the
  `stock` path does; the `dd` on the path refuses `conv`, and does not truncate
  at a `seek` without it.
- Each target is checked as a block device, at the length its table entry
  gives, before anything is written, boot0 included. A table that goes in alone
  is the exception: the run after its reboot checks them. `dd` to a name that
  is not one writes a file in RAM `/dev` that reads back and matches.
- The by-name bootloader nodes are decoys on both TWRPs, so the chain names
  `mmcblk0pN`. bboe2 repoints by-name `boot_a` at `boot_a_x` and v2.0.0's TWRP
  does not, so the boot image names `boot<slot>_x`.
- `lk_build_desc` does not say a Dot is unlocked. amonet v2.0.0 patches the
  stock LK and keeps its build string, so an amonet v2.0.0 Dot and a locked
  stock 8146 both read `63cb91b-20221007_072309`; `unlock_status` is in
  fastboot only. The `stock` target writes no `recovery`, so a restored Dot
  keeps the TWRP it had, and the probe would read that as unlocked-twrp.
- A locked Dot cannot reach that state, so the reading above is a gap in the
  logic and not a route. Measured twice on a Dot restored to stock 8146 with an
  amonet TWRP left in `recovery`, v2.0.0's and 3.7.0_9-bboe2's:
  `fastboot reboot recovery` answers `OKAY` and then nothing appears on USB for
  90 s, in any mode. A locked LK refuses an unsigned recovery.
- The TWRP route and `stage_install_fireos6` still hash `lk_a` against amonet's
  `lk.bin`, amonet v2.0.0's then amonet v1.1.0's, and refuse the rest, so a
  chain write needs proof the Dot is amonet's rather than a build string it
  shares with stock. amonet v1.1.0's LK passes, so a part-written chain still
  resumes. When `lk_a` matches neither, `lk_b` is read too: the chain writes
  `lk_a` first, so a run stopped inside that write leaves `lk_a` torn and `lk_b`
  as it was. Both routes into the chain leave amonet v2.0.0's LK in both slots:
  its installer writes both, and so does the fastbrick, measured on a Dot read
  the moment its TWRP came up from stock. Every cached stock LK is 241664 or
  245760 bytes on Fire OS 6, and 360448 or 364544 on Fire OS 5, against amonet's
  359744 and 372368, so none can match. The check is defense in
  depth, not a fix for a reachable failure.
- The probe waits for `mtp` on every TWRP, not only amonet v1.1.0's. adb
  answers first, and the switch to `mtp,adb` re-enumerates USB, so a stage
  starting in that window reads truncated output with exit 255. So each
  device-side answer this route reads ends in a marker of its own, `sgdisk
  --print` included, because adb cuts the tail: a marker at the front leaves a
  cut line parsing as an empty, and therefore passing, result. A cut md5 is
  shorter than 32 characters, but a read that returned nothing hashes to a
  whole one, so the chain's reads and writes also require `dd`'s record count.
- v2.0.0's TWRP costs the install nothing. It returns `adb shell`'s exit status
  and has every tool the install needs, and `/system` took 81 s there, as under
  bboe2: `gunzip` and the eMMC are the limit, not adb.
- `misc`'s boot control block is written, as a read of block 1, 7 bytes patched
  at 0x160, and a write back, which is what v1.1.0's `reset_bcb` does. Leaving
  it inherits whatever ran before: after an `unlock fireos6` install a
  Dot read `00 41 42 42 01 af 3e`, slot b at prio 14 with 3 tries, a live
  fallback to the Fire OS 6 images an amonet v1.1.0 chain cannot boot. The boot
  image goes to slot a to match, not to `ro.boot.slot_suffix`, which here names
  the slot amonet v2.0.0 booted.
- Measured on a Dot: [measurements.md](measurements.md) has the figures.

#### Downgrade: amonet v2.0.0 to v1.1.0

- firebreak erases boot0, then opens the port whose USB product id is the
  bootrom's, so a port that was already there does not matter.
- The engine is the GCPU, `gcpu@10210000` in the device tree: a 4 KiB window
  that holds every register the exploit touches. Fire OS hands it to the TEE,
  which is encrypted, so the registers are read from the preloader instead.
- The preloader drives the engine with the same sequence, at `0x1d1bc` as
  Thumb-2. It names every `gcpu.Register` and gives `ACQUIRE_VALUES` and
  `SLOT_POINTER_VALUES`. `0x400`, `0xC48` and `0xC68` are computed, not
  literals, so a byte search misses them. The routines are identical in every
  cached preloader: biscuit's, crown's, and the radar one amonet-radar v1.0.0
  writes. `tests/test_preloader.py` checks them, and skips without a cache,
  so CI never runs it.
- The bootrom owns `0x102868` and `0x1028A8`, so the preloader does not hold
  them. Both agree with [mtkclient](https://github.com/bkerler/mtkclient)
  (GPL-3.0); nothing was copied. mtkclient also clears `0x1072DC`. One write
  to `0x102868` has been enough on every run, and why is not known.
- This route now runs from amonet v2.0.0's fastboot only where the bootloader
  is not the one the device declares as amonet's, and for `short`. From
  amonet v2.0.0's TWRP the targets write the chain in place instead; the
  section above has it. A resume through the bootrom takes v1.1.0's chain only
  where the target is `unlock fireos5`; the other targets write amonet
  v2.0.1's there instead, `short` included.
- The stage returns `False` where it takes the TWRP route, because it then
  reaches v2's TWRP rather than the v1.1.0 fastboot its table entry names, and
  a stage that returns that way counts none of the states it would otherwise
  pass. Marking them would leave the run waiting out ten minutes on the TWRP
  it had just started.
- The script stops if `lk_build_desc` is already v1.1.0's: a second erase
  gains nothing. It reads `getvar`, and refuses a Dot whose `unlock_status` is
  not `true`, or whose `product` is not `BISCUIT`. Every unlocked amonet LK
  answers this fastboot. Without the `product` check, an Echo (2nd
  Generation) on amonet-radar, whose LK says `RADAR`, would read as
  unlocked-fastboot, and a run would erase its boot0 and write
  biscuit's preloader and LK to it. This is read from the code and the LK
  images, not seen on a radar.
- It runs `fastboot erase boot0` and `fastboot reboot`, and the Dot drops into
  its bootrom.
- The step ends with the plan's own reboot. Every write reports its own
  result, so no log is read.
- The bootrom is `0e8d:0003`. On macOS it is `/dev/cu.usbmodem*`. On Linux it
  is `/dev/ttyACM*`, owned by `dialout` unless the udev `tty` line gives it to
  `plugdev`, and ModemManager can grab it first. On Windows it is a COM port
  that needs MediaTek's VCOM driver (`cdc-acm.inf`, class Ports, 3.0.1504.0,
  "MediaTek USB Port" in the Microsoft Update Catalog), installed by hand
  with `pnputil /add-driver`; without it `0e8d:0003` is an unknown device.
- Stock and amonet fastboot (`0bb4:0c01`) need a driver too. The README
  installs "Android Bootloader Interface" from the Microsoft Update Catalog.
  It is Google's USB driver revision 8 under TP-LINK's name, and Microsoft
  signs its catalog. Its INF binds `0bb4:0c01` to Windows' own `WinUSB.sys`
  with the Android interface GUID. Google's USB driver r13 does not list
  `0bb4:0c01`.
- Without it, `fastboot devices` lists nothing and the run waits. So a run
  that waits for a Dot on Windows names the missing driver once, when Windows
  lists `0bb4:0c01` and `fastboot devices` does not, on two checks 10 s apart.
  Windows lists a new device before its driver binds, so one check is not
  enough. Each check starts PowerShell, so it runs at most every 10 s.
  The wait for an Echo to name its device warns the same way, and the wait
  for amonet's fastboot after a bootrom write stops with it rather than
  saying the Echo did not come back. A user's Dot on Windows 11 sat in
  amonet's fastboot, its ring a rainbow, through three such waits, with
  `0bb4:0c01` listed and `fastboot devices` empty, and was taken back
  through the bootrom each time.
- Windows bound adb (`1949:0110` and Fire OS 6's `0e8d:201c`, by its interface
  class through its own `winusb.inf`) and v1.1.0's TWRP (`18d1:4ee2`) itself.
  TWRP 3.7.0_9-bboeN is untried on Windows. macOS and Linux need no driver.
- A port that will not open is named once and retried: udev or a modem
  manager can hold it for a moment. The wait is 60 seconds after the erase,
  and 600 when the run waits for a short.
- The run uploads v2.0.0's payload from the fastbrick's zip, reads the Dot's
  partition table over USB, resolves v1.1.0's plan against it, and reads every
  write back. On macOS and Windows the step takes 18 s.
- The bootrom's word commands are big-endian and the Dot's memory is
  little-endian, so the payload and the AES input go out byte-swapped per
  word. Unswapped bytes load in the wrong order and nothing on the wire shows
  it, which is why `write_words` takes words.
- It reads and writes 64 blocks per command, `0x1004` and `0x1003`. One block
  per command was 10 times slower: every region is read twice, and each round
  trip costs about 10 ms.
- The payload does not answer the area switch, `0x1002`, so block 0 is checked
  after each one: boot0 starts `EMMC_BOOT` or is zeros, and the user area ends
  `55 AA`. A read-back alone cannot catch a lost switch, because it reads
  through the same wrong area.
- A read-back proves the transfer, not that the eMMC kept the bytes: its
  256 KiB write cache answers reads. The cache is off at power-on and the
  payload never turns it on, so this step writes uncached.
- v2.0.0's payload ends a 512-byte block read and a 256-byte RPMB read on a
  full packet, and Windows' VCOM driver waits for a short packet. So each such
  read is followed by a 4-byte read, `0x5000`, whose bytes are dropped.
- v1.1.0's `fastboot-step.sh` ships a Linux-only fastboot. The script runs its
  three commands with the host's fastboot instead: `bin/tz.img` to `tee2`,
  TWRP 3.7.0_9-bboe2 to `recovery` in place of v1.1.0's `bin/twrp.img`, then
  `fastboot oem reboot-recovery`.

#### Install: TWRP 3.7.0_9-bboe2

- The image is the `biscuit` build of
  [bboe/twrp_device_amazon_echo-mt8163](https://github.com/bboe/twrp_device_amazon_echo-mt8163),
  on [bboe/android_kernel_amazon_biscuit](https://github.com/bboe/android_kernel_amazon_biscuit).
  GitHub Actions builds and attests both. The script pins the SHA-256.
- Its kernel is Amazon's 5.5.5.4 one with two back-ports for Android 9's
  `init`. Without SELinux ioctl permissions `init` fails with `avtab: invalid
  type or class`; without `mmap_rnd_bits`, with `Unable to set adequate mmap
  entropy value!`.
- bboe2 adds v1.1.0's TWRP 3.2.3 links: `/dev/block/other-boot` and
  `other-system` name the current slot's kernel and system, and `other-lk` is
  `/dev/null`. EchoMuse's installer finds the kernel through `other-boot` and
  stopped on bboe1 without it. Measured on a Dot: `other-boot` was
  `mmcblk0p10` and `other-system` `mmcblk0p13`, and both followed a slot
  change.
- It moves 21.5 to 22.2 MB/s with either governor, against 3.2.3's 5.1 MB/s,
  or 7.0 with cpu0 at `performance`. v2.0.0's TWRP cannot replace 3.2.3 at
  all: its kernel is 32-bit and v1.1.0's LK starts only a 64-bit one.
- amonet v1.1.0 keeps its image in `boot_a` and `boot_b` where Fire OS boots
  from `boot_a_x` and `boot_b_x`. This build points `/boot` at `_x`, and the
  script does not rely on that: it writes `boot<slot>_x` and `system<slot>` by
  name. `dd` to a by-name path that does not exist writes a file in TWRP's RAM
  `/dev` whose read-back matches, so each target must be a block device.
- A Dot in TWRP 3.2.3 gets this TWRP written to `recovery`, checked by md5,
  then `adb reboot recovery`. The script drops 3.2.3's
  `__bionic_open_tzdata...` lines from `adb shell` output.
- adb answers before MTP is on, as `18d1:d001` here. The switch to `mtp,adb`
  puts the Dot back on USB under a new ID, and in 3.2.3 it failed a push with
  `failed to read copy response: EOF`. So the run waits for `mtp` in
  `sys.usb.config`, and each push gets 3 tries. The same error later, while the
  eMMC writes, is a poor USB connection instead: see
  [Writing Fire OS](#writing-fire-os).
- Each device-side step is a pushed script, and it passes only when the output
  ends with `script-ok`, which the shell echoes last, after the script exits 0
  and is removed. This TWRP's `adb shell` returns the exit status, but the Echo
  Spot's install runs the same scripts from amonet-rook's TWRP, so the run does
  not rely on it. The scripts have `\n` line endings, and every push is read
  back by md5 on the device.
- The userdata script unmounts `/sdcard` and `/data`, formats userdata with
  `mke2fs -t ext4 -b 4096 <userdata> <blocks - 256>`, which leaves 1 MiB for
  the crypto footer, then mounts it with `mount -t ext4`. It sets the size,
  block size and type itself, so the result does not depend on the TWRP's
  fstab. `/data` is then checked as a mountpoint, or Magisk's database lands in
  TWRP's RAM and is gone after the reboot.
- This TWRP mounts system at `/system_root`, so the script patches Fire OS's
  system at `/tmp/fireos-system`. A failed patch leaves that mount, so the
  write unmounts both first. `/proc/mounts` keeps the name `mount` was given,
  so the check looks for the by-name link and the `mmcblk0p` node. Never
  `umount -a` in TWRP: it unmounts `/proc`.

#### Writing Fire OS

- The OTA zip's installer does 2 writes that matter: `system.new.dat` to
  `other-system` and `boot.img` to `other-boot`, which in TWRP 3.2.3 name the
  current slot's `system` and `boot_x`. Its LK write goes nowhere, because
  amonet's TWRP links `other-lk` to `/dev/null`. Its TEE and preloader are
  byte for byte the ones v1.1.0 already wrote to `tee1` and boot0. Its last
  write, `target.blocklist` to `/cache/recovery/last_blocklist`, is skipped: a
  file in `/cache`, not a partition the Echo boots from.
- So the zip never goes to the Echo. The host builds the partition image from
  `system.transfer.list` once, into the cache: 805 MB, 386 MB gzipped, in 22 s
  on macOS and 31 s on Windows 11, on a background thread while the Dot
  unlocks and downgrades. The built image matched `system_a` after a
  `twrp install` in every MiB that the root's own edits and ext4's mount
  metadata leave alone.
- Each command in the list gives a count of block numbers, then that many
  numbers in start and end pairs. A count that does not match, or an odd one,
  stops the build: an odd one would leave its last number out of the image.
  All four cached OTAs with a transfer list pass the check.
- It is built as 128 MiB slices, each its own gzip member, because a
  concatenation of members is one stream to any decompressor. So one cache
  serves both routes below.
- Where `adb shell` carries a stream, the slices go out back to back on its
  stdin, `gunzip -c` reads them and `dd` writes the partition, which overlaps
  the transfer with the write and needs no room on the Echo. Where it does not,
  each slice is pushed to `/tmp` and unpacked at its own offset: 35 MB at a
  time against a 240 MiB tmpfs, so nothing is staged on the eMMC.
- The route is chosen by sending 1 KiB holding 0x1a and hashing it on the Echo,
  not by naming an operating system. A probe that does not complete takes the
  pieces, which need no stream, and says so; a probe that arrives cut takes
  them without a word.
- A Windows adb cannot carry it. Measured on bryce in amonet v2.0.0's TWRP,
  from Windows 11 with adb 36.0.1: `gunzip` read 12 bytes and stopped with
  `gzclose: Illegal seek`, having written 12, while macOS carried 64 MiB
  through the same recovery minutes apart. `adb push` of the same bytes is
  intact from both, at 21.5 MB/s, so the sync protocol is the one that crosses
  hosts. [What adb shell carries](#what-adb-shell-carries) has the byte and
  the counts.
- The command's last line says `stream-ok`, `slice-ok` or `gunzip-failed`, and
  a write is accepted on that line alone, not on silence or on the word
  elsewhere in the output. The stream's deadline covers the transfer, not only
  the wait after it: one thread feeds the slices, another reads adb's output,
  and a stalled adb is killed when the 30 minutes run out.
- TWRP 3.2.3 used `adb exec-in`: 65 s on macOS, 76 s on Windows 11. It is
  binary-safe but returns before the Dot has finished, with no status of its
  own, so a read taken when it returns can differ from what lands.
- `gunzip` on the Dot is the limit: the gzip reaches `cat > /dev/null` in
  17.5 s and through `gunzip`, output discarded, 36.4 to 39.3 s. The whole
  stage, with the eMMC and the md5 read-back, took 80 s streamed and about
  77 s with TWRP 3.2.3, whose read-back alone took 12 s. Slicing costs 23.4 s
  against 15.9 s for 256 MiB, and the sliced route took 108 to 109 s across a
  whole install from Windows 11.
- The sliced route needs a sound USB connection. A poor one loses the
  high-speed link while the eMMC writes: the host sees the Echo disconnect with
  VBUS still present and enumerates it again, and the push or the shell fails
  with `failed to read copy response: EOF` or exit 255. Unplugging both ends of
  the cable and plugging them back in fixes it. `write-test` does not catch it,
  because its USB leg runs with the eMMC idle.
- So a `/system` write that fails all 3 tries says to plug the cable back in. A
  write that discarded a slice or the image does not, because the run treats
  its cache as the fault there. Other pushes do not either: some stage
  bootloader images, and the Echo loses power when it is unplugged.

#### The boot image

- The host builds it from the zip's `boot.img` and Magisk 17.3's zip, in about
  2 s. Nothing runs magiskboot or Magisk's installer. 17.3 is the last 17.x:
  up to v25.2 support Android 5.1, but from v18 the boot patch and `service.d`
  path change, and the host's build follows 17.3's.
- The ramdisk loses `verify` from every fstab, and `default.prop` gets
  `ro.secure=0`, `ro.debuggable=1` and `persist.sys.usb.config=adb`.
- adb is locked as on Fire OS 6: `default.prop` gets `ro.adb.secure=1`, which
  stock 5.5.5.4 leaves unset, and the key goes in the ramdisk as `/adb_keys`.
  The boot image's read-back covers both. Measured on a biscuit, 2026-11-11:
  `ro.adb.secure` 1, `/adb_keys` equal to the key, and a second key
  `unauthorized` over USB.
- A Fire OS 5 that answers `unauthorized` after the install reads as
  stock-booted, which on its own asks for the fastboot gesture. After an
  install it means adb holds a key other than the one written, so the run
  waits a minute for root and then stops, as it does on Fire OS 6.
- Rooted Fire OS 5 listens on no Wi-Fi port: nothing answered on 5555 on the
  white biscuit, 2026-11-11. So it has no network adb to lock.
- `--insecure-adb` gives `default.prop` `ro.adb.secure=0` and
  `service.adb.tcp.port=5555` in place of the lock, and leaves out
  `/adb_keys`, so Fire OS 5 answers on Wi-Fi as Fire OS 6 does. Its adbd
  starts its network listener on the port that property names, as the Echo
  Spot's does. Measured on a biscuit, 2026-12-12, from Linux:
  `unlock fireos5 --insecure-adb` from rooted Fire OS 6 took 9 steps and 7 min
  40 s. `ro.adb.secure` read 0, `service.adb.tcp.port` 5555, `/adb_keys` was
  gone and `netstat` showed adbd listening on `0.0.0.0:5555`. An adb server
  with a new key got a shell over USB, and Magisk's `su` gave it uid 0. A
  connection over Wi-Fi is not measured: the Echo, unregistered after the
  format, dropped every network it had not joined through setup.
- A rooted Fire OS 5 whose `ro.adb.secure` is not what the run asks for is
  installed again from TWRP. That install formats userdata, so the run asks
  first. Measured on the same biscuit, 2026-12-12: a plain `unlock fireos5
  --force` on the open Echo reinstalled it in 5 steps. After it, a new key got
  `unauthorized`, the computer's key got `su` uid 0, and nothing listened on
  5555.
- adb alone, not stock's `mtp`, and not `mtp,adb`. On Ubuntu, GNOME's
  `gvfs-mtp-volume-monitor` reset a booted Dot on `mtp,adb` about every 7 s,
  so the last step's wait for Fire OS 5 timed out; 2 owners hit it. With adb
  alone the Dot has 1 interface, the ADB one, and nothing to probe. Nothing
  here uses MTP, and TWRP's `mtp,adb` is its own ramdisk's.
- The property holds: `init.fosflags.sh`, made to take its adb branch, only
  appends `,adb` where adb is missing, and a fresh root leaves no persisted
  value in `/data/property`. bryce and nether's Dot each read `adb` after a
  reboot, and bryce kept one USB device number for 2 minutes.
- The cmdline is the 512-byte header field at offset 64. Stock is
  `bootopt=64S3,32N2,64N2`; the script appends a space and
  `androidboot.selinux=permissive`. The field ends in a NUL, so the line must
  stay under 512 bytes with that addition. Padding the field pads but never
  cuts, so a longer line grew the header past its page, moved the kernel and
  the ramdisk off their offsets, and raised nothing. The script stops instead.
  Biscuit's stock line leaves room; this guards another device's.
- Then Magisk's patch, as its `boot_patch.sh` does it with `KEEPVERITY` and
  `KEEPFORCEENCRYPT` false. `init` becomes `magiskinit` and `verity_key` goes;
  both originals go into `.backup`, with `.magisk`. In the kernel,
  `skip_initramfs` becomes `want_initramfs`.
- Magisk's installer also kept a gzipped copy of the image as it found it,
  `/data/stock_boot_<sha1>.img.gz`, and named it in `.backup/.sha1`. Only
  Magisk Manager's image restore reads them, and `stock` is the way back here,
  so neither is written.
- The kernel is a 512-byte MTK header, a gzip stream and the dtb; only the
  stream and the header's size field change. The ramdisk's cpio is written as
  magiskboot writes one: sorted, inodes from 300000, every mtime 0. Reading a
  cpio ends at the trailer or at the end of the data, so a ramdisk cut short
  before its trailer read an empty magic past the end, and the run then blamed
  the format rather than the length.
- The stock image ends in a 2,048-byte signature. It is dropped, as magiskboot
  dropped it: the unlocked LK does not check it.
- Compared with the image that `twrp install` of Magisk wrote on a Dot, every
  header field, the kernel, the dtb and every ramdisk file are the same, except
  in 3 places. There is no `.backup/.sha1`. 3 symlinks keep their stock modes,
  where busybox's `cpio` had made them 0777. The MTK header keeps the stock
  0xff padding, where magiskboot wrote zeros.
- The image is padded to a 4096-byte multiple and written with `dd`. After
  `sync` the page cache is dropped, and the partition is read back by md5 over
  the image's length.
- The host's copies go in a directory under the cache, not in `%TEMP%`. On
  Windows 11, reading a newly written boot image from `%TEMP%` stalled for
  10.3 s in 10 of 15 trials, and in 0 of 23 trials elsewhere.

#### /system

- `/system/etc/init.fosflags.sh` strips adb from the USB configuration on
  every boot after the first. The script forces its `FOS_FLAGS_ADB_ON` branch
  true, neutralizes its `unset_adb_persistent_property` calls, and checks both
  edits. The 6 Amazon update hosts go into `/system/etc/hosts` as `127.0.0.1`.
  [Install: Fire OS 6 with boot-root.zip](#install-fire-os-6-with-boot-rootzip)
  says why each host is there.

#### Magisk

- The zip's installer is not run. Its writes go to the Dot as one cpio
  archive, which TWRP's `cpio` unpacks into `/data`, and the files are read
  back as one md5 over all of them in name order.
- `/data/adb/magisk` gets `arm/`, `common/` and `chromeos/` from the zip, mode
  755, and the installer's busybox: base64 of xz, in `update-binary` as
  `BB_ARM`.
- It also gets `magisk`, which `boot_patch.sh` wrote with
  `magiskinit -x magisk`, and which module installs and `--unlock-blocks` run.
  It is the xz stream in `magiskinit` that unpacks to an ELF. Unpacked on the
  host and by `magiskinit -x` on a Dot, its md5 is the same.
  `/sbin/magisk.bin` differs from it in 62 bytes, which magiskinit randomizes
  at boot.
- On a new userdata the installer wrote to `/data/magisk`, because `/data/adb`
  did not exist yet, and Magisk's daemon moved it at the first boot. The script
  writes to `/data/adb/magisk` directly. The rest of the installer changes
  nothing on this Dot: there is no `/system/addon.d`, no `su` in `/system`, and
  nothing in `/data` to migrate.
- Its database is seeded so the adb shell gets root without a prompt the Dot
  cannot show: `/data/adb/magisk.db`, mode 600, with
  `policies(uid INT, package_name TEXT, policy INT, until INT, logging INT,
  notification INT)` holding `(2000, 'com.android.shell', 2, 0, 1, 0)`.

#### The updater

- An update would replace the boot image and remove root, so on the first
  rooted run the script runs `pm hide com.amazon.device.software.ota`, then
  reads `hidden=true` back from `dumpsys package`.
- Right after the first boot, `dumpsys package` and `pm hide` can both exit 1
  in the same second that `sys.boot_completed` reads 1 and `su -c id` answers.
  Seen on 3 of 3 roots from Windows 11, each hidden by a rerun a minute later.
  So the step says so once, then waits 1, 2, 4, 8 and 16 seconds between
  tries, and stops 60 seconds after the first. Measured again on a Dot from
  Windows 11, writing 5.5.5.4 from bboe2: the first try failed and the second,
  1 second later, hid it.

#### No payload check before the erase

`bootrom` erases boot0, or clears its header, before amonet's payload has
read the eMMC. Only the bootrom runs that payload, and a Dot with a preloader
in boot0 does not stay in its bootrom. A check through the preloader instead
was tried, and the preloader refuses it.

- amonet v2 can load its payload a second way: as `pl.bin`, at `0x40001000`,
  through the preloader's `send_da` and `jump_da`. Its own `prepare()` does
  that only for a preloader that names itself `PWNED`.
- Measured on a Dot on 2026-11-25, its boot0 exactly v2.0.1's
  `bin/preloader.img`, on rooted 8349. After `adb reboot` the preloader showed
  `0e8d:2000` at 5.2 s, as `MediaTek` `MT65xx Preloader`, and a handshake
  landed 60 ms later. `send_da` echoed its arguments and took all 20,308 bytes
  of `pl.bin` with a signature length of 0, then answered `20 01`, not
  `00 00`. The preloader v2.0.1 writes wants a signed download agent.
- After that refusal the preloader stayed on `0e8d:2000` for minutes, never
  started LK and stopped reading USB, so a `write32` to the watchdog blocked.
  Nothing over USB ended it. A power cycle did, and the Dot booted its 8349
  as before. So even where such a check could run, one that failed would cost
  a power cycle.
- The `bootrom` prompt says what the erase depends on instead: only amonet's
  payload can write a preloader back, and an eMMC that payload cannot reach
  keeps the Echo in its bootrom.

#### Fire OS 6 8888, its target

- biscuit's target is 8888, the newest build Amazon offers it; it was 8349
  until then. So a rooted 8349 biscuit now counts as older and gets 8888 over
  its data, as 8149 got 8349. biscuit 8888's LK and TEE are 8349's, so the
  chain the unlock writes does not change. Before the change, `boot-root.zip`
  had rooted 8888 in place on a biscuit on 2026-11-26, and the run's update
  block and adb lock read back on it. radar took 8888 as its target after its
  own upgrade was measured, and donut after its own.
- Measured on 2026-12-06 on four registered biscuits on rooted 8349: a plain
  `unlock` installed 8888 over each in 6 steps, 4 min 40 s on the first, and
  each kept its `map.db` registration and saved Wi-Fi. The one with its Wi-Fi
  in range and nothing added to `/system` reached Alexa's cloud within a
  minute of its first boot. Those runs predate the question before the
  install.
- Measured on 2026-12-07 on a biscuit put on stock 8349 by `stock 8349`: a
  plain `unlock`, with no terminal and no `--force`, asked nothing, unlocked
  it, installed 8888 in both slots and rooted it, 7 steps in 3 min 56 s, adb
  locked.
- `--factory-reset` was measured the same day on a rooted 8888 biscuit: 5 steps
  in 3 min 16 s, then rooted 8888 with an empty `map.db`, no saved Wi-Fi and
  adb locked.
- The Fire OS 5 move now ends on 8888, where the measurements in its section
  ended on 8349. Measured on 2026-12-06 on one biscuit from its Fire OS 5
  backup, with `unlock --force`: 4315 moved the setup in 35 s and reached Alexa
  in 130 s, the run added `SHA256WithRSA:1.0`, and 8888 started registered, on
  its saved Wi-Fi, and reached Alexa's cloud. The whole run took 7 min 57 s.

#### What is measured on a Dot

Each section above keeps the measurement its own claim rests on.
[measurements.md](measurements.md) holds the rest: the ring through a root and
a restore, every whole-run timing, and where the time goes.

### Echo (2nd Generation)

radar declares no Fire OS 5 chain, so it has two targets: `unlock fireos6`,
which the process above covers whole, and `stock`. Its unlock is amonet-radar
v1.0.1, whose fastbrick payloads and preloader are its own.

**A radar's unlock keeps userdata.** On 2026-11-04 `firebreak twrp` unlocked a
second-hand radar from locked stock Fire OS 6 6071, and its TWRP mounted
userdata with the previous owner's setup, Wi-Fi and accounts still in it. So
on a radar, `twrp` is the way to a backup of a locked Echo. No other device
has been read this way: back up a locked Echo with data to keep before relying
on it.

#### In its bootrom

An empty boot0 reaches a radar's bootrom over the cable it is already on, with
no test point and no case opened, so the short is for the other failure, an
intact boot0 whose preloader never starts LK. The bootrom answers for about 40
seconds per power cycle before its own watchdog takes it, which is why
`load_payload` pets the watchdog while it waits for the operator, and why the
step starts before it asks for the power cycle. Every entry command runs on a
radar as it does on a Dot.
[measurements.md](measurements.md#an-echo-2nd-generation-in-its-bootrom) has the
readings.

That is the part that matters for `stock`: a radar restore clears boot0 at step
2 of 17 and writes the preloader back at step 16, and a failure in that window
leaves the Echo startable only from its bootrom, which is reachable over USB.
Recovery does not mean opening the Echo.

#### Fire OS 6 8888, its target

- radar's target is 8888, the newest build Amazon offers it; it was 8349
  until then. So a rooted 8349 radar now counts as older and gets 8888 over
  its data, as the biscuit does. The run asks before that install as it does
  on a biscuit. Before the change, `stock 8888` and an unlock in place had run
  on a radar on 2026-12-02.
- Measured on 2026-12-07 on a registered radar on rooted 8349, started in
  TWRP: a plain `unlock --force` installed 8888 over it in 5 steps, 3 min
  32 s, and it kept its registration and both saved Wi-Fi networks. A second
  registered radar went from rooted 8149 to rooted 8888 the same day from
  rooted Fire OS, with a plain `unlock` that asked first and went on after
  `yes`. A third, registered, went from rooted 6436 to rooted 8888 the same
  day from TWRP with `unlock --force`, in 5 steps, 4 min 11 s. On each, what
  had been added to `/system` had to be installed again.

#### Its restore

- radar's stock table, boot0 and partitions are biscuit's, except where
  `userdata` ends, so it takes the same steps. The restore ends `userdata` at
  the table's last usable sector. One radar with an 8 GB eMMC had `userdata`
  end 3.7 GiB before that, so its restore would give `userdata` the rest of
  the disk.

### Echo Show 8 (1st Generation)

crown declares an unlock, amonet-crown v2.0.1, and no target, so no route here
reaches it. It still has three parts in the process above. The probe reads the
amonet states for it, as for radar, because it declares no Fire OS 5 chain.
amonet-crown's own `main.py` is where the boot0 header clear in front of every
chain comes from. And `tests/test_preloader.py` compares its cached preloader
against biscuit's and the radar one amonet-radar v1.0.0 writes.

### Echo Dot (3rd Generation)

donut declares an unlock, kamakiri-donut v1.0.0, and a `fireos6` target whose
route runs that unlock through `kamakiri_step` and carries on from the TWRP it
leaves. The whole route has run: on 2026-11-03 `firebreak unlock fireos6`
took a donut from its bootrom to rooted Fire OS 6.5.7.5 (NS6575/8349) in
3m 02s, with nothing told to it but the target. Every write was read back and
compared before the run went on, and `write the TEE` and `write the bootloader`
both came back as skips. **It has also run from a donut genuinely restored to
stock and locked**, on 2026-11-04, which is the state the route was written
for: 12 steps, and the same two skips.

**Its target is 8888 now**, the newest build Amazon offers it; it was 8349
until then. So a rooted 8349 donut counts as older and gets 8888 over its
data, after the question before the install. `stock 8888` and an unlock in
place had run on a donut on 2026-12-02. Measured on 2026-12-07 on a
registered donut on rooted 8349, started in TWRP: a plain `unlock --force`
installed 8888 in 6 steps, 5 min 32 s, with fastboot taking it back to TWRP
for the second slot, and what had been added to `/system` had to be
installed again.

Those two skips are not a used Echo's leftovers, which is what the first run
suggested. The kit's `tee` and `lk` images are this donut's own stock bytes,
so a stock Echo on a build that ships them already holds what those steps
write, and a restored one holds them again. What the steps are for is an Echo
carrying some other firmware, and on a once-unlocked donut, or a stock one
on 6176 or later, they are both read-backs that match. On a donut restored to
2582 or 2966, 2026-12-02, both wrote: 15 s and 3 s. `write kaeru` and
`write the TEE payload` are the writes that change anything, two and seven
seconds.

The last step sometimes needs a hand, and it is not predictable. Two of the
three runs showed nothing on USB after boot-root, and the run asked for a
power cycle and carried on by itself when adb returned; the third came back by
itself in 24 s. The run that waited took 323 s against the 60 s estimate,
which is why it ran 7m 06s where a set-up Echo ran 3m 02s. On 2026-12-02 an
unlock rooting 8888 in place needed the replug, 237 s, and two that
installed 8349, from 2582 and from 2966, came back by themselves in 24 s.
So the prompt earns its place and the wait is not a fault, but nothing yet
says which runs need it.

**The first Linux run, on 2026-11-04, took the route's second half and not
its first.** The hold landed in kaeru's fastboot rather than the bootrom, so
the run went fastboot, TWRP, boot-root and rooted 8349 in four steps and
1m 07s, with no libusb in it at all: writing TWRP 21 s, boot-root 12 s and the
first boot 26 s, each as quick as the Mac or quicker. So adb and fastboot
drive a donut on Linux, and **the bootrom half is still unrun there**. What
`cdc_acm` does to a bootrom libusb then wants is the open question, because
nothing here detaches a kernel driver, and that platform is also the only one
where the exploit's trigger goes out unprivileged.

That run is a second reading of the hold landing in fastboot on a donut
carrying kaeru, on another host, which is what separates it from a stock one:
the stock Echo gave the bootrom every try.

**Then the bootrom half ran on Linux and failed, which answers the open
question.** On 2026-11-04, from a donut restored to stock and held into its
bootrom, the run reached `waiting for the bootrom` and stopped:

```text
ERROR: the Echo Dot (3rd Generation)'s bootrom did not answer as one: [Errno
16] Resource busy. Nothing was written. Unplug the Echo Dot (3rd Generation).
```

`EBUSY` there is the kernel. Linux binds `cdc_acm` to the bootrom's CDC
interface, which is what gives it `/dev/ttyACM0`, and libusb cannot claim an
interface a kernel driver holds. macOS attaches its own CDC driver and hands
the endpoints over anyway, which is why three months of readings on one host
never saw this. So `open_bootrom` now calls `detached` first, which asks
whether a kernel driver holds the data interface and detaches it if so.
`NotImplementedError` means a platform that does not do this, which is every
platform but Linux, and a `USBError` from the detach itself becomes a refusal.
That refusal names its own error and no udev rules. A missing rule never
reaches the detach: pyusb opens the device to read its configuration, in
`endpoints`, and an access denial fails there first. libusb's Linux detach
also gives every errno but `ENODEV` and `EINVAL` as `LIBUSB_ERROR_OTHER`, which
pyusb passes on with no errno, so a busy interface or a bootrom gone from USB
is all a detach can report. udev commands there would send the user after
the wrong fault, as the serial port's `EBUSY` once did. Nothing was written
when it failed, because the handshake comes first.

The error that reached the user was correct and useless: `[Errno 16] Resource
busy` through the generic `did not answer as one`. A reading on a second
platform is the only thing that would have found it, and the fix is three
lines pyusb has had all along.

**With the interface detached, the handshake went through and the exploit did
not: the kernel refuses the trigger.** The run reached stage 1's ready pattern
and read nothing, answering `[Errno 5] Input/Output Error` from the transfer
itself, and `dmesg` named the reason:

```text
[1845275.920702] Did not find alt setting 204 for intf 0, config 1
```

204 is `0xCC`. Linux checks which interface a control transfer names before it
sends one, and `0xCC` is a table index rather than an interface, which is the
whole exploit: the bootrom indexes with it and returns into the payload. So
the kernel fails the transfer with `EIO` and the Echo never sees it. Two
readings say the Echo never saw it: that warning appears once per attempt with
no disconnect or re-enumeration beside it, and `lsusb` still lists
`0e8d:0003` afterwards, so the bootrom stayed in USBDL mode. macOS validates
nothing of the kind, which is why the same four steps work there.

So on a platform that does not elevate, the trigger sends the proven form
first and, where the host refuses it, the same class request addressed to the
**device** instead of the interface, which the kernel does allow. The first
attempt costs nothing when it is refused, because nothing reaches the Echo.
**A Linux kernel will not send that transfer, and this is the reading that
proves it rather than infers it.** Three probes on 2026-11-04, on kernel
6.8.0-147, against a donut sitting in its bootrom:

| form | result | reached the Echo |
| --- | --- | --- |
| class to interface `0x00` or `0x01` | `LIBUSB_ERROR_PIPE` | yes, and stalled |
| class to interface `0x02`, `0x40`, `0xCC` | `LIBUSB_ERROR_IO` | no |
| vendor to interface `0xCC` | `EPIPE` | yes, and stalled |
| class to device `0xCC` | `EPIPE` | yes, and stalled |

The same request sent straight at usbfs, bypassing libusb and pyusb, answers
**`EINVAL`** for `class/interface 0xCC` and `EPIPE` for the vendor form. That
is `check_ctrlrecip`: it returns early for a vendor request, and for a class
request it calls `checkintf`, which refuses an interface the kernel has no
record of. `0xCC` is 204, and the only interfaces are 0 and 1. **Being out of
bounds is the exploit** — the bootrom indexes a table with that value and
returns into the payload — so no index a kernel would send can replace it, and
the forms a kernel does send are the ones the bootrom stalls.

The warning `Did not find alt setting 204 for intf 0` is not the refusal and
was a red herring: it comes from pyusb's own `SETINTERFACE` ioctl, and sending
through libusb directly produces the same `EIO` with no such line.

mtkclient reaches the same wall, which is worth knowing before anyone tries
again: its trigger is `ctrl_transfer(0xA1, 0, 0, self.var1, 0)` with `var1`
brute-forced per SoC, and on Linux only a `var1` naming a real interface
leaves the host.

So, with that attack alone, **firebreak unlocked a donut from macOS only**.
That is a limit of the attack, and **not of the Echo**, which is the part the
first write-up of this got wrong.

**The kit reaches the same bootrom with requests a kernel will send, which is
why kamakiri is Linux tooling.** Read out of `modules/load_payload.py` in
kamakiri-donut v1.0.0:

```python
linecode = ctrl_transfer(0xA1, 0x21, 0, 0, 7)  # GET_LINE_CODING, interface 0
ctrl_transfer(0x21, 0x20, 0, 0, linecode + pointer)  # SET_LINE_CODING, 11 bytes not 7
ctrl_transfer(0x80, 0x06, 0x0200, 0, 9)  # GET_DESCRIPTOR, the device
```

Every recipient there is real: interface 0 exists and the device always does.
The overflow is in the **data stage** of a legitimate `SET_LINE_CODING`, which
overwrites a pointer the bootrom then walks when it answers a plain descriptor
read, and command `0xDA` carries the reads and writes. Nothing is out of
bounds in a `wIndex`, so `check_ctrlrecip` has nothing to refuse. The kit also
ships a ModemManager check, which is a Linux concern and nothing else's.

**The kit's attack runs on Linux, read on 2026-11-04, and that settles it.**
Its own `read` path was run on kernel 6.8.0-147 against a donut held into a
fresh bootrom, with `cdc_acm` detached first:

```text
[12:42:45.977818] Let's rock
[12:42:45.993346] Waiting for stage 1 to come online...
[12:42:46.021512] Party time
[12:42:46.030079] All good
[12:42:46.976838] Dump misc (1024 blocks at block 51200) to /tmp/misc.bin
[1024 / 1024] 100.0% at 0.43 MB/s
```

Three seconds from handshake to stage 2, then 512 KB of `misc` read off the
eMMC at 0.43 MB/s, and nothing written. **So a donut's bootrom is exploitable
on Linux**, and what was macOS-only is mtkclient's attack.

That also corrects the note above it. The kit's loader does not simply fail:
it failed on macOS, which is where every donut reading before that day was
taken, and macOS is where `SET_LINE_CODING` goes to the CDC interface Apple's
driver owns. The two attacks fail on opposite platforms, each needing what the
other host will not give, which is why one tool carrying both is the thing
worth building.

**firebreak carries both now, chosen by host, and the Linux unlock has run.**
macOS keeps mtkclient's trigger. Every other host takes the kit's sequence
step for step: one `SET_LINE_CODING` at 115200 baud, a `GET_LINE_CODING`, and
then three `0xDA` accesses, to read the send pointer, to write stage 1 at
`0x100A00`, and to point the send routine at it. Before each access the kit
sends a `0xDA` read of one byte and a word read at `0x10007050`, and then the
six pointer walks. The kit ignores any error from that first pair, so
firebreak ignores it too. Off macOS, the open also detaches `cdc_acm` from
interface 0, as the kit does. On 2026-11-04, on kernel 6.8.0-147, an
unprivileged run went from the bootrom to rooted Fire OS 6 8349 in 13 steps
and 3m 22s, with no `sudo`. The same day a Linux restore took that Echo to
stock 8349 in 16 steps and 5m 31s, and a Linux unlock took it from genuinely
stock and locked to rooted again in 12 steps and 3m 07s. Both unlocks asked
for the power cycle after boot-root. Windows also takes the kit's path, as
below.

**macOS detaches nothing.** The detach above was never run on macOS, and the
first macOS unlock after it stopped at `waiting for the bootrom`:

```text
ERROR: the kernel holds the interface libusb needs to reach the bootrom, and
firebreak cannot take it: [Errno 13] Access denied (insufficient permissions).
```

libusb 1.0.30 does answer a driver query on macOS, so `NotImplementedError`
did not cover it. Unprivileged, it answers `EACCES` on both interfaces, as
[the libusb readings](measurements.md#what-libusb-can-do-on-macos) found, and
the data interface carries the payload protocol all the same. So only a host
that takes the kit's path asks about a kernel driver. With that change, a
macOS unlock on 2026-11-04 took the Echo from stock 8349 to rooted 8349 in 13
steps and 5m 44s through mtkclient's trigger. It asked for the power cycle
after boot-root as well, and the wait for it holds most of that time.

**Windows reaches the bootrom through UsbDk.** Windows libusb cannot open a
device that a kernel driver holds, and MediaTek's serial driver, the
`cdc-acm.inf` the README installs, holds the bootrom
there, which is what gives it a COM port. UsbDk, a filter driver, detours the
device from that driver for as long as libusb holds it, as the `cdc_acm`
detach does on Linux. The kit turns it on with libusb's
`LIBUSB_OPTION_USE_USBDK`, and mtkclient falls back to it on `Access denied`,
so on Windows `found` asks pyusb's libusb backend for the same option.
mtkclient's code notes that UsbDk's enumeration broke on Windows build 26200,
and this was read on 22631 only. Through UsbDk the bootrom reports no active
configuration, so the first request failed with `Configuration not set`; on
Windows the open sets one and reads it again, as mtkclient does. The COM port
stays, so a run that has not named the Echo reads the hardware code over it
before libusb takes the device.

On 2026-11-05, on Windows 11 22631 with UsbDk 1.0.22 and libusb 1.0.30, a
donut went from stock 8349 to rooted 8349 in 13 steps. The run named it from
its bootrom over the COM port, and the bootrom half, from the hold to kaeru's
fastboot, took 35 s, with the TEE and the bootloader skipped as on the other
hosts. It asked for the power cycle after boot-root too. One hold before it
passed through the bootrom to the preloader within a second, which reads as
the button let go too soon, and the next hold, kept for 10 seconds, stayed.

The README installs UsbDk with `Start-Process msiexec -Wait`. A bare
`msiexec` returns to PowerShell at once and installs in the background.
Measured on nether on 2026-11-06: a bare `msiexec /i UsbDk.msi /qn` returned in
0.02 s with no UsbDk service, and the service ran only after about 30 s. With
`-Wait` the prompt came back after 31 s with the service already running. A
donut run started in that gap would meet libusb with no UsbDk, and a
`Remove-Item` of the installer in that gap would delete it in mid-install.

The dump paid for itself twice. `misc`'s command field is all zeros, which is
the self-clearing the fastboot route relies on, and `0x360` reads
`00 41 42 42 01 00 8f 00` on an Echo freshly restored to stock: the same bytes
as the rooted reading, so the restore leaves that block alone as intended and
whatever zeroed slot a did it during the `--factory-reset` unlock rather than
the restore.

**`--factory-reset` has run too, on 2026-11-04: 14 steps in 7m 14s**, from a
donut genuinely stock and locked to rooted 8349 with an erased `/data`, and
that was the last unrun donut path. The wipe took a second, each OTA install
156 s and 168 s against a 135 s estimate, boot-root 8 s, and the first boot
24 s with no power cycle asked for.

**The slot question is settled by that run: a TWRP install of an A/B OTA does
flip the active slot by itself, as the general section says.** The run reads
`bcbtool get_active` before and after each install and stops unless it
changed, so two installs finishing is the proof, and no `bcbtool set_active`
is needed on a donut either.

Three readings agree on where it landed, and the third is worth more than the
other two. `ro.boot.slot_suffix` is `_b` and `/proc/cmdline` carries
`androidboot.slot_suffix=_b`, which say only which slot this boot used. The
stored state that picks the next one is `bootloader_control` at `0x360` of
`misc`, read from the rooted Echo as `00 41 42 42 01 00 8f 00`: one metadata
byte per slot, where `0x8f` is priority 15 with a successful boot and zero
tries, and `0x00` is priority 0, which is a slot marked unbootable.

**So slot a holds 8349 and cannot be booted, which is how Amazon leaves an
Echo.** Every biscuit and radar backup that holds the block reads the
inactive slot at priority 0; one biscuit's `misc` is all zeros.
Two radars read on 2026-10-21 show `8f 00`: one at stock 6436 before any
`firebreak stock`, one on Fire OS 5.5.5.1 just after its first unlock. A donut
freshly restored to stock reads `00 8f`, as above. The `8e 8f` this donut held
on 2026-11-03, with both slots bootable, is the exception. It most likely came
from the 2026-11-02 dump of this one Echo, which its 11-08 backup carried.
Neither radar was read straight from the factory, and nothing measured says
which step of an install sets the old slot to 0. No Echo here has a fallback
slot, and it is not known whether these LKs would fall back to one, so the run
leaves the stock pattern alone.

**A `--factory-reset` on 2026-11-08 stopped at the second slot,** because
the `adb reboot recovery` between the installs started the new Fire OS, as
below. A `--factory-reset` now asks for fastboot through `misc` there
instead. Measured on 2026-11-10 from TWRP: 6 steps in 6 min 11 s, with kaeru's
fastboot up 8 seconds after the request and `fastboot oem reboot-recovery`
taken at once, to rooted 8349. `misc` read `00 41 42 42 01 00 8f 00` after
it, slot a at priority 0 as on 2026-11-04, where it read priority 14 before:
the stock pattern again.

That run also found the gap in naming a donut. An Echo already sitting in its
bootrom when the run starts is read by `probe` first, which sees the CDC serial
port, reads `Generic CDC` as the USB product, cannot reach a bootloader in
flash, and stops: `firebreak cannot tell which Echo this is`. The hardware code
settles it one step later, in `bootrom_device`, which such a run never reaches.
Unplugging and starting again works, because then the bootrom wait comes first.
The bootrom this met could not have answered anyway, having spent its handshake
on the run before, so what a fresh one does in `probe` is untried.

**A donut is named by the hardware code its bootrom reports, inside the one
handshake that bootrom gives.** `fireos6` names three devices, so something has
to say which. Reading the bootloader out of flash cannot: that goes through
amonet's serial payload, which a donut's bootrom does not answer. So
`bootrom_client` reads `0xFD` as soon as the handshake lands, `reached` raises
`NotAmonetError` when the code names another family, and `bootrom_device`
catches that and returns the device instead of a payload. The code separates
donut from the rest and nothing more: a biscuit and a radar are both `0x8163`,
and their bootloader in flash still tells them apart.

**So amonet's archive waits for the code.** `reached` fetched it before the
handshake, which on 2026-11-04 cost a Linux run 74 MB to name a donut that
never uses it. An Echo the run does not yet know now fetches it only once the
code says the chip is amonet's. The bootrom's watchdog would take it about 40
seconds after power-on, so the run writes the watchdog off first, the same
write `exploit` makes, and then fetches. Two runs still fetch first: one that
knows an amonet device and one that holds a short, because there the operator
waits on the test point, and a download in that window is time they hold it.
A run that erases boot0 knows its device, so it still has the payload before
the erase. A fetch or a watchdog write that fails there says the Echo waits in
its bootrom with nothing written, and closes the port. That an amonet bootrom
holds its session through a download with the watchdog off is not yet
measured: no biscuit or radar has met this path, and the donut runs that
prompted it leave before it.

The donut half is measured. On 2026-11-05, on Windows 11, a stock donut that
the host could not see was held into its bootrom while `firebreak stock` waited
to be told which Echo it was. The run read the hardware code over the
bootrom's COM port, named it an Echo Dot (3rd Generation), and went on with
no download line, and the cache still held no `amonet-biscuit-v2.0.1.zip`
afterwards. That cache was a biscuit's, without the archive, which is the case
that cost 74 MB on Linux. A later unlock on the same host named the donut the
same way and went on through the bootrom.

**A crumpet reports the same code, so only its flash tells it apart.** The
Echo Dot (3rd Generation) Refresh, model C78MP8 and codename crumpet, is sold
under the same name as donut. A user's report in echo-dot-assist issue 135
read its bootrom: hardware code `0x8167`, sub code `0x8a00`, hardware version
`0xcb00` and target config `0xe5`, each the value read here from a donut. So
firebreak names a crumpet a donut and starts kamakiri on it. The kit's exploit
runs there too. What fails is the first read: a crumpet keeps its firmware on
512 MB of SLC NAND and has no eMMC, and the kit's payload speaks only eMMC.
The same report read 0 of 512 bytes with the kit's own stage 2, and a
firebreak run on 2026-12-01 read 0 of 32768 at the IDME check, which comes
before any write. A donut has never returned an empty read there, so an empty
one names the crumpet, says firebreak does not unlock it, and points at the
label, where a donut says D9N29T. A read cut short after some bytes keeps the
old message, because that is a link fault rather than a missing eMMC. A donut
whose payload stalls before its first byte would read the same way, which is
why the message says most likely and asks for the label.

**The one handshake is the whole design, and the first attempt got it wrong.**
A bootrom answers one handshake per power-on, measured over both transports:
afterwards `0xa0` draws no `0x5f` until the Echo is replugged, which is what
`usbdl`'s message has always said. A probe that handshook the device just to
look at it was written first and taken out on 2026-11-03, because it spent the
handshake amonet's route needs and left that route facing a bootrom which
answers nothing. Nothing reorders around it: the state is in the bootrom, not
in a transport. So identification sits inside the session that goes on to
drive the device, and `kamakiri_step` reuses that handshake rather than asking
for another, which is why it reads `SESSION.hardware_code` before deciding to
send `0xa0`.

Two cheaper ways were measured and both are closed. The USB descriptors are
identical on a donut and a biscuit, down to there being no string descriptors
on either. And `0xFD` before the handshake answers a single `0xfe`.

What makes this work on a donut is that the handshake crosses transports. Named
over the serial port, a donut is then exploited over libusb on the same
power-on with no second handshake: measured on 2026-11-03, where
`disable_watchdog` and a second word write both went through after a serial
handshake alone. The serial port carries `0xFD` on a donut as well as libusb
does, so identification needs no libusb and no new driver on any platform.
The readings are in
[measurements.md](measurements.md#what-a-bootrom-gives-you-before-it-is-exploited).

It is the first unlock that is not amonet's, and the first that pyserial cannot
carry. Two separate reasons say so, and either alone would be enough. Its
payload is set running by a USB control transfer, which a serial port does not
send. And a donut's bootrom does not answer a plain word write through macOS's
CDC driver at all, where it answers the same write over the bulk endpoints. So
`firebreak/mediatek/libusb.py` is not a convenience: nothing else reaches that
device. The readings behind both, and why macOS needs root for the control
transfers alone, are in
[measurements.md](measurements.md#what-libusb-can-do-on-macos) and
[measurements.md](measurements.md#an-echo-dot-3rd-generation-in-its-bootrom).

`firebreak/mediatek/kamakiri.py` carries two attacks on the same bootrom, and
the host picks one. Off macOS it is the kit's own loader, which overflows
`SET_LINE_CODING` and then walks a pointer with command `0xDA`. That attack
fails on macOS, where Apple's CDC driver owns interface 0, and the
[donut section](#echo-dot-3rd-generation) has both readings. On macOS it is
mtkclient's, in four steps: one word to the watchdog's `0x50`, holding the
payload's load address **byte-reversed**; fifteen reads below that word, each
starting one word higher and ending on it; command `0xE0` with a length, which
answers whether the bootrom kept room and then takes the bytes; and a single
control transfer, `0xA1` with `wIndex` `0xCC`, which returns into the payload.

Two details of that last transfer are not free choices. `0xCC` is this chip's
value, not a general one, and `0x8167` is the only MediaTek part firebreak
sends it to. And because `0xA1` names an interface, pyusb tries to claim
interface `0xCC`, which does not exist; the claim has to be suppressed, so
`trigger` opens a handle of its own, blanks the claim on it, and throws it
away. The transfer itself raises once the payload is running, which is why the
error is swallowed rather than reported.

The join held: the exploit is mtkclient's and the payload is the kit's, and
sending the kit's stage1 through `0xE0` brings it up. Both expect the same
`0xa1a2a3a4` when a payload is ready, and that is why.

Four more readings came off that run:

- The ladder's first read answers status `0x0003`, where every other read this
  project sends answers `0x0000`. It reads below the word it just wrote, so it
  reaches addresses the bootrom objects to on purpose, and the data still comes.
  `read_words` takes `strict=False` for it, and refuses anything past `0xff`.
- One watchdog disable value does for every Echo here. mtkclient writes
  `0x22000064` to a watchdog at `0x10007000` where this project writes
  `0x22000000`, and the unlock run used mtkclient's. Afterwards, on a donut
  restored to stock, `disable_watchdog` was sent on its own and the exploit
  came up and read the eMMC correctly, so the difference in the other mode
  bits does not matter and nothing needs a value of its own.
- A payload reboot leaves libusb holding a device that has left the bus, and
  pyusb's teardown then blocks releasing its interface. The process cannot be
  interrupted, because the block is inside a C call, so it looks busy after all
  its work is done. `Usb.close` suppresses `USBError`, which does not help: a
  device that has gone does not raise, it hangs. The route has to drop the
  handle deliberately.
- `FACTFACT`, sent to the preloader when it offers its ready byte `Y`, is the
  persistent way back to fastboot, and `FACTORYM` the way to recovery. That is
  what the kit's `boot-fastboot.sh` does, and it is nothing to do with `misc`.
  The udev rules here cover `0e8d:0003` but not the preloader's `0e8d:2000`, so
  that route would be denied on Linux as the rules stand.

Nor is the engine a way around the exploit. A donut refuses writes to the
GCPU's own registers, where a Dot allows them, so the range-check defeat in
`Unlock: amonet v2` cannot bootstrap this device and a second payload client
alone would never have been enough.

Its payload is two stages, and the second is the surprise: stage1 is only a
loader, taking `0x4000` to place stage2 and `0x4001` to jump to it, and stage2
then speaks the protocol this project already sends, down to the commands
`firebreak/mediatek/payloads/amonet/biscuit_v2_0_0.py` added. So
`firebreak/mediatek/payloads/kamakiri/donut_v1_0_0.py` is close to a copy of
that client, with two differences. It pins two hashes rather than one, stage1's
and stage2's. And it does not flush a read, where biscuit's client reads four
bytes of the payload's own memory after every read to push the pipe along,
because the kit reads straight back and never flushes.

The `recovery` target works over fastboot even though a donut has no such
partition: `getvar partition-size:recovery` comes back empty, `fastboot flash
recovery` warns `recovery partition size: 0` and then reports OKAY, and the
TWRP it wrote started. kaeru's fastboot maps the name onto something real,
and `swdl` at 32 MiB is the only partition the 19 MiB image fits. So a
`FastbootFlash` step is resolved without the partition table: where a
`Write` to a name the table lacks stops the run, this one carries its image
and its name and lets fastboot place it. A table that does hold the name is
still read, because a TWRP run writes that partition itself with `dd`.

**`firebreak fastboot` reaches a donut by writing `bootonce-bootloader` into
`misc`, not by asking adb for a bootloader reboot.** `adb reboot bootloader`,
which every other device here takes, does nothing on a donut: on 2026-11-03 a
run of it looped three times, each try rebooting and coming back in the system
again, and `misc` was still byte-identical to the stock backup afterwards. So
Amazon's Android on this device never writes the bootloader control block, and
nothing downstream of it ever sees the request.

**From rooted Fire OS, `adb reboot recovery` does not reliably reach a
donut's TWRP.** It did in 19 to 24 seconds on 2026-11-03, 11-10 and 11-11,
then on 2026-11-11 started Fire OS three times in a row. So from rooted Fire
OS, `twrp` and the route's stage write `boot-recovery`, which kaeru also
holds, over `misc`'s first 32 bytes and send a plain `adb reboot`. Measured
on 2026-11-11 by hand: TWRP in 17 to 20 seconds, 7 of 7, on 8349 and 1895,
with the field cleared after; one took 77 seconds. Through firebreak the
same day, from rooted 1895 and 8349: `twrp` reached TWRP in 19 seconds, and
the stage in front of a `--factory-reset` and of a `restore` in 19 and 21.
**From TWRP it did not, once:** on 2026-11-08, between the two slot
installs of an `unlock fireos6 --factory-reset`, it started the new Fire OS,
and the run waited for a TWRP that never came. Whether that happens every time
from TWRP is not read. So the second slot's install takes a donut to fastboot
through `misc`, below, and starts its TWRP from there with `fastboot oem
reboot-recovery`, then `fastboot reboot-recovery`, which kaeru answers.

kaeru does read that block. It holds `bootonce-bootloader`, `boot-recovery`
and `%s: Bootloader command pending.`, so `Device.fastboot_command` carries the
command and `twrp.ask_fastboot` writes it over the first 32 bytes of `misc`,
keeping the rest of the sector, before a plain `adb reboot`. Measured the same
day, from rooted Fire OS 6: the Echo came up in kaeru's fastboot in 11 seconds,
reading `unlock_status: true`, with no gesture and no bootrom. From TWRP
3.7.0_9-0 the same run took 9 seconds. The command
clears itself, which is what makes this safe to leave in a device file rather
than undo afterwards: after the next boot `misc` hashed the same as it did
before the write, so an Echo cannot be left looping into fastboot.

That fastboot answers more than a stock one. `current-slot` is `b` and
`slot-count` is `2`, where a stock donut's fastboot answers no slot variable at
all, so the active slot can be read without a recovery and `bcbtool`.

**donut's `stock` target runs the same restore every other device does, with
two differences and one caveat.** Its OTA carries the whole set the restore
needs, measured by `survey` on 8349: boot, system, lk, tee1, tee2 and
preloader. That the images are the right ones is not an assumption either: the
OTA's system image has the sha256 this Echo's own `system_b` was read with
while stock, `e393504d…`, and its boot image the one recorded for 8349. The
table needs no surgery, because a donut is never repartitioned: its own table
is already the stock one, 16 partitions, and `stock_gpt` rebuilds it unchanged.
Its TWRP answers everything the restore checks, read on 2026-11-03:
`ro.product.device` is `donut`, `sgdisk`, `mke2fs`, `blockdev` and `md5sum`
are all there, and `sgdisk --verify` finds no problem.

The two differences are `misc`, which is left alone, and the ending, which is
the firmware rather than fastboot. Both are above, under the stock target.

**It has run three times: 15 steps in 5m 02s from TWRP on 2026-11-03, 16
steps in 5m 26s from rooted Fire OS on 2026-11-04, and 15 steps in 5m 32s from
TWRP on Linux the same day**, the extra step in the middle one being the reboot
into TWRP, 19 s of it. All three ended in stock 8349. The first was read as adb
answering `unauthorized` rather than `device`, which is a boot image without
boot-root's adbd; the others were read as stock 24 s and 26 s after the last
write.

The Linux run is the restore's first reading off another host, and it moves
nothing: the two system writes took 124 s and 123 s against 123 s and 124 s on
the Mac, the same five steps skipped, and `tee1` and the preloader wrote in
their usual second. So the restore is host-independent as far as two hosts can
say.

The same five steps came back as skips on every run, because a restore writes
what is already there only when it differs, and this Echo's `lk_a`, `lk_b`,
`tee2` and both copies of the table already held stock bytes: the kit writes
this donut's own stock LK, and the unlock leaves the table alone. `tee1` is
the one that always writes, because that is where the unlock's TEE payload
goes. The two system images took 123 to 125 seconds each and everything else
was seconds, so the whole restore is the two system writes and little else.

Three defects turned up in that first run, none of which the tests or the
lint could have caught, and each is worth knowing because the shape recurs:
the route dispatched on the device rather than the target, so `stock` on a
donut ran the unlock and rooted it again; the OTA extractor asked for a `tee`
partition where a donut's OTA names them `tee1` and `tee2`, which `survey`
already knew and the extractor did not; and a cached donut preloader made four
MT8163 engine tests fail, because they glob every preloader in the cache.

Three things in the plan are this project's choice rather than the kit's:

- The kit zeroes the RPMB. The plan does not, because this unlock writes no
  older firmware than the device already runs. A donut's two preloaders, the
  stock one read off the device and the kit's, carry identical GFH blocks but
  for `m_file_len`, version block `0x0001` included; its two TEE images share
  an identical first `0xd804` bytes, Amazon header and all. Nothing here moves
  an anti-rollback counter, so nothing needs the counter cleared. That matters
  beyond a saved step: zeroing the RPMB is the one part of the kit's order that
  a backup cannot undo, and leaving it out makes the whole unlock reversible.

- The kit sets the fastboot flag with a command of its payload's, `0x6000`,
  and the plan sends that same command. `ForceFastboot`, which writes
  `FASTBOOT_PLEASE\0` over the first 16 bytes of `misc` as biscuit's and
  crown's chains do, was tried here first and is wrong: `0x6000` left all
  512 KB of `misc` byte-identical to a backup, so the flag it sets is not in
  flash and does not outlive a power cycle. The command therefore has to come
  in the same payload session as the reboot, which is the order the kit uses,
  with five seconds after it for the eMMC to settle.
- The kit resets the bootloader control block, but the plan does not.
  `ResetBcb` writes `\0ABB\x01\x8f\0` at `0x360` of `misc`, and on a donut
  that offset holds A/B slot metadata, read as `\0ABB\x01\x8e\x8f\0`, so
  the step would change two bytes of slot state for no measured reason. That
  offset is in `misc`'s second sector, which is why `ask_fastboot` writes the
  first sector alone and leaves the slot state where it is.
- The kit clears boot0's header first, so that a run which stalls can reach the
  bootrom without shorting. The plan does not, because a donut reaches its
  bootrom by holding its action button, and boot0 read back its `EMMC_BOOT`
  header untouched after the whole run. The hold has to start before the cable
  does, and last until the run says the bootrom answered and to let go. The
  run says so as soon as the bootrom answers, because the step's ✅ alone left
  a user holding on, unsure. On 2026-11-03 the
  same gesture on a donut carrying kaeru reached the bootrom some tries and
  fastboot others, so the preloader takes the button when the bootrom has
  already passed it on. Letting go early boots the Fire OS. No short was
  needed either way.
- After it says to let go, the run turns the bootrom's watchdog off and waits
  5 seconds before it starts the payload, so that the button is up while the
  payload reads the eMMC. On an Echo Input on 2026-12-04, with the same
  bootrom and the same stage 2, a read of block 0 failed 5 s into the payload
  while the button was still held. With the button let go first, 40 reads of
  block 0 passed. That Input's eMMC later proved worn out, so the reading is
  from one failing unit. The donut had never shown that failure, and its
  plan pays the same 5 seconds. On 2026-12-19 a rooted donut with adb off
  ran `twrp` with the wait: the payload started 8 s after the bootrom
  answered, every write was skipped, and TWRP came 1 min 15 s into the run.
- A `twrp`, `backup` or `restore` run asks whether to unlock in that same
  step, after the wait, not before the hold. The question once came first,
  because a bootrom answers for only about 40 seconds before its watchdog
  restarts it, and a slow answer would have lost the hold. With the watchdog
  off, the answer can wait. Measured on a rooted donut with adb off on
  2026-12-19: the bootrom answered 13 s into `twrp`, the answer came about
  a minute after the question, and the payload then started in 2 s, every
  write was skipped, and TWRP came 2 min 14 s into the run. A `no` there
  closes the port
  and says the Echo waits in its bootrom until it is unplugged. A run with no
  terminal and no `--force` therefore stops only after the hold.
- A plan that clears boot0's header leaves the Echo with nothing but its
  bootrom until the chain is written back. So while such a plan runs, the
  run records that boot0 is erased, and a payload that drops partway gets
  the messages for an erased boot0, not the usual wait for USB. The donut's
  plan does not clear it, so its messages are unchanged.

What is missing, and would stop a run driven from the command line, is the
privileged call. On macOS libusb hands an unprivileged process the bootrom's
bulk endpoints but not endpoint 0, and the exploit's trigger is the one thing
that needs endpoint 0: a single `ctrl_transfer`. Everything else in the run,
the handshake, the reads and writes, the payload upload and the whole eMMC
protocol, went through unprivileged. firebreak refuses to run as root, because
its downloads would belong to root, so the trigger has to go out through a
privileged child that does only that. Linux needs none of this, as the udev
rules already cover `0e8d:0003`.

**That password has to be asked for before the button is, not after.** The
check sat at the head of `kamakiri_step`, which runs once the Echo is already
on its way to the bootrom, so on 2026-11-04 the prompt arrived while the
action button was being held: the hold was let go to type the password, the
preloader took the button, and the Echo booted the Fire OS instead. The sudo
check is now `authorized`, and `password_first` calls it just before the
gesture is printed, before anything is unplugged. It is `sudo -v`, so the
call inside the step costs nothing when the route has already made it, and a
refusal still stops the run before a write.

**And it says why, naming the Echo.** The first move of that check printed
nothing at all: a bare `Password:` arrived with no sentence before it, because
the prompt sat inside the call that built the guidance rather than before it,
and `say` prints what that call returns. A password asked for by a program
that has said nothing is a password worth refusing, and the one thing the user
could not tell from it was whether firebreak had worked out which Echo this
is. It had: a stock-booted donut publishes `AEODN` as its USB product string,
which `named_device` reads before the route starts, so the target is settled
before anything privileged is asked for. The sentence now says that, by naming
the device, and says what the call is for and that nothing is written yet. The
note is skipped where `ELEVATES` is false, because Linux is covered by the
udev rules and is never asked. A blank line goes either side of the prompt,
because sudo writes `Password:` to the terminal itself and nothing else would
separate it from the text around it.

**A run that starts at the bootrom gets the sentence from the step.**
`password_first` runs only where the route asks for a gesture, so a run that
found the Echo already in its bootrom, as after a restore that stopped with
boot0 cleared, reached `kamakiri_step` with nothing said. On 2026-11-07 that
run printed a bare `Password:` mid-run, and it was stopped there with Ctrl-C,
which sudo reports as `a password is required`. So `authorized` says why
itself, unless `password_first` already has or `sudo -n -v` shows the
credentials are still cached, so a prompt never arrives alone. It also writes
the blank lines around the prompt, so every prompt gets them. The second call,
after the bootrom answers, counts as explained: the button is held by then,
and only an unlock that waited past sudo's 5-minute cache prompts there.

**What a guided unlock prints was read back from a run and cut.** Four lines
went, each for a reason worth keeping:

- The gesture's closing sentence, which named what a mistimed hold reaches and
  how to recover. It is true, but it is advice for a failure the run reports
  by itself, and it sat between the user and the one instruction that matters.
- Its opening clause, `This Echo needs no short`, which answered a question
  nobody in an unlock had asked. It earned its place in one caller only:
  `ask_for_short` leads with `Short the Echo's test point and plug it in` and
  appends the gesture, so for a donut the clause was the correction. That
  caller is amonet's, and a donut cannot use it — its bootrom does not answer
  that payload, which is why `firebreak bootrom` refuses the device outright.
  `firebreak short` asked for a test point on a donut all the same, and the
  simulator found where that ends: on a bootrom a run had already spent, the
  second run asked again and then failed on the handshake. So `short` now
  refuses a device in `KAMAKIRI_UNLOCKS` at its first line, before it asks
  for anything, and names `firebreak unlock fireos6`. `bootrom` does the same
  for such a device already in its bootrom; from any other state its
  `chainable` refusal comes first. An Echo the run cannot name meets the
  refusal one step later only on a fresh bootrom, from its hardware code. On
  a bootrom whose handshake is spent, nothing can name it, and the run fails
  on the handshake.
- The whole wait line for a device in `KAMAKIRI_UNLOCKS`. It said to keep
  holding, which the gesture had just said, and the progress line `waiting for
  the bootrom` appears directly below it. `waiting_line` returns an empty
  string there and the route prints nothing, where amonet's devices keep
  theirs: it names the ring colors, which is a reading nothing else carries.
- `This Echo is in amonet's fastboot` on an Echo whose fastboot is not
  amonet's. `exploit_name` reads `kamakiri` for a device in `KAMAKIRI_UNLOCKS`
  and `amonet` for the rest, matching the step label beside it. The fastboot
  itself is kaeru's, the LK inside the kamakiri kit, but the kit is the name
  that holds if another device joins that unlock.
- That same line mid-run. It is the announcement of a state the run has
  arrived in, and it reads as news only when the run starts there, so it is
  now printed on an empty `done` alone. The run that put the Echo in that
  fastboot has a step line for it already.

**A state's name in what a run prints says stock or unlocked, never which
exploit wrote the bootloader.** Nothing in this project branches on that: it
routes on `FASTBOOTS`, `LOCKED_FASTBOOTS` and `TWRPS`. `states.shown` renders a
locked fastboot as `stock fastboot`, any other as `unlocked fastboot`, every
recovery as `TWRP`, which is the command's own name and what every one of those
states holds, the booted state every unlocked device shares as `rooted Fire OS
6`, and everything else by its own name. The step that starts a
recovery from a fastboot says `restarting into TWRP` for the same reason,
because it waits for a state in `TWRPS` and refuses anything else, and
`restarting into recovery` stays where a run reboots a Fire OS that may hold
Amazon's recovery rather than this project's. `--verbose` prints the values
themselves, because they are what the code reasons about. The states every
unlocked device shares are `unlocked-booted`, `unlocked-fastboot` and
`unlocked-twrp`. The Fire OS 5 states and `amonet-twrp-boot-moved` keep
amonet's name, because they are amonet v1.1.0's own chain and layout.

**A refusal for a device with no bootrom chain comes before the reboot
now.** `firebreak bootrom` on a rooted
donut restarted it into TWRP, 19 seconds, and refused from there: the check
is `chainable`, which the entry called once it had walked the Echo to a state
it could clear boot0 from. Nothing in the check needs that state. The entry
names the device at its first line, so the check runs there instead, as soon
as the state is read and before anything is asked of the Echo. It is skipped
where the device is unknown, which is the case the walk exists for: an Echo
that names itself only in a fastboot or a recovery still has to be taken to
one, and `chainable` then refuses as it always did.

**Two readings a review asked for, and what they changed.** A donut in stock
fastboot has no stage in `kamakiri_stages`, so a run that met one printed
nothing for ten minutes and then gave the generic timeout. When this was
written no stock donut had reached that state, so it was left unhandled until
a reading settled it. The readings further down did: a late hold reaches it,
and the run now prompts there.

The privileged call is the other. `sudo -v` caches for five minutes by
default, and the trigger comes after the button hold and whatever a run still
has to download, which can be longer. So `authorized` is called again once the
bootrom has answered, which is silent inside the window and, past it, prompts
between steps rather than over a spinner or mid-hold. And `endpoints` now
turns the `USBError` that libusb raises for a device it may see but not open
into a refusal: on Linux nothing elevates, so an `EACCES` there, which pyusb
gives for `LIBUSB_ERROR_ACCESS`, is the ordinary way a missing rule shows, and
it used to reach the user as a traceback. Only that one prints the rules and
the `sg plugdev` rerun that every other refused open prints; any other errno
names its own error. Off Linux the rules do not apply, and Windows names
UsbDk instead.

**A donut is asked for its bootrom, not for fastboot.** The two prompts that
guide an unlock named `fastboot_mode` and offered a green ring to wait for,
which is biscuit's route: there a stock Echo's unlock starts in its own
fastboot. A kamakiri unlock starts in the bootrom and never visits fastboot,
so both prompts now read `short_gesture` for any device in `KAMAKIRI_UNLOCKS`,
and the line they wait on names the bootrom and says to keep holding. The
color is left out because no reading on a donut says what its ring does
there.

A stock donut can land in fastboot from the hold. On 2026-11-04, from a donut
genuinely restored to stock and locked, repeated holds reached the bootrom and
gave no green ring and no fastboot. But on 2026-11-05, on Windows, a hold on a
donut just restored to stock 8349 gave a green ring, and fastboot answered
`unlock_status: false`, which is the stock LK and not kaeru's. The same day on
macOS, after another restore to 8349, a hold started a second or two after
the cable went in reached it on purpose: `unlock_status: false` and
`lk_build_desc 6f7225e-20230407_013816`, anti-rollback 0x0001 for PL, TEE and
LK. So a late hold lands there, and a hold from the moment the cable goes in
reaches the bootrom.

That fastboot is a dead end for the unlock: no route step starts from it,
because the unlock begins in the bootrom. The run used to treat it as handled,
print nothing, and fail after 10 minutes with "has been stock fastboot". Now a
donut in stock fastboot is a state the run waits in, like a stock Fire OS it
cannot act on, and with no deadline, because only a hold moves it on. Each
entry checks the Echo is the one the run is for, as a stage would, so a
biscuit in stock fastboot under `--device donut` is still refused. Each entry
then says the donut is in its stock fastboot and asks for the bootrom, with the
password asked first, once, as for every other prompt that leads to the hold.

Nothing from that stock fastboot reaches the bootrom without the hold. Read on
macOS on 2026-11-05, from stock 8349's LK `6f7225e-20230407_013816` and
preloader `9eb982d-20231103_081354`, with nothing held:

- `fastboot oem help`, and every `oem` command, answers
  `the command you input is restricted on locked hw`.
- `fastboot reboot-bootloader` answers `OKAY`. The preloader's `0e8d:2000`
  shows for about 2 seconds, then stock fastboot comes back.
- `fastboot reboot recovery` answers `OKAY`, and the preloader shows for about
  2 seconds. Then nothing is on USB, which is stock Fire OS with adb off: the
  donut boots normally, with no sign of a recovery.
- mtkclient's `crash`, `118a000` of 2026-10-26, catches that preloader window
  through `reboot-bootloader`. The preloader answers the handshake and names
  the chip, MT8167/MT8516/MT8362. Then it gives no status to the first
  register write, to the watchdog at `0x10007000`, so mtkclient stops before it
  tries any crash. A power cycle brings the donut back, as stock.

So a donut's stock preloader and LK give no more than biscuit's and radar's:

| | biscuit and radar | donut |
| --- | --- | --- |
| button at power-on | stock fastboot | the bootrom, held from the start; stock fastboot, held late |
| bootrom without the button | an erased boot0 or the test point | the same |
| stock fastboot | where the fastbrick unlocks it | a dead end: no fastbrick exists for this LK |
| `reboot-bootloader` there | back to stock fastboot | the same |
| preloader window on each boot | about 0.8 s, read on a radar | about 2 s |
| mtkclient into the bootrom | all four crashes come back as the preloader | no answer to a register write |
| locked `oem` commands | `restricted on locked hw` | the same |

What sets the donut apart is the button and the fastbrick. Its hold reaches the
bootrom, which its unlock needs, and its stock fastboot carries no unlock, so
the prompt above sends it back to the bootrom and never tries that fastboot.

`fastboot_mode` still describes the hold, because `firebreak fastboot` on a
stock-booted donut has no other way to offer: without root there is no adb
that can write `misc`.

`stock` on a donut with nothing to restore names `unlock`, not the amonet v2
and + button advice the general restore gives. A donut never runs amonet, and
its unlock starts from the bootrom whether it is stock or an earlier unlock
lost its root, so that one command covers both.

libusb itself is never bundled: it is a native library, so a run without it
fails on pyusb's own `NoBackendError`, which `firebreak/mediatek/libusb.py`
turns into a message naming `brew install libusb`.

### Echo Spot (1st Generation)

rook stays on Fire OS 5: no rook OTA is Fire OS 6. Its unlock is amonet-rook
v2.0.0, whose fastbrick firebreak sends as it sends biscuit's, and whose TWRP
the fastbrick leaves in `recovery`. rook declares no Fire OS 5 chain, so the
probe reads the amonet states for it, and its unlock target, `unlock fireos5`,
ends in rooted. Its `stock` target restores 5.5.6.9 by a route of its own,
below, because the Spot has no bootrom to fall back on.

Its root follows the Fire OS 6 routes rather than biscuit's Fire OS 5 one: no
Magisk, adb locked to the computer's key over USB and Wi-Fi, and the Echo's
setup kept unless `--factory-reset` asks for an erase.

#### Its install

- The target pins one build, 690918120, the newest Amazon offers, and its OTA
  from Amazon's CDN. Its MD5 is the one ftvdb records. A rook's boot image
  matches its `/system`, so the root boot comes from this OTA's `boot.img`,
  and the run reads `ro.build.version.number` from the Echo's `/system` first.
- The same build gets no `/system` write. An older build, or a `/system` that
  reads no build, gets this OTA's `/system` over it with `dd`, as biscuit's
  install writes 5.5.5.4's. Userdata stays, so the run asks first, as before a
  Fire OS 6 install over a rooted build. A newer build stops the run before
  any write: its `/system` does not match the pinned boot image.
- No lk, TEE or preloader is written. The OTA ships all three, and they are
  where the unlock lives.
- `/system` gets biscuit's patch: `init.fosflags.sh` adds adb whatever the FOS
  flags say and never takes it away, and `etc/hosts` sends the update hosts to
  127.0.0.1. rook's `init.fosflags.sh` has the same lines as biscuit's.
- The boot image carries the stock kernel and command line, so SELinux stays
  Enforcing. Its ramdisk takes four changes:
  - `sbin/adbd` is Amazon's, with one instruction changed: the `bl` to its
    FOS-flags root check becomes `mov w0, #1`. `adbd` then keeps root, and
    `init.rc` starts it with `--root_seclabel=u:r:su:s0`, so `adb shell` runs as
    uid 0 in `u:r:su:s0`. The call is found by the three instructions in front
    of it, and an `adbd` that holds no copy, or two, stops the run.
  - `default.prop` sets `ro.adb.secure=1`, `persist.sys.usb.config=adb` and
    `service.adb.tcp.port=5555`.
  - `/adb_keys` holds the computer's key.
  - With `--insecure-adb`, `ro.adb.secure=0` and no `/adb_keys`, so any
    computer gets in. A rooted Spot whose `ro.adb.secure` is not what the run
    asks for goes back to TWRP for this install. On the same build it patches
    `/system` again and writes the boot image, so userdata stays. A Spot on a
    build newer than the one firebreak roots is left as it is, since the
    install refuses that build. Not yet run on hardware.
  - The fstab loses `verify`.
- **The fstab has to lose `verify`.** rook's mounts `/system` with
  `wait,verify`. Measured on 2026-12-09: the first run wrote the patched
  `/system` with the fstab unchanged, and `/system` never mounted. adb
  answered, as `device`, with `exec '/system/bin/sh' failed` 11 s into the
  boot and still after 2 minutes, so the probe read no-system, as it should.
  The hand-built root of 2026-12-05 never touched `/system`, so it never met
  this.
- The updater, `com.amazon.device.software.ota`, stays visible on a Spot, and
  a Spot that an older run hid gets it back with `pm unhide`. The hosts file
  alone blocks updates, so the run first reads `/system/etc/hosts`, and
  shows the updater only where every update host points at 127.0.0.1. A
  rooted Spot can reach the goal without this run's `/system` write, rooted by
  hand for one, and it keeps the updater hidden.
- Setup's `forcedOta` step binds the updater's `OtaService` each time setup
  reaches it, and a hidden updater fails the bind. Setup then reads a network
  error and goes back to its Wi-Fi screen, so a Spot that was never set up
  could not finish. No marker is kept once the step passes: setup asks again
  on its next run, which can come long after the unlock, so the updater
  cannot be shown for setup and hidden again inside a run.
- Measured on 2026-12-10, on a Spot on rooted 690918120 that had never
  finished setup: with the updater hidden, setup logged `Failed to bind to the
  OTA service` and looped to Wi-Fi. Unhidden, with the hosts file unchanged,
  each check failed with `ECONNREFUSED` at `softwareupdates.amazon.com`, setup
  logged `No forced OTA is available for this device` and went on, and
  nothing was downloaded. The updater's code names that host for its check,
  and no other update host.
- Measured on 2026-12-09, from amonet-rook's TWRP, on a Spot on 690918120: 4
  steps, 46 s, from the build read to rooted. adb answered 11 s into the boot
  and the probe read rooted 30 s later. `adb shell` ran as uid 0 in
  `u:r:su:s0` with SELinux Enforcing, port 5555 gave this computer a root
  shell over Wi-Fi, and a new key was `unauthorized` over USB and Wi-Fi.
- Measured on 2026-12-09 with `--factory-reset`, from the same Spot rooted
  in Fire OS: 6 steps, 9 min 10 s. The run was named over adb, since this
  Fire OS gives `Alexa` on USB. TWRP came up in 21 s, the wipe took 4 s and
  the `/system` write 133 s. The first boot showed `Optimizing` on screen,
  and the probe read rooted 386 s after the reboot, inside the 600 s wait.
  Root adb, Enforcing and the key lock read as before.
- Measured on 2026-12-09 with a plain `unlock --force`, on a second Spot in
  stock fastboot, whose last OTA ran in March 2019 from 628539520's recovery: 7
  steps, 9 min 02 s. The first fastbrick send was refused and the second passed,
  13 s for the step, and TWRP came up 27 s later. The build read found an older
  build, so `/system` was written in 80 s without a wipe. The probe read rooted
  398 s after the reboot, so a first boot after that write takes as long as one
  after a wipe. The Spot kept its 3 saved Wi-Fi networks. Root adb, Enforcing,
  port 5555 and `ro.adb.secure=1` read as before.
- Measured on 2026-12-09 with `unlock --factory-reset --force`, twice, on that
  second Spot rooted in Fire OS: 6 steps each. TWRP came up in 21 s, the wipe
  took 3 s and `/system` 77 s and 78 s. The second run read rooted 366 s after
  the reboot. `adb shell` gave uid 0 from 30 s on, and `sys.boot_completed`
  stayed empty until then. The first run read rooted 902 s after the reboot, but
  this computer was in idle sleep, on battery, for 687 s of that. The run sent
  no probe while it slept, and read rooted 1 s after it woke. `time.monotonic`
  on macOS does not count sleep, so the 600 s wait did not end the run.

#### Its stock restore

- The target restores any of the 11 builds ftvdb lists, 5.5.6.9-9181 when
  none is named, which is the build the unlock pins. `firebreak stock` keys
  each by its Fire OS version, and a second build of one version by its
  `ro.build.lab126.build` as well, as biscuit's 5.5.0.3-1973 is keyed. So
  5.5.6.9 is 9165, the first of four, and 5.5.6.9-9181 is the last. The
  `/system` it writes comes from the named build's OTA, as the LK, TEE, boot
  image and preloader do.
- Every build was restored and unlocked from on one Spot on macOS, 2026-12-10
  and 11: `stock BUILD`, a boot to stock setup, the fastboot button gesture,
  then `unlock`. Each stock run took 2 to 3 minutes and ended in that build's
  fastboot, which reported the build's own LK. Each unlock ended rooted on
  690918120, the first boot after it taking about 6.5 minutes.
- The whole restore clears boot0 first and writes it last, so a stop in between
  resumes through the bootrom. Most Spots have no bootrom USB download mode, so
  on a Spot that same stop is a brick. The Spot's restore never clears boot0,
  and writes the preloader last, over the old one.
- amonet-rook's LK and TZ are 5.5.6.9's `lk.bin` and `tz.img`, byte for byte,
  so the preloader is the one bootloader that is not stock. The kit's is built
  2017-09-27; 5.5.6.9's is built 2022-11-16, the one a Spot held before the
  unlock.
- boot0 holds two pairs, each a 2 KiB `EMMC_BOOT` header with its `BRLYT` and a
  preloader copy. The header at 0x0 points to the copy at 0x1000, and the
  header at 0x800 points to the copy at 0x41000. The OTA writes them through
  `boot0hdr0`, `boot0img0`, `boot0hdr1` and `boot0img1`. Read from both Spots'
  backups: the kit writes both headers and the first copy only, so the first
  Spot's second copy still held the 2022 preloader. Other data starts at
  0xfb800, and the restore writes nothing past the second copy.
- Before the countdown, the run checks the OTA against that layout. Each header
  must be 2 KiB, begin `EMMC_BOOT`, and hold a `BRLYT` whose boot region starts
  at its copy's offset and holds the whole copy inside its 256 KiB slot. An OTA
  that fails any of these, or that lacks one of the three files, writes
  nothing. The boot image, LK and TEE must also fit their partitions.
- The restore writes the second pair first, copy then header, and reads each
  back, then the first pair the same way. So one whole pair is in place at
  every moment. Whether this bootrom falls back to the second pair is not
  measured. If it does not, the only writes a stop can brick on are the first
  pair's, 140,800 bytes with its header. Each copy is padded with 0xff to a
  whole sector, the erased value between the copies, so the read-back covers
  whole sectors.
- Before boot0, every other write is verified: cache and userdata wiped, as
  `--factory-reset` wipes them, the build's `/system` as the unlock writes it,
  then `boot`, `tee2`, `lk`, `tee1` and a zeroed `expdb`. Each of these writes
  leaves a chain that starts: the kit's preloader runs the stock LK and TEE,
  and with no kaeru in `expdb` the Spot boots locked stock Fire OS. A stopped
  run says not to reboot all the same, because with kaeru gone the stock LK
  refuses TWRP, and only the fastbrick reaches TWRP again.
- `MISC` is not written. amonet's force-fastboot marker there is gone by the
  time TWRP runs: both Spots' backups read all zeros.
- `recovery` keeps TWRP. The OTA ships no recovery image, and its `/system`
  holds `install-recovery.sh` and `recovery-from-boot.p`, which build stock
  recovery from `boot` on the first boot. This is not yet measured on a Spot:
  it can be read only from TWRP, and the fastbrick writes TWRP over it.
- amonet zeroed RPMB. 5.5.6.9's preloader carries the same anti-rollback code
  as biscuit's stock preloader, which on a biscuit finds the zeroed block, logs
  `Invalid magic, re-creating...`, and writes its own versions. On a Spot,
  fastboot after the restore reads anti-rollback PL 0x0005, LK 0x0001 and TEE
  0x0102, the values that Spot read before its unlock.
- Like the other Fire OS 5 restores, it ends in fastboot, or with
  `--end-in-fireos` after the reboot: stock Fire OS 5 on a Spot turns adb off.

#### Its screen

- While a run works in TWRP, the Spot's screen shows "Running firebreak" in a
  ring that fills with the run, in place of TWRP's own screen.
  `scripts/screen_frame.py` draws each frame, its text and every position of
  its ring, into `rook-screen-running.z` and `rook-screen-starting.z`.
- The run covers the screen as soon as it reaches TWRP: `backup` and `restore`
  once TWRP names the device, and every other command before each stage it
  runs from TWRP. A cover whose loop still runs on the running frame is left
  alone; any other cover is ended and drawn again. The loop writes its pid
  and frame for that check. TWRP's `/tmp` goes with each restart, so a TWRP
  that restarted gets a new cover. When the run sees the Spot anywhere but
  TWRP, it stops writing to the ring. When the run ends, finished, failed or
  stopped with Ctrl-C, it gives the screen back to TWRP if it covered the
  screen and has not since seen the Spot in fastboot or Fire OS. A brief drop
  off USB reads as no Echo, or as one still starting, so neither of those
  ends the cover. A Spot seen elsewhere has left TWRP, and a release there
  is an `adb shell` that fails: stock ends in fastboot. The release does
  nothing where no cover's folder is left. So TWRP's screen
  shows only where a run leaves the Spot in TWRP or someone starts TWRP by
  hand. A host killed
  outright never gives it back; a restart of TWRP or of the Spot does.
- The cover pushes the empty ring and the input floods first, 0.9 MB, stops
  TWRP and draws the ring, then pushes the 17 MB of positions and starts the
  loop. Measured on the Spot, 2026-12-12: TWRP's page showed 2 to 3 s past
  the run's first answer from TWRP when the cover pushed everything first,
  and the empty ring drew 0.4 s after the cover started with the split.
- TWRP's own pages still show for about 4 s at each start. Its kernel log on
  the Spot, 2026-12-12: TWRP draws at 8.2 s of uptime and sets
  `sys.usb.config` to `mtp,adb` at once, and its `init.recovery.usb.rc`
  answers with `restart adbd`. adbd started again at 11.9 s, and USB was
  configured at 12.3 s, so nothing on the host reaches the Spot in between.
  A video of a whole backup, stock, unlock and restore the same day showed
  TWRP's agree page for 9 to 10 s at each start, 2 to 3 s of it the cover's
  own push.
- firebreak writes the frame to `/dev/graphics/fb0` itself. fb0 is 480 by 480,
  RGBA, with two frames; the run writes frame 0 and pans to it. TWRP draws over
  anything written while it runs, so the run stops the recovery process with
  `SIGSTOP` for as long as the ring shows and resumes it after, with a `twrp
  print` to make TWRP draw its page again. adbd is a process of its own and
  keeps working.
- The kernel keeps every tap and button press for TWRP while it is stopped,
  and TWRP acts on them when it resumes: a tap made over Install while TWRP was
  stopped opened Install. No shell tool drains another process's queue or grabs
  the device. So before it resumes TWRP, the run writes 1,024 harmless events
  into the touchscreen, `/dev/input/event5`, and the buttons,
  `/dev/input/event4`: position updates with no touch, and volume-down presses
  and releases. TWRP's queues overflow, and the kernel keeps only a
  `SYN_DROPPED` and the newest event. With the flood, the same tap over Install
  left the main page in place, and TWRP took taps as before after it. Each
  write is a whole number of 24-byte events, `dd bs=4080`; `cat` writes 4096
  bytes, and the kernel refuses the part event at its end. Holding TWRP on its
  action page with a waiting `twrp cmd` was tried too, and taps there do
  nothing, but the flood covers every page.
- Before the stock restore's 10-second countdown, the ring fills over the 10
  seconds under "Starting firebreak, tap to cancel". A tap or a volume button
  cancels the run as Ctrl-C does, before anything is written. One
  `getevent -c 1` waits on each device, and the run polls for the file the
  first one to finish writes. Each waits in a subshell that redirects its own
  input and output with `exec`. With the redirections on the subshell, as in
  `(a && b) >/dev/null &`, `adb shell` waited for it to end. A `getevent`
  still waiting after the countdown touches a file that nothing reads, and the
  flood when TWRP gets its screen back ends it. Each countdown first deletes
  the touched file, which such a `getevent` can leave after a later tap. When
  the host's 10 seconds end, the run reads the touched file once more, so a
  tap in the last moment still cancels. Mute is a switch that cuts the
  microphones and sends no input event, so it cannot cancel. The countdown
  ring has 200 positions, because one write takes about 40 ms and 500 would
  fall behind in 10 seconds. Measured on the Spot, 2026-12-12: a tap and a
  volume button each canceled, and with no input the countdown ran its whole
  10 seconds. After the countdown, the run's ring comes back at the step the
  run had reached.
- TWRP's own objects were tried first, on 2026-12-12. A progress bar added to
  its main page and driven by `twrp set` works, but every `twrp set` shows the
  action page for a frame, and the ring flickered at each update. A zip whose
  updater feeds `ui_print` and `set_progress` holds the install page without
  flicker, but it holds OpenRecoveryScript too, and the wipe's `twrp wipe`
  waits behind it.
- TWRP's `dd` refuses `conv=`, so every write is plain `dd` with `seek`.
- The ring has 500 positions; at 100 and 250 the steps showed as jumps. Each
  position's write is the rows it changes, about 7 MB for all 500, pushed with
  the countdown's 200. The positions ship built, 141 KB compressed for both
  frames: built in Python while the cover started, they took 17 s in a stock
  run on the Spot, 2026-12-12, behind the OTA's checks on other threads, and
  about 1 s alone. A shell loop on the Spot does the drawing. At each step the
  run writes three numbers to a file: where the step starts, where it ends,
  and its estimate. The loop moves the arc toward 90% of the step over the
  estimate, and moves it on to the next step's start when the run gets there.
  One write takes about 40 ms on the Spot.
- A run that covers the screen part way through jumps the arc. The unlock's
  TWRP stage on the Spot, 2026-12-12, started at step 4 of 6 and rebooted 4
  seconds later, with the arc drawn one position at a time to about 30% of
  the ring. So every 50th position also goes as a whole frame, and the loop
  writes the last whole frame short of a jump of more than 50 positions,
  then draws the rest. The same jump then reached its step at once.
- The ring spans the run, one share for each step the run counts. The run
  knows every estimate of only a backup, a backup's whole restore and the
  stock restore's writes before they start, so within those steps each one's
  share is its estimate's share of theirs: a 300-second `/system` takes far
  more of the ring than a 1-second partition. Where a run starts its count
  again, the loop draws the empty ring and fills it from there. Where the run
  does not know its count, the ring holds.
- To end the ring, the run asks the loop to end and waits up to 3 seconds for
  it, so no ring write lands after TWRP resumes. A loop that has not ended by
  then is killed, so a countdown or a resume never starts a second loop
  beside it. The loop works in integers, so
  it divides by the estimate before it scales by 90%, and a long step cannot
  overflow 32 bits.
- TWRP's `wipe cache` and `format data` run in the recovery process, and a
  stopped one never answers them. So under the cover the wipe formats with
  the same commands TWRP ran on the Spot, read from its `recovery.log`,
  2026-12-12: for `cache` and then `userdata`, `mke2fs -t ext4 -b 4096` over
  the whole partition and `e2fsdroid -e -S /file_contexts -a` with the mount
  point, then a mount with the fstab's options. Then `/data/media/0`, owned by
  media_rw, 770, labeled with `restorecon`, and `/sdcard` bound on it. The
  fstab keeps the encryption key in `metadata`, so TWRP keeps no footer at
  the end of `userdata`. The block count is the sector count over 8:
  `userdata`'s byte count, 5,742,313,984, overflows the Spot's 32-bit shell.
  TWRP's own bookkeeping in `/cache/recovery` is left out; Fire OS makes that
  folder itself. With TWRP stopped, both filesystems came out new, with the
  block counts TWRP's own format gave them, in 3 s.
- `twrp install` needs TWRP running too, and no Spot route runs it.

### Echo Show 5 (2nd Generation)

cronos runs Fire OS 6 on one slot, with Android's framework, so its root
follows the Echo Spot's install rather than the Dots' `boot-root.zip`: no
Magisk, the stock kernel, and Amazon's own `adbd` patched in a boot image
built from the OTA. Its unlock is amonet-cronos v2.0.2, whose fastbrick
firebreak sends as it sends the Spot's. No bootrom download mode is known on
cronos, so `full_restore` is false, as on the Spot. Its `stock` target takes
the Spot's restore, below.

#### Its install

- The target pins 8892, the newest build Amazon offers, and its OTA from
  Amazon's CDN. Its MD5 is the one ftvdb records. 8851 to 8892 ship the
  2024-07-09 LK the kit's chain carries. 8848 ships a 2026 LK and a 2026
  preloader, which the kit's fastbrick refuses, so 8848 is not among the
  bootloaders the fastbrick takes.
- The build read, the `/system` write over an older build, and the refusal of
  a newer one are the Spot's. `ro.build.version.number` is 13 digits on
  cronos, `0013759593604` for 8892, and compares as a number.
- `adbd` is 32-bit Thumb code. The root check is the same as the Spot's:
  `movs r0, #2` and a `bl` to the FOS-flags helper. The `bl` becomes
  `movs r0, #1; nop`. The call is found by the `push {r4, lr}` and `movs` in
  front of it, and the patch takes exactly one match of either the Thumb or
  the arm64 form. 8851's and 8892's `adbd` are the same, with the call at
  file offset 0x19bf8.
- The stock `sepolicy` has an `su` domain, so `adbd` can enter
  `u:r:su:s0` with SELinux Enforcing and no Magisk policy patch.
- `init.fosflags.sh` is in the boot image's ramdisk, not in `/system`, which
  holds only `etc/init/fosflags.rc` to start it. Its adb lines are the same
  as biscuit's, so the boot image gets the same two edits, and `/system` gets
  only the hosts file. A ramdisk that holds the script without those lines
  stops the run before it writes.
- The fstab mounts `/system` with `wait,verify`, as the Spot's does, and loses
  `verify` for the same reason.
- The updater is `com.amazon.device.software.ota`, a framework app, as on the
  Spot. Its code names `softwareupdates.amazon.com` for its check, which the
  hosts file blocks. So cronos sets `hides_updater` to false, like the Spot.
- A rooted cronos reads as rooted, as the Spot does, and not as the Dots'
  rooted Fire OS 6. The probe treats Fire OS 6 with root as the Dots' A/B
  state only on a device with A/B slots. Before this, the run read the rooted
  Show as `unlocked-booted` and started to reboot it into TWRP again.
- Measured on 2026-12-13 on macOS, from amonet-cronos' TWRP, on a Show rooted
  by hand on 8851 with Magisk: `unlock --force` took 5 steps and 5 min 09 s.
  `/system` took 264 s. Root adb answered 14 s after the boot image was
  written. The Show kept its Wi-Fi network and its setup. `adb shell` ran as
  uid 0 in `u:r:su:s0`, SELinux Enforcing, `ro.adb.secure` 1, adbd listening
  on 5555, and a new key got `unauthorized` over USB. After a plain reboot,
  root adb was back in 41 s with `persist.sys.usb.config` `adb`. A second
  `unlock` found the Show at its goal and wrote nothing. Wi-Fi adb was not
  tried: the computer was on another network.
- Measured on 2026-12-13 on macOS, on the Show on stock 8892 that its own
  `stock` run had just written, from the fastboot button gesture: `unlock
  --force` took 6 steps and about 1 min 22 s. The fastbrick took 8 s, TWRP
  came up 36 s later, the build read matched, so no `/system` write, and root
  adb answered 34 s after the boot image was written.
- `unlock --factory-reset` ran on 2026-12-14 on macOS, from the Show rooted on
  8892, 6 steps with the boot image written by 3 min 32 s. TWRP in 26 s, the
  wipe in 4 s, 8892's `/system` in 177 s although it was already 8892, because
  a reset reads no build, the hosts patch, the boot image, and rooted 8892
  with no saved Wi-Fi and an empty `/data/adb`. Its last step was left open: a
  run that starts at its goal marks that state passed, so the route did not
  close the step when the Show came back to it, and the one-slot ending did
  not either. It does now. A second run the same day, with the fix, took 6
  steps and 6 min 3 s, root adb answering 149 s after the boot image was
  written.

#### Its stock restore

- The target restores 18 of the 19 builds ftvdb lists, 5411 to 8892, and 8892,
  the build the unlock pins, when none is named. 8848 is left out: its LK is
  `fbacd25-20260415_111709`, which amonet-cronos refuses, so a Show restored
  to it could not be unlocked again. cronos sets `full_restore` to false, so
  `stock` runs the Spot's restore: boot0 is never cleared, every other write
  comes first, and the preloader is written last, the second pair before the
  first.
- cronos' OTA ships boot0 as one 1 MiB `images/preloader.img`, which its
  updater writes whole, where the Spot's ships the preloader and its two
  headers apart. The layout inside is the Spot's: the headers at 0x0 and 0x800
  point to copies at 0x1000 and 0x41000. The run takes each header from the
  image, and each copy over the whole boot region its header names, 0x22000
  bytes in each build. An image whose two copies differ writes nothing. The
  Spot's checks of the headers then apply as they are.
- The image also holds a GPT from 0xfbe00 to its end. The kit's
  `preloader.img` holds one too, which differs from 8892's only in its GUIDs
  and CRCs. The restore writes nothing past the second copy, so the kit's
  stays.
- amonet-cronos' LK and TZ are 8892's `lk.bin` and `tz.img`, byte for byte,
  and every listed build ships the same two but 5411, whose LK is the
  2022-01-28 `3c87b1c`. So on 8892 as on the Spot only the preloader, `tee1`,
  `expdb`, `boot` and `/system` change.
- `recovery` and `swdl` keep TWRP. 8892's `/system` holds
  `install-recovery.sh`, which builds stock recovery from `boot` on the first
  boot. Nothing in the OTA writes `swdl`, and its stock bytes were never read:
  the fastbrick writes TWRP over it before TWRP runs.
- Measured on 2026-12-13 on macOS, from TWRP on the Show rooted on 8892:
  `stock --force` took 10 steps and 3 min 16 s. The wipe took 3 s,
  `/system` 178 s, `lk` was skipped as already stock, each boot0 pair took
  under 1 s, and fastboot came up 6 s later. Fastboot then read
  `unlock_status: false`, the 2024-07-09 LK, the 2023-10-19 preloader, and
  anti-rollback PL 0x0103, LK 0x0103 and TEE 0x0104, the values the Show read
  before its unlock. `fastboot reboot` then reached stock Fire OS, which showed
  on USB as `1949:01e1` with adb off after 149 s. The unlock from it is under
  Its install, and the Show's userdata came back from its backup after it.
- Every other listed build was restored and unlocked from on the Show the same
  day, on macOS, 8892 being the run above. 5411 and 6208 went `stock BUILD`, a
  boot to stock, the 3-button fastboot hold, then `unlock`. Each stock boot
  showed on USB in 145 s. The other 15, 6225 to 8890, went `stock BUILD`, then
  `unlock` from the locked fastboot the restore ends in, so none of them was
  booted. Every listed build ships the same preloader and headers, byte for
  byte, and the same TEE, and 5411 and 6208 cover each LK the list holds:
  5411's `3c87b1c` and the others' `44072a3`. Each stock run took 5 min 6 s to
  5 min 30 s, 259 s to 284 s of it `/system`, and ended in fastboot, which
  read `unlock_status: false` and the build's own LK. Each unlock took 5 min
  35 s to 6 min 16 s over 7 steps, writing 8892's `/system` over the restored
  build, and ended rooted on 8892. None failed.

#### Its restore

- `restore --only-userdata` is the Show's restore, as it is the Spot's, and
  needs nothing of its own.
- Measured on 2026-12-13 on macOS, on the Show rooted on 8892, from a backup
  of it taken minutes before: 2 min 50 s, the userdata write 166 s. A file
  written to `/data` after the backup was not there after the restore. `reboot`
  then reached `sys.boot_completed` 1 in 37 s with root adb, SELinux Enforcing,
  and its Wi-Fi network.

### Echo Input

#### Naming it

- Its bootrom answers as a donut's does. On 2026-12-18 an Input read hardware
  code `0x8167`, sub code `0x8a00`, hardware version `0xcb00`, software
  version `0x1` and target config `0xe5`, each the donut's value. Nothing a
  bootrom gives before the exploit tells the two apart. The ME ID is unique to
  each chip, so it names no model.
- So the hardware code now maps to every device that reports it. Where one
  device has the code, the code names it, as before. Where several do, the
  run first writes the bootrom's watchdog off. The bootrom then outlives the
  answer and the kit's download that comes after the read. A device the run
  already named is kept, and a run named as a device that does not share the
  code is refused as before. Otherwise the run lists the devices and asks
  which one this is. With `--force`, or where the input is
  not a terminal, the run stops and names each `--device` that would answer
  it. Each command takes `--device` for this one question, and for a device
  that shares no bootrom it still refuses the option. The name answers only
  the question: it does not name the Echo for any other step. The first
  `stock` run on the Input started in its bootrom and was named a donut.
- A run with no terminal, or with `--force`, that meets a donut in its
  bootrom therefore needs `--device donut`, where the code once named it
  alone. Telling the two apart without an answer would mean starting a
  kit's payload before the run knows which kit fits, and a donut's kit on
  an Input is not measured.
- `twrp` that meets an unnamed Echo in its bootrom reads its hardware code
  for this question alone. A code no two devices share stops the run there,
  with no payload started, as it did before the question existed.
- An answer is a guess that nothing has checked yet, so it is safe only
  because of the IDME check. The Input's `device_type_id` is
  `A1JJ0KFC4ZPNJ3`, read from its own IDME. Before any write, the kamakiri
  route reads IDME and stops when that ID is not in it. A donut gives
  `A32DOYMUN6DTXA` there, so a wrong answer stops the run with nothing
  written.
- Stock Fire OS starts with adb off, so a stock Input reads as `none`, and
  the run names it from its USB product, `AEOCK`. From there it gets the
  adb-off advice, the password and the hold that
  [One command per entry point](#one-command-per-entry-point) covers, as a
  donut does. Before `none` named an Echo, a run that started there met the
  Input's bootrom with no name. On 2026-12-18 a run on an Input on stock
  Fire OS, started with no `--device`, named it from `AEOCK`, asked for the
  password, and then took the hold.

#### Its misc command

- firebreak reaches the Input's TWRP from Fire OS as it does a donut's: it
  writes `boot-recovery` over the first 32 bytes of `misc` and sends a plain
  reboot. On a donut, kaeru reads the command and clears it: its image holds
  `%s: Bootloader command pending.`, `boot-recovery` and
  `bootonce-bootloader`. The Input kit's kaeru holds none of the three. The
  Input still reaches TWRP, because the LK's own recovery path reads
  `boot-recovery`, but nothing clears it, TWRP 3.7.0_9-0 included. So every
  later reboot started TWRP again.
- Measured on 2026-12-18. A `backup` started from rooted Fire OS read `misc`
  with `boot-recovery` in it, and a `restore` of that backup wrote it back, so
  `firebreak reboot` landed in TWRP each time, which read as a boot loop.
  Every other Echo backup here, the two donuts' included, holds an empty
  command field. `bootonce-bootloader` written the same way started Fire OS
  in 19 s rather than fastboot, and the field read as zeros afterwards.
- So `keeps_recovery_command` marks the Input. Once TWRP answers, and again at
  the end of a `restore`, firebreak zeroes the first 32 bytes of `misc` where
  they hold the recovery command, and reads them back. A backup then reads a
  clean `misc`, and a run stopped part way does not leave the Input starting
  TWRP. Any other command is left alone. Where the zeros do not read back,
  or `misc` cannot be read or written in time, the run warns and goes on.
- The same flag routes the restart between `unlock fireos6`'s two slot
  installs. The donut asks for fastboot there, then for TWRP from it. On
  2026-12-18 an Input asked that way started the new Fire OS 8888 with adb off,
  and the run stopped after 120 s with no fastboot. The Input writes
  `boot-recovery` and restarts, and the field is cleared once TWRP answers.
- `firebreak fastboot` and `twrp` reach the Input's fastboot with `adb
  reboot bootloader`, which the donut does not take. On 2026-12-19 an Input
  on rooted 8888, on kamakiri's LK, took it and answered fastboot as
  `CUPCAKE` with `unlock_status: true`, and `firebreak fastboot` then took
  it there from rooted Fire OS in 6 s. `bootonce-bootloader` in `misc`
  starts Fire OS instead, as above. Read in an emulator of the stock LK, the
  kernel's reboot into the bootloader sets bit 2 of a watchdog register that
  outlives the reset, the preloader leaves it, and the LK enters fastboot on
  it. That stock side is not yet run on an Input.

### Echo Link

#### Naming it

- The Link carries the MT8516 that the donut and the Input carry, and
  kamakiri-sapphire's `stage1.bin` and `stage2.bin` are the donut kit's, byte
  for byte. So the donut's client speaks to it, and the Link declares the
  donut's hardware code, `0x8167`, which a Link's bootrom gave firebreak on
  2026-12-20.
- The code now names three devices, and the question lists all three. The
  answer is checked as the Input's is: the Link's `device_type_id` is
  `A27VEYGQBW3YR5`. Two Links read here hold it in IDME, whose first 64
  blocks of boot1 begin `beefdeed`, and 5411's `build.prop` gives it as
  `ro.product.config.type`. The Echo Link Amp, kyanite, has its own LK and
  TEE, and the kit is not for it.
- Read by hand on 2026-12-18, from a Linux host's udev log and from fastboot,
  and through firebreak on 2026-12-20: stock 5411 shows `0e8d:2008` with the
  product `AEOSP`, and rooted 5411, with adb on, `0e8d:201c`. kamakiri's
  fastboot is `0bb4:0c01` and answers `getvar product` with `SAPPHIRE`. The
  kit's TWRP 3.7.0_9-0 is `18d1:4ee2`, which udev logs as `Echo_Link`, the
  product `Echo Link` with its space replaced, and gives `sapphire` as
  `ro.product.device`. So the Link's models are `AEOSP` and `Echo Link`. The
  TWRP's ID is not `18d1:d001`, so `twrp_models` would not match it, and the
  name goes in `models` as biscuit's and radar's do.
- 5411 starts with adb off, as the Input's stock builds do. Measured on
  2026-12-20: after `stock 5411`, the Link showed only as `0e8d:2008`, and a
  run with no `--device` named it the Echo Link from that and asked for its
  bootrom, so it never asked which of the three it is.

#### Its power and its button

- The Link takes its power from its own adapter, not from USB, and its
  micro-USB port is on the board, inside the case. So the case is opened to
  reach it, and a hold is timed against the power plug, not the cable.
- Held as the power goes in, the action button reaches the bootrom. Pressed
  about a second after the power goes in and held about five seconds, it
  reaches kamakiri's fastboot. Measured by hand on one Link on 2026-12-18: a
  hold from the start reached the bootrom where fastboot was wanted. The
  button is on the back. The kit's thread says the light cycles through
  colors in kamakiri's fastboot. The released kit's kaeru adds a
  `led_thread` that the copy run by hand lacked, so that light is not yet
  seen here.

#### Its misc command

- The kit's kaeru holds `%s: Bootloader command pending.`,
  `boot-recovery` and `bootonce-bootloader`, as the donut's does and the
  Input's does not, in the copy run by hand and in the released kit, both
  `V1.1.4.TB`. So the Link takes the donut's commands: firebreak writes
  `bootonce-bootloader` for fastboot and `boot-recovery` for TWRP, and does
  not clear `misc` as it does on an Input. Measured on 2026-12-20: from
  rooted 5411, `twrp` reached TWRP in 17 s and `fastboot` reached kamakiri's
  fastboot in 8 s, and the unlock's hop to the second slot asked for
  fastboot from TWRP the same way.

#### The kit, run by hand

- On 2026-12-18 the kit's own scripts unlocked two Links outside firebreak.
  They were a copy from before the thread. The released zip differs from it
  only in kaeru, as above, and in the text of its scripts, README, AGENTS.md
  and LICENSE: every other image, both payloads and the plan in `main.py` are
  the same.
  One had never taken an update and carried the 2018 preloader and LK; the
  other carried 5411's. On the first, `bootrom-step.sh` wrote `tee2`, both
  LKs, kaeru, the TEE payload and the preloader in under 15 s and restarted into
  kamakiri's fastboot, and `fastboot-step.sh` started TWRP 3.7.0_9-0 with
  `unlock_status: true`.
- 5411, installed from that TWRP into both slots, started Fire OS. A power
  cycle with the hold then reached kamakiri's fastboot, and `fastboot reboot
  recovery` reached TWRP. The install left boot0 and `expdb` as the kit wrote
  them, put `tee1` back to stock and rewrote `lk_b`.
- The kit also zeroes the RPMB before it writes. The plan here leaves that
  out, as the Input's does. On 2026-12-20 a Link unlocked without it started
  rooted 5411 twice, once from a Link running another firmware and once from
  stock 5411.
- In those two runs the TEE and both LKs skipped, since the Link already held
  the kit's, 5411's. So on 2026-12-20 the Link that never took an update had
  its own 2018 preloader, LK, TEE and an empty `expdb` written back, read back
  to match its factory dump, and `twrp --device sapphire` met it in its
  bootrom: every write in the plan ran, the TEE in 13 s, both LKs in 3 s,
  kaeru in 1 s, the TEE payload in 6 s and the preloader in 1 s. kamakiri's
  fastboot came 6 s after the flag, and TWRP 17 s later. The payload had
  waited 7 minutes at the question before it was answered.

#### Its stock restore

- `stock` takes 5411, the one build ftvdb has, and 5411 is verified:
  `stock 5411`, then an `unlock` from it, ran on one Link on 2026-12-20, as
  [measurements.md](measurements.md#whole-run-timings) records. Both LKs and
  `tee2` skipped, since the kit's LK and TEE are 5411's, and the restore
  wrote `tee1` and the preloader back and zeroed `expdb`, where kaeru lives.
  So a restored Link has no `bootonce-bootloader`, and the next unlock starts
  from its bootrom.

#### Its boot-root.zip

- The Link's thread attaches a `boot-root.zip` of its own. It is the shared
  one without `patch/sepolicy/`, the two prebuilt policies, and its
  `update-binary`, `updater-script`, `magiskpolicy32` and rules are the
  shared one's, byte for byte. The prebuilt policies are used only when
  `magiskpolicy` fails, and only for a policy whose md5 matches one of them,
  so the route installs the shared zip on a Link too. On 2026-12-20 it rooted
  5411 on a Link in 9 s, twice.
