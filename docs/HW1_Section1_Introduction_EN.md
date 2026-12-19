# ICISN 2026 (Springer LNNS) — Front Matter & Section 1 (English)

> **Target venue:** *12th International Conference on Intelligent Systems and Networks (ICISN)* — Track *Signal Processing*, Springer LNNS (`\documentclass[runningheads]{llncs}`, single column, max 6 pages).
> **Bibliography note:** Uses verified keys from [`docs/hw1_references.bib`](hw1_references.bib). To satisfy sequential `[1] -> [n]` citation ordering in Overleaf `llncs`, use `\bibliographystyle{unsrt}` (or a sequential variant of `splncs04`) instead of alphabetical `splncs04`.
> **Author placeholders:** Replace `<Student Author 1>`, `<Student Author 2>`, `<Student Author 3>` with final English names without academic titles once finalized with your supervisor.

---

## A. Ready-to-Paste LaTeX (`llncs`)

```latex
\title{Evaluating Minimal sEMG Acquisition Configurations on a Low-Cost Sigma-Delta AFE for Muscle Fatigue Trend Tracking: Index Fidelity and Energy Consumption}
\titlerunning{Minimal sEMG Acquisition on a Low-Cost Sigma-Delta AFE}

\author{<Student Author 1>\inst{1} \and
<Student Author 2>\inst{1} \and
<Student Author 3>\inst{1} \and
Dung Nguyen Hoang\inst{1}\thanks{Corresponding author.}}
\authorrunning{<Author 1> et al.}

\institute{Hanoi University of Science and Technology, Hanoi, Vietnam \\
\email{dung.nguyenhoang@hust.edu.vn}}

\maketitle

\begin{abstract}
Wearable muscle-fatigue trackers built on low-cost 24-bit Sigma-Delta ($\Sigma\Delta$) analog front-ends (AFEs) such as the ADS1292R often select reduced sampling rates heuristically without quantifying their impact on fatigue-index trends or measured system energy. This paper evaluates a two-knob acquisition configuration space---data rate $f_{\mathrm{DR}} \in \{500, 1000, 2000\}$~SPS and repetition-level duty cycling $M \in \{1, 2, 4\}$---by combining a hardware-faithful digital pipeline (47~nF post-PGA RC filter, $\mathrm{Sinc}^3$ decimation, unguarded downsampling, bench-measured input noise, and wake-up transients) across two public datasets (Zenodo~14182446: 13~subjects, 141~series; WSD4FEDSRM: 34~subjects, 1,090~series) with Nordic PPK2 current profiling on an ADS1292R~v3.1, ESP32-S3 (80~MHz, radio off), and GY-BMI160 benchtop platform. Under a pre-registered equivalence test with $[0.90, 1.10]$ margins on subject-averaged slope ratios $R_{\mathrm{slope}}$ across five primary indices (MDF, MNF, ZC, SSC, RMS), 1000~SPS fails the joint gate (8/10 equivalent cells; Zenodo ZC~$= 0.860$ and SSC~$= 0.654$), despite exceeding the $\ge 5\%$ continuous-mode power gate (5.11\% board, 5.87\% chip). The recommended rate is therefore $f^* = 2000$~SPS. An ideal-filter diagnostic at 1000~SPS separates $\mathrm{Sinc}^3$ attenuation (dominating MDF, MNF, and WSD~ZC) from 1000~Hz sampling effects (dominating SSC on both datasets). At $f^* = 2000$~SPS, standby duty cycling ($M = 2, 4$) extends 500~mAh battery life from 12.97~h to 18.30--25.45~h (board) and from 14.85~h to 22.29--33.90~h (chip), trading off slope estimation error $E_{\mathrm{rel}} = 0.10\text{--}0.27$ ($M = 2$) and $0.16\text{--}0.47$ ($M = 4$).

\keywords{Surface electromyography (sEMG) \and ADS1292R \and Sinc3 decimation filter \and Muscle fatigue trend \and Duty cycling \and Wearable power consumption}
\end{abstract}

\section{Introduction}

Localized muscle fatigue during repetitive resistance exercise and rehabilitation manifests in surface electromyography (sEMG) as progressive spectral compression toward lower frequencies and compensatory amplitude growth~\cite{Merletti_1990,DeLuca_1997,Cifrek_2009,Al_Mulla_2011,Sun_2022}. Standard recommendations require a 20--450~Hz signal bandwidth~\cite{Hermens_2000,Clancy_2002,Muceli_2024}, within which fatigue trends across repetitions are commonly tracked using spectral, counting, and amplitude indices including median frequency (MDF), mean frequency (MNF), zero crossings (ZC), slope sign changes (SSC), and root mean square (RMS)~\cite{GonzalezIzal_2012,Phinyomark_2012}. To keep wearable nodes compact and affordable, numerous recent designs repurpose 24-bit Sigma-Delta ($\Sigma\Delta$) biopotential analog front-ends (AFEs) from the TI ADS129x family~\cite{TI_ADS1292R_2020,Favretto_2018,Pires_2019,Al_Ayyad_2023,Gama_2026}, alongside ultra-low-power microcontrollers~\cite{Espressif_ESP32S3_2024} and inertial measurement units (IMUs)~\cite{Bosch_BMI160_2020}.

Despite wide hardware adoption, three practical gaps limit principled acquisition design on low-cost $\Sigma\Delta$ sEMG platforms. First, several wearable systems reduce the ADS129x output data rate $f_{\mathrm{DR}}$ to 500--1000~SPS to curb serial throughput or save power~\cite{Liu_2022,Ngo_2022}, yet often overlook the chip's internal $\mathrm{Sinc}^3$ decimation response: its $-3$~dB cutoff falls at $0.262\,f_{\mathrm{DR}}$ (262~Hz at 1000~SPS; 131~Hz at 500~SPS, \textit{datasheet}) without an auxiliary anti-aliasing stage before decimation~\cite{TI_ADS1292R_2020}. Prior sampling-rate studies mainly evaluated digital downsampling during isometric contractions~\cite{Kahl_2015} or time-domain amplitude and timing metrics~\cite{Ives_2003,Lariviere_2005}, leaving the combined analog post-PGA RC filter, $\mathrm{Sinc}^3$ roll-off, and sub-Nyquist aliasing on dynamic fatigue slopes largely unquantified. Second, unlike specialized or compressed-sensing sEMG architectures~\cite{Balouchestani_2014,Benatti_2015,Cerone_2019}, the ADS1292R contains no on-chip sample FIFO~\cite{TI_ADS1292R_2020}, forcing continuous MCU wakefulness on every data-ready (\texttt{DRDY}) interrupt in streaming patches~\cite{Biagetti_2016,Liu_2019,Wu_2021}. Using a low-power IMU hardware FIFO~\cite{Bosch_BMI160_2020} to segment repetition boundaries enables repetition-level duty cycling where both AFE and MCU sleep between sampled repetitions, at the cost of AFE wake-up and filter settling transients ($T_{\mathrm{wake}} + T_{\mathrm{IIR}}$) that have not yet been co-measured with fatigue-slope degradation. Third, methodological rigor is frequently limited by relying on rank correlations alone---which can mask systematic linear-filter compression of fatigue slopes---and by estimating battery life from component datasheets rather than bench measurements separating breakout quiescent overhead from integrated-circuit power, evaluated via pre-registered clustered equivalence tests~\cite{Schuirmann_1987,Berger_1996,Field_2007,Lakens_2017}.

To address these gaps, this study investigates three research questions:
\begin{itemize}
    \item \textbf{RQ1 (Sampling rate):} Relative to the 2000~SPS reference, how much does lowering $f_{\mathrm{DR}}$ on the ADS1292R to 1000 or 500~SPS alter the fatigue-trend slopes of the five primary indices (MDF, MNF, ZC, SSC, RMS)?
    \item \textbf{RQ2 (Repetition-level duty cycling):} At the selected data rate $f^*$, how much does slope estimation error increase when sampling every $M \in \{2, 4\}$ repetitions after trimming measured wake-up and filter-settling transients?
    \item \textbf{RQ3 (Bench-measured power and battery life):} How do AFE and system-wide currents scale across $f_{\mathrm{DR}}$ and $M$ on a physical wearable testbed, and what 500~mAh LiPo runtimes result at board and chip layers?
\end{itemize}

The main contributions of this work are threefold: (1) a hardware-faithful digital pipeline modeling the ProtoCentral ADS1292R~v3.1 board (47~nF differential RC filter, $\mathrm{Sinc}^3$ response, unguarded decimation, bench noise, and measured wake-up trimming) evaluated across two contrasting dynamic sEMG datasets~\cite{Zenodo_14182446,Yasar_2024} under a pre-registered subject-clustered equivalence protocol~\cite{Berger_1996,Field_2007,Lakens_2017}; (2) two-layer Nordic PPK2 bench measurements (breakout board vs.\ net chip current) for ADS1292R, ESP32-S3 at 80~MHz (active vs.\ light sleep with periodic IMU FIFO polling), and \texttt{standby} vs.\ \texttt{power-down} transitions; and (3) a data-rate recommendation ($f^* = 2000$~SPS), quantitative $E_{\mathrm{rel}}$--battery trade-off curves for duty cycling, and a diagnostic isolating $\mathrm{Sinc}^3$ attenuation from sampling-rate effects at 1000~SPS. As a scope boundary, this work strictly evaluates fatigue-trend preservation of the acquisition channel relative to the hardware reference; it does not collect human-subject data or address fatigue-level or exhaustion prediction.
```

---

## B. Citation Coverage Map (Sections 1–5)

* **Used in Abstract & Section 1 (34 of 35 entries in `docs/hw1_references.bib`):**
  * Fatigue & spectral/time-domain foundations: `Merletti_1990`, `DeLuca_1997`, `Cifrek_2009`, `Al_Mulla_2011`, `Sun_2022`, `Hermens_2000`, `Clancy_2002`, `Muceli_2024`, `GonzalezIzal_2012`, `Phinyomark_2012`
  * ADS129x & wearable sEMG hardware: `TI_ADS1292R_2020`, `Favretto_2018`, `Pires_2019`, `Al_Ayyad_2023`, `Gama_2026`, `Espressif_ESP32S3_2024`, `Bosch_BMI160_2020`, `Liu_2022`, `Ngo_2022`, `Kahl_2015`, `Ives_2003`, `Lariviere_2005`, `Balouchestani_2014`, `Benatti_2015`, `Cerone_2019`, `Biagetti_2016`, `Liu_2019`, `Wu_2021`
  * Datasets & statistical methodology: `Zenodo_14182446`, `Yasar_2024`, `Schuirmann_1987`, `Berger_1996`, `Field_2007`, `Lakens_2017`
  *(All 34 keys above appear directly in Section 1; the remaining entry `Dimitrov_2006` for `FInsm5` is cited in Section 2.2, giving **35/35** cited across the paper!)*
