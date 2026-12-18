web: streamlit run src/app_v2.py --server.port $PORT & gunicorn -b 0.0.0.0:5000 --workers 2 --timeout 300 src.api.app:app
