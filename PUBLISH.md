# Публикация на GitHub Pages

1. Распакуйте проект. Рядом с `index.html` должны лежать четыре JSON-каталога и каталог `assets/`.
2. Выполните `python3 cache_media.py`. Готовые изображения уже включены. Восстановление отсутствующих файлов требует доступа к интернету и пакета Pillow. Для PDF-оригиналов также нужен PyMuPDF.
3. Выполните `python3 sync_data.py`. Скрипт проверяет ссылки между каталогами и формирует CSV и локальный JavaScript-каталог. Затем запустите `python3 build_book.py` (требуется Pillow), чтобы пересобрать `index.html`.
4. Опубликуйте содержимое папки в корне ветки `main` репозитория `SherVonemes/long-story-short`, включая `.nojekyll`.
5. На GitHub откройте Settings → Pages → Deploy from a branch, выберите `main` и `/ (root)`, сохраните настройку.
6. После завершения Pages build and deployment откройте https://shervonemes.github.io/long-story-short/. Проверьте навигацию по главам, таблицы под графиками, загрузку CSV и просмотр материалов «Контекст эпохи» на широком и мобильном экранах.
