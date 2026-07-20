import csv
import io
import threading

from flask import (
    Flask,
    make_response,
    render_template,
    request
)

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


# 처음에는 장소 데이터를 비워둠
# Render 서버가 시작될 때 크롤링하지 않도록 함
places = None


# 여러 요청이 동시에 들어왔을 때
# 크롤링이 중복 실행되는 것을 방지
places_lock = threading.Lock()


def collect_places():

    global places

    # 이미 크롤링했다면
    # 기존 데이터를 바로 반환
    if places is not None:
        return places

    with places_lock:

        # lock을 기다리는 동안
        # 다른 요청이 데이터를 만들었을 수 있으므로 다시 확인
        if places is not None:
            return places

        print(
            "서울·대구 관광지 데이터 수집 시작",
            flush=True
        )

        try:

            # 크롤러 import도 첫 검색 때 실행
            # 서버 시작 시에는 크롤러를 불러오지 않음
            from seoul_scrapper import search_seoul
            from daegu_scrapper import search_daegu

            try:

                seoul_places = search_seoul()

                print(
                    f"서울 데이터 수집 완료: "
                    f"{len(seoul_places)}개",
                    flush=True
                )

            except Exception as error:

                print(
                    f"서울 데이터 수집 실패: "
                    f"{type(error).__name__}: {error}",
                    flush=True
                )

                seoul_places = []

            try:

                daegu_places = search_daegu()

                print(
                    f"대구 데이터 수집 완료: "
                    f"{len(daegu_places)}개",
                    flush=True
                )

            except Exception as error:

                print(
                    f"대구 데이터 수집 실패: "
                    f"{type(error).__name__}: {error}",
                    flush=True
                )

                daegu_places = []

            places = (
                seoul_places
                + daegu_places
            )

            print(
                f"전체 데이터 수집 완료: "
                f"{len(places)}개",
                flush=True
            )

        except Exception as error:

            print(
                f"크롤러 불러오기 실패: "
                f"{type(error).__name__}: {error}",
                flush=True
            )

            places = []

    return places


def filter_places(
    place_list,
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

    for place in place_list:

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

        # 장소의 모든 검색 정보를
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
        # 서울과 대구 모두 검색
        region_match = (
            not region
            or place_region == region
        )

        # weather는 환경을 제한하는 값이 아니라
        # 날씨 기준으로 정렬하는 값
        place_type_match = (
            not place_type
            or place_type == "weather"
            or place_type_value == place_type
        )

        # 입력한 검색어가 모두 포함되어 있는지 확인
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

    # 특정 지역을 선택한 경우
    if region:

        target_regions = [
            region
        ]

    # 전체 지역을 선택한 경우
    else:

        target_regions = (
            AVAILABLE_REGIONS
        )

    for target_region in target_regions:

        try:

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

        except Exception as error:

            print(
                f"{target_region} 날씨 조회 실패: "
                f"{type(error).__name__}: {error}",
                flush=True
            )

            weather = None

            recommendation_message = (
                "날씨 정보를 불러오지 못했습니다."
            )

            recommended_place_types = [
                "복합",
                "실내",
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

        recommended_types = (
            weather_info.get(
                "recommended_place_types",
                []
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

    except (ValueError, TypeError):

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

    try:

        # 날짜 목록 생성은 크롤링과 관계없으므로
        # 메인 화면에서 바로 실행
        forecast_dates = get_forecast_dates(
            "서울"
        )

    except Exception as error:

        print(
            f"날짜 목록 생성 실패: "
            f"{type(error).__name__}: {error}",
            flush=True
        )

        forecast_dates = []

    return render_template(
        "index.html",
        forecast_dates=forecast_dates
    )


@app.route("/health")
def health():

    # Render에서 서버가 실행 중인지 확인하기 위한 경로
    # 이 경로에서는 크롤링이나 날씨 API를 실행하지 않음
    return {
        "status": "ok"
    }, 200


@app.route("/search")
def search():

    (
        region,
        selected_date,
        place_type,
        keyword
    ) = get_search_values()

    # 첫 검색 요청이 들어왔을 때만 크롤링
    all_places = collect_places()

    filtered_places = filter_places(
        all_places,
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

    # 아직 데이터가 없다면 여기서 수집
    all_places = collect_places()

    filtered_places = filter_places(
        all_places,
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
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=False
    )