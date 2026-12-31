# Pune scriptul „Unelte REAPER.lua” în REAPER și în __startup.lua, ca să pornească odată cu REAPER.
# Folosit și de installTasks.py, la dezinstalare.

import os
import re

from logHandler import log

NUME = "Unelte REAPER.lua"
SURSA = os.path.join(os.path.dirname(os.path.abspath(__file__)), NUME)


# bucata din __startup.lua (comentariul și cele două rânduri) care ne pornește scriptul
TIPAR = (r"(?:\n?-- Unelte REAPER:[^\n]*\n)?"
	r"do local id = reaper\.AddRemoveReaScript\(true, 0, \[\[[^\]\n]*[\\/]Unelte REAPER\.lua\]\], true\)\n"
	r"if id and id ~= 0 then reaper\.Main_OnCommand\(id, 0\) end end\n?")


def _scripturi():
	resurse = os.path.join(os.environ.get("APPDATA", ""), "REAPER")
	return os.path.join(resurse, "Scripts") if os.path.isdir(resurse) else None


def _schimba_startup(scripturi, cale_noua):
	startup = os.path.join(scripturi, "__startup.lua")
	try:
		# surrogateescape: ce au scris alte programe acolo rămâne exact cum era
		with open(startup, encoding="utf-8", errors="surrogateescape") as f:
			vechi = f.read()
	except FileNotFoundError:
		vechi = ""
	nou = vechi
	nou = re.sub(TIPAR, "", nou)
	if cale_noua:
		if nou and not nou.endswith("\n"):
			nou += "\n"
		nou += ("\n-- Unelte REAPER: ajutorul addonului NVDA, cu funcțiile oprite la început\n"
			"do local id = reaper.AddRemoveReaScript(true, 0, [[" + cale_noua + "]], true)\n"
			"if id and id ~= 0 then reaper.Main_OnCommand(id, 0) end end\n")
	if nou != vechi:
		with open(startup + ".tmp", "w", encoding="utf-8", errors="surrogateescape") as f:
			f.write(nou)
		os.replace(startup + ".tmp", startup)


def pune_in_reaper():
	scripturi = _scripturi()
	if not scripturi:
		return                    # REAPER nu e instalat (sau e portabil)
	try:
		os.makedirs(scripturi, exist_ok=True)
		cale = os.path.join(scripturi, NUME)
		with open(SURSA, "rb") as f:
			nou = f.read()
		vechi = None
		if os.path.exists(cale):
			with open(cale, "rb") as f:
				vechi = f.read()
		if vechi != nou:
			with open(cale, "wb") as f:
				f.write(nou)
		_schimba_startup(scripturi, cale)
	except OSError as e:
		log.error("Unelte REAPER: scriptul din REAPER: %s" % e)


def scoate_din_reaper():
	scripturi = _scripturi()
	if not scripturi:
		return
	try:
		_schimba_startup(scripturi, None)
		cale = os.path.join(scripturi, NUME)
		if os.path.exists(cale):
			os.remove(cale)
	except OSError as e:
		log.error("Unelte REAPER: scoaterea din REAPER: %s" % e)
