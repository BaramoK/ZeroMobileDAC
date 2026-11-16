# Écarts entre le guide et la machine — ZeroMobileDAC

Comparaison du [guide complet](../../Guides/COMPLETE_GUIDE_ZeroMobileDAC.md) avec un relevé en lecture seule de l’hôte `zeromobiledac`, effectué le **16 novembre 2026**. Les états réseau et services sont des observations ponctuelles, pas des garanties de disponibilité permanente.

## Écarts et points à arbitrer

| Sujet | Guide / documentation existante | Machine au relevé | Suite proposée |
| --- | --- | --- | --- |
| Identification du DAC | Le README racine et le guide parlent d’un DAC Innomaker HiFi / PCM5122. | ALSA nomme la carte `BossDAC`, `Boss DAC HiFi`; le fichier de démarrage active `allo-boss-dac-pcm512x-audio`. | Confirmer le fabricant et la référence physique de la carte, puis harmoniser les désignations. Les observations identifient le pilote et l’overlay, pas l’étiquette physique. |
| Wi-Fi client `wlan1` | Le guide §11.6 indique désormais qu’aucune IPv4 DHCP n’était attribuée, mais que l’interface possédait une IPv6 globale et une adresse lien-local. | `wpa_supplicant@wlan1` est actif. `wlan1` n’a pas d’IPv4 au relevé, mais possède une IPv6 globale en plus de l’adresse lien-local. | Constat actualisé dans le guide v1.3 ; l’absence d’IPv4 demeure observée et ne permet pas à elle seule de conclure à une absence de connectivité réseau. |
| Point d’accès `wlan0` | Le guide décrit une adresse statique et le service `hostapd`. | `wlan0` est actif, porte une IPv4 statique et `hostapd` est actif. | État cohérent avec l’usage prévu du hotspot. |
| Plages DHCP | Le guide relève deux plages qui se chevauchent, l’une dans `/etc/dnsmasq.conf`, l’autre dans `dnsmasq.d/wlan0.conf`. | Les deux directives `dhcp-range` chevauchantes sont toujours présentes dans ces fichiers. `dnsmasq` est actif. | À corriger en conservant une seule définition adaptée à l’usage voulu, puis vérifier les baux DHCP. |
| Économie d’énergie Wi-Fi | Le guide §8 indique que `wifi-powersave-off.service` est désactivé et que `wlan0` est en power save. | Confirmé : service `disabled` / `inactive`; `wlan0` indique `Power save: on`, `wlan1` indique `off`. | État documenté ; la décision reste à prendre : cibler le service sur l’interface utile au streaming ou le laisser désactivé si le power save ne pose pas de problème. |
| Serveur MPD | Le guide §9 v1.3 et la navigation du README mentionnent MPD ; son usage reste à définir. | Paquet MPD installé ; `mpd.service` est actif et activé. Il écoute sur TCP `6600` à l’adresse IPv4 générique `0.0.0.0`. | Présence et listener documentés. Décider si MPD est voulu et vérifier les interfaces accessibles / règles de filtrage ; le listener générique peut rendre MPD joignable depuis les réseaux connectés. |
| Inventaire des services | Le guide §9 v1.3 et la vérification globale du README répertorient les services actifs du relevé, dont INA219 et MPD ; `wifi-powersave-off` est distingué comme inactif. | `ina219-monitor.service` et les services Bluetooth, BlueALSA, Shairport-Sync, NQPTP, hotspot, découverte mDNS, client Wi-Fi et MPD sont actifs au relevé. | Inventaire actualisé dans le guide v1.3 et le README. Les états restent un instantané du 16 novembre 2026. |

## Autres constats

- L’interface client Wi-Fi est associée par le service `wpa_supplicant@wlan1`, et non par une configuration DHCP IPv4 actuellement opérationnelle : aucune IPv4 n’était attribuée à `wlan1` pendant le relevé.
- Le moniteur INA219 est démarré ; le capteur répond sur I²C 1 à `0x43`.
- `wifi-powersave-off.service` figure dans les commandes de vérification du README racine, désormais séparé des services actifs avec le commentaire indiquant son état inactif au relevé.
- La désignation du DAC n’est pas harmonisée entre la documentation générale et les indices matériels du système. La présente observation ne tranche pas le modèle commercial exact.

## Limites du relevé

La vérification a porté sur les versions des composants pertinents, l’état des interfaces et services concernés, les plages DHCP documentées, le power save, la sortie ALSA et la détection I²C. Elle ne constitue pas un audit de sécurité, un test de bout en bout d’AirPlay/Bluetooth/DHCP, ni un export de toutes les configurations. Aucun secret ou identifiant Wi-Fi n’est recopié.
