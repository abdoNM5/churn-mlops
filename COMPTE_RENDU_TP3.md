# COMPTE RENDU : TP 3 DataOps / MLOps
## « DataOps : versionner le code et les données (Git with DVC) »

**Module :** ID3 ENSAH — Université Abdelmalek Essaadi  
**Année Universitaire :** 2026/2027  
**Projet :** Prédiction du désabonnement (*churn*) des clients télécom  

---

## 1. Objectifs du TP

* Comprendre pourquoi **Git seul** ne convient pas pour le suivi des données massives.
* Utiliser **DVC (Data Version Control)** pour versionner les données conjointement avec le code.
* Mettre en place un stockage distant (*remote storage*) simulé en local.
* Assurer la **reproductibilité** d'un état passé (*Time Travel*).
* Simuler le partage et la collaboration en équipe (*Pull* des données).

---

## 2. Déroulement des Étapes et Captures d'Écran

Toutes les captures d'écran des commandes et résultats ci-dessous sont enregistrées en haute résolution dans le dossier :  
`C:\Users\Yassine\Documents\openstacks\screenshots\`

---

### Étape 1 : Initialisation du projet Git
* Création de la structure du projet `churn-mlops/` (`src/`, `data/raw/`, `dags/`, `airflow/`).
* Configuration du fichier `.gitignore` pour exclure les environnements virtuels (`.venv/`), le cache Python (`__pycache__/`), les artefacts Airflow et MLflow.
* Premier commit Git : `feat: initialisation du projet et structure de base`.

---

### Étape 2 : Première version des données (`data-v1`)

1. **Génération de 5 000 clients** :
   ```powershell
   python src/generate_data.py --n 5000 --seed 42 --out data/raw/clients.csv
   ```
   > 📸 **Capture :** [`01_etape2_generation_5000_clients.png`](../screenshots/01_etape2_generation_5000_clients.png)

2. **Initialisation de DVC et suivi de `clients.csv`** :
   ```powershell
   dvc init
   dvc add data/raw/clients.csv
   ```
   > 📸 **Capture :** [`02_etape2_dvc_init_and_add.png`](../screenshots/02_etape2_dvc_init_and_add.png)

3. **Inspection des fichiers créés par DVC** :
   * `data/raw/clients.csv.dvc` : contient le hash MD5 (`f80bddd1390d02c83a8e2517b8ac5c2f`), la taille (263 243 octets) et le chemin relatif.
   * `data/raw/.gitignore` : contient `/clients.csv` pour empêcher Git de traquer le fichier lourd.
   > 📸 **Capture :** [`03_etape2_inspection_dvc_et_gitignore.png`](../screenshots/03_etape2_inspection_dvc_et_gitignore.png)

4. **Commit Git et création du tag `data-v1`** :
   ```powershell
   git add .dvc .dvcignore data/raw/.gitignore data/raw/clients.csv.dvc
   git commit -m "feat: premiere version des donnees (5000 clients)"
   git tag data-v1
   ```
   > 📸 **Capture :** [`04_etape2_git_commit_tag_data_v1.png`](../screenshots/04_etape2_git_commit_tag_data_v1.png)

---

### Étape 3 : Configuration du Stockage Distant (*Remote*) et `dvc push`

1. **Configuration du remote local par défaut** (simulant un bucket Cloud S3 / GDrive) :
   ```powershell
   dvc remote add -d myremote ../dvc-storage
   ```
   > 📸 **Capture :** [`05_etape3_dvc_remote_config.png`](../screenshots/05_etape3_dvc_remote_config.png)

2. **Commit de la configuration et envoi des données** :
   ```powershell
   git commit -am "config: ajout du remote DVC local myremote"
   dvc push
   ```
   * Les blocs de données sont transférés dans `../dvc-storage/files/md5/f8/0bddd1...`.
   > 📸 **Capture :** [`06_etape3_commit_remote_et_dvc_push.png`](../screenshots/06_etape3_commit_remote_et_dvc_push.png)

---

### Étape 4 : Nouvelle version des données (`data-v2`)

1. **Génération d'une nouvelle extraction (7 000 clients)** :
   ```powershell
   python src/generate_data.py --n 7000 --seed 42 --out data/raw/clients.csv
   ```
   > 📸 **Capture :** [`07_etape4_generation_7000_clients.png`](../screenshots/07_etape4_generation_7000_clients.png)

2. **Mise à jour sous DVC, tag `data-v2` et push** :
   * `dvc add data/raw/clients.csv` calcule le nouveau hash MD5 (`3e70f84017525f77a12acd68a8b09d86`).
   * `git diff` montre que seul le fichier pointeur `.dvc` a changé (2 lignes).
   * Commit, tag `data-v2` et `dvc push`.
   > 📸 **Capture :** [`08_etape4_dvc_add_commit_tag_data_v2_push.png`](../screenshots/08_etape4_dvc_add_commit_tag_data_v2_push.png)

---

### Étape 5 : Revenir dans le temps (*Time Travel*) et `dvc diff`

1. **Restauration de la version `data-v1`** :
   ```powershell
   git checkout data-v1
   dvc checkout
   ```
   * Le fichier revient à **5 051 lignes** (5 050 clients + en-tête).
   > 📸 **Capture :** [`09_etape5_time_travel_data_v1.png`](../screenshots/09_etape5_time_travel_data_v1.png)

2. **Retour sur `master` et comparaison avec `dvc diff`** :
   ```powershell
   git checkout master
   dvc checkout
   dvc diff data-v1 data-v2 --show-hash --md
   ```
   * Le fichier repasse à **7 071 lignes**.
   * `dvc diff` affiche précisément la transition entre les hashs :
     `| modified | f80bddd1..3e70f840 | data\raw\clients.csv |`
   > 📸 **Capture :** [`10_etape5_retour_master_et_dvc_diff.png`](../screenshots/10_etape5_retour_master_et_dvc_diff.png)

---

### Étape 6 : Simuler un collègue (*Git Clone* et *DVC Pull*)

1. **Clonage du projet dans un dossier distinct** :
   * Le dépôt Git est cloné.
   * `data/raw/clients.csv` est **absent** (seul le fichier pointeur `clients.csv.dvc` est téléchargé).
2. **Récupération des données brutes avec `dvc pull`** :
   * `dvc pull` télécharge automatiquement la version correspondante depuis le remote `../dvc-storage`.
   * Le fichier de 7 071 lignes apparaît instantanément.
   > 📸 **Capture :** [`11_etape6_simulation_collegue_dvc_pull.png`](../screenshots/11_etape6_simulation_collegue_dvc_pull.png)

---

## 3. Réponses aux Questions de Synthèse

### Question 1 : Pourquoi ne pas commiter directement `clients.csv` dans Git ?
* **Taille et performance du dépôt :** Git enregistre l'historique complet de chaque version de fichier sous forme d'objets compressés dans `.git`. Chaque modification d'un fichier de données volumineux gonfle le dossier `.git`, rendant les opérations quotidiennes (`clone`, `pull`, `push`, `status`) lentes et lourdes.
* **Incompatibilité avec les données binaires ou tabulaires volumineuses :** Git effectue des diffs ligne par ligne optimisés pour le code source (quelques Ko/Mo). Pour des données de plusieurs centaines de Mo ou Go, Git n'est ni adapté, ni scalable.
* **Séparation code vs données :** DVC permet de dissocier le cycle de vie du code (hébergé sur GitHub/GitLab) du stockage des données lourdes (hébergées sur des buckets Cloud S3, GCS, ou serveurs de stockage dédiés).

### Question 2 : Que se passe-t-il si on fait `git checkout data-v1` sans `dvc checkout` ?
* **Désynchronisation entre métadonnées et données réelles :**
  * `git checkout data-v1` modifie uniquement le pointeur texte `clients.csv.dvc` (qui repasse au hash `f80bddd1`).
  * En revanche, le fichier réel `data/raw/clients.csv` présent sur votre disque dur reste physiquement dans son état actuel (version 2 avec 7 070 lignes).
* **Conséquence :** Si vous lancez un entraînement de modèle, vous utiliserez sans le savoir les mauvaises données par rapport au code checkouté. La commande `dvc checkout` est indispensable pour que DVC remplace physiquement le fichier sur disque par celui référencé par le fichier `.dvc`.

### Question 3 : Où DVC stocke-t-il réellement le contenu des fichiers, localement et à distance ?
* **Localement :**
  Dans le cache interne du projet : `.dvc/cache/files/md5/`. Les fichiers y sont découpés et nommés selon leur empreinte MD5 (les 2 premiers caractères forment le sous-dossier, le reste forme le nom de fichier).
* **À distance :**
  Dans le remote configuré (ici dans `../dvc-storage/files/md5/` ; en entreprise sur un bucket Amazon S3, Google Cloud Storage, Azure Blob ou un partage réseau). L'organisation arborescente y est identique à celle du cache local.

### Question 4 : Citez deux remotes DVC gratuits utilisables à l'école ou en entreprise.
1. **Google Drive** : Utilisable gratuitement avec un compte Google via le plugin officiel `dvc-gdrive`.
2. **Dossier local partagé ou NAS d'entreprise** : Un simple dossier partagé sur le réseau local de l'école/entreprise ou accessible via SSH / SFTP (`dvc remote add myremote ssh://user@serveur:/chemin/data`).
*(Autres alternatives valides : **DagsHub** avec son stockage DVC gratuit, ou un serveur de stockage objet open-source **MinIO** auto-hébergé).*

