#!/usr/bin/env bash
#
# setup-dacadmin.sh — Provisionnement de l'accès SSH du projet ZeroMobileDAC.
#
# Crée l'utilisateur administrateur dédié `dacadmin` (authentification par clé
# SSH uniquement, sans mot de passe), lui accorde un `sudo` sans mot de passe,
# et renomme l'hôte en `zeromobiledac` sur le Raspberry Pi Zero 2W (DietPi).
#
# À exécuter SUR le Raspberry Pi, en root ou via sudo :
#     sudo ./setup-dacadmin.sh
#
# Idempotent : peut être relancé sans effet de bord.
# Voir Guides/COMPLETE_GUIDE_ZeroMobileDAC.md §3.3.
#
# NOTE : sur ce DietPi, le serveur SSH est `dropbear` (OpenSSH n'est pas
# installé). Le durcissement SSH ne se fait donc PAS dans /etc/ssh/sshd_config
# mais via DROPBEAR_EXTRA_ARGS dans /etc/default/dropbear (voir récapitulatif).
#
set -euo pipefail

USERNAME="dacadmin"
HOSTNAME_NEW="zeromobiledac"
GROUPS="sudo,audio,gpio,i2c,spi,netdev"
SUDOERS_FILE="/etc/sudoers.d/$USERNAME"

if [[ $EUID -ne 0 ]]; then
    echo "Erreur : ce script doit être exécuté en root (sudo $0)" >&2
    exit 1
fi

# --- 1. Utilisateur dédié (clé SSH uniquement, sans mot de passe) ------------
if id "$USERNAME" &>/dev/null; then
    echo "[=] L'utilisateur '$USERNAME' existe déjà."
else
    echo "[+] Création de l'utilisateur '$USERNAME' (sans mot de passe)..."
    adduser --gecos "" --disabled-password "$USERNAME"
fi

echo "[+] Ajout aux groupes : $GROUPS"
usermod -aG "$GROUPS" "$USERNAME"

# --- 2. Clé SSH : reprise des clés autorisées de root ------------------------
echo "[+] Déploiement des clés SSH (depuis /root/.ssh/authorized_keys)..."
install -d -m 700 -o "$USERNAME" -g "$USERNAME" "/home/$USERNAME/.ssh"
if [[ -f /root/.ssh/authorized_keys ]]; then
    cp /root/.ssh/authorized_keys "/home/$USERNAME/.ssh/authorized_keys"
    chown "$USERNAME:$USERNAME" "/home/$USERNAME/.ssh/authorized_keys"
    chmod 600 "/home/$USERNAME/.ssh/authorized_keys"
else
    echo "[!] /root/.ssh/authorized_keys introuvable."
    echo "    Déployer la clé manuellement : ssh-copy-id $USERNAME@<hote>"
fi

# --- 3. Sudo sans mot de passe (compte sans mot de passe) --------------------
echo "[+] Sudo sans mot de passe ($SUDOERS_FILE)..."
echo "$USERNAME ALL=(ALL) NOPASSWD: ALL" > "$SUDOERS_FILE"
chmod 440 "$SUDOERS_FILE"
visudo -cf "$SUDOERS_FILE"

# --- 4. Renommage de l'hôte --------------------------------------------------
current="$(hostname)"
if [[ "$current" == "$HOSTNAME_NEW" ]]; then
    echo "[=] Hostname déjà réglé sur '$HOSTNAME_NEW'."
else
    echo "[+] Changement du hostname : '$current' -> '$HOSTNAME_NEW'"
    hostnamectl set-hostname "$HOSTNAME_NEW"
    sed -i "s/^127\.0\.1\.1.*/127.0.1.1\t$HOSTNAME_NEW/" /etc/hosts
    if grep -q '^CONFIG_HOSTNAME=' /boot/dietpi.txt 2>/dev/null; then
        sed -i "s/^CONFIG_HOSTNAME=.*/CONFIG_HOSTNAME=$HOSTNAME_NEW/" /boot/dietpi.txt
    fi
    systemctl restart avahi-daemon 2>/dev/null || true
fi

# --- Récapitulatif -----------------------------------------------------------
cat <<EOF

[✓] Terminé.

Authentification : clé SSH uniquement (aucun mot de passe pour '$USERNAME').
Clés autorisées  : copiées depuis /root/.ssh/authorized_keys.
Sudo             : sans mot de passe via $SUDOERS_FILE.

Vérifications :
  hostnamectl
  id $USERNAME
  ssh $USERNAME@<ip-du-pi> 'sudo id'      # depuis le poste client

Durcissement SSH (dropbear) — à faire APRÈS avoir validé la connexion
'$USERNAME' dans un SECOND terminal, sous peine de perdre l'accès au Pi :
  1. Éditer /etc/default/dropbear :
       DROPBEAR_EXTRA_ARGS="-w -s"        # -w : pas de root ; -s : pas de mot de passe
  2. sudo systemctl restart dropbear

Accès par nom après renommage :
  - DNS routeur (domaine local, ex. .home) : ssh $USERNAME@$HOSTNAME_NEW
  - mDNS (.local, nécessite Avahi/nss-mdns sur le client) : ssh $USERNAME@$HOSTNAME_NEW.local
EOF
