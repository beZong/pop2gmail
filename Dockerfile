FROM python:3.11-slim

WORKDIR /app
# 建議將 popfetch.py 放在與 Dockerfile 同層的目錄下
COPY popfetch.py .

# 純原生庫，不需額外安裝套件
CMD ["python", "popfetch.py"]