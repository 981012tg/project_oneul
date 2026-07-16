import csv
import io

from flask import (
    Flask,
    make_response,
    render_template,
    request
)

from daegu_scrapper import search_daegu
from seoul_scrapper import search_seoul

from weather import (
    format_date_label,
    get_forecast_dates,
    get_recommendation_message,
    get_recommended_place_types,
    get_weather
)


app = Flask(__name__)


AVAILABLE_REGIONS = [
    "서울",
    "대구"
]


# 서울과 대구 장소 수집
seoul_places = search_seoul()
daegu_places = search_daegu()

places = (
    seoul_places
    + daegu_places
)


def filter_places(
    places,
    region,
    place_type,
    keyword
):

    filtered_places = []

    # 쉼표를 공백으로 변경
    keyword = keyword.replace(
        ",",
        " "
    )

    # 여러 검색어를 공백 기준으로 나눔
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

        # 장소의 모든 정보를 하나의 문자열로 합침
        search_text = (
            f"{place_name} "
            f"{place_region} "
            f"{place_category} "
            f"{place_type_value} "
            f"{place_address} "
            f"{place_source}"
        ).lower()

        # 지역이 빈 문자열이면 전체 지역
        region_match = (
            not region
            or place_region == region
        )

        # 장소 환경이 빈 문자열이면 전체 환경
        place_type_match = (
            not place_type
            or place_type_value == place_type
        )

        # 검색어가 여러 개이면 모두 포함되는지 확인
        keyword_match = all(
            word in search_text
            for word in keywords
        )

        if (
            region_match
            and place_type_match
            and keyword_match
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

    # 특정 지역이면 해당 지역만 조회
    if region:

        target_regions = [
            region
        ]

    # 전체 지역이면 모든 도시 조회
    else:

        target_regions = (
            AVAILABLE_REGIONS
        )

    for target_region in target_regions:

        weather = get_weather(
            target_region,
            selected_date
        )

        recommendation_message = (
            get_recommendation_message(
                weather
            )
        )

        weather_infos.append({
            "region": target_region,
            "weather": weather,
            "recommendation_message": (
                recommendation_message
            )
        })

    return weather_infos


def sort_places_by_weather(
    filtered_places,
    weather_infos
):

    region_type_orders = {}

    for weather_info in weather_infos:

        region = weather_info[
            "region"
        ]

        weather = weather_info[
            "weather"
        ]

        if weather is None:
            continue

        recommended_types = (
            get_recommended_place_types(
                weather
            )
        )

        type_order = {}

        for index, place_type in enumerate(
            recommended_types
        ):

            type_order[
                place_type
            ] = index

        region_type_orders[
            region
        ] = type_order

    def get_sort_value(place):

        place_region = place.get(
            "region",
            ""
        )

        place_type = place.get(
            "place_type",
            ""
        )

        place_name = place.get(
            "name",
            ""
        )

        type_order = (
            region_type_orders.get(
                place_region,
                {}
            )
        )

        order_number = type_order.get(
            place_type,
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

        return format_date_label(
            selected_date
        )

    except ValueError:

        return selected_date


@app.route("/")
def home():

    # 날짜 목록은 서울 기준으로 생성
    # 서울과 대구의 단기예보 날짜 범위는 동일하게 사용
    forecast_dates = get_forecast_dates(
        "서울"
    )

    return render_template(
        "index.html",
        forecast_dates=forecast_dates
    )


@app.route("/search")
def search():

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

    filtered_places = filter_places(
        places,
        region,
        place_type,
        keyword
    )

    weather_infos = get_weather_infos(
        region,
        selected_date
    )

    # 전체 환경일 때만 날씨 추천 순서 적용
    if not place_type:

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


@app.route("/download")
def download():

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

    filtered_places = filter_places(
        places,
        region,
        place_type,
        keyword
    )

    weather_infos = get_weather_infos(
        region,
        selected_date
    )

    if not place_type:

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
        "출처",
        "링크"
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
                "source",
                ""
            ),
            place.get(
                "link",
                ""
            )
        ])

    response = make_response(
        "\ufeff" + output.getvalue()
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
        debug=True,
        use_reloader=False
    )