# ZeroMobileDAC

## Guide de Configuration Complet

**Raspberry Pi Zero 2W • DietPi • DAC Innomaker PCM5122**

**Audio Haute Fidélité avec AirPlay 2 • Bluetooth • WiFi**

Version 1.0 — Juillet 2026

---

## Table des matières

- [1. Introduction générale](#1-introduction-générale)
- [2. Prérequis matériels et logiciels](#2-prérequis-matériels-et-logiciels)
- [3. Configuration réseau DietPi](#3-configuration-réseau-dietpi)
- [4. Installation du DAC Innomaker PCM5122](#4-installation-du-dac-innomaker-pcm5122)
- [5. Installation Shairport-Sync (AirPlay 2)](#5-installation-shairport-sync-airplay-2)
- [6. Configuration Bluetooth Audio (BlueALSA)](#6-configuration-bluetooth-audio-bluealsa)
- [7. Optimisations WiFi (Power Save)](#7-optimisations-wifi-power-save)
- [8. Architecture finale du système](#8-architecture-finale-du-système)
- [9. Dépannage et commandes utiles](#9-dépannage-et-commandes-utiles)
- [10. Annexes](#10-annexes)

---

## 1. Introduction générale

### Objectif du projet ZeroMobileDAC

**ZeroMobileDAC** est une plateforme audio haute fidélité basée sur un **Raspberry Pi Zero 2W**, combinant un **DAC Innomaker PCM5122** avec les protocoles **AirPlay 2** et **Bluetooth A2DP**. Le système fonctionne en mode **headless** (sans interface graphique) pour une consommation énergétique minimale et une fiabilité optimale.

### Fonctionnalités principales

- Audio haute fidélité via DAC PCM5122 (Innomaker HiFi DAC)
- Récepteur AirPlay 2 — Diffusion audio depuis iPhone, iPad, Mac
- Récepteur Bluetooth A2DP — Diffusion audio depuis smartphones/tablettes
- Configuration WiFi stable — Point d'accès (hotspot) + client Internet
- Stack audio pur ALSA — Sans PulseAudio ni PipeWire
- Mode headless — Déploiement minimal sans écran ni interface graphique
- Services systemd — Gestion automatisée au démarrage

---

## 2. Prérequis matériels et logiciels

### Matériel requis

| Composant | Spécification | Rôle |
|-----------|--------------|------|
| Carte mère | Raspberry Pi Zero 2W | Processeur principal 1.2 GHz ARM Cortex-A53 |
| DAC | Innomaker HiFi DAC (PCM5122) | Conversion numérique-analogique 24-bit/192kHz |
| Alimentation | 5V USB-C 2.5A minimum | Éviter les craquements audio |
| Stockage | microSD 32GB+ | OS DietPi + services |
| Réseau | WiFi BCM 802.11ac intégré | Connectivité et AirPlay 2 |
| Bluetooth | BCM intégré | Réception audio A2DP |

### Logiciels et services requis

- DietPi (Debian Trixie 64-bit)
- Shairport-Sync compilé avec support AirPlay 2 et NQPTP
- BlueALSA (stack Bluetooth A2DP pur ALSA)
- BlueZ (stack Bluetooth Linux)
- ALSA (Advanced Linux Sound Architecture)
- systemd (gestion des services)

---

## 3. Configuration réseau DietPi

### Objectif

Configurer deux interfaces WiFi : `wlan1` en client (accès Internet) et `wlan0` en point d'accès (hotspot). Cette configuration permet de servir de relais audio tout en accédant à Internet.

### 3.1 Configuration de wlan1 — Client WiFi (Internet)

Créer le fichier de configuration wpa_supplicant :

```bash
sudo nano /etc/wpa_supplicant/wpa_supplicant-wlan1.conf
```

```ini
country=FR
ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
update_config=1

network={
  ssid="NomDuReseau"
  psk="MotDePasse"
}
```

Créer la configuration d'interface réseau :

```bash
sudo nano /etc/network/interfaces.d/wlan1
```

```ini
auto wlan1
iface wlan1 inet dhcp
  wpa-conf /etc/wpa_supplicant/wpa_supplicant-wlan1.conf
  post-up ip route add default via 192.168.10.1
```

Activer le service :

```bash
sudo systemctl enable wpa_supplicant@wlan1
sudo systemctl start wpa_supplicant@wlan1
```

### 3.2 Configuration de wlan0 — Point d'accès (Hotspot)

Créer la configuration d'interface :

```bash
sudo nano /etc/network/interfaces.d/wlan0
```

```ini
auto wlan0
iface wlan0 inet static
  address 192.168.50.1
  netmask 255.255.255.0
```

> **Important** : Désactiver `wlan0` dans le fichier `/etc/network/interfaces` principal pour éviter les doubles IP. Commenter toutes les lignes liées à `wlan0`.

---

## 4. Installation du DAC Innomaker PCM5122

### 4.1 Installation physique

Insérer le HAT Innomaker sur les 40 broches GPIO du Raspberry Pi Zero 2W. La LED rouge du DAC s'allumera une fois que l'alimentation est appliquée.

### 4.2 Activation de l'overlay dans config.txt

```bash
sudo nano /boot/firmware/config.txt
```

Ajouter à la fin du fichier :

```ini
dtoverlay=allo-boss-dac-pcm512x-audio
```

Vérifier que cette ligne est commentée :

```ini
# dtparam=audio=on
```

### 4.3 Redémarrer et vérifier la détection

```bash
sudo reboot
```

Après reboot, vérifier :

```bash
aplay -l
```

Le DAC doit apparaître comme `BossDAC` ou `allo-boss`.

```bash
cat /proc/asound/cards
```

### 4.4 Configuration audio dans DietPi

```bash
sudo dietpi-config
```

Naviguer : **Audio Options → Sélectionner BossDAC → Sauvegarder**

### 4.5 Test audio

```bash
speaker-test -c 2 -t wav
```

Un son de test doit être audible sur les sorties RCA/jack du DAC.

---

## 5. Installation Shairport-Sync (AirPlay 2)

### 5.1 Installation des dépendances

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y build-essential git autoconf automake libtool \
  libpopt-dev libconfig-dev libasound2-dev avahi-daemon \
  libavahi-client-dev libssl-dev libsoxr-dev libplist-dev \
  libsodium-dev libavcodec-dev libavformat-dev uuid-dev xxd libgcrypt-dev
```

### 5.2 Installation de NQPTP (Network Time Protocol)

NQPTP est indispensable pour le support AirPlay 2 :

```bash
cd ~
git clone https://github.com/mikebrady/nqptp.git
cd nqptp
autoreconf -fi
./configure --with-systemd-startup
make -j$(nproc)
sudo make install
sudo systemctl enable nqptp && sudo systemctl start nqptp
```

### 5.3 Compilation de Shairport-Sync avec AirPlay 2

```bash
cd ~
git clone https://github.com/mikebrady/shairport-sync.git
cd shairport-sync
autoreconf -fi
./configure --sysconfdir=/etc --with-alsa --with-soxr \
  --with-avahi --with-ssl=openssl --with-systemd \
  --with-airplay-2 --with-nqptp
make -j$(nproc)
sudo make install
sudo systemctl enable shairport-sync && sudo systemctl start shairport-sync
```

### 5.4 Configuration de Shairport-Sync

```bash
sudo nano /etc/shairport-sync.conf
```

```ini
general = {
  name = "Pi Zero DAC";
  volume_range_db = 60;
};

alsa = {
  output_device = "hw:0";
  mixer_control_name = "Digital";
  mixer_device = "hw:0";
};
```

Redémarrer le service :

```bash
sudo systemctl restart shairport-sync
```

---

## 6. Configuration Bluetooth Audio (BlueALSA)

### 6.1 Installation des paquets BlueALSA

```bash
sudo apt update
sudo apt install -y bluez bluez-alsa-utils bluez-firmware \
  libasound2-plugin-bluez pi-bluetooth
```

### 6.2 Configuration du service BlueALSA

```bash
sudo systemctl edit bluealsa.service
```

```ini
[Service]
ExecStart=
ExecStart=/usr/bin/bluealsa -S   -p a2dp-sink   -p a2dp-source   --a2dp-volume
```

```bash
sudo systemctl daemon-reload
sudo systemctl restart bluealsa
```

### 6.3 Configuration de bluealsa-aplay

```bash
sudo nano /etc/systemd/system/bluealsa-aplay.service
```

```ini
[Unit]
Description=BlueALSA player service
After=bluealsa.service bluetooth.service
Requires=bluealsa.service

[Service]
Type=simple
ExecStartPre=/bin/sleep 2
ExecStart=/usr/bin/bluealsa-aplay -S --pcm=hw:0,0
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable bluealsa-aplay
sudo systemctl start bluealsa-aplay
```

### 6.4 Configuration Bluetooth et appairage

```bash
sudo nano /etc/bluetooth/main.conf
```

```ini
[General]
Name=PiZero-Audio
Discoverable=true
Pairable=true
AutoEnable=true

[Policy]
AutoEnable=true
ReconnectAttempts=7
```

Redémarrer et lancer l'appairage :

```bash
sudo systemctl restart bluetooth
bluetoothctl discoverable on
bluetoothctl pairable on
```

Pour appairer un appareil :

```bash
bluetoothctl
```

```
[bluetooth]# power on
[bluetooth]# agent on
[bluetooth]# pair XX:XX:XX:XX:XX:XX
[bluetooth]# trust XX:XX:XX:XX:XX:XX
[bluetooth]# quit
```

---

## 7. Optimisations WiFi (Power Save)

### Problème

Le power save WiFi peut causer des coupures de connexion lors de la diffusion audio en streaming. Pour une expérience audio fluide, il faut désactiver cette fonction de manière permanente.

### 7.1 Désactivation temporaire

```bash
sudo iw wlan0 set power_save off
```

### 7.2 Rendre le changement permanent avec un service systemd

```bash
sudo nano /etc/systemd/system/wifi-powersave-off.service
```

```ini
[Unit]
Description=Disable WiFi power saving
After=network.target

[Service]
Type=oneshot
ExecStart=/usr/sbin/iw wlan0 set power_save off
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable wifi-powersave-off.service
sudo systemctl start wifi-powersave-off.service
```

### 7.3 Vérification

```bash
sudo systemctl status wifi-powersave-off.service
iw wlan0 get power_save
```

Résultat attendu : `Power save: off`

---

## 8. Architecture finale du système

### Flux audio et services

| Source | Protocole | Service | Sortie DAC |
|--------|-----------|---------|------------|
| iPhone/iPad | AirPlay 2 (WiFi) | shairport-sync | hw:0,0 (BossDAC) |
| Android/Tablette | Bluetooth A2DP | bluealsa-aplay | hw:0,0 (BossDAC) |
| Autres sources | Local/SSH | ALSA direct | hw:0,0 (BossDAC) |

### Services systemd actifs

- `bluetooth.service` — Stack BlueZ
- `bluealsa.service` — Bridge Bluetooth → ALSA
- `bluealsa-aplay.service` — Lecture audio BT
- `shairport-sync.service` — Récepteur AirPlay 2
- `nqptp.service` — Synchronisation réseau (PTP)
- `wifi-powersave-off.service` — Optimisation WiFi
- `wpa_supplicant@wlan1.service` — Client WiFi

---

## 9. Dépannage et commandes utiles

### 9.1 Diagnostic rapide

| Commande | Utilité |
|----------|---------|
| `aplay -l` | Lister les cartes audio ALSA |
| `bluetoothctl devices` | Lister les appareils BT connus |
| `systemctl status <service>` | Vérifier l'état d'un service |
| `journalctl -u <service> -f` | Logs en temps réel d'un service |
| `speaker-test -D hw:0 -c 2 -t sine` | Test audio DAC |
| `alsamixer` | Réglage du volume (F6: sélectionner DAC) |
| `iw wlan0 get power_save` | Vérifier power save WiFi |

### 9.2 Problèmes courants et solutions

#### Pas de son

- Vérifier `aplay -l` et le bon `hw:X` dans les configs
- Vérifier le volume ALSA (`alsamixer`)
- Tester `speaker-test -D hw:0 -c 2 -t wav`

#### Craquements/Pops

- Utiliser une alimentation 5V 2.5A+ de qualité
- Désactiver le hotspot WiFi
- Ajouter un dissipateur thermique

#### AirPlay non visible

- Vérifier `systemctl status shairport-sync`
- Vérifier `systemctl status avahi-daemon`
- Vérifier que le Pi et l'appareil sont sur le même réseau

#### Bluetooth non détecté

- Vérifier `hciconfig -a`
- `systemctl status bluetooth`
- `systemctl restart bluetooth`

#### Coupures WiFi

- Vérifier `iw wlan0 get power_save` → doit être `off`
- Vérifier l'alimentation WiFi
- Essayer Ethernet USB-C

---

## 10. Annexes

### 10.1 Commandes de vérification globale

```bash
# Vérifier l'état de tous les services d'un coup
for s in bluetooth bluealsa bluealsa-aplay shairport-sync nqptp \
         wifi-powersave-off wpa_supplicant@wlan1; do
    echo -n "$s : "
    systemctl is-active $s
done

# Logs de tous les services en temps réel
journalctl -u bluetooth -u bluealsa -u shairport-sync -u nqptp -f

# Vérifier les interfaces réseau
ip addr show

# Vérifier la configuration réseau
cat /etc/network/interfaces.d/wlan0
cat /etc/network/interfaces.d/wlan1
```

### 10.2 Broches GPIO utilisées par le DAC

| PIN GPIO | Symbole | Usage DAC |
|----------|---------|-----------|
| 2, 4 | +5V | Alimentation DAC |
| 3 | SDA1 | I2C Data (DAC + EEPROM) |
| 5 | SCL1 | I2C Clock |
| 12 | GPIO_18 | IIS BCLK |
| 35 | GPIO_19 | IIS LRCLK |
| 40 | GPIO_21 | IIS DOUT |
| 31 | GPIO_6 | Mute control |
| 6, 9, 14... | GND | Masse système |

### 10.3 Ressources et références

- Innomaker DAC — support@inno-maker.com | www.inno-maker.com/wiki
- Shairport-Sync — github.com/mikebrady/shairport-sync
- BlueALSA — github.com/Arkq/bluez-alsa
- DietPi — dietpi.com
- Raspberry Pi — raspberrypi.org

---

*Guide de configuration complet ZeroMobileDAC — Version 1.0 — Juillet 2026*
