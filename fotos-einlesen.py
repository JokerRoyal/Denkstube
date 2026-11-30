# -*- coding: utf-8 -*-
"""
Macht aus einem Ordner voller Fotos **eine** Datei, die sich in der
Kräuterkammer mit einem Tipp einlesen lässt — statt vierzig Mal einzeln.

Gedacht für eure eigenen Aufnahmen: die Drogendöschen auf den Küchentisch,
abfotografieren, Dateien nach der Droge benennen (Kamillenblueten.jpg,
"03 Baerentraubenblaetter.jpg", egal — Hauptsache der Name steht drin).

    python fotos-einlesen.py "C:\\Pfad\\zu\\den\\Fotos"

Heraus kommt `fotos-kraeuterkammer.json`. Diese Datei aufs Handy schicken,
in der Kräuterkammer auf „Fotos aus Datei einlesen" tippen, fertig.

Die Bilder werden auf 560 Pixel verkleinert, damit vierzig Stück in den
Browserspeicher passen. Was nicht zugeordnet werden kann, wird am Ende
aufgelistet — dann die Datei umbenennen und noch einmal laufen lassen.

Wichtig: Was ihr einlest, bleibt auf dem Gerät. Fremde Fotos gehören nicht
in die öffentliche Fassung der App.
"""

import base64, io, json, os, re, sys

MAX_KANTE = 560
GUETE = 55

HIER = os.path.dirname(os.path.abspath(__file__))
QUELLE = os.path.join(HIER, 'der-merkweg.html')
ZIEL = os.path.join(HIER, 'fotos-kraeuterkammer.json')


def drogennamen():
    text = io.open(QUELLE, encoding='utf-8').read()
    anfang = text.index('const DROGEN = [')
    ende = text.index('\n];', anfang)
    return re.findall(r"\{n:'([^']+)'", text[anfang:ende])


def schlicht(wort):
    """Alles klein, Umlaute ausgeschrieben, nur Buchstaben — zum Vergleichen."""
    w = wort.lower()
    for a, b in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
        w = w.replace(a, b)
    return re.sub(r'[^a-z]', '', w)


def zuordnen(dateiname, namen):
    k = schlicht(os.path.splitext(dateiname)[0])
    treffer = []
    for n in namen:
        s = schlicht(n)
        if s in k or k in s:
            treffer.append((len(s), n))
        else:
            # auch ein ordentliches Teilstück zählt (Kamille -> Kamillenblüten)
            kern = s[:max(6, len(s) - 8)]
            if kern and kern in k:
                treffer.append((len(kern), n))
    if not treffer:
        return None
    treffer.sort(reverse=True)
    return treffer[0][1]


def verkleinern(pfad):
    from PIL import Image
    with Image.open(pfad) as bild:
        bild = bild.convert('RGB')
        faktor = min(1.0, MAX_KANTE / max(bild.size))
        if faktor < 1.0:
            neu = (int(bild.width * faktor), int(bild.height * faktor))
            bild = bild.resize(neu, Image.LANCZOS)
        puffer = io.BytesIO()
        bild.save(puffer, 'JPEG', quality=GUETE, optimize=True)
        return puffer.getvalue()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    ordner = sys.argv[1]
    if not os.path.isdir(ordner):
        print('Diesen Ordner gibt es nicht:', ordner)
        return
    namen = drogennamen()
    print('%d Drogen in der App.' % len(namen))

    fotos, offen, unklar = {}, list(namen), []
    gesamt = 0
    for datei in sorted(os.listdir(ordner)):
        if not datei.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.heic')):
            continue
        droge = zuordnen(datei, namen)
        if not droge:
            unklar.append(datei)
            continue
        try:
            daten = verkleinern(os.path.join(ordner, datei))
        except Exception as e:
            unklar.append('%s (%s)' % (datei, str(e)[:40]))
            continue
        fotos[droge] = 'data:image/jpeg;base64,' + base64.b64encode(daten).decode('ascii')
        gesamt += len(daten)
        if droge in offen:
            offen.remove(droge)
        print('  %-30s <- %s  (%d KB)' % (droge, datei, len(daten) // 1024))

    io.open(ZIEL, 'w', encoding='utf-8').write(json.dumps(
        {'v': 1, 'fotos': fotos}, ensure_ascii=False))

    print()
    print('%d Fotos zugeordnet, zusammen %.1f MB.' % (len(fotos), gesamt / 1048576.0))
    if gesamt > 3.2 * 1048576:
        print('ACHTUNG: Das ist viel für den Browserspeicher. Lass MAX_KANTE kleiner laufen.')
    if unklar:
        print('Nicht zugeordnet (Datei umbenennen und noch einmal starten):')
        for u in unklar:
            print('   -', u)
    if offen:
        print('Noch ohne Foto: ' + ', '.join(offen))
    print()
    print('Fertig:', ZIEL)
    print('Diese Datei aufs Handy schicken und in der Kräuterkammer einlesen.')


if __name__ == '__main__':
    main()
