"""Lee los extractos de Catamarca en Tu Jugada y los guarda en data.json."""
import datetime as dt, json, re, sys, time
import requests
from bs4 import BeautifulSoup

URL = "https://www.tujugada.com.ar/quiniela-catamarca.asp"
TITULO = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(Primera|Matutina|Vespertina|de la Tarde|Nocturna)\s+\d{1,2}:\d{2}", re.I)
TURNOS = {t.lower(): t for t in ["Primera", "Matutina", "Vespertina", "de la Tarde", "Nocturna"]}
ORDEN = [p for i in range(1, 11) for p in (i, i + 10)]  # la tabla va 1, 11, 2, 12...

def numeros(bloque):
    inicio = re.search(r"N[UÚ]MERO", bloque, re.I)
    if not inicio:
        return None
    resto, hallados = bloque[inicio.end():], {}
    for pos in ORDEN:
        m = re.search(rf"(?<!\d){pos}(?!\d)", resto)
        if not m or m.start() > 60:
            return None
        resto = resto[m.end():]
        n = re.search(r"(?<!\d)\d{4}(?!\d)|----", resto)
        if not n or n.group() == "----" or n.start() > 900:  # el 2° puesto trae un aviso largo
            return None
        hallados[pos] = n.group()
        resto = resto[n.end():]
    return " ".join(hallados[p] for p in range(1, 21))

def leer(html):
    texto = " ".join(BeautifulSoup(html, "html.parser").stripped_strings)
    titulos = list(TITULO.finditer(texto))
    for i, t in enumerate(titulos):
        fin = titulos[i + 1].start() if i + 1 < len(titulos) else len(texto)
        nums = numeros(texto[t.end():fin])
        if nums:
            d, m, a, turno = t.groups()
            yield f"{a}-{int(m):02}-{int(d):02}", TURNOS[turno.lower()], nums

def main():
    try:
        with open("data.json", encoding="utf-8") as f:
            datos = json.load(f)
    except FileNotFoundError:
        datos = {}
    hoy = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()
    urls = [URL] + [f"{URL}?sorteo={hoy - dt.timedelta(days=n):%d%m%Y}" for n in (0, 1)]
    leidos = 0
    for url in urls:
        r = requests.get(url, timeout=30, headers={"User-Agent": "lector-quiniela personal"})
        r.raise_for_status()
        r.encoding = r.apparent_encoding
        for fecha, turno, nums in leer(r.text):
            datos.setdefault(fecha, {})[turno] = nums
            leidos += 1
        time.sleep(3)
    if not leidos:
        sys.exit("No pude leer ningún sorteo: la página cambió o bloqueó la lectura.")
    datos = {f: datos[f] for f in sorted(datos)[-60:]}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(f"Listo: {leidos} extractos leídos.")

if __name__ == "__main__":
    main()
