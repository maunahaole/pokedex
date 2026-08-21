FROM python:3.13

WORKDIR /app

COPY . .

RUN pip install -r requirements.txt

RUN echo "alias dpm='python manage.py'" >> /root/.bashrc

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
