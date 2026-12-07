# ZeroMobileDAC

## Guide de Configuration Complet

**Raspberry Pi Zero 2W • DietPi • DAC Innomaker PCM5122**

**Audio Haute Fidélité avec AirPlay 2 • Bluetooth • WiFi**

Version 1.3 — Novembre 2026

> Inventaire des services actualisé à partir du relevé en lecture seule du 16 novembre 2026.
>
> Configuration **vérifiée sur le matériel réel** : Raspberry Pi Zero 2W Rev 1.0, Debian 13 (Trixie) aarch64, kernel 6.18.50+rpt, DAC PCM512x (Innomaker HiFi DAC / BossDAC, overlay `allo-boss-dac-pcm512x-audio`).

---

## Table des matières

- [1. Introduction générale](#1-introduction-générale)
- [2. Prérequis matériels et logiciels](#2-prérequis-matériels-et-logiciels)
- [3. Configuration réseau DietPi](#3-configuration-réseau-dietpi)
- [4. Installation du DAC Innomaker PCM5122](#4-installation-du-dac-innomaker-pcm5122)
- [5. Installation Shairport-Sync (AirPlay 2)](#5-installation-shairport-sync-airplay-2)
- [6. Configuration Bluetooth Audio (BlueALSA)](#6-configuration-bluetooth-audio-bluealsa)
- [7. UPS HAT & surveillance batterie (INA219)](#7-ups-hat--surveillance-batterie-ina219)
- [8. Optimisations WiFi (Power Save)](#8-optimisations-wifi-power-save)
- [9. Architecture finale du système](#9-architecture-finale-du-système)
- [10. Dépannage et commandes utiles](#10-dépannage-et-commandes-utiles)
- [11. Annexes](#11-annexes)
- [12. Documentation du dépôt](#12-documentation-du-dépôt)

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

**Autres composants observés sur la machine** (leur présence ne signifie pas qu'ils sont tous requis pour une nouvelle installation) :

- `hostapd` (`2:2.10-24+rpt3`) et `dnsmasq` (`2.91-1+deb13u2`) — point d'accès Wi-Fi et DHCP/DNS ;
- `avahi-daemon` — découverte mDNS/Bonjour ;
- `dropbear` (`2025.89-1~deb13u1`) — accès SSH ;
- MPD (`0.24.4-1`) — service de lecture musicale, usage à préciser (voir §9) ;
- `i2c-tools` (`4.4-2`) et `python3-smbus` (`4.4-2`) — diagnostic et accès I²C pour l'INA219.

Les versions et limites de cet instantané sont détaillées dans l'[inventaire des logiciels et services](../software/zeromobiledac/logiciels-et-services.md).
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
#  wpa-conf /etc/wpa_supplicant/wpa_supplicant-wlan1.conf
#  post-up ip route add default via 192.168.10.1
```

> **Note (config réelle)** : sur le Pi, ces deux lignes sont **commentées**. L'association WiFi est portée par le service `wpa_supplicant@wlan1` qui lit `/etc/wpa_supplicant/wpa_supplicant-wlan1.conf` (`country=FR`, `key_mgmt=WPA-PSK`, `psk` renseigné).

Activer le service :

```bash
sudo systemctl enable wpa_supplicant@wlan1
sudo systemctl start wpa_supplicant@wlan1
```

### 3.2 Configuration de wlan0 — Point d'accès (Hotspot)

Le point d'accès est assuré par **hostapd** (radio) + **dnsmasq** (DHCP/DNS), avec une IP statique sur `wlan0`.

**Configuration de l'interface** :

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

**Configuration hostapd** :

```bash
sudo nano /etc/hostapd/hostapd.conf
```

```ini
interface=wlan0
driver=nl80211
ssid=DietPi_MobDAC_Host
hw_mode=g
channel=6
wmm_enabled=0
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
wpa=2
wpa_passphrase=<MOT_DE_PASSE_HOTSPOT>
wpa_key_mgmt=WPA-PSK
wpa_pairwise=TKIP
rsn_pairwise=CCMP
```

**Configuration dnsmasq** — deux fichiers coexistent sur le Pi :

```bash
sudo nano /etc/dnsmasq.conf
```

```ini
interface=wlan0
dhcp-range=192.168.50.10,192.168.50.50,255.255.255.0,24h
domain=local
address=/gw.local/192.168.50.1
```

```bash
sudo nano /etc/dnsmasq.d/wlan0.conf
```

```ini
interface=wlan0
dhcp-range=192.168.50.10,192.168.50.100,255.255.255.0,24h
dhcp-option=3,192.168.50.1
dhcp-option=6,8.8.8.8,8.8.4.4
```

> ⚠️ **Anomalie** : `/etc/dnsmasq.conf` et `/etc/dnsmasq.d/wlan0.conf` déclarent chacun une plage DHCP sur `wlan0` (deux plages qui se chevauchent). À terme, ne conserver qu'une seule définition pour éviter tout comportement ambigu.

**Activer les services** :

```bash
sudo systemctl enable --now hostapd
sudo systemctl enable --now dnsmasq
```

### 3.3 Utilisateur dédié `dacadmin` et accès SSH

Par défaut, DietPi s'administre en `root@dietpi`. Pour un accès SSH plus sûr et
traçable, on crée un **utilisateur administrateur dédié** `dacadmin` et on
renomme l'hôte en **`zeromobiledac`** (minuscules, pour rester cohérent avec le
DNS et mDNS).

> Un script idempotent regroupant les étapes de création et de renommage est
> fourni : [`Scripts/setup-dacadmin.sh`](../Scripts/setup-dacadmin.sh).

> ⚠️ **Serveur SSH = `dropbear`** sur ce DietPi (OpenSSH n'est **pas** installé).
> La configuration ne se fait donc **pas** dans `/etc/ssh/sshd_config` mais dans
> `/etc/default/dropbear` (voir étape 5).

**1. Créer l'utilisateur** — authentification **par clé uniquement**, donc
**sans mot de passe** (`--disabled-password`) :

```bash
sudo adduser --gecos "" --disabled-password dacadmin
sudo usermod -aG sudo,audio,gpio,i2c,spi,netdev dacadmin
id dacadmin
```

Groupes attribués : `sudo` (administration), `audio` (ALSA / DAC PCM5122),
`gpio` / `i2c` / `spi` (UPS HAT — capteur INA219), `netdev` (WiFi).

**2. Déployer la clé SSH** — le plus simple est de **reprendre les clés déjà
autorisées de `root`** :

```bash
sudo install -d -m 700 -o dacadmin -g dacadmin /home/dacadmin/.ssh
sudo cp /root/.ssh/authorized_keys /home/dacadmin/.ssh/authorized_keys
sudo chown dacadmin:dacadmin /home/dacadmin/.ssh/authorized_keys
sudo chmod 600 /home/dacadmin/.ssh/authorized_keys
```

> Alternative depuis le poste client (si `dacadmin` possède un mot de passe) :
> `ssh-copy-id dacadmin@dietpi`.

**3. Sudo sans mot de passe** — le compte n'ayant pas de mot de passe, `sudo`
échouerait sinon (`sudo: a password is required`). On autorise donc explicitement
`dacadmin` :

```bash
echo "dacadmin ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/dacadmin
sudo chmod 440 /etc/sudoers.d/dacadmin
sudo visudo -cf /etc/sudoers.d/dacadmin
```

> ⚠️ Combinaison **clé SSH + `sudo` sans mot de passe** = accès `root` complet
> pour quiconque détient la clé. À réserver à un Pi isolé sur un réseau de
> confiance.

**4. Tester la connexion** dans un **second terminal** (avant tout durcissement) :

```bash
ssh dacadmin@<ip-du-pi>             # ou dacadmin@zeromobiledac / .local
ssh dacadmin@<ip-du-pi> 'sudo id'   # doit afficher uid=0(root) sans mot de passe
```

**5. Durcir `dropbear`** — `/etc/default/dropbear` :

```ini
DROPBEAR_EXTRA_ARGS="-w -s"
```

- `-w` : interdit la connexion de `root` par SSH ;
- `-s` : désactive l'authentification par mot de passe (clé uniquement).

```bash
sudo systemctl restart dropbear
```

> ⚠️ **Ne faire cette étape qu'après** avoir validé `dacadmin` (étape 4), sous
> peine de perdre l'accès au Pi.

**6. Renommer l'hôte en `zeromobiledac`** :

```bash
sudo hostnamectl set-hostname zeromobiledac
sudo sed -i 's/^127\.0\.1\.1.*/127.0.1.1\tzeromobiledac/' /etc/hosts
sudo systemctl restart avahi-daemon
```

> Sur ce DietPi, le hostname est persisté dans `/etc/hostname` (par
> `hostnamectl`) ; `/boot/dietpi.txt` ne contient **pas** de ligne
> `CONFIG_HOSTNAME`.

**7. Vérification** :

```bash
hostnamectl
id dacadmin
systemctl is-active dropbear avahi-daemon
```

Côté client, oublier l'ancienne empreinte (ancien et nouveau noms) :

```bash
ssh-keygen -R dietpi
ssh-keygen -R zeromobiledac.local
```

> **Note** : le renommage de l'hôte et la création de `dacadmin` **n'affectent
> pas** les services existants. Le service UPS HAT s'installe désormais aux
> emplacements standard via `install.sh` et s'exécute sous l'utilisateur
> `dacadmin` (voir §7.2) — plus aucun chemin `/home/...` codé en dur.

#### 3.3.1 Accès par nom (DNS routeur ou mDNS)

Le suffixe `.local` **ne fonctionne que si le client dispose d'un résolveur
mDNS** (Avahi + nss-mdns, ou `systemd-resolved` avec `MulticastDNS=yes`). À
défaut, `ssh dacadmin@zeromobiledac.local` renvoie
`Could not resolve hostname`. Deux voies d'accès par nom sont possibles.

**Voie A — DNS du routeur (domaine local, ex. `.home`)** — *recommandée si le Pi
obtient une adresse DHCP sur le réseau du routeur*

Le routeur enregistre le nom d'hôte du Pi et le résout pour les clients du
réseau. Après le renommage, **renouveler le bail DHCP** pour propager le nouveau
nom :

```bash
# Sur le Pi
sudo systemctl restart ifup@wlan1     # ou : sudo reboot
```

Puis, depuis le client :

```bash
ssh dacadmin@zeromobiledac            # nom court
ssh dacadmin@zeromobiledac.home       # nom qualifié (domaine du routeur)
```

> Les routeurs forcent souvent les noms en **minuscules** — d'où le choix d'un
> hostname en minuscules.

> ⚠️ **Freebox (domaine `.home`)** : la Freebox **fige le nom** d'un appareil à
> son premier enregistrement ; un simple renouvellement de bail ne suffit pas
> toujours. Vérifié sur ce projet : après renommage, `dietpi.home` continuait de
> répondre. Pour forcer la mise à jour : **renommer ou supprimer l'appareil** dans
> `mafreebox.freebox.fr` (→ Périphériques), ou **redémarrer la Freebox**. En
> attendant, utiliser l'**IP** ou le **mDNS** (Voie B).

**Voie B — mDNS (`.local`)** — *fonctionne sans routeur, sur le réseau local*

1. Vérifier que l'`avahi-daemon` tourne **sur le Pi** :
   ```bash
   systemctl is-active avahi-daemon
   ```
2. Activer un résolveur mDNS **sur le client**. Exemple NixOS :
   ```nix
   services.avahi = {
     enable  = true;
     nssmdns = true;   # ajoute 'mdns' à /etc/nsswitch.conf
   };
   ```
   ```bash
   sudo nixos-rebuild switch
   ```
3. Se connecter :
   ```bash
   ssh dacadmin@zeromobiledac.local
   ```

**Dépannage — `Could not resolve hostname`**

| Symptôme | Cause probable | Piste |
|----------|----------------|-------|
| `*.local` non résolu | Client sans mDNS : `nsswitch.conf` sans `mdns`/`resolve`, Avahi absent, `systemd-resolved` inactif | Activer Avahi/nss-mdns (Voie B) |
| Nom court non résolu | Bail DHCP non renouvelé / routeur n'a pas propagé le nouveau nom | Renouveler le bail (Voie A) |
| Ancien nom toujours résolu | Routeur qui fige le nom (ex. **Freebox**) | Renommer/supprimer l'appareil côté routeur, ou rebooter le routeur |

Dans les deux cas, l'adresse IP reste utilisable : `ssh dacadmin@<ip>`.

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

> **Note (nommage)** : le DAC **Innomaker HiFi DAC** utilise la puce **PCM5122** (famille PCM512x). Il est **compatible** avec l'overlay `allo-boss-dac-pcm512x-audio` (BossDAC), qui est celui réellement utilisé sur ce montage. La carte apparaît donc comme `BossDAC` / `allo-boss` dans ALSA.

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
./configure --sysconfdir=/usr/local/etc --with-alsa --with-soxr \
  --with-avahi --with-ssl=openssl --with-systemd \
  --with-airplay-2 --with-nqptp
make -j$(nproc)
sudo make install
sudo systemctl enable shairport-sync && sudo systemctl start shairport-sync
```

### 5.4 Configuration de Shairport-Sync

> **Note (config réelle)** : le binaire est compilé avec `--sysconfdir=/usr/local/etc`. Le fichier de configuration se trouve donc dans **`/usr/local/etc/shairport-sync.conf`** (et non `/etc`). Version détectée : `5.6-AirPlay2-smi11-OpenSSL-Avahi-ALSA-stdout-pipe-soxr-metadata-mqtt-dbus-mpris-sysconfdir:/usr/local/etc`.

```bash
sudo nano /usr/local/etc/shairport-sync.conf
```

```ini
general = {
  name = "DietPi_MobDAC";
  volume_range_db = 50;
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
Name=DietPi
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

## 7. UPS HAT & surveillance batterie (INA219)

### Objectif

ZeroMobileDAC est destiné à un usage **mobile sur batterie**. Le **Pi Zero UPS HAT (A)** fournit une alimentation de secours (batterie Li-ion) et embarque un capteur de tension/courant **INA219** (I2C) permettant de surveiller l'état de la batterie.

Le script [`Ups_Hat/ina219-monitor.py`](../Ups_Hat/ina219-monitor.py) lit en continu l'INA219 et déclenche un **arrêt automatique** lorsque la batterie devient critique. Il est déployé par l'installeur [`install.sh`](../install.sh) vers les emplacements standard (FHS).

> Manuel de référence : `Hardware manuels/Pi Zero UPS HAT (A).pdf`.

### 7.1 Prérequis

- **I2C activé** : `dtparam=i2c_arm=on` dans `/boot/firmware/config.txt` (voir §11.3).
- **Bibliothèque Python `smbus`** :

```bash
sudo apt update
sudo apt install -y python3-smbus i2c-tools
```

- **Vérifier la présence de l'INA219** sur le bus I2C :

```bash
i2cdetect -y 1
```

Le capteur doit apparaître à l'adresse **`0x43`**.

### 7.2 Installation standard des scripts

Les scripts du projet s'installent avec l'installeur [`install.sh`](../install.sh), qui respecte les conventions **FHS** (Filesystem Hierarchy Standard) :

```bash
git clone <url-du-depot> /opt/zeromobiledac
sudo /opt/zeromobiledac/install.sh
```

| Élément | Emplacement installé |
|---------|----------------------|
| Script de surveillance | `/usr/local/bin/zeromobiledac/ina219-monitor` |
| Affichage d'état indépendant | `/usr/local/bin/zeromobiledac/ina219-status` |
| Module INA219 partagé | `/usr/local/bin/zeromobiledac/ina219_common.py` |
| Configuration | `/etc/zeromobiledac/ina219.conf` |
| Journal applicatif | `/var/log/zeromobiledac/ina219.log` |
| Historique CSV | `/var/lib/zeromobiledac/battery_log.csv` |
| Service systemd | `/etc/systemd/system/ina219-monitor.service` |
| Droits `shutdown` | `/etc/sudoers.d/zeromobiledac` |

L'installeur est **idempotent** (relançable sans effet de bord) et fournit un mode `--uninstall` :

```bash
sudo /opt/zeromobiledac/install.sh --uninstall
```

> Prérequis : l'utilisateur `dacadmin` doit exister (voir §3.3 et [`Scripts/setup-dacadmin.sh`](../Scripts/setup-dacadmin.sh)).

### 7.3 Paramètres du script

Les paramètres se trouvent dans **`/etc/zeromobiledac/ina219.conf`** (déployé depuis `Ups_Hat/ina219.conf`) — **aucune modification du code n'est nécessaire** :

| Paramètre | Valeur par défaut | Rôle |
|-----------|-------------------|------|
| `i2c_bus` | `1` | Bus I2C utilisé |
| `i2c_addr` | `0x43` | Adresse I2C de l'INA219 |
| `refresh_sec` | `2` | Période de rafraîchissement (s) |
| `vmin` | `3.0` | Tension batterie vide (V) |
| `vmax` | `4.152` | Tension batterie pleine (V) |
| `alert_low` | `15` | Seuil d'alerte « batterie faible » (%) |
| `alert_critical` | `5` | Seuil critique → arrêt automatique (%) |
| `shutdown_delay` | `60` | Délai avant arrêt (s) |

Après modification, redémarrer le service :

```bash
sudo systemctl restart ina219-monitor
```

### 7.4 Exécution et service systemd

Le service est activé automatiquement par `install.sh`. Le script peut aussi être lancé manuellement (dépannage) :

```bash
sudo /usr/local/bin/zeromobiledac/ina219-monitor
```

Gestion du service :

```bash
sudo systemctl status ina219-monitor
journalctl -u ina219-monitor -f
```

Pour afficher l'état actuel sans lancer la surveillance, écrire de mesures ou
activer l'arrêt automatique :

```bash
/usr/local/bin/zeromobiledac/ina219-status          # actualisation en direct
/usr/local/bin/zeromobiledac/ina219-status --once   # une seule lecture
```

Le moniteur affiche en console (actualisation en place) la tension, le courant, la puissance, le pourcentage de batterie et l'état (charge / batterie / veille). Il écrit également :

- `/var/lib/zeromobiledac/battery_log.csv` — historique (une ligne toutes les 5 mesures) ;
- `/var/log/zeromobiledac/ina219.log` — journal applicatif.

### 7.5 Arrêt automatique

Quand le pourcentage de batterie passe sous `ALERT_CRITICAL` (5 %), le script programme un arrêt système :

```bash
sudo shutdown -h +1 'Batterie critique !'
```

> Les droits `sudo shutdown` sont fournis par la règle `sudoers` installée par `install.sh` (`/etc/sudoers.d/zeromobiledac`, utilisateur `dacadmin`). Voir §7.2.

---

## 8. Optimisations WiFi (Power Save)

### Problème

Le power save WiFi peut causer des coupures de connexion lors de la diffusion audio en streaming. Pour une expérience audio fluide, il faut désactiver cette fonction de manière permanente.

### 8.1 Désactivation temporaire

```bash
sudo iw wlan0 set power_save off
```

### 8.2 Rendre le changement permanent avec un service systemd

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

### 8.3 Vérification

```bash
sudo systemctl status wifi-powersave-off.service
iw wlan0 get power_save
```

Résultat attendu : `Power save: off`

> ⚠️ **État réel constaté sur le Pi (Novembre 2026)** : le service `wifi-powersave-off` est **inactive/disabled**, et l'état du power save est **`wlan0` = on**, **`wlan1` = off**. Autrement dit, la désactivation permanente décrite ici n'est **pas active** sur `wlan0`. À trancher : soit réactiver ce service (en le ciblant sur `wlan1`, l'interface client réellement utilisée pour le streaming), soit le supprimer si le power save ne pose pas de problème.

---

## 9. Architecture finale du système

### Flux audio et services

| Source | Protocole | Service | Sortie DAC |
|--------|-----------|---------|------------|
| iPhone/iPad | AirPlay 2 (WiFi) | shairport-sync | hw:0,0 (BossDAC) |
| Android/Tablette | Bluetooth A2DP | bluealsa-aplay | hw:0,0 (BossDAC) |
| Autres sources | Local/SSH | ALSA direct | hw:0,0 (BossDAC) |

### Services systemd observés

Relevé ponctuel du **16 novembre 2026** : 11 services du projet étaient `active (running)` ; l’unité `wifi-powersave-off.service`, également indiquée ci-dessous, était inactive et désactivée. La machine comptait 17 services système actifs tous rôles confondus. Voir l'[inventaire logiciel et services](../software/zeromobiledac/logiciels-et-services.md) pour le contexte et les versions relevées.

| Unité systemd | État relevé | Rôle | Renvoi |
|---|---|---|---|
| `bluetooth.service` | `active (running)` | Pile Bluetooth BlueZ | §6 |
| `bluealsa.service` | `active (running)` | Pont Bluetooth vers ALSA | §6 |
| `bluealsa-aplay.service` | `active (running)` | Lecture Bluetooth vers ALSA | §6 |
| `shairport-sync.service` | `active (running)` | Récepteur AirPlay 2 | §5 |
| `nqptp.service` | `active (running)` | Synchronisation PTP pour AirPlay 2 | §5 |
| `mpd.service` | `active (running)`, activé | Serveur de lecture musicale MPD | Note ci-dessous |
| `hostapd.service` | `active (running)` | Point d'accès Wi-Fi sur `wlan0` | §3.2 |
| `dnsmasq.service` | `active (running)` | DHCP/DNS du point d'accès | §3.2 |
| `avahi-daemon.service` | `active (running)` | Découverte mDNS/Bonjour | §3.3.1 |
| `wpa_supplicant@wlan1.service` | `active (running)` | Association du client Wi-Fi | §3.1 |
| `ina219-monitor.service` | `active (running)` | Surveillance de la batterie UPS HAT | §7 |
| `wifi-powersave-off.service` | `inactive (dead)`, désactivé | Désactivation du power save Wi-Fi ; non actif sur `wlan0` | §8 |

> **MPD — point à arbitrer :** le paquet `mpd` (`0.24.4-1`) et son service actif/activé ont été constatés, mais l'usage de MPD n'est pas défini dans le projet. Au relevé, il écoutait sur `0.0.0.0:6600` ; vérifier l'exposition réseau et décider si ce service doit être conservé. Voir [`ecarts-guide-machine.md`](../hardware/zeromobiledac/ecarts-guide-machine.md).

---

## 10. Dépannage et commandes utiles

### 10.1 Diagnostic rapide

| Commande | Utilité |
|----------|---------|
| `aplay -l` | Lister les cartes audio ALSA |
| `bluetoothctl devices` | Lister les appareils BT connus |
| `systemctl status <service>` | Vérifier l'état d'un service |
| `journalctl -u <service> -f` | Logs en temps réel d'un service |
| `speaker-test -D hw:0 -c 2 -t sine` | Test audio DAC |
| `alsamixer` | Réglage du volume (F6: sélectionner DAC) |
| `iw wlan0 get power_save` | Vérifier power save WiFi |

### 10.2 Problèmes courants et solutions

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

## 11. Annexes

### 11.1 Commandes de vérification globale

```bash
# Services actifs au relevé (16 novembre 2026)
for s in bluetooth bluealsa bluealsa-aplay shairport-sync nqptp mpd \
         avahi-daemon hostapd dnsmasq wpa_supplicant@wlan1 ina219-monitor; do
    echo -n "$s : "
    systemctl is-active $s
done

# Service non actif au relevé ; résultat attendu : inactive
systemctl is-active wifi-powersave-off

# Logs de tous les services en temps réel
journalctl -u bluetooth -u bluealsa -u shairport-sync -u nqptp -f

# Vérifier les interfaces réseau
ip addr show

# Vérifier la configuration réseau
cat /etc/network/interfaces.d/wlan0
cat /etc/network/interfaces.d/wlan1
```

### 11.2 Broches GPIO utilisées par le DAC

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

### 11.3 Configuration réelle de `config.txt`

Fichier : `/boot/firmware/config.txt`. Réglages notables (mode headless, économie d'énergie) :

```ini
#-------Display---------
max_framebuffers=0
hdmi_ignore_hotplug=1
hdmi_blanking=1
disable_overscan=1

#-------GPU memory splits-------
gpu_mem_256=16
gpu_mem_512=16
gpu_mem_1024=16
gpu_mem=16
disable_splash=1

#-------Onboard sound-----------
dtparam=audio=off

#-------I2C-------------
dtparam=i2c_arm=on

#-------Serial/UART-----
enable_uart=0

#-------SD card HPD-----
dtparam=sd_poll_once

#-------Overclock / énergie-------
temp_limit=65
initial_turbo=20
arm_freq=600
arm_freq_min=300
gpu_freq=100
gpu_freq_min=50
over_voltage=-2
force_turbo=0

arm_64bit=1

#Activation du DAC HIFI
dtoverlay=allo-boss-dac-pcm512x-audio
```

> Ligne de commande noyau : `/boot/firmware/cmdline.txt` → `root=PARTUUID=b3155547-02 rootfstype=ext4 rootwait fsck.repair=yes net.ifnames=0 logo.nologo console=tty1`.

### 11.4 Underclock / gestion d'énergie

Le Pi est volontairement **sous-cadencé** pour limiter la consommation (mode mobile sur batterie) :

| Paramètre | Valeur | Fichier |
|-----------|--------|---------|
| `arm_freq` | 600 MHz | `config.txt` |
| `arm_freq_min` | 300 MHz | `config.txt` |
| `over_voltage` | -2 (légère sous-tension) | `config.txt` |
| `temp_limit` | 65 °C | `config.txt` |
| `initial_turbo` | 20 | `config.txt` |
| Governor CPU | `schedutil` | `dietpi.txt` |
| `CONFIG_CPU_MAX_FREQ` | 800 | `dietpi.txt` |
| `CONFIG_CPU_MIN_FREQ` | 600 | `dietpi.txt` |

### 11.5 Carte son par défaut et sélection DietPi

Carte son par défaut ALSA — `/etc/asound.conf` :

```ini
pcm.!default {
    type hw
    card 0
    device 0
}

ctl.!default {
    type hw
    card 0
}
```

Sélection de la carte son dans DietPi (`/boot/dietpi.txt`) :

```ini
CONFIG_SOUNDCARD=allo-boss-dac-pcm512x-audio
```

### 11.6 Points à vérifier (écarts constatés)

- **Client WiFi `wlan1` sans IPv4** : aucune adresse IPv4 DHCP n'était attribuée au relevé ; l'interface possédait une adresse IPv6 globale et une adresse lien-local. L'absence d'IPv4 ne suffit pas à conclure à une absence de connectivité réseau.
- **Doublon dnsmasq** : deux plages DHCP `wlan0` déclarées (voir §3.2).
- **Power save** : `wlan0` en `power_save on` et service `wifi-powersave-off` désactivé (voir §8).
- **MPD** : `mpd.service` était actif/activé et écoutait sur `0.0.0.0:6600` ; usage et exposition réseau à arbitrer (voir §9 et [`ecarts-guide-machine.md`](../hardware/zeromobiledac/ecarts-guide-machine.md)).

### 11.7 Ressources et références

**Documentation du projet**

- Guide complet (source Markdown) — `Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`
- Guide complet (export PDF v1.0 obsolète ; le Markdown v1.3 est à jour) — `Guides/COMPLETE_GUIDE_ZeroMobileDAC.pdf`
- Inventaire logiciel et services relevé le 16 novembre 2026 — `software/zeromobiledac/logiciels-et-services.md`
- Relevé matériel et firmware — `hardware/zeromobiledac/README.md` et `hardware/zeromobiledac/firmware-settings.md`
- Écarts entre le guide et la machine — `hardware/zeromobiledac/ecarts-guide-machine.md`
- Guides historiques — `Guides/Archives/` (voir `Guides/Archives/README.md`)
- Surveillance batterie — `Ups_Hat/README.md`

**Manuels matériels**

- Innomaker HiFi DAC — `Hardware manuels/HIFI DAC User ManualV1.7.pdf`
- Pi Zero UPS HAT (A) — `Hardware manuels/Pi Zero UPS HAT (A).pdf`

**Ressources externes**

- Innomaker DAC — support@inno-maker.com | www.inno-maker.com/wiki
- Shairport-Sync — github.com/mikebrady/shairport-sync
- BlueALSA — github.com/Arkq/bluez-alsa
- DietPi — dietpi.com
- Raspberry Pi — raspberrypi.org

---

## 12. Documentation du dépôt

Ce guide s'inscrit dans une arborescence de documentation plus large :

| Chemin | Rôle |
|--------|------|
| `README.md` | Point d'entrée du dépôt : présentation et navigation |
| `Guides/COMPLETE_GUIDE_ZeroMobileDAC.md` | **Guide complet** (ce document, source de vérité) |
| `Guides/COMPLETE_GUIDE_ZeroMobileDAC.pdf` | Export PDF v1.0 obsolète ; le Markdown v1.3 est la source à jour |
| `Guides/Archives/` | Guides historiques (PDF) remplacés par ce guide — voir `Guides/Archives/README.md` |
| `Hardware manuels/` | Manuels constructeurs (DAC Innomaker, UPS HAT) |
| `install.sh` | Installeur standard (FHS) : scripts, config, service systemd, sudoers |
| `Ups_Hat/ina219-monitor.py` | Script de surveillance batterie INA219 |
| `Ups_Hat/ina219.conf` | Configuration par défaut du script INA219 |
| `Ups_Hat/ina219-monitor.service` | Unité systemd du script INA219 |
| `Ups_Hat/README.md` | Documentation du script INA219 |
| `hardware/zeromobiledac/README.md` | Inventaire du matériel constaté sur la machine |
| `hardware/zeromobiledac/firmware-settings.md` | Relevé firmware et paramètres de démarrage |
| `hardware/zeromobiledac/ecarts-guide-machine.md` | Écarts relevés entre le guide et la machine |
| `software/zeromobiledac/logiciels-et-services.md` | Inventaire des logiciels, versions et services observés |

> Le **Markdown est la source de vérité** : en cas d'écart, se référer au `.md` et régénérer le PDF.

---

*Guide de configuration complet ZeroMobileDAC — Version 1.3 — Novembre 2026*
