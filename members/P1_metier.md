# P1 — Compréhension du métier · Source : Kaggle

**Rôle** : cadrer le sujet, définir `class`, tenir le dépôt et le planning, assembler le rapport.
**Branche** : `p1-metier` · **Notebook** : [notebooks/01_business_understanding.ipynb](../notebooks/01_business_understanding.ipynb)

## À faire

- [x] **Samedi, avant la collecte** : valider la clé commune et le schéma ([CONTRACTS.md](../CONTRACTS.md) C1, C3)
- [x] **Samedi** : décider de `class` avec P2, selon les colonnes disponibles (C4) ; mettre à jour `SUCCESS_ROI_THRESHOLD` dans [src/movies/schema.py](../src/movies/schema.py) si besoin
- [x] Collecter 1 à 2 datasets Kaggle bruts dans `data/raw/kaggle/` (ex. *The Movies Dataset* — `movies_metadata.csv` contient `imdb_id`, `budget`, `revenue`)
- [x] Remplir la fiche [data/raw/kaggle/SOURCE.md](../data/raw/kaggle/SOURCE.md) et déclarer la colonne clé dans `KEY_COLUMNS`
- [x] Lister les colonnes à exclure au livrable 2 (fuite de données) : vérifier `LEAKAGE_COLUMNS`
- [ ] Créer le dépôt GitHub partagé, inviter l'équipe, suivre le [PLAN.md](../PLAN.md)
- [x] Rédiger l'introduction et la définition du succès
- [ ] Rédiger la conclusion (mercredi, après réception des sections)
- [ ] Assembler le rapport final à partir des sections (mercredi)

## Ce qu'on rend

| Livrable | Fichier | Échéance |
| --- | --- | --- |
| Datasets Kaggle bruts + fiche | `data/raw/kaggle/` | dim 13, 22h |
| Définition de `class` | `CONTRACTS.md` C4 + `schema.py` | sam 12 |
| Introduction, définition du succès | `reports/rapport/00_introduction.md` | mar 15 |
| Conclusion | `reports/rapport/05_conclusion.md` | mer 16 |
| Rapport final assemblé | `reports/rapport_livrable1.pdf` | mer 16 / jeu 17 |

## Dépendances

- **Débloque tout le monde** : la clé commune doit être fixée avant que les autres collectent.
- Décide de `class` **avec P2**.
- Reçoit les sections de P2–P5 mercredi.
