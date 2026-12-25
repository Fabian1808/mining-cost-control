# Guía de despliegue: GitHub + Streamlit Community Cloud

Esta guía deja el proyecto publicado en internet con una URL pública para compartir
en LinkedIn, GitHub y el CV. El dashboard se despliega gratis en **Streamlit
Community Cloud**, que se conecta directamente a un repositorio de GitHub.

> Todos los datos son sintéticos. No subas información real de ninguna empresa.

---

## 1. Antes de publicar

Verifica que estás en la raíz del proyecto:

```bash
cd ~/Documentos/projects/mining-cost-control
Get-ChildItem
```

Debes ver `app/`, `src/`, `data/`, `requirements.txt`, `run_all.py` y `README.md`.

Prueba localmente el dashboard:

```powershell
python -m streamlit run app/Home.py
```

Abre `http://localhost:8501` y navega por las 10 páginas. Cierra con `Ctrl+C`.

### Sobre los datos en GitHub

El `.gitignore` **sí versiona** los Parquet de `data/raw`, `data/processed` y los
reportes de `data/exports` para que la demo funcione sin ejecutar el pipeline.
Son ~34 MB, no hay archivos mayores a 100 MB y todos los datos son ficticios.
Los CSV de muestra se excluyen para no duplicar información.

---

## 2. Crear el repositorio en GitHub

1. Entra a [github.com/new](https://github.com/new).
2. Nombre sugerido: **`mining-cost-control`**.
3. Visibilidad: **Public** (Streamlit Community Cloud gratuito requiere repo público).
4. **No** marques “Add a README”, “Add .gitignore” ni “Choose a license”: el
   proyecto ya los incluye. Así evitas conflictos en el primer push.
5. Crea el repositorio y copia la URL, por ejemplo:
   `https://github.com/Fabian1808/mining-cost-control.git`.

### Subir el proyecto (si aún no está en GitHub)

```bash
cd ~/Documentos/projects/mining-cost-control

git init
git add .
git commit -m "feat: sistema de control de costos, presupuestos y forecast UM-ANDINA"
git branch -M main
git remote add origin https://github.com/Fabian1808/mining-cost-control.git
git push -u origin main
```

Si GitHub te pide autenticación, usa el navegador (Git Credential Manager) o un
Personal Access Token como contraseña. Si el remoto ya existe:

```powershell
git remote set-url origin https://github.com/Fabian1808/mining-cost-control.git
git push -u origin main
```

Si creaste el repo con README o licencia desde la web:

```powershell
git pull --rebase origin main
git push -u origin main
```

Verifica que los datos sí se subieron:

```powershell
git ls-files data | Measure-Object
```

Debe listar decenas de archivos `.parquet`, `.json` y `.duckdb`.

---

## 3. Desplegar en Streamlit Community Cloud

1. Entra a [share.streamlit.io](https://share.streamlit.io).
2. Inicia sesión con **GitHub** y autoriza el acceso a tus repositorios.
3. Pulsa **Create app** / **New app**.
4. Elige **“Yup, I have an app”**.
5. Completa:

| Campo | Valor |
|---|---|
| Repository | `Fabian1808/mining-cost-control` |
| Branch | `main` |
| Main file path | `app/Home.py` |
| App URL (opcional) | `mining-cost-control` |

6. En **Advanced settings** selecciona **Python 3.12** (también está fijado en
   `runtime.txt`). No necesitas secrets ni variables de entorno.
7. Pulsa **Deploy** y espera 2–5 minutos mientras instala `requirements.txt`.
8. Cuando termine, copia la URL pública. La URL actual de este proyecto es:

```text
https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/
```

La primera carga puede tardar. Si la app queda inactiva, Streamlit la “duerme”;
al entrar de nuevo se reactiva en unos segundos.

---

## 4. Actualizar los enlaces del proyecto

Cuando Streamlit Cloud te entregue la URL pública, añádela a estos archivos:

- `README.md`: sección de demo pública.
- `docs/linkedin.md`: enlace de la demo.

Ejemplo de encabezado del README:

```markdown
**Demo en vivo:** [abrir dashboard](https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/) ·
**Código fuente:** [github.com/Fabian1808/mining-cost-control](https://github.com/Fabian1808/mining-cost-control)
```

Luego publica los cambios:

```powershell
git add README.md docs/linkedin.md
git commit -m "docs: agrega demo online y enlaces del repositorio"
git push
```

Streamlit Cloud redespliega automáticamente en cada push a `main`.

---

## 5. Presentar el repositorio en GitHub

En la página principal del repo pulsa el engranaje de **About** y completa:

- **Description:**
  `Sistema end-to-end de control de costos, presupuestos y forecast para una mina subterránea ficticia. Python, DuckDB, Streamlit y Plotly.`
- **Website:** la URL de Streamlit Cloud.
- **Topics:**
  `python`, `streamlit`, `plotly`, `duckdb`, `pandas`, `mining`, `cost-control`,
  `budgeting`, `forecasting`, `data-analysis`, `business-intelligence`, `portfolio`.

Recomendaciones adicionales:

- Fija el repositorio en tu perfil (**Pin**).
- Añade una **social preview** en Settings → General → Social preview (usa
  `docs/capturas/01_resumen_ejecutivo.jpeg`).
- Verifica que la pestaña **Actions** muestre el workflow `CI` en verde.
- Revisa que el README se vea bien en GitHub, incluidas las capturas.

---

## 6. Publicar en LinkedIn

Usa el texto de [`docs/linkedin.md`](linkedin.md). Antes de publicar:

1. Confirma que los enlaces de la demo y del repositorio estén actualizados.
2. Adjunta 2–3 capturas: Resumen Ejecutivo, Forecast y Evaluación de Proyectos.
3. Menciona explícitamente que los datos son **100 % sintéticos**.
4. Deja el enlace al repositorio también en el primer comentario.
5. Responde los comentarios con una explicación breve del hallazgo principal:
   materiales y repuestos explican el 59 % de la desviación YTD.

Texto sugerido para el primer comentario:

```text
Demo interactiva: https://mining-cost-control-cpvrkxwkx7hgxtdbi5eir2.streamlit.app/
Código y documentación: https://github.com/Fabian1808/mining-cost-control

Todo el dataset es sintético y reproducible con seed=42. El proyecto incluye
pipeline completo, cubo dimensional, forecast con backtesting, evaluación de
proyectos con Monte Carlo, dashboard de 10 páginas y reportes Excel/PPT.
```

---

## 7. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError` al abrir la app | Falta una dependencia en `requirements.txt` | Añádela, haz commit y push; Streamlit reinstala |
| La app dice “Sin datos” | Los Parquet no se subieron a GitHub | Revisa `git ls-files data`; ajusta `.gitignore` y vuelve a subir |
| `FileNotFoundError: app/Home.py` | Main file path incorrecto | Usa exactamente `app/Home.py` |
| Error de versión de Python | Streamlit usó otra versión | Revisa `runtime.txt` (`python-3.12`) o Advanced settings |
| `streamlit` no se reconoce o falla el launcher | Instalación local inconsistente | Usa `python -m streamlit run app/Home.py` |
| La app tarda en abrir | Está dormida o instalando | Espera 30–60 s y recarga |
| Cambios no aparecen | Push a otra branch | Haz push a `main` y revisa los logs de Streamlit |

Para ver errores detallados: en Streamlit Cloud abre **Manage app** → **Logs**.

---

## 8. Alternativas de despliegue

Si más adelante quieres otra plataforma:

- **Hugging Face Spaces** (SDK Streamlit): crea un Space público y sube el repo.
- **Render / Railway**: comando de inicio
  `streamlit run app/Home.py --server.port $PORT --server.address 0.0.0.0`.
- **VPS propio**: usa Docker o un servicio systemd detrás de Nginx.

Para este portafolio, Streamlit Community Cloud es la opción más simple y gratuita.

---

## 9. Checklist final

- [ ] Repo público en GitHub con README, licencia y CI en verde.
- [ ] `data/` con los Parquet versionados.
- [ ] App desplegada en Streamlit Cloud y probada en incógnito.
- [ ] URL de demo añadida en README y LinkedIn (repo ya enlazado).
- [ ] Capturas visibles en el README de GitHub.
- [ ] About del repo con descripción, website y topics.
- [ ] Post de LinkedIn con 2–3 imágenes, enlaces y aviso de datos sintéticos.
- [ ] Repositorio fijado en el perfil.
