# 🧾 Carnet de Traçabilité

Appli Streamlit pour suivre la traçabilité des matières premières d'une activité
traiteur : une commande contient plusieurs fiches "matière première", chacune
avec une photo de l'étiquette, le fournisseur, le n° de lot, la DLC/DDM, la
quantité reçue et la date de réception. Un tampon coloré (vert / orange / rouge)
indique en un coup d'œil si la DLC est dépassée ou proche.

## ⚠️ Important : persistance des données

Cette appli stocke ses données dans un fichier SQLite (`data/tracabilite.db`)
et les photos dans `data/photos/`, **sur le disque du serveur qui exécute
l'appli**. Ce dossier `data/` est volontairement exclu du dépôt Git
(`.gitignore`) : le code est versionné sur GitHub, mais **pas les données**.

Sur un hébergement gratuit comme **Streamlit Community Cloud**, le système de
fichiers n'est **pas garanti persistant** : un redéploiement, une mise à jour
du code, ou une longue période d'inactivité (l'appli se met en veille et
redémarre) peuvent réinitialiser le disque et donc **effacer les commandes et
les photos enregistrées**.

Comme ces données peuvent constituer un justificatif réglementaire (HACCP),
deux précautions sont intégrées :

1. **Sauvegarde manuelle** : dans la barre latérale, le bouton *"Télécharger
   une sauvegarde (.zip)"* exporte la base et toutes les photos. À faire
   régulièrement (par ex. en fin de service).
2. **Restauration** : le même panneau permet de réimporter un fichier de
   sauvegarde `.zip` pour repartir d'un état antérieur.

**Pour un usage professionnel fiable sur la durée**, il est recommandé de :
- héberger l'appli sur un serveur avec **disque persistant** (VPS, Docker
  avec volume monté, Raspberry Pi au local, etc.), plutôt que sur le tier
  gratuit de Streamlit Community Cloud, **ou**
- faire évoluer le stockage vers une base externe persistante (Supabase,
  Google Sheets, PostgreSQL managé, etc.) — le code est structuré autour de
  fonctions `get_conn()` / requêtes SQL isolées pour faciliter cette
  migration plus tard.

## Lancer en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

L'appli s'ouvre sur `http://localhost:8501`. Le dossier `data/` est créé
automatiquement au premier lancement.

## Déployer sur Streamlit Community Cloud (gratuit)

1. Créez un dépôt GitHub et poussez-y ce dossier (le `.gitignore` empêche
   d'y envoyer `data/`, c'est normal).
2. Allez sur [share.streamlit.io](https://share.streamlit.io), connectez
   votre compte GitHub.
3. Cliquez sur **"New app"**, sélectionnez le dépôt, la branche, et indiquez
   `app.py` comme fichier principal.
4. Déployez. L'appli est accessible via une URL publique
   `https://<nom-app>.streamlit.app`.
5. Partagez cette URL avec votre équipe — toutes les personnes qui l'ouvrent
   voient et modifient les mêmes données (pas d'authentification intégrée).

N'oubliez pas le point ci-dessus sur la persistance : téléchargez une
sauvegarde régulièrement depuis la barre latérale.

## Structure du projet

```
tracabilite-streamlit/
├── app.py                  # application Streamlit (une seule page)
├── requirements.txt
├── .streamlit/
│   └── config.toml         # thème (couleurs)
├── .gitignore               # exclut data/ du dépôt
└── data/                    # créé au runtime : base SQLite + photos
```

## Fonctionnalités

- Liste des commandes, création / suppression
- Pour chaque commande : liste des matières premières avec photo d'étiquette
  (prise via l'appareil photo du navigateur, ou import d'une image existante)
- Champs : fournisseur, n° de lot, DLC/DDM, quantité reçue, date de réception
- Tampon de statut automatique selon la DLC : **OK** (vert), **à contrôler**
  (orange, ≤ 3 jours), **périmé** (rouge)
- Sauvegarde / restauration manuelle des données (zip)
- Données partagées entre tous les utilisateurs de l'appli (pas de compte
  individuel)

## Pistes d'amélioration

- Export PDF/Excel de l'historique pour les contrôles sanitaires
- Champ "réceptionné par" pour tracer qui a validé la livraison
- Recherche par fournisseur / numéro de lot
- Authentification simple par équipe (ex. mot de passe partagé via
  `st.secrets`)
- Migration vers une base de données externe persistante
