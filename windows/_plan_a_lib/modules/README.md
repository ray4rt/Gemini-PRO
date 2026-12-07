# modules/

Letakkan APK modul **Play Billing 9.1.0** di sini, nama filenya harus:

```
_plan_a_lib/modules/module_910.apk
```

## Kenapa file ini tidak ada di repositori

Ini komponen proprietary Google, hak ciptanya bukan milik proyek ini, jadi tidak dimasukkan ke repo (`.gitignore` sudah mengecualikan `*.apk`).

## Cara menyiapkan

Pilih salah satu:

1. Ekstrak library penagihan versi yang sesuai dari lingkunganmu sendiri, ganti namanya menjadi `module_910.apk`, lalu letakkan di direktori ini
2. Arahkan langsung ke filemu sendiri lewat parameter:

   ```bash
   ./.venv/bin/python _plan_a_lib/multiline_ultra.py \
       --billing-module-source /path/to/your/module_910.apk --stage inspect
   ```

## Apa yang terjadi kalau file ini tidak ada

```
== Modul penagihan ==
   [X]  _plan_a_lib/modules/module_910.apk tidak ada
   ... File ini wajib ada (Billing 9.1.0), seluruh folder harus disalin secara utuh
```

Pemeriksaan mandiri `--env` akan langsung melaporkan item ini, dan pemindaian/pembukaan kasir tidak akan berlanjut.
