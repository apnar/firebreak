from __future__ import annotations

from firebreak.cache import Download
from firebreak.devices.authors import BENGRIS32, RORTIZ2
from firebreak.devices.donut import (
    BOOT_RECOVERY,
    BOOTONCE_BOOTLOADER,
    BUTTON_GESTURE,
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
        path="2024/8/24/b22d2d91-5986-4340-871f-c0bc261692b9/update-kindle-cupcake-NS6564_user_5411_0010705249156.bin",
        sha256="b13d815c038b16cb1578cc8a98b30a97a3ac4ae5cfb2c19c93322318299b9403",
    ),
    "5999": cdn_ota(
        path="2025/6/25/b14080ec-52dd-47cd-b567-28faeaaee886/update-kindle-cupcake-NS6569_user_5999_0011980468100.bin",
        sha256="5f8f6e70aba6aea7576c259dea6a050106b1c4b4ac1695cf96b21f0b9afa4b99",
    ),
    "6066": cdn_ota(
        path="2025/8/7/018bfea6-baad-4dfa-87fb-233dcddae038/update-kindle-cupcake-NS6570_user_6066_0012383138436.bin",
        sha256="c6db6c5d4c9378898ff87ea37be91a552b01c9699d20db13d9eff6802694a779",
    ),
    "6077": cdn_ota(
        path="2025/9/6/88a3ade7-0661-4bf7-a8eb-e4d1a586160e/update-kindle-cupcake-NS6570_user_6077_0012383141252.bin",
        sha256="37284b3e3efa5e5a3a615480e0da6977270855d0a3cf21697a5c3caaa0fada44",
    ),
    "6086": cdn_ota(
        path="2025/9/23/4e368ab6-f368-44c0-bd3a-df4e3a58f67d/update-kindle-cupcake-NS6570_user_6086_0012383143556.bin",
        sha256="f4c7baa9acd18f56996d83e9cd844427009bbeb1823010530a51f4a84b6e94be",
    ),
    "6173": cdn_ota(
        path="2025/10/5/44412533-0ac6-455f-ba97-a17e82864957/update-kindle-cupcake-NS6571_user_6173_0012584492420.bin",
        sha256="045c352ae4dbfe476c6ec825f5c247f9b3bf1943b392ba6ce0f2c192d2e070b1",
    ),
    "6193": cdn_ota(
        path="2025/10/26/b37215c3-d74e-4182-ad0c-91d835cb6b43/update-kindle-cupcake-NS6571_user_6193_0012584497540.bin",
        sha256="afde39b03fab85df538073944923a9f024e97cdc103ed32bb57f61a6500a060c",
    ),
    "6199": cdn_ota(
        path="2025/11/8/8085e5df-5cb1-40ae-a68f-6b7aa2cd7e79/update-kindle-cupcake-NS6571_user_6199_0012584499076.bin",
        sha256="8230fc0341ac650887ab7114715f96f7c88b868566dd2fef2a34e9fd76ab809e",
    ),
    "6208": cdn_ota(
        path="2025/11/28/b975b88a-717b-4eaf-8f8d-5478b4ad8501/update-kindle-cupcake-NS6571_user_6208_0012584501380.bin",
        sha256="0ff7d23c4cf18efaa71fee25c47fef0e8225704030e5efebf8fafdc92f350196",
    ),
    "6220": cdn_ota(
        path="2026/1/17/b9a8683b-27c6-4623-946a-6d445d33c837/update-kindle-cupcake-NS6571_user_6220_0012584504452.bin",
        sha256="894f72abdd0dacc5f5a451a72b81f386c54b7bd8711017462cc20855cc83b715",
    ),
    "6416": cdn_ota(
        path="2026/2/22/88e16ce2-d2c5-4d29-9fd1-1f5494d168c2/update-kindle-cupcake-NS6572_user_6416_0012718772356.bin",
        sha256="a75dcaaf2316b830dacf3ae40f204564526e4da4896c914c47a8e995211dce7c",
    ),
    "6425": cdn_ota(
        path="2026/3/6/4d89d820-7e3b-45a3-9304-87ade67787e7/update-kindle-cupcake-NS6572_user_6425_0012718774660.bin",
        sha256="bbc473a198c251166ac036ee4520be608b0400a1656a3a86699b98c915468b17",
    ),
    "6436": cdn_ota(
        path="2026/3/21/c2a83553-23f0-4c75-807d-af89092af077/update-kindle-cupcake-NS6572_user_6436_0012718777476.bin",
        sha256="f438eb464c096a84027ec98e3f6783120f6f95d5e65bc466e74e1a5c51546663",
    ),
    "6448": cdn_ota(
        path="2026/4/11/1b8bd08d-4321-4bc1-b637-8fe75410b518/update-kindle-cupcake-NS6572_user_6448_0012718780548.bin",
        sha256="0ae22b1633ef0d0942f08dc3ee58983a158c4f2c4e8863b00a7146e28d0b31ea",
    ),
    "6553": cdn_ota(
        path="2026/5/9/6cdc7988-487a-455e-be6e-12bb7e2e6a7d/update-kindle-cupcake-NS6573_user_6553_0012853025156.bin",
        sha256="62ce0417906ecba7f47babbed43713457f898c516eedf433bff591370d4b5d17",
    ),
    "7575": cdn_ota(
        path="2026/6/6/439522c3-2eb6-441a-b371-8199345aa2d4/update-kindle-cupcake-NS6573_user_7575_0012920395652.bin",
        sha256="d6224e306e17ec6b9c55c96a27b68f421420ce2c8294d77a89d990aa1b1a62d4",
    ),
    "7576": cdn_ota(
        path="2026/6/11/002ea7d7-b28c-4009-aefb-764c7256637c/update-kindle-cupcake-NS6573_user_7576_0012920395908.bin",
        sha256="d61c56ac55d09e2c2545d221cf886dfea9ff595ab08136f01cebde406b8dcb56",
    ),
    "7595": cdn_ota(
        path="2026/7/3/1daecb10-dfd5-4c8b-8d91-1b814202e222/update-kindle-cupcake-NS6573_user_7595_0013054618500.bin",
        sha256="c32021cb6f3237c46a3584ed772f7363cdb8b78c60d4f652308c12b6649b6806",
    ),
    "7632": cdn_ota(
        path="2026/9/7/20c41dfa-a912-40c0-9064-1c15429dd0dd/update-kindle-cupcake-NS6574_user_7632_0013121736836.bin",
        sha256="e2a5746b6c34e0c4972ba6eae0051cc99535971a40e044c5afb3e79b276704e3",
    ),
    "8146": cdn_ota(
        path="2026/9/15/ed714220-c65c-4ec9-bb80-0aefec33433e/update-kindle-cupcake-NS65741_user_8146_0013222531716.bin",
        sha256="1676b09da659b8aebf2c486223ee60f9c218738a87844cddffa5beba28f7710f",
    ),
    "8149": cdn_ota(
        path="2026/9/28/ec6cb43b-e7b3-4c30-a0f6-1fe759026d5a/update-kindle-cupcake-NS65741_user_8149_0013222532484.bin",
        sha256="4c75d2b03cd391dbc28449e39341568d23e84e86fc86ffa14baafbcd3e74d4b2",
    ),
    "8338": cdn_ota(
        path="2026/10/14/80ea1e16-2c53-496a-a9e7-dca4787f83b4/update-kindle-cupcake-NS6575_user_8338_0013323244164.bin",
        sha256="6f076e3193bd0431818147fe0f41172d55ed2fa8361f88b90368bdbed6da310b",
        verified=True,
    ),
    "8888": cdn_ota(
        path="2026/11/25/c5de0256-c03b-4cdd-a570-e4baeae20a42/update-kindle-cupcake-NS65751_user_8888_0013759592580.bin",
        sha256="670f709c5651f143894e4c802f201bc5294b6f5a3d47fc3db8f4df6c6fd2cbd5",
        verified=True,
    ),
}
DEFAULT_BUILD = "8888"

FASTBOOT_MODE = (
    "Unplug the USB cable. Press and hold the action button, the circle on top,"
    " and keep holding while you plug the cable back in, until the light in the"
    " middle turns solid green."
)
CUPCAKE = Device(
    device_type_id="A1JJ0KFC4ZPNJ3",
    fastboot_command=BOOTONCE_BOOTLOADER,
    fastboot_mode=FASTBOOT_MODE,
    features=frozenset({Feature.AB_SLOTS, Feature.BOOT0, Feature.RPMB}),
    hardware_code=0x8167,
    keeps_recovery_command=True,
    models=frozenset({"AEOCK"}),
    name="cupcake",
    named_by_bootloader=False,
    product="CUPCAKE",
    reboots_into_fastboot=True,
    recovery_command=BOOT_RECOVERY,
    short_gesture=BUTTON_GESTURE,
    thread="https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-input-2018-cupcake.4797603/",
    title="Echo Input",
    unlock_keeps_misc=True,
)
SOURCE = Download(
    browser=True,
    directory="cupcake-v1.0.0",
    mirror=True,
    name="kamakiri-cupcake-v1.0.0.zip",
    root="kamakiri",
    sha256="bb76e4a86c90015ac80b5bd2aacb5e75b4caa3919f900f202ef480708cf6616f",
    size=23277412,
    url="https://xdaforums.com/attachments/kamakiri-cupcake-v1-0-0-zip.6371470/",
)
KAMAKIRI_V1_0_0 = Unlock(
    authors=(BENGRIS32, RORTIZ2),
    device=CUPCAKE,
    family="kamakiri",
    plan=(
        ClearBoot0Header(),
        ResetBcb(target="misc"),
        Write(image="bin/tee-cupcake.bin", label="write the TEE", target="tee2"),
        Write(image="bin/lk-cupcake.bin", label="write the bootloader", target="lk_a"),
        Write(image="bin/lk-cupcake.bin", label="write the bootloader", target="lk_b"),
        Write(image="bin/kaeru-cupcake.bin", label="write kaeru", target="expdb"),
        Write(
            image="bin/tee-cupcake-payload.bin",
            label="write the TEE payload",
            target="tee1",
        ),
        Write(
            image="bin/preloader-cupcake.bin",
            label="write the preloader",
            target=BOOT0,
            unrecoverable=True,
        ),
        PayloadCommand(
            command=SET_FASTBOOT_FLAG, label="set the fastboot flag", settle=5.0
        ),
        Reboot(label="restarting into kamakiri's fastboot"),
        FastbootFlash(
            image="bin/twrp-cupcake.img", label="write TWRP", target="recovery"
        ),
        Reboot(into="recovery", label="reboot into recovery"),
    ),
    requires=frozenset({Feature.AB_SLOTS, Feature.BOOT0, Feature.RPMB}),
    source=SOURCE,
    version="1.0.0",
)
CONFIG = DeviceConfig(
    adb_off_builds=frozenset({"8338", "8888"}),
    builds=BUILDS,
    default_build=DEFAULT_BUILD,
    default_target=FIREOS6,
    device=CUPCAKE,
    kamakiri_unlock=KAMAKIRI_V1_0_0,
    lk_values=frozenset({"6f7225e-20230407_012241", "8f885ae-20210414_070836"}),
    targets=(
        Target(
            device=CUPCAKE,
            goal=State.STOCK_BOOTED,
            installs=FireOs6(build=None),
            name=STOCK,
            summary=f"Amazon's Fire OS BUILD, {DEFAULT_BUILD} when left out,"
            " which erases the whole Echo and locks it again.",
            unlock=None,
        ),
        Target(
            device=CUPCAKE,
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
