# Verificación del tablero

La demo `web/index.html` funciona sin red. Para reconstruirla después de ejecutar el motor:

```bash
python web/build.py
```

La prueba de navegador comprueba los datos empotrados, cuatro tamaños de pantalla, cinco vistas, filtros, paginación, dos períodos, tres exportaciones CSV, respuesta sin datos, teclado, cierre del diálogo, navegación y errores de consola:

```bash
python -m pip install playwright
python -m playwright install chromium
python tests_web/check.py
```

Si Chromium está instalado por otra vía, pasá su ruta mediante `--browser`. Añadí --screenshots para regenerar las capturas en previews/. La prueba usa el archivo local, con la red desactivada y preferencia por movimiento reducido. No sustituye una prueba en dispositivos reales ni una auditoría de accesibilidad.
