FROM alpine:3.22

WORKDIR /inventory-app

COPY . .

RUN apk add --no-cache python3 py3-pip

RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install -r requirements.txt

CMD ["/opt/venv/bin/python3", "server.py"]
