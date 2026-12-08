<div align="center">

# PackCheck

### Legal Metrology Compliance Scanner for Packaged Food

Scan a food packet. Extract its label. Verify every mandatory declaration under the **Legal Metrology (Packaged Commodities) Rules, 2011**.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![OCR](https://img.shields.io/badge/OCR-Tesseract%20%7C%20EasyOCR-orange)
![Status](https://img.shields.io/badge/status-active-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Compliance Rules Checked](#compliance-rules-checked)
- [System Architecture](#system-architecture)
- [Processing Pipeline](#processing-pipeline)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Output Format](#output-format)
- [Configuration](#configuration)
- [Testing](#testing)
- [Accuracy and Limitations](#accuracy-and-limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Overview

Packaged food sold in India must carry a set of mandatory declarations on its label. Checking these by hand is slow, repetitive and easy to get wrong, especially for inspectors, small manufacturers and students auditing many products.

**PackCheck** automates this. It takes a photo of a food packet, reads the label with OCR, extracts each required declaration, validates it against the rules, and produces a structured pass/fail report.

**Who it is for**

- Legal Metrology inspectors and enforcement staff
- Food manufacturers, packers and importers doing pre-market label checks
- E-commerce teams verifying product listings
- Students and researchers working on label compliance

---

## Features

- Image input from file upload or camera capture
- Image preprocessing for real-world photos (skew, glare, low contrast, curved surfaces)
- OCR text extraction with confidence scores
- Rule-based extraction and validation of each declaration
- Per-field status: `PASS`, `FAIL`, `MISSING`, or `UNCERTAIN`
- Overall compliance verdict and score
- Machine-readable JSON output plus a human-readable report
- Configurable rules, so updates to the regulations do not need code changes
- Batch mode for scanning a folder of images

---

## Compliance Rules Checked

Based on the declarations required on pre-packaged commodities under the Legal Metrology (Packaged Commodities) Rules, 2011.

| # | Declaration | What PackCheck validates |
|---|---|---|
| 1 | Name and address of manufacturer / packer / importer | Name present, address present, contains a PIN code |
| 2 | Common or generic name of the commodity | Product name declared |
| 3 | Net quantity | Numeric value with a valid metric unit (`g`, `kg`, `ml`, `l`) |
| 4 | Month and year of manufacture / packing / import | Valid month-year or full date format |
| 5 | Maximum Retail Price (MRP) | Amount present with a currency marker, and the phrase "inclusive of all taxes" |
| 6 | Consumer care details | Phone number, email, or postal address for complaints |
| 7 | Country of origin | Present when the product is imported |

Additional checks:

- Unit consistency (for example, solids declared by weight, liquids by volume)
- Mismatched or duplicate values (for example, two different MRPs on one pack)
- Placement and legibility flags when OCR confidence is low

> Rule definitions live in `config/rules.yaml`, so you can adjust them as regulations change.

---

## System Architecture

```mermaid
flowchart LR
    A[Packet Image] --> B[Preprocessing]
    B --> C[OCR Engine]
    C --> D[Text Normalizer]
    D --> E[Field Extractor]
    E --> F[Rule Validator]
    F --> G[Report Generator]
    G --> H[JSON Report]
    G --> I[Human Readable Summary]
    J[(rules.yaml)] --> F
```

---

## Processing Pipeline

1. **Preprocessing**
   Convert to grayscale, denoise, correct skew, boost contrast and apply adaptive thresholding so text on glossy or curved packaging is readable.

2. **OCR**
   Run the OCR engine to get text with bounding boxes and per-word confidence.

3. **Text normalization**
   Fix common OCR errors (`O` and `0`, `l` and `1`, `Rs` and `₹`), unify whitespace, and standardize unit spellings.

4. **Field extraction**
   Use regular expressions and keyword anchors to locate each declaration, for example `MRP`, `Net Wt`, `Mfg`, `Packed on`, `Customer Care`.

5. **Validation**
   Compare each extracted field against the rules in `rules.yaml` and assign a status.

6. **Reporting**
   Produce a JSON report and a readable summary with an overall compliance verdict.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.9+ |
| Image processing | OpenCV, Pillow, NumPy |
| OCR | Tesseract (pytesseract) or EasyOCR |
| Rule engine | Python `re` plus YAML configuration |
| Interface | CLI (and optional web UI) |
| Testing | pytest |

> Replace or trim this table so it matches what your project actually uses.

---

## Project Structure

```
packcheck/
├── main.py                  # CLI entry point
├── config/
│   └── rules.yaml           # Declaration rules and patterns
├── packcheck/
│   ├── __init__.py
│   ├── preprocess.py        # Image cleanup
│   ├── ocr.py               # OCR wrapper
│   ├── normalize.py         # Text cleanup and OCR error fixes
│   ├── extract.py           # Field extraction
│   ├── validate.py          # Rule checks
│   └── report.py            # JSON and text report output
├── samples/                 # Example packet images
├── tests/
│   ├── test_extract.py
│   └── test_validate.py
├── requirements.txt
├── LICENSE
└── README.md
```

> Edit this tree to match your actual files.

---

## Installation

### Prerequisites

- Python 3.9 or newer
- pip
- Tesseract OCR installed on your system (if using Tesseract)

Install Tesseract:

```bash
# Ubuntu / Debian
sudo apt install tesseract-ocr

# macOS
brew install tesseract

# Windows
# Download the installer from the Tesseract project and add it to PATH
```

### Setup

```bash
git clone https://github.com/<your-username>/packcheck.git
cd packcheck

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

---

## Usage

### Scan a single image

```bash
python main.py --image samples/biscuit_pack.jpg
```

### Scan a folder of images

```bash
python main.py --folder samples/ --output reports/
```

### Save the report as JSON

```bash
python main.py --image samples/biscuit_pack.jpg --json report.json
```

### Command-line options

| Option | Description | Default |
|---|---|---|
| `--image` | Path to a single image | none |
| `--folder` | Path to a folder of images | none |
| `--output` | Directory for saved reports | `reports/` |
| `--json` | Save JSON report to this path | none |
| `--rules` | Path to a custom rules file | `config/rules.yaml` |
| `--lang` | OCR language code | `eng` |
| `--debug` | Save preprocessed images and OCR boxes | off |

### Use as a Python module

```python
from packcheck import scan

report = scan("samples/biscuit_pack.jpg")
print(report["overall"]["verdict"])
```

---

## Output Format

### Console summary

```
PackCheck Report: biscuit_pack.jpg
------------------------------------------------
Manufacturer / Packer ......... PASS
Common name ................... PASS
Net quantity .................. PASS   (150 g)
Month / Year of packing ....... FAIL   (not found)
MRP ........................... PASS   (Rs 30.00)
Consumer care ................. PASS
Country of origin ............. N/A
------------------------------------------------
Overall: NON-COMPLIANT   (5 of 6 checks passed)
```

### JSON report

```json
{
  "image": "biscuit_pack.jpg",
  "fields": {
    "net_quantity": {
      "status": "PASS",
      "value": "150 g",
      "confidence": 0.94
    },
    "mrp": {
      "status": "PASS",
      "value": "30.00",
      "inclusive_of_taxes": true,
      "confidence": 0.91
    },
    "month_year": {
      "status": "MISSING",
      "value": null,
      "confidence": 0.0
    }
  },
  "overall": {
    "verdict": "NON_COMPLIANT",
    "passed": 5,
    "total": 6
  }
}
```

### Status meanings

| Status | Meaning |
|---|---|
| `PASS` | Declaration found and valid |
| `FAIL` | Declaration found but invalid or incomplete |
| `MISSING` | Declaration not found on the label |
| `UNCERTAIN` | OCR confidence too low to decide, needs manual review |
| `N/A` | Not applicable to this product |

---

## Configuration

Rules are defined in `config/rules.yaml`.

```yaml
net_quantity:
  required: true
  units: [g, kg, ml, l]
  pattern: '(\d+(\.\d+)?)\s*(g|kg|ml|l)\b'

mrp:
  required: true
  keywords: ["MRP", "M.R.P", "Maximum Retail Price"]
  must_contain: "inclusive of all taxes"

month_year:
  required: true
  keywords: ["Mfg", "Packed on", "Pkd", "Date of manufacture"]
  formats: ["MM/YYYY", "MMM YYYY", "DD/MM/YYYY"]

confidence_threshold: 0.60
```

Lowering `confidence_threshold` reduces `UNCERTAIN` results but increases the chance of wrong extractions.

---

## Testing

```bash
pip install pytest
pytest tests/
```

Test coverage includes:

- Regex extraction on clean and noisy OCR text
- Date and unit format validation
- Rule behaviour for missing, duplicate and conflicting values

---

## Accuracy and Limitations

- OCR quality depends heavily on image quality. Blurry, glared or heavily curved labels reduce accuracy.
- Very small print or low-contrast text may return `UNCERTAIN`.
- The tool checks that declarations are **present and well-formed**. It does not verify that the declared quantity matches the actual contents.
- Multi-panel packs need a photo of each panel, since a single image may not capture every declaration.
- Labels in languages other than those configured for OCR may not be read correctly.

**Tips for best results**

- Photograph the pack in even, diffuse light
- Keep the camera parallel to the label
- Avoid reflections on glossy wrappers
- Capture each panel of the pack separately

---

## Roadmap

- [ ] Multi-image scanning per product (front, back, sides)
- [ ] Hindi and regional language label support
- [ ] Barcode and QR code reading
- [ ] Letter and numeral height checks
- [ ] PDF report export
- [ ] Web interface and REST API
- [ ] Mobile app
- [ ] Dataset of annotated labels for benchmarking

---

## Contributing

Contributions are welcome.

1. Fork the repository
2. Create a branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Open a pull request

Please add tests for new rules or extraction logic.

---

## Disclaimer

PackCheck is an assistive tool for label review. It is **not** legal advice and does not replace inspection by a competent authority. Always refer to the official, current text of the Legal Metrology (Packaged Commodities) Rules and related notifications.

---

## License

Distributed under the MIT License. See `LICENSE` for details.

---

<div align="center">

If this project helps you, consider giving it a star.

</div>
