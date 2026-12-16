FROM python:3.12-slim
WORKDIR /app
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers OBSERVE_DATA=/app/data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && python -m playwright install --with-deps chromium && useradd -m studio && mkdir data && chown studio data
COPY *.py ./
COPY migrations migrations
COPY static static
COPY sample_data sample_data
USER studio
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=3)"
CMD ["python","-m","uvicorn","app:app","--host","127.0.0.1","--port","8000"]
