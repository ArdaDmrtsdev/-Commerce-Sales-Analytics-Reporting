# -Commerce-Sales-Analytics-Reporting

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.0+-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.24+-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.7+-11557C?style=for-the-badge)
![ReportLab](https://img.shields.io/badge/ReportLab-4.0+-C8102E?style=for-the-badge)
![PyYAML](https://img.shields.io/badge/PyYAML-6.0+-CB171E?style=for-the-badge&logo=yaml&logoColor=white)

A Python application that cleans and analyzes about 99,000 e-commerce orders and generates weekly or monthly sales reports as PDF files.

Instead of only drawing charts, it turns raw data into meaningful results: it compares periods, detects unusual days, flags delivery problems and writes its findings as short comments. The generated reports are in Turkish.

## Features

- Weekly or monthly reports, selected from the terminal or from `config.yaml`
- Reports for any past period, or for several periods in one run
- Automatic selection of the last complete period in the data
- Data cleaning with a data quality page listing every correction
- Comparison with the previous period, and with the same month of the previous year in monthly reports
- Automatic warnings for revenue drops, late deliveries, low ratings, unusual days and risky sellers
- 9 charts and automatically written comments in each PDF
- Logging to both the terminal and a log file

## Key Findings

- **Black Friday was detected automatically.** On 24 November 2017, revenue reached R$ 178,378, about 8 times the expected value. The script found this day without being given the date.
- **Revenue grew while satisfaction fell.** In March 2018, revenue increased by 17.7% over the previous month, but the late delivery rate reached 13.2% and the average rating dropped to 3.93.
- **Late orders get much lower ratings.** In August 2018, on-time orders averaged 4.38 out of 5, while late orders averaged 2.97.
- **Revenue depends on a small group of sellers.** In the 12 months to August 2018, 20% of sellers (530 of 2,647) generated 80% of revenue.
- **Larger baskets are paid in more installments.** In August 2018, the average basket was R$ 94 for single payments and R$ 335 for 7 or more installments.

These results show relationships in the data. They do not prove cause and effect on their own.

### Comparison of Three Months

| Indicator | November 2017 | March 2018 | August 2018 |
|---|---|---|---|
| Revenue | R$ 1,172,192 | R$ 1,152,657 | R$ 996,974 |
| Late delivery rate | 4.1% | 13.2% | 6.7% |
| Average rating | 4.21 | 3.93 | 4.29 |
| Average rating of late orders | 2.75 | 2.15 | 2.97 |

## Architecture

The application is modular. `main.py` calls the modules in order and passes the result of each step to the next one.

| Step | Module | Task |
|---|---|---|
| 1 | `veri.py` | Reads 8 CSV files |
| 2 | `temizlik.py` | Cleans the data and merges it into 2 main tables |
| 3 | `donem.py` | Calculates the date range of the report |
| 4 | `analiz.py` | Calculates indicators and writes the comments |
| 5 | `uyarilar.py` | Checks the warning thresholds |
| 6 | `grafikler.py` | Draws the charts |
| 7 | `pdf_rapor.py` | Builds the PDF report |

Data is loaded and cleaned only once. When several periods are requested, only steps 4 to 7 are repeated.

## Analysis Logic

**Data Cleaning**
Duplicate rows, unreadable dates, invalid prices and invalid ratings are checked. In this dataset, 551 extra review records were removed and 610 products without a category were labeled as unknown.

**Unusual Days**
Each day is compared with the same weekday in the previous 8 weeks. Days at least 2 standard deviations away from the average are flagged using the z-score.

**Delivery and Satisfaction**
Ratings of on-time and late orders are compared. An order is considered late if it arrives more than 1 day after the estimated date.

**Seller Concentration**
Sellers are sorted by revenue to find how many of them generate 80% of the total (Pareto analysis).

**Trend**
A moving average of 4 weeks or 3 months smooths out short-term changes.

## Installation

Clone the project and install the dependencies:

```
git clone https://github.com/ArdaDmrtsdev/ecommerce-sales-analytics.git
cd ecommerce-sales-analytics
pip install -r requirements.txt
```

Download the dataset from the link at the end of this page and place the CSV files in the `veri/` folder.

## Usage

```
python3 main.py                                      # period set in config.yaml
python3 main.py --donem haftalik                     # last complete week
python3 main.py --donem aylik                        # last complete month
python3 main.py --donem aylik --tarih 2017-11-15     # November 2017
python3 main.py --donem aylik --adet 3               # last 3 months, one PDF each
```

| Option | Description |
|---|---|
| `--donem` | Period type: `haftalik` (weekly) or `aylik` (monthly) |
| `--tarih` | Any day within the period (YYYY-MM-DD) |
| `--adet` | Number of periods to report, going backwards |

Reports are saved in the `raporlar/` folder.

## Example Output

Shortened terminal output of the March 2018 report:

```
INFO    Analiz tabloları: 98666 sipariş, 112101 kalem
INFO    Analiz edilen dönem (Aylık): Mart 2018
WARNING UYARI [kritik] Geç teslim oranı %13,2 (eşik: %10).
WARNING UYARI [dikkat] Ortalama müşteri puanı 3,93, hedef 4,0 ve üzeri.
INFO    PDF kaydedildi: raporlar/Aylik_Rapor_2018-03.pdf
INFO    Bitti: 1 rapor 4.5 saniyede üretildi.
```

## Project Structure

```
ecommerce-sales-analytics
    main.py
    config.yaml
    requirements.txt
    rapor         (application modules)
    veri          (input CSV files)
    raporlar      (generated PDF reports)
    grafikler     (generated charts)
    loglar        (log file)
```

## Future Improvements

- Reading live data from an API instead of CSV files
- A quarterly report that combines three months in one PDF
- Scheduled, fully automatic runs

## Author

Created by Arda Demirtaş for educational purposes.

## Data Source

The data comes from the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) on Kaggle. The analyzed orders cover September 2016 to September 2018. The data ends in early September 2018, so the drop in the last days of August 2018 reflects missing data, not a real decrease in sales.
