🔗 Démo live : https://jobcrm.streamlit.app/

# Suivi de candidatures (Streamlit)

Petit tableau de bord local pour suivre vos candidatures, calculer quelques indicateurs et générer des messages de relance à partir de modèles (sans API externe).

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Lancement

```bash
streamlit run app.py
```

## Fichier de données

Les candidatures sont stockées dans `data/applications.csv`. Colonnes attendues :

| Colonne | Description |
|---------|-------------|
| `company` | Entreprise |
| `role` | Intitulé du poste |
| `job_description` | Description du poste |
| `my_value_props` | Vos atouts / proposition de valeur |
| `date_applied` | Date de candidature (AAAA-MM-JJ) |
| `responded` | 1 si réponse reçue, 0 sinon |
| `date_replied` | Date de la première réponse (vide si aucune) |
| `follow_up_sent` | 1 si une relance a été envoyée, 0 sinon |

Modifiez le tableau dans l’interface puis cliquez sur **Enregistrer** pour écrire le CSV.

## Indicateurs

- **Taux de réponse** : part des candidatures avec au moins une réponse.
- **Délai moyen de réponse** : moyenne des jours entre candidature et première réponse (lignes avec réponse).
- **Taux de relance** : part des candidatures pour lesquelles une relance a été indiquée comme envoyée.
