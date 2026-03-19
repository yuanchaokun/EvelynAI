import os
import math
import random
import hashlib
from datetime import datetime, date, timedelta
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv()

app = FastAPI(title="EvelynAI 智能机票比价")

# ---------------------------------------------------------------------------
# Airport database
# ---------------------------------------------------------------------------
AIRPORTS: list[dict] = [
    # China mainland
    {"code": "PEK", "name": "北京首都国际机场", "city": "北京", "city_en": "Beijing", "country": "中国", "lat": 40.08, "lon": 116.59},
    {"code": "PKX", "name": "北京大兴国际机场", "city": "北京", "city_en": "Beijing", "country": "中国", "lat": 39.51, "lon": 116.41},
    {"code": "PVG", "name": "上海浦东国际机场", "city": "上海", "city_en": "Shanghai", "country": "中国", "lat": 31.14, "lon": 121.81},
    {"code": "SHA", "name": "上海虹桥国际机场", "city": "上海", "city_en": "Shanghai", "country": "中国", "lat": 31.20, "lon": 121.34},
    {"code": "CAN", "name": "广州白云国际机场", "city": "广州", "city_en": "Guangzhou", "country": "中国", "lat": 23.39, "lon": 113.30},
    {"code": "SZX", "name": "深圳宝安国际机场", "city": "深圳", "city_en": "Shenzhen", "country": "中国", "lat": 22.64, "lon": 113.81},
    {"code": "CTU", "name": "成都天府国际机场", "city": "成都", "city_en": "Chengdu", "country": "中国", "lat": 30.32, "lon": 104.44},
    {"code": "CKG", "name": "重庆江北国际机场", "city": "重庆", "city_en": "Chongqing", "country": "中国", "lat": 29.72, "lon": 106.64},
    {"code": "HGH", "name": "杭州萧山国际机场", "city": "杭州", "city_en": "Hangzhou", "country": "中国", "lat": 30.23, "lon": 120.43},
    {"code": "XIY", "name": "西安咸阳国际机场", "city": "西安", "city_en": "Xi'an", "country": "中国", "lat": 34.45, "lon": 108.75},
    {"code": "KMG", "name": "昆明长水国际机场", "city": "昆明", "city_en": "Kunming", "country": "中国", "lat": 24.99, "lon": 102.74},
    {"code": "WUH", "name": "武汉天河国际机场", "city": "武汉", "city_en": "Wuhan", "country": "中国", "lat": 30.78, "lon": 114.21},
    {"code": "NKG", "name": "南京禄口国际机场", "city": "南京", "city_en": "Nanjing", "country": "中国", "lat": 31.74, "lon": 118.86},
    {"code": "TSN", "name": "天津滨海国际机场", "city": "天津", "city_en": "Tianjin", "country": "中国", "lat": 39.12, "lon": 117.35},
    {"code": "TAO", "name": "青岛胶东国际机场", "city": "青岛", "city_en": "Qingdao", "country": "中国", "lat": 36.27, "lon": 120.12},
    {"code": "XMN", "name": "厦门高崎国际机场", "city": "厦门", "city_en": "Xiamen", "country": "中国", "lat": 24.54, "lon": 118.13},
    {"code": "DLC", "name": "大连周水子国际机场", "city": "大连", "city_en": "Dalian", "country": "中国", "lat": 38.97, "lon": 121.54},
    {"code": "SYX", "name": "三亚凤凰国际机场", "city": "三亚", "city_en": "Sanya", "country": "中国", "lat": 18.30, "lon": 109.41},
    {"code": "HAK", "name": "海口美兰国际机场", "city": "海口", "city_en": "Haikou", "country": "中国", "lat": 19.93, "lon": 110.46},
    # Hong Kong / Macau / Taiwan
    {"code": "HKG", "name": "香港国际机场", "city": "香港", "city_en": "Hong Kong", "country": "中国香港", "lat": 22.31, "lon": 113.91},
    {"code": "MFM", "name": "澳门国际机场", "city": "澳门", "city_en": "Macau", "country": "中国澳门", "lat": 22.15, "lon": 113.59},
    {"code": "TPE", "name": "台北桃园国际机场", "city": "台北", "city_en": "Taipei", "country": "中国台湾", "lat": 25.08, "lon": 121.23},
    # Japan
    {"code": "NRT", "name": "东京成田国际机场", "city": "东京", "city_en": "Tokyo", "country": "日本", "lat": 35.76, "lon": 140.39},
    {"code": "HND", "name": "东京羽田国际机场", "city": "东京", "city_en": "Tokyo", "country": "日本", "lat": 35.55, "lon": 139.78},
    {"code": "KIX", "name": "大阪关西国际机场", "city": "大阪", "city_en": "Osaka", "country": "日本", "lat": 34.43, "lon": 135.24},
    {"code": "NGO", "name": "名古屋中部国际机场", "city": "名古屋", "city_en": "Nagoya", "country": "日本", "lat": 34.86, "lon": 136.81},
    {"code": "FUK", "name": "福冈机场", "city": "福冈", "city_en": "Fukuoka", "country": "日本", "lat": 33.59, "lon": 130.45},
    {"code": "CTS", "name": "札幌新千岁机场", "city": "札幌", "city_en": "Sapporo", "country": "日本", "lat": 42.77, "lon": 141.69},
    # Korea
    {"code": "ICN", "name": "首尔仁川国际机场", "city": "首尔", "city_en": "Seoul", "country": "韩国", "lat": 37.46, "lon": 126.44},
    {"code": "GMP", "name": "首尔金浦国际机场", "city": "首尔", "city_en": "Seoul", "country": "韩国", "lat": 37.56, "lon": 126.79},
    {"code": "PUS", "name": "釜山金海国际机场", "city": "釜山", "city_en": "Busan", "country": "韩国", "lat": 35.18, "lon": 128.94},
    # Southeast Asia
    {"code": "SIN", "name": "新加坡樟宜机场", "city": "新加坡", "city_en": "Singapore", "country": "新加坡", "lat": 1.36, "lon": 103.99},
    {"code": "BKK", "name": "曼谷素万那普机场", "city": "曼谷", "city_en": "Bangkok", "country": "泰国", "lat": 13.69, "lon": 100.75},
    {"code": "DMK", "name": "曼谷廊曼机场", "city": "曼谷", "city_en": "Bangkok", "country": "泰国", "lat": 13.91, "lon": 100.61},
    {"code": "KUL", "name": "吉隆坡国际机场", "city": "吉隆坡", "city_en": "Kuala Lumpur", "country": "马来西亚", "lat": 2.75, "lon": 101.71},
    {"code": "SGN", "name": "胡志明市新山一机场", "city": "胡志明市", "city_en": "Ho Chi Minh City", "country": "越南", "lat": 10.82, "lon": 106.65},
    {"code": "HAN", "name": "河内内排国际机场", "city": "河内", "city_en": "Hanoi", "country": "越南", "lat": 21.22, "lon": 105.81},
    {"code": "MNL", "name": "马尼拉机场", "city": "马尼拉", "city_en": "Manila", "country": "菲律宾", "lat": 14.51, "lon": 121.02},
    {"code": "DPS", "name": "巴厘岛机场", "city": "巴厘岛", "city_en": "Bali", "country": "印度尼西亚", "lat": -8.75, "lon": 115.17},
    {"code": "CGK", "name": "雅加达机场", "city": "雅加达", "city_en": "Jakarta", "country": "印度尼西亚", "lat": -6.13, "lon": 106.66},
    # Europe
    {"code": "LHR", "name": "伦敦希思罗机场", "city": "伦敦", "city_en": "London", "country": "英国", "lat": 51.47, "lon": -0.46},
    {"code": "CDG", "name": "巴黎戴高乐机场", "city": "巴黎", "city_en": "Paris", "country": "法国", "lat": 49.01, "lon": 2.55},
    {"code": "FRA", "name": "法兰克福机场", "city": "法兰克福", "city_en": "Frankfurt", "country": "德国", "lat": 50.03, "lon": 8.57},
    {"code": "AMS", "name": "阿姆斯特丹机场", "city": "阿姆斯特丹", "city_en": "Amsterdam", "country": "荷兰", "lat": 52.31, "lon": 4.77},
    {"code": "FCO", "name": "罗马菲乌米奇诺机场", "city": "罗马", "city_en": "Rome", "country": "意大利", "lat": 41.80, "lon": 12.25},
    {"code": "MAD", "name": "马德里机场", "city": "马德里", "city_en": "Madrid", "country": "西班牙", "lat": 40.47, "lon": -3.57},
    {"code": "IST", "name": "伊斯坦布尔机场", "city": "伊斯坦布尔", "city_en": "Istanbul", "country": "土耳其", "lat": 41.26, "lon": 28.74},
    {"code": "ZRH", "name": "苏黎世机场", "city": "苏黎世", "city_en": "Zurich", "country": "瑞士", "lat": 47.46, "lon": 8.55},
    {"code": "HEL", "name": "赫尔辛基机场", "city": "赫尔辛基", "city_en": "Helsinki", "country": "芬兰", "lat": 60.32, "lon": 24.97},
    {"code": "SVO", "name": "莫斯科谢列梅捷沃机场", "city": "莫斯科", "city_en": "Moscow", "country": "俄罗斯", "lat": 55.97, "lon": 37.41},
    # Americas
    {"code": "JFK", "name": "纽约肯尼迪机场", "city": "纽约", "city_en": "New York", "country": "美国", "lat": 40.64, "lon": -73.78},
    {"code": "LAX", "name": "洛杉矶国际机场", "city": "洛杉矶", "city_en": "Los Angeles", "country": "美国", "lat": 33.94, "lon": -118.41},
    {"code": "SFO", "name": "旧金山国际机场", "city": "旧金山", "city_en": "San Francisco", "country": "美国", "lat": 37.62, "lon": -122.38},
    {"code": "ORD", "name": "芝加哥奥黑尔机场", "city": "芝加哥", "city_en": "Chicago", "country": "美国", "lat": 41.98, "lon": -87.90},
    {"code": "SEA", "name": "西雅图机场", "city": "西雅图", "city_en": "Seattle", "country": "美国", "lat": 47.45, "lon": -122.31},
    {"code": "YVR", "name": "温哥华国际机场", "city": "温哥华", "city_en": "Vancouver", "country": "加拿大", "lat": 49.19, "lon": -123.18},
    {"code": "YYZ", "name": "多伦多机场", "city": "多伦多", "city_en": "Toronto", "country": "加拿大", "lat": 43.68, "lon": -79.63},
    {"code": "GRU", "name": "圣保罗机场", "city": "圣保罗", "city_en": "São Paulo", "country": "巴西", "lat": -23.43, "lon": -46.47},
    # Middle East
    {"code": "DXB", "name": "迪拜国际机场", "city": "迪拜", "city_en": "Dubai", "country": "阿联酋", "lat": 25.25, "lon": 55.36},
    {"code": "DOH", "name": "多哈哈马德机场", "city": "多哈", "city_en": "Doha", "country": "卡塔尔", "lat": 25.26, "lon": 51.57},
    {"code": "AUH", "name": "阿布扎比机场", "city": "阿布扎比", "city_en": "Abu Dhabi", "country": "阿联酋", "lat": 24.43, "lon": 54.65},
    # Oceania
    {"code": "SYD", "name": "悉尼国际机场", "city": "悉尼", "city_en": "Sydney", "country": "澳大利亚", "lat": -33.95, "lon": 151.18},
    {"code": "MEL", "name": "墨尔本机场", "city": "墨尔本", "city_en": "Melbourne", "country": "澳大利亚", "lat": -37.67, "lon": 144.84},
    {"code": "AKL", "name": "奥克兰机场", "city": "奥克兰", "city_en": "Auckland", "country": "新西兰", "lat": -37.01, "lon": 174.79},
]

AIRPORT_MAP = {a["code"]: a for a in AIRPORTS}

# ---------------------------------------------------------------------------
# Airline database with ratings
# ---------------------------------------------------------------------------
AIRLINES: dict[str, dict] = {
    # Chinese carriers
    "CA": {"name": "中国国航", "name_en": "Air China", "color": "#CC0000", "rating": 78, "type": "full"},
    "MU": {"name": "东方航空", "name_en": "China Eastern", "color": "#003399", "rating": 75, "type": "full"},
    "CZ": {"name": "南方航空", "name_en": "China Southern", "color": "#005BAC", "rating": 76, "type": "full"},
    "HU": {"name": "海南航空", "name_en": "Hainan Airlines", "color": "#D4171E", "rating": 82, "type": "full"},
    "3U": {"name": "四川航空", "name_en": "Sichuan Airlines", "color": "#E60012", "rating": 72, "type": "full"},
    "ZH": {"name": "深圳航空", "name_en": "Shenzhen Airlines", "color": "#00529B", "rating": 73, "type": "full"},
    "MF": {"name": "厦门航空", "name_en": "Xiamen Air", "color": "#003876", "rating": 77, "type": "full"},
    "HO": {"name": "吉祥航空", "name_en": "Juneyao Airlines", "color": "#EC1C24", "rating": 74, "type": "full"},
    "9C": {"name": "春秋航空", "name_en": "Spring Airlines", "color": "#70B529", "rating": 62, "type": "budget"},
    "GS": {"name": "天津航空", "name_en": "Tianjin Airlines", "color": "#1B75BC", "rating": 65, "type": "budget"},
    # Japanese carriers
    "NH": {"name": "全日空", "name_en": "ANA", "color": "#003B7A", "rating": 92, "type": "full"},
    "JL": {"name": "日本航空", "name_en": "JAL", "color": "#CC0000", "rating": 91, "type": "full"},
    "MM": {"name": "乐桃航空", "name_en": "Peach", "color": "#FF6699", "rating": 63, "type": "budget"},
    # Korean carriers
    "KE": {"name": "大韩航空", "name_en": "Korean Air", "color": "#004B87", "rating": 86, "type": "full"},
    "OZ": {"name": "韩亚航空", "name_en": "Asiana", "color": "#C8102E", "rating": 84, "type": "full"},
    "7C": {"name": "济州航空", "name_en": "Jeju Air", "color": "#F58220", "rating": 61, "type": "budget"},
    "TW": {"name": "德威航空", "name_en": "T'way Air", "color": "#E31837", "rating": 60, "type": "budget"},
    # Southeast Asian carriers
    "SQ": {"name": "新加坡航空", "name_en": "Singapore Airlines", "color": "#002B5C", "rating": 96, "type": "full"},
    "CX": {"name": "国泰航空", "name_en": "Cathay Pacific", "color": "#005D3D", "rating": 88, "type": "full"},
    "TG": {"name": "泰国国际航空", "name_en": "Thai Airways", "color": "#6B1F7C", "rating": 78, "type": "full"},
    "VN": {"name": "越南航空", "name_en": "Vietnam Airlines", "color": "#003876", "rating": 72, "type": "full"},
    "AK": {"name": "亚洲航空", "name_en": "AirAsia", "color": "#FF0000", "rating": 65, "type": "budget"},
    "TR": {"name": "酷航", "name_en": "Scoot", "color": "#FFD100", "rating": 66, "type": "budget"},
    "PR": {"name": "菲律宾航空", "name_en": "Philippine Airlines", "color": "#071E3E", "rating": 70, "type": "full"},
    "GA": {"name": "印尼鹰航", "name_en": "Garuda Indonesia", "color": "#00529B", "rating": 76, "type": "full"},
    # European carriers
    "BA": {"name": "英国航空", "name_en": "British Airways", "color": "#075AAA", "rating": 82, "type": "full"},
    "AF": {"name": "法国航空", "name_en": "Air France", "color": "#002157", "rating": 80, "type": "full"},
    "LH": {"name": "汉莎航空", "name_en": "Lufthansa", "color": "#05164D", "rating": 83, "type": "full"},
    "KL": {"name": "荷兰皇家航空", "name_en": "KLM", "color": "#00A1DE", "rating": 82, "type": "full"},
    "AY": {"name": "芬兰航空", "name_en": "Finnair", "color": "#002F5F", "rating": 81, "type": "full"},
    "TK": {"name": "土耳其航空", "name_en": "Turkish Airlines", "color": "#C8102E", "rating": 83, "type": "full"},
    "SU": {"name": "俄罗斯航空", "name_en": "Aeroflot", "color": "#0A3161", "rating": 72, "type": "full"},
    "LX": {"name": "瑞士航空", "name_en": "Swiss", "color": "#D71920", "rating": 84, "type": "full"},
    # Middle East carriers
    "EK": {"name": "阿联酋航空", "name_en": "Emirates", "color": "#D71920", "rating": 93, "type": "full"},
    "QR": {"name": "卡塔尔航空", "name_en": "Qatar Airways", "color": "#5C0632", "rating": 95, "type": "full"},
    "EY": {"name": "阿提哈德航空", "name_en": "Etihad", "color": "#BD8B13", "rating": 86, "type": "full"},
    # Americas
    "AA": {"name": "美国航空", "name_en": "American Airlines", "color": "#0078D2", "rating": 72, "type": "full"},
    "UA": {"name": "美联航", "name_en": "United Airlines", "color": "#002244", "rating": 73, "type": "full"},
    "DL": {"name": "达美航空", "name_en": "Delta", "color": "#003366", "rating": 78, "type": "full"},
    "AC": {"name": "加拿大航空", "name_en": "Air Canada", "color": "#F01428", "rating": 77, "type": "full"},
    # Oceania
    "QF": {"name": "澳洲航空", "name_en": "Qantas", "color": "#E0004D", "rating": 85, "type": "full"},
    "NZ": {"name": "新西兰航空", "name_en": "Air New Zealand", "color": "#000000", "rating": 87, "type": "full"},
}

# Booking platform simulation
PLATFORMS = [
    {"id": "ctrip", "name": "携程", "icon": "🔵", "url_tpl": "https://flights.ctrip.com"},
    {"id": "fliggy", "name": "飞猪", "icon": "🟠", "url_tpl": "https://www.fliggy.com"},
    {"id": "qunar", "name": "去哪儿", "icon": "🟢", "url_tpl": "https://flight.qunar.com"},
    {"id": "tongcheng", "name": "同程", "icon": "🟡", "url_tpl": "https://www.ly.com"},
    {"id": "booking", "name": "Booking.com", "icon": "🔷", "url_tpl": "https://www.booking.com/flights"},
    {"id": "skyscanner", "name": "天巡", "icon": "🟦", "url_tpl": "https://www.skyscanner.com"},
    {"id": "google", "name": "Google Flights", "icon": "🔍", "url_tpl": "https://www.google.com/travel/flights"},
    {"id": "trip", "name": "Trip.com", "icon": "🔴", "url_tpl": "https://www.trip.com/flights"},
]


def _build_platform_links(origin: str, dest: str, dep_date: str, cabin: str, passengers: int) -> list[dict]:
    """Generate deep links to each platform's real search results page."""
    o = AIRPORT_MAP.get(origin, {})
    d = AIRPORT_MAP.get(dest, {})
    o_city = o.get("city", origin)
    d_city = d.get("city", dest)
    o_city_en = o.get("city_en", origin)
    d_city_en = d.get("city_en", dest)

    y, m, day = dep_date.split("-")
    yymmdd = f"{y[2:]}{m}{day}"

    cabin_ctrip = {"economy": "Y", "premium_economy": "S", "business": "C", "first": "F"}.get(cabin, "Y")
    cabin_sky = {"economy": "economy", "premium_economy": "premiumeconomy", "business": "business", "first": "first"}.get(cabin, "economy")
    cabin_google = {"economy": "1", "premium_economy": "2", "business": "3", "first": "4"}.get(cabin, "1")
    cabin_booking = {"economy": "ECONOMY", "premium_economy": "PREMIUM_ECONOMY", "business": "BUSINESS", "first": "FIRST"}.get(cabin, "ECONOMY")
    cabin_trip = {"economy": "y", "premium_economy": "s", "business": "c", "first": "f"}.get(cabin, "y")

    links = [
        {
            "id": "ctrip",
            "name": "携程",
            "icon": "🔵",
            "color": "#003580",
            "desc": "国内最大OTA，价格有保障",
            "url": f"https://flights.ctrip.com/online/list/oneway-{origin}-{dest}?depdate={dep_date}&cabin={cabin_ctrip}&adult={passengers}",
        },
        {
            "id": "fliggy",
            "name": "飞猪",
            "icon": "🟠",
            "color": "#FF6A00",
            "desc": "阿里旗下，常有大促活动",
            "url": f"https://www.fliggy.com/redirect?type=5&dcode={origin}&acode={dest}&ddate={dep_date}&retDate=&from=domestic&adult={passengers}",
        },
        {
            "id": "qunar",
            "name": "去哪儿",
            "icon": "🟢",
            "color": "#00C29B",
            "desc": "比价聚合，低价航线有优势",
            "url": f"https://flight.qunar.com/site/oneway_list.htm?searchDepartureAirport={o_city}&searchArrivalAirport={d_city}&searchDepartureTime={dep_date}&searchArrivalTime=&nextNDays=0&startSearch=true&fromCode={origin}&toCode={dest}&cabin_grade={cabin_ctrip}",
        },
        {
            "id": "tongcheng",
            "name": "同程旅行",
            "icon": "🟡",
            "color": "#FF9900",
            "desc": "微信小程序入口方便",
            "url": f"https://www.ly.com/flights/itinerary/oneway/{origin}-{dest}?date={dep_date}&from={o_city}&to={d_city}&adult={passengers}",
        },
        {
            "id": "skyscanner",
            "name": "天巡 Skyscanner",
            "icon": "🟦",
            "color": "#0770E3",
            "desc": "全球比价引擎，覆盖面广",
            "url": f"https://www.skyscanner.net/transport/flights/{origin.lower()}/{dest.lower()}/{yymmdd}/?adultsv2={passengers}&cabinclass={cabin_sky}",
        },
        {
            "id": "google",
            "name": "Google Flights",
            "icon": "🔍",
            "color": "#4285F4",
            "desc": "界面清晰，价格日历好用",
            "url": f"https://www.google.com/travel/flights?q=Flights+to+{dest}+from+{origin}+on+{dep_date}&curr=CNY&seat={cabin_google}&passengers={passengers}",
        },
        {
            "id": "trip",
            "name": "Trip.com",
            "icon": "🔴",
            "color": "#287DFA",
            "desc": "携程国际版，境外航线有优势",
            "url": f"https://www.trip.com/flights/{o_city_en.lower()}-to-{d_city_en.lower()}/tickets-{origin.lower()}-{dest.lower()}?dcity={origin}&acity={dest}&ddate={dep_date}&cabin={cabin_trip}&adult={passengers}",
        },
        {
            "id": "booking",
            "name": "Booking.com",
            "icon": "🔷",
            "color": "#003580",
            "desc": "欧洲老牌，酒店机票可打包",
            "url": f"https://www.booking.com/flights/details?type=ONEWAY&adults={passengers}&cabinClass={cabin_booking}&from={origin}.AIRPORT&to={dest}.AIRPORT&depart={dep_date}",
        },
        {
            "id": "momondo",
            "name": "Momondo",
            "icon": "🟣",
            "color": "#E3563A",
            "desc": "善于发现隐藏低价",
            "url": f"https://www.momondo.com/flight-search/{origin}-{dest}/{dep_date}?sort=bestflight_a&adults={passengers}",
        },
    ]
    return links

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


def _seed(origin: str, dest: str, dep_date: str) -> random.Random:
    """Deterministic random per search to keep results stable for the same query."""
    h = hashlib.md5(f"{origin}{dest}{dep_date}".encode()).hexdigest()
    return random.Random(h)


def _choose_airlines(origin: str, dest: str, rng: random.Random) -> list[str]:
    """Pick plausible airlines for a route."""
    o = AIRPORT_MAP.get(origin, {})
    d = AIRPORT_MAP.get(dest, {})
    oc = o.get("country", "")
    dc = d.get("country", "")

    candidates: list[str] = []

    cn_carriers = ["CA", "MU", "CZ", "HU", "3U", "ZH", "MF", "HO", "9C"]
    if "中国" in oc or "中国" in dc:
        candidates.extend(cn_carriers)

    region_map = {
        "日本": ["NH", "JL", "MM"],
        "韩国": ["KE", "OZ", "7C", "TW"],
        "新加坡": ["SQ", "TR"],
        "泰国": ["TG", "AK"],
        "越南": ["VN"],
        "菲律宾": ["PR"],
        "印度尼西亚": ["GA"],
        "马来西亚": ["AK"],
        "英国": ["BA"],
        "法国": ["AF"],
        "德国": ["LH"],
        "荷兰": ["KL"],
        "芬兰": ["AY"],
        "土耳其": ["TK"],
        "俄罗斯": ["SU"],
        "瑞士": ["LX"],
        "美国": ["AA", "UA", "DL"],
        "加拿大": ["AC"],
        "阿联酋": ["EK", "EY"],
        "卡塔尔": ["QR"],
        "澳大利亚": ["QF"],
        "新西兰": ["NZ"],
        "中国香港": ["CX"],
    }

    for country in [oc, dc]:
        if country in region_map:
            candidates.extend(region_map[country])

    dist = _haversine(o.get("lat", 0), o.get("lon", 0), d.get("lat", 0), d.get("lon", 0))
    if dist > 4000:
        candidates.extend(["EK", "QR", "TK", "SQ", "CX"])

    seen = set()
    unique: list[str] = []
    for c in candidates:
        if c not in seen and c in AIRLINES:
            seen.add(c)
            unique.append(c)

    if len(unique) < 4:
        extras = [k for k in AIRLINES if k not in seen]
        rng.shuffle(extras)
        unique.extend(extras[: 4 - len(unique)])

    rng.shuffle(unique)
    return unique[:rng.randint(6, min(12, len(unique)))]


def _generate_flights(
    origin: str, dest: str, dep_date: str, cabin: str, passengers: int, rng: random.Random
) -> list[dict]:
    """Generate realistic demo flights."""
    o = AIRPORT_MAP.get(origin)
    d = AIRPORT_MAP.get(dest)
    if not o or not d:
        return []

    dist = _haversine(o["lat"], o["lon"], d["lat"], d["lon"])
    base_hours = dist / 850  # ~850 km/h average including overhead

    cabin_mult = {"economy": 1.0, "premium_economy": 1.6, "business": 3.2, "first": 5.5}
    cm = cabin_mult.get(cabin, 1.0)

    base_price_per_km = 0.55 if dist < 2000 else (0.45 if dist < 5000 else 0.38)
    base_price = dist * base_price_per_km * cm

    airlines = _choose_airlines(origin, dest, rng)
    dep = datetime.strptime(dep_date, "%Y-%m-%d")

    flights: list[dict] = []
    for al_code in airlines:
        al = AIRLINES[al_code]
        is_budget = al["type"] == "budget"

        for variant in range(rng.randint(1, 3)):
            stops = 0
            if dist > 6000:
                stops = rng.choices([0, 1, 2], weights=[30, 50, 20])[0]
            elif dist > 3000:
                stops = rng.choices([0, 1], weights=[60, 40])[0]
            else:
                stops = rng.choices([0, 1], weights=[85, 15])[0]

            duration_h = base_hours * (1 + stops * 0.5) + rng.uniform(-0.3, 0.5)
            duration_h = max(1.0, duration_h)
            duration_min = int(duration_h * 60)

            price_mult = 1.0
            if is_budget:
                price_mult = rng.uniform(0.45, 0.7)
            elif al["rating"] > 90:
                price_mult = rng.uniform(1.1, 1.5)
            elif al["rating"] > 80:
                price_mult = rng.uniform(0.85, 1.2)
            else:
                price_mult = rng.uniform(0.7, 1.1)

            if stops > 0:
                price_mult *= rng.uniform(0.65, 0.85)

            price = int(base_price * price_mult * rng.uniform(0.9, 1.15))
            price = max(200, price)

            dep_hour = rng.choice([6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22])
            dep_minute = rng.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
            dep_time = dep.replace(hour=dep_hour, minute=dep_minute)
            arr_time = dep_time + timedelta(minutes=duration_min)

            transit_cities: list[str] = []
            if stops > 0:
                hubs = {
                    "EK": "DXB", "QR": "DOH", "EY": "AUH", "TK": "IST",
                    "SQ": "SIN", "CX": "HKG", "KE": "ICN", "NH": "NRT",
                    "LH": "FRA", "AF": "CDG", "BA": "LHR", "AY": "HEL",
                    "CA": "PEK", "MU": "PVG", "CZ": "CAN",
                }
                hub = hubs.get(al_code)
                if hub and hub not in (origin, dest):
                    transit_cities.append(AIRPORT_MAP[hub]["city"])
                else:
                    potential = ["HKG", "ICN", "SIN", "DXB", "PVG", "NRT"]
                    for p in potential:
                        if p not in (origin, dest):
                            transit_cities.append(AIRPORT_MAP[p]["city"])
                            break
                if stops > 1 and len(transit_cities) < 2:
                    extras = ["IST", "FRA", "DOH", "BKK"]
                    for e in extras:
                        if e not in (origin, dest) and AIRPORT_MAP.get(e, {}).get("city") not in transit_cities:
                            transit_cities.append(AIRPORT_MAP[e]["city"])
                            break

            platform_prices: list[dict] = []
            chosen_platforms = rng.sample(PLATFORMS, k=rng.randint(3, min(6, len(PLATFORMS))))
            for pf in chosen_platforms:
                variation = rng.uniform(-0.06, 0.08)
                pp = int(price * (1 + variation))
                platform_prices.append({
                    "platform": pf["name"],
                    "platform_id": pf["id"],
                    "icon": pf["icon"],
                    "price": pp,
                    "url": pf["url_tpl"],
                })
            platform_prices.sort(key=lambda x: x["price"])

            baggage = "23kg×1" if not is_budget else "7kg仅手提"
            if cabin in ("business", "first"):
                baggage = "32kg×2"

            meals = "含餐食" if not is_budget else "需另购"
            if duration_min < 120 and not is_budget:
                meals = "含小食"

            refundable = not is_budget and rng.random() > 0.3
            changeable = not is_budget

            flight_no = f"{al_code}{rng.randint(100, 9999)}"
            flight_id = hashlib.md5(f"{flight_no}{dep_date}{variant}".encode()).hexdigest()[:12]

            flights.append({
                "id": flight_id,
                "flight_no": flight_no,
                "airline_code": al_code,
                "airline_name": al["name"],
                "airline_name_en": al["name_en"],
                "airline_color": al["color"],
                "airline_rating": al["rating"],
                "airline_type": al["type"],
                "origin": origin,
                "origin_city": o["city"],
                "dest": dest,
                "dest_city": d["city"],
                "dep_time": dep_time.strftime("%H:%M"),
                "arr_time": arr_time.strftime("%H:%M"),
                "dep_date": dep_date,
                "arr_date": arr_time.strftime("%Y-%m-%d"),
                "duration_min": duration_min,
                "stops": stops,
                "transit_cities": transit_cities,
                "cabin": cabin,
                "price": price,
                "price_per_person": price,
                "total_price": price * passengers,
                "passengers": passengers,
                "platform_prices": platform_prices,
                "baggage": baggage,
                "meals": meals,
                "refundable": refundable,
                "changeable": changeable,
                "wifi": al["rating"] > 80 or rng.random() > 0.6,
                "entertainment": al["rating"] > 75 or rng.random() > 0.5,
                "power_outlet": al["rating"] > 70 or rng.random() > 0.4,
            })

    return flights


# ---------------------------------------------------------------------------
# Scoring engine
# ---------------------------------------------------------------------------

def _score_flights(flights: list[dict]) -> list[dict]:
    """Compute value scores and rank flights."""
    if not flights:
        return flights

    prices = [f["price"] for f in flights]
    durations = [f["duration_min"] for f in flights]
    min_price, max_price = min(prices), max(prices)
    min_dur, max_dur = min(durations), max(durations)

    price_range = max_price - min_price or 1
    dur_range = max_dur - min_dur or 1

    for f in flights:
        price_score = max(0, 100 - (f["price"] - min_price) / price_range * 100)

        dur_score = max(0, 100 - (f["duration_min"] - min_dur) / dur_range * 100)

        conv_score = 100
        if f["stops"] == 1:
            conv_score = 65
        elif f["stops"] >= 2:
            conv_score = 35
        dep_h = int(f["dep_time"].split(":")[0])
        if dep_h < 7 or dep_h >= 23:
            conv_score -= 15
        if f["refundable"]:
            conv_score += 5
        if f["changeable"]:
            conv_score += 3
        conv_score = max(0, min(100, conv_score))

        airline_score = min(100, f["airline_rating"])

        comfort_score = 0
        comfort_count = 0
        for feat in ["wifi", "entertainment", "power_outlet"]:
            comfort_count += 1
            if f.get(feat):
                comfort_score += 100
        if f["meals"] == "含餐食":
            comfort_score += 100
            comfort_count += 1
        elif f["meals"] == "含小食":
            comfort_score += 50
            comfort_count += 1
        else:
            comfort_count += 1
        comfort_score = comfort_score / max(comfort_count, 1)

        value = (
            price_score * 0.35
            + dur_score * 0.25
            + conv_score * 0.18
            + airline_score * 0.12
            + comfort_score * 0.10
        )
        f["scores"] = {
            "price": round(price_score, 1),
            "duration": round(dur_score, 1),
            "convenience": round(conv_score, 1),
            "airline": round(airline_score, 1),
            "comfort": round(comfort_score, 1),
            "value": round(value, 1),
        }

        pros: list[str] = []
        cons: list[str] = []
        if price_score >= 80:
            pros.append("价格极具竞争力")
        elif price_score >= 60:
            pros.append("价格合理")
        elif price_score < 30:
            cons.append("价格偏高")

        if f["stops"] == 0:
            pros.append("直飞航班")
        elif f["stops"] >= 2:
            cons.append(f"需中转{f['stops']}次")

        if dur_score >= 80:
            pros.append("飞行时间短")
        elif dur_score < 30:
            cons.append("飞行时间较长")

        if f["airline_rating"] >= 90:
            pros.append(f"{f['airline_name']}五星服务")
        elif f["airline_rating"] >= 80:
            pros.append(f"{f['airline_name']}口碑优秀")

        if f["airline_type"] == "budget":
            cons.append("廉价航空，舒适度一般")
        if not f["refundable"]:
            cons.append("不可退票")
        if f["baggage"] == "7kg仅手提":
            cons.append("无免费托运行李")

        if f.get("wifi"):
            pros.append("机上WiFi")
        if f.get("entertainment") and f["airline_type"] != "budget":
            pros.append("机上娱乐系统")

        if dep_h < 7:
            cons.append("凌晨出发")
        elif dep_h >= 22:
            cons.append("深夜出发")

        if f["refundable"]:
            pros.append("支持退票")
        if f["meals"] == "含餐食":
            pros.append("含机上餐食")

        f["pros"] = pros[:5]
        f["cons"] = cons[:5]

    flights.sort(key=lambda x: x["scores"]["value"], reverse=True)

    if flights:
        flights[0]["badges"] = flights[0].get("badges", [])
        flights[0]["badges"].append("最佳性价比")

    cheapest = min(flights, key=lambda x: x["price"])
    cheapest.setdefault("badges", []).append("最低价格")

    fastest = min(flights, key=lambda x: x["duration_min"])
    fastest.setdefault("badges", []).append("最短用时")

    best_service = max(flights, key=lambda x: x["airline_rating"])
    best_service.setdefault("badges", []).append("最佳服务")

    return flights


# ---------------------------------------------------------------------------
# Amadeus provider (when API keys are configured)
# ---------------------------------------------------------------------------

class AmadeusProvider:
    def __init__(self):
        self.api_key = os.getenv("AMADEUS_API_KEY", "")
        self.api_secret = os.getenv("AMADEUS_API_SECRET", "")
        self.token: Optional[str] = None
        self.token_expires: Optional[datetime] = None
        self.base_url = "https://api.amadeus.com"

    @property
    def available(self) -> bool:
        return bool(self.api_key and self.api_secret)

    async def _get_token(self) -> str:
        if self.token and self.token_expires and datetime.now() < self.token_expires:
            return self.token
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/v1/security/oauth2/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.api_key,
                    "client_secret": self.api_secret,
                },
            )
            data = resp.json()
            self.token = data["access_token"]
            self.token_expires = datetime.now() + timedelta(seconds=data.get("expires_in", 1799) - 60)
            return self.token

    async def search(self, origin: str, dest: str, dep_date: str, cabin: str, passengers: int) -> list[dict]:
        if not self.available:
            return []
        try:
            token = await self._get_token()
            cabin_map = {
                "economy": "ECONOMY",
                "premium_economy": "PREMIUM_ECONOMY",
                "business": "BUSINESS",
                "first": "FIRST",
            }
            params = {
                "originLocationCode": origin,
                "destinationLocationCode": dest,
                "departureDate": dep_date,
                "adults": passengers,
                "travelClass": cabin_map.get(cabin, "ECONOMY"),
                "max": 20,
                "currencyCode": "CNY",
            }
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    f"{self.base_url}/v2/shopping/flight-offers",
                    params=params,
                    headers={"Authorization": f"Bearer {token}"},
                )
                if resp.status_code != 200:
                    return []
                return self._parse(resp.json(), origin, dest, dep_date, cabin, passengers)
        except Exception:
            return []

    def _parse(self, data: dict, origin: str, dest: str, dep_date: str, cabin: str, passengers: int) -> list[dict]:
        flights = []
        o = AIRPORT_MAP.get(origin, {})
        d = AIRPORT_MAP.get(dest, {})
        for offer in data.get("data", []):
            try:
                itin = offer["itineraries"][0]
                segments = itin["segments"]
                first_seg = segments[0]
                last_seg = segments[-1]
                al_code = first_seg["carrierCode"]
                al = AIRLINES.get(al_code, {"name": al_code, "name_en": al_code, "color": "#666", "rating": 70, "type": "full"})

                dep_dt = datetime.fromisoformat(first_seg["departure"]["at"])
                arr_dt = datetime.fromisoformat(last_seg["arrival"]["at"])
                duration_min = int((arr_dt - dep_dt).total_seconds() / 60)

                price = int(float(offer["price"]["grandTotal"]))
                flight_no = f"{al_code}{first_seg.get('number', '000')}"
                stops = len(segments) - 1
                transit_cities = []
                for seg in segments[:-1]:
                    tc = seg["arrival"]["iataCode"]
                    if tc in AIRPORT_MAP:
                        transit_cities.append(AIRPORT_MAP[tc]["city"])
                    else:
                        transit_cities.append(tc)

                rng = random.Random(offer.get("id", flight_no))
                platform_prices = []
                for pf in random.sample(PLATFORMS, k=min(5, len(PLATFORMS))):
                    variation = rng.uniform(-0.04, 0.06)
                    pp = int(price * (1 + variation))
                    platform_prices.append({
                        "platform": pf["name"],
                        "platform_id": pf["id"],
                        "icon": pf["icon"],
                        "price": pp,
                        "url": pf["url_tpl"],
                    })
                platform_prices.sort(key=lambda x: x["price"])

                is_budget = al.get("type") == "budget"
                fid = hashlib.md5(f"{flight_no}{dep_date}".encode()).hexdigest()[:12]
                flights.append({
                    "id": fid,
                    "flight_no": flight_no,
                    "airline_code": al_code,
                    "airline_name": al["name"],
                    "airline_name_en": al["name_en"],
                    "airline_color": al["color"],
                    "airline_rating": al["rating"],
                    "airline_type": al["type"],
                    "origin": origin,
                    "origin_city": o.get("city", origin),
                    "dest": dest,
                    "dest_city": d.get("city", dest),
                    "dep_time": dep_dt.strftime("%H:%M"),
                    "arr_time": arr_dt.strftime("%H:%M"),
                    "dep_date": dep_date,
                    "arr_date": arr_dt.strftime("%Y-%m-%d"),
                    "duration_min": duration_min,
                    "stops": stops,
                    "transit_cities": transit_cities,
                    "cabin": cabin,
                    "price": price,
                    "price_per_person": price,
                    "total_price": price * passengers,
                    "passengers": passengers,
                    "platform_prices": platform_prices,
                    "baggage": "23kg×1" if not is_budget else "7kg仅手提",
                    "meals": "含餐食" if not is_budget else "需另购",
                    "refundable": not is_budget,
                    "changeable": not is_budget,
                    "wifi": al["rating"] > 80,
                    "entertainment": al["rating"] > 75,
                    "power_outlet": al["rating"] > 70,
                })
            except (KeyError, ValueError, IndexError):
                continue
        return flights


amadeus = AmadeusProvider()

# ---------------------------------------------------------------------------
# API models
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    origin: str
    dest: str
    dep_date: str
    cabin: str = "economy"
    passengers: int = 1


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/")
async def index():
    return FileResponse("static/index.html")


@app.get("/api/airports")
async def search_airports(q: str = Query("", min_length=1)):
    q_lower = q.lower()
    results = []
    for a in AIRPORTS:
        if (
            q_lower in a["code"].lower()
            or q_lower in a["name"].lower()
            or q_lower in a["city"].lower()
            or q_lower in a["city_en"].lower()
            or q_lower in a.get("country", "").lower()
        ):
            results.append(a)
        if len(results) >= 10:
            break
    return results


@app.post("/api/search")
async def search_flights(req: SearchRequest):
    flights: list[dict] = []

    if amadeus.available:
        flights = await amadeus.search(req.origin, req.dest, req.dep_date, req.cabin, req.passengers)

    if not flights:
        rng = _seed(req.origin, req.dest, req.dep_date)
        flights = _generate_flights(req.origin, req.dest, req.dep_date, req.cabin, req.passengers, rng)

    scored = _score_flights(flights)

    o = AIRPORT_MAP.get(req.origin, {})
    d = AIRPORT_MAP.get(req.dest, {})
    dist = _haversine(o.get("lat", 0), o.get("lon", 0), d.get("lat", 0), d.get("lon", 0))

    platform_links = _build_platform_links(req.origin, req.dest, req.dep_date, req.cabin, req.passengers)

    return {
        "flights": scored,
        "platform_links": platform_links,
        "meta": {
            "origin": req.origin,
            "dest": req.dest,
            "origin_city": o.get("city", req.origin),
            "dest_city": d.get("city", req.dest),
            "dep_date": req.dep_date,
            "cabin": req.cabin,
            "passengers": req.passengers,
            "distance_km": int(dist),
            "total_results": len(scored),
            "data_source": "amadeus" if amadeus.available else "demo",
        },
    }


app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
