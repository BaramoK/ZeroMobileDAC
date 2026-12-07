# ZeroMobileDAC

**Plateforme audio haute fidélité mobile** basée sur un **Raspberry Pi Zero 2W**, un **DAC Innomaker PCM5122** et les protocoles **AirPlay 2** et **Bluetooth A2DP**.

Le système fonctionne en mode **headless** (sans écran ni interface graphique), avec un **stack audio pur ALSA** (sans PulseAudio ni PipeWire), pour une consommation minimale et une fiabilité optimale — y compris sur batterie via un **UPS HAT**.

> Guide de configuration complet : [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.md) — **Version 1.3** (services actualisés d'après le relevé du 16 novembre 2026).

---

## Fonctionnalités

- Audio haute fidélité via DAC PCM5122 (24-bit / 192 kHz)
- Récepteur **AirPlay 2** (Shairport-Sync + NQPTP) — diffusion depuis iPhone / iPad / Mac
- Récepteur **Bluetooth A2DP** (BlueALSA) — diffusion depuis smartphones / tablettes
- Réseau **WiFi double interface** : client (`wlan1`) + point d'accès hotspot (`wlan0`)
- **Surveillance batterie** INA219 (UPS HAT) avec arrêt automatique sur batterie critique
- Services **systemd** (démarrage automatique et gestion des dépendances)

---

## Arborescence du dépôt

| Chemin | Contenu |
|--------|---------|
| [`Guides/`](Guides/) | Documentation principale du projet |
| [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.md) | **Guide de configuration complet** (source de vérité) |
| [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.pdf`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.pdf) | Export PDF obsolète du guide (v1.0 ; le Markdown v1.3 est la source à jour) |
| [`Guides/Archives/`](Guides/Archives/) | Guides historiques (PDF) remplacés par le guide complet |
| [`Hardware manuels/`](Hardware%20manuels/) | Manuels constructeurs (DAC Innomaker, UPS HAT) |
| [`hardware/zeromobiledac/`](hardware/zeromobiledac/) | Relevé matériel, firmware et écarts guide-machine |
| [`software/zeromobiledac/logiciels-et-services.md`](software/zeromobiledac/logiciels-et-services.md) | Inventaire logiciel et services relevé sur la machine |
| [`Ups_Hat/`](Ups_Hat/) | Script de surveillance batterie INA219 + sa documentation |
| [`Scripts/`](Scripts/) | Scripts de provisionnement (ex. [`setup-dacadmin.sh`](Scripts/setup-dacadmin.sh)) |
| [`install.sh`](install.sh) | Installeur standard (FHS) : déploie les scripts, la config et le service systemd |

---

## Navigation

- **Guide complet** — [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.md)
  1. Introduction · 2. Prérequis · 3. Réseau DietPi · 4. DAC PCM5122 · 5. Shairport-Sync · 6. Bluetooth · 7. UPS HAT (INA219) · 8. WiFi Power Save · 9. Architecture · 10. Dépannage · 11. Annexes · 12. Documentation du dépôt
- **Inventaire des logiciels et services** — [`software/zeromobiledac/logiciels-et-services.md`](software/zeromobiledac/logiciels-et-services.md)
- **Relevé matériel et firmware** — [`hardware/zeromobiledac/README.md`](hardware/zeromobiledac/README.md) · [`firmware-settings.md`](hardware/zeromobiledac/firmware-settings.md)
- **Écarts du guide par rapport à la machine** — [`ecarts-guide-machine.md`](hardware/zeromobiledac/ecarts-guide-machine.md)
- **Surveillance batterie** — [`Ups_Hat/README.md`](Ups_Hat/README.md)
- **Guides archivés** — [`Guides/Archives/README.md`](Guides/Archives/README.md)
- **Manuels matériels** — [`Hardware manuels/`](Hardware%20manuels/)

---

## Démarrage rapide

1. Flasher **DietPi** (Debian Trixie 64-bit) sur une microSD 32 GB+ et démarrer le Pi Zero 2W.
2. Activer le DAC : `dtoverlay=allo-boss-dac-pcm512x-audio` dans `/boot/firmware/config.txt`.
3. Suivre le **guide complet** section par section (réseau → DAC → AirPlay 2 → Bluetooth → UPS HAT).
4. Installer les scripts du projet (surveillance batterie INA219) :

```bash
git clone <url-du-depot> /opt/zeromobiledac
sudo /opt/zeromobiledac/install.sh
```

5. Vérifier l'ensemble des services :

```bash
for s in bluetooth bluealsa bluealsa-aplay shairport-sync nqptp mpd \
         avahi-daemon hostapd dnsmasq wpa_supplicant@wlan1 ina219-monitor; do
    echo -n "$s : "
    systemctl is-active $s
done

# Inactif au relevé du 16 novembre 2026 (voir §8 du guide)
systemctl is-active wifi-powersave-off
```

---

## Matériel requis

| Composant | Spécification |
|-----------|---------------|
| Carte mère | Raspberry Pi Zero 2W |
| DAC | Innomaker HiFi DAC (PCM5122) |
| Alimentation | 5V USB-C 2.5A minimum |
| Stockage | microSD 32 GB+ |
| UPS (optionnel) | Pi Zero UPS HAT (A) + capteur INA219 |

---

## ⚠️ Sécurité

Les exemples de configuration de ce dépôt contiennent des **identifiants à remplacer** (mot de passe du point d'accès WiFi, `psk` du réseau client). **Ne jamais committer de mots de passe réels** : utilisez des placeholders et stockez vos secrets hors du dépôt.

L'accès SSH s'effectue via un **utilisateur dédié `dacadmin`** (et non `root`), avec authentification par **clé publique uniquement** (aucun mot de passe) et `sudo` sans mot de passe. Le serveur SSH de ce DietPi est **`dropbear`** (OpenSSH n'est pas installé) : le durcissement se fait via `DROPBEAR_EXTRA_ARGS="-w -s"` dans `/etc/default/dropbear` (et non `PermitRootLogin`/`PasswordAuthentication`). L'hôte est nommé **`zeromobiledac`**, joignable via le **DNS du routeur** (`zeromobiledac` / `zeromobiledac.home`) ou via **mDNS** (`zeromobiledac.local`, si le client dispose d'un résolveur mDNS). Voir **§3.3** du guide complet et le script [`Scripts/setup-dacadmin.sh`](Scripts/setup-dacadmin.sh).

---

## Licence

Le contenu original du projet — code, documentation et modèles matériels — est
mis à disposition sous licence [MIT](LICENSE). Les documents et autres éléments
de tiers présents dans le dépôt (notamment les manuels des fabricants) restent
soumis à leurs droits d'auteur et à leurs conditions de licence d'origine.
