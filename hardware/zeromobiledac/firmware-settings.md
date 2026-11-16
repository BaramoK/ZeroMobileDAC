# Firmware et paramètres de démarrage — ZeroMobileDAC

Relevé en lecture seule le **16 novembre 2026** sur le Raspberry Pi Zero 2 W de ZeroMobileDAC. Ce document consigne les valeurs observées ; il ne recommande pas de les appliquer à une autre machine.

## Plateforme logicielle

| Élément | Valeur observée |
| --- | --- |
| Modèle | Raspberry Pi Zero 2 W Rev 1.0 |
| Architecture | `aarch64` (ARM 64 bits) |
| Système | Debian GNU/Linux 13 « trixie » |
| DietPi | Métadonnées de `/boot/dietpi/.version` : `G_DIETPI_VERSION_CORE=10`, `SUB=8`, `RC=2`, branche `master` |
| Noyau actif | `6.18.50+rpt-rpi-v8` |
| Paquet firmware | `raspi-firmware` `1:1.20260915-1` |
| Paquet de réglages Raspberry Pi | `raspberrypi-sys-mods` `2:20251027-dietpi1` |
| Partition de démarrage | `/boot/firmware` (vfat) |
| Fichier de paramètres | `/boot/firmware/config.txt` |
| Ligne de commande noyau | `/boot/firmware/cmdline.txt` |

## Réglages notables de `config.txt`

Les valeurs ci-dessous ont été lues dans le fichier réel de la machine. Les commentaires descriptifs sont résumés ; ce tableau ne reproduit pas le fichier intégral.

| Paramètre | Valeur | Effet / remarque |
| --- | --- | --- |
| `max_framebuffers` | `0` | Aucun framebuffer graphique supplémentaire |
| `hdmi_ignore_hotplug` | `1` | Ne pas activer l’affichage HDMI en l’absence d’écran |
| `hdmi_blanking` | `1` | Extinction écran HDMI |
| `disable_overscan` | `1` | Désactivation de l’overscan |
| `gpu_mem_256`, `gpu_mem_512`, `gpu_mem_1024`, `gpu_mem` | `16` | Mémoire GPU minimale |
| `disable_splash` | `1` | Désactivation de l’écran de démarrage graphique |
| `dtparam=audio` | `off` | Désactivation de la sortie audio intégrée |
| `dtparam=i2c_arm` | `on` | Activation du bus I²C utilisé par l’INA219 |
| `dtparam=sd_poll_once` | présent | Paramètre de détection de la carte SD |
| `temp_limit` | `65` | Limite thermique définie (°C) |
| `initial_turbo` | `20` | Durée initiale du mode turbo, selon le firmware |
| `arm_freq`, `arm_freq_min` | `600`, `300` | Fréquences CPU définies (MHz) |
| `gpu_freq`, `gpu_freq_min` | `100`, `50` | Fréquences GPU définies (MHz) |
| `over_voltage` | `-2` | Réglage de tension défini par le projet |
| `force_turbo` | `0` | Turbo forcé désactivé |
| `arm_64bit` | `1` | Démarrage en mode 64 bits |
| `dtoverlay` | `allo-boss-dac-pcm512x-audio` | Activation du DAC Allo Boss / PCM512x |

## Ligne de commande noyau

`cmdline.txt` contient notamment `root=PARTUUID=…`, `rootfstype=ext4`, `rootwait`, `fsck.repair=yes`, `net.ifnames=0` et `console=tty1`. La valeur PARTUUID complète n’est pas reproduite : elle est propre à cette carte.

## Périphériques détectés

- ALSA expose `card 0: BossDAC`, `device 0: Boss DAC HiFi`, pilote PCM512x.
- Le contrôleur INA219 est détecté sur le bus I²C 1 à l’adresse `0x43` (`i2cdetect`).
- Le démarrage utilise le noyau Raspberry Pi `rpi-v8` correspondant à l’architecture ARM 64 bits.

Les réglages de gouverneur et limites CPU propres à DietPi ne sont pas inclus ici : les valeurs figurant à leur sujet dans le guide n’ont pas été vérifiées indépendamment sur la machine au cours de ce relevé. Pour la description matérielle, consulter [`README.md`](README.md) ; pour les écarts et éléments à confirmer, consulter [`ecarts-guide-machine.md`](ecarts-guide-machine.md).
