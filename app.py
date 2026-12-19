"""
Latihan Penjumlahan Kelas 1 SD
Jalankan dengan:  streamlit run app.py
"""
import hmac
import os
import random
import time
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Ayo Berhitung!", page_icon="➕", layout="centered")

# ---------------------------------------------------------------------------
# Gaya tampilan
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .soal {
        font-size: 96px; font-weight: 800; text-align: center;
        color: #1f3b57; background: #EEF6FC; border-radius: 24px;
        padding: 24px 0; margin: 8px 0 16px 0; letter-spacing: 4px;
    }
    .nomor { text-align:center; font-size: 22px; color:#2E86AB; font-weight:700; }
    .waktu { text-align:center; font-size: 28px; font-weight:700; }
    .jalur { height: 12px; background: #e6e9ee; border-radius: 6px; overflow: hidden; margin-top: 4px; }
    .isi { height: 100%; background: #3BB273; border-radius: 6px; transition: width .1s linear; }
    .feedback { text-align:center; font-size: 26px; font-weight:700; padding: 6px; }
    div[data-testid="stTextInputRootElement"] { height: 76px !important; }
    div[data-testid="stTextInput"] input { font-size: 40px; text-align: center; font-weight: 700; height: 76px; }
    div[data-testid="stTextInput"] input::placeholder { font-size: 18px; font-weight: 400; }
    div[data-testid="InputInstructions"] { display: none; }
    div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
        font-size: 22px; font-weight: 700; padding: 10px 28px; border-radius: 14px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
DEFAULTS = {
    "fase": "atur",        # atur -> kuis -> selesai
    "soal": [],            # list of (a, b)
    "idx": 0,
    "hasil": [],           # list of dict per soal
    "mulai_soal": 0.0,
    "waktu_per_soal": 10,
    "angka": [1, 2, 3, 4],
    "jumlah_soal": 20,
    "umpan_balik": None,   # (teks, warna) dari soal sebelumnya
    "tukar": False,
    "user": None,          # nama user yang sedang login
    "lawan": "1 – 10 (semua)",
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
S = st.session_state


RENTANG_LAWAN = {
    "1 – 5": (1, 5),
    "6 – 10": (6, 10),
    "1 – 10 (semua)": (1, 10),
}


def buat_soal(angka, n):
    """Angka terpilih (1–10) ditambah 1 s.d. 10. Diacak tanpa soal sama berturut-turut."""
    lo, hi = RENTANG_LAWAN[S.lawan]
    kumpulan = [(a, b) for a in angka for b in range(lo, hi + 1)]
    soal = []
    while len(soal) < n:
        blok = kumpulan[:]
        random.shuffle(blok)
        for s in blok:
            if soal and soal[-1] == s and len(kumpulan) > 1:
                continue
            soal.append(s)
            if len(soal) == n:
                break
    # kadang posisi angka ditukar supaya anak terbiasa (mis. 7 + 3 dan 3 + 7)
    if S.tukar:
        soal = [(b, a) if random.random() < 0.5 else (a, b) for a, b in soal]
    return soal


def mulai_kuis():
    S.soal = buat_soal(S.angka, S.jumlah_soal)
    S.idx = 0
    S.hasil = []
    S.umpan_balik = None
    S.fase = "kuis"
    S.mulai_soal = time.time()


def catat(jawaban, habis_waktu=False):
    a, b = S.soal[S.idx]
    durasi = min(time.time() - S.mulai_soal, S.waktu_per_soal)
    benar = (not habis_waktu) and jawaban == a + b
    S.hasil.append(
        {
            "No": S.idx + 1,
            "Soal": f"{a} + {b}",
            "Kunci": a + b,
            "Jawaban": "–" if habis_waktu else str(int(jawaban)),
            "Status": "Benar" if benar else ("Waktu habis" if habis_waktu else "Salah"),
            "Waktu (detik)": round(durasi, 1),
            "Angka": a,
        }
    )
    if benar:
        S.umpan_balik = ("🎉 Hebat, benar!", "#3BB273")
    elif habis_waktu:
        S.umpan_balik = (f"⏰ Waktu habis. {a} + {b} = {a + b}", "#E4A72E")
    else:
        S.umpan_balik = (f"🙂 Belum tepat. {a} + {b} = {a + b}", "#E4572E")
    S.idx += 1
    S.mulai_soal = time.time()
    if S.idx >= len(S.soal):
        S.fase = "selesai"


# ---------------------------------------------------------------------------
# Login
# Daftar user dibaca dari:
#   1) Secrets Streamlit  -> bagian [users] (di Streamlit Cloud: Manage app > Settings > Secrets,
#                            di komputer: file .streamlit/secrets.toml)
#   2) File .env          -> baris USERS=nama1:password1,nama2:password2
# Kalau keduanya ada, isinya digabung.
# ---------------------------------------------------------------------------
def baca_env(path=".env"):
    data = {}
    p = Path(__file__).parent / path
    if p.exists():
        for baris in p.read_text(encoding="utf-8").splitlines():
            baris = baris.strip()
            if baris and not baris.startswith("#") and "=" in baris:
                k, v = baris.split("=", 1)
                data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def daftar_user():
    users = {}
    try:
        if "users" in st.secrets:
            users.update({str(k).strip().lower(): str(v) for k, v in st.secrets["users"].items()})
    except Exception:
        pass  # belum ada secrets.toml: tidak apa-apa
    teks = os.environ.get("USERS") or baca_env().get("USERS", "")
    for pasangan in teks.split(","):
        if ":" in pasangan:
            nama, pw = pasangan.split(":", 1)
            if nama.strip():
                users[nama.strip().lower()] = pw.strip()
    return users


def halaman_login():
    st.title("➕ Ayo Berhitung!")
    st.caption("Silakan masuk dulu untuk mulai latihan")
    users = daftar_user()
    if not users:
        st.error("Belum ada user yang terdaftar. Tambahkan user di Secrets (bagian [users]) atau di file .env.")
        return
    with st.form("login", border=True, enter_to_submit=True):
        nama = st.text_input("Nama pengguna")
        pw = st.text_input("Kata sandi", type="password")
        masuk = st.form_submit_button("🔑 Masuk", type="primary", width="stretch")
    if masuk:
        kunci = nama.strip().lower()
        benar = kunci in users and hmac.compare_digest(pw.encode(), users[kunci].encode())
        if benar:
            S.user = kunci
            S.fase = "atur"
            st.rerun()
        else:
            st.error("Nama pengguna atau kata sandi salah.")


def keluar():
    for k in list(S.keys()):
        del S[k]
    st.rerun()


# ---------------------------------------------------------------------------
# Halaman 1: pengaturan
# ---------------------------------------------------------------------------
def halaman_atur():
    kiri, kanan = st.columns([4, 1])
    kiri.title("➕ Ayo Berhitung!")
    kiri.caption(f"Halo, **{S.user}**! Latihan penjumlahan untuk anak kelas 1 SD")
    if kanan.button("🚪 Keluar", width="stretch"):
        keluar()

    S.angka = st.multiselect(
        "Pilih angka yang mau dilatih",
        options=list(range(1, 11)),
        default=S.angka,
        help="Contoh: pilih 1 dan 2 → soal 1 + … dan 2 + …",
    )
    S.lawan = st.radio(
        "Ditambah dengan angka",
        options=list(RENTANG_LAWAN),
        index=list(RENTANG_LAWAN).index(S.lawan),
        horizontal=True,
        help="1 – 5: soal lebih mudah (mis. 3 + 4). 6 – 10: soal lebih menantang (mis. 3 + 8).",
    )
    c1, c2 = st.columns(2)
    S.jumlah_soal = c1.number_input("Jumlah soal", min_value=1, max_value=200, value=S.jumlah_soal, step=1)
    S.waktu_per_soal = c2.number_input("Waktu per soal (detik)", min_value=3, max_value=120,
                                       value=S.waktu_per_soal, step=1)
    S.tukar = st.checkbox("Acak posisi angka (mis. 3 + 7 dan 7 + 3)", value=S.tukar)

    if S.angka:
        lo, hi = RENTANG_LAWAN[S.lawan]
        contoh = ", ".join(f"{a} + {lo} … {a} + {hi}" for a in sorted(S.angka))
        st.info(f"Soal yang akan muncul: {contoh}")

    if st.button("▶️ Mulai", type="primary", disabled=not S.angka, width="stretch"):
        mulai_kuis()
        st.rerun()


# ---------------------------------------------------------------------------
# Halaman 2: kuis (soal satu per satu)
# ---------------------------------------------------------------------------
# Skrip di browser: hitung mundur, fokus otomatis ke kotak jawaban, dan kirim otomatis saat waktu habis.
# Dipasang sekali per halaman. Hitung mundur berjalan di browser, jadi tidak perlu bolak-balik ke server
# setiap detik (sebelumnya inilah yang kadang membuat kotak jawaban tidak muncul).
SKRIP_KUIS = """
<script>
if (!window.__kuisBerjalan) {
  window.__kuisBerjalan = true;
  let soalAktif = null, batas = 0, total = 1, sudahKirim = false;
  setInterval(() => {
    const t = document.querySelector('.timer[data-q]');
    if (!t) { soalAktif = null; return; }
    const q = t.dataset.q;
    if (q !== soalAktif) {               // soal baru: mulai hitung mundur dari sisa waktu dari server
      soalAktif = q;
      total = parseFloat(t.dataset.total);
      batas = performance.now() + parseFloat(t.dataset.sisa) * 1000;
      sudahKirim = false;
    }
    const sisa = Math.max(0, (batas - performance.now()) / 1000);
    const frac = sisa / total;
    const warna = frac > 0.5 ? '#3BB273' : (frac > 0.25 ? '#E4A72E' : '#E4572E');
    const bar = t.querySelector('.isi'), angka = t.querySelector('.angka');
    if (bar) { bar.style.width = (frac * 100) + '%'; bar.style.background = warna; }
    if (angka) { angka.textContent = Math.ceil(sisa) + ' detik'; angka.style.color = warna; }

    const input = document.querySelector('input[aria-label="Jawabanmu"]');
    if (input) {
      input.setAttribute('inputmode', 'numeric');
      input.setAttribute('autocomplete', 'off');
      const aktif = document.activeElement;
      if (!aktif || aktif === document.body) input.focus();
    }
    if (sisa <= 0 && !sudahKirim) {      // waktu habis: kirim form, server mencatat "Waktu habis"
      const tombol = document.querySelector('[data-testid="stFormSubmitButton"] button');
      if (tombol) { sudahKirim = true; tombol.click(); }
    }
  }, 100);
}
</script>
"""


def halaman_kuis():
    a, b = S.soal[S.idx]
    total = len(S.soal)
    st.progress(S.idx / total, text=f"Soal {S.idx + 1} dari {total}")

    if S.umpan_balik:
        teks, warna = S.umpan_balik
        st.markdown(f"<div class='feedback' style='color:{warna}'>{teks}</div>", unsafe_allow_html=True)

    st.markdown(f"<div class='nomor'>Soal nomor {S.idx + 1}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='soal'>{a} + {b} = ?</div>", unsafe_allow_html=True)

    sisa = max(0.0, S.waktu_per_soal - (time.time() - S.mulai_soal))
    st.markdown(
        f"""<div class='timer' data-q='{S.idx}' data-sisa='{sisa:.2f}' data-total='{S.waktu_per_soal}'>
              <div class='jalur'><div class='isi' style='width:{sisa / S.waktu_per_soal * 100:.0f}%'></div></div>
              <div class='waktu'>⏱️ <span class='angka'>{sisa:.0f} detik</span></div>
            </div>""",
        unsafe_allow_html=True,
    )
    # Tekan Enter di kotak jawaban langsung mengirim jawaban (tombol Jawab tetap ada).
    with st.form(key=f"form_{S.idx}", clear_on_submit=True, border=False, enter_to_submit=True):
        teks = st.text_input("Jawabanmu", placeholder="Ketik jawaban lalu tekan Enter",
                             max_chars=3, key=f"jawab_{S.idx}")
        kirim = st.form_submit_button("✅ Jawab", type="primary", width="stretch")

    st.html(SKRIP_KUIS, unsafe_allow_javascript=True)

    if kirim and S.idx < len(S.soal):
        terlambat = time.time() - S.mulai_soal >= S.waktu_per_soal - 0.3
        teks = (teks or "").strip()
        if terlambat:
            catat(None, habis_waktu=True)
            st.rerun()
        elif not teks.isdigit():
            S.umpan_balik = ("✏️ Ketik angka dulu, ya!", "#2E86AB")
            st.rerun()
        else:
            catat(int(teks))
            st.rerun()

    if st.button("⏹️ Berhenti", help="Akhiri latihan dan lihat hasil soal yang sudah dikerjakan"):
        S.fase = "selesai"
        st.rerun()


# ---------------------------------------------------------------------------
# Halaman 3: ringkasan evaluasi
# ---------------------------------------------------------------------------
def halaman_selesai():
    st.title("🏁 Hasil Latihan")
    df = pd.DataFrame(S.hasil)
    if df.empty:
        st.info("Belum ada soal yang dikerjakan.")
    else:
        n = len(df)
        benar = int((df["Status"] == "Benar").sum())
        salah = int((df["Status"] == "Salah").sum())
        habis = int((df["Status"] == "Waktu habis").sum())
        nilai = round(benar / n * 100)
        dijawab = df[df["Status"] != "Waktu habis"]
        rata = dijawab["Waktu (detik)"].mean() if not dijawab.empty else None
        rata_benar = df[df["Status"] == "Benar"]["Waktu (detik)"].mean() if benar else None

        bintang = "⭐⭐⭐" if nilai >= 90 else ("⭐⭐" if nilai >= 70 else ("⭐" if nilai >= 50 else ""))
        pesan = ("Luar biasa!" if nilai >= 90 else "Bagus sekali!" if nilai >= 70
                 else "Terus berlatih, ya!" if nilai >= 50 else "Ayo coba lagi, pasti bisa!")
        st.markdown(f"<div class='soal' style='font-size:64px'>Nilai {nilai} {bintang}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='feedback' style='color:#2E86AB'>{pesan}</div>", unsafe_allow_html=True)

        c = st.columns(4)
        c[0].metric("Benar", f"{benar}/{n}")
        c[1].metric("Salah", salah)
        c[2].metric("Waktu habis", habis)
        c[3].metric("Total waktu", f"{df['Waktu (detik)'].sum():.0f} dtk")

        st.subheader("⚡ Kecepatan")
        k = st.columns(3)
        k[0].metric("Rata-rata menjawab", f"{rata:.1f} dtk" if rata is not None else "–")
        k[1].metric("Rata-rata jawaban benar", f"{rata_benar:.1f} dtk" if rata_benar is not None else "–")
        if not dijawab.empty:
            tercepat = dijawab.loc[dijawab["Waktu (detik)"].idxmin()]
            k[2].metric("Tercepat", f"{tercepat['Waktu (detik)']:.1f} dtk", tercepat["Soal"], delta_color="off")
            batas = S.waktu_per_soal
            label = ("Sangat cepat 🚀" if rata <= batas / 3 else "Cepat 👍" if rata <= batas * 2 / 3
                     else "Masih perlu dilatih 🐢")
            st.write(f"Kecepatan rata-rata: **{label}** (batas waktu {batas} detik per soal)")

        st.caption("Waktu menjawab tiap soal (detik)")
        st.bar_chart(df.set_index("No")["Waktu (detik)"])

        st.subheader("📊 Per angka")
        per = (df.groupby("Angka")
                 .agg(Soal=("Status", "size"),
                      Benar=("Status", lambda s: int((s == "Benar").sum())),
                      **{"Rata-rata waktu (dtk)": ("Waktu (detik)", "mean")})
                 .reset_index())
        per["Ketepatan"] = (per["Benar"] / per["Soal"] * 100).round().astype(int).astype(str) + "%"
        per["Rata-rata waktu (dtk)"] = per["Rata-rata waktu (dtk)"].round(1)
        per["Angka"] = per["Angka"].astype(str) + " + …"
        st.dataframe(per, hide_index=True, width="stretch")

        perlu = df[df["Status"] != "Benar"]
        if not perlu.empty:
            st.subheader("🔁 Perlu dilatih lagi")
            st.write(", ".join(f"{r.Soal} = {r.Kunci}" for r in perlu.itertuples()))

        st.subheader("📝 Rincian jawaban")

        # Warna latar + warna teks gelap ditulis jelas, supaya terbaca di tema terang maupun gelap.
        def warnai(row):
            latar, teks = {
                "Benar": ("#D4F4E0", "#0B5D2A"),
                "Salah": ("#FBD9D5", "#8A1C12"),
                "Waktu habis": ("#FCEBC4", "#7A4B00"),
            }[row["Status"]]
            return [f"background-color: {latar}; color: {teks}; font-weight: 600"] * len(row)

        tabel = df.drop(columns=["Angka"]).copy()
        tampil = tabel.style.apply(warnai, axis=1).format(
            {"Waktu (detik)": "{:.1f}",
             "Status": lambda s: {"Benar": "✅ Benar", "Salah": "❌ Salah", "Waktu habis": "⏰ Waktu habis"}[s]})
        st.dataframe(tampil, hide_index=True, width="stretch")
        st.download_button("⬇️ Unduh hasil (CSV)", df.drop(columns=["Angka"]).to_csv(index=False),
                           file_name=f"hasil_latihan_{S.user}_{time.strftime('%Y%m%d_%H%M')}.csv", mime="text/csv")

    b1, b2 = st.columns(2)
    if b1.button("🔄 Ulangi (pengaturan sama)", type="primary", width="stretch"):
        mulai_kuis()
        st.rerun()
    if b2.button("⚙️ Ubah pengaturan", width="stretch"):
        S.fase = "atur"
        st.rerun()


# ---------------------------------------------------------------------------
if not S.user or S.user not in daftar_user():
    S.user = None
    halaman_login()
else:
    {"atur": halaman_atur, "kuis": halaman_kuis, "selesai": halaman_selesai}[S.fase]()
