# Analizar reuniones con Claude Code

El repositorio incluye una **skill** para [Claude Code](https://code.claude.com/docs):
un archivo de instrucciones que le enseña a usar este transcriptor. Con ella, basta con
indicar un vídeo, un audio o una reunión ya grabada para obtener la transcripción y un
reporte. Es opcional: la aplicación funciona igual sin ella.

---

## Qué sale del equipo

La transcripción se hace en local, y ni el vídeo ni el audio se envían. **El texto de la
transcripción sí se envía a Anthropic**, porque Claude lo necesita para traducirlo y
analizarlo. En reuniones confidenciales conviene no usar la skill, o contar antes con el
permiso de los participantes.

---

## Preparación

**Requisitos:** la [puesta en marcha](../README.md#puesta-en-marcha) completa, con los
modelos descargados, y Claude Code instalado con la sesión iniciada.

### Usarla desde la carpeta del proyecto

No hay que instalar nada. Claude Code carga la skill al abrirse en esta carpeta:

```powershell
claude
```

En la aplicación de escritorio se consigue lo mismo desde la pestaña **Code**, eligiendo
la carpeta del proyecto en una sesión local.

### Usarla desde cualquier carpeta

La skill se copia a la carpeta personal, con la ruta del proyecto anotada. El comando se
ejecuta desde la carpeta del proyecto:

```powershell
$d = "$HOME\.claude\skills\analizar-video"; New-Item -ItemType Directory -Force $d | Out-Null; [IO.File]::WriteAllText("$d\SKILL.md", [IO.File]::ReadAllText("$PWD\.claude\skills\analizar-video\SKILL.md").Replace("la carpeta tres niveles por encima de la de esta skill", "``$PWD``"))
```

Hay que repetirlo si se mueve el proyecto o si una actualización cambia la skill.

### Comprobar que está disponible

Al escribir `/` en Claude Code, `analizar-video` debe aparecer en la lista. Si no
aparece, se cierra la sesión y se abre otra.

---

## Uso

Se escribe el comando seguido de lo que se quiere analizar:

```
/analizar-video C:\Videos\reunion.mp4, hablan 3 personas
```

También se activa al pedirlo con palabras normales:

| Petición | Resultado |
|---|---|
| «Hazme un reporte de `C:\Videos\reunion.mp4`» | Transcribe el archivo y entrega el reporte |
| «Resume la reunión "Planificación"» | Usa la transcripción que ya existe, o la crea |
| «Transcribe este vídeo en inglés y tradúcelo al español» | Añade la traducción completa |
| «Analiza esta clase: solo conceptos y ejemplos» | Adapta el formato del reporte |
| Un enlace de YouTube | Resume a partir de la transcripción de la página |

### Qué ocurre después

1. Claude Code pide permiso para ejecutar la consola del transcriptor, según el modo de
   permisos elegido.
2. El proceso sigue **en segundo plano**. En el equipo de pruebas, una hora de vídeo
   equivale a unos 20 minutos con GPU y `large-v3`. La sesión debe quedar abierta.
3. Al terminar, Claude lee la transcripción y entrega el reporte: resumen, temas,
   acuerdos, tareas y momentos clave, con el minuto de cada uno.

En la carpeta de la reunión quedan `reporte.md` y, si se pidió, `traduccion.es.txt`. La
reunión aparece también en la ventana de la aplicación, donde se puede escuchar y
corregir.

---

## Cómo obtener mejores resultados

- **Indicar cuántas personas hablan.** Es lo que más ayuda a separar las voces.
- **Dar la ruta completa del archivo**, entre comillas si tiene espacios.
- **Decir los nombres si se conocen:** «Hablante 1 es Ana». Sin ese dato, la skill no
  adivina quién es quién.
- **Describir el reporte que se necesita.** Un formato propio sustituye al habitual.
- **Comprobar lo importante.** Cada acuerdo lleva su minuto: con doble clic en la frase,
  la aplicación reproduce ese momento.
- **Corregir antes de analizar.** Los cambios hechos en la ventana se tienen en cuenta si
  el reporte se pide después.

---

## Límites

- **Solo en sesiones locales de Claude Code.** El chat de Claude y las sesiones en la
  nube no pueden ejecutar programas del equipo.
- **Los enlaces de YouTube no pasan por el transcriptor.** Se lee la transcripción de la
  página, que no separa las voces, y se entrega un resumen, no el texto completo. Hace
  falta que Claude Code tenga un navegador disponible.
- **Los enlaces de otros sitios no se admiten.** Hay que indicar un archivo.
- **La transcripción solo reconoce español e inglés**, igual que la aplicación.
- **El reporte puede contener errores.** Hereda los de la transcripción, sobre todo en
  nombres, cifras y en quién dijo cada frase.
- **El uso de Claude Code** consume la cuota o el saldo de la cuenta.

---

## Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| `/analizar-video` no aparece | Abrir Claude Code en la carpeta del proyecto o copiar la skill, y empezar otra sesión |
| No encuentra el transcriptor | Repetir el comando de copia desde la carpeta actual del proyecto |
| Falta un modelo | Descargarlo con el [paso 4 de la puesta en marcha](../README.md#4-descargar-los-modelos) |
| Mezcla a las personas | Pedir que separe de nuevo las voces e indicar cuántas son: no se vuelve a transcribir |
| El mismo vídeo sale dos veces en la lista | Se importó desde rutas distintas: borrar una con la aplicación |
