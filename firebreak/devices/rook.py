from __future__ import annotations

from firebreak.cache import Download
from firebreak.devices.authors import RORTIZ2
from firebreak.plugin import (
    BOOT0,
    Device,
    DeviceConfig,
    FastbootFlash,
    Feature,
    ForceFastboot,
    OneSlot,
    Reboot,
    Target,
    Unlock,
    Write,
    ZeroRpmb,
)
from firebreak.states import State
from firebreak.targets import FIREOS5, STOCK
from firebreak.updates import cdn_ota

BUILD = "690918120"
BUILDS = {
    "5.5.3.1": cdn_ota(
        path="8b8e225488f008013eb0a0f6acfdd1ae/update-kindle-rook-304.6.4.1_user_641575420.bin",
        sha256="d6eca1e61fb1e8fff481d37f2f59fe19b6f451c127ebe5f07dafe172455de8fc",
        verified=True,
    ),
    "5.5.3.4": cdn_ota(
        path="b167e0a1bfcdc93b365e9a0679ec0d8c/update-kindle-rook-304.6.4.7_user_647591020.bin",
        sha256="dcd5efffbb9e9fdc1ba98fb6af50b22172433793eac0f5d6101a8db58fc68675",
        verified=True,
    ),
    "5.5.4.6": cdn_ota(
        path="f9277e8b06f7f9a2c9283e86c7ee8742/update-kindle-rook-304.6.6.6_user_666694220.bin",
        sha256="65bc8407543bf6004167d4f901ae213e2953a9dc513d6c9da8fe2d66df405ffa",
        verified=True,
    ),
    "5.5.5.3": cdn_ota(
        path="091f2980d2b4e2a85d3acced4201d2fc/update-kindle-rook-304.6.7.9_user_679758120.bin",
        sha256="1ae4921f97cfabc41cbb7f59a0a431481b63339a7e8a3ec03dfd11dd11ab0fe8",
        verified=True,
    ),
    "5.5.5.4": cdn_ota(
        path="97421dc09e0dc7aeba22e9cb79dbc96b/update-kindle-rook-304.6.8.0_user_680766520.bin",
        sha256="8ec91c27af977d4237a8c114f45e0d81b370441f50c7ce8d9c7569eb6fa656b4",
        verified=True,
    ),
    "5.5.5.4-7675": cdn_ota(
        path="6369b742a629a9afcd0bc855f75fc7a2/update-kindle-rook-304.6.8.0_user_680767520.bin",
        sha256="3e43e26950925f96e679196ba20f06b75550e851141365568229805d8f0387e9",
        verified=True,
    ),
    "5.5.5.5": cdn_ota(
        path="59a89173fd17832d82d797fbb3151921/update-kindle-rook-304.6.8.1_user_681777120.bin",
        sha256="fac62ac038c70bc7b64c0aac16c0fce61312910fc2fae05fadf2a1970310004f",
        verified=True,
    ),
    "5.5.6.9": cdn_ota(
        path="2025/8/5/f1b3e476-966e-4efc-a7ea-102ab6db7c81/update-kindle-rook-304.6.9.0_user_690916520.bin",
        sha256="839f065075556ad51b4c800b7aa45ed60172c8c34a4c2fdc58dd405db016c216",
        verified=True,
    ),
    "5.5.6.9-9176": cdn_ota(
        path="2025/11/24/66e40502-7e2d-408d-8dde-9eaac6f66b89/update-kindle-rook-304.6.9.0_user_690917620.bin",
        sha256="ae5eeb7ed37cea3c1cd8dc9340bb9b2f24d9452eb6d3be138e375790469ef673",
        verified=True,
    ),
    "5.5.6.9-9180": cdn_ota(
        path="2026/8/14/c958d98b-0736-4aca-96e9-6ec10825977a/update-kindle-rook-304.6.9.0_user_690918020.bin",
        sha256="19b3ba8cc479c54493fb71b60e70eab90f08aa3680b2ba595378f72e2d0dd4a2",
        verified=True,
    ),
    "5.5.6.9-9181": cdn_ota(
        path="2026/10/22/9313dd52-baa6-4a57-aaed-986f50deb2fb/update-kindle-rook-304.6.9.0_user_690918120.bin",
        sha256="616db16df6b1b8a94fa756e8aa970dd4f062c61d1d0d816c34807417f85cb5aa",
        verified=True,
    ),
}
ROOK = Device(
    backup_rate=15 << 20,
    fastboot_mode=(
        "Unplug the USB cable and the power cable. Plug the power cable back in"
        " while you hold all three buttons on top: volume up, volume down and"
        " mute. Let go when the screen shows FASTBOOT mode, then plug the USB"
        " cable back in."
    ),
    features=frozenset({Feature.BOOT0, Feature.RPMB, Feature.SCREEN}),
    full_restore=False,
    hides_updater=False,
    models=frozenset({"AEORK"}),
    name="rook",
    product="ROOK",
    thread="https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-spot-2017-rook.4754878/",
    title="Echo Spot (1st Generation)",
    twrp_models=frozenset({"Echo Spot"}),
)
SOURCE = Download(
    browser=True,
    directory="rook-v2.0.0",
    mirror=True,
    name="amonet-rook-v2.0.0.zip",
    sha256="be856ba4c880fc2b8664d326d7b9cbe8e2f74d2cc82718cc4aa6a895c0e2418f",
    size=42696815,
    url="https://xdaforums.com/attachments/amonet-rook-v2-0-0-zip.6374234/",
)
AMONET_V2_0_0 = Unlock(
    authors=(RORTIZ2,),
    device=ROOK,
    family="amonet",
    plan=(
        ZeroRpmb(expect=b"AMZN"),
        Write(image="bin/tz.img", label="write the TEE", target="tee2"),
        Write(image="bin/lk.bin", label="write the bootloader", target="lk"),
        Write(image="bin/rook-kaeru.bin", label="write kaeru", target="expdb"),
        Write(
            image="bin/tee-payload.bin", label="write the TEE payload", target="tee1"
        ),
        Write(
            image="bin/preloader.img",
            label="write the preloader",
            target=BOOT0,
            unrecoverable=True,
        ),
        ForceFastboot(target="MISC"),
        Reboot(),
        FastbootFlash(image="bin/twrp.img", label="write TWRP", target="recovery"),
        Reboot(into="recovery", label="reboot into recovery"),
    ),
    requires=frozenset({Feature.BOOT0, Feature.RPMB}),
    source=SOURCE,
    version="2.0.0",
)
VERSION = "5.5.6.9-9181"
FIREOS = BUILDS[VERSION]
CONFIG = DeviceConfig(
    builds=BUILDS,
    default_build=VERSION,
    default_target=FIREOS5,
    device=ROOK,
    fastbrick=AMONET_V2_0_0,
    fireos5_builds=frozenset(BUILDS),
    lk_values=frozenset({
        "d9a2246-20180702_202914",
        "23aaf52-20191227_032916",
        "beb022a-20211202_232416",
        "c1c79aa-20220824_171625",
    }),
    targets=(
        Target(
            device=ROOK,
            goal=State.STOCK_BOOTED,
            installs=OneSlot(build=BUILD, package=FIREOS),
            name=STOCK,
            summary=f"Amazon's Fire OS BUILD, {VERSION} when left out, which erases"
            " the whole Echo.",
            unlock=None,
        ),
        Target(
            device=ROOK,
            goal=State.ROOTED,
            installs=OneSlot(build=BUILD, package=FIREOS),
            name=FIREOS5,
            summary=f"root adb on Fire OS {VERSION} ({BUILD}), installed over an"
            " older Fire OS 5 if need be, which keeps the Echo's setup; with"
            " --factory-reset, the Echo erased.",
            unlock=AMONET_V2_0_0,
        ),
    ),
)
