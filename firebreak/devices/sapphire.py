from __future__ import annotations

from firebreak.cache import Download
from firebreak.devices.authors import APNAR, RORTIZ2
from firebreak.devices.donut import (
    BOOT_RECOVERY,
    BOOTONCE_BOOTLOADER,
    SET_FASTBOOT_FLAG,
)
from firebreak.plugin import (
    BOOT0,
    ClearBoot0Header,
    Device,
    DeviceConfig,
    FastbootFlash,
    Feature,
    FireOs6,
    PayloadCommand,
    Reboot,
    ResetBcb,
    Target,
    Unlock,
    Write,
)
from firebreak.states import State
from firebreak.targets import FIREOS6, STOCK
from firebreak.updates import cdn_ota

BUILDS = {
    "5411": cdn_ota(
        path="2024/8/24/0b1471f8-0398-4f58-8ccc-599eccf00594/update-kindle-sapphire-NS6564_user_5411_0010705249156.bin",
        sha256="6e67e240e6a749317ce6b6ed9a748c29e9d6e55da11099d7c8a7c5a89c8ea77c",
        verified=True,
    ),
}
BUTTON_GESTURE = (
    "Its USB port is inside: open the case and connect the micro-USB port on its"
    " board to this computer. The Echo Link takes its power from its own adapter,"
    " not from USB. Unplug the power. Press and hold the action button, on the"
    " back, and keep holding while you plug the power back in, until the run says"
    " the bootrom answered."
)
DEFAULT_BUILD = "5411"
FASTBOOT_MODE = (
    "Unplug the Echo Link's power and plug it back in, then press and hold the"
    " action button, on the back, about a second later, for about five seconds,"
    " until its light cycles through colors. A hold from the moment the power"
    " goes in reaches this Echo's bootrom instead, and fastboot never comes: then"
    " start this again, with the hold later."
)
SAPPHIRE = Device(
    device_type_id="A27VEYGQBW3YR5",
    fastboot_command=BOOTONCE_BOOTLOADER,
    fastboot_mode=FASTBOOT_MODE,
    features=frozenset({Feature.AB_SLOTS, Feature.BOOT0, Feature.RPMB}),
    hardware_code=0x8167,
    maintainers=(APNAR,),
    models=frozenset({"AEOSP", "Echo Link"}),
    name="sapphire",
    named_by_bootloader=False,
    product="SAPPHIRE",
    recovery_command=BOOT_RECOVERY,
    short_gesture=BUTTON_GESTURE,
    thread="https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-link-2018-sapphire.4813682/",
    title="Echo Link",
    unlock_keeps_misc=True,
)
SOURCE = Download(
    browser=True,
    directory="sapphire-v1.0.0",
    mirror=True,
    name="kamakiri-sapphire-v1.0.0.zip",
    root="kamakiri",
    sha256="de433079521aa6316195dcd3fa8a1c03e741dc4735fecaf2b0753aa3ffb1d280",
    size=22936023,
    url="https://xdaforums.com/attachments/kamakiri-sapphire-v1-0-0-zip.6426811/",
)
KAMAKIRI_V1_0_0 = Unlock(
    authors=(RORTIZ2,),
    device=SAPPHIRE,
    family="kamakiri",
    plan=(
        ClearBoot0Header(),
        ResetBcb(target="misc"),
        Write(image="bin/tee-sapphire.bin", label="write the TEE", target="tee2"),
        Write(image="bin/lk-sapphire.bin", label="write the bootloader", target="lk_a"),
        Write(image="bin/lk-sapphire.bin", label="write the bootloader", target="lk_b"),
        Write(image="bin/kaeru-sapphire.bin", label="write kaeru", target="expdb"),
        Write(
            image="bin/tee-sapphire-payload.bin",
            label="write the TEE payload",
            target="tee1",
        ),
        Write(
            image="bin/preloader-sapphire.bin",
            label="write the preloader",
            target=BOOT0,
            unrecoverable=True,
        ),
        PayloadCommand(
            command=SET_FASTBOOT_FLAG, label="set the fastboot flag", settle=5.0
        ),
        Reboot(label="restarting into kamakiri's fastboot"),
        FastbootFlash(
            image="bin/twrp-sapphire.img", label="write TWRP", target="recovery"
        ),
        Reboot(into="recovery", label="reboot into recovery"),
    ),
    requires=frozenset({Feature.AB_SLOTS, Feature.BOOT0, Feature.RPMB}),
    source=SOURCE,
    version="1.0.0",
)
CONFIG = DeviceConfig(
    adb_off_builds=frozenset({"5411"}),
    builds=BUILDS,
    default_build=DEFAULT_BUILD,
    default_target=FIREOS6,
    device=SAPPHIRE,
    kamakiri_unlock=KAMAKIRI_V1_0_0,
    lk_values=frozenset({"6da5d5d-20181019_052502", "6f7225e-20230407_000633"}),
    targets=(
        Target(
            device=SAPPHIRE,
            goal=State.STOCK_BOOTED,
            installs=FireOs6(build=None),
            name=STOCK,
            summary=f"Amazon's Fire OS BUILD, {DEFAULT_BUILD} when left out,"
            " which erases the whole Echo and locks it again.",
            unlock=None,
        ),
        Target(
            device=SAPPHIRE,
            goal=State.UNLOCKED_BOOTED,
            installs=FireOs6(build=DEFAULT_BUILD),
            name=FIREOS6,
            summary=f"boot-root.zip's root adb on Fire OS 6 {DEFAULT_BUILD}, installed"
            " over an older Fire OS 6 if need be, which keeps the Echo's setup;"
            " with --factory-reset, Fire OS 6"
            f" {DEFAULT_BUILD}, with the Echo erased.",
            unlock=KAMAKIRI_V1_0_0,
        ),
    ),
)
