import json, logging, time
from pathlib import Path
from typing import List, Dict
from .models import WatchEntry, Ad

log = logging.getLogger("gunpost_watcher.storage")

class JsonStore:
    def __init__(self, path: str):
        self.path = Path(path)
        self.data = {"channels": {}}
        self._load()

    def _load(self):
        if self.path.exists():
            try: self.data = json.loads(self.path.read_text())
            except: log.warning("Corrupt store, reset"); self.data = {"channels": {}}

    def _save(self):
        # Ensure parent directory exists
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Write to a safe temp file next to the final file, then atomic replace
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def list(self, chan: int) -> List[WatchEntry]:
        ch = self.data.setdefault("channels", {}).setdefault(str(chan), {})
        raw = ch.setdefault("watches", [])
        return [WatchEntry(url=w["url"], label=w.get("label",""), seen=set(w.get("seen",[])), last_check=w.get("last_check",0)) for w in raw]

    def save(self, chan: int, ws: List[WatchEntry]):
        self.data["channels"][str(chan)] = {"watches":[{"url":w.url,"label":w.label,"seen":list(w.seen),"last_check":w.last_check} for w in ws]}
        self._save()

    def add(self, chan:int,url:str,label:str=""):
        ws = self.list(chan)
        if any(w.url==url for w in ws): raise ValueError("Already exists")
        ws.append(WatchEntry(url,label))
        self.save(chan,ws)

    def add_with_seen(self, channel_id: int, url: str, label: str, seen_keys: set[str], last_check: int) -> None:
        """Create a watch already primed with seen keys (no first-run spam)."""
        ch = self.data.setdefault("channels", {}).setdefault(str(channel_id), {})
        watches = ch.setdefault("watches", [])
        if any(w.get("url") == url for w in watches):
            raise ValueError("Watch already exists for this URL")
        watches.append({
            "url": url,
            "label": label or "",
            "seen": sorted(list(seen_keys)),
            "last_check": int(last_check),
        })
        self._save()

    def remove(self,chan:int,idx:int)->WatchEntry:
        ws=self.list(chan); i=idx-1
        if i<0 or i>=len(ws): raise IndexError("Bad index")
        r = ws.pop(i); self.save(chan,ws); return r

    def mark_seen(self,chan:int,url:str,ads:List[Ad]):
        ws = self.list(chan); now=int(time.time())
        for w in ws:
            if w.url == url:
                for a in ads:
                    if a.key: w.seen.add(a.key)
                w.last_check = now
        self.save(chan,ws)
