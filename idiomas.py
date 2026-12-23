"""Idiomas aceitos: código -> (nome em português, nome em inglês)."""
DESTINOS = {
    "pt": ("Português (Brasil)", "Brazilian Portuguese"), "pt-PT": ("Português (Portugal)", "European Portuguese"),
    "en": ("Inglês", "English"), "es": ("Espanhol", "Spanish"), "ja": ("Japonês", "Japanese"),
    "ko": ("Coreano", "Korean"), "zh-CN": ("Chinês simplificado", "Simplified Chinese"),
    "zh-TW": ("Chinês tradicional", "Traditional Chinese"), "fr": ("Francês", "French"),
    "de": ("Alemão", "German"), "it": ("Italiano", "Italian"), "ru": ("Russo", "Russian"),
    "uk": ("Ucraniano", "Ukrainian"), "pl": ("Polonês", "Polish"), "nl": ("Holandês", "Dutch"),
    "sv": ("Sueco", "Swedish"), "no": ("Norueguês", "Norwegian"), "da": ("Dinamarquês", "Danish"),
    "fi": ("Finlandês", "Finnish"), "cs": ("Tcheco", "Czech"), "sk": ("Eslovaco", "Slovak"),
    "hu": ("Húngaro", "Hungarian"), "ro": ("Romeno", "Romanian"), "bg": ("Búlgaro", "Bulgarian"),
    "el": ("Grego", "Greek"), "tr": ("Turco", "Turkish"), "ar": ("Árabe", "Arabic"),
    "he": ("Hebraico", "Hebrew"), "fa": ("Persa", "Persian"), "hi": ("Hindi", "Hindi"),
    "th": ("Tailandês", "Thai"), "vi": ("Vietnamita", "Vietnamese"), "id": ("Indonésio", "Indonesian"),
    "ms": ("Malaio", "Malay"), "tl": ("Filipino", "Filipino"), "ca": ("Catalão", "Catalan"),
    "hr": ("Croata", "Croatian"), "sr": ("Sérvio", "Serbian"), "lt": ("Lituano", "Lithuanian"),
    "lv": ("Letão", "Latvian"), "et": ("Estoniano", "Estonian"),
}
JAPONES = {
    "pt": "ポルトガル語 (ブラジル)", "pt-PT": "ポルトガル語 (ポルトガル)", "en": "英語", "es": "スペイン語", "ja": "日本語",
    "ko": "韓国語", "zh-CN": "中国語 (簡体字)", "zh-TW": "中国語 (繁体字)", "fr": "フランス語", "de": "ドイツ語",
    "it": "イタリア語", "ru": "ロシア語", "uk": "ウクライナ語", "pl": "ポーランド語", "nl": "オランダ語",
    "sv": "スウェーデン語", "no": "ノルウェー語", "da": "デンマーク語", "fi": "フィンランド語", "cs": "チェコ語",
    "sk": "スロバキア語", "hu": "ハンガリー語", "ro": "ルーマニア語", "bg": "ブルガリア語", "el": "ギリシャ語",
    "tr": "トルコ語", "ar": "アラビア語", "he": "ヘブライ語", "fa": "ペルシア語", "hi": "ヒンディー語", "th": "タイ語",
    "vi": "ベトナム語", "id": "インドネシア語", "ms": "マレー語", "tl": "フィリピン語", "ca": "カタルーニャ語",
    "hr": "クロアチア語", "sr": "セルビア語", "lt": "リトアニア語", "lv": "ラトビア語", "et": "エストニア語",
}
# O Whisper não separa variantes: só existe "pt" e "zh".
FALADOS = {"pt": ("Português", "Portuguese"), "zh": ("Chinês", "Chinese"),
           **{c: n for c, n in DESTINOS.items() if "-" not in c and c != "pt"}}
NATIVOS = {"pt": "Português", "en": "English", "es": "Español", "ja": "日本語", "ko": "한국어", "zh-CN": "中文",
           "fr": "Français", "de": "Deutsch", "ru": "Русский"}


def destinos(i):
    """i: 0 português, 1 inglês, 2 japonês."""
    return {c: JAPONES[c] if i == 2 else n[i] for c, n in DESTINOS.items()}


def falados(i, automatico):
    return {"auto": automatico, **{c: {"pt": "ポルトガル語", "zh": "中国語"}.get(c) or JAPONES[c] if i == 2 else n[i]
                                    for c, n in FALADOS.items()}}


# O Scribe responde com códigos de três letras.
ISO3 = {"por": "pt", "eng": "en", "spa": "es", "jpn": "ja", "kor": "ko", "zho": "zh", "cmn": "zh", "fra": "fr",
        "deu": "de", "ita": "it", "rus": "ru", "ukr": "uk", "pol": "pl", "nld": "nl", "swe": "sv", "nor": "no",
        "dan": "da", "fin": "fi", "ces": "cs", "slk": "sk", "hun": "hu", "ron": "ro", "bul": "bg", "ell": "el",
        "tur": "tr", "ara": "ar", "heb": "he", "fas": "fa", "hin": "hi", "tha": "th", "vie": "vi", "ind": "id",
        "msa": "ms", "fil": "tl", "tgl": "tl", "cat": "ca", "hrv": "hr", "srp": "sr", "lit": "lt", "lav": "lv",
        "est": "et"}
