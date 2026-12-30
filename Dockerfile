FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt ./
COPY skills/facevault-attendance/requirements.txt skills/facevault-attendance/
RUN pip install --no-cache-dir -r requirements.txt && pip check \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin facevault \
    && mkdir /srv/instance && chown facevault /srv/instance
COPY app.py app_full.py facevault_*.py ./
COPY templates templates
COPY static/facevault_dev.js static/facevault_workspace.css static/
COPY hr_policies/attendance.md hr_policies/leave.md hr_policies/telework.md hr_policies/
COPY skills/facevault-attendance/scripts/attendance.py skills/facevault-attendance/scripts/policies.py skills/facevault-attendance/scripts/
USER 10001
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=4s --start-period=15s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health',timeout=3).close()"]
CMD ["gunicorn", "--bind=0.0.0.0:5000", "--workers=1", "--threads=4", "--timeout=90", "app_full:app"]
