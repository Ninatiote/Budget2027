import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Mon budget", page_icon="🤎", layout="wide")
MOIS = "Janvier Février Mars Avril Mai Juin Juillet Août Septembre Octobre Novembre Décembre".split()
CATS = ["Courses", "Transport et voiture", "Restaurants", "Shopping beauté santé",
        "Envois aux proches", "Retraits et autres", "École"]
# Aucun montant ici : le dépôt GitHub ne doit contenir aucune donnée personnelle.
POSTES = {"Revenus": ["Salaire", "Bourses"], "Crédits": ["Prêt"],
          "Charges fixes": ["Téléphone", "Assurances", "Abonnements", "Transport"],
          "Dépenses variables": CATS, "Épargne": ["DAT", "Épargne à virer"]}

def vide():
    mois = {n: [{"Poste": p, "Prévu": 0.0, "Réel": 0.0} for p in l] for n, l in POSTES.items()}
    mois["Journal"] = []
    mois["Soldes"] = [{"Compte": c, "Montant": 0.0} for c in ["Compte courant", "Livret", "DAT", "Autre"]]
    return mois

ss = st.session_state
if "cur" not in ss:
    ss.cur = {m: vide() for m in MOIS}
    ss.base, ss.v, ss.mois = json.loads(json.dumps(ss.cur)), 0, MOIS[0]

def recharger():
    ss.base = json.loads(json.dumps(ss.cur))
    ss.v += 1

with st.sidebar:
    st.header("Mes données")
    f = st.file_uploader("Ouvrir ma sauvegarde", type="json")
    if f and st.button("Charger ce fichier"):
        try:
            d = json.load(f)
            ss.cur = {m: {**vide(), **d.get(m, {})} for m in MOIS}
            recharger()
        except (ValueError, AttributeError, TypeError):
            st.error("Ce fichier n'est pas une sauvegarde de budget.")
    zone = st.empty()

st.title("🤎 Mon budget 2027")
m = st.selectbox("Mois", MOIS)
if m != ss.mois:
    ss.mois = m
    recharger()

def table(nom, colonnes, config=None):
    df = pd.DataFrame(ss.base[m][nom], columns=colonnes)
    for c in colonnes:
        if c in ("Prévu", "Réel", "Montant"):
            df[c] = df[c].astype(float)
        else:
            df[c] = df[c].astype("object")
    out = st.data_editor(df, num_rows="dynamic", hide_index=True, width="stretch",
                         column_config=config, key=f"{nom}-{ss.v}")
    ss.cur[m][nom] = out.astype("object").where(out.notna(), None).to_dict("records")
    return out

bilan = st.container()
st.subheader("Mes dépenses du mois")
j = table("Journal", ["Date", "Quoi", "Catégorie", "Montant"], {
    "Date": st.column_config.TextColumn(help="Exemple : 05/01"),
    "Catégorie": st.column_config.SelectboxColumn(options=CATS),
    "Montant": st.column_config.NumberColumn(min_value=0.0, format="%.2f €")})
par_cat = j.groupby("Catégorie")["Montant"].sum()
st.write(f"**Total dépensé : {j['Montant'].sum():.2f} €**")

tot = {}
gauche, droite = st.columns(2)
for i, nom in enumerate(POSTES):
    with gauche if i % 2 == 0 else droite:
        st.subheader(nom)
        t = table(nom, ["Poste", "Prévu", "Réel"])
        reel = t["Réel"].fillna(0).sum()
        if nom == "Dépenses variables":
            reel = j["Montant"].sum()
            st.caption("Le réel vient de la liste des dépenses.")
            st.dataframe(par_cat.rename("Dépensé (€)"))
        tot[nom] = (t["Prévu"].fillna(0).sum(), reel)
        st.write(f"**Total prévu : {tot[nom][0]:.2f} €, total réel : {reel:.2f} €**")
with droite:
    st.subheader("Mes soldes")
    s = table("Soldes", ["Compte", "Montant"])
    st.write(f"**Total : {s['Montant'].sum():.2f} €**")

with bilan:
    for col, k, titre in zip(st.columns(2), (0, 1), ("Prévu", "Réel")):
        reste = tot["Revenus"][k] - sum(v[k] for n, v in tot.items() if n != "Revenus")
        col.metric(f"Reste à vivre ({titre.lower()})", f"{reste:.2f} €")

zone.download_button("Sauvegarder mes données", json.dumps(ss.cur, ensure_ascii=False),
                     "mes_donnees.json", "application/json", on_click="ignore")
