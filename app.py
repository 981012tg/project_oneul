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


# 수집한 관광지 데이터
places = []

# 현재 데이터 수집 중인지 확인
is_collecting = False

# 데이터 수집이 완료됐는지 확인
is_ready = False

# 수집 중 발생한 오류
collect_error = None

# 여러 요청이 동시에 수집을 시작하지 못하게 함
places_lock = threading.Lock()


def collect_places_background():
    """
    서울과 대구 관광지 정보를
    백그라운드에서 수집하는 함수
    """

    global places
    global is_collecting
    global is_ready
    global collect_error

    try:

        print(
            "서울·대구 관광지 데이터 수집 시작",
            flush=True
        )

        # 실제 수집 시점에 크롤러를 불러옴
        from seoul_scrapper import search_seoul
        from daegu_scrapper import search_daegu

        seoul_places = []
        daegu_places = []

        seoul_error = None
        daegu_error = None

        try:

            seoul_places = search_seoul()

            print(
                f"서울 데이터 수집 완료: "
                f"{len(seoul_places)}개",
                flush=True
            )

        except Exception as error:

            seoul_error = (
                f"{type(error).__name__}: {error}"
            )

            print(
                f"서울 데이터 수집 실패: "
                f"{seoul_error}",
                flush=True
            )

        try:

            daegu_places = search_daegu()

            print(
                f"대구 데이터 수집 완료: "
                f"{len(daegu_places)}개",
                flush=True
            )

        except Exception as error:

            daegu_error = (
                f"{type(error).__name__}: {error}"
            )

            print(
                f"대구 데이터 수집 실패: "
                f"{daegu_error}",
                flush=True
            )

        collected_places = (
            seoul_places
            + daegu_places
        )

        # 둘 중 하나라도 정상적으로 수집됐으면 사용
        if collected_places:

            places = collected_places
            is_ready = True
            collect_error = None

            print(
                f"전체 데이터 수집 완료: "
                f"{len(places)}개",
                flush=True
            )

        else:

            is_ready = False

            collect_error = (
                "서울과 대구 관광지 데이터를 "
                "모두 수집하지 못했습니다."
            )

            if seoul_error:
                collect_error += (
                    f" 서울 오류: {seoul_error}"
                )

            if daegu_error:
                collect_error += (
                    f" 대구 오류: {daegu_error}"
                )

            print(
                collect_error,
                flush=True
            )

    except Exception as error:

        is_ready = False

        collect_error = (
            f"{type(error).__name__}: {error}"
        )

        print(
            f"크롤러 불러오기 실패: "
            f"{collect_error}",
            flush=True
        )

    finally:

        is_collecting = False


def start_background_collection():
    """
    관광지 수집 스레드를 시작하는 함수
    """

    global is_collecting

    # 이미 완료됐다면 다시 실행하지 않음
    if is_ready:
        return

    with places_lock:

        # 이미 다른 요청에서 수집 중이면 실행하지 않음
        if is_collecting:
            return

        is_collecting = True

        thread = threading.Thread(
            target=collect_places_background,
            daemon=True
        )

        thread.start()


def filter_places(
    place_list,
    region,
    place_type,
    keyword
):

    filtered_places = []

    keyword = keyword.replace(
        ",",
        " "
    )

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

        # weather는 필터가 아니라
        # 날씨에 따른 정렬 기능
        place_type_match = (
            not place_type
            or place_type == "weather"
            or place_type_value == place_type
        )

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

    if region:

        target_regions = [
            region
        ]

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

        for index, current_type in enumerate(
            recommended_types
        ):

            type_order[
                current_type
            ] = index

        region_type_orders[
            region
        ] = type_order

    def get_sort_value(place):

        place_region = place.get(
            "region",
            ""
        )

        place_type_value = place.get(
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
            place_type_value,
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

    except (
        ValueError,
        TypeError
    ):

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


def get_loading_page():
    """
    관광지 수집 중 표시할 페이지
    5초마다 같은 검색 주소를 새로고침함
    """

    return """
    <!DOCTYPE html>

    <html lang="ko">

    <head>

        <meta charset="UTF-8">

        <meta
            name="viewport"
            content="width=device-width, initial-scale=1.0"
        >

        <meta
            http-equiv="refresh"
            content="5"
        >

        <title>
            관광지 정보 준비 중
        </title>

        <style>

            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
                background:
                    linear-gradient(
                        135deg,
                        #fff8eb,
                        #f5f9ff
                    );
                font-family:
                    Arial,
                    "Noto Sans KR",
                    sans-serif;
            }

            .loading-box {
                width: min(
                    520px,
                    100%
                );
                padding: 48px 30px;
                background: white;
                border-radius: 24px;
                text-align: center;
                box-shadow:
                    0 15px 40px
                    rgba(0, 0, 0, 0.1);
            }

            .spinner {
                width: 54px;
                height: 54px;
                margin:
                    0 auto
                    25px;
                border:
                    7px solid
                    #eeeeee;
                border-top-color:
                    #ff9d45;
                border-radius: 50%;
                animation:
                    spin
                    1s
                    linear
                    infinite;
            }

            @keyframes spin {

                to {
                    transform:
                        rotate(360deg);
                }

            }

            h1 {
                margin:
                    0
                    0
                    18px;
                font-size: 28px;
                color: #222222;
            }

            p {
                margin: 0;
                color: #666666;
                font-size: 16px;
                line-height: 1.8;
            }

            .notice {
                margin-top: 20px;
                padding: 14px;
                border-radius: 12px;
                background: #fff6e8;
                color: #9a5a16;
                font-size: 14px;
            }

            a {
                display: inline-block;
                margin-top: 24px;
                color: #444444;
            }

        </style>

    </head>

    <body>

        <main class="loading-box">

            <div class="spinner"></div>

            <h1>
                관광지 정보를 준비하고 있습니다
            </h1>

            <p>
                서울과 대구 관광지 정보를 수집 중입니다.
                <br>
                완료되면 검색 결과가 자동으로 표시됩니다.
            </p>

            <div class="notice">
                처음 검색할 때만 시간이 걸리며,
                이후 검색은 빠르게 실행됩니다.
            </div>

            <a href="/">
                메인 화면으로 돌아가기
            </a>

        </main>

    </body>

    </html>
    """


def get_collection_error_page():
    """
    크롤링 오류 안내 화면
    """

    error_message = (
        collect_error
        or "알 수 없는 오류가 발생했습니다."
    )

    return f"""
    <!DOCTYPE html>

    <html lang="ko">

    <head>

        <meta charset="UTF-8">

        <meta
            name="viewport"
            content="width=device-width, initial-scale=1.0"
        >

        <title>
            관광지 정보 수집 실패
        </title>

    </head>

    <body>

        <main
            style="
                max-width: 700px;
                margin: 80px auto;
                padding: 30px;
                font-family: Arial, sans-serif;
            "
        >

            <h1>
                관광지 정보를 불러오지 못했습니다
            </h1>

            <p>
                {error_message}
            </p>

            <p>
                Render 로그에서 수집 실패 원인을 확인해 주세요.
            </p>

            <a href="/">
                메인 화면으로 돌아가기
            </a>

        </main>

    </body>

    </html>
    """


@app.route("/")
def home():

    # 메인 화면을 연 뒤
    # 백그라운드에서 관광지 수집 시작
    start_background_collection()

    try:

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

    return {
        "status": "ok",
        "data_ready": is_ready,
        "collecting": is_collecting,
        "place_count": len(places)
    }, 200


@app.route("/search")
def search():

    (
        region,
        selected_date,
        place_type,
        keyword
    ) = get_search_values()

    # 아직 준비되지 않았다면
    # 검색 요청에서 크롤링을 기다리지 않음
    if not is_ready:

        start_background_collection()

        # 현재 수집 중이면 준비 화면 표시
        if is_collecting:

            return (
                get_loading_page(),
                200
            )

        # 수집은 끝났지만 오류가 발생한 경우
        if collect_error:

            return (
                get_collection_error_page(),
                500
            )

        return (
            get_loading_page(),
            200
        )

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

    # 수집이 끝나지 않았다면
    # CSV 생성도 기다리지 않게 함
    if not is_ready:

        start_background_collection()

        return (
            "관광지 정보를 준비 중입니다. "
            "잠시 후 검색 결과 화면에서 다시 다운로드해 주세요.",
            503
        )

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