# CardputerZero: Wi-Fi 省電力オフとスワップを恒久化する(任意)

[English](DEVICE_SETUP.md) / [日本語版 | Japanese](DEVICE_SETUP.ja.md) / [README に戻る](README.ja.md)

`cz-install.py` は、インストールなどの作業中だけ次の対策をして、終わったら元に戻します。

| 対策 | 作業中の動き |
| --- | --- |
| Wi-Fi の省電力 | インストール・更新・削除の間だけ切る |
| スワップ | インストール・更新の間だけ 1GB を追加する |

待機中にも Wi-Fi が固まる、ほかの作業でもメモリが足りない、といった場合は、この手順で常に有効にできます。必要な人だけ実行してください。

## SSHでCardputerに接続する
```bash
ssh user@host_or_ip_addres_of_cardputer
```

## Wi-Fi の省電力を切る

省電力が有効だと、Wi-Fi が固まって SSH がつながらなくなることがあります。切ると、バッテリーの減りは少し早くなります。以下は NetworkManager を使っている本体向けです。

確認:

```bash
/usr/sbin/iw dev wlan0 get power_save
```

設定する(設定ファイルを1つ作る):

```bash
printf '[connection]\nwifi.powersave = 2\n' | sudo tee /etc/NetworkManager/conf.d/99-wifi-powersave-off.conf
```

反映するには再起動します。

```bash
sudo reboot
```

起動後にもう一度確認して、`Power save: off` なら完了です。

元に戻す(このあと再起動):

```bash
sudo rm /etc/NetworkManager/conf.d/99-wifi-powersave-off.conf
```

## スワップを追加する(1GB)

CardputerZero はメモリが少なく、元からあるスワップ(zram)はメモリを圧縮して使うものです。SD カードにスワップを足すと余裕が増えますが、SD カードへの書き込みが増え、スワップを使う場面では遅くなります。SD カードの空きは 2GB 以上を目安にしてください。

確認:

```bash
/usr/sbin/swapon --show; free -h; df -h /
```

作成して有効にする(`/var/cz-swap` がまだないときだけ):

```bash
sudo fallocate -l 1G /var/cz-swap && sudo chmod 600 /var/cz-swap && sudo mkswap /var/cz-swap && sudo swapon -p 10 /var/cz-swap
```

再起動後も有効にする:

```bash
grep -q '^/var/cz-swap ' /etc/fstab || echo '/var/cz-swap none swap sw,pri=10,nofail 0 0' | sudo tee -a /etc/fstab
```

優先度を 10 にしているので、zram を先に使い、足りないときだけ SD カードを使います。`/var/cz-swap` が有効な本体では、`cz-install.py` は作業中のスワップを追加しません。

元に戻す:

```bash
sudo swapoff /var/cz-swap && sudo sed -i '\|^/var/cz-swap |d' /etc/fstab && sudo rm /var/cz-swap
```
