"""Tolk se carga, utiliza y descarga exclusivamente en este hilo."""
from __future__ import annotations
import ctypes
from dataclasses import dataclass
from pathlib import Path
import os
from queue import Empty, Full, Queue
from threading import Thread
from collections.abc import Callable

@dataclass(frozen=True)
class Stop:
    announcement: str = ""


class Speech:
    def __init__(self, directory: Path, report: Callable[[dict[str, object]], None]) -> None:
        self.directory = directory
        self.report = report
        self.requests: Queue[str | Stop] = Queue(maxsize=1)
        self.worker = Thread(target=self.run, name='AAC-Tolk', daemon=False)
        self.worker.start()

    def enqueue(self, value: str | Stop) -> None:
        if not self.worker.is_alive():
            return
        while True:
            try:
                self.requests.put_nowait(value)
                return
            except Full:
                try:
                    self.requests.get_nowait()
                except Empty:
                    pass

    def say(self, text: str) -> None:
        self.enqueue(text)

    def silence(self) -> None:
        self.enqueue('')

    def close(self, announcement: str = '') -> None:
        self.enqueue(Stop(announcement))
        self.worker.join(timeout=5)
        if self.worker.is_alive():
            self.report({'event': 'speech_shutdown_timeout'})

    def run(self) -> None:
        try:
            with os.add_dll_directory(str(self.directory)):
                # Tolk carga este enlace mediante LoadLibrary. AddDllDirectory no
                # garantiza esa búsqueda interna: mantener una referencia explícita
                # por ruta absoluta hasta después de Tolk_Unload. No emitir por él.
                controller = ctypes.WinDLL(str(self.directory/'nvdaControllerClient64.dll'))
                self.report({'event': 'controller_loaded', 'path': str(self.directory/'nvdaControllerClient64.dll')})
                dll = ctypes.CDLL(str(self.directory/'Tolk.dll'))
                dll.Tolk_TrySAPI.argtypes = [ctypes.c_bool]
                dll.Tolk_TrySAPI.restype = None
                for name in ('Tolk_Load', 'Tolk_Unload'):
                    getattr(dll, name).argtypes = []
                    getattr(dll, name).restype = None
                dll.Tolk_DetectScreenReader.argtypes = []
                dll.Tolk_DetectScreenReader.restype = ctypes.c_wchar_p
                dll.Tolk_Output.argtypes = [ctypes.c_wchar_p, ctypes.c_bool]
                dll.Tolk_Output.restype = ctypes.c_bool
                dll.Tolk_Silence.argtypes = []
                dll.Tolk_Silence.restype = ctypes.c_bool
                dll.Tolk_TrySAPI(False)
                dll.Tolk_Load()
                try:
                    reader = dll.Tolk_DetectScreenReader()
                    self.report({'event': 'reader', 'name': reader})
                    if reader is None:
                        self.report({'event': 'reader_unavailable', 'message': 'Tolk no detecta un lector; no se usa SAPI como sustituto.'})
                    while True:
                        request = self.requests.get()
                        # Navegación reemplaza los anuncios aún no enviados, sin borrar el historial.
                        while not isinstance(request, Stop):
                            try:
                                request = self.requests.get_nowait()
                            except Empty:
                                break
                        if isinstance(request, Stop):
                            if request.announcement:
                                accepted = dll.Tolk_Output(request.announcement, True)
                                self.report({'event': 'tolk_output', 'accepted': bool(accepted), 'text': request.announcement})
                            return
                        accepted = dll.Tolk_Output(request, True) if request else dll.Tolk_Silence()
                        self.report({'event': 'tolk_output' if request else 'tolk_silence', 'accepted': bool(accepted), 'text': request})
                        if request and not accepted:
                            self.report({'event': 'speech_rejected', 'reader': dll.Tolk_DetectScreenReader(), 'message': 'Tolk rechazó el anuncio del control.'})
                finally:
                    dll.Tolk_Unload()
        except Exception as error:
            self.report({'event': 'speech_error', 'error': str(error)})
