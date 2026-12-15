"""Prueba en seco del filtro de titulares fuera de tema (sin red)."""
import importlib.util, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("news", ROOT / "scripts" / "news.py")
news = importlib.util.module_from_spec(spec)
spec.loader.exec_module(news)

FUERA = [
    "My husband’s family cut us out of his grandmother’s will and ghosted us. How can we get justice?",
    "I’m 55, inherited an $850,000 IRA and owe $300,000 on my house at 5.5%. Should I pay off my mortgage?",
    "I’m 68, retired and live on $98,000 a year. Would a $400,000 lump-sum settlement kill me in taxes?",
    "COVID cases are spiking as a new ‘perijove’ variant looks ‘primed to infect more people’",
    "‘We’ll never run out of money’: My husband and I are retired with $3 million. Why do I feel guilty about our success?",
    "My late mother promised me her jewelry 10 years ago. Now my sister wants proof it’s mine. What can I do?",
    "‘I’m so stressed’: My wife wants to buy a $450,000 home, but we have three children and only $80,000 in cash. Who’s right?",
    "Tengo 60 años y quiero jubilarme: ¿qué hago con mi plan de pensiones?",
]
DENTRO = [
    "Bank stocks are flashing a warning about consumers and the economy that the rest of the market hasn’t caught on",
    "Microsoft’s stock is having its worst day since February. Here’s why.",
    "Private equity in your 401(k)? Trump says yes. Warren Buffett said no.",
    "La Fed opta por subir los tipos en 25 puntos básicos en su segundo incremento del año",
    "Federal Reserve issues FOMC statement",
    "SEC Charges Co-Founders, Former CFO, and Tennessee-Based Whiskey Company Uncle Nearest",
    "Spotify recortará unos 400 empleos, el 5% de su plantilla",
    "Investing in variant-proof portfolios",
    "'Not a glass-half-empty market': Pimco sees fixed income ETFs as key tool for fighting volatility",
    "‘Not crawl under your desk’ situation, but Janus Henderson Investors delivers bull market warning as growth scare concerns climb",
    "‘We’ll never run out of money’ is what investors said before the crash",
    "Warren Buffett left 99% of his estate to charity, but that’s not the most surprising part",  # «variant» sola no basta
]


def test_fuera_de_tema():
    for t in FUERA:
        assert news.fuera_de_tema(t), t
    for t in DENTRO:
        assert not news.fuera_de_tema(t), t


def test_datos_actuales_sin_fuera_de_tema():
    items = json.loads((ROOT / "data" / "news.json").read_text(encoding="utf-8"))["items"]
    malos = [x["t"] for x in items if news.fuera_de_tema(x["t"])]
    assert not malos, malos
