import os

from datetime import (
    datetime,
    timedelta,
    timezone
)

import requests
from dotenv import load_dotenv


# .env 파일 불러오기
load_dotenv()


# .env 또는 Render 환경변수에서 API 키 가져오기
SERVICE_KEY = os.getenv(
    "WEATHER_SERVICE_KEY",
    ""
)


WEATHER_URL = (
    "https://apis.data.go.kr/"
    "1360000/VilageFcstInfoService_2.0/"
    "getVilageFcst"
)


# 한국 시간 UTC+9
KOREA_TIMEZONE = timezone(
    timedelta(hours=9)
)


# 지역별 기상청 격자 좌표
REGION_GRID = {
    "서울": {
        "nx": 60,
        "ny": 127
    },

    "대구": {
        "nx": 89,
        "ny": 90
    },

    "부산" : {
        "nx" : 98,
        "ny" : 76
    }
}


# 하늘 상태 코드
SKY_VALUES = {
    "1": "맑음",
    "3": "구름많음",
    "4": "흐림"
}


# 강수 형태 코드
PTY_VALUES = {
    "0": "없음",
    "1": "비",
    "2": "비/눈",
    "3": "눈",
    "4": "소나기"
}


def get_korea_now():

    return datetime.now(
        KOREA_TIMEZONE
    )


def get_base_date_time():

    now = get_korea_now()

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

        # 발표 직후에는 데이터가 아직 없을 수 있으므로
        # 발표 시각에서 15분이 지난 자료만 사용
        available_datetime = now.replace(
            hour=hour,
            minute=15,
            second=0,
            microsecond=0
        )

        if now >= available_datetime:

            available_times.append(
                base_time
            )

    # 오늘 발표된 자료가 있으면
    # 가장 최근 발표 자료 사용
    if available_times:

        return (
            now.strftime("%Y%m%d"),
            available_times[-1]
        )

    # 새벽 2시 15분 전이면
    # 전날 23시 발표 자료 사용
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
            "WEATHER_SERVICE_KEY가 "
            "설정되지 않았습니다."
        )

        return []

    grid = REGION_GRID.get(
        region
    )

    if grid is None:

        print(
            f"{region}의 격자 좌표가 "
            "등록되지 않았습니다."
        )

        return []

    base_date, base_time = (
        get_base_date_time()
    )

    params = {
        "serviceKey": SERVICE_KEY,
        "pageNo": 1,
        "numOfRows": 2000,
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
            timeout=15
        )

        response.raise_for_status()

    except requests.RequestException as error:

        print(
            "날씨 API 요청 실패:",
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
        "resultCode",
        ""
    )

    if result_code != "00":

        print(
            "날씨 API 오류:",
            result_code,
            header.get(
                "resultMsg",
                ""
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

    if not isinstance(
        items_data,
        dict
    ):

        return []

    items = items_data.get(
        "item",
        []
    )

    if not isinstance(
        items,
        list
    ):

        return []

    return items


def make_empty_weather_data():

    return {
        "TMP": [],
        "TMN": [],
        "TMX": [],
        "POP": [],
        "SKY": [],
        "PTY": []
    }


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
            ] = make_empty_weather_data()

        if category not in weather_by_date[
            forecast_date
        ]:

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

    # 정오 자료가 있으면 정오 자료 사용
    for item in values:

        if item.get(
            "time"
        ) == "1200":

            return item.get(
                "value",
                ""
            )

    # 정오 자료가 없으면
    # 정오와 가장 가까운 시간 사용
    try:

        sorted_values = sorted(
            values,
            key=lambda item: abs(
                int(
                    item.get(
                        "time",
                        "0000"
                    )
                )
                - 1200
            )
        )

    except ValueError:

        return values[0].get(
            "value",
            ""
        )

    return sorted_values[0].get(
        "value",
        ""
    )


def get_precipitation(
    values
):

    precipitation_list = []

    for item in values:

        code = item.get(
            "value",
            "0"
        )

        precipitation = PTY_VALUES.get(
            code,
            "없음"
        )

        if precipitation == "없음":

            continue

        if precipitation not in precipitation_list:

            precipitation_list.append(
                precipitation
            )

    if precipitation_list:

        return ", ".join(
            precipitation_list
        )

    return "없음"


def summarize_weather(
    forecast_date,
    weather_data
):

    temperature_values = get_number_values(
        weather_data["TMP"]
    )

    minimum_values = get_number_values(
        weather_data["TMN"]
    )

    maximum_values = get_number_values(
        weather_data["TMX"]
    )

    rain_values = get_number_values(
        weather_data["POP"]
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

    precipitation = get_precipitation(
        weather_data["PTY"]
    )

    return {
        "date": forecast_date,
        "date_label": format_date_label(
            forecast_date
        ),
        "sky": sky,
        "precipitation": precipitation,
        "precipitation_type": precipitation,
        "rain_probability": rain_probability,
        "minimum_temperature": (
            minimum_temperature
        ),
        "maximum_temperature": (
            maximum_temperature
        )
    }


def get_weather_forecasts(
    region="서울"
):

    items = request_weather_items(
        region
    )

    if not items:

        return []

    weather_by_date = group_weather_by_date(
        items
    )

    forecasts = []

    today = get_korea_now().date()

    # 오늘, 내일, 모레, 글피 날짜
    target_dates = []

    for day_number in range(4):

        target_date = today + timedelta(
            days=day_number
        )

        target_dates.append(
            target_date.strftime(
                "%Y%m%d"
            )
        )

    for target_date in target_dates:

        weather_data = weather_by_date.get(
            target_date
        )

        if weather_data is None:

            continue

        # 기온·하늘·강수 정보가 하나도 없으면 제외
        if (
            not weather_data["TMP"]
            and not weather_data["TMN"]
            and not weather_data["TMX"]
            and not weather_data["SKY"]
        ):

            continue

        weather = summarize_weather(
            target_date,
            weather_data
        )

        forecasts.append(
            weather
        )

    return forecasts


def get_forecasts(
    region="서울"
):

    return get_weather_forecasts(
        region
    )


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

    today = get_korea_now().date()

    date_difference = (
        date_object.date()
        - today
    ).days

    relative_names = {
        0: "오늘",
        1: "내일",
        2: "모레",
        3: "글피"
    }

    relative_name = relative_names.get(
        date_difference,
        ""
    )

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
            "label": forecast["date_label"]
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

        if forecast["date"] == selected_date:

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

    precipitation = weather.get(
        "precipitation",
        "없음"
    )

    rain_probability = weather.get(
        "rain_probability",
        0
    )

    minimum_temperature = weather.get(
        "minimum_temperature"
    )

    maximum_temperature = weather.get(
        "maximum_temperature"
    )

    # 비 또는 눈이 오는 날
    if precipitation != "없음":

        return [
            "실내",
            "복합",
            "실외"
        ]

    # 강수확률이 높은 날
    if rain_probability >= 50:

        return [
            "실내",
            "복합",
            "실외"
        ]

    # 너무 더운 날
    if (
        maximum_temperature is not None
        and maximum_temperature >= 30
    ):

        return [
            "실내",
            "복합",
            "실외"
        ]

    # 너무 추운 날
    if (
        minimum_temperature is not None
        and minimum_temperature <= 0
    ):

        return [
            "실내",
            "복합",
            "실외"
        ]

    # 날씨가 무난하면 실외 우선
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
            "전체 장소를 표시합니다."
        )

    precipitation = weather.get(
        "precipitation",
        "없음"
    )

    rain_probability = weather.get(
        "rain_probability",
        0
    )

    minimum_temperature = weather.get(
        "minimum_temperature"
    )

    maximum_temperature = weather.get(
        "maximum_temperature"
    )

    if precipitation != "없음":

        return (
            f"{precipitation} 예보가 있어 "
            "실내 장소를 먼저 추천합니다."
        )

    if rain_probability >= 50:

        return (
            "강수확률이 높아 "
            "실내 장소를 먼저 추천합니다."
        )

    if (
        maximum_temperature is not None
        and maximum_temperature >= 30
    ):

        return (
            "낮 기온이 높아 "
            "실내 장소를 먼저 추천합니다."
        )

    if (
        minimum_temperature is not None
        and minimum_temperature <= 0
    ):

        return (
            "기온이 낮아 "
            "실내 장소를 먼저 추천합니다."
        )

    return (
        "야외 활동에 큰 제약이 없는 날씨로 "
        "실외 장소를 먼저 추천합니다."
    )


if __name__ == "__main__":

    print(
        "API 키 확인:",
        bool(SERVICE_KEY)
    )

    print(
        "한국 시간:",
        get_korea_now().strftime(
            "%Y-%m-%d %H:%M"
        )
    )

    region = "서울"

    forecasts = get_weather_forecasts(
        region
    )

    if not forecasts:

        print(
            f"{region} 날씨 정보를 "
            "가져오지 못했습니다."
        )

    for weather in forecasts:

        print("-" * 50)

        print(
            "날짜:",
            weather["date_label"]
        )

        print(
            "하늘:",
            weather["sky"]
        )

        print(
            "강수 형태:",
            weather["precipitation"]
        )

        print(
            "강수확률:",
            f"{weather['rain_probability']}%"
        )

        print(
            "최저기온:",
            weather["minimum_temperature"]
        )

        print(
            "최고기온:",
            weather["maximum_temperature"]
        )

        print(
            "추천 순서:",
            get_recommended_place_types(
                weather
            )
        )

        print(
            "추천 이유:",
            get_recommendation_message(
                weather
            )
        )