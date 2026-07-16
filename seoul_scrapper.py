import re
import time

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://korean.visitseoul.net"


def classify_place_type(name, category):

    indoor_keywords = [
        "박물관",
        "미술관",
        "전시관",
        "기념관",
        "역사관",
        "홍보관",
        "체험관",
        "과학관",
        "도서관",
        "공연장",
        "극장",
        "영화관",
        "아쿠아리움",
        "갤러리",
        "센터",
        "쇼핑몰",
        "백화점",
        "서점",
        "공방",
        "카페",
        "호텔"
    ]

    outdoor_keywords = [
        "공원",
        "산",
        "숲",
        "둘레길",
        "산책로",
        "거리",
        "광장",
        "정원",
        "하천",
        "계곡",
        "호수",
        "한강",
        "전망대",
        "시장",
        "섬",
        "다리",
        "성곽",
        "묘역"
    ]

    complex_keywords = [
        "궁",
        "궁궐",
        "테마파크",
        "놀이공원",
        "동물원",
        "문화공간",
        "문화마을",
        "마을",
        "랜드",
        "월드",
        "공예촌"
    ]

    text = f"{name} {category}"

    for keyword in indoor_keywords:

        if keyword in text:
            return "실내"

    for keyword in complex_keywords:

        if keyword in text:
            return "복합"

    for keyword in outdoor_keywords:

        if keyword in text:
            return "실외"

    if category == "자연·경관":
        return "실외"

    return "복합"


def get_seoul_address(detail_link):

    try:

        response = requests.get(
            detail_link,
            timeout=10
        )

    except requests.RequestException:

        return ""

    if response.status_code != 200:
        return ""

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    page_text = soup.get_text(
        " ",
        strip=True
    )

    address_match = re.search(
        r"서울특별시\s+[가-힣]+구",
        page_text
    )

    if address_match:
        return address_match.group()

    return ""


def search_seoul_category(
    path,
    category,
    page
):

    places = []
    seen_links = set()

    for page_num in range(
        1,
        page + 1
    ):

        url = (
            f"{BASE_URL}/{path}"
            f"?curPage={page_num}"
        )

        try:

            response = requests.get(
                url,
                timeout=10
            )

        except requests.RequestException:

            continue

        if response.status_code != 200:
            continue

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        links = soup.find_all(
            "a",
            href=lambda href: (
                href
                and f"/{path}/" in href
                and "/KOP" in href
            )
        )

        for link in links:

            href = link.get("href")

            if not href:
                continue

            texts = list(
                link.stripped_strings
            )

            if not texts:
                continue

            name = texts[0].strip()

            if not name:
                continue

            if href.startswith("/"):
                detail_link = (
                    BASE_URL + href
                )

            else:
                detail_link = href

            if detail_link in seen_links:
                continue

            seen_links.add(
                detail_link
            )

            address = get_seoul_address(
                detail_link
            )

            place_type = classify_place_type(
                name,
                category
            )

            places.append({
                "name": name,
                "region": "서울",
                "category": category,
                "place_type": place_type,
                "address": address,
                "link": detail_link,
                "source": "Visit Seoul"
            })

            time.sleep(0.1)

        print(
            f"{category} "
            f"{page_num}페이지 수집 완료: "
            f"현재까지 {len(places)}개"
        )

        time.sleep(0.1)

    return places


def get_place_id(link):

    id_match = re.search(
        r"/(KOP[^/?]+)",
        link
    )

    if id_match:
        return id_match.group(1)

    return link


def remove_duplicates(places):

    unique_places = []
    seen_ids = set()

    for place in places:

        place_id = get_place_id(
            place["link"]
        )

        if place_id in seen_ids:
            continue

        seen_ids.add(
            place_id
        )

        unique_places.append(
            place
        )

    return unique_places


def search_seoul():

    attraction_results = (
        search_seoul_category(
            path="attractions",
            category="관광지",
            page=10
        )
    )

    nature_results = (
        search_seoul_category(
            path="nature",
            category="자연·경관",
            page=10
        )
    )

    entertainment_results = (
        search_seoul_category(
            path="entertainment",
            category="엔터테인먼트",
            page=10
        )
    )

    all_results = (
        attraction_results
        + nature_results
        + entertainment_results
    )

    unique_results = remove_duplicates(
        all_results
    )

    print(
        f"서울 전체 수집 완료: "
        f"{len(unique_results)}개"
    )

    return unique_results


if __name__ == "__main__":

    places = search_seoul()

    for place in places:

        print(
            f"장소명: {place['name']}"
        )

        print(
            f"관광 분류: "
            f"{place['category']}"
        )

        print(
            f"장소 환경: "
            f"{place['place_type']}"
        )

        print(
            f"주소: {place['address']}"
        )

        print(
            f"상세 링크: "
            f"{place['link']}"
        )

        print("-" * 50)