FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libstdc++6 ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && /usr/local/bin/deno --version && python -c "import yt_dlp_ejs"
COPY setup.py bot.py media.py fetch.py preview.py ai.py studio.py photo.py profile.py store.py ./
COPY assets ./assets
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
# Test with the real libraries. If a test fails, Render keeps the previous version running.
COPY test_bot.py ./
RUN python -m unittest test_bot
CMD ["python","bot.py"]
