# ZeroMobileDAC

**Plateforme audio haute fidélité mobile** basée sur un **Raspberry Pi Zero 2W**, un **DAC Innomaker PCM5122** et les protocoles **AirPlay 2** et **Bluetooth A2DP**.

Le système fonctionne en mode **headless** (sans écran ni interface graphique), avec un **stack audio pur ALSA** (sans PulseAudio ni PipeWire), pour une consommation minimale et une fiabilité optimale — y compris sur batterie via un **UPS HAT**.

> Guide de configuration complet : [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.md) — **Version 1.2**.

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
| [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.pdf`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.pdf) | Export PDF du guide (v1.0) |
| [`Guides/Archives/`](Guides/Archives/) | Guides historiques (PDF) remplacés par le guide complet |
| [`Hardware manuels/`](Hardware%20manuels/) | Manuels constructeurs (DAC Innomaker, UPS HAT) |
| [`Ups_Hat/`](Ups_Hat/) | Script de surveillance batterie INA219 + sa documentation |

---

## Navigation

- **Guide complet** — [`Guides/COMPLETE_GUIDE_ZeroMobileDAC.md`](Guides/COMPLETE_GUIDE_ZeroMobileDAC.md)
  1. Introduction · 2. Prérequis · 3. Réseau DietPi · 4. DAC PCM5122 · 5. Shairport-Sync · 6. Bluetooth · 7. UPS HAT (INA219) · 8. WiFi Power Save · 9. Architecture · 10. Dépannage · 11. Annexes · 12. Documentation du dépôt
- **Surveillance batterie** — [`Ups_Hat/README.md`](Ups_Hat/README.md)
- **Guides archivés** — [`Guides/Archives/README.md`](Guides/Archives/README.md)
- **Manuels matériels** — [`Hardware manuels/`](Hardware%20manuels/)

---

## Démarrage rapide

1. Flasher **DietPi** (Debian Trixie 64-bit) sur une microSD 32 GB+ et démarrer le Pi Zero 2W.
2. Activer le DAC : `dtoverlay=allo-boss-dac-pcm512x-audio` dans `/boot/firmware/config.txt`.
3. Suivre le **guide complet** section par section (réseau → DAC → AirPlay 2 → Bluetooth → UPS HAT).
4. Vérifier l'ensemble des services :

```bash
for s in bluetooth bluealsa bluealsa-aplay shairport-sync nqptp \
         avahi-daemon hostapd dnsmasq \
         wifi-powersave-off wpa_supplicant@wlan1; do
    echo -n "$s : "
    systemctl is-active $s
done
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

---

## Licence

Aucune licence n'est actuellement définie pour ce dépôt de documentation.
