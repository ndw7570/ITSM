FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# psycopg2-binary 는 사전 컴파일된 휠이라 빌드 도구가 필요 없다.
# build-essential 를 넣으면 이미지가 300MB 이상 커진다.
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/

# root 로 돌리지 않는다
RUN useradd -m -u 1000 app && chown -R app:app /app
USER app

EXPOSE 8000

# collectstatic 은 컨테이너 시작 시에 한다.
# 빌드 시점에는 환경변수가 없어 settings.py import 가 ImproperlyConfigured 로 실패한다.
# exec 를 붙여야 gunicorn 이 PID 1 이 되어 docker stop 의 종료 시그널을 직접 받는다.
CMD ["sh", "-c", "python manage.py collectstatic --noinput && exec gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 60 --access-logfile - --error-logfile -"]