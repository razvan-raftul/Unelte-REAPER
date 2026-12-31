# La dezinstalare: scoate și scriptul din REAPER.

import importlib.util
import os

from logHandler import log


def onUninstall():
	try:
		cale = os.path.join(os.path.dirname(os.path.abspath(__file__)), "globalPlugins", "unelteReaper", "instalare.py")
		spec = importlib.util.spec_from_file_location("unelteReaper_instalare", cale)
		m = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(m)
		m.scoate_din_reaper()
	except Exception as e:
		log.error("Unelte REAPER: dezinstalare: %s" % e)
