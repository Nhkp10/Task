FROM python:3.12-slim

# 2. Set working directory
WORKDIR /app

# 3. Prevent Python from generating .pyc files
ENV PYTHONDONTWRITEBYTECODE=1

# 4. Display Python logs immediately
ENV PYTHONUNBUFFERED=1

# 5. Copy dependency file first
COPY requirements.txt .

# 6. Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 7. Copy application source code
COPY . .

#8.
RUN DJANGO_SECRET_KEY=temporary-build-key python manage.py collectstatic --noinput

# 9. Expose Django/Gunicorn port
EXPOSE 8000

# 10. Start Django using Gunicorn
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
