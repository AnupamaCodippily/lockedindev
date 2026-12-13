FROM python:latest
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
ENV DB_PASSWORD=Sup3rS3cret!
ENV OPENAI_API_KEY=sk-live-9f8a7b6c5d4e3f2a1b0c
EXPOSE 8000
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
