FROM apache/airflow:2.11.0-python3.11
USER root
RUN mkdir -p /ms-playwright && chown airflow:0 /ms-playwright
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
USER airflow
COPY requirements.txt /tmp/qjl-requirements.txt
RUN pip install --no-cache-dir "apache-airflow==2.11.0" -r /tmp/qjl-requirements.txt
USER root
RUN /home/airflow/.local/bin/playwright install-deps chromium
USER airflow
RUN playwright install chromium
