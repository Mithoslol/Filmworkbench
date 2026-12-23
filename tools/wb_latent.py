"""H3 AV layout and shared chain decode."""
import numpy as np
import struct
import json
import os
KONTEXT_TOKENS=17
KONTEXT_BILDER=56
DT={"F32":np.float32,"F16":np.float16}


def st_lesen(pfad):
    with open(pfad, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        kopf = json.loads(f.read(n))
        roh = f.read()
    meta = kopf.pop("__metadata__", {})
    out = {}
    for k, v in kopf.items():
        if DT.get(v["dtype"]) is None:
            raise SystemExit(f"{pfad}: dtype {v['dtype']} nicht unterstuetzt")
        a, b = v["data_offsets"]
        out[k] = np.frombuffer(roh[a:b], dtype=DT[v["dtype"]]).reshape(v["shape"])
    return out, meta

def st_schreiben(pfad, tensoren, meta):
    kopf, teile, ofs = {}, [], 0
    for k, t in tensoren.items():
        t = np.ascontiguousarray(t.astype(np.float32))
        b = t.tobytes()
        kopf[k] = {"dtype": "F32", "shape": list(t.shape), "data_offsets": [ofs, ofs + len(b)]}
        teile.append(b)
        ofs += len(b)
    kopf["__metadata__"] = meta
    h = json.dumps(kopf, separators=(",", ":")).encode()
    h += b" " * ((8 - len(h) % 8) % 8)
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    tmp = pfad + ".tmp"
    with open(tmp, "wb") as f:
        f.write(struct.pack("<Q", len(h)))
        f.write(h)
        for b in teile:
            f.write(b)
    os.replace(tmp, pfad)

def bilder_vor_token(t):
    """Bilder vor Token t (Token 0 = 1 Bild, danach je 4; Gruppe = 5 Tokens = 17 Bilder)."""
    g, r = divmod(t, 5)
    return g * 17 + (0 if r == 0 else 1 + 4 * (r - 1))

def tokens_fuer_bilder(n):
    if n < 5 or n % 17 != 5:
        raise ValueError(f"{n} Bilder liegen nicht auf dem Raster 17k+5")
    return 5 * (n // 17) + 2

def ton_token(bild):
    return int(round(bild * 5 / 3))

def ram_gb(bilder, breite, hoehe):
    """Groesse des dekodierten Bildstapels in ComfyUI (float32 RGB) in GB."""
    return bilder * breite * hoehe * 12 / 1e9

def ram_frei_gb():
    """Freier Arbeitsspeicher des Rechners in GB (psutil) oder None, wenn nicht messbar."""
    try:
        import psutil
        return psutil.virtual_memory().available / 1e9
    except Exception:
        return None

def gesamt_latent(glieder, kontext=KONTEXT_BILDER):
    """glieder = [{"nr", "s2_latent" (Pfad), "bilder" (sichtbar laut kette.json oder None)}] in Kettenfolge.
    -> {"video", "audio", "meta", "bilder", "glieder": [{"nr", "bilder", "von", "bis", "tokens"}]}.
    Bild: Glied 1 ganz, je Folgeglied ohne die Bild-Tokens der ersten `kontext` Bilder (56 = 17 Tokens, 22 = 7). Tokenraster: 5er-Gruppen ueber 17 Bilder (1,4,4,4,4);
    Glied 1 hat 17m+5 Bilder, der Anschluss-Token 17 eines Folgeglieds setzt die letzte Teilgruppe des Vorgaengers genau fort.
    Ton (nur fuer die ungenutzte Tonspur der Bilddatei): je Glied die letzten round(F_neu*5/3)-round(F_alt*5/3) Ton-Tokens desselben
    S2-Latents nach globaler Bildposition. Jede Unstimmigkeit im Raster ist ein ValueError - lieber kein Kettenbild als ein verschobenes."""
    import numpy as np
    kontext_tokens = tokens_fuer_bilder(kontext)
    videos, audios, meta0, bild, out = [], [], None, 0, []
    for i, g in enumerate(glieder):
        try:
            lat, meta = st_lesen(g["s2_latent"])
        except SystemExit as x:
            raise ValueError(str(x)) from None
        if "video" not in lat or "audio" not in lat:
            raise ValueError(f"Glied {g['nr']}: S2-Latent ohne 'video'/'audio' ({sorted(lat)})")
        meta0 = meta0 or meta
        v, a = lat["video"], lat["audio"]
        t = v.shape[2]
        roh = bilder_vor_token(t - 1) + (1 if (t - 1) % 5 == 0 else 4)
        if roh % 17 != 5 or tokens_fuer_bilder(roh) != t:
            raise ValueError(f"Glied {g['nr']}: {t} Bild-Tokens liegen nicht auf dem Raster 17k+5 Bilder")
        if videos and v.shape[:2] + v.shape[3:] != videos[0].shape[:2] + videos[0].shape[3:]:
            raise ValueError(f"Glied {g['nr']}: Latentform {list(v.shape)} passt nicht zu Glied {glieder[0]['nr']} {list(videos[0].shape)}")
        if i == 0:
            neu_v, neu = v, roh
        else:
            if t <= kontext_tokens:
                raise ValueError(f"Glied {g['nr']}: nur {t} Bild-Tokens, nichts nach dem Kontext")
            neu_v, neu = v[:, :, kontext_tokens:], roh - kontext
            bisher = sum(x.shape[2] for x in videos)
            if bilder_vor_token(bisher) != bild:
                raise ValueError(f"Raster: der Anschluss von Glied {g['nr']} liegt nicht auf einer Tokengrenze")
            if bisher % 5 != kontext_tokens % 5:
                raise ValueError(f"Raster: der Anschluss-Token von Glied {g['nr']} setzt die Teilgruppe nicht fort")
        if g.get("bilder") is not None and int(g["bilder"]) != neu:
            raise ValueError(f"Glied {g['nr']}: das Latent liefert {neu} sichtbare Bilder, kette.json nennt {g['bilder']}")
        n_ton = ton_token(bild + neu) - ton_token(bild)
        if n_ton > a.shape[-1]:
            raise ValueError(f"Glied {g['nr']}: braucht {n_ton} Ton-Tokens, das Latent hat {a.shape[-1]}")
        videos.append(neu_v)
        audios.append(a[..., a.shape[-1] - n_ton:])
        out.append({"nr": g["nr"], "bilder": neu, "von": bild, "bis": bild + neu, "tokens": int(neu_v.shape[2])})
        bild += neu
    if not videos:
        raise ValueError("keine Glieder")
    V = np.concatenate(videos, axis=2)
    A = np.concatenate(audios, axis=-1)
    if tokens_fuer_bilder(bild) != V.shape[2]:
        raise ValueError(f"Gesamt: {V.shape[2]} Bild-Tokens passen nicht zu {bild} Bildern")
    if A.shape[-1] != ton_token(bild):
        raise ValueError(f"Gesamt: {A.shape[-1]} Ton-Tokens statt {ton_token(bild)}")
    return {"video": V, "audio": A, "meta": meta0 or {}, "bilder": bild, "glieder": out}
