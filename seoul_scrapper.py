import re           # 주소와 날짜를 정규표현식으로 찾는다
import time         # 요청 사이에 쉬는시간을 준다

import requests         #웹페이지에 접속한다
from bs4 import BeautifulSoup       # 받아온 HTML에서 링크. 제목, 이미지 등을 찾는다.


BASE_URL = "https://korean.visitseoul.net" # 참조할 기본 사이트


HEADERS = {                             #HEADERS의 역할은??
    "User-Agent": (
        "Mozilla/5.0 "
        "(Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    )
}
#장소이름과 관광분류를 보고 실내, 실외, 복합으로 판단함


def classify_place_type(name, category): #매개변수는 두개, name 장소명 또는 행사명, category=관광분류
    if category == "축제·행사":             #카테고리아 축제, 행사이면 

        outdoor_festival_keywords = [
            "야외",
            "광장",
            "공원",
            "서울숲",
            "한강",
            "거리",
            "정원",
            "꽃축제",
            "퍼레이드",
            "마켓",
            "축제"
        ]

        indoor_festival_keywords = [
            "미술관",
            "박물관",
            "공연장",
            "극장",
            "전시관",
            "센터",
            "실내"
        ]

        for keyword in outdoor_festival_keywords:

            if keyword in name:
                return "실외"

        for keyword in indoor_festival_keywords:

            if keyword in name:
                return "실내"

        return "복합"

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

    text = (
        f"{name} "
        f"{category}"
    )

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


def make_absolute_link(
    href
):

    if href.startswith(
        "http"
    ):
        return href

    if href.startswith(
        "/"
    ):
        return (
            BASE_URL
            + href
        )

    return (
        BASE_URL
        + "/"
        + href
    )


def request_soup(
    url
):

    try:

        response = requests.get(
            url,
            headers=HEADERS,
            timeout=10
        )

    except requests.RequestException:

        return None

    if response.status_code != 200:
        return None

    return BeautifulSoup(
        response.text,
        "html.parser"
    )


def get_image_url(
    soup
):

    image_tag = soup.find(
        "meta",
        property="og:image"
    )

    if image_tag is None:
        return ""

    image_url = image_tag.get(
        "content",
        ""
    ).strip()

    if not image_url:
        return ""

    return make_absolute_link(
        image_url
    )


def get_seoul_detail(
    detail_link
):

    soup = request_soup(
        detail_link
    )

    if soup is None:

        return {
            "address": "",
            "image_url": ""
        }

    page_text = soup.get_text(
        " ",
        strip=True
    )

    address_match = re.search(
        r"서울(?:특별시)?\s+"
        r"[가-힣]+구",
        page_text
    )

    if address_match:

        address = address_match.group()

    else:

        address = ""

    image_url = get_image_url(
        soup
    )

    return {
        "address": address,
        "image_url": image_url
    }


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

        soup = request_soup(
            url
        )

        if soup is None:
            continue

        links = soup.find_all(
            "a",
            href=lambda href: (
                href
                and f"/{path}/" in href
                and "/KOP" in href
            )
        )

        for link in links:

            href = link.get(
                "href",
                ""
            )

            if not href:
                continue

            detail_link = (
                make_absolute_link(
                    href
                )
            )

            if detail_link in seen_links:
                continue

            texts = list(
                link.stripped_strings
            )

            if not texts:
                continue

            name = texts[0].strip()

            if not name:
                continue

            seen_links.add(
                detail_link
            )

            detail = get_seoul_detail(
                detail_link
            )

            address = detail[
                "address"
            ]

            image_url = detail[
                "image_url"
            ]

            place_type = (
                classify_place_type(
                    name,
                    category
                )
            )

            places.append({
                "name": name,
                "region": "서울",
                "category": category,
                "place_type": place_type,
                "address": address,
                "image_url": image_url,
                "link": detail_link,
                "source": "Visit Seoul",
                "content_type": "place",
                "start_date": "",
                "end_date": ""
            })

            time.sleep(
                0.1
            )

        print(
            f"{category} "
            f"{page_num}페이지 수집 완료: "
            f"현재까지 {len(places)}개"
        )

        time.sleep(
            0.1
        )

    return places


def convert_date(
    date_text
):

    date_match = re.search(
        r"(\d{4})[.\-/]\s*"
        r"(\d{1,2})[.\-/]\s*"
        r"(\d{1,2})",
        date_text
    )

    if date_match is None:
        return ""

    year = date_match.group(
        1
    )

    month = date_match.group(
        2
    ).zfill(
        2
    )

    day = date_match.group(
        3
    ).zfill(
        2
    )

    return (
        f"{year}"
        f"{month}"
        f"{day}"
    )


def get_festival_period(
    page_text
):

    period_match = re.search(
        r"행사\s*기간\s*:?\s*"
        r"(\d{4}[.\-/]\s*"
        r"\d{1,2}[.\-/]\s*"
        r"\d{1,2})"
        r"\s*[~～]\s*"
        r"(\d{4}[.\-/]\s*"
        r"\d{1,2}[.\-/]\s*"
        r"\d{1,2})",
        page_text
    )

    if period_match:

        start_date = convert_date(
            period_match.group(1)
        )

        end_date = convert_date(
            period_match.group(2)
        )

        return (
            start_date,
            end_date
        )

    single_date_match = re.search(
        r"행사\s*기간\s*:?\s*"
        r"(\d{4}[.\-/]\s*"
        r"\d{1,2}[.\-/]\s*"
        r"\d{1,2})",
        page_text
    )

    if single_date_match:

        start_date = convert_date(
            single_date_match.group(1)
        )

        return (
            start_date,
            start_date
        )

    return (
        "",
        ""
    )


def get_festival_name(
    soup,
    link
):

    og_title = soup.find(
        "meta",
        property="og:title"
    )

    if og_title is not None:

        title = og_title.get(
            "content",
            ""
        ).strip()

        if (
            title
            and title.lower()
            != "visitseoul.net"
        ):
            return title

    title_selectors = [
        "h1",
        "h2",
        ".title",
        ".tit",
        ".detail-title",
        ".detail_tit",
        ".view-title",
        ".view_tit"
    ]

    for selector in title_selectors:

        title_tag = soup.select_one(
            selector
        )

        if title_tag is None:
            continue

        title = title_tag.get_text(
            " ",
            strip=True
        )

        if not title:
            continue

        if title.lower() == "visitseoul.net":
            continue

        if title in [
            "축제·행사",
            "축제",
            "행사",
            "상세보기"
        ]:
            continue

        return title

    html_title = soup.find(
        "title"
    )

    if html_title is not None:

        title = html_title.get_text(
            " ",
            strip=True
        )

        remove_texts = [
            "visitseoul.net",
            "Visit Seoul",
            "서울관광재단",
            "서울 공식 관광정보 웹사이트"
        ]

        for remove_text in remove_texts:

            title = title.replace(
                remove_text,
                ""
            )

        title = title.strip(
            " |-"
        )

        if title:
            return title

    texts = list(
        link.stripped_strings
    )

    ignored_texts = [
        "상세보기",
        "자세히 보기",
        "더보기",
        "축제",
        "행사",
        "축제&행사",
        "visitseoul.net"
    ]

    for text in texts:

        text = text.strip()

        if not text:
            continue

        if text in ignored_texts:
            continue

        if len(text) < 2:
            continue

        return text

    return ""


def get_seoul_festival_detail(
    detail_link,
    list_link
):

    soup = request_soup(
        detail_link
    )

    if soup is None:

        return {
            "name": "",
            "start_date": "",
            "end_date": "",
            "address": "",
            "image_url": ""
        }

    page_text = soup.get_text(
        " ",
        strip=True
    )

    name = get_festival_name(
        soup,
        list_link
    )

    start_date, end_date = (
        get_festival_period(
            page_text
        )
    )

    address_match = re.search(
        r"서울(?:특별시)?\s+"
        r"[가-힣]+구",
        page_text
    )

    if address_match:

        address = address_match.group()

    else:

        address = ""

    image_url = get_image_url(
        soup
    )

    return {
        "name": name,
        "start_date": start_date,
        "end_date": end_date,
        "address": address,
        "image_url": image_url
    }


def search_seoul_festivals(
    page=10
):

    festivals = []
    seen_links = set()

    for page_num in range(
        1,
        page + 1
    ):

        url = (
            f"{BASE_URL}/events"
            f"?curPage={page_num}"
        )

        soup = request_soup(
            url
        )

        if soup is None:
            continue

        links = soup.find_all(
            "a",
            href=True
        )

        for link in links:

            href = link.get(
                "href",
                ""
            )

            is_festival_link = (
                "/events/" in href
                and "/KOP" in href
            )

            if not is_festival_link:
                continue

            detail_link = (
                make_absolute_link(
                    href
                )
            )

            if detail_link in seen_links:
                continue

            seen_links.add(
                detail_link
            )

            festival_detail = (
                get_seoul_festival_detail(
                    detail_link,
                    link
                )
            )

            name = festival_detail[
                "name"
            ]

            start_date = festival_detail[
                "start_date"
            ]

            end_date = festival_detail[
                "end_date"
            ]

            address = festival_detail[
                "address"
            ]

            image_url = festival_detail[
                "image_url"
            ]

            if not name:
                continue

            if (
                not start_date
                or not end_date
            ):
                continue

            place_type = (
                classify_place_type(
                    name,
                    "축제·행사"
                )
            )

            festivals.append({
                "name": name,
                "region": "서울",
                "category": "축제·행사",
                "place_type": place_type,
                "address": address,
                "image_url": image_url,
                "link": detail_link,
                "source": "Visit Seoul",
                "content_type": "festival",
                "start_date": start_date,
                "end_date": end_date
            })

            time.sleep(
                0.1
            )

        print(
            f"축제·행사 "
            f"{page_num}페이지 수집 완료: "
            f"현재까지 {len(festivals)}개"
        )

        time.sleep(
            0.1
        )

    return festivals


def get_place_id(
    link
):

    id_match = re.search(
        r"/(KOP[^/?]+)",
        link
    )

    if id_match:

        return id_match.group(
            1
        )

    return link


def remove_duplicates(
    places
):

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

    festival_results = (
        search_seoul_festivals(
            page=10
        )
    )

    all_results = (
        attraction_results
        + nature_results
        + entertainment_results
        + festival_results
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

        print("-" * 50)

        print(
            f"장소명: "
            f"{place['name']}"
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
            f"주소: "
            f"{place['address']}"
        )

        print(
            f"이미지: "
            f"{place['image_url']}"
        )

        if (
            place.get(
                "content_type"
            )
            == "festival"
        ):

            print(
                f"행사 기간: "
                f"{place['start_date']} "
                f"~ "
                f"{place['end_date']}"
            )

        print(
            f"상세 링크: "
            f"{place['link']}"
        )