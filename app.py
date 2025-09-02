
import streamlit as st
import pandas as pd

@st.cache_data
def load_data():
    return pd.read_excel("BWL_Modulliste_THU_korrekt_nach_Studienverlaufsplan.xlsx")

df = load_data()

pflicht_df = df[df["Typ"] == "Pflicht"].copy()
geb_wahl_df = df[df["Typ"] == "Gebundene Wahl"].copy()
frei_wahl_df = df[df["Typ"] == "Frei wählbar"].copy()
schwerpunkt_df = df[df["Typ"] == "Schwerpunkt"].copy()

for d in [pflicht_df, geb_wahl_df, frei_wahl_df, schwerpunkt_df, df]:
    d["Modulname_clean"] = d["Modulname"].str.strip().str.lower()

st.title("📅 Studienverlaufsplaner (BWL, THU)")

# Pflichtmodule nach Semester mit korrektem Label
st.subheader("✅ Bereits absolvierte Pflichtmodule")
completed_plicht = []
for pflicht_semester in range(1, 8):
    sem_df = pflicht_df[pflicht_df[f"Pflicht_in_{pflicht_semester}"] == "X"].copy()
    if not sem_df.empty:
        with st.expander(f"{pflicht_semester}. Semester"):
            for _, row in sem_df.iterrows():
                modul_label = row["Modulname"]
                if st.checkbox(modul_label, key=f"pflicht_{pflicht_semester}_{modul_label}"):
                    completed_plicht.append(modul_label)

# Schwerpunktwahl
st.subheader("🎯 Schwerpunkt wählen")
schwerpunkte = sorted(schwerpunkt_df["Schwerpunkt"].dropna().unique())
selected_schwerpunkt = st.selectbox("Schwerpunkt:", schwerpunkte)
sp_df = schwerpunkt_df[schwerpunkt_df["Schwerpunkt"] == selected_schwerpunkt]

st.markdown("**Wähle Schwerpunktfächer (5 aus 7):**")
selected_sp_modules = []
completed_sp_modules = []
for modul in sp_df["Modulname"]:
    col1, col2 = st.columns([3, 2])
    with col1:
        if st.checkbox(f"{modul} – wird belegt", key=f"sp_wird_{modul}"):
            selected_sp_modules.append(modul)
    with col2:
        if st.checkbox("bereits belegt", key=f"sp_done_{modul}"):
            completed_sp_modules.append(modul)

# Gebundene Wahl
st.subheader("📘 Gebundene Wahlfächer")
selected_geb_modules = []
completed_geb_modules = []
for modul in geb_wahl_df["Modulname"]:
    col1, col2 = st.columns([3, 2])
    with col1:
        if st.checkbox(f"{modul} – wird belegt", key=f"wahl_wird_{modul}"):
            selected_geb_modules.append(modul)
    with col2:
        if st.checkbox("bereits belegt", key=f"wahl_done_{modul}"):
            completed_geb_modules.append(modul)

# Namensbereinigung
def clean(lst):
    return [m.strip().lower() for m in lst]

completed_clean = clean(completed_plicht)
completed_sp_clean = clean(completed_sp_modules + completed_sp_modules)
completed_geb_clean = clean(completed_geb_modules)

pflicht_df["Modulname_clean"] = pflicht_df["Modulname"].str.strip().str.lower()
sp_df["Modulname_clean"] = sp_df["Modulname"].str.strip().str.lower()
geb_wahl_df["Modulname_clean"] = geb_wahl_df["Modulname"].str.strip().str.lower()

pflicht_done_df = pflicht_df[pflicht_df["Modulname_clean"].isin(completed_clean)]
sp_done_df = sp_df[sp_df["Modulname_clean"].isin(completed_sp_clean)]
geb_done_df = geb_wahl_df[geb_wahl_df["Modulname_clean"].isin(completed_geb_clean)]

ects_pflicht = int(pflicht_done_df["ECTS"].sum())
ects_sp = int(sp_done_df["ECTS"].sum())
ects_geb = int(geb_done_df["ECTS"].sum())
ects_total = ects_pflicht + ects_sp + ects_geb

st.subheader("📊 Erbrachte ECTS")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Pflicht", ects_pflicht)
col2.metric("Schwerpunkt", ects_sp)
col3.metric("Geb. Wahl", ects_geb)
col4.metric("Gesamt", ects_total)

# Startsemester wählen
st.subheader("🗓️ Nächstes Semester")
next_turnus = st.selectbox("Wähle den Turnus:", ["Sommersemester", "Wintersemester"])

if st.button("🚀 Studienverlauf planen"):
    if len(selected_sp_modules) != 5:
        st.error("Bitte wähle genau 5 Schwerpunktmodule.")
    elif len(selected_geb_modules) != 2:
        st.error("Bitte wähle genau 2 gebundene Wahlfächer.")
    else:
        offene_plicht = pflicht_df[~pflicht_df["Modulname_clean"].isin(completed_clean)]
        sp_selected = sp_df[sp_df["Modulname"].isin(selected_sp_modules)]
        geb_selected = geb_wahl_df[geb_wahl_df["Modulname"].isin(selected_geb_modules)]
        modulpool = pd.concat([offene_plicht, sp_selected, geb_selected, frei_wahl_df])

        def prioritaet(row):
            for i in range(1, 8):
                if row.get(f"Pflicht_in_{i}") == "X":
                    return i * 2 - 1
                if row.get(f"Empfohlen_in_{i}") == "X":
                    return i * 2
            return 99

        modulpool["Prioritaet"] = modulpool.apply(prioritaet, axis=1)
        turnus = next_turnus
        geplantes_semester = 1
        plan = []
        pool = modulpool.copy()

        pflicht_1_2_clean = pflicht_df[
            (pflicht_df["Pflicht_in_1"] == "X") | (pflicht_df["Pflicht_in_2"] == "X")
        ]["Modulname_clean"].tolist()

        belegte_modulnamen_clean = completed_clean + completed_sp_clean + completed_geb_clean

        while not pool.empty and geplantes_semester <= 15:
            sem_plan = []
            sem_ects = 0
            sp_count = 0

            angebotene = pool[
                pool["Turnus"].str.lower().str.contains(turnus.lower()) |
                pool["Turnus"].str.lower().str.contains("sommer- und wintersemester")
            ].sort_values(by="Prioritaet")

            bereits_eingeplant = belegte_modulnamen_clean.copy()
            praxis_erlaubt = all(mod in bereits_eingeplant for mod in pflicht_1_2_clean)

            praxisnamen = ["praxisprojekt", "praxissemesterarbeit"]
            angebotene["Modulname_clean"] = angebotene["Modulname"].str.strip().str.lower()
            praxis_kandidaten = angebotene[angebotene["Modulname_clean"].isin(praxisnamen)]

            if praxis_erlaubt and set(praxis_kandidaten["Modulname_clean"]) == set(praxisnamen) and sem_ects == 0 and geplantes_semester >= 5:
                sem_plan = praxis_kandidaten.to_dict("records")
                sem_ects = 30
                pool = pool[~pool["Modulname"].isin(praxis_kandidaten["Modulname"])]
                belegte_modulnamen_clean.extend(praxisnamen)
            else:
                for _, row in angebotene.iterrows():
                    name = row["Modulname"].strip()
                    name_clean = name.lower()
                    typ = row["Typ"]
                    ects = row["ECTS"]

                    if name_clean in praxisnamen:
                        continue
                    if sem_ects + ects > 30:
                        continue
                    if typ == "Schwerpunkt" and sp_count >= 2:
                        continue

                    sem_plan.append(row)
                    sem_ects += ects
                    if typ == "Schwerpunkt":
                        sp_count += 1
                    belegte_modulnamen_clean.append(name_clean)

                geplante_namen = [r["Modulname"] if isinstance(r, pd.Series) else r["Modulname"] for r in sem_plan]
                pool = pool[~pool["Modulname"].isin(geplante_namen)]

            if sem_plan:
                df_sem = pd.DataFrame(sem_plan)
                plan.append({
                    "Semester": f"{geplantes_semester}. ({turnus})",
                    "Module": df_sem[["Modulname", "Typ", "ECTS"]].values.tolist(),
                    "Summe ECTS": df_sem["ECTS"].sum()
                })

            turnus = "Wintersemester" if turnus == "Sommersemester" else "Sommersemester"
            geplantes_semester += 1

        st.subheader("📚 Geplanter Studienverlauf")
        for sem in plan:
            st.markdown(f"### {sem['Semester']} – {sem['Summe ECTS']} ECTS")
            df_mod = pd.DataFrame(sem["Module"], columns=["Modul", "Typ", "ECTS"])
            st.dataframe(df_mod, use_container_width=True)

        # 📄 PDF-Export
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet

        def export_plan_to_pdf(plan, filename="Studienverlauf.pdf"):
            doc = SimpleDocTemplate(filename, pagesize=A4)
            styles = getSampleStyleSheet()
            elements = []
            elements.append(Paragraph("Geplanter Studienverlauf", styles["Title"]))
            elements.append(Spacer(1, 12))
            for sem in plan:
                elements.append(Paragraph(f"{sem['Semester']} – {sem['Summe ECTS']} ECTS", styles["Heading2"]))
                data = [["Modul", "Typ", "ECTS"]] + sem["Module"]
                table = Table(data, colWidths=[250, 100, 50])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ]))
                elements.append(table)
                elements.append(Spacer(1, 12))
            doc.build(elements)
            return filename

        pdf_path = "Studienverlauf.pdf"
        export_plan_to_pdf(plan, pdf_path)
        with open(pdf_path, "rb") as pdf_file:
            st.download_button("📄 Studienverlauf als PDF herunterladen", pdf_file, file_name=pdf_path)
