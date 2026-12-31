### Country Wise Serialno

Shows which purchase country earns the most profit on each part, when the same item is bought from
several countries. Each piece gets a serial number that starts with its supplier's country code
(`IN-0000001`, `AE-0000001`, `QA-0000001`) and keeps its own landed cost through to the sale.

### What it adds to ERPNext

- **Supplier:** Country is mandatory. Country Code is filled from it and can be edited.
- **Purchase Receipt, and Purchase Invoice with Update Stock:** serial numbers are created on submit.
  Submission stops if the supplier has no country code.
- **Serial No:** a Purchase Country field, set on purchase and on opening stock.
- **Purchase by Country** and **Sales Profit by Country** reports.
- **Serial No Label:** a 50 x 25 mm print format with item, serial number and Code 128 barcode.

### Setup

1. Suppliers that already have a country get a code on installation. Set the country on the others.
   One code cannot be shared by two countries; several suppliers of a country share one series.
2. Switch on **Has Serial No** for the agreed items. A Serial No Series on the item is not needed.
3. In **Stock Settings**, switch off **Auto create Serial and Batch Bundle for outward**. Otherwise
   ERPNext picks a piece by itself when staff forget to scan, and the profit may go to the wrong country.
4. In **Selling Settings**, allow an item to be added multiple times if pieces of one item are sold at
   different prices in one sale.
5. Enter opening stock with a Stock Reconciliation, typing serial numbers that start with a supplier's
   country code. Other serial numbers are reported as "Not Set" until Purchase Country is filled in on
   the Serial No.
6. Record freight, customs and clearing with a **Landed Cost Voucher** against each import, using an
   expense account for each charge.

To print labels, filter the Serial No list by Source Document Name, select the pieces, and print with
the Serial No Label format.

### How the reports count

- Only items with serial numbers are included, by the posting date of the document that moves the stock.
- Returns reduce the quantity and value of the country the piece came from.
- Rejected pieces, transfers between own companies and components of product bundles are left out.
- Freight and Duty is the landed cost less the purchase value, including any purchase taxes that are
  part of the item's valuation.

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-16
bench install-app country_wise_serialno
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/country_wise_serialno
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### Tests

```bash
bench --site your-test-site run-tests --app country_wise_serialno
```

### License

mit
