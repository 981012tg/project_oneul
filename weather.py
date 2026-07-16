import os

from datetime import datetime, timedelta

import requests
from dotenv import load_dotenv


# weather.py와 같은 프로젝트 폴더의 .env 파일을 불러옴
load_dotenv()


# .env 또는 Render 환경변수에서 인증키를 가져옴
SERVICE_KEY = os.getenv(
    "WEATHER_SERVICE_KEY",
    ""
)


WEATHER_URL = (
    "https://apis.data.go.kr/"
    "1360000/VilageFcstInfoService_2.0/"
    "getVilageFcst"
)


REGION_GRID = {
    "서울": {
        "nx": 60,
        "ny": 127
    },

    "대구": {
        "nx": 89,
        "ny": 90
    }
}


SKY_VALUES = {
    "1": "맑음",
    "3": "구름많음",
    "4": "흐림"
}


PTY_VALUES = {
    "0": "없음",
    "1": "비",
    "2": "비/눈",
    "3": "눈",
    "4": "소나기"
}


def get_base_date_time():

    now = datetime.now()

    base_times = [
        "0200",
        "0500",
        "0800",
        "1100",
        "1400",
        "1700",
        "2000",
        "2300"
    ]

    available_times = []

    for base_time in base_times:

        hour = int(
            base_time[:2]
        )

        # 기상청 발표 직후 바로 조회하면
        # 데이터가 준비되지 않을 수 있어서 10분 뒤 기준
        base_datetime = now.replace(
            hour=hour,
            minute=10,
            second=0,
            microsecond=0
        )

        if now >= base_datetime:

            available_times.append(
                base_time
            )

    if available_times:

        return (
            now.strftime("%Y%m%d"),
            available_times[-1]
        )

    yesterday = now - timedelta(
        days=1
    )

    return (
        yesterday.strftime("%Y%m%d"),
        "2300"
    )


def request_weather_items(
    region="서울"
):

    if not SERVICE_KEY:

        print(
            "WEATHER_SERVICE_KEY "
            "환경변수가 설정되지 않았습니다."
        )

        return []

    grid = REGION_GRID.get(
        region
    )

    if grid is None:

        print(
            f"{region}의 기상청 "
            "격자 좌표가 없습니다."
        )

        return []

    base_date, base_time = (
        get_base_date_time()
    )

    params = {
        "serviceKey": SERVICE_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": grid["nx"],
        "ny": grid["ny"]
    }

    try:

        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=10
        )

        response.raise_for_status()

    except requests.RequestException as error:

        print(
            "날씨 API 요청 오류:",
            error
        )

        return []

    try:

        data = response.json()

    except ValueError:

        print(
            "날씨 API 응답이 "
            "JSON 형식이 아닙니다."
        )

        print(
            response.text[:500]
        )

        return []

    api_response = data.get(
        "response",
        {}
    )

    header = api_response.get(
        "header",
        {}
    )

    result_code = header.get(
        "resultCode"
    )

    if result_code != "00":

        print(
            "날씨 API 오류:",
            header.get(
                "resultMsg",
                "알 수 없는 오류"
            )
        )

        return []

    body = api_response.get(
        "body",
        {}
    )

    items_data = body.get(
        "items",
        {}
    )

    items = items_data.get(
        "item",
        []
    )

    return items


def group_weather_by_date(
    items
):

    weather_by_date = {}

    for item in items:

        forecast_date = item.get(
            "fcstDate",
            ""
        )

        forecast_time = item.get(
            "fcstTime",
            ""
        )

        category = item.get(
            "category",
            ""
        )

        value = item.get(
            "fcstValue",
            ""
        )

        if not forecast_date:
            continue

        if forecast_date not in weather_by_date:

            weather_by_date[
                forecast_date
            ] = {
                "TMP": [],
                "TMN": [],
                "TMX": [],
                "POP": [],
                "SKY": [],
                "PTY": []
            }

        if (
            category
            not in weather_by_date[
                forecast_date
            ]
        ):
            continue

        weather_by_date[
            forecast_date
        ][category].append({
            "time": forecast_time,
            "value": value
        })

    return weather_by_date


def get_number_values(
    values
):

    numbers = []

    for item in values:

        try:

            number = float(
                item["value"]
            )

        except (
            ValueError,
            TypeError,
            KeyError
        ):

            continue

        numbers.append(
            number
        )

    return numbers


def find_value_near_noon(
    values
):

    if not values:
        return ""

    for item in values:

        if item["time"] == "1200":

            return item["value"]

    sorted_values = sorted(
        values,
        key=lambda item: abs(
            int(item["time"]) - 1200
        )
    )

    return sorted_values[0][
        "value"
    ]


def summarize_weather(
    forecast_date,
    weather_data
):

    temperature_values = (
        get_number_values(
            weather_data["TMP"]
        )
    )

    minimum_values = (
        get_number_values(
            weather_data["TMN"]
        )
    )

    maximum_values = (
        get_number_values(
            weather_data["TMX"]
        )
    )

    rain_values = (
        get_number_values(
            weather_data["POP"]
        )
    )

    if minimum_values:

        minimum_temperature = int(
            min(minimum_values)
        )

    elif temperature_values:

        minimum_temperature = int(
            min(temperature_values)
        )

    else:

        minimum_temperature = None

    if maximum_values:

        maximum_temperature = int(
            max(maximum_values)
        )

    elif temperature_values:

        maximum_temperature = int(
            max(temperature_values)
        )

    else:

        maximum_temperature = None

    if rain_values:

        rain_probability = int(
            max(rain_values)
        )

    else:

        rain_probability = 0

    sky_code = find_value_near_noon(
        weather_data["SKY"]
    )

    sky = SKY_VALUES.get(
        sky_code,
        "정보 없음"
    )

    precipitation_types = []

    for item in weather_data["PTY"]:

        precipitation_type = (
            PTY_VALUES.get(
                item["value"],
                "정보 없음"
            )
        )

        if (
            precipitation_type
            not in [
                "없음",
                "정보 없음"
            ]
            and precipitation_type
            not in precipitation_types
        ):

            precipitation_types.append(
                precipitation_type
            )

    if precipitation_types:

        precipitation_type = ", ".join(
            precipitation_types
        )

    else:

        precipitation_type = "없음"

    return {
        "date": forecast_date,
        "minimum_temperature": (
            minimum_temperature
        ),
        "maximum_temperature": (
            maximum_temperature
        ),
        "rain_probability": (
            rain_probability
        ),
        "sky": sky,
        "precipitation_type": (
            precipitation_type
        )
    }


def get_weather_forecasts(
    region="서울"
):

    items = request_weather_items(
        region
    )

    weather_by_date = (
        group_weather_by_date(
            items
        )
    )

    forecasts = []

    today_string = datetime.now().strftime(
        "%Y%m%d"
    )

    for forecast_date in sorted(
        weather_by_date.keys()
    ):

        weather_data = weather_by_date[
            forecast_date
        ]

        if forecast_date == today_string:

            if not weather_data["TMP"]:
                continue

        else:

            if (
                not weather_data["TMN"]
                or not weather_data["TMX"]
            ):
                continue

        weather = summarize_weather(
            forecast_date,
            weather_data
        )

        forecasts.append(
            weather
        )

    return forecasts


def format_date_label(
    date_string
):

    date_object = datetime.strptime(
        date_string,
        "%Y%m%d"
    )

    weekday_names = [
        "월",
        "화",
        "수",
        "목",
        "금",
        "토",
        "일"
    ]

    weekday = weekday_names[
        date_object.weekday()
    ]

    today = datetime.now().date()

    date_difference = (
        date_object.date()
        - today
    ).days

    if date_difference == 0:

        relative_name = "오늘"

    elif date_difference == 1:

        relative_name = "내일"

    elif date_difference == 2:

        relative_name = "모레"

    elif date_difference == 3:

        relative_name = "글피"

    else:

        relative_name = ""

    label = (
        f"{date_object.month}월 "
        f"{date_object.day}일 "
        f"({weekday})"
    )

    if relative_name:

        label = (
            f"{label} "
            f"{relative_name}"
        )

    return label


def get_forecast_dates(
    region="서울"
):

    forecasts = get_weather_forecasts(
        region
    )

    forecast_dates = []

    for forecast in forecasts:

        forecast_dates.append({
            "value": forecast["date"],
            "label": format_date_label(
                forecast["date"]
            )
        })

    return forecast_dates


def get_weather(
    region,
    selected_date
):

    forecasts = get_weather_forecasts(
        region
    )

    for forecast in forecasts:

        if (
            forecast["date"]
            == selected_date
        ):

            forecast["date_label"] = (
                format_date_label(
                    selected_date
                )
            )

            return forecast

    return None


def get_recommended_place_types(
    weather
):

    if weather is None:

        return [
            "복합",
            "실내",
            "실외"
        ]

    rain_probability = weather[
        "rain_probability"
    ]

    precipitation_type = weather[
        "precipitation_type"
    ]

    maximum_temperature = weather[
        "maximum_temperature"
    ]

    minimum_temperature = weather[
        "minimum_temperature"
    ]

    if precipitation_type != "없음":

        return [
            "실내",
            "복합",
            "실외"
        ]

    if rain_probability >= 50:

        return [
            "실내",
            "복합",
            "실외"
        ]

    if (
        maximum_temperature is not None
        and maximum_temperature >= 30
    ):

        return [
            "실내",
            "복합",
            "실외"
        ]

    if (
        minimum_temperature is not None
        and minimum_temperature <= 0
    ):

        return [
            "실내",
            "복합",
            "실외"
        ]

    return [
        "실외",
        "복합",
        "실내"
    ]


def get_recommendation_message(
    weather
):

    if weather is None:

        return (
            "날씨 정보를 가져오지 못해 "
            "모든 장소를 표시합니다."
        )

    if (
        weather["precipitation_type"]
        != "없음"
    ):

        return (
            "비나 눈 예보가 있어 "
            "실내 장소를 먼저 추천합니다."
        )

    if (
        weather["rain_probability"]
        >= 50
    ):

        return (
            "강수확률이 높아 "
            "실내 장소를 먼저 추천합니다."
        )

    maximum_temperature = weather[
        "maximum_temperature"
    ]

    if (
        maximum_temperature is not None
        and maximum_temperature >= 30
    ):

        return (
            "기온이 높을 것으로 예상되어 "
            "실내 장소를 먼저 추천합니다."
        )

    minimum_temperature = weather[
        "minimum_temperature"
    ]

    if (
        minimum_temperature is not None
        and minimum_temperature <= 0
    ):

        return (
            "기온이 낮을 것으로 예상되어 "
            "실내 장소를 먼저 추천합니다."
        )

    return (
        "야외 활동에 큰 제약이 없는 날씨로 "
        "실외 장소를 먼저 추천합니다."
    )


if __name__ == "__main__":

    # API 키가 읽혔는지만 확인
    # 실제 키는 출력하지 않음
    print(
        "환경변수 확인:",
        bool(SERVICE_KEY)
    )

    region = "대구"

    forecasts = get_weather_forecasts(
        region
    )

    if not forecasts:

        print(
            f"{region} 날씨 데이터를 "
            "가져오지 못했습니다."
        )

    for forecast in forecasts:

        print("-" * 50)

        print(
            "지역:",
            region
        )

        print(
            "날짜:",
            format_date_label(
                forecast["date"]
            )
        )

        print(
            "하늘 상태:",
            forecast["sky"]
        )

        print(
            "강수 형태:",
            forecast[
                "precipitation_type"
            ]
        )

        print(
            "강수확률:",
            f"{forecast['rain_probability']}%"
        )

        print(
            "최저기온:",
            forecast[
                "minimum_temperature"
            ]
        )

        print(
            "최고기온:",
            forecast[
                "maximum_temperature"
            ]
        )

        print(
            "추천 순서:",
            get_recommended_place_types(
                forecast
            )
        )

        print(
            "추천 이유:",
            get_recommendation_message(
                forecast
            )
        )