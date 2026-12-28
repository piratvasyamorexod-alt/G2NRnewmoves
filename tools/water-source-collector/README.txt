G2NR Water Sources — сбор исходных анимаций для переходов вода/суша

1. Распакуйте архив.
2. Скопируйте G2NR_WaterSources.exe в папку Gothic, где находятся Data и System.
3. Запустите EXE. Он создаст рядом G2NR_WaterSources_*.zip.
4. Отправьте получившийся ZIP в наш чат.

Или перетащите папку Gothic на exe.

Сборщик только читает каталоги .vdf/.mod в папке Data и извлекает выбранные
HUMANS*.MAN с плаванием, переходами вброд и соответствующие HUMANS.MSB/MDH.
Он не меняет никакие игровые файлы, не использует интернет и не устанавливает
плагин. Исходный код main.go приложен. Можно вместо сборщика просто отправить
KM_Anims.mod / Anims_Addon.vdf, если размер позволит.

Windows EXE скомпилирован под x64; исходник проверен в Linux на тестовом VDF.

v2: поддержка стандартного VDF (80) и Union ZippedStream (160).
В manifest.txt записываются внутренние timestamps архивов, флаги,
список VDF из [FILES] игровых INI, а также пропущенные битые записи.
Это кандидаты, а не определение активного профиля GothicStarter.
Не нужно запускать повторно, если ZIP от первого сборщика содержит все
нужные кадры и графы из активного мода.

Формат ZippedStream сверен с ZenKit, src/Vfs.cc:
https://github.com/GothicKit/ZenKit/blob/main/src/Vfs.cc
Правила монтирования:
https://gothic-modding-community.github.io/gmc/zengin/general_info/vdfs/#loading
