## Overview

An AI-powered dynamic pricing and food waste optimization platform that uses LightGBM to forecast customer demand across different discount levels based on historical sales, promotional patterns and weekly seasonality. The optimization engine evaluates predicted demand, available inventory, remaining shelf life and product costs to recommend the optimal discount that balances profitability and food waste reduction. An interactive dashboard enables retailers to simulate pricing scenarios, compare projected sales, revenue and waste, and dynamically adjust pricing decisions as inventory and business conditions change.

## Architecture

<img width="1872" height="4700" alt="image" src="https://github.com/user-attachments/assets/681b43c7-45e4-410c-a694-a38858a8d332" />


Run these commands.

```bash
cd ~/Downloads/FreshPrice-Harbor
bash run.sh
```

The launcher creates a local .venv and installs dependencies on the first run. Internet is required for installation only. Open [the dashboard](http://127.0.0.1:8501) if it does not open automatically. Keep Terminal open while using it. Press Control+C to stop. Repeat the same commands to restart. No API keys, database, model download or training required.

If your folder is elsewhere, type `cd ` with a trailing space, drag the folder into Terminal, and press Return. If port 8501 is busy, after setup run `.venv/bin/python -m streamlit run app.py --server.port 8502` and open http://127.0.0.1:8502.

## Two-minute demo

- Start with product 041, store 185, 240 units, two days, $5 price, $2 cost, 100 assumed physical units per normalized sale and a $1 waste penalty.
- At full price the model projects 155 units sold, 85 wasted and $295 batch profit. The 20% recommendation projects 223 sold, 17 wasted and $412 profit. These are simulated outcomes.
- Set the maximum discount to 10% to restrict options. Try 100 units on hand to see why a discount may be unnecessary. Increase inventory to 350 and vary the waste penalty to explore the tradeoff.
- Use the custom discount slider, export CSV and inspect the Demand forecast and Model report tabs. Reset restores the example.

## How it works

1. The source contains normalized daily sales and discount multipliers. We use eight encoded products, sorted by store and date. Keep targets with zero stockout hours between 06:00 and 22:00 and a multiplier between 0.5 and 1.0. This reduces censoring but excludes many observations and can bias the sample. Missing demand is not reconstructed.
2. Each training example forecasts a target one to seven days after its information cutoff. Features are product, trailing 7- and 28-day in-stock means, trailing 28-day mean markdown, weekday, horizon and proposed discount. The same target day can appear at different horizons. LightGBM enforces a nondecreasing response to discount depth. This assumption can be wrong.
3. The official training subset contains 388,980 records (209,794 eligible target days). After window construction there are 1,033,088 training examples. The evaluation subset has 30,254 records. For the 16,681 eligible rows with sufficient history, all features except scheduled discounts and calendar fields stop on June 25, 2024. Forecasts span June 26 through July 2. WAPE was 28.38% versus 35.33% for the trailing seven-day in-stock mean. This evaluates sales forecasting at recorded discounts, not the impact of changing a price.
4. Five stores per product are selected using training completeness. We export predictions at nine discounts and seven horizons for 40 profiles. The dashboard reads all 2,520 model outputs locally and runs the optimizer on every edit. The model file is included for verification and retraining. For a new cutoff or new data, regenerate the grid. This is a historical replay, not a live inventory feed.
5. Each option uses one discount until expiry. Sum daily forecasts, multiply by the chosen unit conversion and round to the nearest whole unit. Sales are capped by inventory. All leftovers count as waste. Unit prices are rounded to cents. Profit is revenue less the entire batch purchase cost. Score is profit less the user-selected dollar penalty per unsold unit. The penalty is a preference, excluded from accounting profit. Options with fewer than 50 in-stock product observations across stores in the nearest 5-point bin are excluded. Ties favor smaller discounts.
6. Changing list price changes the dollar calculation only. Demand responds to relative markdown, not absolute price. Changing expiry alters the number of selling days. The source lacks physical conversion, batch age, purchase costs and measured waste. There is no replenishment, substitution, donation, disposal fee or uncertainty model. Discount associations may reflect promotion timing or other confounding. Validate prices in controlled store trials before operational use.

## Test or rebuild

Run from the project folder after setup.

```bash
.venv/bin/python -m unittest -v
```

Optional model verification and training on macOS with Homebrew installed:

```bash
brew install libomp
.venv/bin/python -m pip install -r training.txt
.venv/bin/python verify_model.py
.venv/bin/python train.py
.venv/bin/python verify_model.py
```

Stop and restart Streamlit after retraining to clear cached data. The bundled sample is sufficient. To reproduce that sample from the two official files, run `.venv/bin/python prepare.py` before training. This downloads about 115 MB and checks both SHA-256 digests. You can also pass a folder containing the original train.parquet and eval.parquet as the first argument.

## Files and testing

- app.py, style.css and .streamlit/config.toml provide the UI. engine.py contains the pricing and waste calculations.
- data includes the filtered Parquet files, native LightGBM model, forecast grid, history and validation metrics.
- prepare.py, train.py and verify_model.py reproduce the data and check predictions. test_project.py runs eight automated tests including all 280 profile and horizon combinations.
- Tested in Linux with Python 3.12 and Chromium. Browser checks covered all tabs, empty inventory, reset and CSV download. Mac hardware was not available for testing.

## Dataset credit

[Dingdong Limited, FreshRetailNet-50K v1.0](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Yangyang Wang et al., [FreshRetailNet-50K: A Stockout-Annotated Censored Demand Dataset for Latent Demand Recovery and Forecasting in Fresh Retail](https://arxiv.org/abs/2505.16319), 2025. Changes include column and product selection, sorting, feature engineering, support counts, trained predictions and simulated pricing. No endorsement is implied.
