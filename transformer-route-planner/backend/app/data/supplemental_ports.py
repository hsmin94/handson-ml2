"""캐나다·멕시코 주요 상업 항구 (공개 정부·항만청 자료 기반)."""

from app.models.schemas import PortInfo

# Transport Canada CPA 및 주요 국제 무역 항만
CANADA_PORTS: list[PortInfo] = [
    PortInfo(id="cavan", name="Port of Vancouver", name_ko="밴쿠버항", lat=49.290, lon=-123.114, country="CA", state="BC"),
    PortInfo(id="caprr", name="Port of Prince Rupert", name_ko="프린스루퍼트항", lat=54.315, lon=-130.323, country="CA", state="BC"),
    PortInfo(id="camtr", name="Port of Montreal", name_ko="몬트리올항", lat=45.508, lon=-73.554, country="CA", state="QC"),
    PortInfo(id="cahal", name="Port of Halifax", name_ko="핼리팩스항", lat=44.648, lon=-63.575, country="CA", state="NS"),
    PortInfo(id="casjb", name="Port of Saint John", name_ko="세인트존항", lat=45.273, lon=-66.063, country="CA", state="NB"),
    PortInfo(id="caque", name="Port of Quebec", name_ko="퀘벡항", lat=46.819, lon=-71.202, country="CA", state="QC"),
    PortInfo(id="caham", name="Port of Hamilton", name_ko="해밀턴항", lat=43.279, lon=-79.865, country="CA", state="ON"),
    PortInfo(id="cathu", name="Port of Thunder Bay", name_ko="선더베이항", lat=48.407, lon=-89.215, country="CA", state="ON"),
    PortInfo(id="casep", name="Port of Sept-Iles", name_ko="셉트일항", lat=50.200, lon=-66.382, country="CA", state="QC"),
    PortInfo(id="casag", name="Port of Saguenay", name_ko="사그네항", lat=48.416, lon=-71.066, country="CA", state="QC"),
    PortInfo(id="catro", name="Port of Trois-Rivieres", name_ko="트루아리비에르항", lat=46.343, lon=-72.543, country="CA", state="QC"),
    PortInfo(id="canan", name="Port of Nanaimo", name_ko="나나이모항", lat=49.167, lon=-123.940, country="CA", state="BC"),
    PortInfo(id="cavic", name="Port of Victoria", name_ko="빅토리아항", lat=48.428, lon=-123.366, country="CA", state="BC"),
    PortInfo(id="casjf", name="Port of St. John's", name_ko="세인트존스항", lat=47.561, lon=-52.712, country="CA", state="NL"),
    PortInfo(id="cawin", name="Port of Windsor", name_ko="윈저항", lat=42.317, lon=-83.036, country="CA", state="ON"),
    PortInfo(id="caosh", name="Port of Oshawa", name_ko="오샤와항", lat=43.863, lon=-78.829, country="CA", state="ON"),
]

# Mexico IMT/SCT 주요 국제 상업·컨테이너 항만
MEXICO_PORTS: list[PortInfo] = [
    PortInfo(id="mxzlo", name="Port of Manzanillo", name_ko="만사니요항", lat=19.053, lon=-104.319, country="MX", state="COL"),
    PortInfo(id="mxlzc", name="Port of Lazaro Cardenas", name_ko="라사로카르데나스항", lat=17.939, lon=-102.167, country="MX", state="MIC"),
    PortInfo(id="mxver", name="Port of Veracruz", name_ko="베라크루스항", lat=19.202, lon=-96.133, country="MX", state="VER"),
    PortInfo(id="mxalt", name="Port of Altamira", name_ko="알타미라항", lat=22.392, lon=-97.918, country="MX", state="TAM"),
    PortInfo(id="mxens", name="Port of Ensenada", name_ko="엔세나다항", lat=31.849, lon=-116.624, country="MX", state="BCN"),
    PortInfo(id="mxmaz", name="Port of Mazatlan", name_ko="마사틀란항", lat=23.199, lon=-106.422, country="MX", state="SIN"),
    PortInfo(id="mxpro", name="Port of Progreso", name_ko="프로그레소항", lat=21.285, lon=-89.665, country="MX", state="YUC"),
    PortInfo(id="mxcoa", name="Port of Coatzacoalcos", name_ko="코아트사코알코스항", lat=18.149, lon=-94.415, country="MX", state="VER"),
    PortInfo(id="mxtam", name="Port of Tampico", name_ko="탐피코항", lat=22.231, lon=-97.838, country="MX", state="TAM"),
    PortInfo(id="mxgym", name="Port of Guaymas", name_ko="과이마스항", lat=27.919, lon=-110.899, country="MX", state="SON"),
    PortInfo(id="mxsal", name="Port of Salina Cruz", name_ko="살리나크루스항", lat=16.167, lon=-95.203, country="MX", state="OAX"),
    PortInfo(id="mxtop", name="Port of Topolobampo", name_ko="토폴로밤포항", lat=25.602, lon=-109.050, country="MX", state="SIN"),
]
