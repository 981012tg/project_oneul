import re
import time

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.visitbusan.net"


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 "
        "(Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    )
}


def request_soup(
    url,
    params=None
):

    try:

        response = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=15
        )

        response.raise_for_status()

    except requests.RequestException as error:

        print(
            "부산 페이지 요청 실패:",
            error
        )

        return None

    return BeautifulSoup(
        response.text,
        "html.parser"
    )


def make_detail_link(
    uc_seq
):

    return (
        f"{BASE_URL}/index.do"
        "?menuCd=DOM_000000201001001000"
        f"&uc_seq={uc_seq}"
        "&lang_cd=ko"
    )


def get_busan_address(
    page_text
):

    address_match = re.search(
        r"부산(?:광역시)?\s+"
        r"(?:중구|서구|동구|영도구|"
        r"부산진구|동래구|남구|북구|"
        r"해운대구|사하구|금정구|"
        r"강서구|연제구|수영구|"
        r"사상구|기장군)",
        page_text
    )

    if address_match:

        return address_match.group()

    return ""


def classify_category(
    name
):

    culture_keywords = [
        "박물관",
        "미술관",
        "갤러리",
        "아트",
        "문화원",
        "문화관",
        "문화공간",
        "문화마을",
        "예술",
        "영화관",
        "극장",
        "국악원",
        "공연",
        "전시",
        "도서관",
        "책방",
        "공방",
        "체험관",
        "과학관",
        "센터",
        "스튜디오",
        "벡스코",
        "시장",
        "상가",
        "F1963",
        "한성1918",
        "영화의 전당",
        "모터스튜디오",
        "아트시네마"
    ]

    history_keywords = [
        "역사",
        "유적",
        "문화재",
        "기념관",
        "역사관",
        "고분",
        "성곽",
        "읍성",
        "왜성",
        "향교",
        "서원",
        "사찰",
        "성원",
        "성당",
        "절",
        "범어사",
        "충렬사",
        "임시수도",
        "피란",
        "근대",
        "관측소",
        "고찰",
        "비석",
        "백제병원",
        "조선통신사"
    ]

    park_keywords = [
        "공원",
        "수목원",
        "정원",
        "유원지",
        "레포츠공원",
        "생태공원",
        "어린이대공원",
        "시민공원",
        "대공원",
        "장미원"
    ]

    nature_keywords = [
        "바다",
        "해변",
        "해수욕장",
        "해안",
        "포구",
        "어항",
        "방파제",
        "산",
        "봉우리",
        "숲",
        "휴양림",
        "강",
        "낙동강",
        "호수",
        "수원지",
        "둘레길",
        "산책길",
        "산책로",
        "오솔길",
        "섬",
        "등대",
        "절벽",
        "계곡",
        "생태",
        "습지",
        "갈맷길",
        "전망대",
        "전망쉼터",
        "해상케이블카",
        "브릿지",
        "오륙도",
        "태종대",
        "가덕도",
        "연대봉",
        "장산",
        "백양산",
        "승학산",
        "금정산"
    ]

    for keyword in culture_keywords:

        if keyword in name:

            return "문화"

    for keyword in history_keywords:

        if keyword in name:

            return "역사"

    for keyword in park_keywords:

        if keyword in name:

            return "공원"

    for keyword in nature_keywords:

        if keyword in name:

            return "자연"

    return "문화"


def classify_place_type(
    name,
    category
):

    indoor_keywords = [
        "박물관",
        "미술관",
        "전시관",
        "기념관",
        "역사관",
        "체험관",
        "문화원",
        "문화관",
        "과학관",
        "도서관",
        "공연장",
        "극장",
        "영화관",
        "갤러리",
        "아트센터",
        "센터",
        "스튜디오",
        "상가",
        "쇼핑몰",
        "백화점",
        "서점",
        "책방",
        "공방",
        "국악원",
        "벡스코",
        "F1963",
        "한성1918",
        "아트시네마",
        "영화의 전당",
        "모터스튜디오"
    ]

    complex_keywords = [
        "문화마을",
        "예술마을",
        "마을",
        "시장",
        "사찰",
        "성원",
        "성당",
        "절",
        "테마파크",
        "롯데월드",
        "유원지",
        "복합문화",
        "복합공간",
        "렛츠런파크",
        "사직야구장",
        "케이블카",
        "수변공원"
    ]

    outdoor_keywords = [
        "해수욕장",
        "해변",
        "바다",
        "해안",
        "포구",
        "어항",
        "방파제",
        "산",
        "봉수대",
        "숲",
        "휴양림",
        "둘레길",
        "산책길",
        "산책로",
        "오솔길",
        "공원",
        "광장",
        "정원",
        "수목원",
        "강",
        "계곡",
        "호수",
        "수원지",
        "전망대",
        "전망쉼터",
        "섬",
        "등대",
        "습지",
        "생태",
        "갈맷길",
        "브릿지",
        "오륙도",
        "태종대",
        "봉우리",
        "연대봉",
        "장산",
        "백양산",
        "승학산",
        "금정산"
    ]

    for keyword in indoor_keywords:

        if keyword in name:

            return "실내"

    for keyword in complex_keywords:

        if keyword in name:

            return "복합"

    for keyword in outdoor_keywords:

        if keyword in name:

            return "실외"

    if category in [
        "자연",
        "공원"
    ]:

        return "실외"

    if category == "역사":

        return "복합"

    return "복합"


def get_detail_title(
    soup,
    default_name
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

        ignored_titles = [
            "",
            "Visit Busan",
            "비짓부산",
            "visitbusan.net"
        ]

        if title not in ignored_titles:

            return title

    title_selectors = [
        "h1",
        "h2",
        "h3",
        "h4",
        ".view_tit",
        ".detail_tit",
        ".title"
    ]

    ignored_titles = [
        "명소",
        "상세정보",
        "이용안내",
        "데이터를 불러오는 중입니다.",
        "Loading..."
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

        if title in ignored_titles:

            continue

        return title

    return default_name


def get_busan_detail(
    detail_link,
    default_name
):

    soup = request_soup(
        detail_link
    )

    if soup is None:

        category = classify_category(
            default_name
        )

        place_type = classify_place_type(
            default_name,
            category
        )

        return {
            "name": default_name,
            "address": "",
            "category": category,
            "place_type": place_type
        }

    page_text = soup.get_text(
        " ",
        strip=True
    )

    name = get_detail_title(
        soup,
        default_name
    )

    address = get_busan_address(
        page_text
    )

    category = classify_category(
        name
    )

    place_type = classify_place_type(
        name,
        category
    )

    return {
        "name": name,
        "address": address,
        "category": category,
        "place_type": place_type
    }


def get_list_page_links(
    page_num
):

    params = {
        "menuCd": (
            "DOM_000000201001000000"
        ),
        "list_type": (
            "TYPE_SMALL_CARD"
        ),
        "order_type": "NEW",
        "listCntPerPage2": 16,
        "page_no": page_num,
        "lang_cd": "ko"
    }

    soup = request_soup(
        f"{BASE_URL}/index.do",
        params=params
    )

    if soup is None:

        return []

    place_links = []
    seen_ids = set()

    links = soup.find_all(
        "a",
        href=True
    )

    for link in links:

        href = link.get(
            "href",
            ""
        )

        uc_seq_match = re.search(
            r"[?&]uc_seq=(\d+)",
            href
        )

        if uc_seq_match is None:

            continue

        uc_seq = uc_seq_match.group(
            1
        )

        if uc_seq in seen_ids:

            continue

        texts = list(
            link.stripped_strings
        )

        if not texts:

            continue

        name = texts[0].strip()

        if not name:

            continue

        if name.isdigit():

            continue

        detail_link = make_detail_link(
            uc_seq
        )

        seen_ids.add(
            uc_seq
        )

        place_links.append({
            "uc_seq": uc_seq,
            "name": name,
            "link": detail_link
        })

    return place_links


def remove_duplicates(
    places
):

    unique_places = []
    seen_links = set()

    for place in places:

        link = place.get(
            "link",
            ""
        )

        if link in seen_links:

            continue

        seen_links.add(
            link
        )

        unique_places.append(
            place
        )

    return unique_places


def search_busan(
    page=14
):

    places = []
    seen_ids = set()

    for page_num in range(
        1,
        page + 1
    ):

        list_places = get_list_page_links(
            page_num
        )

        page_added_count = 0

        for list_place in list_places:

            uc_seq = list_place[
                "uc_seq"
            ]

            if uc_seq in seen_ids:

                continue

            detail_link = list_place[
                "link"
            ]

            default_name = list_place[
                "name"
            ]

            detail = get_busan_detail(
                detail_link,
                default_name
            )

            places.append({
                "name": detail[
                    "name"
                ],
                "region": "부산",
                "category": detail[
                    "category"
                ],
                "place_type": detail[
                    "place_type"
                ],
                "address": detail[
                    "address"
                ],
                "image_url": "",
                "link": detail_link,
                "source": "Visit Busan",
                "content_type": "place",
                "start_date": "",
                "end_date": ""
            })

            seen_ids.add(
                uc_seq
            )

            page_added_count += 1

            time.sleep(
                0.1
            )

        print(
            f"부산 명소 "
            f"{page_num}페이지 수집 완료: "
            f"{page_added_count}개 추가, "
            f"현재까지 {len(places)}개"
        )

        if not list_places:

            break

        time.sleep(
            0.1
        )

    places = remove_duplicates(
        places
    )

    print(
        f"부산 전체 수집 완료: "
        f"{len(places)}개"
    )

    return places


if __name__ == "__main__":

    busan_places = search_busan(
        page=14
    )

    for place in busan_places:

        print("-" * 50)

        print(
            "장소명:",
            place["name"]
        )

        print(
            "관광 분류:",
            place["category"]
        )

        print(
            "장소 환경:",
            place["place_type"]
        )

        print(
            "주소:",
            place["address"]
        )

        print(
            "이미지:",
            place["image_url"]
        )

        print(
            "상세 링크:",
            place["link"]
        )