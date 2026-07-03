"""
Carnet de Traçabilité — appli Streamlit pour le suivi des matières premières
d'une activité traiteur (photos d'étiquettes, lots, DLC/DDM, par commande).
"""

import os
import io
import shutil
import sqlite3
import uuid
import zipfile
from datetime import date, datetime

import streamlit as st
from PIL import Image

# ============================================================
# CONFIG
# ============================================================
st.set_page_config(page_title="Carnet de Traçabilité", page_icon="🧾", layout="centered")

DATA_DIR = "data"
DB_PATH = os.path.join(DATA_DIR, "tracabilite.db")
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")
os.makedirs(PHOTOS_DIR, exist_ok=True)

MAX_PHOTO_DIM = 1000
JPEG_QUALITY = 70


# ============================================================
# BASE DE DONNÉES
# ============================================================
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS commandes (
            id TEXT PRIMARY KEY,
            nom TEXT NOT NULL,
            client TEXT,
            date_commande TEXT,
            created_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS matieres (
            id TEXT PRIMARY KEY,
            commande_id TEXT NOT NULL,
            fournisseur TEXT NOT NULL,
            lot TEXT,
            dlc TEXT,
            quantite TEXT,
            date_reception TEXT,
            photo_path TEXT,
            created_at TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def create_commande(nom, client, date_commande):
    conn = get_conn()
    cid = uuid.uuid4().hex
    conn.execute(
        "INSERT INTO commandes (id, nom, client, date_commande, created_at) VALUES (?,?,?,?,?)",
        (cid, nom, client, date_commande, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    return cid


def list_commandes():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM commandes ORDER BY created_at DESC").fetchall()
    conn.close()
    return rows


def get_commande(cid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM commandes WHERE id=?", (cid,)).fetchone()
    conn.close()
    return row


def delete_commande(cid):
    conn = get_conn()
    items = conn.execute("SELECT photo_path FROM matieres WHERE commande_id=?", (cid,)).fetchall()
    for it in items:
        if it["photo_path"] and os.path.exists(it["photo_path"]):
            os.remove(it["photo_path"])
    conn.execute("DELETE FROM matieres WHERE commande_id=?", (cid,))
    conn.execute("DELETE FROM commandes WHERE id=?", (cid,))
    conn.commit()
    conn.close()


def count_items(cid):
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) as n FROM matieres WHERE commande_id=?", (cid,)).fetchone()["n"]
    conn.close()
    return n


def add_item(commande_id, fournisseur, lot, dlc, quantite, date_reception, photo_path):
    conn = get_conn()
    iid = uuid.uuid4().hex
    conn.execute(
        """INSERT INTO matieres
           (id, commande_id, fournisseur, lot, dlc, quantite, date_reception, photo_path, created_at)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        (iid, commande_id, fournisseur, lot, dlc, quantite, date_reception, photo_path, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def list_items(cid):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM matieres WHERE commande_id=? ORDER BY created_at DESC", (cid,)
    ).fetchall()
    conn.close()
    return rows


def delete_item(iid):
    conn = get_conn()
    row = conn.execute("SELECT photo_path FROM matieres WHERE id=?", (iid,)).fetchone()
    if row and row["photo_path"] and os.path.exists(row["photo_path"]):
        os.remove(row["photo_path"])
    conn.execute("DELETE FROM matieres WHERE id=?", (iid,))
    conn.commit()
    conn.close()


init_db()


# ============================================================
# PHOTOS
# ============================================================
def save_photo(uploaded_file):
    """Compresse et enregistre une photo d'étiquette, retourne son chemin."""
    img = Image.open(uploaded_file)
    img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > MAX_PHOTO_DIM:
        scale = MAX_PHOTO_DIM / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)))
    filename = f"{uuid.uuid4().hex}.jpg"
    path = os.path.join(PHOTOS_DIR, filename)
    img.save(path, "JPEG", quality=JPEG_QUALITY)
    return path


# ============================================================
# SAUVEGARDE / RESTAURATION
# ============================================================
def export_backup():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if os.path.exists(DB_PATH):
            zf.write(DB_PATH, arcname="tracabilite.db")
        for fname in os.listdir(PHOTOS_DIR):
            zf.write(os.path.join(PHOTOS_DIR, fname), arcname=f"photos/{fname}")
    buf.seek(0)
    return buf


def import_backup(uploaded_zip):
    tmp_dir = os.path.join(DATA_DIR, "_restore_tmp")
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)
    os.makedirs(tmp_dir, exist_ok=True)
    with zipfile.ZipFile(uploaded_zip) as zf:
        zf.extractall(tmp_dir)
    db_candidate = os.path.join(tmp_dir, "tracabilite.db")
    if os.path.exists(db_candidate):
        shutil.copy(db_candidate, DB_PATH)
    photos_candidate = os.path.join(tmp_dir, "photos")
    if os.path.exists(photos_candidate):
        for f in os.listdir(photos_candidate):
            shutil.copy(os.path.join(photos_candidate, f), os.path.join(PHOTOS_DIR, f))
    shutil.rmtree(tmp_dir)


# ============================================================
# HELPERS D'AFFICHAGE
# ============================================================
def format_date(s):
    if not s:
        return "—"
    try:
        return date.fromisoformat(s[:10]).strftime("%d/%m/%Y")
    except Exception:
        return s


def dlc_badge_html(dlc_str):
    if not dlc_str:
        return '<span style="font-family:monospace;font-size:11px;color:#8a8577;">DLC non renseignée</span>'
    try:
        d = date.fromisoformat(dlc_str[:10])
    except Exception:
        return '<span style="font-family:monospace;font-size:11px;color:#8a8577;">—</span>'
    diff = (d - date.today()).days
    if diff < 0:
        color, label = "#B23A2E", "PÉRIMÉ"
    elif diff <= 3:
        color, label = "#C98A1B", "À CONTRÔLER"
    else:
        color, label = "#4C7A51", "OK"
    return (
        f'<span style="display:inline-block;border:1.5px solid {color};color:{color};'
        f'padding:2px 9px;border-radius:4px;font-size:11px;font-weight:700;'
        f'letter-spacing:.05em;font-family:monospace;">{label}</span>'
    )


def load_css():
    st.markdown(
        """
        <style>
        .block-container {padding-top: 2rem; padding-bottom: 3rem;}
        div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 8px;}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# SESSION STATE
# ============================================================
if "view" not in st.session_state:
    st.session_state.view = "home"
if "current_id" not in st.session_state:
    st.session_state.current_id = None


# ============================================================
# DIALOGUES (modales)
# ============================================================
@st.dialog("Nouvelle commande")
def dialog_new_commande():
    nom = st.text_input("Nom de la commande *", placeholder="ex : Mariage Dupont")
    client = st.text_input("Client (optionnel)", placeholder="ex : M. et Mme Dupont")
    date_cmd = st.date_input("Date de la commande", value=date.today(), format="DD/MM/YYYY")
    c1, c2 = st.columns(2)
    if c1.button("Annuler", use_container_width=True):
        st.rerun()
    if c2.button("Créer", type="primary", use_container_width=True):
        if not nom.strip():
            st.error("Le nom de la commande est obligatoire.")
        else:
            new_id = create_commande(nom.strip(), client.strip(), date_cmd.isoformat())
            st.session_state.view = "detail"
            st.session_state.current_id = new_id
            st.rerun()


@st.dialog("Supprimer la commande ?")
def dialog_confirm_delete_commande(commande_id, nom):
    st.write(f"Supprimer **{nom}** et toutes ses fiches matières premières ? Cette action est irréversible.")
    c1, c2 = st.columns(2)
    if c1.button("Annuler", use_container_width=True):
        st.rerun()
    if c2.button("Supprimer", type="primary", use_container_width=True):
        delete_commande(commande_id)
        if st.session_state.current_id == commande_id:
            st.session_state.view = "home"
            st.session_state.current_id = None
        st.rerun()


@st.dialog("Nouvelle matière première")
def dialog_new_item(commande_id):
    tab_cam, tab_upload = st.tabs(["📷 Appareil photo", "🖼️ Importer une image"])
    photo_file = None
    with tab_cam:
        cam = st.camera_input("Photographier l'étiquette", key="cam_input", label_visibility="collapsed")
        if cam is not None:
            photo_file = cam
    with tab_upload:
        up = st.file_uploader("Choisir une image", type=["jpg", "jpeg", "png"], key="up_input")
        if up is not None:
            photo_file = up

    if photo_file is not None:
        st.image(photo_file, caption="Aperçu de l'étiquette", width=200)

    fournisseur = st.text_input("Fournisseur *", placeholder="ex : Boucherie Martin")
    lot = st.text_input("N° de lot", placeholder="ex : L2026-0714")
    c1, c2 = st.columns(2)
    dlc = c1.date_input("DLC / DDM", value=date.today(), format="DD/MM/YYYY")
    quantite = c2.text_input("Quantité reçue", placeholder="ex : 5 kg")
    date_recep = st.date_input("Date de réception", value=date.today(), format="DD/MM/YYYY")

    c1, c2 = st.columns(2)
    if c1.button("Annuler", use_container_width=True):
        st.rerun()
    if c2.button("Enregistrer", type="primary", use_container_width=True):
        if not fournisseur.strip():
            st.error("Le fournisseur est obligatoire.")
        else:
            photo_path = save_photo(photo_file) if photo_file is not None else None
            add_item(
                commande_id,
                fournisseur.strip(),
                lot.strip(),
                dlc.isoformat(),
                quantite.strip(),
                date_recep.isoformat(),
                photo_path,
            )
            st.rerun()


@st.dialog("Supprimer la fiche ?")
def dialog_confirm_delete_item(item_id):
    st.write("Supprimer cette fiche matière première ? Cette action est irréversible.")
    c1, c2 = st.columns(2)
    if c1.button("Annuler", use_container_width=True):
        st.rerun()
    if c2.button("Supprimer", type="primary", use_container_width=True):
        delete_item(item_id)
        st.rerun()


# ============================================================
# VUES
# ============================================================
def view_home():
    st.markdown("## 🧾 Carnet de Traçabilité")
    st.caption("Traçabilité partagée des matières premières, par commande")

    if st.button("➕ Nouvelle commande", type="primary", use_container_width=True):
        dialog_new_commande()

    st.write("")
    commandes = list_commandes()
    if not commandes:
        st.info("Aucune commande pour l'instant. Créez-en une pour commencer à photographier vos étiquettes.")
        return

    for c in commandes:
        with st.container(border=True):
            col1, col2 = st.columns([5, 2])
            with col1:
                st.markdown(f"**{c['nom']}**")
                if c["client"]:
                    st.caption(c["client"])
                n_items = count_items(c["id"])
                st.caption(f"📅 {format_date(c['date_commande'])}  ·  {n_items} fiche(s)")
            with col2:
                if st.button("Ouvrir", key=f"open_{c['id']}", use_container_width=True):
                    st.session_state.view = "detail"
                    st.session_state.current_id = c["id"]
                    st.rerun()
                if st.button("🗑️ Supprimer", key=f"del_{c['id']}", use_container_width=True):
                    dialog_confirm_delete_commande(c["id"], c["nom"])


def view_detail():
    commande = get_commande(st.session_state.current_id)
    if not commande:
        st.session_state.view = "home"
        st.session_state.current_id = None
        st.rerun()
        return

    if st.button("← Retour aux commandes"):
        st.session_state.view = "home"
        st.session_state.current_id = None
        st.rerun()

    st.markdown(f"## {commande['nom']}")
    meta_parts = []
    if commande["client"]:
        meta_parts.append(commande["client"])
    meta_parts.append(format_date(commande["date_commande"]))
    st.caption("  ·  ".join(meta_parts))

    if st.button("➕ Ajouter une matière première", type="primary", use_container_width=True):
        dialog_new_item(commande["id"])

    st.write("")
    items = list_items(commande["id"])
    if not items:
        st.info("Aucune fiche pour l'instant. Photographiez l'étiquette d'un emballage pour créer la première fiche.")
        return

    for it in items:
        with st.container(border=True):
            col_photo, col_info = st.columns([1, 3])
            with col_photo:
                if it["photo_path"] and os.path.exists(it["photo_path"]):
                    st.image(it["photo_path"], use_container_width=True)
                else:
                    st.markdown(
                        '<div style="font-size:32px;text-align:center;padding:14px 0;">🏷️</div>',
                        unsafe_allow_html=True,
                    )
            with col_info:
                top1, top2 = st.columns([3, 2])
                top1.markdown(f"**{it['fournisseur']}**")
                top2.markdown(dlc_badge_html(it["dlc"]), unsafe_allow_html=True)
                st.caption(f"Lot : {it['lot'] or '—'}")
                st.caption(f"DLC/DDM : {format_date(it['dlc'])}   ·   Quantité : {it['quantite'] or '—'}")
                st.caption(f"Réception : {format_date(it['date_reception'])}")
                if st.button("🗑️ Supprimer", key=f"delitem_{it['id']}"):
                    dialog_confirm_delete_item(it["id"])


def render_sidebar():
    with st.sidebar:
        st.markdown("### ⚙️ Sauvegarde des données")
        st.caption(
            "Les données sont stockées sur le serveur qui héberge l'appli. "
            "Téléchargez une sauvegarde régulièrement (voir README pour les détails)."
        )
        buf = export_backup()
        st.download_button(
            "⬇️ Télécharger une sauvegarde (.zip)",
            data=buf,
            file_name=f"tracabilite_backup_{date.today().isoformat()}.zip",
            mime="application/zip",
            use_container_width=True,
        )
        st.divider()
        restore_file = st.file_uploader("Restaurer une sauvegarde (.zip)", type="zip", key="restore_upload")
        if restore_file is not None:
            if st.button("Restaurer cette sauvegarde", use_container_width=True):
                import_backup(restore_file)
                st.success("Sauvegarde restaurée avec succès.")
                st.rerun()


# ============================================================
# MAIN
# ============================================================
load_css()
render_sidebar()

if st.session_state.view == "home":
    view_home()
else:
    view_detail()
