"""Importa vídeos y audios: se guarda solo el sonido, como una reunión más.

El archivo original no se copia ni se modifica. El sonido se extrae en otro
proceso, como la transcripción, para no frenar la ventana ni una grabación.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import wave
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import proceso
from recorder import ErrorGrabacion, crear_carpeta

log = logging.getLogger(__name__)

# Basta para la voz: es la frecuencia con la que trabajan los modelos.
FRECUENCIA = 16_000
EXTENSIONES = (
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".wmv", ".m4v", ".flv", ".3gp", ".ts",
    ".mp3", ".m4a", ".wav", ".ogg", ".opus", ".flac", ".aac", ".wma",
)
LIMITE_S = 120.0        # sin noticias del proceso durante este tiempo, se da por colgado


class ErrorImportacion(Exception):
    """Error al importar, con un mensaje apto para mostrar al usuario."""


def _tiempo(x, base) -> float:
    return float(x * base) if x is not None and base is not None else 0.0


def examinar(origen: Path) -> float:
    """Comprueba que el archivo tiene sonido y devuelve su duración en segundos."""
    import av

    try:
        with av.open(str(origen)) as c:
            if not c.streams.audio:
                raise ErrorImportacion(f"{origen.name} no tiene sonido.")
            pista = c.streams.audio[0]
            if c.duration:
                return c.duration / av.time_base
            return _tiempo(pista.duration, pista.time_base)
    except FileNotFoundError:
        raise ErrorImportacion(f"No existe {origen}") from None
    except av.error.FFmpegError as e:
        raise ErrorImportacion(
            f"{origen.name} no es un vídeo ni un audio que se pueda leer.") from e
    except OSError as e:
        raise ErrorImportacion(f"No se puede leer {origen.name}: {e}") from e


def importar(raiz: Path, origen: Path) -> Path:
    """Crea la carpeta de la reunión. El sonido se extrae al procesarla."""
    origen = origen.resolve()
    duracion = examinar(origen)
    try:
        # La fecha del archivo es lo más parecido a la de la reunión.
        fecha = datetime.fromtimestamp(origen.stat().st_mtime)
    except OSError:
        fecha = datetime.now()
    titulo = origen.stem.strip() or "Importada"
    carpeta = crear_carpeta(raiz, titulo, fecha)
    sesion = {
        "titulo": titulo[:100],
        "inicio": fecha.isoformat(timespec="seconds"),
        "terminada": True,
        "origen": str(origen),
        "duracion": duracion,
    }
    try:
        (carpeta / "sesion.json").write_text(
            json.dumps(sesion, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as e:
        raise ErrorGrabacion(f"No se pudo guardar sesion.json: {e}") from e
    log.info("Importado %s en %s", origen, carpeta)
    return carpeta


def _trabajador(con, origen: str, destino: str) -> None:
    import av

    temporal = destino + ".tmp"
    try:
        with av.open(origen) as c, wave.open(temporal, "wb") as w:
            if not c.streams.audio:
                con.send(("error_usuario", f"{Path(origen).name} no tiene sonido."))
                return
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(FRECUENCIA)
            pista = c.streams.audio[0]
            total = c.duration / av.time_base if c.duration else 0.0
            inicio = c.start_time / av.time_base if c.start_time else 0.0
            cambio = av.AudioResampler(format="s16", layout="mono", rate=FRECUENCIA)
            primero, ultimo_aviso = True, -1.0
            for marco in c.decode(pista):
                if primero and marco.time is not None and marco.time - inicio > 0.05:
                    # Si el sonido empieza más tarde que el vídeo, los subtítulos
                    # deben seguir cuadrando con la imagen.
                    w.writeframes(bytes(2 * int((marco.time - inicio) * FRECUENCIA)))
                primero = False
                for m in cambio.resample(marco):
                    w.writeframes(m.to_ndarray().tobytes())
                if total and marco.time is not None and marco.time - ultimo_aviso >= 5:
                    ultimo_aviso = marco.time
                    con.send(("progreso", min(1.0, max(0.0, (marco.time - inicio) / total))))
            for m in cambio.resample(None):
                w.writeframes(m.to_ndarray().tobytes())
            if primero:
                con.send(("error_usuario", f"No se encontró sonido en {Path(origen).name}."))
                return
        os.replace(temporal, destino)
        con.send(("fin", None))
    except FileNotFoundError:
        con.send(("error_usuario", f"No se encuentra el archivo original: {origen}"))
    except av.error.FFmpegError as e:
        con.send(("error_usuario", f"No se pudo leer el sonido de {Path(origen).name}: {e}"))
    except OSError as e:
        con.send(("error_usuario", f"No se pudo guardar el sonido: {e}"))
    except Exception as e:  # noqa: BLE001 - el proceso principal debe enterarse
        con.send(("error", f"{type(e).__name__}: {e}"))
    finally:
        if os.path.exists(temporal):
            try:
                os.remove(temporal)
            except OSError:
                pass


def extraer(
    origen: Path,
    destino: Path,
    al_estado: Callable[[str], None] = lambda _t: None,
    al_progreso: Callable[[float], None] = lambda _p: None,
    cancelar: threading.Event | None = None,
) -> None:
    """Guarda el sonido del archivo como WAV mono de 16 bits."""
    if not origen.exists():
        raise ErrorImportacion(
            f"No se encuentra el archivo original: {origen}. Vuelve a importarlo.")
    al_estado("Extrayendo el sonido")
    try:
        proceso.ejecutar(_trabajador, (str(origen), str(destino)),
                         al_estado, al_progreso, cancelar, LIMITE_S)
    except proceso.ErrorUsuario as e:
        raise ErrorImportacion(str(e)) from e
    except proceso.FalloProceso as e:
        raise ErrorImportacion(f"No se pudo extraer el sonido: {e}") from e
