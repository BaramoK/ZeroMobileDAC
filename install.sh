#!/usr/bin/env bash
#
# install.sh — Installation standard des scripts ZeroMobileDAC (conventions FHS).
#
# Déploie les scripts du dépôt vers les emplacements standard Linux :
#   /usr/local/bin/zeromobiledac/     scripts exécutables (dans le PATH)
#   /etc/zeromobiledac/               configuration
#   /var/log/zeromobiledac/           journaux
#   /var/lib/zeromobiledac/           données persistantes
#   /etc/systemd/system/              unités systemd
#   /etc/sudoers.d/zeromobiledac      droits ciblés (shutdown)
#
# Usage :
#   sudo ./install.sh              # installe / met à jour
#   sudo ./install.sh --uninstall  # désinstalle
#
# Idempotent : peut être relancé sans effet de bord.
# Voir Guides/COMPLETE_GUIDE_ZeroMobileDAC.md §7.
#
set -euo pipefail

# --- Constantes --------------------------------------------------------------
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="/usr/local/bin/zeromobiledac"
CONF_DIR="/etc/zeromobiledac"
LOG_DIR="/var/log/zeromobiledac"
LIB_DIR="/var/lib/zeromobiledac"
UNIT_DIR="/etc/systemd/system"
SUDOERS_FILE="/etc/sudoers.d/zeromobiledac"

SERVICE="ina219-monitor.service"
SERVICE_USER="dacadmin"

# --- Helpers -----------------------------------------------------------------
info() { echo "[+] $*"; }
warn() { echo "[!] $*" >&2; }
die()  { echo "Erreur : $*" >&2; exit 1; }

require_root() {
    [[ $EUID -eq 0 ]] || die "ce script doit être exécuté en root (sudo $0)"
}

ensure_user() {
    if id "$SERVICE_USER" &>/dev/null; then
        info "L'utilisateur '$SERVICE_USER' existe déjà."
    else
        warn "L'utilisateur '$SERVICE_USER' est absent."
        warn "Exécutez d'abord Scripts/setup-dacadmin.sh, ou créez-le manuellement."
        die "utilisateur de service '$SERVICE_USER' introuvable"
    fi
}

# --- Désinstallation ---------------------------------------------------------
do_uninstall() {
    require_root
    info "Désinstallation de ZeroMobileDAC..."
    systemctl disable --now "$SERVICE" 2>/dev/null || true
    rm -f "$UNIT_DIR/$SERVICE"
    rm -f "$SUDOERS_FILE"
    rm -f "$BIN_DIR/ina219-monitor"
    rm -f "$BIN_DIR/ina219-status"
    rm -f "$BIN_DIR/ina219_common.py"
    rm -f "$CONF_DIR/ina219.conf"
    rmdir "$BIN_DIR" 2>/dev/null || true
    rmdir "$CONF_DIR" 2>/dev/null || true
    systemctl daemon-reload
    info "Terminé."
    info "Journaux ($LOG_DIR) et données ($LIB_DIR) conservés (suppression manuelle)."
}

# --- Installation ------------------------------------------------------------
do_install() {
    require_root
    ensure_user

    info "Création des répertoires FHS..."
    install -d -m 755 "$BIN_DIR"
    install -d -m 755 "$CONF_DIR"
    install -d -m 755 -o "$SERVICE_USER" -g "$SERVICE_USER" "$LOG_DIR"
    install -d -m 755 -o "$SERVICE_USER" -g "$SERVICE_USER" "$LIB_DIR"

    info "Installation des scripts dans $BIN_DIR..."
    install -m 644 "$REPO_DIR/Ups_Hat/ina219_common.py" "$BIN_DIR/ina219_common.py"
    install -m 755 "$REPO_DIR/Ups_Hat/ina219-monitor.py" "$BIN_DIR/ina219-monitor"
    install -m 755 "$REPO_DIR/Ups_Hat/ina219-status.py" "$BIN_DIR/ina219-status"

    info "Installation de la configuration dans $CONF_DIR..."
    if [[ -f "$CONF_DIR/ina219.conf" ]]; then
        warn "$CONF_DIR/ina219.conf existe déjà — conservé (pas d'écrasement)."
    else
        install -m 644 "$REPO_DIR/Ups_Hat/ina219.conf" "$CONF_DIR/ina219.conf"
    fi

    info "Installation de l'unité systemd..."
    install -m 644 "$REPO_DIR/Ups_Hat/$SERVICE" "$UNIT_DIR/$SERVICE"

    info "Installation de la règle sudoers (shutdown)..."
    cat > "$SUDOERS_FILE" <<EOF
# ZeroMobileDAC — autorise $SERVICE_USER à programmer/annuler un arrêt système.
$SERVICE_USER ALL=(root) NOPASSWD: /sbin/shutdown, /usr/sbin/shutdown
EOF
    chmod 440 "$SUDOERS_FILE"
    visudo -cf "$SUDOERS_FILE"

    info "Rechargement de systemd et activation du service..."
    systemctl daemon-reload
    systemctl enable "$SERVICE"
    systemctl restart "$SERVICE" \
        || warn "Le service n'a pas pu démarrer (capteur I2C absent ?). Il démarrera au prochain boot."

    cat <<EOF

[✓] Installation terminée.

  Surveillance  : $BIN_DIR/ina219-monitor
  État direct   : $BIN_DIR/ina219-status [--once]
  Configuration : $CONF_DIR/ina219.conf
  Journal       : $LOG_DIR/ina219.log
  Données       : $LIB_DIR/battery_log.csv
  Service       : $SERVICE (utilisateur $SERVICE_USER)

Vérifications :
  systemctl status $SERVICE
  journalctl -u $SERVICE -f
  i2cdetect -y 1

Après modification de $CONF_DIR/ina219.conf :
  sudo systemctl restart $SERVICE
EOF
}

# --- Point d'entrée ----------------------------------------------------------
case "${1:-}" in
    --uninstall|-u)  do_uninstall ;;
    ""|--install|-i) do_install ;;
    -h|--help)       sed -n '2,19p' "$0" ;;
    *)               die "option inconnue : $1 (voir --help)" ;;
esac
