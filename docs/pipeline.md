# Pipeline CI/CD con GitHub Actions

Documento de una página: qué hace cada etapa, cómo fluye el trabajo entre ellas y
por qué está construido así.

## Flujo

```mermaid
flowchart LR
    P[push a main] --> B[build]
    B -->|artefacto dist/app.zip| T1[test py3.11]
    B -->|artefacto dist/app.zip| T2[test py3.12]
    B -->|artefacto dist/app.zip| T3[test py3.13]
    T1 --> D[deploy]
    T2 --> D
    T3 --> D
    D -->|GitHub Release + environment production| R[artefacto publicado]
```

Disparador: `on.push.branches: [main]`, más `workflow_dispatch` para poder
repetir el pipeline a mano. `concurrency` agrupa por rama y cancela la ejecución
anterior, de modo que sólo el último push ocupa los runners.

## Etapas

### 1. `build`

- Instala Python mediante la **acción compuesta reutilizable**
  `.github/actions/setup-app`, que además resuelve la versión de la aplicación
  desde `app/__init__.py` y la expone como output `version`.
- Valida las fuentes con `python -m compileall -q app tests`: es un chequeo
  barato que falla antes que el empaquetado si hay un error de sintaxis.
- Empaqueta con la stdlib (`python -m zipfile -c dist/app.zip app`) y calcula el
  `sha256` del artefacto, que queda en el log y en el resumen del job.
- Publica el artefacto `app-bundle` con `actions/upload-artifact` (retención 7
  días) y escribe una tabla en `$GITHUB_STEP_SUMMARY`.

### 2. `test`

- Depende de `build` (`needs: build`) y se ejecuta en matriz:
  Python **3.11, 3.12 y 3.13**, con `fail-fast: false` para ver el resultado de
  todas las versiones aunque una falle.
- Descarga `app-bundle`, lo descomprime y ejecuta la suite con
  `PYTHONPATH=<unpacked>:<repo>`. El artefacto va **primero** en el `PYTHONPATH`,
  así que los tests importan el código empaquetado y no el del checkout: se
  verifica lo que se va a desplegar, no lo que se cree que se empaquetó.
- La suite usa sólo `unittest` (sin `pytest` ni instalación de dependencias) y
  cubre comportamiento observable: códigos de salida, `stdout`/`stderr` exactos,
  empates en el ranking, límites de `--top`, lectura por `stdin` y la garantía de
  que una entrada rechazada no deja ficheros en el directorio de trabajo.

### 3. `deploy`

- `needs: [build, test]` y condición `github.ref == 'refs/heads/main' &&
  github.event_name == 'push'`: un run manual o una rama de trabajo nunca
  despliega.
- Corre en el **environment `production`**, que aporta trazabilidad en GitHub y
  permite exigir revisores si se configura una regla de protección.
- Publica el artefacto ya probado como GitHub Release etiquetada
  `v<version>-<run_number>` con `gh release create`. La URL queda como output y
  se refleja en el environment (`environment.url`).

## Decisiones de diseño (principios DevOps del enunciado)

| Principio | Cómo se cumple |
| --- | --- |
| Automatización completa | Ningún paso manual: push → build → test → deploy |
| Separación clara de etapas | Tres jobs con `needs`, cada uno con un único cometido |
| Pasos reutilizables | Acción compuesta `setup-app` compartida por build y test |
| Claridad en logs | Bloques `::group::`, resumen por job en `$GITHUB_STEP_SUMMARY`, versión y SHA-256 impresos |
| Ejecución reproducible | Cero dependencias externas, versiones de Python fijadas en matriz, artefacto identificado por hash |
| Mínimo privilegio | `permissions: contents: read` global; sólo `deploy` eleva a `contents: write` |

## Evidencias

`evidencia/` recoge la ejecución real:

- Run: https://github.com/C-Agudo/pipeline-cicd-github-actions/actions/runs/49124800726
  (build, test py3.11/3.12/3.13 y deploy en `success`).
- Release desplegada: https://github.com/C-Agudo/pipeline-cicd-github-actions/releases/tag/v1.0.0-1
- Ficheros: `run.png` y `job-build.png` / `job-test-py3.*.png` / `job-deploy.png`
  (capturas del pipeline), `logs.txt` (log completo, 1284 líneas),
  `resumen.md`, `run.json`, `jobs.tsv`, `release.txt`.
