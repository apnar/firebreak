from __future__ import annotations

import contextlib
import enum
import subprocess
import time

from firebreak.devices import BY_NAME
from firebreak.reach.host import (
    adb_shell,
    run,
)
from firebreak.ui import (
    FatalError,
    again,
    title,
)

DISCARD_READ_BACK = """\
echo 3 > /proc/sys/vm/drop_caches; blockdev --flushbufs "$d"
z=$(dd if=/dev/zero bs=4096 count=256 2>/dev/null | md5sum)
r=$({dd} if="$d" bs=4096 skip=$n count=256 2>/tmp/firebreak-read | md5sum)
grep -q "^256+0 records in" /tmp/firebreak-read || exit 1
[ "$r" = "$z" ] || echo "{kept} TWRP $(getprop ro.twrp.version), $(uname -r)"
"""


DISCARD_SEED = """\
{dd} if=/dev/urandom of="$d" bs=4096 seek=$n count=256{no_truncate} \\
  2>/tmp/firebreak-write
grep -q "^256+0 records out" /tmp/firebreak-write || exit 1
sync
"""


DISCARD_TARGET = """\
d={userdata}
n=$(( $(blockdev --getsz "$d") / 8 - 512 ))
[ "$n" -gt 4096 ] || exit 1
"""


SLOT_OK = "slot-ok"


class Shell(enum.Enum):
    DELETED = "rm -f {path}; [ -e {path} ] || echo {ok}"
    ZEROED = (
        "n=$(( ($(wc -c < {path}) + 4095) / 4096 ));"
        " dd if=/dev/zero bs=4096 count=$n 1<>{path} 2>/dev/null && z=1;"
        ' sync; rm -f {path}; [ -e {path} ] || [ -z "$z" ] || echo {ok}'
    )
    DATA = f"""\
set -e
umount /sdcard /data 2>/dev/null || true
d={BY_NAME}/userdata
mke2fs -q -t ext4 -b 4096 "$d" $(( $(blockdev --getsz "$d") / 8 - 256 ))
mount -t ext4 "$d" /data
mountpoint -q /data
"""
    MAGISK = """\
set -e
mountpoint -q /data
cd /; cpio -idu < /tmp/magisk.cpio 2>/dev/null
chmod 700 /data/adb; chmod -R 755 /data/adb/magisk; chmod 600 /data/adb/magisk.db
sync
"""
    SYSTEM = """\
set -e
m=/tmp/fireos-system
mkdir -p $m
mountpoint -q $m || mount -t ext4 {system} $m
f=$m/etc/init.fosflags.sh
if [ {fosflags} = 1 ]; then
  sed -i 's/if \\[ $(( $FOS_FLAGS_ADB_ON & $FOSFLAGS )) != 0 \\]; then/if true; then/; \
s/^\\( *\\)unset_adb_persistent_property$/\\1true/' "$f"
  grep -q 'if true; then' "$f"
  if grep -q '^ *unset_adb_persistent_property$' "$f"; then exit 1; fi
fi
for h in {hosts}; do
  grep -q " $h\\$" $m/etc/hosts || echo "127.0.0.1 $h" >> $m/etc/hosts
done
sync; umount $m
"""
    FORMATTED = """\
umount /sdcard 2>/dev/null; umount /data 2>/dev/null; umount /cache 2>/dev/null
grep -q -E " /(cache|data|sdcard) " /proc/mounts && exit 1
for p in cache userdata; do
m=/$p
[ $p = userdata ] && m=/data
b={by_name}/$p
mke2fs -t ext4 -b 4096 $b $(( $(blockdev --getsz $b) / 8 )) >/dev/null 2>&1 || exit 1
e2fsdroid -e -S /file_contexts -a $m $b >/dev/null 2>&1 || exit 1
mount -t ext4 -o noatime,nosuid,nodev,noauto_da_alloc,discard $b $m || exit 1
done
mkdir -p /data/media/0 || exit 1
chown 1023:1023 /data/media /data/media/0 || exit 1
chmod 770 /data/media /data/media/0 || exit 1
restorecon -R /data/media || exit 1
mount -o bind /data/media/0 /sdcard || exit 1"""
    WIPED = (
        DISCARD_TARGET
        + "touch /data/.firebreak-wipe || exit 1\n"
        + DISCARD_SEED
        + """\
{format}
[ -e /data/.firebreak-wipe ] && exit 1
grep -q " /sdcard " /proc/mounts || exit 1
"""
        + DISCARD_READ_BACK
        + "echo {ok}\n"
    )
    UPDATES = """\
m=/tmp/fireos6-system
mkdir -p $m
for s in a b; do
  umount $m 2>/dev/null
  mount -t ext4 {by_name}/system_$s $m || {{ echo fos6-$s; continue; }}
  r=$(grep -l '^service otad ' $m/*.rc 2>/dev/null)
  u=$(grep -l '^service update_engine ' $m/*.rc $m/system/etc/init/*.rc 2>/dev/null)
  h=$m/system/etc/hosts
  p=$m/default.prop
  if [ -f $p ] && [ -f $h ]; then
    echo fos6-$s
    if grep -q '^ro.adb.secure=' $p; then
      sed -i 's|^ro.adb.secure=.*|ro.adb.secure={secure}|' $p
    else
      echo ro.adb.secure={secure} >> $p
    fi
    rm -f $m/adb_keys
    if [ {secure} = 1 ]; then
      cat {key} > $m/adb_keys
      chmod 0644 $m/adb_keys
      chcon u:object_r:adb_keys_file:s0 $m/adb_keys 2>/dev/null
    fi
    if [ -n "$r" ]; then
      grep -h -A 1 '^service otad ' $r | grep -q '^ *disabled$' || \
sed -i 's|^service otad .*|&\\n    disabled|' $r
    fi
    if [ -n "$u" ]; then
      sed -n '/^service update_engine /,/^[^ ]/p' $u | grep -q '^ *disabled$' || \
sed -i 's|^service update_engine .*|&\\n    disabled|' $u
    fi
    for n in {hosts}; do
      grep -q " $n\\$" $h || echo "127.0.0.1 $n" >> $h
    done
    sync
    k=1
    for n in {hosts}; do grep -q " $n\\$" $h || k=; done
    [ -n "$r" ] && ! grep -h -A 1 '^service otad ' $r | grep -q '^ *disabled$' && k=
    [ -n "$u" ] && ! sed -n '/^service update_engine /,/^[^ ]/p' $u | \
grep -q '^ *disabled$' && k=
    [ -n "$k" ] && echo off-$s
    if [ {secure} = 1 ]; then cmp -s {key} $m/adb_keys; else [ ! -e $m/adb_keys ]; fi \
&& grep -qx 'ro.adb.secure={secure}' $p && echo adb-$s
  fi
  umount $m
done
rm -f {key}
echo {ok}
"""
    STAGED = (
        "c=/data/csm2puffin; rm -f /cache/recovery/command /data/ota_package/*.bin;"
        " [ -e /cache/recovery/command ] || echo queue-clear;"
        " grep -q ' /data ' /proc/mounts"
        " && [ -f $c/original/rollback_required.txt ]"
        " && [ -s $c/migrated/map/map.db ] && echo staged;"
        ' for f in $c/status-reports/*; do [ -f "$f" ]'
        ' && echo "${{f##*/}}=$(cat "$f")"; done; echo {ok}'
    )
    STAGING = (
        'echo "init=$(getprop com.amazon.csm2puffin.INIT)'
        ' service=$(getprop init.svc.csm2puffin)"; echo {ok}'
    )
    MIGRATED = (
        'echo "boot=$(getprop sys.boot_completed)'
        ' init=$(getprop com.amazon.csm2puffin.INIT)";'
        " [ -s /data/ace/kvstorage/map.db ] && echo map-ok; echo {ok}"
    )
    WRITE = (
        "dd if={source} of={target} bs=1048576 2>/dev/null;"
        " sync; echo 3 > /proc/sys/vm/drop_caches"
    )


def active_slot() -> str:
    deadline = time.monotonic() + 600
    while True:
        said = polled(
            command=f"ps -A | grep -c update_engine; bcbtool get_active; echo {SLOT_OK}"
        )
        if said[-3:-2] == ["0"] and said[-1:] == [SLOT_OK]:
            return said[-2]
        if time.monotonic() > deadline:
            raise FatalError(
                message=f"the {title()} did not report its active slot, with no install"
                " running, within 10 minutes. Leave it powered. " + again()
            )
        time.sleep(5)


def adb_state() -> str:
    with contextlib.suppress(subprocess.TimeoutExpired):
        said = run(arguments=["adb", "get-state"], timeout=30).stdout.split("\n")
        return next(
            (line.strip() for line in said if line.strip() in {"device", "recovery"}),
            "",
        )
    return ""


def other_slot(*, slot: str) -> str:
    return "b" if slot == "a" else "a"


def polled(*, command: str) -> list[str]:
    try:
        return adb_shell(command=command, timeout=30).split(sep="\n")
    except subprocess.TimeoutExpired:
        return []
