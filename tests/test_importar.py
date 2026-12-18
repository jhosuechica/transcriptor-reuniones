"""Pruebas de importar vídeos y audios, y de soltar archivos sobre una ventana."""

import ctypes
import math
import struct
import sys
import tempfile
import time
import tkinter as tk
import unittest
import wave
from ctypes import wintypes
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cli
import config
import diarizer
import flujo
import importar
import merger
import transcriber
import windows
from recorder import ErrorGrabacion
from transcriber import Palabra, Resultado, Segmento


def crear_audio(ruta: Path, segundos=2.0, frecuencia=44_100, canales=2) -> Path:
    """Un tono, como si fuera el audio de una llamada."""
    n = int(segundos * frecuencia)
    muestras = (int(8000 * math.sin(2 * math.pi * 440 * i / frecuencia)) for i in range(n))
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(canales), w.setsampwidth(2), w.setframerate(frecuencia)
        w.writeframes(b"".join(struct.pack("<h", m) * canales for m in muestras))
    return ruta


class _Soltados(ctypes.Structure):
    _fields_ = (("pFiles", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG),
                ("fNC", wintypes.BOOL), ("fWide", wintypes.BOOL))


def soltar(ventana: int, rutas: list[Path]) -> None:
    """Envía a la ventana el mismo mensaje que el Explorador al soltar archivos."""
    k32 = ctypes.WinDLL("kernel32")
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
    k32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
    texto = ("\0".join(map(str, rutas)) + "\0\0").encode("utf-16-le")
    cabecera = _Soltados(ctypes.sizeof(_Soltados), 0, 0, False, True)
    memoria = k32.GlobalAlloc(0x0042, ctypes.sizeof(cabecera) + len(texto))
    p = k32.GlobalLock(memoria)
    ctypes.memmove(p, ctypes.byref(cabecera), ctypes.sizeof(cabecera))
    ctypes.memmove(p + ctypes.sizeof(cabecera), texto, len(texto))
    k32.GlobalUnlock(memoria)
    u32 = ctypes.WinDLL("user32")
    u32.PostMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    u32.PostMessageW(ventana, windows.WM_DROPFILES, memoria, 0)


class TestImportar(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.reuniones = self.raiz / "R"
        self.origen = crear_audio(self.raiz / "Llamada con ñ.wav")

    def procesar(self, carpeta, segmentos=None, hablantes=None):
        s = Segmento(0.2, 1.5, "Hola a todos.", [Palabra(0.2, 1.5, " Hola a todos.", .9)])
        res = [Resultado("sistema.wav", 2, "small", "cpu", "int8", 1,
                         [s] if segmentos is None else segmentos)]
        turnos = [diarizer.Turno(0, 2, "A")]
        with (mock.patch.object(transcriber, "transcribir", return_value=res) as tr,
              mock.patch.object(diarizer, "diarizar",
                                return_value=diarizer.Diarizacion(turnos)) as d):
            p = flujo.procesar(carpeta, config.Config(), hablantes)
        return p, tr, d

    def test_importa_procesa_y_no_hay_yo(self):
        c = importar.importar(self.reuniones, self.origen)
        self.assertTrue(c.name.endswith("_Llamada-con-ñ"))
        [r] = flujo.listar(self.reuniones)
        self.assertEqual((r.titulo, r.estado, r.importada), ("Llamada con ñ", flujo.IMPORTADA, True))
        self.assertAlmostEqual(r.duracion, 2.0, places=2)
        self.assertEqual(flujo.pistas(c), [c / "sistema.wav"])
        with mock.patch.object(importar, "proceso", wraps=importar.proceso) as pr:
            p, tr, d = self.procesar(c, hablantes=3)
            self.assertEqual(pr.ejecutar.call_count, 1)
        self.assertEqual(tr.call_args[0][0], [c / "sistema.wav"])
        self.assertEqual(d.call_args[0][:2], (c / "sistema.wav", 3))
        with wave.open(str(c / "sistema.wav")) as w:
            self.assertEqual(w.getparams()[:3], (1, 2, importar.FRECUENCIA))
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), 2.0, places=2)
        self.assertEqual(p.transcripcion.hablantes, {"h1": "Hablante 1"})
        self.assertFalse(list(c.glob("*.tmp")))
        # El original ya no hace falta: el sonido está en la carpeta.
        self.origen.unlink()
        p, _, _ = self.procesar(c)
        self.assertNotIn(merger.ID_USUARIO, p.transcripcion.hablantes)
        [r] = flujo.listar(self.reuniones)
        self.assertEqual((r.estado, r.importada), (flujo.TRANSCRITA, True))

    def test_sin_sonido_no_crea_nada(self):
        falso = self.raiz / "nota.mp4"
        falso.write_text("no es un vídeo")
        with self.assertRaisesRegex(importar.ErrorImportacion, "no es un vídeo ni un audio"):
            importar.importar(self.reuniones, falso)
        with self.assertRaisesRegex(importar.ErrorImportacion, "No existe"):
            importar.importar(self.reuniones, self.raiz / "no.mp4")
        self.assertEqual(flujo.listar(self.reuniones), [])

    def test_original_borrado_antes_de_extraer(self):
        c = importar.importar(self.reuniones, self.origen)
        self.origen.unlink()
        with self.assertRaisesRegex(importar.ErrorImportacion, "No se encuentra el archivo"):
            self.procesar(c)

    def test_las_grabaciones_siguen_igual(self):
        c = self.reuniones / "2026-01-01_10-00_a"
        c.mkdir(parents=True)
        for n in ("mic", "sistema"):
            crear_audio(c / f"{n}.wav", 1, 48000, 1)
        (c / "sesion.json").write_text('{"terminada": true, "origen": "x"}')
        (self.reuniones / "sin-audio").mkdir()
        (self.reuniones / "sin-audio" / "sesion.json").write_text("{}")
        [r] = flujo.listar(self.reuniones)
        self.assertEqual((r.estado, r.importada), (flujo.GRABADA, False))
        self.assertEqual(flujo.pistas(c), [c / "mic.wav", c / "sistema.wav"])

    def test_consola(self):
        cfg = config.Config(carpeta_reuniones=str(self.reuniones))
        args = SimpleNamespace(archivos=[str(self.origen)], sin_procesar=True)
        self.assertEqual(cli.cmd_importar(cfg, args), 0)
        [r] = flujo.listar(self.reuniones)
        with self.assertRaisesRegex(ErrorGrabacion, "se importó"):
            cli.cmd_verificar(cfg, SimpleNamespace(carpeta=str(r.carpeta)))

    def test_el_sonido_cuadra_con_la_imagen(self):
        import av
        import numpy as np

        video = self.raiz / "tarde.mkv"
        with av.open(str(video), "w") as salida:
            # Las dos pistas se declaran antes de escribir nada.
            imagen = salida.add_stream("mpeg4", rate=5)
            imagen.width, imagen.height, imagen.pix_fmt = 64, 48, "yuv420p"
            pista = salida.add_stream("pcm_s16le", rate=8000, layout="mono")
            for n in range(15):
                marco = av.VideoFrame.from_ndarray(np.zeros((48, 64, 3), np.uint8), "rgb24")
                marco.pts = n
                for paquete in imagen.encode(marco):
                    salida.mux(paquete)
            for paquete in imagen.encode():
                salida.mux(paquete)
            # El sonido empieza en el segundo 1.
            for n in range(2):
                marco = av.AudioFrame(format="s16", layout="mono", samples=8000)
                marco.planes[0].update(bytes(16000))
                marco.sample_rate, marco.pts = 8000, 8000 * (n + 1)
                for paquete in pista.encode(marco):
                    salida.mux(paquete)
            for paquete in pista.encode():
                salida.mux(paquete)
        destino = self.raiz / "sistema.wav"
        importar.extraer(video, destino)
        with wave.open(str(destino)) as w:
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), 3.0, places=1)


class TestSoltar(unittest.TestCase):
    def test_recibe_las_rutas(self):
        raiz = tk.Tk()
        self.addCleanup(raiz.destroy)
        raiz.update()
        recibidas = []
        s = windows.SoltarArchivos(int(raiz.wm_frame(), 16), recibidas.extend)
        rutas = [Path(r"C:\Vídeos\Reunión del lunes.mp4"), Path(r"D:\audio.m4a")]
        soltar(s.ventana, rutas)
        fin = time.monotonic() + 5
        while not recibidas and time.monotonic() < fin:
            raiz.update()
            time.sleep(0.01)
        self.assertEqual(recibidas, rutas)
        s.quitar()
        s.quitar()      # dos veces no falla
        # La ventana sigue funcionando sin el receptor.
        raiz.title("sigue")
        raiz.update()


class TestUnirSinUsuario(unittest.TestCase):
    def test_sin_micro_no_aparece_yo(self):
        s = Segmento(0, 1, "Hola.", [Palabra(0, 1, " Hola.", .9)])
        mic = Resultado("mic.wav", 0, "", "", "", 0, [])
        sis = Resultado("sistema.wav", 1, "small", "cpu", "int8", 1, [s])
        turnos = [diarizer.Turno(0, 1, "A")]
        t = merger.unir(mic, sis, turnos, "T", "", "Yo", con_usuario=False)
        self.assertEqual(t.hablantes, {"h1": "Hablante 1"})
        anterior = merger.unir(mic, sis, turnos, "T", "", "Yo")
        anterior.hablantes[merger.ID_USUARIO] = "Ana"
        merger.heredar_nombres(t, anterior)
        self.assertNotIn(merger.ID_USUARIO, t.hablantes)
        # Las grabaciones conservan «Yo» aunque no se haya hablado.
        self.assertIn(merger.ID_USUARIO, merger.unir(mic, sis, turnos, "T", "", "Yo").hablantes)


if __name__ == "__main__":
    unittest.main()
