from __future__ import annotations

import html
import re
from pathlib import Path

import pandas as pd
import streamlit as st

CSV_PATH = Path(__file__).resolve().parent / "data" / "applications.csv"

# Plateformes (menu aligné sur ton suivi type « Plateforme »)
CANAL_OPTIONS = (
    "Direct",
    "LinkedIn",
    "Welcome to the Jungle",
    "Indeed",
    "Cadremploi",
    "SmartRecruiters",
    "Inconnu",
    "Teamtailor",
    "Candidature spontanée (email)",
    "Hellowork",
    "Workday",
    "Autres",
)
# Anciennes valeurs CSV → nouvelles étiquettes
_CANAL_LEGACY = {
    "Jobboard": "Indeed",
    "Réseau": "LinkedIn",
    "Candidature spontanée": "Candidature spontanée (email)",
}
# Option vide pour les lignes non renseignées (valeur CSV "")
CANAL_SELECT_OPTIONS = ("",) + CANAL_OPTIONS


def _normalize_canal_source(raw: object) -> str:
    v = "" if raw is None or (isinstance(raw, float) and pd.isna(raw)) else str(raw).strip()
    if not v:
        return ""
    if v in CANAL_OPTIONS:
        return v
    if v in _CANAL_LEGACY:
        return _CANAL_LEGACY[v]
    return "Autres"


# Couleurs (fond, texte) — proches des pastilles de ton suivi
CANAL_COLORS: dict[str, tuple[str, str]] = {
    "Direct": ("#E65100", "#FFFFFF"),
    "LinkedIn": ("#0A66C2", "#FFFFFF"),
    "Welcome to the Jungle": ("#FFEB3B", "#1a1a1a"),
    "Indeed": ("#42A5F5", "#0D47A1"),
    "Cadremploi": ("#00897B", "#FFFFFF"),
    "SmartRecruiters": ("#BDBDBD", "#212121"),
    "Inconnu": ("#E0E0E0", "#424242"),
    "Teamtailor": ("#CFD8DC", "#263238"),
    "Candidature spontanée (email)": ("#9E9E9E", "#FFFFFF"),
    "Hellowork": ("#6D4C41", "#FFFFFF"),
    "Workday": ("#7E57C2", "#FFFFFF"),
    "Autres": ("#E53935", "#FFFFFF"),
}


def _canal_colors_for_value(val: object) -> tuple[str, str]:
    key = _normalize_canal_source(val)
    if key == "":
        return ("#EEEEEE", "#616161")
    return CANAL_COLORS.get(key, CANAL_COLORS["Autres"])


def _style_canal_column(series: pd.Series) -> list[str]:
    return [
        f"background-color: {bg}; color: {fg}; font-weight: 500; border-radius: 4px;"
        for bg, fg in (_canal_colors_for_value(v) for v in series)
    ]


def _dataframe_with_canal_colors(df: pd.DataFrame):
    """Aperçu : même tableau avec la colonne Plateforme colorée (lecture seule)."""
    if df.empty or "canal_source" not in df.columns:
        return df
    return df.style.apply(_style_canal_column, subset=["canal_source"])


def _platform_legend_html() -> str:
    chips = []
    for name in CANAL_OPTIONS:
        bg, fg = CANAL_COLORS[name]
        chips.append(
            f'<span style="display:inline-block;background:{bg};color:{fg};padding:3px 10px;'
            f"border-radius:999px;margin:3px 4px 3px 0;font-size:12px;white-space:nowrap;"
            f'">{html.escape(name)}</span>'
        )
    chips.append(
        '<span style="display:inline-block;background:#EEEEEE;color:#616161;padding:3px 10px;'
        'border-radius:999px;margin:3px 4px 3px 0;font-size:12px;">(vide)</span>'
    )
    return " ".join(chips)


REQUIRED_COLUMNS = [
    # Colonnes essentielles – seulement candidatures des 60 derniers jours plus loin dans le code
    "company",
    "role",
    "job_description",
    "my_value_props",
    "date_applied",
    "responded",
    "date_replied",
    "follow_up_sent",
    "canal_source",
]


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def _short_excerpt(text: str, max_len: int = 120) -> str:
    t = _normalize_whitespace(text)
    if len(t) <= max_len:
        return t
    return t[: max_len - 1].rstrip() + "…"


def load_applications() -> pd.DataFrame:
    if not CSV_PATH.exists():
        return pd.DataFrame(columns=REQUIRED_COLUMNS)
    df = pd.read_csv(CSV_PATH, dtype=str)
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[REQUIRED_COLUMNS].copy()
    # Types pour l’éditeur
    for c in ("responded", "follow_up_sent"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int).clip(0, 1)
    df["date_applied"] = pd.to_datetime(df["date_applied"], errors="coerce")
    df["date_replied"] = pd.to_datetime(df["date_replied"], errors="coerce")
    df["canal_source"] = df["canal_source"].map(_normalize_canal_source)
    return df


def save_applications(df: pd.DataFrame) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    out["date_applied"] = out["date_applied"].apply(
        lambda x: x.strftime("%Y-%m-%d") if pd.notna(x) else ""
    )
    out["date_replied"] = out["date_replied"].apply(
        lambda x: x.strftime("%Y-%m-%d") if pd.notna(x) else ""
    )
    out.to_csv(CSV_PATH, index=False, encoding="utf-8")


def compute_kpis(df: pd.DataFrame) -> dict:
    n = len(df)
    if n == 0:
        return {
            "response_rate": None,
            "avg_days_to_reply": None,
            "follow_up_rate": None,
            "followup_response_rate": None,
            "apps_per_week": None,
            "n": 0,
        }
    responded = (df["responded"] == 1).sum()
    follow_ups = (df["follow_up_sent"] == 1).sum()
    response_rate = responded / n

    mask = (df["responded"] == 1) & df["date_applied"].notna() & df["date_replied"].notna()
    sub = df.loc[mask]
    if len(sub) == 0:
        avg_days = None
    else:
        delta = (sub["date_replied"] - sub["date_applied"]).dt.days
        avg_days = float(delta.mean())

    fu_mask = df["follow_up_sent"] == 1
    n_fu = int(fu_mask.sum())
    if n_fu == 0:
        followup_response_rate = None
    else:
        followup_response_rate = float(((df["responded"] == 1) & fu_mask).sum() / n_fu)

    dated = df.loc[df["date_applied"].notna()]
    c_dated = len(dated)
    if c_dated == 0:
        apps_per_week = None
    else:
        d_min = dated["date_applied"].min()
        d_max = dated["date_applied"].max()
        span_days = (d_max - d_min).days
        weeks = max(1.0, span_days / 7.0)
        apps_per_week = c_dated / weeks

    return {
        "response_rate": response_rate,
        "avg_days_to_reply": avg_days,
        "follow_up_rate": follow_ups / n,
        "followup_response_rate": followup_response_rate,
        "apps_per_week": apps_per_week,
        "n": n,
    }


def counts_by_canal(df: pd.DataFrame) -> dict[str, int]:
    col = df["canal_source"].map(_normalize_canal_source)
    out = {c: int((col == c).sum()) for c in CANAL_OPTIONS}
    out["(non renseigné)"] = int((col == "").sum())
    return out


def linkedin_invitation(company: str, role: str, job_description: str, value_props: str) -> str:
    jd = _short_excerpt(job_description, 100)
    vp = _short_excerpt(value_props, 80)
    parts = [
        f"Bonjour — je candidate chez {company or 'votre entreprise'} pour le poste « {role or '…'} ».",
    ]
    if jd:
        parts.append(f"Alignement : {jd}")
    if vp:
        parts.append(f"Ce que j’apporte : {vp}")
    parts.append("Seriez-vous ouvert(e) à un court échange ? Merci.")
    text = " ".join(parts)
    text = _normalize_whitespace(text)
    if len(text) > 300:
        text = text[:297].rstrip() + "…"
    return text


def linkedin_followup(company: str, role: str, job_description: str, value_props: str) -> str:
    vp = _short_excerpt(value_props, 100)
    lines = [
        f"Bonjour,",
        f"Je me permets un court rappel concernant ma candidature pour « {role} » chez {company}.",
    ]
    if vp:
        lines.append(f"En résumé : {vp}")
    lines.append(
        "Reste disponible pour échanger selon vos disponibilités. Bonne journée."
    )
    return "\n".join(lines)


def email_followup(company: str, role: str, job_description: str, value_props: str) -> tuple[str, str]:
    subject = f"Relance — candidature {role} | {company}"
    jd = _short_excerpt(job_description, 200)
    vp = _short_excerpt(value_props, 250)
    body_lines = [
        "Bonjour,",
        "",
        f"Je reviens vers vous au sujet de ma candidature pour le poste « {role} » au sein de {company}.",
        "",
    ]
    if jd:
        body_lines.extend(["Rappel du besoin tel que compris :", jd, ""])
    if vp:
        body_lines.extend(["Ce que je peux apporter à l’équipe :", vp, ""])
    body_lines.extend(
        [
            "Je reste à votre disposition pour un entretien ou des précisions complémentaires.",
            "",
            "Cordialement,",
        ]
    )
    body = "\n".join(body_lines)
    return subject, body


def main() -> None:
    st.set_page_config(page_title="Suivi de candidatures", layout="wide")
    st.title("Suivi de candidatures")
    st.caption("Édition locale du CSV — aucune API externe.")

    df = load_applications()

    kpi = compute_kpis(df)
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.metric("Candidatures", kpi["n"])
    with c2:
        rr = kpi["response_rate"]
        st.metric(
            "Taux de réponse",
            f"{rr * 100:.1f} %" if rr is not None else "—",
        )
    with c3:
        ad = kpi["avg_days_to_reply"]
        st.metric(
            "Délai moyen de réponse (jours)",
            f"{ad:.1f}" if ad is not None else "—",
        )
    with c4:
        fr = kpi["follow_up_rate"]
        st.metric(
            "Taux de relance",
            f"{fr * 100:.1f} %" if fr is not None else "—",
        )
    with c5:
        frr = kpi["followup_response_rate"]
        st.metric(
            "Réponse après relance",
            f"{frr * 100:.1f} %" if frr is not None else "—",
            help="Parmi les candidatures avec relance envoyée (follow_up_sent = 1), part ayant reçu une réponse.",
        )
    with c6:
        apw = kpi["apps_per_week"]
        st.metric(
            "Cadence (candidatures / sem.)",
            f"{apw:.2f}" if apw is not None else "—",
            help="Nombre de candidatures avec date valide, divisé par l’écart en semaines entre la première et la dernière date (minimum 1 semaine).",
        )

    st.subheader("Tableau des candidatures")
    st.caption(
        "Colonnes « responded » et « follow_up_sent » : 0 ou 1. Dates au format AAAA-MM-JJ."
    )
    st.markdown(
        "**Légende plateformes** — *le menu déroulant reste neutre ; les couleurs apparaissent dans l’aperçu sous le tableau.*"
    )
    st.markdown(_platform_legend_html(), unsafe_allow_html=True)

    edited = st.data_editor(
        df,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "company": st.column_config.TextColumn("Entreprise"),
            "role": st.column_config.TextColumn("Poste"),
            "job_description": st.column_config.TextColumn("Description du poste"),
            "my_value_props": st.column_config.TextColumn("Mes atouts"),
            "date_applied": st.column_config.DateColumn("Date candidature"),
            "responded": st.column_config.NumberColumn(
                "Réponse reçue (0/1)", min_value=0, max_value=1, step=1
            ),
            "date_replied": st.column_config.DateColumn("Date réponse"),
            "follow_up_sent": st.column_config.NumberColumn(
                "Relance envoyée (0/1)", min_value=0, max_value=1, step=1
            ),
            "canal_source": st.column_config.SelectboxColumn(
                "Plateforme",
                options=list(CANAL_SELECT_OPTIONS),
                required=False,
            ),
        },
        hide_index=True,
        key="applications_editor",
    )

    st.markdown("**Aperçu avec couleurs** (lecture seule — même contenu que ci-dessus)")
    st.dataframe(
        _dataframe_with_canal_colors(edited),
        use_container_width=True,
        hide_index=True,
    )

    if st.button("Enregistrer", type="primary"):
        save_applications(edited)
        st.success("Fichier enregistré : data/applications.csv")
        st.rerun()

    st.divider()
    st.subheader("Générateur de messages")
    st.caption("Basé sur des modèles fixes + vos champs (Company, Role, Job Description, My Value Props).")

    for k, default in (
        ("gen_company", ""),
        ("gen_role", ""),
        ("gen_jd", ""),
        ("gen_vp", ""),
    ):
        if k not in st.session_state:
            st.session_state[k] = default

    options = ["Saisie manuelle"] + [
        f"{row['company']} — {row['role']}"
        for _, row in edited.iterrows()
        if str(row.get("company", "")).strip() or str(row.get("role", "")).strip()
    ]
    pick = st.selectbox("Choisir une ligne du tableau", options)
    if st.button("Charger cette ligne dans le formulaire") and pick != "Saisie manuelle":
        idx = options.index(pick) - 1
        row = edited.iloc[idx]
        st.session_state.gen_company = str(row.get("company", "") or "")
        st.session_state.gen_role = str(row.get("role", "") or "")
        st.session_state.gen_jd = str(row.get("job_description", "") or "")
        st.session_state.gen_vp = str(row.get("my_value_props", "") or "")
        st.rerun()

    col_a, col_b = st.columns(2)
    with col_a:
        company = st.text_input("Entreprise (Company)", key="gen_company")
        role = st.text_input("Poste (Role)", key="gen_role")
    with col_b:
        job_description = st.text_area(
            "Description du poste (Job Description)",
            key="gen_jd",
            height=120,
        )
        value_props = st.text_area(
            "Mes atouts (My Value Props)",
            key="gen_vp",
            height=120,
        )

    if st.button("Générer les messages"):
        st.session_state["msgs_inv"] = linkedin_invitation(
            company, role, job_description, value_props
        )
        st.session_state["msgs_li"] = linkedin_followup(
            company, role, job_description, value_props
        )
        subj, body = email_followup(company, role, job_description, value_props)
        st.session_state["msgs_email_subj"] = subj
        st.session_state["msgs_email_body"] = body

    if "msgs_inv" in st.session_state:
        inv = st.session_state["msgs_inv"]
        st.markdown("**Note d’invitation LinkedIn** (≤ 300 caractères)")
        st.code(inv, language=None)
        st.caption(f"Longueur : {len(inv)} caractères")

        st.markdown("**Message LinkedIn de relance**")
        st.code(st.session_state["msgs_li"], language=None)

        st.markdown("**E-mail de relance — objet**")
        st.code(st.session_state["msgs_email_subj"], language=None)
        st.markdown("**E-mail de relance — corps**")
        st.code(st.session_state["msgs_email_body"], language=None)

    st.divider()
    st.subheader("Répartition par plateforme")
    cc = counts_by_canal(edited)
    cols = st.columns(len(cc))
    for i, (label, n) in enumerate(cc.items()):
        with cols[i]:
            st.metric(label, n)


if __name__ == "__main__":
    main()
