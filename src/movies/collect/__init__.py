"""Collecteurs, un module par source (contrat C2).

Chaque collecteur :
    - renvoie un DataFrame BRUT (pas de nettoyage) ;
    - pour les API : contient une colonne `imdb_id` au format canonique (C1) ;
    - est enregistré avec `movies.io.save_raw(df, "<source>")`.

Lancer sur les 20 films de test d'abord : `read_id_list(config.SAMPLE / "imdb_ids_test20.txt")`.
"""

from __future__ import annotations

from pathlib import Path

from movies.ids import normalize_imdb_id


def read_id_list(path: Path) -> list[str]:
    """Lit une liste d'identifiants IMDb (un par ligne, # = commentaire)."""
    ids: list[str] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line and (imdb_id := normalize_imdb_id(line)):
            ids.append(imdb_id)
    return ids
