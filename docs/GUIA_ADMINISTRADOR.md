# FC10 · La enciclopedia de la historia del fútbol

FC10 es un archivo digital de campeones, premios, jugadores, clubes y competiciones, con historias escritas
en Markdown. Está hecho con **Python + Streamlit + Pandas**; no necesita servidor de base de datos.

## 1. Instalación (Windows)

1. Instala Python 3.10 o superior desde python.org (marca «Add python.exe to PATH»).
2. Abre una terminal en la carpeta del proyecto y ejecuta:

```
py -m pip install -r requirements.txt
```

## 2. Ejecutar el sitio

```
py -m streamlit run app.py
```

Se abre en `http://localhost:8501`. Los cambios en `content/` y `data/` aparecen solos en unos 30 segundos
(o al recargar la página).

Para revisar que todo el contenido esté bien **sin abrir el sitio**:

```
py check_content.py
```

Para correr las pruebas automáticas:

```
py -m pip install -r requirements-dev.txt
py -m pytest
```

## 2.1 Vista previa sin instalar nada

`site/index.html` es **una copia estática del sitio**: se abre con doble clic en el navegador (Chrome, Edge, Firefox),
sin Python ni Streamlit. Tiene las cinco secciones, pestañas, tarjetas, historias, perfiles, estadísticas y buscadores.
Para regenerarla después de cambiar datos o contenido:

```
py export_static.py
```

Es una vista previa del mismo diseño y datos; el sitio editable y completo sigue siendo `app.py` (Streamlit).
Esta copia también sirve para publicarse en cualquier hosting estático (por ejemplo GitHub Pages).

## 3. Estructura de carpetas

```
app.py                  Punto de entrada y enrutador
check_content.py        Diagnóstico de datos y contenido para el administrador
config/settings.py      Rutas, colores, colecciones, enlace del formulario, opciones del logo
data/                   Base de datos (CSV es la fuente principal; el XLSX es su equivalente)
  original/             Copia intacta de la base original + huellas SHA-256 (no editar)
assets/                 logo_fc10.png (oficial, no se modifica) e imágenes del sitio
  home/ collections/ players/ clubs/ competitions/
  CREDITOS.md           Registro de autor y licencia de cada imagen real
content/
  articles/<slug>/article.md (+ images/)
  players/<slug>/profile.md
  clubs/<slug>/profile.md
  competitions/<slug>/profile.md
  _plantillas/          Copias de partida para crear contenido nuevo
services/               Lógica sin interfaz: base de datos, estadísticas, Markdown, contenido
components/            HTML reutilizable (tarjetas, gráficas, navegación)
views/                  Las páginas (inicio, nosotros, palmares, estadisticas, comunidad, historia, articulo, perfil)
styles/main.css         Todo el diseño (Arial, paleta FC10, responsive)
utils/                  Texto, imágenes y enlaces
tests/                  Pruebas automáticas
```

> La carpeta se llama `views/` y no `pages/` a propósito: Streamlit trata `pages/` como un menú automático y rompería la navegación propia.

## 4. Cómo funciona (arquitectura)

- **Base de datos.** `services/database.py` lee el CSV (UTF-8 con BOM), detecta cada columna por su nombre y convierte
  cada celda `"2023 Lionel Messi"` en un registro normalizado (colección, año, etiqueta de temporada, ganador, estado).
  El texto original siempre se conserva. «No se entregó» y «Por confirmar» se tratan como estados, no como ganadores.
  Si hay varios ganadores separados por « / », se cuentan para cada uno.
- **Artículos.** Cada carpeta de `content/articles/` con un `article.md` se descubre sola. No hay lista que mantener.
- **Imágenes.** Se leen de disco, se reducen a 1600 px si son más grandes y se incrustan. Si falta una imagen se muestra
  un marcador limpio. Las rutas que intenten salir de la carpeta del artículo se bloquean.
- **Enlaces internos.** Toda la navegación vive en la URL (`?p=articulo&s=slug`). En Markdown se escriben como
  `fc10:player/slug`; si el destino no existe, el texto se muestra sin enlace (nunca un enlace roto).
- **Perfiles.** Jugadores, clubes y competiciones usan la misma plantilla y se enlazan con los artículos mediante los
  campos `players`, `clubs` y `competitions`.

## 5. Agregar un artículo (sin tocar el código)

1. Copia `content/_plantillas/article.md` a `content/articles/<slug>/article.md`.
   El `<slug>` es el nombre de la carpeta: solo minúsculas, números y guiones (`real-madrid-champions-2024`).
2. Crea `content/articles/<slug>/images/` y coloca las fotos.
3. Edita los metadatos de arriba del archivo:

| Campo | Para qué sirve |
|---|---|
| `title`, `subtitle`, `category`, `subject` | Título, subtítulo, categoría y protagonista |
| `date` | Fecha de publicación `AAAA-MM-DD` |
| `main_image` | Imagen principal, p. ej. `images/01-portada.jpg` |
| `players`, `clubs`, `competitions` | Slugs de los perfiles relacionados |
| `tags` | Etiquetas: `[Balón de Oro, Argentina]` |
| `records` | Ediciones del palmarés a las que pertenece: `balon-de-oro:2023`. **Esto conecta el botón «Ver la historia».** |
| `related` | Slugs de otros artículos a recomendar |
| `draft: true` | Oculta el artículo mientras lo preparas |

Colecciones válidas para `records`: `balon-de-oro`, `bota-de-oro`, `liga-mx`, `champions-league`, `balon-de-oro-femenino`.

4. Escribe el texto en Markdown: `#`/`##`/`###`, **negritas**, *cursivas*, listas, citas `>`, enlaces, e imágenes con pie de foto:

```
![Texto alternativo](images/01-portada.jpg "Pie de foto. Crédito: autor / licencia")
```

   Las imágenes salen **exactamente donde las escribes**, sin importar su nombre de archivo.
5. Enlaces internos: `[Messi](fc10:player/lionel-messi)`, `[Balón de Oro](fc10:competition/balon-de-oro)`,
   `[otra historia](fc10:article/otro-slug)`, `[edición 2023](fc10:record/balon-de-oro/2023)`.
6. Termina siempre con una sección `## Fuentes`. `py check_content.py` te avisa si falta.

Hay un artículo completo de ejemplo en `content/articles/messi-balon-de-oro-2023/`.

## 6. Agregar perfiles

Copia la plantilla correspondiente de `content/_plantillas/` (`player.md`, `club.md` o `competition.md`) a
`content/players/<slug>/profile.md` (o `clubs/`, `competitions/`) y llena los campos. Coloca la imagen
(`portrait.jpg` o `logo.png`) en la misma carpeta, o en `assets/players/`, `assets/clubs/`, `assets/competitions/`.

Si la carpeta de una competición se llama igual que una colección (`balon-de-oro`, `bota-de-oro`, `liga-mx`,
`champions-league`), su perfil muestra automáticamente los ganadores del archivo.

## 7. Cambiar imágenes del sitio

Basta con **reemplazar el archivo** (jpg, png o webp), sin tocar el código:

| Imagen | Archivo |
|---|---|
| Foto principal de la portada | `assets/home/hero.jpg` |
| Imagen de la introducción | `assets/home/intro.jpg` |
| Imagen de «Nosotros» | `assets/home/nosotros.jpg` |
| Tarjeta de cada colección | `assets/collections/balon-de-oro.jpg`, `bota-de-oro.jpg`, `champions-league.jpg`, `liga-mx.jpg` |

Mientras no existan se ven marcadores limpios. **Registra autor y licencia de cada imagen real en `assets/CREDITOS.md`.**

## 8. Editar la base de datos

1. Edita `data/FC10_base_datos.csv` (con Excel o un editor de texto; guarda como **CSV UTF-8**).
2. Formato de cada celda: `<año> <ganador>`, por ejemplo `2027 Nombre Apellido`. Ganadores compartidos: `2014 A / B`.
   También se aceptan `Apertura 2026 Club`, `Verano 2026 Club` o temporadas `1999-2000 Club` (el año de referencia es el de la final).
3. Mantén el XLSX equivalente si lo usas (`py check_content.py` lo verifica).
4. **Balón de Oro Femenino:** crea `data/FC10_balon_de_oro_femenino.csv` con una columna llamada
   `Ganadoras de Balón de Oro Femenino` y celdas `<año> <nombre>`. La opción «Femenino» se llena sola.
   FC10 no incluye esos registros hasta que estén verificados.
5. `data/original/` conserva la base tal como se recibió. No la modifiques.

## 9. Solución de problemas

| Síntoma | Qué hacer |
|---|---|
| `py` no se reconoce | Reinstala Python marcando «Add python.exe to PATH» o usa `python` |
| «No se pudo cargar el archivo» | Ejecuta `py check_content.py`: indica la fila o el archivo con el problema |
| Un artículo no aparece | Revisa que la carpeta tenga `article.md`, un slug válido y que no tenga `draft: true` |
| Una imagen sale como «Imagen pendiente» | La ruta en el Markdown no coincide con el archivo (mayúsculas, extensión) |
| Los cambios no se ven | Espera ~30 s o recarga con F5 |
| Acentos mal escritos | Guarda el CSV como UTF-8 |

## 10. Publicación futura

**Subir a GitHub:** crea un repositorio y sube la carpeta completa (el `.gitignore` ya excluye lo innecesario).

**Publicar:** el camino más directo es Streamlit Community Cloud (conecta el repositorio y elige `app.py`).
Para dominio propio puedes usar cualquier hosting que ejecute Python.

**Límites de Streamlit (importante):**
- Las páginas se identifican con parámetros (`?p=articulo&s=slug`), no con rutas limpias como `/articulo/slug`.
- El contenido se genera en el navegador con JavaScript, por lo que los buscadores lo indexan peor que un sitio tradicional.
- Streamlit no permite fijar `<meta description>`, Open Graph ni un `sitemap.xml` desde la aplicación; eso requiere el hosting o un proxy.
- Lo que sí está hecho: título de pestaña distinto por página y artículo, un único `h1` por página, textos alternativos en las imágenes y slugs descriptivos.
- Si el posicionamiento en buscadores pasa a ser prioridad, la migración natural es un generador de sitio estático o un framework web que reutilice `services/` y `content/`. Eso cambiaría la tecnología y requeriría tu aprobación.
- Cada navegación entre páginas recarga la sesión de Streamlit; es normal y la caché lo hace rápido.

## 11. Principios de contenido

Nunca inventar ganadores, fechas, marcadores, citas ni biografías. Todo artículo y perfil debe citar fuentes y estar
escrito con palabras propias. Lo no verificado se marca como tal.
