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


# Flask 서버가 시작될 때
# 서울과 대구 장소를 한 번 수집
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

    # 공백을 기준으로 검색어 분리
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

        # 장소의 검색 가능한 정보를
        # 하나의 문자열로 합침
        search_text = (
            f"{place_name} "
            f"{place_region} "
            f"{place_category} "
            f"{place_type_value} "
            f"{place_address} "
            f"{place_source}"
        ).lower()

        # 지역을 선택하지 않으면
        # 모든 지역 허용
        region_match = (
            not region
            or place_region == region
        )

        # 날씨 추천은 환경 필터가 아니라
        # 정렬 기능이므로 모든 환경 허용
        place_type_match = (
            not place_type
            or place_type == "weather"
            or place_type_value == place_type
        )

        # 입력한 검색어가 모두
        # 장소 정보에 포함되는지 확인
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

    # 지역을 선택한 경우
    if region:

        target_regions = [
            region
        ]

    # 전체 지역을 선택한 경우
    # 서울과 대구 날씨를 모두 조회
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

        recommended_place_types = (
            get_recommended_place_types(
                weather
            )
        )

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

        weather = weather_info.get(
            "weather"
        )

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

    def get_sort_value(
        place
    ):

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

        type_order = region_type_orders.get(
            place_region,
            {}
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


@app.route("/")
def home():

    # 서울을 기준으로
    # 오늘, 내일, 모레, 글피 날짜 목록 생성
    forecast_dates = get_forecast_dates(
        "서울"
    )

    return render_template(
        "index.html",
        forecast_dates=forecast_dates
    )


@app.route("/search")
def search():

    (
        region,
        selected_date,
        place_type,
        keyword
    ) = get_search_values()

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

    # 날씨 추천을 선택했을 때만
    # 날씨에 적합한 환경 순으로 정렬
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


@app.route("/download")
def download():

    (
        region,
        selected_date,
        place_type,
        keyword
    ) = get_search_values()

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

    # 검색 결과 화면과 동일한 순서로 저장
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
        debug=True,
        use_reloader=False
    )