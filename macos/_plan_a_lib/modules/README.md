# modules/

Letakkan APK modul **Play Billing 9.1.0** di sini, nama file harus:

```
_plan_a_lib/modules/module_910.apk
```

## Kenapa file ini tidak ada di repo

File ini adalah komponen proprietary milik Google, hak ciptanya bukan milik proyek ini, jadi tidak dimasukkan ke repo (`.gitignore` sudah mengecualikan `*.apk`).

## Cara menyiapkan

Pilih salah satu:

1. Ekstrak library penagihan versi yang sesuai dari lingkunganmu sendiri, ganti namanya menjadi `module_910.apk`, lalu letakkan di direktori ini
2. Arahkan langsung ke file milikmu dengan parameter:

   ```bash
   ./.venv/bin/python _plan_a_lib/multiline_ultra.py \
       --billing-module-source /path/to/your/module_910.apk --stage inspect
   ```

## Kalau file ini tidak ada, apa yang terjadi

```
== Modul penagihan ==
   [X]  _plan_a_lib/modules/module_910.apk tidak ada
   ... file ini wajib ada (Billing 9.1.0), seluruh folder harus disalin lengkap
```

Pemeriksaan `--env` akan langsung melaporkan item ini, dan pemindaian/pembukaan checkout tidak akan dilanjutkan.
