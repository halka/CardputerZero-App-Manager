# CardputerZero: make Wi-Fi power save off and swap permanent (optional)

[日本語](DEVICE_SETUP.md) / [Back to README](README.en.md)

`cz-install.py` applies these workarounds only while it works, then restores the device.

| Workaround | When it is applied |
| --- | --- |
| Wi-Fi power save off | During install, update and remove |
| 1 GB of extra swap | During install and update |

If Wi-Fi also hangs while idle, or other work runs out of memory, the steps below keep them enabled all the time. Do this only if you need it.

Replace `user@host` in the commands with your device. Apart from the checks, the commands change device settings. Do not run them while an install or another task is running.

## Connect Cardputer by SSH
```bash
ssh user@host_or_ip_addres_of_cardputer
```

## Turn Wi-Fi power save off

With power save on, Wi-Fi can hang and SSH stops connecting. Turning it off drains the battery a little faster. These steps are for devices that use NetworkManager.

Check:

```bash
usr/sbin/iw dev wlan0 get power_save
```

Set it (creates one config file):

```bash
printf '[connection]\nwifi.powersave = 2\n' | sudo tee /etc/NetworkManager/conf.d/99-wifi-powersave-off.conf
```

Restart the device to apply it.

```bash
sudo reboot
```

Check again after the restart. `Power save: off` means it worked.

Undo (then restart):

```bash
sudo rm /etc/NetworkManager/conf.d/99-wifi-powersave-off.conf
```

## Add swap (1 GB)

The CardputerZero has little memory, and its built-in swap (zram) only compresses memory. Swap on the SD card gives more room, but it writes more to the card and is slow when used. Have at least 2 GB free on the SD card.

Check:

```bash
/usr/sbin/swapon --show; free -h; df -h /
```

Create and enable it (only if `/var/cz-swap` does not exist yet):

```bash
sudo fallocate -l 1G /var/cz-swap && sudo chmod 600 /var/cz-swap && sudo mkswap /var/cz-swap && sudo swapon -p 10 /var/cz-swap
```

Keep it enabled after restart:

```bash
grep -q '^/var/cz-swap ' /etc/fstab || echo '/var/cz-swap none swap sw,pri=10,nofail 0 0' | sudo tee -a /etc/fstab
```

With priority 10, zram is used first and the SD card only when that is not enough. While `/var/cz-swap` is enabled, `cz-install.py` does not add its temporary swap.

Undo:

```bash
sudo swapoff /var/cz-swap && sudo sed -i '\|^/var/cz-swap |d' /etc/fstab && sudo rm /var/cz-swap
```
