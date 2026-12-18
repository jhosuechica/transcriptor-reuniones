# Cómo funciona, rendimiento y pruebas

Detalle técnico del [README](../README.md). Las cifras se midieron en el equipo
indicado; en otro serán distintas.

---

## Cómo funciona

```
micrófono ──► mic.wav ──────► transcripción ──────────────────────┐
                                                                  ├─► unión ─► exportación
sistema ────► sistema.wav ──► transcripción + separación de voces ┘
```

1. **Grabación.** WASAPI captura el micrófono y, en modo *loopback*, lo que suena
   por los altavoces. Un reloj común coloca cada bloque en su instante: se
   rellenan los huecos y se corrige la deriva entre dispositivos.
2. **Transcripción.** faster-whisper procesa cada pista en un proceso aparte,
   decidiendo el idioma de cada tramo y con marcas de tiempo por palabra.
3. **Separación de voces.** pyannote analiza solo la pista del sistema, en CPU y
   con su telemetría desactivada.
4. **Unión.** Cada palabra recibe un hablante y los cambios de persona se llevan al
   final de frase más próximo. Se ordenan las dos pistas y se descarta el eco.

Un vídeo o un audio importado se salta la grabación: su sonido se extrae en otro
proceso como `sistema.wav`, no hay `mic.wav` y todas las voces pasan por la
separación.

---

## Rendimiento medido

Equipo: Ryzen 7 5700X, 32 GB de RAM y RX 7600 XT de 16 GB, con Windows 11.

| Medida | Resultado |
|---|---|
| `large-v3` en GPU, español e inglés | 1084 s de audio en 199 s: 5,4 veces el tiempo real |
| `large-v3` en GPU, solo español | 1084 s de audio en 149 s: 7,3 veces el tiempo real |
| `small` en CPU, ambos idiomas o solo español | 2,5 y 3,4 veces el tiempo real |
| Palabras correctas alternando idiomas | 117 de 120 con `large-v3` |
| Separación de voces en CPU | 1084 s de audio en 154 s: 7 veces el tiempo real |
| Hablante correcto, diálogo sintético de 3 voces | 136 de 144 palabras (94,4 %) |
| Hablante correcto, reunión real de 4 personas | 1777 de 1811 palabras (98,1 %) |

Salvo la reunión real, son **voces sintéticas y limpias**, con el modelo ya cargado.
La real es ES2004a del [corpus AMI](https://groups.inf.ed.ac.uk/ami/corpus/): 17
minutos en inglés con micrófonos de diadema, sin indicar cuántas personas había. De
ella se transcribe el 85,1 % de las palabras dichas sin solape ni muletillas.

Se vigiló la red durante el proceso completo y no se detectó ninguna conexión.

---

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Son 226 y no necesitan modelos, micrófono ni GPU. Cubren la alineación de las
pistas, los reintentos, la asignación de hablantes, los archivos exportados, el
reproductor y la ventana, que se abre de verdad con el audio simulado. Durante
unos segundos aparecen ventanas en pantalla.

La calidad de la transcripción no se prueba de forma automática.
