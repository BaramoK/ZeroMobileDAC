# Logiciels et services de ZeroMobileDAC

Inventaire relevé en lecture seule le **16 novembre 2026** sur l’hôte `zeromobiledac` : Raspberry Pi Zero 2 W, Debian GNU/Linux 13 « trixie » (DietPi), noyau `6.18.50+rpt-rpi-v8`, architecture `aarch64`. Ce document est informatif, pas un installateur. Il décrit une sélection des composants utiles au projet, pas la liste exhaustive des paquets et dépendances.

## Synthèse

| Mesure | Valeur relevée |
| --- | ---: |
| Paquets APT installés | 512 |
| Paquets marqués manuellement (`apt-mark showmanual`) | 74 |
| Services système en état `active (running)` | 17, tous rôles confondus |
| Services audio, réseau et batterie du projet listés ci-dessous | 11 actifs |
| Applications hors dépôt APT recensées | Aucun inventaire exhaustif effectué |

## Composants pertinents

Versions APT observées lors du relevé ; les unités systemd et scripts du projet ne sont pas nécessairement des paquets APT.

| Composant | Version / état | Rôle |
| --- | --- | --- |
| DietPi | Métadonnées `/boot/dietpi/.version` : CORE 10, SUB 8, RC 2 | Distribution et configuration système |
| Debian | 13 « trixie » | Système d’exploitation |
| Noyau Linux | `6.18.50+rpt-rpi-v8` | Noyau Raspberry Pi 64 bits |
| `systemd` | `257.13-1~deb13u1` | Gestion des services |
| `alsa-utils` | `1.2.14-1+rpt1` | Outils ALSA ; sortie relevée `BossDAC`, `hw:0,0` |
| `bluez` | `5.82-1.1+rpt2` | Pile Bluetooth |
| `bluez-alsa-utils` | `4.3.1-3` | Audio Bluetooth vers ALSA (BlueALSA) |
| `shairport-sync-airplay2` | `5.6.2-dietpi1` | Récepteur AirPlay 2 |
| NQPTP | Service actif ; version de paquet non relevée | Synchronisation PTP utilisée par AirPlay 2 |
| `hostapd` | `2:2.10-24+rpt3` | Point d’accès Wi-Fi |
| `dnsmasq` | `2.91-1+deb13u2` | DHCP/DNS du point d’accès |
| `wpasupplicant` | `2:2.10-24+rpt3` | Association Wi-Fi client (`wlan1`) |
| `mpd` | `0.24.4-1` | Serveur de lecture musicale |
| `dropbear` | `2025.89-1~deb13u1` | Serveur SSH |
| `i2c-tools` | `4.4-2` | Diagnostic du bus I²C |
| `python3-smbus` | `4.4-2` | Accès I²C du moniteur INA219 |
| `raspi-firmware` | `1:1.20260915-1` | Firmware Raspberry Pi |

## Services du projet actifs au relevé

Tous les services suivants répondaient `active` à `systemctl is-active` le 16 novembre 2026.

| Unité systemd | Fonction |
| --- | --- |
| `bluetooth.service` | Pile Bluetooth |
| `bluealsa.service` | Pont Bluetooth vers ALSA |
| `bluealsa-aplay.service` | Lecture Bluetooth vers la sortie audio |
| `shairport-sync.service` | Récepteur AirPlay 2 |
| `nqptp.service` | Synchronisation PTP pour AirPlay 2 |
| `mpd.service` | Serveur de musique MPD |
| `hostapd.service` | Point d’accès Wi-Fi sur `wlan0` |
| `dnsmasq.service` | DHCP/DNS du point d’accès |
| `avahi-daemon.service` | Découverte mDNS/Bonjour |
| `wpa_supplicant@wlan1.service` | Association du client Wi-Fi |
| `ina219-monitor.service` | Surveillance de la batterie UPS HAT |

## Scripts et logiciels du dépôt

- `Ups_Hat/ina219-monitor.py` — lecture et journalisation des mesures INA219 ; service actif lors du relevé.
- `Ups_Hat/ina219.conf` — configuration par défaut (bus I²C 1, adresse `0x43`, seuil critique 5 %, délai d’arrêt 60 s).
- `install.sh` — installeur du moniteur INA219 ; ce n’est pas un installateur complet de l’image système.
- [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`](../../Guides/COMPLETE_GUIDE_ZeroMobileDAC.md) — instructions de configuration des services et composants audio/réseau.

## Portée et précautions

Le total des paquets comprend les dépendances système : il ne représente pas le nombre d’applications utilisateur. Les paquets manuellement marqués ne correspondent pas nécessairement chacun à une application installée explicitement par l’utilisateur. Aucun export exhaustif de `dpkg`, inventaire de fichiers `.desktop` ou collecte de profils utilisateurs n’est inclus.

Aucun mot de passe, PSK Wi-Fi, clé privée, adresse IPv6 globale, empreinte d’hôte ou contenu de configuration contenant des secrets n’est reproduit ici. Voir [`ecarts-guide-machine.md`](../../hardware/zeromobiledac/ecarts-guide-machine.md) pour les constats opérationnels et les points à arbitrer.
