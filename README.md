# Raspberry Pi fan speed in Mainsail

I already had the temperature of my Raspberry Pi in Mainsail. What I wanted to know was whether the fan was running and how fast it was turning. I could SSH into the Pi and get that information, so I figured I might as well put it right under the temperature.

| Temperature panel | Current |
| --- | ---: |
| Raspberry Pi<br>3,125 RPM · 29% PWM | 47.0°C |

That's an example of the layout. I was seeing about 3,125 RPM on the lowest setting. The 29% is the duty cycle Linux asked for. It doesn't mean the fan is turning at 29% of its maximum speed. The RPM comes from the tachometer, which is why I wanted to see both numbers.

The first version put a script tag in Mainsail's index.html. That worked fine until I started thinking about what would happen the next time I updated Mainsail. This version has Nginx add the tag as it serves the page, so there's nothing to put back in the Mainsail directory after an update.

[Check your Pi](#before-you-start) · [Install](#install) · [Verify](#3-verify) · [Remove it](#remove-it)

## What it does

A Python service reads the [Linux pwm-fan driver](https://docs.kernel.org/hwmon/pwm-fan.html) every three seconds and replaces a small JSON file in RAM. The browser checks every five seconds while the tab is visible. A missing reading, failed request or sample at least 15 seconds old shows **Fan unavailable**. A measured zero is still zero.

Linux keeps running the fan. This doesn't change the fan curve, send commands to Klipper or monitor the part cooling fan. It's an unofficial display customization, not an alarm.

Use this on **one Pi serving its own Mainsail dashboard** at the site root. If you switch printers in Mainsail, the readings will still belong to the web server's Pi. Don't use it for that setup.

## Before you start

I used a Pi 5 with the fan plugged into the dedicated connector, Debian 12 and Mainsail 2.19.0. I checked the readings on the Pi and tested the Nginx substitution separately with the original Mainsail HTML. You'll need Python 3.8+, systemd user services, a modern browser and Nginx with [sub_filter](https://nginx.org/en/docs/http/ngx_http_sub_module.html). No pip packages or MQTT broker.

~~~sh
for d in /sys/class/hwmon/hwmon*; do
    if grep -qx pwmfan "$d/name"; then
        grep . "$d/name" "$d/fan1_input" "$d/pwm1"
    fi
done
/usr/sbin/nginx -V 2>&1 | grep -o -- --with-http_sub_module
~~~

Look for one pwmfan device with both readings and the module flag. If either is missing, stop here. The reader finds the first readable match by name because the hwmon number can change after a reboot.

Check for a **Raspberry Pi** row in the temperature panel. If yours has a different name, adjust the match in pi-fan.js. Sites using precompressed HTML, a proxy to another web server or a URL prefix may need different Nginx settings.

## Install

Wait until the printer is idle. Run these from the repo directory as your normal Pi user. Check for existing files and routes with the same names first. Keep the dashboard on a trusted network. Anyone who can reach the site can read the two new URLs unless you restrict them.

If you haven't downloaded the files yet, run this on the Pi:

~~~sh
git clone https://github.com/JohnLHolloway/mainsail-pi-fan.git
cd mainsail-pi-fan
~~~

### 1. Start the reader

~~~sh
install -Dm644 monitor.py ~/.local/share/pi-fan/monitor.py
install -Dm644 pi-fan.service ~/.config/systemd/user/pi-fan.service
loginctl show-user "$USER" -p Linger
~~~

If it says Linger=no, run the following to start the user manager at boot and keep it running after logout. This affects all services for your user. Note the original setting for removal.

~~~sh
sudo loginctl enable-linger "$USER"
~~~

~~~sh
systemctl --user daemon-reload
systemctl --user enable --now pi-fan.service
systemctl --user status pi-fan.service --no-pager
python3 -m json.tool /dev/shm/mainsail-pifan/sample.json
~~~

Give it a few seconds. Look for rpm and pwm. If you only see sample, check the hardware readings above. On upgrades, restart just pi-fan.service after replacing the reader.

### 2. Add two Nginx includes

This example assumes a Debian-style site named mainsail. Check the active path first and adjust as needed. Back up the site outside sites-enabled.

~~~sh
readlink -f /etc/nginx/sites-enabled/mainsail
sudo cp -a /etc/nginx/sites-available/mainsail "/etc/nginx/mainsail.before-fan.$(date +%s)"
sudo install -Dm644 pi-fan.js /usr/local/share/mainsail-pi-fan/pi-fan.js
sudo install -m644 pi-fan.conf /etc/nginx/snippets/pi-fan.conf
sudo install -m644 inject.conf /etc/nginx/snippets/pi-fan-inject.conf
sudoedit /etc/nginx/sites-available/mainsail
~~~

Add just the two include lines at these levels. Keep your existing directives. Don't create a second index location. Both the root and fallback routes need to serve /index.html through this location.

~~~nginx
server {
    # existing site settings
    include /etc/nginx/snippets/pi-fan.conf;

    location = /index.html {
        # existing cache settings
        include /etc/nginx/snippets/pi-fan-inject.conf;
    }
}
~~~

~~~sh
sudo nginx -t && sudo systemctl reload nginx
~~~

If the test fails, undo those lines and test again. No Klipper or Moonraker restart is needed.

### 3. Verify

~~~sh
curl -fsS http://localhost/pi-fan.json
curl -fsS http://localhost/ | grep -o '/pi-fan.js'
~~~

Use your actual site URL if different. Expect one script reference. Refresh Mainsail and give it five seconds. If the JSON is current but the display is missing, check the row name and the browser console. If you get a 403, check that Nginx can read the sample. Don't run the reader as root.

After an update, check the row and both includes. A change to the dashboard markup could break the name match and a replacement Nginx config could remove the includes.

## Remove it

Remove both include lines, then run:

~~~sh
sudo nginx -t && sudo systemctl reload nginx
~~~

Stop if the test or reload fails. Once it succeeds:

~~~sh
systemctl --user disable --now pi-fan.service
rm ~/.config/systemd/user/pi-fan.service ~/.local/share/pi-fan/monitor.py
systemctl --user daemon-reload
rm -f /dev/shm/mainsail-pifan/sample.json /dev/shm/mainsail-pifan/sample.tmp
rmdir /dev/shm/mainsail-pifan
sudo rm /etc/nginx/snippets/pi-fan.conf /etc/nginx/snippets/pi-fan-inject.conf
sudo rm /usr/local/share/mainsail-pi-fan/pi-fan.js
~~~

If you enabled lingering just for this and no other service needs it, restore the previous setting with **sudo loginctl disable-linger "$USER"**. Refresh the page.

## Tests

Run from the repo root on Linux with Python 3, Node 18+ and Nginx on PATH. The last test uses a temporary loopback server. You can pass it a clean Mainsail index.html instead of the built-in example.

~~~sh
python3 -m unittest test_monitor
node test_ui.js
python3 test_nginx.py
~~~

## Related notes

[Using the Lapis With My 3D Printer and Home Server](https://www.johnholloway.us/posts/lapis-3-what-i-leave-running.html) covers the Ender 3 V2 and Pi 5 setup I use.

[MIT license](LICENSE)
