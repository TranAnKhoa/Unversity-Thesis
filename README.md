# Truthful Reverse Auctions for Last-Mile Delivery

**Crowdshipping with gigworkers, occasional drivers, and fixed-fleet backup**

Undergraduate thesis by **Tran An Khoa**, School of Industrial Engineering and Management, International University (VNU-HCM). Advised by **Dr. Pham Nhat Tan**.

[Read the thesis PDF](thesis/latex/main.pdf) · [Explore the demo](crowdship-demo/) · [Browse experiment results](results/tables.md)

## Relay delivery center

[![Animated demo of Relay scanning pickup points and delivering orders across Riverside](crowdship-demo/preview.gif)](crowdship-demo/parcel-relay-demo.mp4)

[**Watch the Full HD MP4**](crowdship-demo/parcel-relay-demo.mp4) · [**Download the standalone HTML**](crowdship-demo/index.html) · [Demo controls and scenarios](crowdship-demo/README.md)

| Time | What to watch |
| --- | --- |
| **0–10 s** | A radar sweep highlights candidate pickups for each of nine couriers. Pre-bid screening keeps **35 of 38** listed routes. |
| **10–20 s** | Seven awarded couriers and two fixed-fleet jobs run at double replay speed. The shipment tracker finishes at **14 of 14 delivered**. |

Riverside is a synthetic scenario with schematic streets, scan ranges, and timing. To run the interactive demo, download `index.html` using GitHub’s **Download raw file** control and open it in a browser. Select **Thesis example** to replay the numerical case from Chapter 4, §4.4, or open **Auction** to inspect screening, compare payments, and replay without a courier.

## Research question

How much can a platform reduce each driver’s route pool **before bidding**, using the driver’s public route data and fixed-fleet backup prices, while preserving the optimal allocation cost and every driver-removal cost?

The thesis studies a **local frontier** that retains routes capable of strictly improving on the alternatives for some admissible report. The allocation and driver-removal problems use the screened, report-independent route pool to compute Clarke-pivot payments. The numerical example in the thesis clears at **$31.00** in reported cost and **$75.80** in platform outlay.

| Research component | Entry point |
| --- | --- |
| Single private time-cost parameter | [Part I runner](main_partI.py) |
| Private distance and time costs | [Part II runner](main_partII.py) · [Frontier implementation](src/frontier2d.py) |
| Extended report domains and finite menus | [Part III runner](main_partIII.py) · [Domain implementation](src/part3.py) |

## Repository guide

| Location | Contents |
| --- | --- |
| [thesis/latex](thesis/latex/) | Current LaTeX project, figures and compiled thesis |
| [thesis](thesis/) | Supporting thesis materials and archived drafts |
| [src](src/) | Screening, experiment orchestration, post-bid solves and verification |
| [results](results/) | Experiment tables, CSV outputs, [audit notes](results/AUDIT.md) and [certificates](results/certificates_K2.parquet) |
| [crowdship-demo](crowdship-demo/) | Offline HTML simulator, video and preview assets |

### Reproduce the experiments

The HTML demo runs offline. The Python experiments use the HICA code and archived input and route pools. Set `Q1_REPO` to your local [HICA checkout](https://github.com/TranAnKhoa/HICA) and pass an absolute fixture or output path where the runner expects one. The post-bid CPLEX experiments use Python 3.7 and CPLEX 12.10. See the [audit notes](results/AUDIT.md) for the experiment checks and dependencies.

Install Git LFS before cloning to retrieve the full Parquet certificate archive.

```bash
git lfs install
git clone https://github.com/TranAnKhoa/Unversity-Thesis.git
```
