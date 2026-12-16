"""P3 — Bilan de la collecte TMDB (lecture seule : ne modifie aucun fichier).

Sert à remplir data/raw/tmdb/SOURCE.md (« Problèmes connus ») et à préparer
les règles de nettoyage. Ne nettoie rien.

Usage :
    python -m movies.collect.tmdb_audit
"""

from __future__ import annotations

import pandas as pd

from movies.collect import tmdb
from movies.schema import MISSING_TOKENS
from movies.target import compute_class, compute_roi

SMALL_AMOUNT = 1_000  # en dessous de 1 000 $, un budget ou des recettes sont suspects


def pct(part: int, total: int) -> str:
    return f"{part} ({100 * part / total:.1f} %)" if total else "0"


def audit(df: pd.DataFrame) -> None:
    n = len(df)
    has_budget = df["budget"] > 0
    has_revenue = df["revenue"] > 0
    both = has_budget & has_revenue
    discovered = df["origin"] == "discover"

    print("=== 1. Volume ===")
    print("lignes :", n, "| via /discover :", int(discovered.sum()), "| via /find :", int((~discovered).sum()))
    print("recettes > 0 :", pct(int(has_revenue.sum()), n))
    print("budget > 0   :", pct(int(has_budget.sum()), n))
    print("les deux > 0 :", pct(int(both.sum()), n), "-> `class` calculable")
    decade = (df["discover_year"] // 10 * 10).astype("Int64")
    by_decade = pd.DataFrame({"films": decade.value_counts(),
                              "budget_et_recettes": decade[both].value_counts()}).sort_index()
    by_decade["%"] = (100 * by_decade["budget_et_recettes"] / by_decade["films"]).round(1)
    print(by_decade.to_string())

    print("\n=== 2. Clé imdb_id ===")
    print("imdb_id manquant :", pct(int(df["imdb_id"].isna().sum()), n))
    print("  dont avec budget et recettes :", int((df["imdb_id"].isna() & both).sum()))
    dup = df["imdb_id"].notna() & df["imdb_id"].duplicated(keep=False)
    print("lignes dont l'imdb_id est partagé par une autre fiche :", int(dup.sum()))
    if dup.any():
        print(df.loc[dup, ["imdb_id", "id", "title", "release_date", "budget", "revenue"]]
              .sort_values("imdb_id").head(10).to_string(index=False))
    print("id TMDB en double :", int(df["id"].duplicated().sum()))

    print("\n=== 3. Montants ===")
    small_b = has_budget & (df["budget"] < SMALL_AMOUNT)
    small_r = has_revenue & (df["revenue"] < SMALL_AMOUNT)
    print(f"budget entre 1 et {SMALL_AMOUNT - 1} $ :", int(small_b.sum()),
          f"| recettes entre 1 et {SMALL_AMOUNT - 1} $ :", int(small_r.sum()))
    print("recettes > 0 mais budget = 0 :", int((has_revenue & ~has_budget).sum()))
    roi = compute_roi(df["revenue"], df["budget"])
    print("ROI (films avec les deux) :")
    print(roi.describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).round(3).to_string())
    print("ROI > 100 :", int((roi > 100).sum()), "| ROI < 0,01 :", int((roi < 0.01).sum()))
    print("exemples de ROI > 1000 :")
    print(df.loc[roi > 1000, ["imdb_id", "title", "original_language", "budget", "revenue"]]
          .head(8).to_string(index=False))
    big = df["budget"] > 400_000_000
    print("budgets > 400 M$ :", int(big.sum()))
    print(df.loc[big, ["imdb_id", "title", "original_language", "budget", "revenue"]]
          .head(10).to_string(index=False))
    english = df["original_language"] == "en"
    print("films avec les deux montants : en anglais", pct(int((both & english).sum()), int(both.sum())))
    print("ROI médian : anglais", round(roi[english].median(), 2), "| autres langues", round(roi[~english].median(), 2))

    print("\n=== 4. Aperçu de `class` (movies.target, seuil du contrat) ===")
    labels = compute_class(df["revenue"], df["budget"])
    print(labels.value_counts(dropna=False).rename({1: "succès (1)", 0: "échec (0)"}).to_string())
    print("taux de succès par décennie :")
    print((labels.groupby(decade).mean() * 100).round(1).to_string())

    print("\n=== 5. Dates ===")
    date = pd.to_datetime(df["release_date"], errors="coerce")
    print("release_date vide ou illisible :", int(date.isna().sum()))
    mismatch = discovered & date.notna() & (date.dt.year != df["discover_year"])
    print("année de release_date différente de l'année /discover :", int(mismatch.sum()))
    print("statut :", df["status"].value_counts(dropna=False).to_dict())
    recent = df["discover_year"] >= 2024
    print("recettes médianes (films avec recettes) : 2015-2019",
          f"{df.loc[has_revenue & df['discover_year'].between(2015, 2019), 'revenue'].median():,.0f}",
          "| 2024-2025", f"{df.loc[has_revenue & recent, 'revenue'].median():,.0f}")

    print("\n=== 6. Autres champs ===")
    for col in ("genres", "directors", "production_companies", "production_countries", "keywords"):
        print(f"{col} = [] (liste vide) :", int((df[col] == "[]").sum()))
    runtime = df["runtime"]
    print("runtime = 0 :", int((runtime == 0).sum()), "| < 40 min :", int(runtime.between(1, 39).sum()),
          "| > 240 min :", int((runtime > 240).sum()))
    print("adult = True :", int((df["adult"] == True).sum()))  # noqa: E712
    tokens = {t.lower() for t in MISSING_TOKENS if t}
    risky = df["title"].astype(str).str.strip().str.lower().isin(tokens)
    print("titres lus comme « manquants » par io.read_csv (ex. « None ») :", int(risky.sum()))
    if risky.any():
        print(df.loc[risky, ["imdb_id", "title", "release_date"]].to_string(index=False))


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    audit(tmdb.build_table(tmdb.FULL_DIR / "movies.jsonl"))
