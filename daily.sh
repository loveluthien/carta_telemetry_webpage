#!/bin/bash
set -euo pipefail

working_dir=/home/acdc/telemetry_webpage
cd "${working_dir}"

sh daily_mongodb_dump.sh
sh extract_users.sh

source ./venv/bin/activate
python add_date_for_users.py
python preprocess_df.py
deactivate

# Copy only the compact files the web container reads (agg_summary.json last for gunicorn reload)
docker exec carta_telemetry_container mkdir -p /processed_data
docker cp ./processed_data/missing_data_dates.csv carta_telemetry_container:/processed_data/
for agg_file in ./processed_data/agg_*.csv; do
    docker cp "${agg_file}" carta_telemetry_container:/processed_data/
done
docker cp ./processed_data/agg_summary.json carta_telemetry_container:/processed_data/
