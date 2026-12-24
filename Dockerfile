FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN addgroup --system campus && adduser --system --ingroup campus campus
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY campusconnect ./campusconnect
COPY app.py ./app.py
RUN mkdir -p /app/campusconnect/static/uploads && chown -R campus:campus /app
USER campus
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
