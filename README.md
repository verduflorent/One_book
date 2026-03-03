# Books to Scrape - Script Python

## Description

Ce projet consiste à développer un script Python permettant de scraper le site :

https://books.toscrape.com/

Le script extrait les données des livres et les enregistre dans des fichiers CSV.  
Il télécharge également les images associées aux livres.

---

## Fonctionnalités

Le script permet de :

- Extraire les données de tous les livres
- Extraire les données par catégorie
- Gérer la pagination automatiquement
- Sauvegarder les données au format CSV
- Télécharger les images des livres
- Organiser les fichiers dans des dossiers dédiés

---

## Structure du projet

One_book/
│
├── src/
│ └── main.py
│
├── output/
│ ├── csv/
│ └── images/
│
├── requirements.txt
└── README.md
---

## Installation

1. Créer un environnement virtuel :
python - m venv env

2. Activer l’environnement :

Windows :
env\Scripts\activate

Mac/Linux :
source env/bin/activate

3. Installer les dependances:
pip install -r requirements.txt

---

## Utilisation

Depuis le dossier `src` :

### Mode par défaut (un CSV par catégorie)

python main.py

ou

python main.py per_category

---

## Données extraites

Pour chaque livre :

- URL
- UPC
- Titre
- Prix TTC
- Prix HT
- Disponibilité
- Description
- Catégorie
- Note
- URL de l’image

Les images sont enregistrées dans :

output/images/<nom_de_la_categorie>

---

## Remarques

- Le script supprime les anciens fichiers CSV avant réécriture.
- L’encodage utilisé est `utf-8-sig` pour compatibilité avec les tableurs.
