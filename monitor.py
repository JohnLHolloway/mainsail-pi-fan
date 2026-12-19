"""Read Linux pwmfan telemetry. Never write to sysfs."""
import json
import os
from pathlib import Path
import time


def sample(root=Path('/sys/class/hwmon')):
    data = {'sample': time.monotonic_ns() // 1_000_000}
    for device in sorted(root.glob('hwmon*')):
        try:
            if (device / 'name').read_text().strip() != 'pwmfan':
                continue
            rpm = int((device / 'fan1_input').read_text())
            pwm = int((device / 'pwm1').read_text())
            if rpm >= 0 and 0 <= pwm <= 255:
                data.update(rpm=rpm, pwm=round(pwm * 100 / 255))
                break
        except (OSError, ValueError):
            continue
    return data


def main():
    out = Path('/dev/shm/mainsail-pifan')
    out.mkdir(mode=0o755, exist_ok=True)
    info = out.lstat()
    if out.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise RuntimeError('Unsafe output directory')
    tmp = out / 'sample.tmp'
    while True:
        tmp.write_text(json.dumps(sample()))
        tmp.replace(out / 'sample.json')
        time.sleep(3)


if __name__ == '__main__':
    main()
