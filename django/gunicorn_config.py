import multiprocessing
import os

# One BLAS thread per worker, or each worker starts a pool as wide as the host
os.environ['OPENBLAS_NUM_THREADS'] = '1'

site_id = int(os.getenv('SITE_ID', '0'))

# A busy worker holds a database connection, so both sites together must stay
# below PostgreSQL's max_connections
max_workers = 128 if site_id == 1 else 16

bind = '0.0.0.0:8000'
workers = min(multiprocessing.cpu_count() * 2 + 1, max_workers)
timeout = 500
graceful_timeout = 90

accesslog = f'/web_server_logs/gunicorn_logs/{site_id}-access.log'
errorlog = f'/web_server_logs/gunicorn_logs/{site_id}-error.log'
