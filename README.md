# FC10 · La enciclopedia de la historia del fútbol

Archivo digital de campeones, premios, jugadores, clubes y competiciones. Python + Streamlit + Pandas.

## Ver la página sin instalar nada

Abre `site/index.html` con doble clic en tu navegador.

## Ejecutar el proyecto (Windows)

```
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Se abre en http://localhost:8501.

## Agregar contenido

- **Datos:** edita `data/FC10_base_datos.csv` (formato de cada celda: `2027 Nombre Apellido`).
- **Historias:** crea `content/articles/<nombre>/article.md` (hay plantilla en `content/_plantillas/`).
- **Imágenes:** reemplaza los archivos de `assets/home/` y `assets/collections/`.
- **Revisar todo:** `py check_content.py`
- **Actualizar `site/index.html`:** `py export_static.py`

Guía completa para el administrador: [docs/GUIA_ADMINISTRADOR.md](docs/GUIA_ADMINISTRADOR.md)
