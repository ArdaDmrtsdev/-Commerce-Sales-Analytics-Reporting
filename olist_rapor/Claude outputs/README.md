# E-Commerce Sales Analytics & PDF Reporting

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.0+-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.24+-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.7+-11557C?style=for-the-badge)
![ReportLab](https://img.shields.io/badge/ReportLab-4.0+-C8102E?style=for-the-badge)
![PyYAML](https://img.shields.io/badge/PyYAML-6.0+-CB171E?style=for-the-badge&logo=yaml&logoColor=white)

E-Commerce Sales Analytics & PDF Reporting is a Python application that reads the Brazilian e-commerce dataset published by Olist, cleans and analyzes roughly 99,000 orders, and produces a weekly or monthly sales report as a PDF.

Instead of only drawing charts, the application compares each period with the previous one, flags unusual days and delivery problems, and writes its findings as short sentences in the report. The generated reports are in Turkish.

## Features

- Weekly or monthly reports, selected from the terminal or from `config.yaml`
- Reports for any past period, or for several periods in a single run
- Automatic selection of the last complete period in the data
- Data cleaning with a data quality page listing every correction
- Comparison with the previous period, and with the same month of the previous year in monthly reports
- Automatic warnings for revenue drops, late deliveries, low ratings, unusual days and risky sellers
- 9 charts and automatically written comments in each PDF
- Logging to both the terminal and `loglar/rapor.log`

## Architecture

The application is modular. `main.py` calls the modules in order and passes the result of each step to the next one.

**Settings and Period (`ayarlar.py`, `donem.py`)**
Read the configuration file and calculate the date ranges to be reported.

**Data Layer (`veri.py`, `temizlik.py`)**
Reads 8 CSV files, cleans them and merges them into two tables: one row per order and one row per order item.

**Analysis Layer (`analiz.py`, `uyarilar.py`)**
Calculates the indicators, writes the comments and checks the warning thresholds.

**Output Layer (`grafikler.py`, `pdf_rapor.py`)**
Draws the charts and builds the PDF.

Data is loaded and cleaned only once. When several periods are requested, only the analysis and output steps are repeated.

## Analysis Logic

**Unusual Days**
Each day's revenue is compared with the same weekday in the previous 8 weeks. Days at least 2 standard deviations away from the average are flagged (z-score). With this method the application detected Black Friday, 24 November 2017, without being given the date.

**Delivery and Satisfaction**
Average ratings of on-time and late orders are compared. An order is considered late if it arrives more than 1 day after the estimated date.

**Seller Concentration**
Sellers are sorted by revenue over the last 12 months to find how many of them generate 80% of the total (Pareto analysis).

**Trend**
A moving average of 4 weeks or 3 months is used to smooth out short-term changes.

### Warning Thresholds

| Warning | Default threshold | Level |
|---|---|---|
| Revenue drop compared to the previous period | 20% | Critical |
| Late delivery rate | 10% | Critical |
| Average rating | Below 4.0 | Attention |
| Unusual day | z-score of 2 | Attention |
| Seller with late deliveries | 30%, at least 5 deliveries | Attention |

All thresholds can be changed in `config.yaml`.

## Installation

Clone the project:

```
git clone https://github.com/ArdaDmrtsdev/ecommerce-sales-analytics.git
cd ecommerce-sales-analytics
```

Install the dependencies:

```
pip install -r requirements.txt
```

Download the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) from Kaggle and place these files in the `veri/` folder:

```
olist_orders_dataset.csv
olist_order_items_dataset.csv
olist_order_payments_dataset.csv
olist_order_reviews_dataset.csv
olist_customers_dataset.csv
olist_products_dataset.csv
olist_sellers_dataset.csv
product_category_name_translation.csv
```

## Usage

### Default Report

Uses the period type in `config.yaml` and the last complete period in the data.

```
python3 main.py
```

### Monthly Report

```
python3 main.py --donem aylik
```

### Report for a Specific Period

Any day within the period is enough.

```
python3 main.py --donem aylik --tarih 2017-11-15
```

### Multiple Periods

Creates a separate PDF for each of the last 3 months.

```
python3 main.py --donem aylik --adet 3
```

### Options

| Option | Description | Default |
|---|---|---|
| `--donem` | Period type: `haftalik` (weekly) or `aylik` (monthly) | Value in `config.yaml` |
| `--tarih` | Any day within the period (YYYY-MM-DD) | Last complete period |
| `--adet` | Number of periods to report, going backwards | 1 |

## Example Output

Shortened terminal output of the March 2018 report:

```
$ python3 main.py --donem aylik --tarih 2018-03-10

WARNING [yorumlar] Bir siparişe birden fazla yorum: 551 kayıt → En son yorum tutuldu
WARNING [urunler] Kategori boş: 610 kayıt → 'bilinmiyor' yazıldı
INFO    Analiz tabloları: 98666 sipariş, 112101 kalem
INFO    Analiz edilen dönem (Aylık): Mart 2018
WARNING UYARI [kritik] Geç teslim oranı %13,2 (eşik: %10).
WARNING UYARI [dikkat] Ortalama müşteri puanı 3,93, hedef 4,0 ve üzeri.
INFO    PDF kaydedildi: raporlar/Aylik_Rapor_2018-03.pdf
INFO    Bitti: 1 rapor 4.5 saniyede üretildi.
```

In this month revenue increased by 17.7%, but the late delivery rate reached 13.2% and the average rating fell to 3.93. The application reports both as warnings on the first page of the PDF.

## Project Structure

```
ecommerce-sales-analytics
    main.py
    config.yaml
    requirements.txt
    rapor
        ayarlar.py
        donem.py
        veri.py
        temizlik.py
        analiz.py
        uyarilar.py
        grafikler.py
        pdf_rapor.py
        bicim.py
    veri          (input CSV files)
    raporlar      (generated PDF reports)
    grafikler     (generated charts)
    loglar        (log file)
```

## Limitations

- The dataset ends in early September 2018, so the drop in the last days of August 2018 reflects missing data rather than a real decrease in sales.
- Revenue is the sum of product prices and shipping fees. Profit, commission and refund data are not available in the dataset.

## License

This project was created by Arda Demirtaş for educational purposes. The dataset is published by Olist on Kaggle and is subject to its own license.
