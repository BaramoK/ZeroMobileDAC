# UPS HAT — Surveillance batterie (INA219)

Script de **surveillance de la batterie** du Pi Zero UPS HAT (A), basé sur le
capteur de tension/courant **INA219** en I2C. Il affiche l'état de la batterie en
temps réel, journalise les mesures et déclenche un **arrêt automatique** du
système lorsque la batterie devient critique.

> Ce dossier fait partie du projet ZeroMobileDAC. Voir aussi la section
> **§7 — UPS HAT & surveillance batterie (INA219)** du
> [guide complet](../Guides/COMPLETE_GUIDE_ZeroMobileDAC.md).

---

## Contenu

| Fichier | Rôle |
|---------|------|
| `INA219_Adv.py` | Script principal de surveillance (Python 3) |
| `battery_log.csv` | Historique des mesures (généré à l'exécution) |
| `ina219.log` | Journal applicatif (généré à l'exécution) |

---

## Prérequis

- **I2C activé** : `dtparam=i2c_arm=on` dans `/boot/firmware/config.txt`.
- **Bibliothèques Python** :

```bash
sudo apt update
sudo apt install -y python3-smbus i2c-tools
```

- **Capteur détecté** à l'adresse `0x43` :

```bash
i2cdetect -y 1
```

---

## Utilisation

```bash
python3 INA219_Adv.py
```

L'affichage console (actualisé en place) présente :

- Tension (V), shunt (mV), courant (A), puissance (W)
- Barre de batterie (%) et état : `EN CHARGE 🔌` / `SUR BATTERIE 🔋` / `VEILLE 💤`

Une ligne est écrite dans `battery_log.csv` **toutes les 5 mesures**.
Quitter avec `Ctrl+C`.

---

## Paramètres

Constantes configurables en tête de `INA219_Adv.py` :

| Constante | Défaut | Description |
|-----------|--------|-------------|
| `I2C_BUS` | `1` | Bus I2C utilisé |
| `I2C_ADDR` | `0x43` | Adresse I2C de l'INA219 |
| `REFRESH_SEC` | `2` | Période de rafraîchissement (s) |
| `LOG_FILE` | `battery_log.csv` | Fichier d'historique CSV |
| `VMIN` | `3.0` | Tension batterie vide (V) |
| `VMAX` | `4.152` | Tension batterie pleine (V) |
| `ALERT_LOW` | `15` | Seuil « batterie faible » (%) |
| `ALERT_CRITICAL` | `5` | Seuil critique → arrêt automatique (%) |
| `ALERT_HYSTERESIS` | `5` | Marge (%) pour annuler un arrêt déjà programmé |
| `SHUTDOWN_DELAY` | `60` | Délai avant arrêt (s) |

> Ajuster `VMIN` / `VMAX` selon le type de batterie pour un pourcentage fiable.

---

## Arrêt automatique

Lorsque le pourcentage atteint `ALERT_CRITICAL` (5 %), le script programme un
arrêt système :

```bash
sudo shutdown -h +1 'Batterie critique !'
```

L'utilisateur exécutant le script doit donc disposer des droits `sudo shutdown`
(règle `sudoers` dédiée ou exécution en root via systemd).

> Le délai programmé est arrondi **au nombre entier de minutes supérieur**
> (`SHUTDOWN_DELAY` en secondes → `-h +N`). Si la batterie est rechargée et
> repasse au-dessus de `ALERT_LOW + ALERT_HYSTERESIS`, l'arrêt programmé est
> **automatiquement annulé** (`sudo shutdown -c`).

---

## Service systemd (démarrage automatique)

Créer `/etc/systemd/system/ina219-monitor.service` :

```ini
[Unit]
Description=UPS HAT INA219 battery monitor
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/dietpi/Ups_Hat
ExecStart=/usr/bin/python3 /home/dietpi/Ups_Hat/INA219_Adv.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ina219-monitor.service
sudo systemctl status ina219-monitor.service
```

> Adapter `WorkingDirectory` et le chemin `ExecStart` à l'emplacement réel du script.
