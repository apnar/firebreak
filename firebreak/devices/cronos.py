from __future__ import annotations

from firebreak.cache import Download
from firebreak.devices.authors import RORTIZ2
from firebreak.plugin import (
    BOOT0,
    ClearBoot0Header,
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
from firebreak.targets import FIREOS6, STOCK
from firebreak.updates import cdn_ota

BUILD = "0013759593604"
BUILDS = {
    "5411": cdn_ota(
        path="2024/8/24/85a7d532-f280-45a4-9fbb-cbbe9dcad8b9/update-kindle-cronos-NS6564_user_5411_0010705249156.bin",
        sha256="5b2340caafff924ce96df8356839a6bf95a09049f6a9c65639e0b1982e0de0d6",
        verified=True,
    ),
    "6208": cdn_ota(
        path="2025/11/28/4aeb318b-85ca-42b2-96b3-121ec0fddf53/update-kindle-cronos-NS6571_user_6208_0012584501380.bin",
        sha256="7d3ba18a09924215da083e5227129cddb16fad4929363bdfc3f3d075e4c04b46",
        verified=True,
    ),
    "6225": cdn_ota(
        path="2026/2/4/252f1988-ee5b-41be-8cdf-34a79811ac7a/update-kindle-cronos-NS6571_user_6225_0012584505732.bin",
        sha256="3e6d8d970cb86540d7d775c33aa5660f042f52d7624e8daa3fb40e03498e1525",
        verified=True,
    ),
    "6426": cdn_ota(
        path="2026/3/7/546c2f27-5908-4d3f-bcb5-ef20d4a11bfe/update-kindle-cronos-NS6572_user_6426_0012718774916.bin",
        sha256="2a203c8a368e300fee3d205714906b8254cc2abc24f26d31d60fa0e34fa0034b",
        verified=True,
    ),
    "6436": cdn_ota(
        path="2026/3/21/347ab2dd-f40d-44cc-a522-7bbcd2291300/update-kindle-cronos-NS6572_user_6436_0012718777476.bin",
        sha256="a9e3e9cf45cfff711867fd481082328f5bbb8359549ac272c87cd3a853172b19",
        verified=True,
    ),
    "6451": cdn_ota(
        path="2026/4/14/7e7e891c-99ea-4960-b523-38771b7da3b7/update-kindle-cronos-NS6572_user_6451_0012718781316.bin",
        sha256="e2a04c8e52bd969aed51b09cc2e5ca6cb396258e521320e5e1de20b420e05afc",
        verified=True,
    ),
    "6567": cdn_ota(
        path="2026/6/1/fe976fd3-4699-442c-a1d7-5a06dd02683c/update-kindle-cronos-NS6573_user_6567_0012853028740.bin",
        sha256="a5ab392866db0cad94d82140427ef2cc7df723cee519114b137a833f57f83e41",
        verified=True,
    ),
    "7577": cdn_ota(
        path="2026/6/12/5ae0fd6d-787f-4d55-ae83-f1b06a4c4e05/update-kindle-cronos-NS6573_user_7577_0012920396164.bin",
        sha256="933ba1d4b75fa03b63586812f3a9a8d3b61e6c055c3b1e07c573f02462254c9b",
        verified=True,
    ),
    "7595": cdn_ota(
        path="2026/7/3/dc61ef91-8ee8-4701-b984-9662d281b269/update-kindle-cronos-NS6573_user_7595_0013054618500.bin",
        sha256="e042e20b37043294398ba33288f5dbd38aba423e524eb8cb3dcdd576978807d2",
        verified=True,
    ),
    "7632": cdn_ota(
        path="2026/9/6/4c1d7079-2c3b-49e8-833b-571b9055796d/update-kindle-cronos-NS6574_user_7632_0013121736836.bin",
        sha256="5df57fa7d006202f44b1b3e31be7f1386105b0b9f2e30bc41abb7a0602b5b28e",
        verified=True,
    ),
    "7636": cdn_ota(
        path="2026/9/12/09eb5e19-5dc4-47a5-8a83-7c5f99aa7c54/update-kindle-cronos-NS6574_user_7636_0013121737860.bin",
        sha256="cbf6dc71071c62f3fcbd292ae49f35121c3d8bb837d0fe5b8f5e042cdbf571a2",
        verified=True,
    ),
    "8146": cdn_ota(
        path="2026/9/15/ebf96e81-5d5f-41de-a712-4db3054a5ae0/update-kindle-cronos-NS65741_user_8146_0013222531716.bin",
        sha256="8fd93ee0270d60532a5d8b05a3cc713af39e3c40ff598da56c687fcd5fe19655",
        verified=True,
    ),
    "8149": cdn_ota(
        path="2026/9/28/d8beae39-5193-4cbe-8efd-b1ea742e772e/update-kindle-cronos-NS65741_user_8149_0013222532484.bin",
        sha256="fa6203b55d8764201cd531507750e66e1ab2215969433b52d715a4b6089f1b09",
        verified=True,
    ),
    "8150": cdn_ota(
        path="2026/10/14/5af491be-2379-40a8-9a16-6fee6ea96f5c/update-kindle-cronos-NS65741_user_8150_0013222532740.bin",
        sha256="2c4f0a6bc38157f94aed3e1cbc70c3d2293a8c3bb6fffaf5f44f0f24da5f8a7e",
        verified=True,
    ),
    "8151": cdn_ota(
        path="2026/10/21/46cb2d0d-1d6c-4188-9489-d95779600154/update-kindle-cronos-NS65741_user_8151_0013222532996.bin",
        sha256="7f85565518d16041312e88d1319760a744637681d092d1614d4596479f7f05a5",
        verified=True,
    ),
    "8851": cdn_ota(
        path="2026/11/12/c155f085-0ef9-4fc9-b6ec-0776f4cebf9b/update-kindle-cronos-NS65751_user_8851_0013524702084.bin",
        sha256="216282efaa846fcfb12baaf3766cc4d090202a7bd35e05bd87e94e7e3e8039f4",
        verified=True,
    ),
    "8890": cdn_ota(
        path="2026/11/27/ccd84286-1dae-4faa-b5e6-992210a7a422/update-kindle-cronos-NS65751_user_8890_0013759593092.bin",
        sha256="f5d92220f725419b7aec2a8bd8513db15fcfe41a1a50762b1866d54b6d8a1985",
        verified=True,
    ),
    "8892": cdn_ota(
        path="2026/12/7/5f31a6aa-3f46-4927-9859-92cdbe4675a2/update-kindle-cronos-NS65751_user_8892_0013759593604.bin",
        sha256="6319b535a11cbab4d8d2a3331c894698f7dd80796fb5029547d9dcc70a621c03",
        verified=True,
    ),
}
CRONOS = Device(
    fastboot_mode=(
        "Unplug the USB cable and the power cable. Plug the power cable back in"
        " while you hold all three buttons on top: volume up, volume down and"
        " mute. Let go when the screen shows FASTBOOT mode, then plug the USB"
        " cable back in."
    ),
    features=frozenset({Feature.BOOT0, Feature.RPMB}),
    full_restore=False,
    hides_updater=False,
    models=frozenset({"AEOCN"}),
    name="cronos",
    product="CRONOS",
    thread="https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-show-5-2nd-gen-2021-cronos.4772596/",
    title="Echo Show 5 (2nd Generation)",
    twrp_models=frozenset({"Echo Show 5"}),
)
SOURCE = Download(
    browser=True,
    directory="cronos-v2.0.2",
    mirror=True,
    name="amonet-cronos-v2.0.2.zip",
    sha256="7d0139c3122f926e4c9cee62013077570aa8d6e1bb00fbd93721810a1a72972d",
    size=44226582,
    url="https://xdaforums.com/attachments/amonet-cronos-v2-0-2-zip.6404643/",
)
AMONET_V2_0_2 = Unlock(
    authors=(RORTIZ2,),
    device=CRONOS,
    family="amonet",
    plan=(
        ClearBoot0Header(),
        ZeroRpmb(expect=b"AMZN"),
        Write(image="bin/tz.img", label="write the TEE", target="tee2"),
        Write(image="bin/lk.bin", label="write the bootloader", target="lk"),
        Write(image="bin/cronos-kaeru.bin", label="write kaeru", target="expdb"),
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
        FastbootFlash(image="bin/twrp.img", label="write TWRP", target="swdl"),
        Reboot(into="recovery", label="reboot into recovery"),
    ),
    requires=frozenset({Feature.BOOT0, Feature.RPMB}),
    source=SOURCE,
    version="2.0.2",
)
VERSION = "8892"
FIREOS = BUILDS[VERSION]
CONFIG = DeviceConfig(
    builds=BUILDS,
    default_build=VERSION,
    default_target=FIREOS6,
    device=CRONOS,
    fastbrick=AMONET_V2_0_2,
    lk_values=frozenset({"3c87b1c-20220128_013456", "44072a3-20240709_162755"}),
    targets=(
        Target(
            device=CRONOS,
            goal=State.STOCK_BOOTED,
            installs=OneSlot(build=BUILD, package=FIREOS),
            name=STOCK,
            summary=f"Amazon's Fire OS BUILD, {VERSION} when left out, which erases"
            " the whole Echo.",
            unlock=None,
        ),
        Target(
            device=CRONOS,
            goal=State.ROOTED,
            installs=OneSlot(build=BUILD, package=FIREOS),
            name=FIREOS6,
            summary=f"root adb on Fire OS 6 {VERSION}, installed over an older"
            " build if need be, which keeps the Echo's setup; with"
            " --factory-reset, the Echo erased.",
            unlock=AMONET_V2_0_2,
        ),
    ),
)
