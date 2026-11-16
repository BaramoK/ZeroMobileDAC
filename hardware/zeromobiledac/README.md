# Configuration matérielle de ZeroMobileDAC

État de référence relevé en lecture seule sur l’hôte `zeromobiledac` le **16 novembre 2026**. Cette documentation décrit le matériel identifié et son état constaté ; elle ne constitue ni un installateur ni une configuration à déployer telle quelle. Les valeurs dépendantes de l’installation et les secrets ne sont pas recopiés.

## Matériel observé

| Élément | Identification / état constaté |
| --- | --- |
| Carte | Raspberry Pi Zero 2 W, révision 1.0 |
| Processeur | 4 cœurs ARM Cortex-A53, architecture `aarch64` |
| Mémoire | 512 Mio nominaux pour ce modèle ; le noyau déclare `MemTotal=473792 kB` (environ 463 Mio utilisables) |
| Stockage | Périphérique microSD `mmcblk0` de 57,7G selon `lsblk` ; partition système ext4 `mmcblk0p2` de 57,6G |
| DAC | Carte son ALSA `BossDAC`, périphérique `hw:0,0`, pilote PCM512x ; overlay actif `allo-boss-dac-pcm512x-audio` |
| UPS | Pi Zero UPS HAT (A), capteur INA219 détecté sur le bus I²C 1 à l’adresse `0x43` |
| Wi-Fi | Interfaces Linux `wlan0` (point d’accès) et `wlan1` (client) ; un adaptateur USB Ralink RT2870/RT3070 est détecté |
| Bluetooth | Service Bluetooth Linux actif ; utilisé avec BlueALSA pour l’audio A2DP |
| Alimentation | Configuration prévue : alimentation 5 V USB-C, 2,5 A minimum ; bloc effectivement utilisé et capacité de la batterie non relevés |

Le nom `BossDAC` et l’overlay Allo sont ceux de la machine. Ils diffèrent de la désignation « Innomaker HiFi DAC » employée dans certaines pages du dépôt ; l’identification du fabricant/modèle physique de la carte reste à confirmer à partir de l’étiquette ou du manuel correspondant.

## Configuration matérielle logicielle associée

- Démarrage headless, sans écran utilisé.
- I²C activé pour le capteur INA219.
- Son embarqué désactivé ; ALSA expose le DAC comme première carte (`card 0`, `device 0`).
- Deux interfaces Wi-Fi sont présentes. Leur état IPv4/IPv6 et les anomalies réseau constatées sont consignés dans [`ecarts-guide-machine.md`](ecarts-guide-machine.md).
- Les principaux paramètres de démarrage et de fréquence sont répertoriés dans [`firmware-settings.md`](firmware-settings.md).

## Documents liés

- [Logiciels et services](../../software/zeromobiledac/logiciels-et-services.md)
- [Firmware et paramètres de démarrage](firmware-settings.md)
- [Écarts entre le guide et la machine](ecarts-guide-machine.md)
- [Guide complet](../../Guides/COMPLETE_GUIDE_ZeroMobileDAC.md)
- [Manuel DAC conservé dans le dépôt](../../Hardware%20manuels/HIFI%20DAC%20User%20ManualV1.7.pdf)
- [Manuel Pi Zero UPS HAT (A)](../../Hardware%20manuels/Pi%20Zero%20UPS%20HAT%20%28A%29.pdf)

> Les mesures et états sont un instantané du 16 novembre 2026 ; ils peuvent changer après une mise à jour ou une intervention sur la machine.
