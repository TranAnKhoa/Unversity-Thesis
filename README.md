# 🚚 Truthful Reverse Auctions for Last-Mile Delivery

![Status: Undergraduate thesis](https://img.shields.io/badge/Status-Undergraduate%20Thesis-2563eb)
![Domain: Crowdshipping](https://img.shields.io/badge/Domain-Crowdshipping-d97706)
![Method: Exact optimization](https://img.shields.io/badge/Method-Exact%20Optimization-15803d)

**Allocating deliveries among gigworkers, occasional drivers, and a fixed fleet.**

An undergraduate thesis by **Tran An Khoa** at the School of Industrial Engineering and Management, International University (VNU-HCM), advised by **Dr. Pham Nhat Tan**.

[📄 Read the thesis](thesis/latex/main.pdf) · [📊 View experiment results](results/tables.md) · [🗺️ Explore the Relay demo](crowdship-demo/)

---

## 📌 Overview

A crowdshipping platform can offer pickup-and-delivery jobs to **gigworkers** and **occasional drivers** who are already making a trip. A **fixed-price fleet** covers orders the platform does not assign to those drivers.

The platform procures delivery through a reverse auction. Drivers report their costs, the platform selects an allocation, and the Vickrey–Clarke–Groves (VCG) mechanism determines payments. Each payment requires an additional exact optimization with the winning driver removed. Large route pools can make these repeated solves expensive.

> **Research question**
>
> How many routes can the platform remove before bids arrive while preserving the optimal cost of both the allocation problem and every driver-removal problem?

## 🧠 Methodology

### 🧩 Local frontier screening

1. **Generate feasible routes.** Build pickup-and-delivery bundles from public route information and keep the relevant distance–time alternatives.
2. **Screen before bidding.** Keep a route if some admissible cost report makes it strictly cheaper than the alternatives for the same driver, with the fixed fleet covering any remaining orders.
3. **Clear the auction and calculate payments.** Solve the allocation on the screened pool. Re-solve without each winner to compute their Clarke-pivot payment.

The thesis studies two settings. **Part I** treats the value of time as the driver’s only private cost parameter. **Part II** also treats the cost per kilometre as private and formulates screening as a linear program. The repository includes additional experiments on extended report domains and finite menus.

| Research component | Code |
| --- | --- |
| Single private time-cost parameter | [Part I runner](main_partI.py) |
| Private distance and time costs | [Part II runner](main_partII.py) · [Frontier implementation](src/frontier2d.py) |
| Extended domains and finite menus | [Part III runner](main_partIII.py) · [Domain implementation](src/part3.py) |

## 📊 Experimental findings

- **Smaller route pools.** Screening reduced the time needed after bidding on the synthetic instances. Where the full pool could also be solved, the screened pool preserved the optimal costs and payments.
- **Exact benchmark comparison.** On instances built from Atlanta road data, the exact approach ran **10–34× faster in median runtime** than the thesis implementation of the published greedy benchmark. The greedy allocations cost **3.3–13.1% more on average**.

See the [experiment tables](results/tables.md), [audit notes](results/AUDIT.md), and [certificate archive](results/certificates_K2.parquet).

## 📺 Simulation demo

<a href="crowdship-demo/parcel-relay-demo.mp4"><img src="crowdship-demo/preview.gif" width="540" alt="Relay scanning candidate pickups and replaying deliveries"></a>

**Relay** is a 20-second illustration. It scans candidate pickups for nine couriers, screens the route pool, then follows **14 orders** through pickup and delivery. Riverside uses synthetic data and a schematic map.

[▶ Watch the Full HD MP4](crowdship-demo/parcel-relay-demo.mp4) · [🌐 Open the standalone HTML file](crowdship-demo/index.html) · [🎛️ Demo guide](crowdship-demo/README.md)

Download the HTML file and open it locally to run the demo offline. Select **Thesis example** to replay the worked case from Chapter 4, §4.4.

## 📚 Thesis & repository

| Location | Contents |
| --- | --- |
| [Thesis PDF](thesis/latex/main.pdf) · [LaTeX project](thesis/latex/) | Manuscript, proofs, numerical examples, and figures |
| [Proposal slides](thesis/Thesis%20Proposal.pptx) | Thesis proposal presentation |
| [Source code](src/) | Route screening, experiment orchestration, and post-bid solves |
| [Results](results/) | Experiment tables, CSV outputs, logs, and audit materials |
| [Relay demo](crowdship-demo/) | Offline simulator and media |

## 🛠 Tech stack & reproduction

- **Python** for screening, experiment orchestration, and verification.
- **HiGHS and CPLEX** for linear programming and exact post-bid solves. The archived CPLEX runner uses Python 3.7 and CPLEX 12.10.
- **LaTeX** for the thesis and **HTML, CSS, and JavaScript** for the simulator.

Some experiments require the [HICA code](https://github.com/TranAnKhoa/HICA) and archived inputs and route pools. Set `Q1_REPO` to the local HICA checkout. Use Git LFS when cloning to retrieve the full Parquet certificate archive. See the [audit notes](results/AUDIT.md) for reproduction details.

## 🤝 Acknowledgments

Thanks to **Dr. Pham Nhat Tan** for thesis supervision and to the **School of Industrial Engineering and Management at International University (VNU-HCM)** for supporting the research.
