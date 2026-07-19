import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://tour.daegu.go.kr"

LIST_URL = (
    "https://tour.daegu.go.kr/index.do"
)


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 "
        "(Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    )
}


def clean_text(text):

    if not text:
        return ""

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def clean_address(address):

    if not address:
        return ""

    address = address.replace(
        "주소",
        ""
    )

    stop_words = [
        "문의처",
        "전화번호",
        "홈페이지",
        "지도",
        "대중교통정보",
        "버스편"
    ]

    for stop_word in stop_words:

        if stop_word in address:

            address = address.split(
                stop_word
            )[0]

    return clean_text(
        address
    )


def make_image_link(image_url):

    if not image_url:
        return ""

    image_url = image_url.strip()

    if not image_url:
        return ""

    return urljoin(
        BASE_URL,
        image_url
    )


def is_valid_image(image_url):

    if not image_url:
        return False

    lower_url = image_url.lower()

    excluded_words = [
        "logo",
        "icon",
        "button",
        "btn_",
        "loading",
        "noimage",
        "no_image",
        "common",
        "footer",
        "header"
    ]

    for word in excluded_words:

        if word in lower_url:
            return False

    return True


def find_image_url(container):

    image_attributes = [
        "src",
        "data-src",
        "data-original",
        "data-lazy-src",
        "data-url"
    ]

    images = container.find_all(
        "img"
    )

    for image in images:

        for attribute in image_attributes:

            image_url = image.get(
                attribute,
                ""
            ).strip()

            if not is_valid_image(
                image_url
            ):
                continue

            return make_image_link(
                image_url
            )

        srcset = image.get(
            "srcset",
            ""
        ).strip()

        if srcset:

            first_image = (
                srcset.split(",")[0]
                .strip()
                .split(" ")[0]
            )

            if is_valid_image(
                first_image
            ):

                return make_image_link(
                    first_image
                )

    styled_tags = container.find_all(
        style=re.compile(
            r"background(?:-image)?\s*:"
        )
    )

    if container.get(
        "style"
    ):

        styled_tags.insert(
            0,
            container
        )

    for tag in styled_tags:

        style = tag.get(
            "style",
            ""
        )

        image_match = re.search(
            r"url\(\s*['\"]?([^'\")]+)",
            style
        )

        if image_match is None:
            continue

        image_url = image_match.group(
            1
        ).strip()

        if not is_valid_image(
            image_url
        ):
            continue

        return make_image_link(
            image_url
        )

    return ""


def classify_category(
    name,
    description
):

    text = (
        f"{name} {description}"
    )

    history_keywords = [
        "유적",
        "유적지",
        "고분",
        "고분군",
        "사찰",
        "절",
        "서원",
        "향교",
        "고택",
        "종가",
        "문화재",
        "사적",
        "성당",
        "기념비",
        "기념탑",
        "전통마을",
        "육신사",
        "동화사",
        "파계사",
        "부인사",
        "갓바위"
    ]

    shopping_keywords = [
        "시장",
        "거리",
        "골목",
        "먹거리",
        "쇼핑",
        "상가",
        "카페거리",
        "맛길",
        "야시장",
        "동성로",
        "약령시"
    ]

    nature_keywords = [
        "공원",
        "산",
        "숲",
        "수목원",
        "계곡",
        "유원지",
        "호수",
        "수변",
        "생태",
        "하중도",
        "둘레길",
        "산책로",
        "전망대",
        "팔공산",
        "수성못"
    ]

    theme_keywords = [
        "체험",
        "테마",
        "이월드",
        "스파",
        "놀이공원",
        "과학관",
        "안전체험",
        "사격장",
        "동물원",
        "아쿠아리움",
        "레포츠",
        "워터파크",
        "뷰티",
        "웰니스"
    ]

    culture_keywords = [
        "박물관",
        "미술관",
        "전시관",
        "문화관",
        "문화공간",
        "문화예술",
        "공연장",
        "문학관",
        "기념관",
        "교육관",
        "예술회관",
        "갤러리",
        "전수교육관"
    ]

    for keyword in history_keywords:

        if keyword in text:
            return "역사유적"

    for keyword in shopping_keywords:

        if keyword in text:
            return "쇼핑/거리"

    for keyword in nature_keywords:

        if keyword in text:
            return "자연/공원"

    for keyword in theme_keywords:

        if keyword in text:
            return "테마/체험"

    for keyword in culture_keywords:

        if keyword in text:
            return "문화관광"

    return "문화관광"


def classify_place_type(
    name,
    category
):

    indoor_keywords = [
        "박물관",
        "미술관",
        "전시관",
        "문화관",
        "기념관",
        "역사관",
        "교육관",
        "체험관",
        "과학관",
        "도서관",
        "공연장",
        "극장",
        "갤러리",
        "아쿠아리움",
        "문화공간"
    ]

    outdoor_keywords = [
        "공원",
        "산",
        "숲",
        "계곡",
        "수목원",
        "둘레길",
        "거리",
        "골목",
        "광장",
        "유원지",
        "고분군",
        "하중도",
        "전망대",
        "시장",
        "마을",
        "호수",
        "수변"
    ]

    complex_keywords = [
        "이월드",
        "테마파크",
        "스파",
        "동물원",
        "서원",
        "향교",
        "사찰",
        "고택",
        "성당",
        "사격장"
    ]

    text = (
        f"{name} {category}"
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

    if category == "자연/공원":
        return "실외"

    if category == "쇼핑/거리":
        return "실외"

    if category == "역사유적":
        return "복합"

    if category == "테마/체험":
        return "복합"

    return "실내"


def find_detail_link(container):

    links = container.find_all(
        "a",
        href=True
    )

    for link in links:

        href = link.get(
            "href",
            ""
        ).strip()

        if not href:
            continue

        if href.startswith(
            "javascript:"
        ):
            continue

        if href == "#":
            continue

        if href.startswith("//"):

            return (
                "https:"
                + href
            )

        if href.startswith("http"):

            return href

        if href.startswith("/"):

            return urljoin(
                BASE_URL,
                href
            )

        if (
            "index.do" in href
            or "menu_id=" in href
        ):

            return urljoin(
                LIST_URL,
                href
            )

    return (
        LIST_URL
        + "?menu_id=00002943"
    )


def find_name(container):

    heading_tags = [
        "h2",
        "h3",
        "h4",
        "strong",
        "dt"
    ]

    for tag_name in heading_tags:

        tag = container.find(
            tag_name
        )

        if tag is None:
            continue

        name = clean_text(
            tag.get_text(
                " ",
                strip=True
            )
        )

        if (
            name
            and name not in [
                "썸네일형 보기",
                "리스트형 보기"
            ]
        ):

            return name

    image = container.find(
        "img",
        alt=True
    )

    if image is not None:

        name = clean_text(
            image.get(
                "alt",
                ""
            )
        )

        if name:
            return name

    return ""


def find_description(container):

    paragraphs = container.find_all(
        "p"
    )

    for paragraph in paragraphs:

        text = clean_text(
            paragraph.get_text(
                " ",
                strip=True
            )
        )

        if not text:
            continue

        if text.startswith(
            "문의처"
        ):
            continue

        if text.startswith(
            "주소"
        ):
            continue

        if text.startswith(
            "홈페이지"
        ):
            continue

        if len(text) >= 20:
            return text

    return ""


def find_address(container):

    texts = list(
        container.stripped_strings
    )

    for index, text in enumerate(
        texts
    ):

        text = clean_text(
            text
        )

        if text == "주소":

            if index + 1 < len(
                texts
            ):

                return clean_address(
                    texts[
                        index + 1
                    ]
                )

        if text.startswith(
            "주소 "
        ):

            return clean_address(
                text
            )

    full_text = clean_text(
        container.get_text(
            " ",
            strip=True
        )
    )

    address_match = re.search(
        r"대구광역시\s+"
        r"(?:중구|동구|서구|남구|북구|"
        r"수성구|달서구|달성군|군위군)"
        r"(?:\s+[가-힣0-9·\-\(\)\s로길읍면동산]+)?",
        full_text
    )

    if address_match:

        return clean_address(
            address_match.group()
        )

    return ""


def find_official_category(
    container
):

    category_values = {
        "문화관광",
        "역사유적",
        "쇼핑/거리",
        "자연/공원",
        "테마/체험"
    }

    data_names = [
        "data-category",
        "data-type",
        "data-kind",
        "data-tab"
    ]

    for data_name in data_names:

        value = container.get(
            data_name
        )

        if value in category_values:
            return value

    class_names = container.get(
        "class",
        []
    )

    class_text = " ".join(
        class_names
    )

    for category in category_values:

        if category in class_text:
            return category

    return ""


def get_place_containers(soup):

    containers = []

    address_texts = soup.find_all(
        string=lambda text: (
            text
            and clean_text(
                text
            ).startswith(
                "주소"
            )
        )
    )

    for address_text in address_texts:

        container = (
            address_text.parent
        )

        while container is not None:

            if container.name in [
                "li",
                "article"
            ]:
                break

            if (
                container.name == "div"
                and container.find(
                    "img"
                ) is not None
                and len(
                    clean_text(
                        container.get_text(
                            " ",
                            strip=True
                        )
                    )
                ) >= 20
            ):
                break

            container = container.parent

        if container is None:
            continue

        if container not in containers:

            containers.append(
                container
            )

    return containers


def get_detail_image_url(link):

    if not link:
        return ""

    try:

        response = requests.get(
            link,
            headers=HEADERS,
            timeout=15
        )

        response.raise_for_status()

    except requests.RequestException:

        return ""

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    meta_tags = [
        soup.find(
            "meta",
            property="og:image"
        ),
        soup.find(
            "meta",
            attrs={
                "name": "twitter:image"
            }
        )
    ]

    for meta_tag in meta_tags:

        if meta_tag is None:
            continue

        image_url = meta_tag.get(
            "content",
            ""
        ).strip()

        if is_valid_image(
            image_url
        ):

            return make_image_link(
                image_url
            )

    image_selectors = [
        ".view img",
        ".detail img",
        ".content img",
        ".visual img",
        ".swiper-slide img",
        ".gallery img",
        ".photo img",
        ".img_wrap img"
    ]

    for selector in image_selectors:

        image = soup.select_one(
            selector
        )

        if image is None:
            continue

        image_url = find_image_url(
            image.parent
            if image.parent is not None
            else image
        )

        if image_url:
            return image_url

    return ""


def search_daegu_page(page_num):

    places = []

    params = {
        "menu_id": "00002943",
        "pageIndex": page_num
    }

    try:

        response = requests.get(
            LIST_URL,
            params=params,
            headers=HEADERS,
            timeout=15
        )

        response.raise_for_status()

    except requests.RequestException as error:

        print(
            f"{page_num}페이지 요청 실패:",
            error
        )

        return places

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    containers = get_place_containers(
        soup
    )

    for container in containers:

        name = find_name(
            container
        )

        address = find_address(
            container
        )

        description = find_description(
            container
        )

        link = find_detail_link(
            container
        )

        if not name:
            continue

        if not address:
            continue

        image_url = find_image_url(
            container
        )

        if not image_url:

            image_url = get_detail_image_url(
                link
            )

        category = find_official_category(
            container
        )

        if not category:

            category = classify_category(
                name,
                description
            )

        place_type = classify_place_type(
            name,
            category
        )

        places.append({
            "name": name,
            "region": "대구",
            "category": category,
            "place_type": place_type,
            "address": address,
            "image_url": image_url,
            "link": link,
            "source": "대구트립로드",
            "content_type": "place",
            "start_date": "",
            "end_date": ""
        })

    return places


def remove_duplicates(places):

    unique_places = []
    seen_names = set()

    for place in places:

        name = place[
            "name"
        ].strip()

        if name in seen_names:
            continue

        seen_names.add(
            name
        )

        unique_places.append(
            place
        )

    return unique_places


def search_daegu(max_page=30):

    places = []
    previous_names = set()
    empty_page_count = 0

    for page_num in range(
        1,
        max_page + 1
    ):

        page_places = search_daegu_page(
            page_num
        )

        current_names = set()

        for place in page_places:

            current_names.add(
                place["name"]
            )

        new_names = (
            current_names
            - previous_names
        )

        if (
            not page_places
            or not new_names
        ):

            empty_page_count += 1

        else:

            empty_page_count = 0

        places.extend(
            page_places
        )

        previous_names.update(
            current_names
        )

        print(
            f"{page_num}페이지 수집 완료: "
            f"{len(page_places)}개, "
            f"현재까지 {len(places)}개"
        )

        if empty_page_count >= 2:

            print(
                "새로운 장소가 없어 "
                "수집을 종료합니다."
            )

            break

        time.sleep(
            0.1
        )

    places = remove_duplicates(
        places
    )

    print(
        f"\n대구 전체 수집 완료: "
        f"{len(places)}개"
    )

    return places


if __name__ == "__main__":

    places = search_daegu()

    for place in places:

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