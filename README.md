# talent-ia.com · versión 2 (octubre de 2026)

Nueva web de Talent-ia según la estrategia de reposicionamiento 2026–2029.

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `site/` | Web estática lista para publicar: 20 páginas, `assets/`, `staticwebapp.config.json`, `sitemap.xml`, `robots.txt`. |
| `api/` | Azure Function `POST /api/contacto` (Node 20) que guarda los formularios en Azure Table Storage. |
| `generador/` | `build.py` regenera todas las páginas con cabecera y pie comunes. Los textos se editan ahí. |
| `ci/` | Workflow de Static Web Apps con `app_location: site` y `api_location: api`. Cópialo a `.github/workflows/` en el repo, sustituyendo el actual. |

## Cómo publicarla

1. En una rama nueva del repo `talent-ia-web`, borra los ficheros antiguos de la raíz (`index.html`, `style.css`, `noticias.html`, imágenes) y copia el contenido de esta carpeta.
2. Abre un pull request contra `main`: Static Web Apps crea un entorno de vista previa con su propia URL.
3. Revisa la vista previa y fusiona. El workflow despliega en producción.

`noticias.html` y `articulos.html` redirigen a `/ideas.html` (301). Las rutas limpias funcionan: `/empresas`, `/diagnostico-360`, etc.

## Formulario de contacto

Hasta que la API esté configurada, los formularios muestran el mensaje para copiarlo y enviarlo a hola@talent-ia.com.

1. Crea una cuenta de almacenamiento (por ejemplo `sttalentiaweb` en Spain Central).
2. En la Static Web App: Configuración › Variables de entorno › `CONTACTOS_CONNECTION` = cadena de conexión de esa cuenta.
3. Los mensajes quedan en la tabla `contactos`, con partición por año-mes. Se pueden revisar con Azure Storage Explorer o conectar a Power Automate para recibir un aviso por correo.

## Regenerar las páginas

```bash
python generador/build.py site
```

Requiere Python 3.10 o superior. Los datos del territorio (`generador/data/`) son el padrón del INE 2010–2025, las coordenadas de OpenStreetMap y el potencial solar de PVGIS, copiados del repositorio Portal APEA. El script se detiene si la suma de municipios no da 159.887 habitantes en 2025.

## Pendiente antes de publicar

- Confirmar la razón social exacta (`RAZON` en `generador/build.py`). Ahora: Talent Iosense IA, S.L.
- Permiso de APEA: la web describe el gemelo energético sin nombrarla («una entidad pública provincial»).
- Revisar el artículo «Ávila en datos nº 1» antes de publicarlo.
- Revisar con asesoría legal el cambio en la política de privacidad (formularios y Diagnóstico 360°).
- Comprobar que brujularural.es está publicado: la web enlaza a él.
