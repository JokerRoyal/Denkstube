# -*- coding: utf-8 -*-
"""
Macht aus den Bildschirmfotos im Ordner „Für Mama" saubere Kartenbilder:
schneidet die Bedienleiste und die Bildunterschrift weg, ordnet jedes Bild
einer der 40 Drogen zu und schreibt die Sammeldatei für die Kräuterkammer.

    python fotos-zuschneiden.py "C:\\Users\\NEUER\\OneDrive\\Bilder\\Für Mama"

Die Zuordnung läuft über die Bildunterschrift, die unten im Bildschirmfoto
steht — die habe ich einmal ausgelesen und hier als Liste hinterlegt, damit
nichts verwechselt wird. Vorschau landet in Fotos\\zuschnitt\\, die
Sammeldatei in fotos-kraeuterkammer.json.
"""

import base64, io, json, os, sys

MAX_KANTE = 430
GUETE = 46

HIER = os.path.dirname(os.path.abspath(__file__))
VORSCHAU = os.path.join(HIER, 'Fotos', 'zuschnitt')
ZIEL = os.path.join(HIER, 'fotos-kraeuterkammer.json')

# Reihenfolge wie sorted(glob('*.jpeg')) — aus den Bildunterschriften gelesen.
UNTERSCHRIFTEN = [
    'Wermutkraut (Details)', 'Weißdornblätter mit Blüten (Details)', 'Wermutkraut',
    'Wacholderbeeren', 'Thymiankraut (Details)', 'Thymiankraut',
    'Tausendgüldenkraut (Details)', 'Tausendgüldenkraut', 'Weißdornblätter mit Blüten',
    'Süßholzwurzel', 'Spitzwegerichkraut (Details)', 'Spitzwegerichkraut',
    'Schafgarbenkraut (Details)', 'Schafgarbenkraut', 'Schachtelhalmkraut (Details)',
    'Schachtelhalmkraut', 'Salbeiblätter (Details)', 'Süßholzwurzel (Details)',
    'Rosmarinblätter (Details)', 'Salbeiblätter', 'Ringelblumenblüten (Details)',
    'Ringelblumenblüten', 'Primelwurzel (Details)', 'Primelwurzel', 'Rosmarinblätter',
    'Mistelkraut (Details)', 'Mistelkraut', 'Melissenblätter (Details)',
    'Pfefferminzblätter', 'Malvenblüten (Details)', 'Malvenblüten',
    'Löwenzahnkraut (Details)', 'Melissenblätter', 'Lindenblüten (Details)',
    'Löwenzahnkraut', 'Leinsamen', 'Lindenblüten', 'Lavendelblüten', 'Kürbissamen',
    'Kümmelfrüchte', 'Hopfenzapfen (Details)', 'Hopfenzapfen',
    'Lavendelblüten (Details)', 'Heidelbeeren', 'Hagebutten', 'Gewürznelken',
    'Holunderblüten (Details)', 'Flohsamen', 'Flohsamen (Details)', 'Fenchelfrüchte',
    'Enzianwurzel (Details)', 'Enzianwurzel', 'Eichenrinde (Details)', 'Eichenrinde',
    'Fenchelfrüchte (Details)', 'Eibischwurzel', 'Birkenblätter (Details)',
    'Birkenblätter', 'Baldrianwurzel (Details)', 'Baldrianwurzel',
    'Bärentraubenblätter (Details)', 'Eibischwurzel (Details)', 'Arnikablüten (Details)',
    'Arnikablüten', 'Anisfrüchte (Details)', 'Bärentraubenblätter', 'Anisfrüchte',
]

# Die Galerie nennt zwei Drogen anders als das Seminarblatt
ANDERS = {
    'Hagebutten': 'Hagebuttenfrüchte',
    'Löwenzahnkraut': 'Löwenzahnwurzel mit Kraut',
}


def drogennamen():
    import re
    text = io.open(os.path.join(HIER, 'der-merkweg.html'), encoding='utf-8').read()
    a = text.index('const DROGEN = [')
    e = text.index('\n];', a)
    return re.findall(r"\{n:'([^']+)'", text[a:e])


def inhaltsflaeche(bild):
    """Sucht das eigentliche Foto: die Leiste unten und die Raender sind
       einfarbig hell oder dunkel, das Foto ist unruhig. Zeilen- und
       Spaltenstreuung verraten, wo es aufhoert."""
    from PIL import ImageStat
    g = bild.convert('L')
    b, h = g.size
    punkte = list(g.getdata())

    def unruhig(teil):
        """Leisten- und Randzeilen sind fast einfarbig, auch mit kleiner
           Schrift darin. Foto heisst: die wenigsten Punkte liegen beim
           haeufigsten Wert."""
        teil = sorted(teil)
        m = teil[len(teil)//2]
        nah = sum(1 for q in teil if abs(q - m) <= 8)
        return nah / len(teil) < 0.6

    def zeile_unruhig(y):
        return unruhig(punkte[y*b:(y+1)*b][::3])

    def spalte_unruhig(x):
        return unruhig([punkte[y*b + x] for y in range(0, h, 3)])

    unten = h
    while unten > h * 0.5 and not zeile_unruhig(unten - 1):
        unten -= 1
    oben = 0
    while oben < h * 0.4 and not zeile_unruhig(oben):
        oben += 1
    links = 0
    while links < b * 0.3 and not spalte_unruhig(links):
        links += 1
    rechts = b
    while rechts > b * 0.7 and not spalte_unruhig(rechts - 1):
        rechts -= 1
    if unten - oben < h * 0.3 or rechts - links < b * 0.3:
        return (0, 0, b, h)
    return (links, oben, rechts, unten)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    from PIL import Image
    ordner = sys.argv[1]
    dateien = sorted(f for f in os.listdir(ordner) if f.lower().endswith('.jpeg'))
    if len(dateien) != len(UNTERSCHRIFTEN):
        print('Achtung: %d Dateien, aber %d Unterschriften hinterlegt.'
              % (len(dateien), len(UNTERSCHRIFTEN)))
        print('Die Zuordnung stimmt dann nicht — abgebrochen.')
        return

    namen = drogennamen()
    if not os.path.isdir(VORSCHAU):
        os.makedirs(VORSCHAU)

    # Je Droge das beste Bild: Nahaufnahme vor „(Details)"
    beste = {}
    for datei, titel in zip(dateien, UNTERSCHRIFTEN):
        details = titel.endswith('(Details)')
        roh = titel.replace(' (Details)', '')
        droge = ANDERS.get(roh, roh)
        if droge not in namen:
            print('  unbekannt:', titel)
            continue
        vorhanden = beste.get(droge)
        if not vorhanden or (vorhanden[1] and not details):
            beste[droge] = (datei, details)

    fotos, gesamt = {}, 0
    for droge in namen:
        if droge not in beste:
            continue
        datei, details = beste[droge]
        with Image.open(os.path.join(ordner, datei)) as bild:
            bild = bild.convert('RGB')
            bild = bild.crop(inhaltsflaeche(bild))
            if details:
                # Die Uebersichtsaufnahmen stehen auf Weiss, da bleibt die
                # Leiste stehen — unten eine Handbreit abschneiden.
                bild = bild.crop((0, 0, bild.width, int(bild.height * 0.93)))
            faktor = min(1.0, MAX_KANTE / max(bild.size))
            if faktor < 1.0:
                bild = bild.resize((int(bild.width*faktor), int(bild.height*faktor)),
                                   Image.LANCZOS)
            bild.save(os.path.join(VORSCHAU, droge.replace('ß','ss') + '.jpg'),
                      'JPEG', quality=GUETE, optimize=True)
            puffer = io.BytesIO()
            bild.save(puffer, 'JPEG', quality=GUETE, optimize=True)
            daten = puffer.getvalue()
        fotos[droge] = 'data:image/jpeg;base64,' + base64.b64encode(daten).decode('ascii')
        gesamt += len(daten)
        print('  %-28s %4d x %4d  %3d KB%s' % (droge, bild.width, bild.height,
              len(daten)//1024, '  (Details)' if details else ''))

    io.open(ZIEL, 'w', encoding='utf-8').write(json.dumps(
        {'v': 1, 'fotos': fotos}, ensure_ascii=False))

    fehlt = [n for n in namen if n not in fotos]
    print()
    print('%d von %d Drogen haben ein Foto, zusammen %.2f MB (als Text %.2f MB).'
          % (len(fotos), len(namen), gesamt/1048576.0, gesamt*1.37/1048576.0))
    if fehlt:
        print('Ohne Foto: ' + ', '.join(fehlt))
    print('Vorschau:', VORSCHAU)
    print('Sammeldatei:', ZIEL)


if __name__ == '__main__':
    main()
