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
| `ina219-monitor.py` | Script principal de surveillance (Python 3) |
| `ina219-status.py` | Affichage autonome de l'état batterie (sans journalisation ni arrêt) |
| `ina219_common.py` | Code partagé : configuration, pilote INA219 et formatage |
| `ina219.conf` | Configuration par défaut (déployée dans `/etc/zeromobiledac/`) |
| `ina219-monitor.service` | Unité systemd (installée par `install.sh`) |
| `battery_log.csv` | Historique des mesures (généré à l'exécution, dans `/var/lib/zeromobiledac/`) |
| `ina219.log` | Journal applicatif (généré à l'exécution, dans `/var/log/zeromobiledac/`) |

> Les fichiers générés ne sont **plus** écrits dans ce dossier : l'installation
> standard les place dans `/var/lib/zeromobiledac/` et `/var/log/zeromobiledac/`.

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

## Installation (standard)

Le script s'installe via l'installeur du dépôt (conventions FHS) :

```bash
git clone <url-du-depot> /opt/zeromobiledac
sudo /opt/zeromobiledac/install.sh
```

`install.sh` déploie alors :

| Élément | Emplacement installé |
|---------|----------------------|
| Surveillance | `/usr/local/bin/zeromobiledac/ina219-monitor` |
| Affichage direct | `/usr/local/bin/zeromobiledac/ina219-status` |
| Code commun | `/usr/local/bin/zeromobiledac/ina219_common.py` |
| Configuration | `/etc/zeromobiledac/ina219.conf` |
| Journal | `/var/log/zeromobiledac/ina219.log` |
| Historique | `/var/lib/zeromobiledac/battery_log.csv` |
| Service | `/etc/systemd/system/ina219-monitor.service` |
| Droits `shutdown` | `/etc/sudoers.d/zeromobiledac` |

L'installeur est **idempotent** (relançable) et dispose d'un mode `--uninstall` :

```bash
sudo /opt/zeromobiledac/install.sh --uninstall
```

---

## Utilisation

Via le service systemd (mode normal) :

```bash
sudo systemctl status ina219-monitor
journalctl -u ina219-monitor -f
```

Ou manuellement (dépannage) :

```bash
sudo /usr/local/bin/zeromobiledac/ina219-monitor
```

Pour consulter l'état sans démarrer la surveillance, écrire de fichier ni risquer
un arrêt automatique, utilisez l'outil dédié :

```bash
/usr/local/bin/zeromobiledac/ina219-status          # actualisation en direct
/usr/local/bin/zeromobiledac/ina219-status --once   # une seule lecture
```

L'affichage de surveillance (actualisé en place) présente :

- Tension (V), shunt (mV), courant (A), puissance (W)
- Barre de batterie (%) et état : `EN CHARGE 🔌` / `SUR BATTERIE 🔋` / `VEILLE 💤`

Une ligne est écrite dans `battery_log.csv` **toutes les 5 mesures**.
Quitter avec `Ctrl+C`.

---

## Paramètres

Les paramètres se trouvent dans **`/etc/zeromobiledac/ina219.conf`** (déployé
depuis `Ups_Hat/ina219.conf`). Ils ne nécessitent donc **aucune modification du
code**. Après édition, redémarrer le service :

```bash
sudo systemctl restart ina219-monitor
```

| Section | Clé | Défaut | Description |
|---------|-----|--------|-------------|
| `[ina219]` | `i2c_bus` | `1` | Bus I2C utilisé |
| `[ina219]` | `i2c_addr` | `0x43` | Adresse I2C de l'INA219 |
| `[ina219]` | `refresh_sec` | `2` | Période de rafraîchissement (s) |
| `[battery]` | `vmin` | `3.0` | Tension batterie vide (V) |
| `[battery]` | `vmax` | `4.152` | Tension batterie pleine (V) |
| `[battery]` | `alert_low` | `15` | Seuil « batterie faible » (%) |
| `[battery]` | `alert_critical` | `5` | Seuil critique → arrêt automatique (%) |
| `[battery]` | `alert_hysteresis` | `5` | Marge (%) pour annuler un arrêt déjà programmé |
| `[battery]` | `shutdown_delay` | `60` | Délai avant arrêt (s) |
| `[paths]` | `log_file` | `/var/log/zeromobiledac/ina219.log` | Journal applicatif |
| `[paths]` | `csv_file` | `/var/lib/zeromobiledac/battery_log.csv` | Historique CSV |

> Ajuster `vmin` / `vmax` selon le type de batterie pour un pourcentage fiable.

---

## Arrêt automatique

Lorsque le pourcentage atteint `alert_critical` (5 %), le script programme un
arrêt système :

```bash
sudo shutdown -h +1 'Batterie critique !'
```

Les droits nécessaires sont fournis par la règle `sudoers` installée par
`install.sh` (`/etc/sudoers.d/zeromobiledac`), qui autorise l'utilisateur
`dacadmin` à lancer `shutdown` sans mot de passe :

```
dacadmin ALL=(root) NOPASSWD: /sbin/shutdown, /usr/sbin/shutdown
```

> Le délai programmé est arrondi **au nombre entier de minutes supérieur**
> (`shutdown_delay` en secondes → `-h +N`). Si la batterie est rechargée et
> repasse au-dessus de `alert_low + alert_hysteresis`, l'arrêt programmé est
> **automatiquement annulé** (`sudo shutdown -c`).

---

## Service systemd (démarrage automatique)

L'unité est fournie dans ce dossier (`ina219-monitor.service`) et installée par
`install.sh`. Elle est déjà configurée avec les chemins standard :

```ini
[Unit]
Description=UPS HAT INA219 battery monitor (ZeroMobileDAC)
Documentation=file:/opt/zeromobiledac/Ups_Hat/README.md
After=network.target

[Service]
Type=simple
User=dacadmin
Group=dacadmin
ExecStart=/usr/local/bin/zeromobiledac/ina219-monitor
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Gestion du service :

```bash
sudo systemctl status ina219-monitor
sudo systemctl restart ina219-monitor      # après modification de la config
journalctl -u ina219-monitor -f
```

> Aucun chemin `/home/...` codé en dur : le script et sa configuration sont
> résolus via les emplacements FHS (`/usr/local/bin/zeromobiledac/` et
> `/etc/zeromobiledac/`).
