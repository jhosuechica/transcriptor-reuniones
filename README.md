# Transcriptor de reuniones local: graba, transcribe y separa hablantes sin nube

[![Python](https://img.shields.io/badge/Python-3.12-3776AB)](https://www.python.org/)
[![Windows](https://img.shields.io/badge/Windows-11-0078D4)](https://www.microsoft.com/windows)
[![faster-whisper](https://img.shields.io/badge/faster--whisper-1.2.1-4B8BBE)](https://github.com/SYSTRAN/faster-whisper)
[![pyannote.audio](https://img.shields.io/badge/pyannote.audio-4.1.1-6A5ACD)](https://github.com/pyannote/pyannote-audio)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Aplicación de escritorio para Windows que graba reuniones de Teams, Zoom, Meet o
cualquier otro programa, las transcribe en español e inglés y distingue quién habla. El
resultado se exporta a `.txt`, `.docx` y `.srt`. También transcribe vídeos y audios
ya grabados: basta con soltarlos sobre la ventana.

**Todo ocurre en el equipo.** Ningún bot entra en la llamada y el audio no sale
del ordenador: solo se usa Internet para descargar los modelos, una vez. La única
excepción es opcional: el [análisis con Claude Code](#analizar-reuniones-con-claude-code).

La idea que lo articula es grabar **dos pistas separadas y sincronizadas**, el
micrófono por un lado y el sonido del equipo por otro. Así se sabe con certeza
qué dijo quien graba, y el reconocimiento de voces solo tiene que resolver al
resto de participantes.

![Ventana principal con una reunión transcrita](docs/img/ventana.png)

---

## Tabla de contenido

- [Antes de grabar: consentimiento](#antes-de-grabar-consentimiento)
- [Puesta en marcha](#puesta-en-marcha)
- [Uso de la aplicación](#uso-de-la-aplicación)
- [Analizar reuniones con Claude Code](#analizar-reuniones-con-claude-code)
- [Qué archivos genera](#qué-archivos-genera)
- [Más documentación](#más-documentación)
- [Solución de problemas](#solución-de-problemas)
- [Cómo funciona](#cómo-funciona)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Autor](#autor)

---

## Antes de grabar: consentimiento

Grabar una conversación sin avisar puede ser ilegal según el país. La aplicación
muestra un recordatorio antes de cada grabación, pero la responsabilidad de
informar a los participantes y obtener su permiso es de quien graba.

Las grabaciones y las transcripciones se guardan **sin cifrar**. Conviene
tenerlas en un disco protegido, por ejemplo con BitLocker.

---

## Puesta en marcha

**Requisitos:** Windows 11, unos 2 GB libres (5 GB con el modelo `large-v3`) y una
cuenta gratuita de [Hugging Face](https://huggingface.co/join). La GPU es opcional:
sin ella todo funciona, más despacio. Los comandos se escriben en **PowerShell**,
que se abre desde el menú Inicio.

### 1. Instalar Python 3.12 y Git

Si ya están instalados, se puede saltar este paso. Las versiones de las librerías
están fijadas y probadas con Python 3.12.

```powershell
winget install -e --id Python.Python.3.12
```

```powershell
winget install -e --id Git.Git
```

Sin `winget`, también se descargan desde [python.org](https://www.python.org/downloads/)
y [git-scm.com](https://git-scm.com/). Después hay que **cerrar y abrir de nuevo
PowerShell** y comprobar que responde `Python 3.12`:

```powershell
py -3.12 --version
```

### 2. Descargar el proyecto

Se descarga en Documentos, aunque vale cualquier carpeta:

```powershell
cd $HOME\Documents
```

```powershell
git clone https://github.com/jhosuechica/transcriptor-reuniones.git
```

```powershell
cd transcriptor-reuniones
```

Sin Git, el botón **Code**, **Download ZIP** de GitHub descarga lo mismo. Se
descomprime y se abre PowerShell en esa carpeta. Todos los pasos siguientes se
ejecutan desde ella.

### 3. Instalar las librerías

Se crea un entorno aislado, para no mezclar estas librerías con las del sistema:

```powershell
py -3.12 -m venv .venv
```

La instalación ocupa unos 1,5 GB, con PyTorch incluido, y tarda varios minutos.
Debe terminar con `Successfully installed`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Descargar los modelos

Los modelos se descargan una sola vez, en la carpeta `modelos` del proyecto.
`small` (0,5 GB) sirve en cualquier equipo:

```powershell
.\.venv\Scripts\python.exe cli.py descargar small
```

Con una GPU compatible, `large-v3` (3,1 GB) da la mejor calidad. También existen
`medium` y `large-v3-turbo`:

```powershell
.\.venv\Scripts\python.exe cli.py descargar large-v3
```

El modelo que separa las voces es gratuito, pero exige aceptar sus condiciones:

1. Entra en Hugging Face y acepta las condiciones de
   [speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1).
2. En [Settings, Access Tokens](https://huggingface.co/settings/tokens), crea un
   token de tipo **Read**.
3. Ejecuta el comando y pega el token cuando lo pida. No se muestra en pantalla:

```powershell
.\.venv\Scripts\python.exe cli.py descargar diarizacion
```

El token solo se usa en esa descarga y no se guarda. Después se puede borrar.

### 5. Abrir la aplicación

Con doble clic en `Transcriptor.bat`, o desde PowerShell:

```powershell
.\Transcriptor.bat
```

Este comando crea un acceso directo en el escritorio, con su icono:

```powershell
$a = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Transcriptor.lnk"); $a.TargetPath = "$PWD\Transcriptor.bat"; $a.WorkingDirectory = "$PWD"; $a.IconLocation = "$PWD\recursos\icono.ico"; $a.WindowStyle = 7; $a.Save()
```

La primera vez conviene abrir **Ajustes** y elegir el micrófono y la salida por la
que suena la reunión, y después pulsar **Probar**.

### Actualizar, llevar a otro equipo y desinstalar

**Actualizar.** Desde la carpeta del proyecto, `git pull` y de nuevo el comando
de `pip install` del paso 3. Los modelos y las reuniones se conservan.

**Otro equipo sin Python.** Se crea un ejecutable siguiendo
[docs/GPU-Y-EJECUTABLE.md](docs/GPU-Y-EJECUTABLE.md#crear-el-ejecutable) y se copia
la carpeta `dist\Transcriptor` **entera**, con los modelos dentro. Allí se abre con
`Transcriptor.exe`.

**Desinstalar.** Basta con borrar la carpeta del proyecto. Las reuniones siguen en
`Documents\Reuniones` hasta que se borren a mano.

---

## Uso de la aplicación

### Grabar

Antes de una reunión importante conviene pulsar **Probar**: escucha el micrófono
y la salida unos segundos, sin guardar nada, y dice si el nivel es correcto.

1. Pulsa **Grabar** o `Ctrl+Alt+R`. El atajo funciona aunque la ventana esté
   minimizada.
2. Escribe un título y confirma que los participantes están avisados.
3. Comprueba que los dos medidores se mueven. Si una pista lleva diez segundos
   en silencio, aparece «Sin señal».
4. Pulsa **Detener** o repite el atajo.

![Aviso de consentimiento antes de grabar](docs/img/consentimiento.png)

Mientras se graba, un indicador rojo permanece sobre las demás ventanas. Se
puede arrastrar, y con doble clic abre la aplicación. Si se comparte la pantalla
completa, los demás lo ven; se desactiva en Ajustes.

![Grabación en curso con los medidores de nivel](docs/img/grabando.png)

Conviene usar **auriculares**: con altavoces, el micrófono capta también a los
demás. Las notificaciones y la música del equipo quedan grabadas.

### Transcribir

1. Elige la grabación en la lista.
2. Si se conoce, indica cuántas personas hablan **sin contar a quien graba**.
   Ayuda a separar las voces.
3. Pulsa **Transcribir**. Se puede cancelar y el audio se conserva. Con
   **Transcribir al terminar de grabar**, el proceso empieza solo.

Si hay otra en curso o se está grabando, la reunión queda **en cola**. Abajo se
estima lo que falta de cada paso, y al terminar avisa en la barra de tareas.

Para repetir con otro número de personas, pulsa **Repetir** y responde «No»: se
separan de nuevo las voces sin volver a transcribir.

### Transcribir un vídeo o un audio

Se **suelta el archivo sobre la ventana**, o se pulsa **Importar vídeo o audio**.
Se admiten varios a la vez y los formatos habituales: `.mp4`, `.mkv`, `.mov`,
`.webm`, `.mp3`, `.m4a`, `.wav` y otros.

Cada archivo se convierte en una reunión con su nombre y su fecha, y entra en la
cola de transcripción. Del vídeo solo se guarda el sonido, en mono a 16 kHz (unos
115 MB por hora). El original no se copia ni se modifica, y después de la
transcripción ya no hace falta.

Al no haber micrófono propio, nadie aparece como «Yo» y el campo pasa a llamarse
**Personas que hablan**: ahí se cuentan todas.

### Escuchar y corregir

Con **doble clic** en una frase se oye la reunión desde ese momento, con las dos
pistas mezcladas y la frase en curso resaltada. Un clic solo la selecciona.

**Corregir** abre la frase elegida para cambiar el texto o la persona, y permite
avanzar por las siguientes oyendo cada una. Con el botón derecho se puede además
reasignar o borrar una frase.

![Diálogo para corregir una frase](docs/img/corregir.png)

| Tecla, sobre el texto | Acción |
|---|---|
| Espacio | Escuchar o pausar |
| Flechas izquierda y derecha | Retroceder o avanzar 5 segundos |
| F2 | Corregir la frase |
| Ctrl+Z | Deshacer |
| Ctrl+Intro, en el diálogo | Guardar y pasar a la siguiente |

Cada corrección se guarda al momento y los archivos exportados se actualizan a
los pocos segundos. **Repetir** la transcripción no conserva las correcciones,
pero guarda antes una copia del documento corregido.

### Ordenar las grabaciones

**Cambiar título** (F2) renombra también la carpeta y los archivos exportados.
**Borrar** (Supr) la mueve a la papelera. No se puede mientras está en uso.

### Poner nombres y exportar

El botón **Nombres** muestra cuánto habla cada persona y dos frases suyas, para
reconocerla. Al guardar, el nombre cambia en los tres archivos. Si la aplicación
dividió a una persona en dos, basta con poner el mismo nombre a ambas.

![Diálogo para poner nombre a los hablantes](docs/img/nombres.png)

Los archivos se crean al transcribir y **Exportar** los regenera. Si alguno se
editó a mano, esa versión se conserva como `transcripcion (editado fecha)`.

---

## Analizar reuniones con Claude Code

De forma opcional, [Claude Code](https://code.claude.com/docs) puede manejar el
transcriptor y entregar un reporte con el resumen, los acuerdos y las tareas, cada uno
con su minuto. El repositorio incluye la skill `analizar-video`, que le enseña a hacerlo.

1. Completa la [puesta en marcha](#puesta-en-marcha) e instala Claude Code.
2. Abre Claude Code en la carpeta del proyecto: la skill se carga sola.
3. Escribe el comando con la ruta del archivo y, si se sabe, cuántas personas hablan:

```
/analizar-video C:\Videos\reunion.mp4, hablan 3 personas
```

La transcripción sigue en segundo plano y el reporte llega al terminar. También sirve
para reuniones ya grabadas («resume la reunión Planificación») y para traducir.

**El audio no sale del equipo, pero el texto de la transcripción se envía a Anthropic**
para analizarlo. Cómo usarla desde cualquier carpeta, consejos y límites:
[docs/CLAUDE-CODE.md](docs/CLAUDE-CODE.md).

---

## Qué archivos genera

Cada reunión tiene su carpeta en `Documents\Reuniones`, con el audio de las dos
pistas, la transcripción en tres formatos y los datos intermedios, detallados en
[docs/CONSOLA-Y-CONFIGURACION.md](docs/CONSOLA-Y-CONFIGURACION.md#archivos-de-una-reunión).

El texto sigue este formato:

```
[00:00:08] Luis: El módulo de autenticación ya está terminado.
[00:00:14] Yo: Perfecto. Yo estoy con la base de datos.
```

---

## Más documentación

| Documento | Contenido |
|---|---|
| [Consola y configuración](docs/CONSOLA-Y-CONFIGURACION.md) | Todos los comandos, las claves de `config.json` y los archivos de cada reunión |
| [Claude Code](docs/CLAUDE-CODE.md) | Instalar la skill, ejemplos, consejos y límites |
| [GPU y ejecutable](docs/GPU-Y-EJECUTABLE.md) | Usar una tarjeta AMD o NVIDIA y crear el `.exe` que funciona sin Python |
| [Cómo funciona](docs/COMO-FUNCIONA.md) | Las etapas del proceso, el rendimiento medido y las pruebas |

---

## Solución de problemas

| Síntoma | Qué hacer |
|---|---|
| Graba otro micrófono | Elegirlo en Ajustes; `cli.py dispositivos` los lista |
| La pista del sistema sale vacía | La reunión sonaba por otra salida: elegirla en Ajustes |
| El sonido distorsiona o casi no se oye | Pulsar **Probar** y seguir el consejo |
| No se encuentra ningún micrófono | Revisar Privacidad y seguridad, Micrófono, en Windows |
| El atajo está ocupado | Otro programa lo usa; se cambia en Ajustes |
| Mis frases aparecen repetidas | Los altavoces entran por el micrófono: usar auriculares |
| Confunde a las personas | Indicar cuántas hay y pulsar **Repetir** |
| No se puede exportar el `.docx` | Está abierto en Word: cerrarlo y exportar de nuevo |
| Falla la GPU | La aplicación pasa sola a la CPU; el motivo queda en el registro |

El registro está en `logs\app.log`, o en
`%LOCALAPPDATA%\TranscriptorReuniones\logs` si se usa el ejecutable.

---

## Cómo funciona

```
micrófono ──► mic.wav ──────► transcripción ──────────────────────┐
                                                                  ├─► unión ─► exportación
sistema ────► sistema.wav ──► transcripción + separación de voces ┘
```

Cada pista se transcribe por separado y solo la del sistema pasa por la
separación de voces. En el equipo de pruebas (Ryzen 7 5700X y RX 7600 XT),
`large-v3` transcribe 5,4 veces más rápido que el tiempo real, y en una reunión
real de 4 personas el 98,1 % de las palabras se atribuyó a la persona correcta.
Las etapas, todas las medidas y las 226 pruebas automáticas se detallan en
[docs/COMO-FUNCIONA.md](docs/COMO-FUNCIONA.md).

---

## Estructura del repositorio

```
.
├── gui.py                  Ventana; las reglas de hilos están al principio
├── visor.py                Panel para leer, escuchar y corregir
├── componentes.py          Base común de los diálogos
├── cli.py                  Los mismos pasos por consola
├── flujo.py                Lo que comparten ambas: listar y procesar
├── recorder.py             Las dos pistas y su sincronización
├── importar.py             Saca el sonido de vídeos y audios
├── transcriber.py          Whisper, con una escalera de intentos GPU y CPU
├── diarizer.py             Separación de voces
├── merger.py               Une las pistas y gestiona los nombres
├── exporter.py             Archivos finales, sin perder ediciones a mano
├── reproductor.py          Suena en el hilo de audio, con las pistas mezcladas
├── proceso.py              Ejecuta el trabajo pesado en otro proceso
├── windows.py              Atajo global, instancia única y suspensión
├── config.py               Configuración, rutas y registro
├── construir.py            Genera el ejecutable con un PATH limpio
├── transcriptor.spec       Qué entra en el ejecutable y qué no
├── Transcriptor.bat        Abre la aplicación sin consola
├── requirements*.txt       Versiones fijadas: base, GPU AMD y ejecutable
├── recursos/               Icono
├── .claude/skills/         Instrucciones para que Claude Code use el transcriptor
├── tests/                  Una suite por módulo principal
└── docs/
    ├── CONSOLA-Y-CONFIGURACION.md Comandos y claves
    ├── CLAUDE-CODE.md      Uso de la skill, con sus consejos y límites
    ├── GPU-Y-EJECUTABLE.md Pasos opcionales, fuera del README por extensión
    ├── COMO-FUNCIONA.md    Etapas, rendimiento medido y pruebas
    └── img/                Capturas, con datos inventados
```

---

## Limitaciones conocidas

- **Solo funciona en Windows.** La captura usa WASAPI y el atajo, la API de
  Windows. Se ha probado únicamente en Windows 11 con Python 3.12.
- **La separación de voces se ha medido con una sola reunión real,** en inglés y
  bien grabada. Encontró 5 personas en lugar de 4; indicar el número lo corrige.
- **Fallan las intervenciones de una o dos palabras** (11 de 21) y los solapes.
- **En un vídeo importado todas las voces van juntas.** No hay pista propia, así
  que quién habla depende solo del reconocimiento de voces.
- **Nadie puede compartir el micrófono.** Todo lo que entra por él se atribuye a
  quien graba.
- **Solo español e inglés.** Las partes en otro idioma salen mal. Un cambio de
  idioma sin pausa, o una palabra suelta, puede quedar en el idioma equivocado.
- **Se graba todo lo que suena en el equipo.** Incluye notificaciones y música;
  no se aísla una aplicación concreta.
- **La GPU se aprovecha a medias:** no separa voces y usa un cálculo más lento
  porque el rápido devolvía texto corrupto en la tarjeta probada.
- **Las correcciones no sobreviven a una nueva transcripción.** Se guarda una
  copia, pero no hay forma de aplicarlas al documento nuevo ni de restaurarla
  desde la ventana.
- **No se puede escuchar mientras se graba:** quedaría en la grabación.
- **Los subtítulos largos tienen tiempos aproximados.** Al dividir una frase, el
  tiempo se reparte según la longitud del texto.
- **El audio ocupa unos 0,7 GB por hora.** No se comprime ni se borra solo; si el
  disco está casi lleno, la grabación se detiene y se guarda.
- **No hay integración continua ni ejecutable publicado.** Las pruebas se
  ejecutan en local y el `.exe` hay que construirlo.
- **La licencia MIT cubre solo este código,** no los modelos ni las librerías.

---

## Autor

**Jhosué Chica**, Desarrollador de Software
[LinkedIn](https://www.linkedin.com/in/jhosue-chica-0811a933a) · [GitHub](https://github.com/jhosuechica)
