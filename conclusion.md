# Synthèse de Réalisation & Bilan DataOps — TP 3
**Projet :** Prédiction du Churn Télécom  
**Supervision :** Mme Hayat  
**Étudiant :** Yassine  

---

## 1. Ce qu'on a fait concrètement (Les Réalisations)

1. **Initialisation du projet & Git :**  
   Création du projet `churn-mlops`, mise en place de l'environnement virtuel (`.venv`) et exclusion stricte des fichiers temporaires via `.gitignore`.
2. **Versionnement de la V1 des données (`data-v1`) :**  
   Génération de 5 000 clients synthétiques (`clients.csv`). Initialisation de DVC (`dvc init`), mise sous suivi du CSV (`dvc add`) et création du tag Git `data-v1`. Git ne conserve que le pointeur léger `clients.csv.dvc` (118 octets).
3. **Stockage distant (*Remote*) :**  
   Configuration d'un dossier distant local (`../dvc-storage`) simulant un bucket Cloud (S3/GCS) et envoi des données physiques avec `dvc push`.
4. **Gestion de l'évolution des données (`data-v2`) :**  
   Nouvelle extraction de 7 000 clients. DVC a recalculé le nouveau hash MD5 (`3e70f840`), Git a enregistré le tag `data-v2`, et `dvc push` a synchronisé la nouvelle version sur le remote sans jamais alourdir le dépôt Git.
5. **Preuve de reproductibilité (*Time Travel*) :**  
   Restauration instantanée de la V1 (5 051 lignes) via `git checkout data-v1` + `dvc checkout`, puis retour sur `master` (7 071 lignes). Comparaison précise des deux versions grâce à `dvc diff`.
6. **Simulation du travail collaboratif :**  
   Clonage du projet dans un dossier externe `collegue`. Constat que le fichier lourd `clients.csv` est absent du clone Git, puis récupération transparente et immédiate des données via `dvc pull`.

---

## 2. Ce qu'on a retenu (Vision DataOps & Bonnes Pratiques)

* **Découplage strict Code vs Données :**  
  Git gère la logique (code source et fichiers pointeurs `.dvc`), tandis que DVC gère les volumes de données lourds.
* **Intégrité et Déduplication :**  
  Chaque version de données est identifiée par son empreinte cryptographique **MD5**. Cela empêche toute corruption silencieuse et évite de stocker des doublons.
* **Reproductibilité scientifique absolue :**  
  En Data Science/MLOps, un code sans ses données d'entraînement exactes ne garantit aucune reproductibilité. DVC permet de « voyager dans le temps » pour réentraîner ou déboguer un modèle dans son contexte d'origine exact.
* **Collaboration fluide et légère :**  
  Les dépôts Git restent légers (quelques Ko) et rapides à cloner. Les collaborateurs ne téléchargent que les données nécessaires via `dvc pull`.
* **Règle réflexe :**  
  Toujours faire suivre un `git checkout <tag_donnees>` d'un `dvc checkout`, sous peine de travailler avec un code en V1 mais des données en V2 (désynchronisation silencieuse).

---

## 3. Pitch oral pour Mme Hayat (1 minute de présentation)

> *"Bonjour Mme Hayat,*  
>  
> *Dans ce TP 3, nous avons mis en place le premier pilier du DataOps : **le versionnement conjoint du code et des données avec Git et DVC** sur notre projet de prédiction du churn télécom.*  
>  
> *Concrètement, nous avons généré deux versions successives de nos données (5 000 puis 7 000 clients). Au lieu de commiter les fichiers CSV lourds dans Git — ce qui alourdirait le dépôt — nous les avons confiés à DVC. Git ne stocke que des fichiers pointeurs de quelques octets contenant les empreintes MD5 des données, pendant que les vraies données sont poussées sur un stockage distant avec `dvc push`.*  
>  
> *Nous avons ensuite validé deux points fondamentaux :*  
> 1. *La **reproductibilité** : grâce à `git checkout` et `dvc checkout`, nous avons restauré à la ligne près notre jeu de données V1, puis comparé les versions avec `dvc diff`.*  
> 2. *La **collaboration** : nous avons simulé un collègue qui clone le projet sans les données, et qui les récupère instantanément grâce à `dvc pull`.*  
>  
> *Ce que nous avons retenu en DataOps, c'est que la traçabilité des données est aussi critique que celle du code pour garantir l'auditabilité et la fiabilité des modèles de Machine Learning."*
