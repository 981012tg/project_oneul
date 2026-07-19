import csv
import io
import threading
from urllib.parse import urlparse

import requests

from flask import (
    Flask,
    Response,
    abort,
    make_response,
    render_template,
    request
)


app = Flask(__name__)


AVAILABLE_REGIONS = [
    "서울",
    "부산",
    "대구"
]


IMAGE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 "
        "(Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "image/avif,"
        "image/webp,"
        "image/apng,"
        "image/svg+xml,"
        "image/*,"
        "*/*;q=0.8"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9",
    "Referer": "https://www.visitbusan.net/"
}


places_cache = None
places_cache_lock = threading.Lock()


def collect_places():

    # 검색할 때만 크롤러 파일을 불러옵니다.
    from busan_scrapper import search_busan
    from daegu_scrapper import search_daegu
    from seoul_scrapper import search_seoul

    all_places = []

    scrapers = [
        (
            "서울",
            search_seoul
        ),
        (
            "부산",
            search_busan
        ),
        (
            "대구",
            search_daegu
        )
    ]

    for region_name, scraper in scrapers:

        try:

            region_places = scraper()

            if region_places is None:
                region_places = []

            all_places.extend(
                region_places
            )

            print(
                f"{region_name} 데이터 연결 완료: "
                f"{len(region_places)}개"
            )

        except Exception as error:

            print(
                f"{region_name} 데이터 수집 실패:",
                error
            )

    print(
        f"전체 데이터 개수: "
        f"{len(all_places)}개"
    )

    return all_places


def get_all_places():

    global places_cache

    if places_cache is not None:
        return places_cache

    with places_cache_lock:

        if places_cache is None:
            places_cache = collect_places()

    return places_cache


def filter_places(
    places,
    region,
    selected_date,
    place_type,
    keyword
):

    filtered_places = []

    keyword = keyword.replace(
        ",",
        " "
    )

    keywords = keyword.lower().split()

    for place in places:

        place_name = place.get(
            "name",
            ""
        )

        place_region = place.get(
            "region",
            ""
        )

        place_category = place.get(
            "category",
            ""
        )

        place_type_value = place.get(
            "place_type",
            ""
        )

        place_address = place.get(
            "address",
            ""
        )

        place_source = place.get(
            "source",
            ""
        )

        content_type = place.get(
            "content_type",
            "place"
        )

        start_date = place.get(
            "start_date",
            ""
        )

        end_date = place.get(
            "end_date",
            ""
        )

        search_text = (
            f"{place_name} "
            f"{place_region} "
            f"{place_category} "
            f"{place_type_value} "
            f"{place_address} "
            f"{place_source} "
            f"{start_date} "
            f"{end_date}"
        ).lower()

        region_match = (
            not region
            or place_region == region
        )

        place_type_match = (
            not place_type
            or place_type == "weather"
            or place_type_value == place_type
        )

        keyword_match = all(
            word in search_text
            for word in keywords
        )

        date_match = True

        if content_type == "festival":

            date_match = (
                bool(selected_date)
                and bool(start_date)
                and bool(end_date)
                and start_date
                <= selected_date
                <= end_date
            )

        if (
            region_match
            and place_type_match
            and keyword_match
            and date_match
        ):

            filtered_places.append(
                place
            )

    return filtered_places


def get_weather_infos(
    region,
    selected_date
):

    weather_infos = []

    if not selected_date:
        return weather_infos

    if region:

        target_regions = [
            region
        ]

    else:

        target_regions = AVAILABLE_REGIONS

    for target_region in target_regions:

        try:

            # 날씨 조회가 필요할 때만 weather.py를 불러옵니다.
            from weather import (
                get_recommendation_message,
                get_recommended_place_types,
                get_weather
            )

            weather = get_weather(
                target_region,
                selected_date
            )

            if weather is None:

                raise ValueError(
                    "날씨 API 결과가 없습니다."
                )

            recommendation_message = (
                get_recommendation_message(
                    weather
                )
            )

            recommended_place_types = (
                get_recommended_place_types(
                    weather
                )
            )

        except Exception as error:

            print(
                f"{target_region} 날씨 조회 실패:",
                repr(error)
            )

            weather = None

            recommendation_message = (
                "날씨 정보를 가져오지 못했습니다."
            )

            recommended_place_types = [
                "실내",
                "복합",
                "실외"
            ]

        weather_infos.append({
            "region": target_region,
            "weather": weather,
            "recommendation_message": (
                recommendation_message
            ),
            "recommended_place_types": (
                recommended_place_types
            )
        })

    return weather_infos


def sort_places_by_weather(
    filtered_places,
    weather_infos
):

    region_type_orders = {}

    for weather_info in weather_infos:

        region = weather_info.get(
            "region",
            ""
        )

        recommended_types = weather_info.get(
            "recommended_place_types",
            []
        )

        type_order = {}

        for index, recommended_type in enumerate(
            recommended_types
        ):

            type_order[
                recommended_type
            ] = index

        region_type_orders[
            region
        ] = type_order

    def get_sort_value(place):

        place_region = place.get(
            "region",
            ""
        )

        current_place_type = place.get(
            "place_type",
            ""
        )

        place_name = place.get(
            "name",
            ""
        )

        type_order = region_type_orders.get(
            place_region,
            {}
        )

        order_number = type_order.get(
            current_place_type,
            99
        )

        return (
            place_region,
            order_number,
            place_name
        )

    return sorted(
        filtered_places,
        key=get_sort_value
    )


def get_selected_date_label(
    selected_date
):

    if not selected_date:
        return ""

    try:

        from weather import format_date_label

        return format_date_label(
            selected_date
        )

    except Exception as error:

        print(
            "날짜 표시 변환 실패:",
            repr(error)
        )

        return selected_date


def get_search_values():

    region = request.args.get(
        "region",
        ""
    ).strip()

    selected_date = request.args.get(
        "date",
        ""
    ).strip()

    place_type = request.args.get(
        "place_type",
        ""
    ).strip()

    keyword = request.args.get(
        "keyword",
        ""
    ).strip()

    return (
        region,
        selected_date,
        place_type,
        keyword
    )


def is_allowed_busan_image(
    image_url
):

    parsed_url = urlparse(
        image_url
    )

    if parsed_url.scheme not in [
        "http",
        "https"
    ]:

        return False

    hostname = (
        parsed_url.hostname
        or ""
    ).lower()

    return (
        hostname == "visitbusan.net"
        or hostname.endswith(
            ".visitbusan.net"
        )
    )


@app.route("/")
def home():

    try:

        from weather import get_forecast_dates

        forecast_dates = get_forecast_dates(
            "서울"
        )

    except Exception as error:

        print(
            "날짜 목록 조회 실패:",
            repr(error)
        )

        forecast_dates = []

    return render_template(
        "index.html",
        forecast_dates=forecast_dates
    )


@app.route("/health")
def health():

    return {
        "status": "ok"
    }, 200


@app.route("/busan-image")
def busan_image():

    image_url = request.args.get(
        "url",
        ""
    ).strip()

    if not image_url:
        abort(404)

    if not is_allowed_busan_image(
        image_url
    ):
        abort(403)

    lower_url = image_url.lower()

    excluded_images = [
        "top_bg_error",
        "error.gif",
        "bg_error",
        "placeholder",
        "loading",
        "noimage",
        "no_image"
    ]

    for excluded_image in excluded_images:

        if excluded_image in lower_url:
            abort(404)

    try:

        image_response = requests.get(
            image_url,
            headers=IMAGE_HEADERS,
            timeout=20
        )

        image_response.raise_for_status()

    except requests.RequestException:

        abort(404)

    content_type = (
        image_response.headers.get(
            "Content-Type",
            ""
        )
        .split(";")[0]
        .strip()
        .lower()
    )

    if not content_type.startswith(
        "image/"
    ):

        abort(404)

    if len(image_response.content) < 2000:
        abort(404)

    return Response(
        image_response.content,
        content_type=content_type,
        headers={
            "Cache-Control": (
                "public, max-age=86400"
            )
        }
    )


@app.route("/search")
def search():

    try:

        (
            region,
            selected_date,
            place_type,
            keyword
        ) = get_search_values()

        all_places = get_all_places()

        filtered_places = filter_places(
            all_places,
            region,
            selected_date,
            place_type,
            keyword
        )

        weather_infos = get_weather_infos(
            region,
            selected_date
        )

        if place_type == "weather":

            filtered_places = (
                sort_places_by_weather(
                    filtered_places,
                    weather_infos
                )
            )

        selected_date_label = (
            get_selected_date_label(
                selected_date
            )
        )

        return render_template(
            "search.html",
            places=filtered_places,
            region=region,
            selected_date=selected_date,
            selected_date_label=(
                selected_date_label
            ),
            place_type=place_type,
            keyword=keyword,
            weather_infos=weather_infos
        )

    except Exception as error:

        print(
            "검색 처리 중 오류:",
            repr(error)
        )

        return render_template(
            "search.html",
            places=[],
            region="",
            selected_date="",
            selected_date_label="",
            place_type="",
            keyword="",
            weather_infos=[],
            error_message=(
                "검색 처리 중 오류가 발생했습니다."
            )
        ), 500


@app.route("/download")
def download():

    (
        region,
        selected_date,
        place_type,
        keyword
    ) = get_search_values()

    all_places = get_all_places()

    filtered_places = filter_places(
        all_places,
        region,
        selected_date,
        place_type,
        keyword
    )

    weather_infos = get_weather_infos(
        region,
        selected_date
    )

    if place_type == "weather":

        filtered_places = (
            sort_places_by_weather(
                filtered_places,
                weather_infos
            )
        )

    output = io.StringIO()

    writer = csv.writer(
        output
    )

    writer.writerow([
        "번호",
        "이름",
        "지역",
        "주소",
        "관광 분류",
        "장소 환경",
        "행사 시작일",
        "행사 종료일",
        "출처",
        "이미지 주소",
        "상세 링크"
    ])

    for number, place in enumerate(
        filtered_places,
        start=1
    ):

        writer.writerow([
            number,
            place.get(
                "name",
                ""
            ),
            place.get(
                "region",
                ""
            ),
            place.get(
                "address",
                ""
            ),
            place.get(
                "category",
                ""
            ),
            place.get(
                "place_type",
                ""
            ),
            place.get(
                "start_date",
                ""
            ),
            place.get(
                "end_date",
                ""
            ),
            place.get(
                "source",
                ""
            ),
            place.get(
                "image_url",
                ""
            ),
            place.get(
                "link",
                ""
            )
        ])

    response = make_response(
        "\ufeff"
        + output.getvalue()
    )

    response.headers[
        "Content-Disposition"
    ] = (
        "attachment; "
        "filename=places.csv"
    )

    response.headers[
        "Content-Type"
    ] = (
        "text/csv; charset=utf-8"
    )

    return response


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=False
    )