"""
Aplikasi: Robot Gudang - Pencarian Rute Cerdas (UAS Kecerdasan Buatan, Kategori B: Intelligent Search)

Jalankan dengan:  streamlit run app.py
Tema warna (pastel pink, putih, biru) diatur oleh .streamlit/config.toml dan blok CSS di bawah.
"""

import html as _html
import random
import re
from urllib.parse import quote

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle

from pencarian import (BERAT, DINDING, GridError, Hasil, a_star, bfs, dijkstra,
                       greedy_best_first, jalankan_semua, parse_peta)
from skenario import SKENARIO
from uji_skenario import evaluasi_skenario

st.set_page_config(page_title="Robot Gudang - Pencarian Rute", page_icon="🦈", layout="wide")

# ================================================================ palet & gaya
WARNA = {
    "bebas": "#FFFFFF", "dinding": "#6F6C9E", "berat": "#FFC4D9",
    "dikunjungi": "#BFE0FF", "dikunjungi_berat": "#DCC8F0",
    "awal": "#4E8FDB", "tujuan": "#E8588A", "jalur": "#2F5DA8", "sekarang": "#D6336C",
    "garis": "#EDE6F5", "bingkai": "#D9CCEB", "redup": "#6E6A8F",
}
NAMA_ALGO = ["A*", "BFS", "Greedy Best-First", "Dijkstra"]

# Sirip hiu di atas gelombang (latar banner): gelombang belakang, sirip, gelombang depan
def _svg(isi: str, lebar: int, tinggi: int) -> str:
    return quote(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {lebar} {tinggi}'>{isi}</svg>")


_GEL_BELAKANG = _svg("<path d='M0 14 q15 -10 30 0 t30 0 t30 0 t30 0 V40 H0 Z' fill='#D6EBFF'/>", 120, 40)
_GEL_DEPAN = _svg("<path d='M0 12 q15 -10 30 0 t30 0 t30 0 t30 0 V30 H0 Z' fill='#FFC8DD'/>", 120, 30)
_SIRIP = _svg("<path d='M8 100 C30 96 42 50 54 4 C68 50 92 90 114 100 Z' fill='#9CC8F5'/>", 120, 100)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root{
  --pink:#FFC8DD; --pink-2:#FFAFCC; --pink-lembut:#FFEFF5;
  --biru:#BDE0FE; --biru-2:#A2D2FF; --biru-lembut:#EAF4FF;
  --lavender:#CDB4DB; --lavender-lembut:#F5ECFA;
  --tinta:#2E2A57; --redup:#6E6A8F; --garis:#F2DCE8;
  --aksen:#E8588A; --aksen-biru:#4E8FDB;
}

/* ---------- dasar ---------- */
.stApp, [data-testid="stAppViewContainer"]{
  background:
    radial-gradient(900px 420px at 92% -8%, #E4F1FF 0%, rgba(228,241,255,0) 60%),
    radial-gradient(800px 420px at -8% 0%, #FFE9F2 0%, rgba(255,233,242,0) 60%),
    #FFFDFE;
  color:var(--tinta);
}
[data-testid="stHeader"]{background:transparent;}
.block-container, [data-testid="stMainBlockContainer"]{max-width:1240px;padding-top:2.2rem;padding-bottom:4rem;}
.stApp :where(p, label, li, div, button, input, summary, td, th, a):not([data-testid="stIconMaterial"]){
  font-family:'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4{
  font-family:'Bricolage Grotesque','Plus Jakarta Sans', system-ui, sans-serif !important;
  color:var(--tinta); letter-spacing:-0.015em; font-weight:700;
}
.stApp h3{font-size:1.45rem;}

/* ---------- banner utama ---------- */
.hero{
  position:relative; overflow:hidden; border-radius:28px; padding:2.1rem 2.4rem 3.6rem;
  margin-bottom:1.6rem; border:1px solid var(--garis);
  background:linear-gradient(115deg,#FFE3EE 0%,#FFFFFF 48%,#DCEEFF 100%);
  box-shadow:0 18px 40px -26px rgba(232,88,138,.55);
}
.hero > *{position:relative; z-index:1;}
.hero::after{
  content:""; position:absolute; left:0; right:0; bottom:0; height:104px; z-index:0; pointer-events:none;
  background:
    url("data:image/svg+xml;utf8,__GEL_DEPAN__") repeat-x left bottom / 120px 30px,
    url("data:image/svg+xml;utf8,__SIRIP__") no-repeat right 9% bottom / 112px 94px,
    url("data:image/svg+xml;utf8,__GEL_BELAKANG__") repeat-x left bottom / 120px 40px;
}
.hero-judul{
  font-family:'Bricolage Grotesque','Plus Jakarta Sans',sans-serif; font-weight:700;
  font-size:clamp(1.9rem,3.6vw,2.9rem); line-height:1.08; letter-spacing:-0.02em;
  color:var(--tinta); max-width:21ch;
}
.hero-sub{margin:.8rem 0 1.1rem; max-width:52ch; color:var(--redup); font-size:1.02rem; line-height:1.55;}
.pil{display:flex; flex-wrap:wrap; gap:.5rem; max-width:62%;}
.pil span{padding:.28rem .85rem; border-radius:999px; font-weight:600; font-size:.88rem; color:var(--tinta);}
.pil .p1{background:var(--pink);} .pil .p2{background:var(--biru);}
.pil .p3{background:var(--lavender-lembut); border:1px solid var(--lavender);}
.pil .p4{background:#fff; border:1px solid var(--biru-2);}
.hero-kecil{margin-top:1rem; font-size:.82rem; color:var(--redup);}
@media (max-width:820px){ .pil{max-width:100%;} .hero{padding:1.6rem 1.3rem 3.4rem;} .hero::after{background-size:120px 30px,0 0,120px 40px;} }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#FFEAF3 0%,#FFFFFF 48%,#E8F4FF 100%);
  border-right:1px solid var(--garis);
}
section[data-testid="stSidebar"] hr{border-color:var(--garis);}

/* ---------- tab (selektor role agar jalan di berbagai versi Streamlit) ---------- */
[data-testid="stTabs"] [role="tablist"]{
  gap:.3rem; background:rgba(255,255,255,.9); border:1px solid var(--garis) !important;
  padding:.32rem; border-radius:999px; width:fit-content; max-width:100%; overflow-x:auto; box-shadow:none;
}
[data-testid="stTabs"] div:has(> [role="tablist"]){border-bottom:none !important; box-shadow:none !important;}
[data-testid="stTabs"] [role="tablist"]::before, [data-testid="stTabs"] [role="tablist"]::after{display:none !important;}
[data-testid="stTabs"] [role="tab"]{
  height:auto; padding:.5rem 1.15rem; border-radius:999px; background:transparent; border:none !important;
  box-shadow:none !important;
}
[data-testid="stTabs"] [role="tab"]:hover{background:var(--biru-lembut);}
[data-testid="stTabs"] [role="tab"] p{font-weight:600; color:var(--redup);}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:var(--pink) !important;}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p{color:var(--tinta);}
[data-testid="stTabs"] [role="tab"] > div:not([data-testid="stMarkdownContainer"]){display:none !important;}
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"]{display:none;}
[data-testid="stTabs"] [role="tabpanel"]{padding-top:1.5rem;}

/* ---------- kartu & komponen ---------- */
.kartu{
  background:#fff; border:1px solid var(--garis); border-radius:22px; padding:1.3rem 1.5rem;
  box-shadow:0 12px 28px -22px rgba(78,143,219,.5); height:100%;
}
.kartu-judul{font-family:'Bricolage Grotesque',sans-serif; font-weight:700; font-size:1.15rem; margin-bottom:.7rem; color:var(--tinta);}
.kartu p{margin:.9rem 0 0; color:var(--redup); font-size:.92rem; line-height:1.5;}
.baris2{display:grid; grid-template-columns:1fr 1fr; gap:1.1rem; margin:1rem 0 1.6rem;}
@media (max-width:900px){ .baris2{grid-template-columns:1fr;} }

.langkah{counter-reset:n; list-style:none; padding:0; margin:0;}
.langkah li{counter-increment:n; position:relative; padding-left:2.5rem; margin:.75rem 0; line-height:1.5;}
.langkah li::before{
  content:counter(n); position:absolute; left:0; top:.05rem; width:1.7rem; height:1.7rem; border-radius:50%;
  background:var(--pink); color:var(--tinta); font-weight:700; font-size:.85rem; display:grid; place-items:center;
}
.simbol{display:grid; grid-template-columns:2.1rem 1fr; gap:.65rem .8rem; align-items:center;}
.kotak{
  width:2.1rem; height:2.1rem; border-radius:9px; display:grid; place-items:center; font-weight:700;
  font-size:.9rem; color:#fff; border:1px solid var(--garis);
}
.kotak.s{background:__AWAL__;} .kotak.g{background:__TUJUAN__;}
.kotak.bebas{background:#fff; color:var(--redup);} .kotak.berat{background:__BERAT__; color:var(--tinta);}
.kotak.dinding{background:__DINDING__;}

.tabel-metode{width:100%; border-collapse:separate; border-spacing:0; overflow:hidden; border-radius:18px; border:1px solid var(--garis); background:#fff;}
.tabel-metode th{background:var(--biru-lembut); text-align:left; padding:.75rem 1rem; font-size:.88rem; color:var(--tinta);}
.tabel-metode td{padding:.8rem 1rem; border-top:1px solid var(--garis); font-size:.93rem; vertical-align:top;}
.tabel-metode tr:nth-child(even) td{background:#FFFAFC;}
.lencana{display:inline-block; padding:.1rem .6rem; margin-right:.45rem; border-radius:999px; font-weight:700; font-size:.8rem;}
.lencana.ya{background:var(--biru); color:var(--tinta);}
.lencana.sebagian{background:var(--lavender-lembut); border:1px solid var(--lavender); color:var(--tinta);}
.lencana.tidak{background:var(--pink); color:var(--tinta);}

.banner{display:flex; gap:.8rem; align-items:flex-start; border-radius:16px; padding:.85rem 1.1rem; margin:.4rem 0 1rem; border:1px solid; line-height:1.5;}
.banner .ikon{flex:0 0 1.5rem; height:1.5rem; border-radius:50%; display:grid; place-items:center; font-weight:700; font-size:.85rem; color:#fff; margin-top:.05rem;}
.banner.ok{background:var(--biru-lembut); border-color:var(--biru-2);} .banner.ok .ikon{background:var(--aksen-biru);}
.banner.warn{background:var(--lavender-lembut); border-color:var(--lavender);} .banner.warn .ikon{background:#9C77B5;}
.banner.err{background:#FFE6EF; border-color:var(--pink-2);} .banner.err .ikon{background:var(--aksen);}
.banner.info{background:#fff; border-color:var(--biru);} .banner.info .ikon{background:var(--aksen-biru);}

.narasi{background:#fff; border:1px solid var(--garis); border-left:5px solid var(--pink-2); border-radius:16px; padding:.9rem 1.1rem; margin:1rem 0 .8rem; line-height:1.6;}
.wawasan{display:grid; grid-template-columns:repeat(3,1fr); gap:1rem; margin:1rem 0 1.4rem;}
@media (max-width:900px){ .wawasan{grid-template-columns:1fr;} }
.wawasan .w{background:#fff; border:1px solid var(--garis); border-radius:20px; padding:1rem 1.2rem;}
.wawasan .w.a{background:linear-gradient(135deg,#FFEFF5,#fff);} .wawasan .w.b{background:linear-gradient(135deg,#EAF4FF,#fff);}
.wawasan .w.c{background:linear-gradient(135deg,#F5ECFA,#fff);}
.wawasan .label{color:var(--redup); font-size:.85rem; font-weight:600;}
.wawasan .nilai{font-family:'Bricolage Grotesque',sans-serif; font-size:1.8rem; font-weight:700; margin:.15rem 0;}
.wawasan .cat{font-size:.88rem; line-height:1.4;}

/* ---------- widget bawaan Streamlit ---------- */
[data-testid="stMetric"]{
  background:#fff; border:1px solid var(--garis); border-radius:18px; padding:.7rem .75rem;
  box-shadow:0 10px 22px -18px rgba(232,88,138,.7);
}
[data-testid="stMetricLabel"] p{color:var(--redup); font-weight:600; font-size:.78rem; white-space:normal; overflow:visible; text-overflow:clip;}
[data-testid="stMetricValue"]{font-family:'Bricolage Grotesque',sans-serif; font-weight:700; color:var(--tinta); font-size:1.4rem;}
[data-testid="stMetricValue"] *{overflow:visible !important; text-overflow:clip !important;}

.stButton > button{
  border-radius:999px; border:1px solid var(--pink-2); background:var(--pink); color:var(--tinta);
  font-weight:700; padding:.5rem 1.3rem; transition:background .15s, box-shadow .15s;
}
.stButton > button p{color:var(--tinta); font-weight:700;}
.stButton > button:hover{background:var(--pink-2); border-color:var(--pink-2); color:var(--tinta); box-shadow:0 8px 18px -10px rgba(232,88,138,.8);}
.stButton > button:focus-visible{outline:3px solid var(--biru-2); outline-offset:2px;}

[data-testid="stSelectbox"] [role="group"], [data-testid="stNumberInputContainer"], [data-testid="stTextAreaRootElement"],
div[data-baseweb="textarea"], div[data-baseweb="input"], div[data-baseweb="select"] > div{
  border-radius:14px !important; border:1px solid var(--garis) !important; background:#fff !important;
}
.stTextArea textarea{border-radius:14px; background:#fff !important;}

[data-testid="stExpander"] details{border:1px solid var(--garis); border-radius:16px; background:#fff; overflow:hidden;}
[data-testid="stExpander"] summary{font-weight:600;}
[data-testid="stExpander"] summary:hover{background:var(--pink-lembut);}

[data-testid="stDataFrame"]{border:1px solid var(--garis); border-radius:16px; overflow:hidden;}
[data-testid="stImage"] img, [data-testid="stImageContainer"] img{
  border-radius:20px; border:1px solid var(--garis); background:#fff;
  box-shadow:0 14px 30px -24px rgba(78,143,219,.7);
}
@media (prefers-reduced-motion: reduce){ *{transition:none !important;} }
</style>
"""

CSS = (CSS.replace("__SIRIP__", _SIRIP).replace("__GEL_DEPAN__", _GEL_DEPAN).replace("__GEL_BELAKANG__", _GEL_BELAKANG)
          .replace("__AWAL__", WARNA["awal"]).replace("__TUJUAN__", WARNA["tujuan"])
          .replace("__BERAT__", WARNA["berat"]).replace("__DINDING__", WARNA["dinding"]))
st.markdown(CSS, unsafe_allow_html=True)


def _h(s: str) -> str:
    """Satukan HTML satu baris agar tidak dibaca sebagai blok kode oleh Markdown."""
    return "".join(line.strip() for line in s.splitlines())


def esc(s) -> str:
    return _html.escape(str(s))


def md_ke_html(s: str) -> str:
    """Escape teks lalu ubah **tebal** menjadi <b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(s))


def banner(jenis: str, isi_html: str) -> None:
    ikon = {"ok": "✓", "warn": "!", "err": "✕", "info": "i"}[jenis]
    st.markdown(_h(f'<div class="banner {jenis}"><span class="ikon">{ikon}</span><div>{isi_html}</div></div>'),
                unsafe_allow_html=True)


# ================================================================ fungsi bantu
def buat_peta_acak(ukuran: int, p_dinding: float, p_berat: float, seed: int) -> str:
    rnd = random.Random(seed)
    baris = []
    for r in range(ukuran):
        teks = ""
        for c in range(ukuran):
            x = rnd.random()
            teks += "#" if x < p_dinding else ("~" if x < p_dinding + p_berat else ".")
        baris.append(list(teks))
    baris[0][0] = "S"
    baris[-1][-1] = "G"
    return "\n".join("".join(b) for b in baris)


def muat_skenario(kode: str):
    s = next(x for x in SKENARIO if x.kode == kode)
    st.session_state["peta_teks"] = s.peta.strip()
    st.session_state["mode_gerak"] = "8 arah" if s.diagonal else "4 arah"


def callback_muat_dari_sidebar():
    muat_skenario(st.session_state["pilih_skenario"].split(" - ")[0])


def callback_peta_acak():
    st.session_state["peta_teks"] = buat_peta_acak(
        int(st.session_state["acak_ukuran"]), st.session_state["acak_dinding"],
        st.session_state["acak_berat"], int(st.session_state["acak_seed"]))


def jalankan(algo: str, grid, start, goal, diagonal: bool, heur: str) -> Hasil:
    if algo == "A*":
        return a_star(grid, start, goal, heur, diagonal)
    if algo == "BFS":
        return bfs(grid, start, goal, diagonal)
    if algo == "Greedy Best-First":
        return greedy_best_first(grid, start, goal, heur, diagonal)
    return dijkstra(grid, start, goal, diagonal)


def gambar(grid, start, goal, hasil: Hasil, k: int, ukuran=5.0):
    """Gambar grid: dinding, area berat, node yang sudah dikunjungi (sampai langkah k), dan jalur."""
    img = []
    for baris in grid.sel:
        img.append([to_rgb(WARNA["dinding"] if c == DINDING else WARNA["berat"] if c == BERAT else WARNA["bebas"])
                    for c in baris])
    dikunjungi = hasil.urutan_kunjungan[:k]
    for r, c in dikunjungi:
        img[r][c] = to_rgb(WARNA["dikunjungi_berat"] if grid.sel[r][c] == BERAT else WARNA["dikunjungi"])

    fig, ax = plt.subplots(figsize=(ukuran, ukuran))
    fig.patch.set_facecolor("white")
    ax.imshow(img, interpolation="nearest")
    ax.set_xticks([x - 0.5 for x in range(grid.kolom + 1)], minor=True)
    ax.set_yticks([y - 0.5 for y in range(grid.baris + 1)], minor=True)
    ax.grid(which="minor", color=WARNA["garis"], linewidth=0.8)
    ax.tick_params(which="both", length=0)
    ax.set_xticks(range(grid.kolom))
    ax.set_yticks(range(grid.baris))
    ax.tick_params(labelsize=6.5, colors=WARNA["redup"])
    for sp in ax.spines.values():
        sp.set_color(WARNA["bingkai"])
        sp.set_linewidth(1.2)

    if hasil.ditemukan and k >= len(hasil.urutan_kunjungan):
        ax.plot([p[1] for p in hasil.jalur], [p[0] for p in hasil.jalur],
                color=WARNA["jalur"], linewidth=3, solid_capstyle="round", solid_joinstyle="round", zorder=3,
                path_effects=[pe.Stroke(linewidth=6, foreground="white"), pe.Normal()])
    elif dikunjungi:
        r, c = dikunjungi[-1]
        ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, edgecolor=WARNA["sekarang"],
                               linewidth=2.5, zorder=4))

    ukuran_huruf = max(5, min(11, ukuran * 55 / max(grid.baris, grid.kolom)))
    for (r, c), warna, huruf in ((start, WARNA["awal"], "S"), (goal, WARNA["tujuan"], "G")):
        ax.add_patch(FancyBboxPatch((c - 0.44, r - 0.44), 0.88, 0.88,
                                    boxstyle="round,pad=0,rounding_size=0.2",
                                    facecolor=warna, edgecolor="white", linewidth=1.2, zorder=5))
        ax.text(c, r, huruf, ha="center", va="center", color="white", fontweight="bold",
                fontsize=ukuran_huruf, zorder=6)

    leg = ax.legend(handles=[
        Patch(facecolor=WARNA["dinding"], label="Dinding"),
        Patch(facecolor=WARNA["berat"], label="Area berat (biaya 3)"),
        Patch(facecolor=WARNA["dikunjungi"], label="Sudah diperluas"),
        Patch(facecolor=WARNA["dikunjungi_berat"], label="Diperluas (area berat)"),
        Patch(facecolor=WARNA["jalur"], label="Jalur"),
    ], loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=3, fontsize=7, frameon=False)
    for t in leg.get_texts():
        t.set_color(WARNA["redup"])
    fig.tight_layout()
    return fig


def tampilkan(fig):
    st.pyplot(fig)
    plt.close(fig)


def penjelasan_langkah(algo: str, hasil: Hasil, k: int) -> str:
    total = len(hasil.urutan_kunjungan)
    if k >= total:
        if hasil.ditemukan:
            return (f"**Selesai.** Node tujuan {hasil.jalur[-1]} dikeluarkan dari antrean. Jalur dibentuk mundur lewat "
                    f"penunjuk induk: **{hasil.langkah} langkah, biaya total {hasil.biaya:.2f}**.")
        return "**Selesai.** Antrean kosong dan tujuan tidak pernah tercapai, sehingga **tidak ada jalur**."
    lg = hasil.log[k - 1]
    if algo == "BFS":
        return (f"Langkah {lg.urutan}: node {lg.node} diambil dari **depan antrean (FIFO)**. Tetangga yang belum pernah "
                f"dikunjungi dimasukkan ke belakang antrean. Isi antrean: {lg.ukuran_frontier}.")
    rumus = {"A*": "f = g + h", "Greedy Best-First": "f = h", "Dijkstra": "f = g"}[algo]
    return (f"Langkah {lg.urutan}: node {lg.node} dipilih karena memiliki **{rumus}** terkecil di antrean "
            f"(g = {lg.g:.2f}, h = {lg.h:.2f}, f = {lg.f:.2f}). Isi antrean: {lg.ukuran_frontier}.")


# ================================================================ keadaan awal & sidebar
if "peta_teks" not in st.session_state:
    muat_skenario("S3")
    st.session_state["pilih_skenario"] = next(f"{s.kode} - {s.nama}" for s in SKENARIO if s.kode == "S3")

with st.sidebar:
    st.header("Pengaturan")
    st.selectbox("Skenario bawaan", [f"{s.kode} - {s.nama}" for s in SKENARIO], key="pilih_skenario")
    st.button("Muat skenario", on_click=callback_muat_dari_sidebar, use_container_width=True)

    st.divider()
    st.subheader("Peta acak")
    st.number_input("Ukuran (n x n)", 10, 30, 12, key="acak_ukuran")
    st.slider("Kepadatan dinding", 0.0, 0.45, 0.25, 0.05, key="acak_dinding")
    st.slider("Kepadatan area berat", 0.0, 0.40, 0.15, 0.05, key="acak_berat")
    st.number_input("Seed", 0, 99999, 1, key="acak_seed")
    st.button("Buat peta acak", on_click=callback_peta_acak, use_container_width=True)

    st.divider()
    st.subheader("Gerak & heuristik")
    mode = st.radio("Arah gerak", ["4 arah", "8 arah"], key="mode_gerak")
    diagonal = mode == "8 arah"
    opsi_heur = ["octile", "euclidean"] if diagonal else ["manhattan", "euclidean"]
    heur = st.selectbox("Heuristik (A* dan Greedy)", opsi_heur, key=f"heuristik_{mode}",
                        help="Heuristik dibatasi pada yang admissible untuk mode gerak terpilih.")

# ================================================================ halaman utama
st.markdown(_h("""
<div class="hero">
<div class="hero-judul">Robot Gudang: Pencarian Rute Cerdas</div>
<div class="hero-sub">Cari rute berbiaya terkecil dari S ke G, lihat penalarannya langkah demi langkah, lalu adu empat algoritma di denah yang sama.</div>
<div class="pil"><span class="p1">A*</span><span class="p2">BFS</span><span class="p3">Greedy Best-First</span><span class="p4">Dijkstra</span></div>
<div class="hero-kecil">UAS Kecerdasan Buatan - Kategori B: Intelligent Search</div>
</div>
"""), unsafe_allow_html=True)

tab_beranda, tab_sim, tab_banding, tab_uji = st.tabs(
    ["Beranda", "Simulasi", "Perbandingan", "Pengujian Skenario"])

# ---------------------------------------------------------------- beranda
with tab_beranda:
    st.subheader("Apa fungsi aplikasi ini?")
    st.write(
        "Sebuah robot gudang harus berpindah dari titik awal **S** ke titik tujuan **G** pada denah gudang berbentuk "
        "grid. Aplikasi mencari rute dengan **biaya terkecil** menggunakan algoritma pencarian AI, menampilkan proses "
        "penalarannya langkah demi langkah, dan membandingkan beberapa algoritma pada denah yang sama.")

    st.markdown(_h("""
<div class="baris2">
<div class="kartu">
<div class="kartu-judul">Cara menggunakan</div>
<ol class="langkah">
<li>Pilih <b>skenario bawaan</b> atau buat <b>peta acak</b> di panel kiri, lalu atur arah gerak dan heuristik.</li>
<li>Buka tab <b>Simulasi</b>: peta dapat diedit sebagai teks, pilih algoritma, lalu geser slider untuk melihat urutan node yang diperluas beserta nilai g, h, f.</li>
<li>Buka tab <b>Perbandingan</b> untuk melihat kinerja keempat algoritma pada peta yang sama.</li>
<li>Buka tab <b>Pengujian Skenario</b> untuk melihat 7 skenario uji dan kesesuaian hasilnya.</li>
<li>Ingin mengulang? Ubah peta atau pengaturan, atau tekan <b>Muat skenario</b> kembali.</li>
</ol>
</div>
<div class="kartu">
<div class="kartu-judul">Simbol peta</div>
<div class="simbol">
<div class="kotak s">S</div><div>Titik awal robot</div>
<div class="kotak g">G</div><div>Titik tujuan</div>
<div class="kotak bebas">.</div><div>Lantai bebas (biaya 1)</div>
<div class="kotak berat">~</div><div>Area berat atau licin (biaya 3)</div>
<div class="kotak dinding">#</div><div>Dinding atau rak (tidak bisa dilewati)</div>
</div>
<p>Ukuran peta 10x10 sampai 30x30. Biaya langkah = biaya sel yang dimasuki; langkah diagonal dikalikan akar 2.</p>
</div>
</div>
"""), unsafe_allow_html=True)

    st.subheader("Ringkasan metode")
    st.markdown(_h("""
<table class="tabel-metode">
<tr><th>Algoritma</th><th>Prioritas node</th><th>Menjamin biaya optimal?</th></tr>
<tr><td><b>A*</b></td><td>f(n) = g(n) + h(n)</td><td><span class="lencana ya">Ya</span>bila heuristik admissible</td></tr>
<tr><td><b>BFS</b></td><td>Urutan masuk (FIFO)</td><td><span class="lencana sebagian">Sebagian</span>hanya optimal untuk jumlah langkah, mengabaikan biaya sel</td></tr>
<tr><td><b>Greedy Best-First</b></td><td>f(n) = h(n)</td><td><span class="lencana tidak">Tidak</span></td></tr>
<tr><td><b>Dijkstra</b></td><td>f(n) = g(n)</td><td><span class="lencana ya">Ya</span>tetapi menyapu area lebih luas</td></tr>
</table>
"""), unsafe_allow_html=True)
    st.write("")
    banner("info", "Aplikasi ini adalah prototipe akademik untuk pembelajaran, bukan sistem navigasi robot sungguhan.")

# ---------------------------------------------------------------- simulasi
peta_ok = False
with tab_sim:
    kol_peta, kol_hasil = st.columns([1, 1.7], gap="large")
    with kol_peta:
        st.subheader("Peta & algoritma")
        teks_peta = st.text_area("Peta (bisa diedit)", key="peta_teks", height=300,
                                 help="Gunakan simbol: . # ~ S G. Setiap baris harus sama panjang.")
        algo = st.selectbox("Algoritma", NAMA_ALGO, key="algo_pilihan")
        try:
            grid, start, goal = parse_peta(teks_peta)
            peta_ok = True
        except GridError as e:
            banner("err", f"<b>Peta tidak valid.</b> {esc(e)}")

    with kol_hasil:
        if peta_ok:
            hasil = jalankan(algo, grid, start, goal, diagonal, heur)
            total = len(hasil.urutan_kunjungan)
            st.subheader(f"Hasil: {hasil.algoritma}")

            if hasil.ditemukan:
                banner("ok", "Jalur ditemukan.")
            else:
                banner("warn", "Tidak ada jalur dari S ke G pada peta ini.")

            m = st.columns(5)
            m[0].metric("Langkah", hasil.langkah if hasil.ditemukan else "-")
            m[1].metric("Biaya total", f"{hasil.biaya:.2f}" if hasil.ditemukan else "-")
            m[2].metric("Node diperluas", hasil.node_diperluas)
            m[3].metric("Frontier maks", hasil.frontier_maks)
            m[4].metric("Waktu (ms)", f"{hasil.waktu_ms:.2f}")

            kunci = f"langkah_{algo}_{mode}_{heur}_{hash(teks_peta)}"
            if total > 1:
                k = st.slider("Langkah simulasi (jumlah node yang sudah diperluas)", 1, total, total, key=kunci)
            else:
                k = total
            tampilkan(gambar(grid, start, goal, hasil, k))
            st.markdown(_h(f'<div class="narasi">{md_ke_html(penjelasan_langkah(algo, hasil, k))}</div>'),
                        unsafe_allow_html=True)

            with st.expander("Tabel log ekspansi node (baris, kolom dimulai dari 0)"):
                df_log = pd.DataFrame([{
                    "Urutan": lg.urutan, "Node": str(lg.node), "g": round(lg.g, 2), "h": round(lg.h, 2),
                    "f": round(lg.f, 2), "Isi antrean": lg.ukuran_frontier} for lg in hasil.log[:k]])
                if algo == "BFS":
                    df_log = df_log[["Urutan", "Node", "Isi antrean"]]
                st.dataframe(df_log, hide_index=True)
            if hasil.ditemukan:
                with st.expander("Jalur akhir"):
                    st.write(" -> ".join(str(p) for p in hasil.jalur))
        else:
            banner("info", "Perbaiki peta di sebelah kiri untuk menampilkan hasil.")

# ---------------------------------------------------------------- perbandingan
with tab_banding:
    if not peta_ok:
        banner("info", "Perbaiki peta pada tab Simulasi terlebih dahulu.")
    else:
        semua = jalankan_semua(grid, start, goal, diagonal, heur)
        st.subheader("Perbandingan empat algoritma pada peta yang sama")
        df = pd.DataFrame([{
            "Algoritma": h.algoritma, "Ditemukan": "Ya" if h.ditemukan else "Tidak",
            "Langkah": h.langkah if h.ditemukan else None,
            "Biaya": round(h.biaya, 2) if h.ditemukan else None,
            "Node diperluas": h.node_diperluas, "Frontier maks": h.frontier_maks,
            "Waktu (ms)": round(h.waktu_ms, 3)} for h in semua])
        st.dataframe(df, hide_index=True)
        st.caption("Catatan: waktu eksekusi sangat kecil dan berfluktuasi antar-jalankan; "
           "gunakan 'Node diperluas' sebagai ukuran efisiensi utama.")
        ditemukan = [h for h in semua if h.ditemukan]
        if ditemukan:
            biaya_min = min(h.biaya for h in ditemukan)
            optimal = [h.algoritma for h in ditemukan if abs(h.biaya - biaya_min) < 1e-6]
            paling_hemat = min(ditemukan, key=lambda h: h.node_diperluas)
            tidak_optimal = [h.algoritma for h in ditemukan if abs(h.biaya - biaya_min) >= 1e-6]
            st.markdown(_h(f"""
<div class="wawasan">
<div class="w a"><div class="label">Biaya terkecil</div><div class="nilai">{biaya_min:.2f}</div><div class="cat">Dicapai oleh {esc(', '.join(optimal))}.</div></div>
<div class="w b"><div class="label">Node diperluas paling sedikit</div><div class="nilai">{paling_hemat.node_diperluas}</div><div class="cat">{esc(paling_hemat.algoritma)}</div></div>
<div class="w c"><div class="label">Tidak optimal pada peta ini</div><div class="nilai">{len(tidak_optimal)}</div><div class="cat">{esc(', '.join(tidak_optimal)) if tidak_optimal else 'Semua algoritma menghasilkan biaya yang sama.'}</div></div>
</div>
"""), unsafe_allow_html=True)
        else:
            banner("warn", "Tidak ada algoritma yang menemukan jalur pada peta ini.")

        c1, c2 = st.columns(2, gap="large")
        c1.caption("Node diperluas (lebih kecil = lebih efisien)")
        c1.bar_chart(df.set_index("Algoritma")[["Node diperluas"]], color="#8EC5FC")
        c2.caption("Biaya jalur (lebih kecil = lebih baik)")
        c2.bar_chart(df.set_index("Algoritma")[["Biaya"]], color="#F78FB3")

        kolom = st.columns(4)
        for kol, h in zip(kolom, semua):
            with kol:
                st.caption(h.algoritma)
                tampilkan(gambar(grid, start, goal, h, len(h.urutan_kunjungan), ukuran=3.4))

# ---------------------------------------------------------------- pengujian
with tab_uji:
    st.subheader("Skenario pengujian")
    evaluasi = [evaluasi_skenario(s) for s in SKENARIO]
    lulus = sum(e.sesuai for e in evaluasi)
    banner("ok" if lulus == len(evaluasi) else "warn",
           f"<b>{lulus} dari {len(evaluasi)}</b> skenario sesuai dengan hasil yang diharapkan (dihitung manual).")
    st.dataframe(pd.DataFrame([{
        "Kode": e.skenario.kode, "Skenario": e.skenario.nama, "Input": e.input_teks,
        "Hasil diharapkan": e.diharapkan, "Hasil aktual (A*)": e.aktual,
        "Status": "Sesuai" if e.sesuai else "TIDAK sesuai", "Analisis": e.analisis} for e in evaluasi]),
        hide_index=True)

    banner("info", "Setelah menekan <b>Muat ke simulasi</b>, buka tab <b>Simulasi</b> untuk melihat hasilnya.")

    for e in evaluasi:
        s = e.skenario
        with st.expander(f"{s.kode} - {s.nama}"):
            st.write(f"**Tujuan uji:** {s.tujuan}")
            st.write(f"**Perhitungan manual:** {s.perhitungan}")
            st.code(s.peta.strip(), language=None)
            st.dataframe(pd.DataFrame([{
                "Algoritma": h.algoritma, "Ditemukan": "Ya" if h.ditemukan else "Tidak",
                "Langkah": h.langkah if h.ditemukan else None,
                "Biaya": round(h.biaya, 2) if h.ditemukan else None,
                "Node diperluas": h.node_diperluas} for h in e.hasil]), hide_index=True)
            st.button("Muat ke simulasi", key=f"muat_{s.kode}", on_click=muat_skenario, args=(s.kode,))
