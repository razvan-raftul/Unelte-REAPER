# Unelte REAPER – addon NVDA care adună toate funcțiile pentru REAPER.
# Scriptul „Unelte REAPER.lua” măsoară în REAPER și scrie mesaje; aici se aud. Funcțiile sunt oprite la
# deschiderea REAPER și se pornesc cu scurtătura lor, prinsă doar când ești în REAPER.
# O funcție nouă: un tabel nou în script și încă o comandă mai jos.

import os
import re
import threading
import time

import api
import globalPluginHandler
import queueHandler
import tones
import ui
import wx
from logHandler import log
from scriptHandler import script

from . import actualizare, instalare

_TEMP = os.environ.get("TEMP", "")
MESAJE = os.path.join(_TEMP, "reaper_unelte.txt")
COMENZI = os.path.join(_TEMP, "reaper_unelte_comenzi.txt")
BIPURI = {"distors": (1200, 80), "urca": (500, 80)}


def citeste(cale):
	"""Rândurile întregi din fișier: [(număr, text)]"""
	try:
		with open(cale, encoding="utf-8", errors="replace") as f:
			date = f.read()
	except OSError:
		return []
	return [(int(n), t) for n, t in re.findall(r"^(\d+) (.*)\n", date, re.M)]


def ultimul(randuri):
	return max((n for n, t in randuri), default=0)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	scriptCategory = "Unelte REAPER"

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self._opreste = threading.Event()
		self._ultimul = ultimul(citeste(MESAJE))     # nu spunem ce era deja acolo la pornirea NVDA
		self._comenzi = citeste(COMENZI)[-5:]
		threading.Thread(target=self._bucla, daemon=True).start()
		threading.Thread(target=instalare.pune_in_reaper, daemon=True).start()
		actualizare.verifica_mai_tarziu()

	def _bucla(self):
		while not self._opreste.wait(0.05):
			try:
				self._citeste_noi()
			except Exception:
				log.exception("Unelte REAPER")

	def _citeste_noi(self):
		for numar, rest in citeste(MESAJE):
			if numar > self._ultimul:
				self._ultimul = numar
				tip, _, text = rest.partition(" ")
				queueHandler.queueFunction(queueHandler.eventQueue, self._spune, tip, text)

	def _spune(self, tip, text):
		if tip in BIPURI:
			tones.beep(*BIPURI[tip])
		ui.message(text)              # fără să oprească vorbirea: se spune după ce termină OSARA

	def _comanda(self, gesture, ce):
		try:
			app = api.getForegroundObject().appModule.appName.lower()
		except Exception:
			app = ""
		if app != "reaper":
			gesture.send()          # în alte programe tasta rămâne a lor
			return
		inainte = self._ultimul
		numar = max(int(time.time() * 1000), ultimul(self._comenzi) + 1)
		self._comenzi = self._comenzi[-4:] + [(numar, ce)]
		try:
			with open(COMENZI, "w", encoding="utf-8") as f:
				f.write("".join("%d %s\n" % c for c in self._comenzi))
		except OSError as e:
			log.error("Unelte REAPER: comanda: %s" % e)
			return

		def verifica():
			if self._ultimul == inainte:
				ui.message("Unelte REAPER nu rulează. Repornește REAPER.")
		wx.CallLater(1500, verifica)

	@script(description="Pornește sau oprește detectorul de distors", gesture="kb:control+shift+alt+d")
	def script_distors(self, gesture):
		self._comanda(gesture, "distors")

	@script(description="Pornește sau oprește timpul spus la derulare", gesture="kb:control+shift+alt+t")
	def script_timp(self, gesture):
		self._comanda(gesture, "timp")

	@script(description="Spune unde ești în piesă și cât durează", gesture="kb:control+shift+alt+i")
	def script_info(self, gesture):
		self._comanda(gesture, "info")

	def terminate(self):
		self._opreste.set()
		super().terminate()
