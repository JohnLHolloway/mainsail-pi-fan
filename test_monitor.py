from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from monitor import sample


class FanTest(unittest.TestCase):
    def test_readings(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            fan = root / 'hwmon7'
            fan.mkdir()
            self.assertNotIn('rpm', sample(root))
            (fan / 'name').write_text('pwmfan\n')
            for rpm, pwm, expected in [(0, 0, 0), (3125, 75, 29), (5000, 255, 100)]:
                (fan / 'fan1_input').write_text(str(rpm))
                (fan / 'pwm1').write_text(str(pwm))
                reading = sample(root)
                self.assertEqual((reading['rpm'], reading['pwm']), (rpm, expected))
            for invalid in ('bad', '256', '-1'):
                (fan / 'pwm1').write_text(invalid)
                self.assertNotIn('rpm', sample(root))
            (fan / 'pwm1').write_text('75')
            (fan / 'name').write_text('another-device')
            self.assertNotIn('rpm', sample(root))
