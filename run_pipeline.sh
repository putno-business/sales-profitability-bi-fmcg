#!/usr/bin/env bash
# Menjalankan seluruh pipeline dari nol: generate -> clean/load -> model -> test -> analysis
set -e
cd "$(dirname "$0")"
echo "1/6 Generate raw data (simulasi)";   python3 etl/00_generate_raw_data.py
echo "2/6 Clean & load staging";           python3 etl/01_clean_and_load.py
echo "3/6 Build star schema";              python3 etl/02_build_models.py
echo "4/6 Run data tests";                 python3 etl/03_run_tests.py
echo "5/6 Business analysis";              python3 analysis/run_analysis.py
echo "6/6 Export dashboard data";          python3 analysis/export_dashboard_data.py
echo "Selesai. Lihat outputs/, reports/, warehouse/ncg_warehouse.db"
