# Sunlight Tropical Dream (ICE 2026) — Slide 4 "Culture Insight"

Relayout satu slide dari pitch deck klien (`build_slide4.py SRC.pptx OUT.pptx WORKDIR [A|B|C|D]`, default A).
Dunia brand tetap: latar tropis oranye, Poppins / Poppins Black, navy `#0C2667`, sorotan merah `#CC0000` untuk "necessary evil",
judul ber-highlight putih, label "Culture Insight", dan logo tidak diubah.

Perubahan
- Layout lama (kotak quote, pill segmen, dan avatar tersebar) diganti **lima kolom sejajar, satu per responden**, urut tahap hidup:
  tinggal dengan orang tua → tinggal sendiri (ngekost/apart) → newly weds → menikah belum punya anak (segmen baru) → keluarga.
- Tiap kolom: pill segmen → slot foto bundar + nama, umur, pekerjaan → bubble chat (ekor ke foto) berisi kutipan verbatim
  dari pengguna, frasa kunci dicetak tebal putih di atas sorotan merah. Semua bubble satu tinggi (diukur dengan metrik Poppins).
- Gaya terpilih **A · Frosted glass**: tiap responden di panel kaca (putih 30% + garis putih 70%), pill segmen navy,
  bubble putih dengan bayangan lembut. Opsi B (navy chat), C (kartu chat app), D (garis tahap hidup) tetap bisa dibangun
  dengan argumen gaya; perbandingannya di `style-options.jpg`.
- Slot foto = gambar placeholder ber-crop elips: klik kanan → *Change Picture* tetap bundar.
- Gambar avatar lama (`p:pic`) ikut dihapus; speaker notes diisi ringkasan lima responden.
- Judul dan sub-judul disusun ulang agar tidak bertumpuk; pertanyaan penutup jadi satu baris ("more" tetap bergaris bawah).

Kutipan responden: Vincent (28), Natya (28), Tanvis (26), Syifa (29), Rikha (29) — diberikan pengguna dari wawancara.
