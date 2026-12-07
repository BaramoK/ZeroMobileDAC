# Journal TDD — outil `ina219-status`

## Comportements vérifiés

1. Le code partagé calcule le pourcentage avec les bornes de configuration et conserve les libellés/formatage du moniteur.
2. `ina219-status --once` lit les registres INA219, affiche la mesure et quitte sans créer de CSV/journal ni provoquer d'action d'arrêt.
3. Le driver partagé conserve l'initialisation du capteur par les écritures de calibration attendues.

## Cycles réalisés

- **Rouge :** le test de calcul échoue d'abord car `ina219_common.py` n'existe pas.
- **Vert :** le module commun est créé; le test passe.
- **Rouge :** le premier test CLI ne charge pas le module partagé depuis son emplacement source; le chemin d'import du test est corrigé.
- **Vert / refactor :** tests de statut et de `--once` simulés avec un faux bus I²C; les lectures, écritures de calibration, mesures affichées et absence de fichiers CSV/journal sont vérifiées.

## Validation finale

- `python3 -m unittest discover -s tests -v`
- `python3 -m py_compile Ups_Hat/ina219_common.py Ups_Hat/ina219-monitor.py Ups_Hat/ina219-status.py tests/test_ina219_status.py`
- `bash -n install.sh`
- `git diff --check`

Aucun matériel I²C réel n'est requis pour les tests automatisés.
