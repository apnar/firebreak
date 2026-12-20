# Devices

The firmware each supported device's OTAs ship. radar has a `stock` target and
an unlock, both on 8888. donut declares an unlock and a `fireos6` target, and
is named by the hardware code its bootrom reports rather than by a bootloader;
the whole route has run on a donut, three times, including with
`--factory-reset`. crown declares
an unlock and no target, so no route reaches it, and that unlock has never run.
sapphire declares kamakiri-sapphire v1.0.0, a `fireos6` target and `stock`,
and each has run on one Link. cupcake, cronos and rook declare unlocks and
targets too, and their sections say what has run on each. The other
thirty-one devices here declare
nothing at all, and are here
because their OTAs are read the same way: crumpet, doebrite, pascal, sonar,
lidar, laser, brownie, ganache, cannoli, cheesecake, churro, checkers,
croissant, octave, pablo, kyanite, bishop,
knight, athena, theia, cypress, hoya, rhodes, sycamore, and the seven
[Vega](#vega) devices, galileo, hypnos, baklava, macaroon, electra, madeleine
and persimmon. That is every Echo ftvdb lists.

`firebreak survey OTA` prints, from one OTA and nothing else, what its
row in a Builds table and its rows in a partition hash CSV say: the build
descriptions, the anti-rollback versions, the TEE's hashes and the partition
hashes: 5 of them on biscuit, radar, crown, sonar, checkers, cronos and rook, 6
where an OTA names two TEE partitions as donut's, lidar's, laser's, cupcake's,
octave's, pablo's, sapphire's and kyanite's do, 9 on crumpet, doebrite, pascal
and croissant, which add four boot0 partitions, 12 on brownie and ganache, and
14 on cannoli, cheesecake and churro, which add `scp` and `mcupm`, 4 on
bishop and knight, whose OTAs carry two `bootloader` images and none of the
images the other lines are read from, 11 on athena and theia, which add
`vendor`, `spmfw`, `sspm` and three `cam_vpu` images, and 8 or 9 on cypress,
hoya, rhodes and sycamore, whose OTAs carry a `u-boot.bin` and a signed copy
of it in place of an LK, a preloader and a TEE. A Vega `.swu` is not a zip at
all, and
has a row for each image its manifest names, 7 to 12 of them.
The TEE it reports is the first of those, and it says so where the two differ.
Only the fastbrick image comes from elsewhere, amonet's
`profile.sh`. It needs no Dot. Its CSV rows name the build as the CSVs do,
so each is a line of its CSV, word for word.

Every CSV row starts with the device's codename and model, so the CSVs can
be joined into one table. The model is `ro.product.model`, which every OTA of
a device gives the same. A Vega `.swu` holds no model, so those seven devices
carry `<unknown>` in that column. The codename is `ro.product.device` without
`_puffin`. Biscuit's and radar's Fire OS 6 OTAs add that suffix: they are
built from a second device tree, `device/amazon/biscuit_puffin`, where their
Fire OS 5 OTAs say `biscuit`. Crown shipped on Fire OS 6 and has no suffix.
Donut shipped on Fire OS 6 too, and its OTAs gain the suffix part way through:
1895, 2582 and 2966 say `donut`, and every build from 4655 says
`donut_puffin`. So the suffix does not mark a move from Fire OS 5, and what it
does mark is unread. No OTA says.

## Index

| codename | device | `ro.product.model` |
| --- | --- | --- |
| [athena](#athena) | Echo Show 8 (2nd Generation) | `AEOAT` |
| [baklava](#baklava) | Echo Spot (2nd Generation) | `<unknown>` |
| [biscuit](#biscuit) | Echo Dot (2nd Generation) | `AEOBC` |
| [bishop](#bishop) | Echo Show (2nd Generation) | `AEOBP` |
| [brownie](#brownie) | Echo Dot (4th Generation) | `AEOBN` |
| [cannoli](#cannoli) | Echo Dot (5th Generation) | `AEOCA` |
| [checkers](#checkers) | Echo Show 5 (1st Generation) | `AEOCH` |
| [cheesecake](#cheesecake) | Echo Dot with Clock (5th Generation) | `AEOCZ` |
| [churro](#churro) | Echo Pop (1st Generation) | `AEOCO` |
| [croissant](#croissant) | Echo Flex | `AEOCR` |
| [cronos](#cronos) | Echo Show 5 (2nd Generation) | `AEOCN` |
| [crown](#crown) | Echo Show 8 (1st Generation) | `AEOCW` |
| [crumpet](#crumpet) | Echo Dot (3rd Generation) Refresh | `AEOCP` |
| [cypress](#cypress) | Echo Show 15 (2nd Generation) | `AEOCY` |
| [cupcake](#cupcake) | Echo Input | `AEOCK` |
| [doebrite](#doebrite) | Echo Dot with Clock (3rd Generation) | `AEODB` |
| [donut](#donut) | Echo Dot (3rd Generation) | `AEODN` |
| [electra](#electra) | Echo Show 11 (1st Generation) | `<unknown>` |
| [galileo](#galileo) | Echo Hub (1st Generation) | `<unknown>` |
| [ganache](#ganache) | Echo Dot with Clock (4th Generation) | `AEOGN` |
| [hoya](#hoya) | Echo Show 15 (1st Generation) | `AEOHY` |
| [hypnos](#hypnos) | Echo Show 5 (3rd Generation) | `<unknown>` |
| [knight](#knight) | Echo Show (1st Generation) | `AEOKN` |
| [kyanite](#kyanite) | Echo Link Amp | `AEOKY` |
| [laser](#laser) | Echo (4th Generation) | `AEOLS` |
| [lidar](#lidar) | Echo Plus (2nd Generation) | `AEOLR` |
| [macaroon](#macaroon) | Echo Dot Max (1st Generation) | `<unknown>` |
| [madeleine](#madeleine) | Echo Show 8 (4th Generation) | `<unknown>` |
| [octave](#octave) | Echo Studio (1st Generation) | `AEOOT` |
| [pablo](#pablo) | Echo Sub | `AEOPB` |
| [pascal](#pascal) | Echo (3rd Generation) | `AEOPC` |
| [persimmon](#persimmon) | Echo Studio (2nd Generation) | `<unknown>` |
| [radar](#radar) | Echo (2nd Generation) | `AEORD` |
| [rhodes](#rhodes) | Echo Show 8 (3rd Generation) | `AEORH` |
| [rook](#rook) | Echo Spot (1st Generation) | `AEORK` |
| [sapphire](#sapphire) | Echo Link | `AEOSP` |
| [sonar](#sonar) | Echo Plus (1st Generation) | `AEOSN` |
| [sycamore](#sycamore) | Echo Show 21 | `AEOSY` |
| [theia](#theia) | Echo Show 10 (3rd Generation) | `AEOTA` |

Each device's own section gives the rest. Where a row reads `<unknown>`,
ftvdb's catalog still names a model: `AEOGL` galileo, `AEOHP` hypnos, `AEOBL`
baklava, `AEOMC` macaroon, `AEOEL` electra, `AEOMD` madeleine and `AEOPS`
persimmon. That is catalog metadata no firmware here confirms. radar's section
gives XC56PY as well, which is the model on the device's own label, not the
one its OTAs declare.

## biscuit

The Echo Dot (2nd Generation). Read from every OTA ftvdb lists, Fire OS 6 and
Fire OS 5. 8338 and 8344 were first read from the OTAs Amazon's own CDN serves,
which is where a Dot on 8338 led, before ftvdb listed them.

ftvdb lists two 5.5.0.3 builds, 564196920 and 564197320. Each OTA's
`target.build.prop` gives the first `ro.build.lab126.build` 1969 and a build
date of 2016-12-01, and the second 1973 and 2016-12-29. They share the LK, the
TEE and the preloader's description and version. 1973 adds the `COMPUTER`
wake word for en-US, en-GB and de-DE, two alert sounds and the locale code
that finds the new models. Its kernel is 1969's rebuilt: the two decompress to
the same length and differ in 140 bytes, its timestamps and build ID among
them. Everything else that differs is a signature, a version string or a file
built from one. 1969 keeps the name `5.5.0.3`, which 1.0 used, and 1973 is
`5.5.0.3-1973`. `survey` labels both `Fire OS 5.5.0.3`, so 1973's rows in the
table are named by hand.

`ro.build.lab126.build` is the number in every Fire OS 6 build's name, read from
the OTAs of 1895, 4305, 4310, 4315, 4655, 5041, 6302, 8149 and 8349. Fire OS 5
counts its own: 1969 to 7676, from 2016 to 2022, the middle four digits of
`ro.build.version.number`. The two counters overlap in range though no build
here shares a number, so only a version can name a Fire OS 5 build safely.
[unlocking.md](unlocking.md#echo-dot-2nd-generation) has the routes this device
alone takes.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK | fastbrick image |
| --- | --- | --- | --- | --- | --- |
| Fire OS 6 8338 to 8888 | `2c3569d-20260617_045829` | `bd7ae89-20221003_215949` | [6](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick-20260617.img` |
| Fire OS 6 4929 to 8149, except 5041 | `63cb91b-20221007_072309` | `bd7ae89-20221003_215949` | [5](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick-20221007.img` |
| Fire OS 6 4405 to 4781, and 5041 | `63cb91b-20221007_072309` | `bd7ae89-20221003_215949` | [4](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick-20221007.img` |
| Fire OS 6 4310, 4313, 4315 | `41fb3ce-20221007_151724` | `919cae9-20221006_203733` | [3](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick-20221007.img`, v2.0.0's |
| Fire OS 5.5.5.4 | `beb022a-20211202_231918` | `ed021f9-20211202_231918` | [2](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick.img` |
| Fire OS 5.5.4.9, 5.5.5.0 | `a828f29-20210822_210511` | `531fa14-20170929_175429` | [1](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick.img` |
| Fire OS 5.4.2.7, and 5.5.3.1 to 5.5.4.6 | `f379dba-20170906_000423` | `531fa14-20170929_175429` | [1](#tee-images) | 0x0005, 0x0102, 0x0001 | `fastbrick.img` |
| Fire OS 5.5.0.3, 5.5.0.3-1973 | `0e1d0d9-20161018_220224` | `292ae9d-20160915_232723` | [1](#tee-images) | 0x0003, 0x0102, 0x0001 | `fastbrick.img` |

- Only the LK chooses the fastbrick image.
  [unlocking.md](unlocking.md#unlock-amonet-v2)
  says how, and why one row takes that image from amonet v2.0.0 where the
  others take v2.0.1's.
- The preloaders of one row differ between builds only in boot0's GPT, whose
  partition GUIDs are random.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 6 | 1781760 | `9a9360025342b3a55d943e64ccc8617f` | `d64116ded3e255468d9a995fe91fe5dc257d4de4a991cfe4d3fa6ce544996757` |
| 5 | 1781760 | `196a1873db19a1e862a4f07057e57482` | `d363175c9f2a4f1dad5fb317303d12758f0c5617848dc3564b6f574581a86a71` |
| 4 | 2813952 | `52e8575f206c927239fafc995533a30e` | `8f2f5ca4862088a849d8cae90e6647d1f022214f4b4e5cce80cc8faa52cab526` |
| 3 | 2812928 | `78f671ba4540a70e760459ce54a1a5fa` | `f4ec7c909c610f1b915c5bc3e9e995b97d554b9ac99018818a0055a19cdd326e` |
| 2 | 2641920 | `8ef5717ad9b232403bb2447918e0cdcd` | `fe1de9f18aa0f82a308f0c08da3be1f7c7ac2fd65832e26a3a6bdeb0e6e10136` |
| 1 | 2625536 | `dbb59ab6087405f9a26dd827ef54fda8` | `855f06bf48bacd1e96424307b3a5e343c7865d917de88b4fd839123c9f419797` |

- Each hash covers the image only. To match a Dot's `tee1` or `tee2`, hash
  its first N bytes, where N is the bytes column.
- The ATF and TEE inside each image are encrypted. The preloader unwraps
  their key with the SoC's hidden key, so no OTA shows a TEE build string.

### Anti-rollback

The preloader compares three versions with the ones in RPMB, and fastboot
reports them as `antirback_pl_version`, `antirback_tee_version` and
`antirback_lk_version`.

- PL: a constant in the preloader's code. After the check loads the string
  `[ANTI-ROLLBACK] Updating PL version`, its second `bl` calls a Thumb-2
  function that is `movs r0, #N` and `bx lr`. N is the version.
  `firebreak survey` reads it without a disassembler: it finds the `ldr` from
  a literal and the `add rN, pc` that make the string's address, and decodes
  the `bl`s after them. Every address it uses is relative to the code, so it
  needs no load address.
- TEE: the 16 bits at offsets 0xf and 0x10 of the TEE's plaintext
  `EET KTM` header, high byte first.
- LK: the 16 bits after `LK` in the LK's signature trailer, high byte first.
- A stock 8146 Dot read `0x0005`, `0x0102` and `0x0001`.
- PL rose from 3 to 5 after 5.5.0.3. TEE and LK are the same in every OTA.
- A version in RPMB that is higher than the preloader's stops the boot at
  `version mismatch!`, in a loop that only the eMMC short gets out of. The
  short reaches the bootrom, not a boot: the Dot boots again only once its
  RPMB is zeroed or a preloader at least as high is written. A lower version
  is raised to the preloader's. This is read from the 8146 preloader's code.
- Seen on a Dot that had run Fire OS 6, 2026-10-14: after the bootrom zeroed
  RPMB, 5.5.0.3's preloader, PL 3, booted. The mismatch loop and the raise
  have not been seen.

### Partition hashes

[biscuit-partitions.csv](../firebreak/devices/biscuit-partitions.csv)
has the sha256 of the 5 partitions each OTA writes, for every build above:
boot, `/system`, lk, tee and the preloader. `firebreak backup` reads the same
file to name an OTA image in place of a copy.

- A hash covers the image's own length, in `bytes`, and the partition is
  larger. Hash that many bytes from the partition's start, on the active slot
  (`ro.boot.slot_suffix`). The preloader is the first 1 MiB of boot0.
- An A/B OTA's hashes are the ones in its `payload.bin` manifest. Every
  payload is a full image. `/system` rebuilt from 8146's payload matched its
  manifest.
- A block OTA's hashes are of the files in its zip, and of `/system` rebuilt
  from `system.new.dat` with the blocks it does not write as zeros. That is
  Fire OS 5, and Fire OS 6 4310 to 4315.
- Those `/system` hashes match a Dot that firebreak restored, because it
  writes the zeros too. Amazon's updater erases those blocks and does not
  write them: 20,458 of them on 5.5.5.4 and 79,822 on 4315. An erased block
  reads as whatever the eMMC chip returns, so a Dot that Amazon's updater
  installed matches only if its chip returns zeros.
- Every build has its own boot, `/system` and preloader hash. The preloaders
  differ only in boot0's GPT.
- A rooted Dot matches no row. Fire OS 6 keeps its root filesystem in
  `/system`, and amonet v2.0.0's `boot-root.zip` changes 6 files there:
  `default.prop`, `fstab.mt8163`, `init.fosflags.sh`, `sbin/adbd`, `sepolicy`
  and `system/build.prop`, whose `ro.build.version.number` becomes
  `4503599628407428`. A v2 Dot on 8146's `/system` filesystem differed from
  8146's in those files only.
- `boot-root.zip` also writes outside those files, on both slots. It writes
  `VOFF` over the verity metadata's magic, `01b001b0`, after `system_X`'s hash
  tree. It sets `buildvariant=userdebug` on `boot_X`'s command line. So a
  rooted Dot's boot and `/system` hashes both differ from every row.
- `boot-root.zip` patches what it finds and does not carry biscuit's files. It
  finds adbd's autoroot by a byte pattern. It patches the sepolicy with
  `magiskpolicy32`, and falls back to a policy it bundles, chosen by the
  stock policy's md5.

### eMMC chips

Read as root from `/sys/block/mmcblk0/device/` (`name`, `manfid`, `date`)
and from each boot area's `size`, in 512-byte sectors.

| chip | maker | date | boot0, boot1 | Dots |
| --- | --- | --- | --- | --- |
| `P1J94M` | Micron (`0xfe`) | 08/2016 | 1 MiB each | 2 |
| `FJ25AB` | Samsung (`0x15`) | 03/2017 | 4 MiB each | 1 |

- Every stock `preloader.img` is 1 MiB, so boot0 can be larger than it. The
  stock restore pads the preloader with zeros to boot0's size.
- The same `/system` write took 79 s on `P1J94M` and 41 s on `FJ25AB`.

## radar

The Echo (2nd Generation), model XC56PY. Read from every OTA ftvdb lists, Fire
OS 6 and Fire OS 5.5.5.4. [unlocking.md](unlocking.md#echo-2nd-generation) has
what this device alone does.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK | fastbrick image |
| --- | --- | --- | --- | --- | --- |
| Fire OS 6 8338 to 8888 | `2c3569d-20260617_051433` | `bd7ae89-20221003_221237` | [3](#tee-images-1) | 0x0005, 0x0102, 0x0001 | `fastbrick-20260617.img` |
| Fire OS 6 4929 to 8149 | `63cb91b-20221007_073612` | `bd7ae89-20221003_221237` | [2](#tee-images-1) | 0x0005, 0x0102, 0x0001 | `fastbrick-20221007.img` |
| Fire OS 6 4305, 4315 | `41fb3ce-20221007_153017` | `919cae9-20221006_205014` | [4](#tee-images-1) | 0x0005, 0x0102, 0x0001 | `fastbrick.img` |
| Fire OS 5.5.5.4 | `59779ca-20220524_183401` | `642551b-20211203_021230` | [1](#tee-images-1) | 0x0005, 0x0102, 0x0001 | `fastbrick-20220524.img` |

- amonet-radar v1.0.1's `profile.sh` chooses the fastbrick image by the LK, as
  biscuit's does. 5.5.5.4's LK, `63cb91b` and `2c3569d` each get an image of
  their own, and `41fb3ce` gets the default, `fastbrick.img`. v1.0.0 mapped
  only 5.5.5.4's and gave both Fire OS 6 LKs the default, and had no image at
  all for `2c3569d`, so `stock` offered none of 8338, 8344 or 8349 and
  `unlock` refused them.
- `fastbrick-20260617.img` is radar's own, not the biscuit image of the same
  name: 114431594 bytes against 114432500, and of the 33883 distinct 16-byte
  windows in its last 137684 bytes, at a 4-byte stride, 33735 are in 8349's
  `lk.img`, against 30663 in 8149's and 26498 in biscuit's 8344's. Read as
  [unlocking.md](unlocking.md#unlock-amonet-v2) reads a payload's tail.
- v1.0.1 rebuilt three files v1.0.0 shipped, beside the two it adds:
  `radar-kaeru.bin`, which the chain writes to `expdb`, is 264304 bytes
  against 264544; the default `fastbrick.img` and `fastbrick-20220524.img` are
  each within a few hundred bytes of their old size with different bytes.
  Everything else the chain writes is byte for byte v1.0.0's, the bootrom
  payload and `modules/main.py` included, so the plan is unchanged.
- `fastbrick-20260617.img` unlocked a radar on `2c3569d-20260617_051433`
  three times on 2026-11-01, each on the first flash of its run: from a locked
  8338 in 13 s, and from a locked 8344 and a locked 8349 in 8 s each, rooting
  each build in place in 2 min 42 s, 1 min 10 s and 1 min 10 s. So the mapping
  that payload's tail predicted holds on an Echo, as biscuit's
  `fastbrick-20260617.img` did on a Dot, and it covers three of the four
  builds that share the LK.
- Radars also ship builds that ftvdb lacks. One bought second-hand held Fire OS
  6.5.7.0 (NS6570/6071) in slot b, read on 2026-11-04. Its stock fastboot gave
  `63cb91b-20221007_073612` and anti-rollback 0x0005, 0x0102, 0x0001, the 4929
  to 8149 row, and `fastbrick-20221007.img` unlocked it. Its stock preloader
  was not read before the unlock replaced it. firebreak has no OTA for 6071,
  so `unlock` refuses to root it in place, and `--factory-reset` took it to
  rooted 8149 in 4 min 12 s.
- Another radar's stock fastboot gave `ae269a7b-20170719_072038`, reported
  on 2026-11-17: a 2017 LK in no OTA here, with an 8-digit commit and no
  anti-rollback versions at all. Git lengthens an abbreviated commit past 7
  digits when 7 are not unique, so firebreak reads 7 or 8, the longest seen.
  No fastbrick image is mapped to that LK. The default `fastbrick.img` was
  tried on it the same day, from Windows: all 10 flashes returned, so the
  exploit did not start and the Echo was not modified.
- `fastbrick-20221007.img` unlocked a radar on `63cb91b-20221007_073612`,
  2026-11-01, on the first flash: a locked 8149 reached TWRP 32 s after a 13 s
  fastbrick and rooted in place in 1 min 16 s. v1.0.0 gave that LK the default
  image, so this is the mapping v1.0.1 changed for every radar on 4929 to
  8149.
- `fastbrick-20220524.img` unlocked a radar on `59779ca-20220524_183401`,
  2026-11-01, on the first flash: a locked 5.5.5.4 reached TWRP 29 s after a
  13 s fastbrick, and the run installed 8149 over both slots and rooted it in
  3 min 54 s. That was the last of v1.0.1's five mappings to run on hardware,
  so **every image v1.0.1 rebuilt or added is now measured on an Echo**.
- amonet-radar's `bin/lk.bin` is radar's stock 5.5.5.4 LK, unmodified:
  356856 bytes equal to the first 356856 of that OTA's `lk.img`, whose last
  3592 bytes are zeros. v1.0.0 and v1.0.1 ship the same file. So radar's
  unlocked bootloader is a stock Fire OS 5 one, where biscuit's is a patched
  Fire OS 6 one, and `stock 5.5.5.4` skips both LK writes on a radar that
  amonet's chain has written.
- The rebuilt `radar-kaeru.bin` is on an Echo. A `bootrom` run on 2026-11-01
  reported the kaeru write as already right, so `expdb` held bytes equal to
  v1.0.1's image, and the only runs that could have put them there are that
  day's fastbrick unlocks, which run the same plan. Every unlocked boot of
  2026-11-01 came off it.
- The default `fastbrick.img` unlocks a radar on 4305, measured on 2026-10-29
  from stock fastboot: the fastbrick took 13 s, TWRP started 28 s later, and
  the run rooted 4305 in place in 1 min 11 s with no restart by hand. v1.0.1's
  rebuilt image did the same on 2026-11-01, in 13 s on its first flash and
  1 min 10 s to a rooted 4305. Their LK
  is `41fb3ce`, the same commit as biscuit's 4310 to 4315 LK. On biscuit, that
  LK is unlocked by the image its `63cb91b` LK gets, which amonet's own map
  does not give it. On radar, amonet's map does give it that image. 4315 shares
  the LK and the preloader, and is not measured on its own.
- The preloaders of one row differ between builds only in boot0's GPT, as on
  biscuit.
- No OTA raises an anti-rollback version, and none is higher than biscuit's.
  Each is read as biscuit's are, in [Anti-rollback](#anti-rollback).

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 4 | 2812928 | `78f671ba4540a70e760459ce54a1a5fa` | `f4ec7c909c610f1b915c5bc3e9e995b97d554b9ac99018818a0055a19cdd326e` |
| 3 | 1781760 | `669a952109fd134b4588afb719603fcf` | `76774007979064e329eb1fd6e87053b8ab72853680e9b370b51805bc13634bc0` |
| 2 | 1781760 | `13a2f357ddf719afccfb707a7f1668d2` | `15cd40caafa6cd8bb8c4e4ed173c973569a8a2b026235d81776ec888f1522c72` |
| 1 | 2641920 | `2ce20a3462ab227aa750c0f9c026d6d3` | `80e54029f5defc087ff14e5da27dd9739cbf9f684b2ed8bdc3803fd1b77db856` |

- 4 is the same image as biscuit's [3](#tee-images). Each radar TEE is
  numbered here, so a number in the table above is always radar's own.

### Partition hashes

[radar-partitions.csv](../firebreak/devices/radar-partitions.csv)
has the sha256 of the 5 partitions each OTA writes, for every build above,
read as biscuit's are.

- 5.5.5.4, 4305 and 4315 are block OTAs. As on biscuit, a radar that Amazon's
  updater installed matches their `/system` only if its eMMC reads erased
  blocks as zeros.
- The three readings below need what is inside `/system`, not its hash, and
  cover only the ten OTAs read before 2026-10-28. 4315, 4936 and 8149 are
  unread too and do not need the reading: `boot-root.zip` rooted each of them
  in place on a radar on 2026-10-29, in 1 min 11 s to 1 min 13 s, which is the
  stronger test.
- 8338, 8344 and 8349 need no reading either: `boot-root.zip` rooted each in
  place on a radar on 2026-11-01, in 9 s, 8 s and 9 s, which is the stronger
  test. So every radar build the zip can reach has now run it.
- Each of the nine Fire OS 6 builds among them has what biscuit's
  `boot-root.zip` changes: each file, one autoroot site in `sbin/adbd`, a
  `veritykeyid` boot command line, and verity metadata at the offset the zip
  computes.
- `boot-root.zip` patches the sepolicy with `magiskpolicy32`. If that fails,
  it falls back to a bundled policy, and only radar 6302's and 6813's stock
  policy, `8f6dd232a590337314bb372e84b84e77`, has one. Nothing here has run
  it on a radar.
- The stock sepolicy md5 of each of those nine: 4305 `d88b3344`, 4929
  `88d5111f`, 6199 to 6220 `59fb0d21`, 6302 and 6813 `8f6dd232`, 6425 and
  6436 `ac9825e8`. Build numbers do not follow release order: 6302 is Fire
  OS 6.4.6.6, and 6813 is 6.5.6.6.

### eMMC chips

Read as biscuit's are, and from `report` on 2026-10-28.

| chip | maker | date | boot0, boot1 | sectors | Echoes |
| --- | --- | --- | --- | --- | --- |
| `P1J94M` | Micron (`0xfe`) | 09/2017 | 1 MiB each | 7651328 | 1 |
| `FJ25AB` | Samsung (`0x15`) | 09/2017 | 4 MiB each | 7634944 | 1 |

- Both chips also turn up in biscuit, on other dates.
- **The two differ in capacity**, by 16384 sectors, so the last usable sector
  and the place of the backup table differ between them: 7634910 and 7634943
  on the `FJ25AB` one. A restore builds the table from the Echo's own rather
  than from a fixed one, which is what makes that safe.
- boot0 is 1 MiB on the `P1J94M` one and 4 MiB on the `FJ25AB` one, as on
  biscuit, and every stock `preloader.img` is 1 MiB, so the restore pads it
  with zeros to boot0's size.
- `report` also read `prv`, `pre_eol_info` and `life_time`; it now reads the
  last two only when the EXT_CSD read fails. The `FJ25AB` one
  read `0x2`, `01` and `0x01 0x01`, and the `P1J94M` one `00` and
  `0x00 0x00`. These say how worn the card is; neither is near its limit.
- An Echo with an 8 GB eMMC has been seen, and nothing about its chip or its
  table was written down. Running `report` once on one would fill this in.

## crown

The Echo Show 8 (1st Generation), whose OTAs give `ro.product.model` as `AEOCW`.
Read from every OTA ftvdb lists, and none is Fire OS 5. Their
`ro.build.version.name` starts at Fire OS 6.5.7.0: 8146 to 8151 name themselves
6574.1, as biscuit's 8146 also does, and 8848 and later name 6575.1. Crown's
build numbers are its own: its 6208, 6436, 8146 and 8149 are not biscuit's or
radar's builds of those numbers.
[unlocking.md](unlocking.md#echo-show-8-1st-generation) says why no route
reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK | fastbrick image |
| --- | --- | --- | --- | --- | --- |
| Fire OS 6 8848 to 8892 | `fbacd25-20260415_110052` | `8d92e82-20260415_110052` | [2](#tee-images-2) | 0x0001, 0x0102, 0x0001 | `fastbrick.img` |
| Fire OS 6 6074 to 8151 | `44072a3-20240709_164449` | `79a3b50-20231019_080950` | [1](#tee-images-2) | 0x0001, 0x0102, 0x0001 | `fastbrick.img` |

- **Fire OS 6575.1 brings crown's second bootloader set.** The 21 builds from
  6074 to 8151 ship one LK and one TEE; 8848 and later ship another of each, and
  a new preloader, all three built on 2026-04-15. The anti-rollback versions do
  not move: the new TEE is 0x0102, as the old one is.
- **Crown keeps that set from 8851 on, where checkers and cronos go back.**
  Both of those ship 8848's 2026-04-15 LK and TEE in 8848 alone and revert to
  the older pair from 8851 on, so a build number does not order their
  bootloaders. Crown's 8851, 8890 and 8892 are byte-identical to its 8848 in
  both images, read from the OTA, so the caveat those two carry does not apply
  here.
- Within one preloader commit the images differ only in boot0's GPT, as on
  biscuit: 87 bytes, all between offsets 1031696 and 1048155. Across the
  commits they differ in 254165 bytes from offset 4128 on, so 8848 carries new
  preloader code and not another GPT.
- Crown has one slot: one `boot` and one `lk`. Each OTA writes its TEE to both
  `tee1` and `tee2`. Its updater script also extracts `images/MBR` to the
  disk, but no OTA holds that file. The extract fails, the script does not
  check it, and nothing is written there.
- The PL version is 1, where biscuit's and radar's are 5. No OTA raises an
  anti-rollback version. Each is read as biscuit's are, in
  [Anti-rollback](#anti-rollback). After the string, crown's preloader runs
  the same code as radar's: the log call, the call that returns N, a store
  of N into the same field, and the same compare.
- amonet-crown v2.0.1's `profile.sh` gives every LK the default image,
  `fastbrick.img`. Its map of LK-specific images is empty.
- amonet-crown v2.0.1 writes the LK and TEE of the builds through 8151, byte
  for byte, and a preloader from 2019, `1fce15f-20190917_183143`, at PL
  version 1.
- amonet-crown v1.1.1 writes an LK from 2019, `4c6677c-20190328_014231`, at
  LK version 0, below the OTAs' 1. Its TEE is at 0x0103, above the OTAs'
  0x0102. Its preloader is `79a3b50-20231019_082513`, at PL version 1: the
  OTAs' commit, built 15 minutes later.
- Both amonet-crown releases zero RPMB before they write, so the versions RPMB
  held cannot stop the boot. This is read from their `main.py`, not seen on a
  crown.
- Once v1.1.1's TEE boots, RPMB can hold TEE version 0x0103. A later write of
  any OTA's TEE, at 0x0102, would then stop the boot unless RPMB is zeroed
  first. This is read from the anti-rollback check, not seen on a crown.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 2 | 2533376 | `f891b7fa9bf3b79f508d5bb11d1b6c72` | `8327c0cde2e371ab97e40eacb59a588b8d3ae45128845e77dad27c17fd2b9791` |
| 1 | 2533376 | `a5bf748b2351a424f5016cd45fbc0c26` | `fb8f7ee4de59aab1fea4b3fc99e76aa575bf46b1aef165ea367a1e44c6713c50` |

### Partition hashes

[crown-partitions.csv](../firebreak/devices/crown-partitions.csv)
has the sha256 of the 5 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every crown OTA is a block OTA. As on biscuit, a crown that Amazon's updater
  installed matches its `/system` hash only if its eMMC reads erased blocks as
  zeros. Amazon's updater erases and does not write 106,791 to 132,373 of the
  794,368 blocks, depending on the build.
- Every build has its own boot, `/system` and preloader hash. `/system` is
  3,253,731,328 bytes in every build.
- Crown has no slot suffix. Hash `boot`, `system`, `lk` and `tee1` by name,
  where biscuit's steps say to use the active slot.

## donut

The Echo Dot (3rd Generation) of 2018, model `AEODN`. Read from every OTA ftvdb
lists, and none is Fire OS 5. 2582 (Fire OS 6.5.3.7) and 2966 (6.5.4.1) were
also read, from URLs a donut's userdata still held, which Amazon's CDN still
serves. Its build numbers are its own, as crown's are, and they do not follow
release order: 6813 is Fire OS 6.5.6.6, where 6425 is 6.5.7.2.

The Echo Dot (3rd Generation) Refresh of 2019 is a different device, model
`AEOCP` and codename crumpet. [crumpet](#crumpet) covers it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 6176 to 8888, except 6813 | `6f7225e-20230407_013816` | `20231103_081354` | [3](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 6009 to 6086, and 6813 | `6f7225e-20230407_013816` | `20231103_081354` | [2](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 5531 | `6f7225e-20230407_013816` | `20231103_081354` | [4](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 4936 | `6f7225e-20230407_013816` | `20230726_074325` | [4](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 4769 and 4774 | `6f7225e-20230407_013816` | `20230607_222935` | [4](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 4655 | `0db8914-20221005_072344` | `20220323_070214` | [4](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 2966 | `8f1409d-20200425_065131` | `20191028_221405` | [1](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 2582 | `97660f3-20200211_195324` | `20191028_221405` | [1](#tee-images-3) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 1895 | `0d18cf4-20181206_233555` | `20181206_233555` | [1](#tee-images-3) | 0x0001, 0x0001, 0x0001 |

- The table has no fastbrick column. kamakiri-donut v1.0.0 ships no fastbrick
  image and no `profile.sh`, where every amonet release here ships both, so no
  LK of donut's chooses one.
- No donut preloader carries its commit as text, so `pl_build_desc` is the
  `Build Time` string alone, as crumpet's is. A donut in fastboot reports the
  commit as well, and
  [measurements.md](measurements.md#a-stock-echo-dot-3rd-generation-in-fastboot)
  says where the two readings meet. Six preloaders ship across the 29: 1895's,
  and one that 2582 and 2966 share, each of 147456 bytes, and four of 151552
  bytes. 4655 has one, 4769 and 4774 share
  one, 4936 has one, and 5531 and the twenty-one builds after it ship the same
  one byte for byte. 1895's preloader and its LK carry one timestamp between
  them. Where biscuit's and radar's preloaders of one row differ only in
  boot0's GPT, donut's five are five builds, so the rows above split where one
  row held several of them.
- Five LKs ship: 1895's, 2582's, 2966's, 4655's, and one in every build
  from 4769. Each is
  read as biscuit's are, in [Anti-rollback](#anti-rollback).
- Every version is 1. The PL version is 1 as crown's is, where biscuit's and
  radar's are 5, and the TEE version 0x0001 is the lowest here, which crumpet,
  doebrite, pascal and lidar carry too and biscuit, radar, crown and sonar do
  not. No OTA raises one.
- kamakiri-donut v1.0.0 writes the LK of 4769 and later byte for byte, and
  the TEE of 6176 and later byte for byte. Its preloader is in no OTA.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 4 | 2367488 | `e3cf83a0d0b5479147013427112a4a83` | `c6fad5635a8760bfb741b3cf2339abf582a4b509263aacc9445dca081bdf2eb6` |
| 3 | 2363392 | `3838fb54db104f8fe9799484afdd77e2` | `07cff71c598b7665f17c769b0504c8b7ad91647414c280b10a26be4ea5761194` |
| 2 | 2367488 | `5f0569a8c128a3288f962937a0a0fc10` | `01e61100d278854620561dd1a8b3d2a1d1b91999c83a6d6e0ffb60cdf9cb7d95` |
| 1 | 2301952 | `7db11fb38d534b993d80d10f5b9b7d64` | `d52ffd7e030898cb87a83db8ca572bd14b23e84a0c7e957edf5806499c975a14` |

- Each donut TEE is numbered here, so a number in the table above is always
  donut's own. TEE 3 is smaller than TEE 2 and newer. TEE 4 is the size of
  TEE 2 and older: it ships in 4655 to 5531, from 2023 and 2024.

### Partition hashes

[donut-partitions.csv](../firebreak/devices/donut-partitions.csv)
has the sha256 of the 6 partitions each OTA writes, for every build above,
read as biscuit's are.

- donut's payload names `tee1` and `tee2` as two partitions and writes the same
  TEE image to both, in every build. biscuit, radar, crown, sonar, checkers,
  cronos and rook each name one `tee` and have 5 rows a build, so donut has 6.
  The other sixteen devices here name two, galileo, hypnos and baklava name one
  as well, and bishop, knight, electra, macaroon, madeleine and persimmon name
  none at all. Their row counts are in the list above. The Builds table above
  keeps one TEE column because the two images are equal.
- Every donut OTA is an A/B payload OTA, 1895 included. So every hash is the
  one in its `payload.bin` manifest, and none carries the erased-block caveat
  the block OTAs of the seven devices here that ship them do: a donut that
  Amazon's updater installed matches these `/system` hashes whatever its eMMC
  returns for an erased block.
- `/system` is 1073741824 bytes in every build. Every build has its own boot
  and `/system` hash.
- Nothing here has looked inside a donut `/system`. `boot-root.zip` does root
  a donut in place, as it does a biscuit and a radar, read on three runs to
  8349, and the step after it needs a power cycle on two of the three.

### eMMC chips

No donut has been seen here, so nothing is read: no chip, no capacity and no
wear. Running `report` once on one would fill this in, as it did for radar.

- kamakiri-donut v1.0.0 carries a `gpt-donut.bin` of its own, whose table has
  16 partitions and a last usable sector of 7634910, which is the last usable
  sector of radar's `FJ25AB` Echo, on an eMMC of 7634944 sectors. It is the
  kit's table rather than one read off a donut, so it says
  what the kit would write and not what a donut carries.

## crumpet

The Echo Dot (3rd Generation) Refresh of 2019, model `AEOCP`. Read from every
OTA ftvdb lists, and none is Fire OS 5. Its build numbers are its own, and they
do not follow release order: 6813 is Fire OS 6.5.6.6, where 6562 is 6.5.7.3. No
kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 6176 to 8888, except 6813 | `6f7225e-20230407_002912` | `20231103_072325` | [4](#tee-images-4) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 6009 to 6086, and 6813 | `6f7225e-20230407_002912` | `20231103_072325` | [3](#tee-images-4) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 4955 | `6f7225e-20230407_002912` | `20230726_065225` | [2](#tee-images-4) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 4660 | `0db8914-20221005_064411` | `20220323_062523` | [2](#tee-images-4) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 4307 | `24eb7bc-20220827_065252` | `20220323_062523` | [2](#tee-images-4) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 3252 | `8f885ae-20210414_064357` | `20210326_040236` | [1](#tee-images-4) | `<not found>`, 0x0001, 0x0001 |

- The table has no fastbrick column, as donut's has none: no kit here ships a
  crumpet image.
- crumpet names no `preloader` partition. It names four, `brhgptpl_0` to
  `brhgptpl_3`, of 184320 bytes each, and each holds the whole boot0 area: a
  BRLYT header, then boot0's GPT, then the preloader at 0x8000, of 151552
  bytes. `pl_build_desc` and the PL version are read from that preloader, as
  the other devices' are read from their `preloader` partition.
- The four are one image written four times. They differ in 4 bytes, at
  0x100d, 0x1011, 0x101d and 0x1021, which hold 0 and 1, 4 and 5, 8 and 9, and
  12 and 13: the block each copy is written to. The GPT names them at LBA 0,
  1024, 2048 and 3072. So a hash of `brhgptpl_1` never equals a hash of
  `brhgptpl_0`, and comparing one against the other's is a false difference.
- Four preloaders ship across the 19, each 151552 bytes: 3252's, 4307's, which
  4660 shares, 4955's, and one in every build from 6009. None carries a
  commit, so `pl_build_desc` is a build timestamp alone, as donut's is. Where
  biscuit's and radar's preloaders of one row differ only in boot0's GPT,
  crumpet's four are four builds.
- The PL version is not read. The `[ANTI-ROLLBACK] Updating PL version`
  string that biscuit's, radar's and crown's PL versions are found through, in
  [Anti-rollback](#anti-rollback), is in no crumpet preloader, so the column
  says `<not found>` rather than a number. The TEE and LK versions are read as
  biscuit's are, and both are 0x0001 in every build, as donut's are. No OTA
  raises one.
- Four LKs ship: 3252's, 4307's, 4660's, and one in every build from 4955,
  which is sixteen of the nineteen. 3252's is 233472 bytes and the other
  three are 237568.
- crumpet's LK of 4955 and later and donut's of 4769 and later are built from
  one commit, `6f7225e`, 69 minutes apart. The images differ. Their preloaders
  pair up the same way: crumpet's `20230726_065225` against donut's
  `20230726_074325`, and crumpet's `20231103_072325` against donut's
  `20231103_081354`.
- No crumpet image is shared with any device here.
  [doebrite](#doebrite), [pascal](#pascal) and [croissant](#croissant) are
  built as crumpet is, down to one BRLYT header and one 18-partition GPT table
  across the four, and none shares a signed image with it.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 4 | 2363392 | `5c15c876381d399683555f04451be064` | `fa0ec8b8310f806ac99507848fa0ea3b0eb1574f96bb638f2464e6ff187a2ed6` |
| 3 | 2367488 | `dca5344caf741699adfe6da3a434a4ad` | `8b0dfbc020ec108d1e3eab043c95198994cd01c1f25b04d4ec8716bd4dcde85d` |
| 2 | 2367488 | `ace011b7e719b152e802429967231ccc` | `a1500f362bec395a8a95eadfcf6e22e85d92e589ecf11cb06abd231ef77476ac` |
| 1 | 2367488 | `485f3ba638fcb337c19f437aef5f01e8` | `68f9cbefa012b7aa955098c024cbb2ef8f0dee83a5e635d7e1d66a4c0439bff6` |

- Each crumpet TEE is numbered here, so a number in the table above is always
  crumpet's own. TEE 4 is the smallest and the newest, as donut's TEE 3 is.
  Every OTA writes its TEE to both `tee1` and `tee2`, and the two are equal in
  every build.

### Partition hashes

[crumpet-partitions.csv](../firebreak/devices/crumpet-partitions.csv)
has the sha256 of the 9 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every crumpet OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat the block
  OTAs do, as donut's do not.
- `/system` is 136626176 bytes in every build, the size doebrite, pascal and
  croissant ship. Every build has its own boot and `/system` hash.
- Every build has its own `brhgptpl` hashes, all four of them, because boot0's
  GPT carries a fresh disk GUID and 18 fresh partition GUIDs each time. The
  preloader inside is one of four images, so a changed `brhgptpl` hash is not
  a changed preloader.
- The GPT's own table is the same in every build: 18 partitions, with the same
  names, start and end LBAs and attributes, and the same type GUIDs. No crumpet
  OTA moves a partition. The table holds `lk_a`, `lk_b`, `boot_a` and `boot_b`,
  and no `system`, though the payload writes one.
- Nothing here has looked inside a crumpet, and no crumpet has been seen here.

## doebrite

The Echo Dot with Clock (3rd Generation) of 2019, model `AEODB`. Read from every
OTA ftvdb lists, and none is Fire OS 5. No kit here unlocks it, and no route
reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 6562 to 8888 | `6f7225e-20230406_233331` | `20231103_063546` | [1](#tee-images-5) | `<not found>`, 0x0001, 0x0001 |

- One row covers every build. One LK, one preloader and one TEE ship across
  them, so only `boot`, `/system` and boot0's GPT change from build to build.
  Whether that is the device's whole history or only what ftvdb lists is not
  known. ftvdb's doebrite records start in 2026, where its crumpet records reach
  back to 2021, and every doebrite build number is also one of crumpet's. So the
  catalog holds no doebrite OTA older than 6562, and what shipped on one before
  that is unread. Those are record dates, not build dates.
- doebrite is built as crumpet is, and read the same way: no `preloader`
  partition, four `brhgptpl` copies of 184320 bytes, the preloader at 0x8000,
  the same 4 bytes separating the copies, and the PL version not read.
  [crumpet](#crumpet) says what each part of that image is.
- **doebrite's BRLYT header and boot0's GPT table are crumpet's and pascal's,
  exactly.** The header is one sha256 across every OTA of the three devices, and
  the GPT holds the same 18 partitions, with the same names, start and end LBAs,
  attributes and type GUIDs. Only the disk and partition GUIDs differ, which are
  fresh in every build of any of them.
- Every signed image differs. No doebrite image is shared with any device
  here, in any build.
- doebrite's LK opens the `6f7225e` batch, the eleven LKs built from one
  commit in one sitting. [The 6f7225e batch](#the-6f7225e-batch) has them all.
- `/system` is 136626176 bytes in every build, as crumpet's is. `boot` is
  9912320 bytes in 6562 and 8149, and 9916416 in 8338 and later.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2363392 | `39ea6ae863482014706786ad7477451a` | `f68b5f3d1e20ef373f25544c01ed003bf36f215b5e1d2aff54987e8c26029bae` |

- Every OTA writes this TEE to both `tee1` and `tee2`, and the two are equal in
  every build. It is the size of crumpet's TEE 4 and a different image.

### Partition hashes

[doebrite-partitions.csv](../firebreak/devices/doebrite-partitions.csv)
has the sha256 of the 9 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every doebrite OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat the block
  OTAs do.
- The builds share one LK and one TEE, and each has a boot, a `/system` and four
  `brhgptpl` of its own. The preloader is not a row of its own: it is inside
  each `brhgptpl` already counted.
- Nothing here has looked inside a doebrite, and none has been seen here.

## pascal

The Echo (3rd Generation) of 2019, model `AEOPC`. Read from every OTA ftvdb
lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 6451 to 8888 | `6f7225e-20230407_015438` | `20231103_083025` | [4](#tee-images-6) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 5291 | `6f7225e-20230407_015438` | `20231103_083025` | [3](#tee-images-6) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 3376 | `8f885ae-20210414_073038` | `20210326_053500` | [2](#tee-images-6) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 2784 | `929e557-20190821_070043` | `20190821_070043` | [1](#tee-images-6) | `<not found>`, 0x0001, 0x0001 |

- pascal is built as crumpet is, and read the same way: no `preloader`
  partition, four `brhgptpl` copies of 184320 bytes, the preloader at 0x8000,
  and the PL version not read. [crumpet](#crumpet) says what each part of that
  image is.
- **pascal's BRLYT header and boot0's GPT table are crumpet's and doebrite's,
  exactly.** One sha256 for the header and one 18-partition table across all
  three devices, down to the type GUIDs. So the Echo (3rd Generation), the Echo
  Dot (3rd Generation) Refresh and the Echo Dot with Clock (3rd Generation)
  share one flash map and no signed image.
- The LKs and preloaders change together: 2784's, 3376's, and one in every build
  from 5291 on.
- 2784's and 3376's LKs are 233472 bytes and the one from 5291 is 237568.
  2784's preloader and its LK carry one timestamp between them,
  `20190821_070043`, as donut's 1895 do.
- `/system` is 136626176 bytes in every build, the size crumpet's and doebrite's
  are. Every build has its own boot and `/system` hash, and `boot` changes size.
- No pascal image is shared with any device here.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 4 | 2363392 | `e04ab413422696514d563bc917bd41a7` | `d71b7a3ea4173735f19bbf1a60de2687144fee86acd998a6be8e527426224cc6` |
| 3 | 2367488 | `cbd18aca908cf0b091869a511c3a9eb1` | `b31017d84104d0e49012b759429c5dc4466314d9c801da9328af37965bb99c67` |
| 2 | 2367488 | `cc5787edea44790d2ddec3c79bcf06b6` | `1049be52bb609b2357f4927db5ba0e806b4ee2a32a734df54f576dd9f26c0957` |
| 1 | 2367488 | `de084eb7df469d08e23c9a2dc3bb93c1` | `70bcdf6f5a5ed94a51245be3a2ffd3e5eed848d65a466da5f069ad4bf2160e6d` |

- Each pascal TEE is numbered here, so a number in the table above is always
  pascal's own. Every OTA writes its TEE to both `tee1` and `tee2`, and the two
  are equal in every build.

### Partition hashes

[pascal-partitions.csv](../firebreak/devices/pascal-partitions.csv)
has the sha256 of the 9 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every pascal OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat the block
  OTAs do.
- Every build has its own `brhgptpl` hashes, all four of them, because boot0's
  GPT carries a fresh disk GUID and 18 fresh partition GUIDs each time, as on
  crumpet and doebrite. A changed `brhgptpl` hash is not a changed preloader.
- Nothing here has looked inside a pascal, and none has been seen here.

## sonar

The Echo Plus (1st Generation) of 2017, model `AEOSN`. Read from every OTA ftvdb
lists, and none is Fire OS 6: sonar, [rook](#rook), [bishop](#bishop) and
[knight](#knight) are the four devices here still shipping Fire OS 5. No kit
here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 5.5.6.9, 5.5.6.9-9181 | `bfc30ee-20220824_171617` | `76efe0c-20221121_173834` | [1](#tee-images-7) | 0x0005, 0x0102, 0x0001 |

- Both builds ship one LK and one TEE. Their preloaders differ in 87 bytes, all
  of them in boot0's GPT at the end of the image, so the preloader code is one
  build: `76efe0c-20221121_173834`. This is biscuit's and radar's pattern, not
  crumpet's.
- sonar's anti-rollback versions are biscuit's and radar's too, 0x0005, 0x0102
  and 0x0001. crown carries that same TEE version at a PL version of 1, and
  donut, crumpet, doebrite, pascal and lidar carry 0x0001 for the TEE. Each is
  read as biscuit's are, in [Anti-rollback](#anti-rollback).
- ftvdb lists two builds of Fire OS 5.5.6.9, 690918020 and 690918120. Their
  `ro.build.lab126.build` are 9180 and 9181, so the CSV names the second
  `Fire OS 5.5.6.9-9181`, as biscuit's two 5.5.0.3 builds are named.
- No sonar image is shared with any device here.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2641920 | `5bee3491efcacedc862567311ebbc3f0` | `b42d0726058471c9d1dc8e0cac09270709264de004cb7585115435ce92e68eaa` |

### Partition hashes

[sonar-partitions.csv](../firebreak/devices/sonar-partitions.csv) has the sha256
of the 5 partitions each OTA writes, for every build above, read as biscuit's
are.

- Both sonar OTAs are block OTAs, as biscuit's, radar's, crown's, checkers'
  and cronos' are. So a sonar that Amazon's updater installed matches its
  `/system` hash only if its flash reads erased blocks as zeros, as on
  biscuit.
- `/system` is 1073676288 bytes in every build, and `boot` 7534592. Each build
  has its own boot, `/system` and preloader hash.
- sonar names one `tee`, so it has 5 rows a build.
- Nothing here has looked inside a sonar, and none has been seen here.

## lidar

The Echo Plus (2nd Generation) of 2018, model `AEOLR`. Read from every OTA ftvdb
lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 8149 to 8888 | `6f7225e-20230407_030004` | `20231103_093456` | [1](#tee-images-8) | 0x0001, 0x0001, 0x0001 |

- lidar names a `preloader` partition, as biscuit, radar, crown, donut and
  sonar do, and `tee1` and `tee2`, as donut does. So it has 6 rows a build and
  needs none of crumpet's boot0 reading.
- Its preloader is 151552 bytes, the size crumpet's and doebrite's are and the
  size donut's four later ones are, and carries no commit, so `pl_build_desc`
  is the `Build Time` string alone, as every donut row's is.
- **Its PL version reads 0x0001.** crumpet's, doebrite's, pascal's,
  croissant's and cronos' cannot be read at all, because the string their
  versions would be found through is absent; lidar's is there, so the row
  carries a number where theirs carry `<not found>`.
- Every build ships one LK, one preloader and one TEE, so only `boot` and
  `/system` change between them. `/system` is 1283457024 bytes in all three, and
  `boot` 10350592.
- No lidar image is shared with any device here.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2248704 | `9ca9d409ea36a3a5aa31681fd522556a` | `28eec7cfb167a6fcd120b4bf76510cccbf144bcab0e80c76b2fca5f61d026d42` |

- Every OTA writes this TEE to both `tee1` and `tee2`, and the two are equal in
  every build. At 2248704 bytes it is the size cupcake's TEE 3, octave's and
  pablo's take.

### Partition hashes

[lidar-partitions.csv](../firebreak/devices/lidar-partitions.csv) has the sha256
of the 6 partitions each OTA writes, for every build above, read as biscuit's
are.

- All three lidar OTAs are A/B payload OTAs, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a lidar, and none has been seen here.

## The u-boot devices

laser, brownie, ganache, cannoli, cheesecake and churro ship no `preloader`
partition and no build description of the kind the sections above read. They
wrap `uboot`, the TEE and, on cannoli, cheesecake and churro, `scp` and
`mcupm` in FIT images, each of which carries a `timestamp` property rather
than a `commit-timestamp` string. `survey` reports the timestamp on each FIT image's
root node, as a `uboot_build_time` line and the rest, and those are the columns
their Builds tables carry.

- cannoli's, cheesecake's and churro's FIT images are signed, and a signature
  node carries a `timestamp` of its own: the signing time, 3 seconds to 18
  hours after the build in the images read here. Only the root node's is read,
  so a column here is always a build time.
- **They have no anti-rollback line.** The `[ANTI-ROLLBACK] Updating PL
  version` string the PL version is read through is in none of these images,
  and neither is an LK version trailer. `survey` does find `EET KTM` inside the
  TEE's FIT and would read a version from it, but the values that come back are
  not the 0x0001 to 0x0104 every other device here reports, so the header is
  being matched inside wrapped data and no TEE version is published for these
  six.
- The LK is not a partition of its own except on laser, where `lk` holds an
  `EMMC_BOOT` image. On the other five, boot0 wraps it: four `brhgptlk` copies,
  byte-identical to each other in every build, holding their GPT at 0x800.
  brownie's and ganache's open `BOOTLOADER!`, as crumpet's `brhgptpl` does, and
  cannoli's, cheesecake's and churro's open `NANDCFG!`.
- `reserve_0` to `reserve_2`, on the five with `brhgptlk`, are 4096 bytes of
  zeros. One hash covers every one of them, on every build of every device. It
  is one of the four images more than one device here shares, with biscuit's
  and radar's TEE, athena's and theia's `spmfw`, and the `logo` cypress ships
  from build 6566 on and hoya and sycamore from 7080 on.
- **Six u-boots were built on one day**, 2024-07-25, between 07:01 and 09:27:
  brownie's, cannoli's, churro's, laser's, cheesecake's and ganache's, in that
  order. laser's, brownie's and ganache's TEEs are one batch too, on
  2025-08-14 between 06:58 and 08:11, and the TEE cannoli ships in 6562 and
  7577, churro's and cheesecake's are another, on 2024-03-08 between 08:01 and
  08:40. cannoli is the only one of the six whose `uboot` changes across its
  builds.

## laser

The Echo (4th Generation) of 2020, model `AEOLS`. Read from every OTA ftvdb
lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches it.
Its OTAs name themselves `laser_mt8512`, so the SoC is an MT8512.

### Builds

| ships in | `uboot_build_time` | `tee_build_time` |
| --- | --- | --- |
| Fire OS 6 6562 to 8888 | `20240725_084626` | `20250814_073131` |

- laser is the first device here with a `uboot` partition, and it is read as
  the [u-boot devices](#the-u-boot-devices) are.
- It names no `preloader` and no boot0 copies. Its `lk` partition holds an
  `EMMC_BOOT` image of 192512 bytes, which carries no build description and no
  LK version trailer, so nothing above describes it. Its hash in the CSV is all
  that identifies it.
- One LK, one `uboot` and one TEE ship across every build, so only `boot` and
  `/system` change. `/system` is 1048576000 bytes in every build, and `boot`
  changes size.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 512000 | `782fc3d36d1a5bd8dbf0698b3a4591b6` | `0b065a5defc2e14c71711cdfd7d9dfcf461c2de5d2c11e1710f64c0141907cd9` |

### Partition hashes

[laser-partitions.csv](../firebreak/devices/laser-partitions.csv)
has the sha256 of the 6 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every laser OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat the block
  OTAs do.
- Nothing here has looked inside a laser, and none has been seen here.

## brownie

The Echo Dot (4th Generation) of 2020, model `AEOBN`. Read from every OTA ftvdb
lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches it.
Its OTAs name themselves `brownie_mt8512_nand`, so the SoC is an MT8512 and the
flash is NAND.

### Builds

| ships in | `uboot_build_time` | `tee_build_time` |
| --- | --- | --- |
| Fire OS 6 6562 to 8888 | `20240725_070147` | `20250814_065849` |

- brownie is read as the [u-boot devices](#the-u-boot-devices) are. It names
  four `brhgptlk` copies of 237568 bytes, a `uboot`, and no `preloader` and no
  `lk`: boot0 wraps the LK here, where crumpet's `brhgptpl` wraps the
  preloader. The image opens `BOOTLOADER!` as crumpet's does, and holds its GPT
  at 0x800 rather than 0x3000.
- **The four copies are byte-identical in every build**, where crumpet's differ
  in the 4 bytes that hold the destination block. So one hash covers all four.
- One `uboot` and one TEE ship across every build, and one set of `brhgptlk`
  copies, so only `boot` and `/system` change. `/system` is 124944384 bytes in
  every build.
- `reserve_0`, `reserve_1` and `reserve_2` are 4096 bytes of zeros, one hash
  across every build of every device here that names them. They are padding,
  not data.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 512000 | `6ac7acd850c75572309cb141ad68e0c5` | `4c02dc7230510933b346df2dda972fc9eb36739aa76cc315aeefdea743cf31f1` |

### Partition hashes

[brownie-partitions.csv](../firebreak/devices/brownie-partitions.csv)
has the sha256 of the 12 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every brownie OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a brownie, and none has been seen here.

## ganache

The Echo Dot with Clock (4th Generation) of 2020, model `AEOGN`. Read from every
OTA ftvdb lists, and none is Fire OS 5. No kit here unlocks it, and no route
reaches it. Its OTAs name themselves `ganache_mt8512_nand`, as brownie's do.

### Builds

| ships in | `uboot_build_time` | `tee_build_time` |
| --- | --- | --- |
| Fire OS 6 6562 to 8888 | `20240725_092739` | `20250814_081115` |

- ganache is brownie's clock variant and is built the same way: four
  `brhgptlk` copies of 237568 bytes, byte-identical to each other, a `uboot`,
  three zeroed `reserve` partitions, and no `preloader` and no `lk`. It is read
  as the [u-boot devices](#the-u-boot-devices) are.
- **Its images are not brownie's.** Every signed image differs, though every
  partition but `boot` is the size brownie's is, `/system` included at
  124944384 bytes. ganache's `boot` is the smaller of the two. The pairing is
  doebrite's and crumpet's again, one generation on.
- One `uboot` and one TEE ship across every build, so only `boot` and `/system`
  change.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 512000 | `4dd0d1c2934f5c58d90afcec1428f845` | `b35ebce3e721c2e2ef37d3429291f1b8098a6f36186b483de4c958947da9cb5b` |

### Partition hashes

[ganache-partitions.csv](../firebreak/devices/ganache-partitions.csv)
has the sha256 of the 12 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every ganache OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a ganache, and none has been seen here.

## cannoli

The Echo Dot (5th Generation) of 2022, model `AEOCA`. Read from every OTA ftvdb
lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `uboot_build_time` | `tee_build_time` | `scp_build_time` | `mcupm_build_time` |
| --- | --- | --- | --- | --- |
| Fire OS 6 8149 to 8888 | `20260407_032735` | `20260407_032753` | `20250924_152946` | `20220314_214943` |
| Fire OS 6 7577 | `20260529_044925` | `20240308_080103` | `20250924_152946` | `20220314_214943` |
| Fire OS 6 6562 | `20240725_072359` | `20240308_080103` | `20250924_152946` | `20220314_214943` |
| Fire OS 6 4936 | `20230921_191115` | `20230810_072707` | `20230818_152703` | `20220314_214943` |

- cannoli is the first device here with `scp` and `mcupm` partitions, both FIT
  images like `uboot` and the TEE. It is read as the
  [u-boot devices](#the-u-boot-devices) are.
- Its boot0 copies open `NANDCFG!`, not `BOOTLOADER!` as brownie's and crumpet's
  do, and the four are byte-identical in every build. They are 245760 bytes in
  4936 and 6562, and 249856 from 7577 on.
- **7577's `uboot` is newer than 8149's and later**, `20260529_044925` against
  `20260407_032735`, though 7577 is the lower build number and the older Fire
  OS version. So a build number does not order the bootloaders.
- `mcupm` is one image in every build, from 2022. `scp` is two: 4936's and one
  in every build from 6562.
- Its `uboot`, its TEE and its `brhgptlk` copies change between builds.
  `/system` is 131088384 bytes in every build.
- `reserve_0` to `reserve_2` are 4096 bytes of zeros, as brownie's are.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 3 | 647168 | `ea466f7bd6d9b2c73260d5d01c659384` | `b3be918bb0e3dd74e5e7b436809bfd83b9667e9ce58c0081e29aa8d78e7199d6` |
| 2 | 647168 | `8cec63a6dc474030ccb0d19a321d8059` | `6cc5adc7c4afee908de2cfd5bfb4c0496aad264c5d85f8435ea5eaa56f937d39` |
| 1 | 634880 | `1c8fd123f7e823474178ae5eb9fb708a` | `fa265dce25b50661da6d2af86fbcfe33b27933ea45cba4632221b7d35cbd10e6` |

- Each cannoli TEE is numbered here, so a number is always cannoli's own. TEE 1
  ships in 4936, TEE 2 in 6562 and 7577, and TEE 3 from 8149. Every OTA writes
  its TEE to both `tee1` and `tee2`, and the two are equal in every build.

### Partition hashes

[cannoli-partitions.csv](../firebreak/devices/cannoli-partitions.csv)
has the sha256 of the 14 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every cannoli OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a cannoli, and none has been seen here.

## cheesecake

The Echo Dot with Clock (5th Generation) of 2022, model `AEOCZ`. Read from every
OTA ftvdb lists, and none is Fire OS 5. No kit here unlocks it, and no route
reaches it.

### Builds

| ships in | `uboot_build_time` | `tee_build_time` | `scp_build_time` | `mcupm_build_time` |
| --- | --- | --- | --- | --- |
| Fire OS 6 6562 to 8888 | `20240725_090705` | `20240308_084051` | `20250924_152946` | `20220314_215607` |

- cheesecake is cannoli's clock variant and carries the same partitions,
  `scp` and `mcupm` included, with boot0 copies that open `NANDCFG!` and are
  byte-identical to each other. It is read as the
  [u-boot devices](#the-u-boot-devices) are.
- **Its images are not cannoli's**, and the build stamps sit beside cannoli's:
  its `scp` carries cannoli's stamp to the second, 2025-09-24 15:29:46, though
  the image is not cannoli's, and its `mcupm` is stamped 6 minutes 24 seconds
  after cannoli's. ganache pairs with brownie the same way.
- One of everything but `boot` and `/system` ships across every build. `/system`
  is 131088384 bytes in every build, and `boot` changes size.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 647168 | `eec080091894dafc600bba39b1803345` | `bbf5c171464eed2f8ed2639f4c562a3c6bf9151a70bf4cc83240baddb7e114a5` |

### Partition hashes

[cheesecake-partitions.csv](../firebreak/devices/cheesecake-partitions.csv)
has the sha256 of the 14 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every cheesecake OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a cheesecake, and none has been seen here.

## churro

The Echo Pop (1st Generation) of 2023, model `AEOCO`. Read from every OTA ftvdb
lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `uboot_build_time` | `tee_build_time` | `scp_build_time` | `mcupm_build_time` |
| --- | --- | --- | --- | --- |
| Fire OS 6 6562 to 8888 | `20240725_082159` | `20240308_082058` | `20250924_152946` | `20220814_214919` |

- churro carries cannoli's partitions, `scp` and `mcupm` included, with four
  `brhgptlk` copies that open `NANDCFG!`, are byte-identical to each other and
  hold their GPT at 0x800. It is read as the
  [u-boot devices](#the-u-boot-devices) are.
- **Its images are its own.** No image here is cannoli's or cheesecake's,
  though its `brhgptlk` copies are 249856 bytes, the size cannoli's take from
  7577 on, where cheesecake's are 245760.
- **Three devices stamp one second.** Its `scp` carries 2025-09-24 15:29:46,
  the stamp cannoli's and cheesecake's carry, and the three images differ. Its
  `mcupm` is its own, from 2022-08-14, five months after theirs.
- One of everything but `boot` and `/system` ships across every build. `/system`
  is 131088384 bytes in every build, and `boot` changes size.
- `reserve_0` to `reserve_2` are 4096 bytes of zeros, as brownie's are.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 647168 | `30e3eaa01407932ccb924123e1de321a` | `064d2aa419f807e3b242e97be63cdd76fb0beeca4f104aa9c19db8e6777047f4` |

### Partition hashes

[churro-partitions.csv](../firebreak/devices/churro-partitions.csv)
has the sha256 of the 14 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every churro OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a churro, and none has been seen here.

## checkers

The Echo Show 5 (1st Generation) of 2019, model `AEOCH`. Read from every OTA
ftvdb lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches
it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 8848 | `fbacd25-20260415_104418` | `8d92e82-20260415_104418` | [3](#tee-images-15) | 0x0001, 0x0103, 0x0001 |
| Fire OS 6 6086 to 8892, except 8848 | `44072a3-20240709_170103` | `79a3b50-20231019_082513` | [2](#tee-images-15) | 0x0001, 0x0103, 0x0001 |
| Fire OS 6 2264 | `cd178e6-20190703_190118` | `d14f08f-20190512_232119` | [1](#tee-images-15) | 0x0001, 0x0102, 0x0001 |

- checkers is the second screen here, after crown. Its OTAs are block
  OTAs, read exactly as biscuit's are: `boot.img`, `images/lk.bin`,
  `images/preloader.img`, `images/tz.img` and `system.new.dat`, so 5 rows a
  build.
- **8848 carries a newer bootloader than 8851, 8890 and 8892.** All four are
  Fire OS 6575.1, and 8848's LK and preloader are built on 2026-04-15 where
  the other three ship the LK of 2024-07-09. So a build number does not order
  the bootloaders, as it does not on cannoli.
- 8848's LK and preloader carry one timestamp, `20260415_104418`, under two
  commits, as cronos' 8848 row and biscuit's 5.5.5.4 row do. No other row here
  pairs its two that way.
- The TEE version rises from 0x0102 to 0x0103 between 2264 and 6086. The PL
  and LK versions are 0x0001 in every build.
- The preloaders of one row differ between builds only in boot0's GPT, as on
  biscuit, so each build has a preloader hash of its own.
- `/system` is 3253731328 bytes in every build, the size crown's is.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 3 | 2516992 | `e81f25b4efb1559f0acc4b8c9d0bf533` | `53958b83cf1b924c2f60e3555ec4f4663e3545b15c16991eaa98b740b2a691c7` |
| 2 | 2533376 | `df1a7fd1936fab4b06cf73cd06089813` | `731799f3a23aca6e8660171d0ccb5f8802f0130a7a6f18d5e65b98f1560de12b` |
| 1 | 2937856 | `5ca23a1ad4ec2dcfa3764a1ca3d4463c` | `5cb056cb345495314e831aeb455c47d0ef027c956301b5f586886e1b8029098f` |

- Each checkers TEE is numbered here, so a number in the table above is always
  checkers' own. TEE 1, of 2264, is the largest TEE here but rook's three.

### Partition hashes

[checkers-partitions.csv](../firebreak/devices/checkers-partitions.csv)
has the sha256 of the 5 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every checkers OTA is a block OTA, so its `/system` hash is the image the
  OTA builds and carries the erased-block caveat biscuit's do.
- Nothing here has looked inside a checkers, and none has been seen here.

## croissant

The Echo Flex of 2019, model `AEOCR`. Read from every OTA ftvdb lists, and none
is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 6176 to 8888 | `6f7225e-20230407_010559` | `20231103_074138` | [4](#tee-images-16) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 6009, 6071 | `6f7225e-20230407_010559` | `20231103_074138` | [3](#tee-images-16) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 5413, 5555 | `6f7225e-20230407_010559` | `20231103_074138` | [2](#tee-images-16) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 4390, 4660 | `0db8914-20221005_065716` | `20220323_063735` | [2](#tee-images-16) | `<not found>`, 0x0001, 0x0001 |
| Fire OS 6 3471 | `8f885ae-20210414_065622` | `20210326_035108` | [1](#tee-images-16) | `<not found>`, 0x0001, 0x0001 |

- croissant is built as crumpet is: no `preloader` partition, four `brhgptpl`
  copies of 184320 bytes holding the preloader at 0x8000, and 9 rows a build.
  It is read as [crumpet](#crumpet) is, down to the four copies differing only
  in the block each is written to, so no hash of one copy equals another's.
- Its PL version is not read, for the reason crumpet's is not, so the column
  says `<not found>`. The TEE and LK versions are 0x0001 in every build.
- The preloader descriptions are `20210326_035108` in 3471, `20220323_063735` in
  4390 and 4660, and `20231103_074138` from 5413 on. None carries a commit, as
  crumpet's and donut's do not.
- The LKs are 3471's of 233472 bytes, 4390's, which 4660 shares, and one in
  every build from 5413 on, both 237568 bytes.
- croissant's LK of 5413 and later is one of the `6f7225e` batch
  [below](#the-6f7225e-batch).
- `/system` is 136626176 bytes in every build, the size crumpet's is, and `boot`
  changes size.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 4 | 2363392 | `4f014407840bb4a1b22d9b8e9c765999` | `ad5bd0f1c3a31afa6c43e3b9ed47fbc51aeceab5261e94301c68e133944c7190` |
| 3 | 2367488 | `040d03d0406b4942145e4ba31e1b12e5` | `301400a0ff9b6c46def815a2963fe7ea847957fc4486eb6fb349537888135c12` |
| 2 | 2367488 | `d65a4a552539e78fb1b12d669291747b` | `105fc61731765112e9a4d23294d6ef641a94d20240eacb83fdb624773ea0eda9` |
| 1 | 2367488 | `676ab4d44c076501e9998514d33492f1` | `ca268044743f60c1dfc5093d400d5096cb174aafdca62a90d90030c74633610e` |

- Each croissant TEE is numbered here, so a number in the table above is always
  croissant's own. TEE 4 is the smallest and the newest, as crumpet's TEE 4 is.
  Every OTA writes its TEE to both `tee1` and `tee2`, and the two are equal in
  every build.

### Partition hashes

[croissant-partitions.csv](../firebreak/devices/croissant-partitions.csv)
has the sha256 of the 9 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every croissant OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a croissant, and none has been seen here.

## cupcake

The Echo Input of 2018, model `AEOCK`. Read from every OTA ftvdb lists, and none
is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 6173 to 8888 | `6f7225e-20230407_012241` | `20231103_075849` | [3](#tee-images-17) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 5999 to 6086 | `6f7225e-20230407_012241` | `20231103_075849` | [2](#tee-images-17) | 0x0001, 0x0001, 0x0001 |
| Fire OS 6 5411 | `6f7225e-20230407_012241` | `20231103_075849` | [1](#tee-images-17) | 0x0001, 0x0001, 0x0001 |

- cupcake is read as [donut](#donut) is: a `preloader` partition, an `lk`, and
  one TEE written to both `tee1` and `tee2`, so 6 rows a build.
- **One LK and one preloader ship in every build**, so only `boot`, `/system`
  and the TEE ever change. Its preloader is 151552 bytes and carries a build
  timestamp with no commit, as donut's later ones do.
- Only the TEE separates the rows above: the bootloader row is one row for every
  build cupcake has.
- `/system` is 1073741824 bytes in every build, and `boot` changes size.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 3 | 2248704 | `eae8fc9250b5371e045a2bf5eb6251c3` | `123352761da6491d167332e06718d3d6c9e68739f4c7acbc1969026bc877818b` |
| 2 | 2252800 | `4857494faa4af07b538c07fe4d7f082f` | `7b80698578684be311660626bda94f39ce7fec9d2fa1635d0555c30529b54745` |
| 1 | 2252800 | `789a4a1777be3b5c3fae634e1658a77d` | `2bc1ebfb7d9081391268992b8ba7bb14159ad81785dc389951066ff45487f86a` |

- Each cupcake TEE is numbered here, so a number in the table above is always
  cupcake's own. Every OTA writes its TEE to both `tee1` and `tee2`, and the two
  are equal in every build.

### Partition hashes

[cupcake-partitions.csv](../firebreak/devices/cupcake-partitions.csv)
has the sha256 of the 6 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every cupcake OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a cupcake, and none has been seen here.

## octave

The Echo Studio (1st Generation) of 2019, model `AEOOT`. Read from every OTA
ftvdb lists, and none is Fire OS 5. No kit here unlocks it, and no route reaches
it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 8149 to 8888 | `6f7225e-20230407_021107` | `20231103_084705` | [1](#tee-images-18) | 0x0001, 0x0001, 0x0001 |

- octave is read as [donut](#donut) is, so 6 rows a build.
- One LK, one preloader and one TEE ship across every build, so only `boot` and
  `/system` change.
- `/system` is 1711276032 bytes in every build, the largest of any speaker
  here. `boot` is 10350592 bytes in every build and differs in content.
- 8363 ships on octave and [pablo](#pablo), and on no other device here.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2248704 | `2dff05032948c5f3dec38c6c49910733` | `c122d47990dbef978ae2ee9d1118667bcca4e0cb2d69d049c7836c3285c821ae` |

### Partition hashes

[octave-partitions.csv](../firebreak/devices/octave-partitions.csv)
has the sha256 of the 6 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every octave OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside an octave, and none has been seen here.

## pablo

The Echo Sub of 2018, model `AEOPB`. Read from every OTA ftvdb lists, and none
is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 8149 to 8888 | `6f7225e-20230407_022624` | `20231103_090209` | [1](#tee-images-19) | 0x0001, 0x0001, 0x0001 |

- pablo is read as [donut](#donut) is, so 6 rows a build.
- One LK, one preloader and one TEE ship across every build, so only `boot` and
  `/system` change.
- `/system` is 1073741824 bytes in every build and `boot` is 10334208, the
  sizes [sapphire](#sapphire) and [kyanite](#kyanite) carry. No image is
  shared with either.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2248704 | `8cabf9e0d117e9510ebf6e066c4b74cb` | `0a8db67ca0bb97cd0b13444a62b0050328096533d12670a251fbdce725b6d0c0` |

### Partition hashes

[pablo-partitions.csv](../firebreak/devices/pablo-partitions.csv)
has the sha256 of the 6 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every pablo OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a pablo, and none has been seen here.

## sapphire

The Echo Link of 2018, model `AEOSP`. Read from every OTA ftvdb lists, and none
is Fire OS 5. kamakiri-sapphire v1.0.0 unlocks it, and `unlock fireos6` roots
it on 5411; [unlocking.md](unlocking.md#echo-link) has what was read and run on
two Links. [apnar](https://github.com/apnar) maintains firebreak's support for
it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 5411 | `6f7225e-20230407_000633` | `20231103_070703` | [1](#tee-images-20) | 0x0001, 0x0001, 0x0001 |

- sapphire is read as [donut](#donut) is, so 6 rows a build.
- `/system` is 1073741824 bytes and `boot` is 10334208.
- An Echo Link that never took an update carries LK
  `6da5d5d-20181019_052502` and a preloader built `20181019_052502`, both
  signed for the Link. No OTA ships either. kamakiri-sapphire's preloader is
  that one, byte for byte, and its LK is 5411's.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2252800 | `c3eef144f6dd123282e12f9e8b77ec98` | `97215757241aa3839b63d21f8157ddf1d78f043b8416e45fb0bc736bdc6b9381` |

### Partition hashes

[sapphire-partitions.csv](../firebreak/devices/sapphire-partitions.csv)
has the sha256 of the 6 partitions the OTA writes, read as biscuit's are.

- The sapphire OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Two Links have been read here by hand, and one has run every command
  through firebreak: [unlocking.md](unlocking.md#echo-link).

## kyanite

The Echo Link Amp of 2019, model `AEOKY`. Read from every OTA ftvdb lists, and
none is Fire OS 5. No kit here unlocks it, and no route reaches it.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 5411 | `6f7225e-20230406_235021` | `20231103_065214` | [1](#tee-images-21) | 0x0001, 0x0001, 0x0001 |

- kyanite is sapphire's amplified variant and is read as [donut](#donut) is, so
  6 rows a build.
- **Every partition is the size sapphire's is**, `/system` at 1073741824 and
  `boot` at 10334208 included, and no image is shared with sapphire. The
  pairing is brownie's and ganache's, two generations earlier.
- Its LK is the second of the `6f7225e` batch [below](#the-6f7225e-batch), 16
  minutes before sapphire's.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 1 | 2252800 | `7b49b5577ee5f996b348df37b0f0400a` | `d14b3434ac5ec9817dfcdf49c59d7e2aa2b85731acebf763f10471fc9e295c23` |

### Partition hashes

[kyanite-partitions.csv](../firebreak/devices/kyanite-partitions.csv)
has the sha256 of the 6 partitions the OTA writes, read as biscuit's are.

- The kyanite OTA is an A/B payload OTA, so every hash is the one in its
  `payload.bin` manifest, and none carries the erased-block caveat.
- Nothing here has looked inside a kyanite, and none has been seen here.

## cronos

The Echo Show 5 (2nd Generation) of 2021, model `AEOCN`. Read from every OTA
ftvdb lists, and none is Fire OS 5. amonet-cronos v2.0.2 unlocks it, and
`unlock` roots 8892: [unlocking.md](unlocking.md#echo-show-5-2nd-generation) has
the route.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 6 8848 | `fbacd25-20260415_111709` | `8d92e82-20260415_111709` | [2](#tee-images-22) | `<not found>`, 0x0104, 0x0103 |
| Fire OS 6 6208 to 8892, except 8848 | `44072a3-20240709_162755` | `79a3b50-20231019_075356` | [1](#tee-images-22) | `<not found>`, 0x0104, 0x0103 |
| Fire OS 6 5411 | `3c87b1c-20220128_013456` | `79a3b50-20231019_075356` | [1](#tee-images-22) | `<not found>`, 0x0104, 0x0103 |

- cronos is checkers' successor and ships the same block OTAs, read as
  biscuit's are, so 5 rows a build.
- **Its anti-rollback versions are the highest here.** The TEE reports 0x0104
  where no other device passes 0x0103, and the LK reports 0x0103 where every
  other device that publishes an LK version reports 0x0001. Both hold in every
  build.
- Its PL version is not read: the `[ANTI-ROLLBACK] Updating PL version` string
  is in no cronos preloader, so the column says `<not found>` though the OTA
  is a block OTA and carries `images/preloader.img` whole.
- **8848 again carries the newer bootloader**, as on checkers: an LK and a
  preloader of 2026-04-15 against the 2024-07-09 LK that 8851 to 8892 ship,
  with one timestamp under two commits. checkers builds its pair 32 minutes
  earlier than cronos builds its own.
- checkers, cronos and crown share the preloader commit `79a3b50` and the LK
  commit `44072a3`, and no image. All three build that LK in one sitting on
  2024-07-09: cronos at 16:27:55, crown at 16:44:49, checkers at 17:01:03.
  checkers and cronos also share `fbacd25`.
- `/system` is 3253731328 bytes in every build, the size crown's and checkers'
  are, and `boot` changes size.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 2 | 2533376 | `d2d8a8cfc9a6df9cb85dfe8ec0a8ca02` | `fae5e34f31f2193284e6b939a9b8ef8ba930f580a751d4122586de202b1154d6` |
| 1 | 2533376 | `34aa34b163bf7e16b971b73ad74897dc` | `948da48fe99de97542840760e8008c024b8a1a5a2f20b7311ad97b5f80694ed4` |

- Each cronos TEE is numbered here, so a number in the table above is always
  cronos' own. The two are the same size, and that size is checkers' TEE 2.

### Partition hashes

[cronos-partitions.csv](../firebreak/devices/cronos-partitions.csv)
has the sha256 of the 5 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every cronos OTA is a block OTA, so its `/system` hash is the image the OTA
  builds and carries the erased-block caveat biscuit's do.
- One cronos has been unlocked and rooted here:
  [unlocking.md](unlocking.md#echo-show-5-2nd-generation)
  has what was read on it.

## The 6f7225e batch

Eleven LKs here carry commit `6f7225e`, built one after another over 3 hours
26 minutes on 2023-04-06 and 2023-04-07:

| built | device |
| --- | --- |
| `20230406_233331` | [doebrite](#doebrite) |
| `20230406_235021` | [kyanite](#kyanite) |
| `20230407_000633` | [sapphire](#sapphire) |
| `20230407_002912` | [crumpet](#crumpet) |
| `20230407_010559` | [croissant](#croissant) |
| `20230407_012241` | [cupcake](#cupcake) |
| `20230407_013816` | [donut](#donut) |
| `20230407_015438` | [pascal](#pascal) |
| `20230407_021107` | [octave](#octave) |
| `20230407_022624` | [pablo](#pablo) |
| `20230407_030004` | [lidar](#lidar) |

- Every one of the eleven images differs, and no two devices share an LK.
  The commit is one source tree built eleven times, once per device.
- Each of the eleven ships that LK in its newest build, and in most of its
  earlier ones: the batch is the last LK Amazon built for these devices.
- Their preloaders follow seven months later, all eleven stamped 2023-11-03
  between 06:35:46 and 09:34:56, and in the same device order as the LKs.

## rook

The Echo Spot (1st Generation) of 2017, model `AEORK`. Read from every OTA ftvdb
lists, and none is Fire OS 6. amonet-rook v2.0.0 unlocks it, and `unlock
fireos5` roots it on 5.5.6.9-9181, version code 690918120.

### Builds

| ships in | `lk_build_desc` | `pl_build_desc` | TEE | anti-rollback PL, TEE, LK |
| --- | --- | --- | --- | --- |
| Fire OS 5.5.6.9, 5.5.6.9-9176, 5.5.6.9-9180, 5.5.6.9-9181 | `c1c79aa-20220824_171625` | `f486efe-20221116_172608` | [3](#tee-images-23) | 0x0005, 0x0102, 0x0001 |
| Fire OS 5.5.5.5 | `beb022a-20211202_232416` | `2617a77-20220627_163617` | [3](#tee-images-23) | 0x0005, 0x0102, 0x0001 |
| Fire OS 5.5.5.3, 5.5.5.4, 5.5.5.4-7675 | `beb022a-20211202_232416` | `bee93f4-20211202_232416` | [3](#tee-images-23) | 0x0005, 0x0102, 0x0001 |
| Fire OS 5.5.4.6 | `23aaf52-20191227_032916` | `8ec9006-20170927_201132` | [2](#tee-images-23) | 0x0005, 0x0102, 0x0001 |
| Fire OS 5.5.3.1, 5.5.3.4 | `d9a2246-20180702_202914` | `8ec9006-20170927_201132` | [1](#tee-images-23) | 0x0005, 0x0102, 0x0001 |

- **rook's OTA ships the preloader alone, and names it
  `images/preloader.bin`.** Every other block OTA here names
  `images/preloader.img` and carries boot0 whole, 1 MiB of it on biscuit,
  radar, crown, sonar, checkers and cronos. rook's image is 136568 bytes up to
  5.5.4.6, 138304 on 5.5.5.3 and 5.5.5.4, 138412 on 5.5.5.5 and 138540 on
  5.5.6.9, the preloader and nothing around it, so its
  `preloader` row does not move with the partition table as biscuit's does.
  `survey` reads either name, and takes neither as boot0.
- The headers boot0 holds come beside it, `images/preloader.hdr0` and
  `images/preloader.hdr1`, 2048 bytes each: an `EMMC_BOOT` header and a `BRLYT`
  one, and no GPT. The two differ in 4 bytes, the two addresses the `BRLYT`
  carries, each 0x40000 higher in `hdr1` than in `hdr0`. Every OTA differs in
  exactly those bytes.
- One LK, one preloader and one TEE ship in all four 5.5.6.9 builds, so only
  `boot` and `/system` change across them. The same holds for 5.5.3.1 and
  5.5.3.4, and for 5.5.5.3 and both 5.5.5.4 builds. 5.5.4.6 keeps the 2017
  preloader with a new LK and TEE, and 5.5.5.5 keeps 5.5.5.3's LK and TEE
  with a new preloader. TEE 3 ships from 5.5.5.3 on.
- rook's anti-rollback versions are biscuit's, radar's and sonar's, 0x0005,
  0x0102 and 0x0001, in every build.
- **rook's 5.5.6.9 LK is built 8 seconds after sonar's**,
  `c1c79aa-20220824_171625` against `bfc30ee-20220824_171617`: one sitting,
  two commits, and no image shared. Their preloaders follow five days apart,
  rook's on 2022-11-16 and sonar's on 2022-11-21.
- rook, sonar, [bishop](#bishop) and [knight](#knight) are the four devices
  here still on Fire OS 5, and all four ship the same two newest builds, 9180
  and 9181, at the same version codes.
- No rook image is shared with any device here.

### TEE images

| TEE | bytes | md5 | sha256 |
| --- | --- | --- | --- |
| 3 | 3315712 | `27a2975f42fa5bb02c754d1c8c4e2615` | `8f41295df95fe796f4ca970e488fb49c8f8d4f79dbfda1c71ce50457d42f6a1c` |
| 2 | 3315712 | `1223572db930e176c217d665c328dcc9` | `22153ba58ce2514e7530c14d96116bdbce9ec6b2bde0529330f5eeac2db70a48` |
| 1 | 3307008 | `00aaceb2900a494b73a596e22a40da4d` | `7f2b421ba0703f4187f09a345fd0a9785388f48138a409f819e096834b46b3e2` |

- Each rook TEE is numbered here, so a number in the table above is always
  rook's own. **All three are larger than any other TEE here**, checkers' 2937856
  included.

### Partition hashes

[rook-partitions.csv](../firebreak/devices/rook-partitions.csv)
has the sha256 of the 5 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every rook OTA is a block OTA, so a rook that Amazon's updater installed
  matches its `/system` hash only if its flash reads erased blocks as zeros,
  as on biscuit.
- `survey` labels all four 5.5.6.9 builds `Fire OS 5.5.6.9` and both 5.5.5.4
  builds `Fire OS 5.5.5.4`, so the later ones are renamed by hand in the CSV
  after `ro.build.lab126.build`, as biscuit's 1973 and sonar's 9181 are. The
  first of each keeps the plain name: 5.5.5.4 is 7665 and 5.5.6.9 is 9165.
  `stock` takes the same names.
- `/system` is 1744830464 bytes on 5.5.3.1 and 5.5.3.4 and 1744723968 on every
  later build, and `boot` takes eight sizes. Each build has its own boot and
  `/system` hash.
- rook names one `tee`, so it has 5 rows a build.
- One rook has been read here, on 5.5.6.9-9181: its `boot` matched that
  build's image over the image's length, and its fastboot reported the LK in
  the first row above.

## bishop

The Echo Show (2nd Generation) of 2018, model `AEOBP`. Read from every OTA ftvdb
lists, and none is Fire OS 6. No kit here unlocks it, and no route reaches it.

There is no Builds table here. Every column one holds -- the LK and preloader
build descriptions, the anti-rollback versions and the TEE -- is read from an
image a bishop OTA does not carry.

- **bishop is an Intel device, and its block OTA shows it.** It names no `lk`,
  no `preloader` and no `tee`. In their place are `images/bootloader` and
  `images/bootloader_prod`, 34603008 bytes each, so none of the MediaTek
  reading applies and `survey` prints the build, the device and the model,
  then the hashes.
- Each bootloader image is a FAT16 volume labeled `ANDROIDIA`, made by
  `mkfs.fat`, holding three files: `\EFI\BOOT\BOOTX64.EFI` of about 18 MiB,
  a `BIOSUPDATE.FV` of about 8 MiB, and a 33-byte `MANIFEST.TXT` that reads
  `Android-IA=\EFI\BOOT\bootx64.efi` in every image here, knight's included.
- `bootloader` and `bootloader_prod` carry different EFI binaries and
  different `BIOSUPDATE.FV`s in every build. `MANIFEST.TXT` is the only file
  the two share.
- **bishop's EFI binary never changes.** One `BOOTX64.EFI` is in all 3
  `bootloader` images and one in all 3 `bootloader_prod` images, 2019 to 2026.
  Only the `BIOSUPDATE.FV` changes, once, between 5.5.3.4 and 5.5.6.9.
- So 9180 and 9181 hold the same three files, and their images still differ,
  in 95 bytes: the FAT volume ID and the timestamps in the directory entries,
  which `mkfs.fat` writes afresh on every run. Every bootloader hash in the
  CSV is its build's own for that reason, not because a bootloader changed.
- No bishop image is shared with any device here, knight included.

### Partition hashes

[bishop-partitions.csv](../firebreak/devices/bishop-partitions.csv)
has the sha256 of the 4 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every bishop OTA is a block OTA, so a bishop that Amazon's updater installed
  matches its `/system` hash only if its flash reads erased blocks as zeros,
  as on biscuit.
- `survey` labels both 5.5.6.9 builds `Fire OS 5.5.6.9`, so 9181 is renamed by
  hand in the CSV, as sonar's is.
- No two rows are the same image. `/system` is 2361245696 bytes in every build,
  and `boot` changes size.
- Nothing here has looked inside a bishop, and none has been seen here.

## knight

The Echo Show (1st Generation) of 2017, model `AEOKN`. Read from every OTA ftvdb
lists, and none is Fire OS 6. No kit here unlocks it, and no route reaches it.

There is no Builds table here, for the reason given under [bishop](#bishop):
knight's OTA carries no LK, preloader or TEE either.

- knight is read as bishop is, and is built as bishop is: `boot`, `/system`
  and the same two 34603008-byte `ANDROIDIA` volumes, so 4 rows a build.
- **Both its files change, once.** The two 2019 builds hold one
  `BOOTX64.EFI` and one `BIOSUPDATE.FV`, the two 2026 builds another of each,
  in `bootloader` and in `bootloader_prod` alike. Where bishop kept its EFI
  binary across seven years, knight replaced it.
- The four images of one pair still differ build by build, as bishop's do,
  because `mkfs.fat` stamps each run.
- No knight image is shared with any device here, and knight and bishop share
  no file inside a bootloader image either: their EFI binaries are 536 bytes
  apart in size, and their `BIOSUPDATE.FV`s 8192.

### Partition hashes

[knight-partitions.csv](../firebreak/devices/knight-partitions.csv)
has the sha256 of the 4 partitions each OTA writes, for every build above,
read as biscuit's are.

- Every knight OTA is a block OTA, so a knight that Amazon's updater installed
  matches its `/system` hash only if its flash reads erased blocks as zeros,
  as on biscuit.
- `survey` labels both 5.5.6.9 builds `Fire OS 5.5.6.9`, so 9181 is renamed by
  hand in the CSV, as sonar's is.
- No two rows are the same image. `/system` is 1730043904 bytes in every build,
  and `boot` changes size.
- Nothing here has looked inside a knight, and none has been seen here.

## Vega

Seven devices here do not run Fire OS at all. They run Vega, and their updates
are not Android OTA zips: each is a `.swu`, the container SWUpdate installs.
`survey` reads one the same way it reads a zip, and prints a row per image.

- A `.swu` is a CPIO archive, `070701` or `070702`. Its first member is
  `sw-description`, 8 to 14 KiB of libconfig text, and the rest are the
  scripts and images that text names, each once.
- `sw-description` names the device by its codename, carries an
  `embedded-script` whose `do_version_check` holds the build number and its
  build time, and lists the images twice, under `copyA` and `copyB`. The two
  lists name the same files against the `_a` and the `_b` target, so `survey`
  reads `copyA` and nothing else.
- **Every hash in a Vega CSV comes from that manifest**, as an A/B payload
  OTA's hashes come from its own. They were checked once against the bytes:
  all 12 images of macaroon's 7202000019720, 269 MiB of `.swu`, hash to what
  the manifest says.
- A row's size comes from the CPIO header, so it is the size of the file as
  the `.swu` stores it. For `system` and `vendor` that is a gzipped verity
  image, not the size of the partition it is written to.
- The `.swu` names no model, so these rows carry `<unknown>` where every other
  device names one. It names no partition table either: a row's partition is
  the target the manifest gives, `/dev/block/platform/boot_a` and `system_a`
  alike, without its `_a` or `_b`.
- The four newest devices ship a `prod_` and a `dev_` image for each
  bootloader target, and `do_secure_soc_check` chooses between them at install
  time. The CSV names them as bishop's pair is named: `bootloader_prod` and
  `bootloader`.
- A build number is 13 digits and holds the two numbers ftvdb's name gives:
  `6401030007120` is Vega OS 1.3, ship 71, and `7202000019720` is Vega OS 2.0
  hf/197.

### Builds

A build number is shared: one build runs across the devices that take it,
inside a few minutes.

| build | built | devices |
| --- | --- | --- |
| 7202000027420 | 2026-12-12 17:21 | baklava |
| 7202000025420 | 2026-12-04 21:52 to 21:56 | electra, hypnos, madeleine |
| 7202000024620 | 2026-12-03 00:44 | baklava |
| 7202000023620 | 2026-11-27 01:16 to 01:21 | persimmon, hypnos, macaroon, madeleine, electra |
| 7202000019720 | 2026-11-12 02:11 to 02:17 | electra, macaroon, persimmon, madeleine, baklava |
| 6401030008120 | 2026-11-12 01:58 to 02:04 | galileo, hypnos |
| 7202000019220 | 2026-11-10 20:31 | baklava |
| 7202000018420 | 2026-11-07 01:14 | persimmon |
| 7202000017420 | 2026-11-05 01:16 to 01:20 | hypnos, madeleine, electra |
| 7202000016620 | 2026-11-03 01:15 | baklava |
| 7202000014820 | 2026-10-27 18:55 to 18:57 | persimmon, baklava, madeleine, macaroon, electra |
| 7202000014520 | 2026-10-26 23:57 to 23:58 | persimmon, macaroon |
| 6401030007920 | 2026-10-25 00:10 to 00:13 | hypnos, galileo, madeleine, electra |
| 6401030007720 | 2026-10-19 19:16 to 19:19 | all seven |
| 6401030007420 | 2026-09-30 08:32 to 08:33 | persimmon, macaroon |
| 6401030007120 | 2026-09-13 03:51 to 03:57 | baklava, galileo, madeleine, electra, hypnos |

- **A higher build number is not a later build.** hypnos took 2.0 on
  2026-11-05 and a 1.3 build a week after it, and galileo has no 2.0 build at
  all. ftvdb lists what each device was offered, not one line of releases.
- No image is shared between any two of the seven, and none with a Fire OS
  device here.

## galileo

The Echo Hub (1st Generation) of 2024, `AEOGL` in ftvdb's catalog. Read from
every OTA ftvdb lists, Vega OS 1.3 only. See [Vega](#vega) for how a `.swu` is
read. No kit here unlocks it, and no route reaches it.

- Its manifest names 8 images: `uboot`, `boot`, `system`, `spmfw`, `sspm`,
  `tee`, `vendor` and `boot0`, so 8 rows a build.
- **Five of the eight never change.** One `uboot`, `spmfw`, `sspm`, `tee` and
  `boot0` cover every build, and only `boot`, `system` and `vendor` change.
- `system` is 1175144302 to 1175302335 bytes as the `.swu` stores it, third
  of the seven after electra's and madeleine's, and its own in every build.

### Partition hashes

[galileo-partitions.csv](../firebreak/devices/galileo-partitions.csv) has the
sha256 of the 8 images each `.swu` carries, for every build.

## hypnos

The Echo Show 5 (3rd Generation) of 2023, `AEOHP` in ftvdb's catalog. Read from
every OTA ftvdb lists, of Vega OS 1.3 and 2.0. See [Vega](#vega) for how a
`.swu` is read. No kit here unlocks it, and no route reaches it.

- hypnos is built as galileo is, down to the same 8 image names, and ships one
  `uboot`, `spmfw`, `sspm`, `tee` and `boot0` across every build. Only its
  `boot`, `system` and `vendor` change.
- Its `uboot` is 848440 bytes against galileo's 847100, and its `tee` 1240756
  against galileo's 1240760, so the two devices build their own.

### Partition hashes

[hypnos-partitions.csv](../firebreak/devices/hypnos-partitions.csv) has the
sha256 of the 8 images each `.swu` carries, for every build.

## baklava

The Echo Spot (2nd Generation) of 2024, `AEOBL` in ftvdb's catalog. Read from
every OTA ftvdb lists, of Vega OS 1.3 and 2.0. See [Vega](#vega) for how a
`.swu` is read. No kit here unlocks it, and no route reaches it.

- Its manifest names 7 images, not galileo's 8: it has an `mcupm` where
  galileo and hypnos have `spmfw` and `sspm`.
- One `uboot`, `mcupm`, `tee` and `boot0` cover every build, so only `boot`,
  `system` and `vendor` change.
- Its `boot0` is 327168 bytes, the smallest of the seven, against galileo's
  and hypnos' 383488.

### Partition hashes

[baklava-partitions.csv](../firebreak/devices/baklava-partitions.csv) has the
sha256 of the 7 images each `.swu` carries, for every build.

## macaroon

The Echo Dot Max (1st Generation) of 2025, `AEOMC` in ftvdb's catalog. Read from
every OTA ftvdb lists, of Vega OS 1.3 and 2.0. See [Vega](#vega) for how a
`.swu` is read. No kit here unlocks it, and no route reaches it.

- **macaroon is the only device here written through UBI and raw flash.**
  Eight of its images name a `volume` rather than a device node -- `kernel`,
  `system`, and `mcu`, `bootloader` and `ddr` in both copies -- and four name
  `/dev/mtd0` and `/dev/mtd1`. It is also the only one whose kernel partition
  is `kernel` rather than `boot`.
- It names 12 images, the most of the seven, because `mcu`, `bootloader`,
  `ddr`, `mtd0` and `mtd1` each take a `prod` and a `dev` image.
- Only `kernel` and `system` change in every build. The other ten change less
  often, and `mtd0` and `mtd0_prod` never change.
- Its `system` is 236089012 to 246436721 bytes, the smallest of the seven, and
  it is squashfs-zstd where every other device here is squashfs-lz4.

### Partition hashes

[macaroon-partitions.csv](../firebreak/devices/macaroon-partitions.csv) has the
sha256 of the 12 images each `.swu` carries, for every build.

## electra

The Echo Show 11 (1st Generation) of 2025, `AEOEL` in ftvdb's catalog. Read from
every OTA ftvdb lists, of Vega OS 1.3 and 2.0. See [Vega](#vega) for how a
`.swu` is read. No kit here unlocks it, and no route reaches it.

- Its manifest names 9 images: `mcu` and `mcu_prod`, `bootloader` and
  `bootloader_prod`, `boot`, `system`, `vendor`, and `boot0` and `boot0_prod`.
  There is no `tee`, `spmfw` or `sspm` row: those images are not in the
  manifest at all.
- Its three `prod`/`dev` pairs change together, and far less often than `boot`,
  `system` and `vendor`.
- Its `system` is 1377888967 to 1425327578 bytes, the largest of the seven.

### Partition hashes

[electra-partitions.csv](../firebreak/devices/electra-partitions.csv) has the
sha256 of the 9 images each `.swu` carries, for every build.

## madeleine

The Echo Show 8 (4th Generation) of 2025, `AEOMD` in ftvdb's catalog. Read from
every OTA ftvdb lists, of Vega OS 1.3 and 2.0. See [Vega](#vega) for how a
`.swu` is read. No kit here unlocks it, and no route reaches it.

- madeleine is built as electra is, down to the same 9 image names and the same
  three `prod`/`dev` pairs, which change together.
- Its `boot0` images are the sizes electra's and persimmon's are, 1312092
  bytes for `boot0_prod` and 1311989 for `boot0`, and no two of the three
  devices share one: each signs its own.

### Partition hashes

[madeleine-partitions.csv](../firebreak/devices/madeleine-partitions.csv) has
the sha256 of the 9 images each `.swu` carries, for every build.

## persimmon

The Echo Studio (2nd Generation) of 2025, `AEOPS` in ftvdb's catalog. Read from
every OTA ftvdb lists, of Vega OS 1.3 and 2.0. See [Vega](#vega) for how a
`.swu` is read. No kit here unlocks it, and no route reaches it.

- persimmon names electra's and madeleine's 9 images, and is read the same
  way.
- **Its `vendor` is 60010 to 60298 bytes**, where every other device here that
  has one ships 15 to 44 MiB, and it changes in every build. macaroon has no
  `vendor` image at all.
- Its `system` is 328638272 to 337885474 bytes, the second smallest here,
  after macaroon's.

### Partition hashes

[persimmon-partitions.csv](../firebreak/devices/persimmon-partitions.csv) has
the sha256 of the 9 images each `.swu` carries, for every build.

## athena

The Echo Show 8 (2nd Generation) of 2021, `AEOAT` in ftvdb's catalog and `AEOAT`
in its own OTAs. Read from every OTA ftvdb lists, from Fire OS 7.5.6.1 of build
3844 on. It and theia are the only Fire OS 7 devices here, and the only ones
whose `system` and `vendor` data is brotli compressed: reading either needs the
`firebreak[brotli]` extra. No kit here unlocks it, and no route reaches it.

- Its OTAs name 11 images: `boot`, `system`, `vendor`, `lk`, `spmfw`, `sspm`,
  three `cam_vpu` images, `tee` and `preloader`. Only cannoli, cheesecake and
  churro, at 14, and brownie, ganache and macaroon, at 12, have more rows a
  build. There is no `boot0` and no `uboot`.
- `/system` is 3254779904 bytes and `/vendor` 299892736 in every build, and each
  build's `boot`, `system` and `vendor` are its own, no two alike.
- **A later build can carry an older LK.** The LK order is not the build order:
  7.5.7.1 ships `d5c07cc`, built 2025-10-08, and the 7.5.7.2 and 7.5.7.3 builds
  after it go back to `bcfdde2`, built 2024-09-09, before 7.5.7.4 moves on to
  `f8089ae` of 2026-05-11.
- One build names a version off the line the rest follow: 5256 says Fire OS
  7.4.6.6 where the builds either side of it say 7.5.6.5 and 7.5.6.6.
- Every build reports the same anti-rollback versions, TEE `0x0103` and LK
  `0x5f56`, and none carries a preloader build description.
- Its `spmfw` is 36880 bytes and never changes, and theia ships that same
  image. Its `sspm` and three `cam_vpu` images are the sizes theia's are, but
  no two of those are the same image.

### Partition hashes

[athena-partitions.csv](../firebreak/devices/athena-partitions.csv) has the
sha256 of the 11 images each OTA writes, for every build.

## theia

The Echo Show 10 (3rd Generation) of 2021, `AEOTA` in ftvdb's catalog and in its
own OTAs. Read from every OTA ftvdb lists, from Fire OS 7.5.7.1 on. It is read
as athena is, down to the same 11 image names and the same brotli `system` and
`vendor` data. No kit here unlocks it, and no route reaches it.

- Its `/system` and `/vendor` are the sizes athena's are, 3254779904 and
  299892736 bytes, and its `boot`, `system` and `vendor` differ in every build.
- One TEE covers every build, where athena ships more than one.
- **athena and theia share build numbers**, and the version code with them:
  5148, 7080 and 7809, among others, ship to both. They share one image,
  `spmfw`. Everything else under those numbers is built per device.
- Their LK commits are shared too, and built minutes apart: `d5c07cc` is
  theia's of 2025-10-08 21:47:14 and athena's of 22:04:16, and `f8089ae` is
  theia's of 2026-05-11 03:16:47 and athena's of 03:24:42. Neither pair is the
  same image.
- theia alone carries `images/mopac_full_ota.bin`, 38588559 bytes in the 7.5.7.1
  builds and larger in each later version. No row covers it, and no OTA here
  says what writes it.

### Partition hashes

[theia-partitions.csv](../firebreak/devices/theia-partitions.csv) has the sha256
of the 11 images each OTA writes, for every build.

## cypress

The Echo Show 15 (2nd Generation) of 2024, `AEOCY` in ftvdb's catalog and in its
own OTAs. Read from every OTA ftvdb lists, from Fire OS 7.4.6.6 on. Its OTAs
carry no LK, no preloader and no TEE: the bootloader is `images/u-boot.bin`,
with a signed copy beside it. No kit here unlocks it, and no route reaches it.

- Its OTAs name 9 images: `boot`, `system`, `vendor`, `odm`, `product`,
  `uboot`, `uboot_signed`, `logo` and `vbmeta`. `system`, `vendor`, `odm` and
  `product` are all brotli compressed, so reading one needs the
  `firebreak[brotli]` extra.
- **`images/u-boot.bin` and `images/u-boot.bin.signed` are never the same
  image.** Both are 3248128 bytes and open with the same 16 bytes, and in every
  build their hashes differ. The signed copy changes less often than the bare
  one, so a build can ship a new `u-boot.bin` against a signed copy it already
  shipped.
- `/system` is 3254779904 bytes in every build, `/vendor` 314572800, `/odm`
  8388608 and `/product` 12582912, and each build's `boot`, `system`, `vendor`,
  `odm` and `product` are its own.
- Its `uboot_build_time` reads `<none>` in every build: these u-boots carry
  no FIT timestamp, where laser's and brownie's do.
- **Its build numbers do not order its builds**, as hoya's do not: 4937 names
  Fire OS 7.5.6.9 and follows 5256, which names 7.4.6.6, by version code.
  5256 is the one build off the 7.5 line, and athena ships it too.

### Partition hashes

[cypress-partitions.csv](../firebreak/devices/cypress-partitions.csv) has the
sha256 of the 9 images each OTA writes, for every build.

## hoya

The Echo Show 15 (1st Generation) of 2021, `AEOHY` in ftvdb's catalog and in its
own OTAs. Read from every OTA ftvdb lists, from Fire OS 7.5.0.0 of build 3991
on. It is read as cypress is, and ships no `vbmeta`, so 8 images a build. No kit
here unlocks it, and no route reaches it.

- **Its OTAs name the device two ways.** 3991 gives `ro.product.device` as
  `hoya`, and every later build gives `hoya_ftv`, which `survey` strips as it
  strips `_puffin` from biscuit's and radar's. The model stays `AEOHY`
  throughout, so the suffix marks a second device tree and not another device.
- **A higher build number is not a later build here.** 3919 names Fire OS
  7.5.0.4 and 3991 names 7.5.0.0, and 3919's version code is the higher of
  the two, so the version names order these two builds where the numbers do
  not.
- Its `boot` is 10692608 to 10954752 bytes, the only one of these four that
  changes size between builds. `/system`, `/vendor`, `/odm` and `/product` are
  the sizes cypress's are.

### Partition hashes

[hoya-partitions.csv](../firebreak/devices/hoya-partitions.csv) has the sha256
of the 8 images each OTA writes, for every build.

## rhodes

The Echo Show 8 (3rd Generation) of 2023, `AEORH` in ftvdb's catalog and in its
own OTAs. Read from every OTA ftvdb lists, from Fire OS 7574.1 on. It is read as
cypress is, and ships no `vbmeta`, so 8 images a build. No kit here unlocks it,
and no route reaches it.

- It is the one of these four whose `logo` is its own: 7440 bytes, where
  cypress, hoya and sycamore all ship one 15248-byte image, cypress from build
  6566 on and the other two from 7080. One `logo` and one `uboot_signed` cover
  every build.
- `/system`, `/vendor`, `/odm` and `/product` are the sizes cypress's are, and
  `boot` is 10827776 bytes in every build.

### Partition hashes

[rhodes-partitions.csv](../firebreak/devices/rhodes-partitions.csv) has the
sha256 of the 8 images each OTA writes, for every build.

## sycamore

The Echo Show 21 of 2024, `AEOSY` in ftvdb's catalog and in its own OTAs. Read
from every OTA ftvdb lists, from Fire OS 7574.1 on. It is read as cypress is,
`vbmeta` included, so 9 images a build. No kit here unlocks it, and no route
reaches it.

- Its `boot` is 33554432 bytes, as cypress's is, where hoya's and rhodes' are
  about 10.7 MB, and its `logo` is the one cypress and hoya ship too. One `logo`
  and one `uboot_signed` cover every build, as on rhodes.
- `/system`, `/vendor`, `/odm` and `/product` are the sizes cypress's are.

### Partition hashes

[sycamore-partitions.csv](../firebreak/devices/sycamore-partitions.csv) has the
sha256 of the 9 images each OTA writes, for every build.

## The Fire OS 7 build train

All six Fire OS 7 devices here take one train of builds, and the numbers and
version codes are shared, not just the names:

| build | ships to |
| --- | --- |
| 5148, 5162 | athena, theia |
| 5256 | athena, cypress |
| 6566 | athena, cypress |
| 7080, 7081, 7082 | athena, cypress, hoya, rhodes, sycamore, theia |
| 7806 | athena, cypress, hoya, rhodes, sycamore |
| 7809 | athena, cypress, hoya, rhodes, sycamore, theia |
| 7855 | athena, cypress, hoya, rhodes, sycamore |
| 7860 | athena, cypress, hoya, rhodes, sycamore, theia |

- theia takes 7807 where the other five take 7806, and 7856 where they take
  7855.
- No image is shared under any of those numbers except the `logo` cypress, hoya
  and sycamore carry, and the `spmfw` athena and theia carry. Each device builds
  its own `boot`, `system`, `vendor` and bootloaders for the same build.
- 5256 names Fire OS 7.4.6.6 on both athena and cypress, the one build off
  the 7.5 line either device ships. Every other shared number names the same
  version on every device that takes it.

## Fire OS 6575.1 build 8888

Amazon began offering build 8888, `NS65751/8888`, version code
0013759592580, on 2026-11-25. It reached 15% of the gauge serials by
2026-11-26, and one build covers 17 of the Echoes here at once: biscuit,
brownie, cannoli, cheesecake, churro, croissant, crumpet, cupcake, doebrite,
donut, ganache, laser, lidar, octave, pablo, pascal and radar.

All 17 OTAs were read on 2026-11-26 from Amazon's own CDN, which is where the
update check led, before ftvdb listed any of them; the URLs went to ftvdb the
same day, and it lists all 17 now. Each device's section above covers 8888,
and this section covers what the 17 have in common.

- **Only `boot` and `system` change.** Every LK, u-boot, TEE, `scp` and
  `mcupm` image in 8888 is byte-identical to the one in the device's previous
  build, and so every `lk_build_desc`, `uboot_build_time`, `tee_build_time`
  and anti-rollback value in the tables above still describes it.
- **Six devices ship a rebuilt preloader that declares nothing new.** biscuit's
  and radar's `preloader`, and all four `brhgptpl_` copies on croissant,
  crumpet, doebrite and pascal, have different hashes from the build before
  while keeping the same size -- 1048576 bytes for the first two, 184320 for
  the copies -- the same `pl_build_desc`, and the same anti-rollback version.
  So the tables cannot tell 8888 from the build before it, and only the CSV
  can. cupcake, donut, lidar, octave and pablo carry their previous preloader
  unchanged.
- No image is shared between devices in 8888 beyond the `reserve_` padding the
  five u-boot devices with `brhgptlk` already share, and `tee1` and `tee2`
  still hold one image on every device that names both.
- **8888 unlocks.** A Dot that `stock 8888` locked reaches a rooted Fire OS 6
  through the fastbrick, TWRP and boot-root, and the install keeps 8888 rather
  than replacing it, so the rebuilt preloader chains as the build before it
  does.
