# ✈️ Career Manager

Career Manager est une application web (Streamlit) de gestion de carrière de pilote. Vous choisissez un profil, acceptez des contrats générés aléatoirement autour de votre position, les réalisez avec votre avion, encaissez la récompense et investissez dans de nouveaux appareils.

Les données d'aéroports proviennent d'[OurAirports](https://ourairports.com/data/) et la base de jeu est un fichier DuckDB local : aucun serveur ni compte externe n'est nécessaire.

L'application se veut permissive. À terme, elle suivra vos actions dans Microsoft Flight Simulator 2024, mais ne sanctionnera aucun mouvement « anormal » : vous pouvez utiliser la téléportation.

## Fonctionnalités

- **Profils** : sélection, création (avec photo optionnelle) et suppression de profils pilotes. Il n'y a pas de mot de passe.
- **Contrats** : recherche depuis un aéroport (code OACI) avec filtres par type de contrat (`Cargo`, `Passenger`), catégorie d'aéroport de destination et fourchette de distance. Les résultats sont affichés sur une carte et dans un tableau, avec le détail du contrat sélectionné.
- **Vol** : suivi du contrat en cours sur une carte, validation (récompense créditée, position mise à jour) ou abandon, et historique des contrats. Un mode *Free flight* permet de se déplacer vers n'importe quel aéroport sans contrat.
- **Hangar** : fiche de l'appareil actif, liste des avions possédés et changement d'appareil actif et ajout de carburant et maintenance (payants).
- **Carburant** : chaque vol consomme `distance / vitesse de croisière × consommation horaire`. Un réservoir insuffisant affiche un avertissement sans bloquer le vol, mais à 0 % aucun contrat ne peut être terminé et aucun free flight effectué. Le prix au gallon est défini dans `scripts/fuel.py`.
- **Maintenance** : chaque heure de vol use l'avion de 1 %. Comme pour le carburant, à 0 % l'avion ne peut plus voler. L'usure et les prix sont définis dans `scripts/maintenance.py`.
- **Shop** : catalogue d'avions (miniatures, caractéristiques, prix). L'achat débite le portefeuille et place l'appareil dans le hangar d'un aéroport de votre choix.
- **Bank** : emprunts et historique des transactions. Tant qu'un prêt n'est pas remboursé, ses intérêts sont prélevés sous forme d'un pourcentage de la récompense de chaque contrat terminé ; le capital se rembourse librement, en une ou plusieurs fois. Un apport de 25 % est exigé, déduit du capital à rembourser, sauf pour le prêt de 10 000 $. Les offres sont définies dans `scripts/loans.py`.
- **Barre latérale** : photo de profil, portefeuille, avion actif, position actuelle et déconnexion.

## Installation

### Version portable (Windows)

Télécharger le zip, l'extraire entièrement, puis double-cliquer sur `start.bat`. Python et les bibliothèques sont inclus ; une connexion Internet reste nécessaire pour les cartes.

### Depuis les sources

Prérequis : Python 3.10 ou plus récent.

```bash
pip install -r requirements.txt
```

## Lancement

Sous Windows, `start.bat` lance l'application (avec `runtime/` s'il existe, sinon avec le Python installé) :

```batch
start.bat
```

Ou directement, depuis la racine du projet :

```bash
streamlit run app.py
```

Le lancement depuis la racine permet à Streamlit de lire `.streamlit/config.toml`.

## Créer la version portable

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1 -Version 1.0.0
```

Le zip est créé dans `dist/`. Les versions des bibliothèques sont figées dans `requirements.lock`. Après une modification de `requirements.txt`, ajouter `-UpdateLock`.

## Structure du projet

```
Career-Manager/
├── app.py                      # Point d'entrée : login, sidebar et onglets
├── start.bat                   # Lancement Windows
├── requirements.txt
├── .streamlit/config.toml      # Thème de l'interface
├── tabs/                       # Un module par onglet / écran
│   ├── login.py                #   sélection et gestion des profils
│   ├── sidebar.py              #   informations du pilote
│   ├── contracts.py            #   recherche et acceptation de contrats
│   ├── flight.py               #   contrat en cours, free flight, historique
│   ├── hangar.py               #   avion actif et liste des avions
│   ├── shop.py                 #   achat d'avions
│   └── bank.py                 #   emprunts et historique des transactions
├── scripts/
│   ├── database_requests.py    # Requêtes DuckDB (utilisateurs, contrats, avions)
│   ├── search_contract.py      # Recherche d'aéroports et génération des contrats
│   ├── init_database.py        # Création des tables
│   ├── fuel.py                 # Calculs de carburant
│   ├── maintenance.py          # Calculs d'usure et de maintenance
│   ├── loans.py                # Offres de prêt et calcul des intérêts
│   ├── aircraft_image.py       # Images et miniatures des avions
│   └── profile_image.py        # Photos de profil
├── data/
│   ├── database.duckdb         # Base de jeu
│   ├── airports.csv            # Aéroports (OurAirports)
│   ├── runways.csv             # Pistes (OurAirports)
│   ├── aircraft.csv            # Catalogue d'avions du shop
│   ├── sources.md              # Sources des données
│   └── images/                 # aircrafts/, profiles/, placeholders/
└── tests/test_db.py            # Script de test manuel sur la base
```

## Base de données

Les sauvegardes sont dans `%LOCALAPPDATA%\CareerManager` (modifiable avec la variable `CAREER_MANAGER_HOME`) : `database.duckdb` et `profiles/`. Au premier lancement, une ancienne base `data/database.duckdb` y est copiée si elle existe. La base contient six tables :

| Table | Rôle |
|---|---|
| `users` | Profils : nom, portefeuille, avion actif, position actuelle |
| `users_aircrafts` | Avions possédés par chaque pilote (carburant, maintenance, hangar, caractéristiques) |
| `contracts_accepted` | Contrat en cours de chaque pilote |
| `contracts_historical` | Contrats terminés (`completed`) ou abandonnés (`aborted`) |
| `loans` | Emprunts : capital restant dû, taux, intérêts payés |
| `bank_transactions` | Mouvements du portefeuille (date, catégorie, description, montant, solde) |

`scripts/init_database.py` crée ces tables au lancement. Chaque nouveau profil commence à `LFCH` avec 10 000 $ et un premier avion (id 20 du catalogue).

## Dépendances

- `streamlit` : interface
- `folium` et `streamlit-folium` : cartes interactives
- `duckdb` : base de données locale et lecture des CSV
- `pandas` : manipulation des données
- `Pillow` : miniatures des avions et photos de profil

## Notes

- Les contrats sont générés aléatoirement à partir de `data/airports.csv` : distance, destination, récompense, heure de départ et météo varient à chaque recherche.
- Un seul contrat peut être accepté à la fois.
- Les pistes d'amélioration prévues sont listées dans [to_do.md](to_do.md).
