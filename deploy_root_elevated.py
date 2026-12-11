"""N3 ROOT — elevated bring-up that works around two stock-path issues on a
real Goggles N3 (firmware 0900):

1. `/data/local/tmp` does not exist on this device, so `n3ctl.push_file()`'s
   `nc` receiver never lands. We create it first.
2. `push_file()` relies on `busybox nc -l` surviving as a background job of the
   `dji_services` shell; on this build the child is reaped immediately, so the
   socket connect is refused. We instead ship `tools/usb_adb.sh` over base64
   (the shell is already root) and start it detached with `setsid`.

Also normalises CRLF -> LF: a CRLF shebang (`#!/system/bin/sh\r`) makes the
script unrunnable.

Run elevated:
    .venv312\\python.exe deploy_root_elevated.py
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "app")
sys.path.insert(0, APP)
os.chdir(HERE)

import n3ctl  # noqa: E402

LOG_PATH = os.path.join(HERE, "deploy_root.log")
_log_file = open(LOG_PATH, "w", encoding="utf-8", buffering=1)


def log(msg: str) -> None:
    line = "[deploy] %s" % msg
    print(line, flush=True)
    _log_file.write(line + "\n")


def ensure_static_link() -> bool:
    """Give the DJI RNDIS adapter a routable IPv4 so :4444 is reachable."""
    ad = n3ctl.goggles_adapter()
    if not ad:
        log("no DJI RNDIS adapter (VID_2CA3 / MI_00) present")
        return False
    name = ad[0]
    ips = [ip for ip, _p, _o in n3ctl._adapter_ipv4_info(name)]
    if any(ip.startswith(("192.168.60.", "192.168.42.", "192.168.137."))
           for ip in ips):
        log("adapter '%s' already has %s" % (name, ips))
        return True
    for base in ("192.168.60", "192.168.42", "192.168.137"):
        ip = base + ".1"
        if n3ctl._add_adapter_ip(name, ip):
            n3ctl._ADDED_IP = (name, ip)
            n3ctl._reset_local_cache()
            log("added %s/24 to '%s'" % (ip, name))
            return True
        log("could not add %s/24" % ip)
    return False


def install_usb_adb_script() -> bool:
    """Write tools/usb_adb.sh to /data/local/tmp with LF endings."""
    data = open(os.path.join(APP, "tools", "usb_adb.sh"), "rb").read()
    text = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    b64 = base64.b64encode(text).decode("ascii")

    n3ctl.run_root(
        "mkdir -p /data/local/tmp; chmod 777 /data/local/tmp; "
        "rm -f /data/local/tmp/usb_adb.b64 /data/local/tmp/usb_adb.sh",
        timeout=6,
    )
    for i in range(0, len(b64), 128):
        n3ctl.run_root(
            "printf '%%s' '%s' >> /data/local/tmp/usb_adb.b64" % b64[i:i + 128],
            timeout=8,
        )
    out = n3ctl.run_root(
        "base64 -d /data/local/tmp/usb_adb.b64 > /data/local/tmp/usb_adb.sh; "
        "chmod 755 /data/local/tmp/usb_adb.sh; "
        "wc -c /data/local/tmp/usb_adb.sh; md5sum /data/local/tmp/usb_adb.sh",
        timeout=8,
    )
    log("pushed usb_adb.sh (lf): %s" % out.replace("\n", " | "))
    return str(len(text)) in out


def launch_adb_switch() -> None:
    try:
        n3ctl.run_root(
            "setsid sh /data/local/tmp/usb_adb.sh "
            ">/data/local/tmp/usb_adb.out 2>&1 </dev/null &",
            timeout=1,
        )
    except OSError:
        pass  # the RNDIS link drops as the gadget is reconfigured


def wait_for_adb(timeout: float = 90.0) -> list:
    adb = n3ctl.find_adb()
    if not adb:
        log("adb.exe not found")
        return []
    deadline = time.time() + timeout
    while time.time() < deadline:
        devs = n3ctl.adb_devices(adb)
        if devs:
            log("adb: %s" % (devs,))
            return devs
        time.sleep(2)
    log("adb did not enumerate within %.0fs" % timeout)
    return []


def main() -> int:
    log("admin=%s python=%s" % (n3ctl.is_admin(), sys.version.split()[0]))
    if not n3ctl.is_admin():
        log("must run elevated (static RNDIS address + libusb payload)")
        return 2

    ad = n3ctl.goggles_adapter()
    log("adapter=%s" % (ad,))

    if not n3ctl.is_root():
        ensure_static_link()
        log("starting root shell ...")
        if not n3ctl.start_root(log=log):
            log("start_root FAILED")
            log(json.dumps(n3ctl.find_n3(log=log), ensure_ascii=False))
            return 1
    log("root: %s" % n3ctl.run_root("id").strip())
    log("firmware: %s" % json.dumps(n3ctl.firmware_info(root=n3ctl.run_root),
                                    ensure_ascii=False))

    if not n3ctl.adb_devices():
        if not install_usb_adb_script():
            log("usb_adb.sh push looks incomplete; continuing anyway")
        log("switching USB composition to adb (RNDIS link will drop) ...")
        launch_adb_switch()
        devs = wait_for_adb()
        if not devs:
            return 1
    else:
        log("adb already present: %s" % (n3ctl.adb_devices(),))

    adb = n3ctl.find_adb()
    log("adb id: %s" % n3ctl.adb_shell("id", adb))
    log("firmware: %s" % n3ctl.adb_shell(
        "getprop dji.prop.external_version", adb))
    log("usb state: %s" % n3ctl.adb_shell("getprop sys.usb.state", adb))
    log("done")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    finally:
        _log_file.close()
