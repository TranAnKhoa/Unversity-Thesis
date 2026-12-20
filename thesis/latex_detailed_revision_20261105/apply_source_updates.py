"""Apply focused changes to the restored 62-page thesis source.

The source in original_source_20261105 is not modified. The original
paragraphs, chapter layout and worked example are preserved except for
explicitly identified obsolete claims and replaced mathematical sections.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def save(name, text):
    (ROOT / name).write_text(text, encoding="utf-8")


def once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise ValueError("{}: expected one occurrence, found {}".format(label, n))
    return text.replace(old, new, 1)


def between(text, start, end, new, label):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("{}: markers are not unique".format(label))
    a, b = text.index(start), text.index(end)
    if a >= b:
        raise ValueError("{}: reversed markers".format(label))
    return text[:a] + new + text[b:]


main = load("main.tex")
main = once(main, r"\input{frontmatter/abstract}", r"\input{frontmatter/abstract_updated}", "abstract")
main = once(main, r"% \input{chapters/ch5_result_analysis}   % TODO: Chapter 5",
            r"\input{chapters/ch5_updated}", "chapter 5")
main = once(main, r"% \input{chapters/ch6_conclusions}       % TODO: Chapter 6",
            r"\input{chapters/ch6_updated}", "chapter 6")
save("main.tex", main)

cover = load("frontmatter/cover.tex")
cover = once(cover, "Approved by \\hrulefill\\par\n\\hfill Dean of IEM School\\par}",
             "Approved by \\hrulefill\\par\n\\hfill Dean of IEM School\\par\n"
             "\\hfill Assoc.~Prof.~Dr.~Ho Thi Thu Hoa\\par}", "dean")
save("frontmatter/cover.tex", cover)

refs = load("references.tex")
refs = once(refs,
            "Li, D., \\& Zhang, F. (2026). Auction mechanism design for order allocation\n"
            "and payment in a crowdshipping system. \\emph{Transportation Science},\n"
            "articles in advance.",
            "Li, Q., \\& Zhang, F. (2026). Auction mechanism design for order allocation\n"
            "and payment in a crowdshipping system. \\emph{Transportation Science},\n"
            "\\emph{60}(5), 765--783.", "Li-Zhang reference")
save("references.tex", refs)

ch1 = load("chapters/ch1_introduction.tex")
ch1 = between(ch1, "therefore grows as $\\Theta(n^B)$",
              "\nRemoving routes is not straightforward either.",
              r"""can have as many as $\sum_{k=1}^{B}\binom nk$ different bundles,
even before accounting for multiple route alternatives for each bundle.
For fixed $B$ this bundle count is $\Theta(n^B)$. The actual number of
feasible routes depends on the locations, time windows and driver data.
The sourced experiments report the resulting route counts by cell rather
than treating an earlier profile's driver-class ratio as a universal fact.
""", "intro pool sizes")
ch1 = once(ch1,
           "This proposal answers TQ1 in Chapter~\\ref{ch:solution};\n"
           "TQ2--TQ4 are planned for the final thesis (Section~\\ref{sec:sd-planned}).",
           "The thesis develops TQ1--TQ4 in Chapter~\\ref{ch:solution}; "
           "their assumptions and the scope of each result are stated explicitly.",
           "intro research status")
ch1 = once(ch1,
           "Can the pruning be moved inside the route enumeration so that\n"
           "fewer partial routes are explored, without losing safety?",
           "Can completed routes be tested during route generation without\n"
           "changing the resulting frontier?",
           "TQ3")
ch1 = between(ch1, "\\begin{enumerate}[leftmargin=*,itemsep=3pt]\n"
                   "\\item \\emph{The local pruning frontier}",
              "\nTwo things are \\emph{not} claimed.",
              r"""\begin{enumerate}[leftmargin=*,itemsep=3pt]
\item \emph{The local pruning frontier} (Theorem~\ref{thm:frontier}).
The FD-completion envelope gives a bid-independent reduction that preserves
the main and driver-removal values. Identical allocations and payments
additionally require compatible tie-breaking or uniqueness.
\item \emph{Minimality and the price of locality}
(Theorems~\ref{thm:minimality-detail} and~\ref{thm:pol-detail}). Under
explicit assumptions, no universally safe local rule can keep a smaller
pool on the stated abstract route-pool class. A separate Euclidean
construction shows that the frontier can contain $\Theta(n^B)$ routes
for one driver even when none is used in the constructed market.
\item \emph{Integrated frontier construction}
(Proposition~\ref{prop:inloop-detail}). The completed-route frontier can
be computed inside the route-generation loop using retained smaller-bundle
alternatives and all same-bundle Pareto alternatives. No additional
price-based partial-label rule is used in the reported C5h algorithm.
\item \emph{Payment decomposition under separability}
(Proposition~\ref{prop:decomp-detail}). With additive, unconstrained FD
prices, a removal solve can be restricted to the driver's conflict-graph
component; a shared FD capacity breaks this argument.
\item \emph{A locked computational study} of RQ1--RQ5 with source,
instance and solver provenance.
\end{enumerate}
""", "contributions")
ch1 = once(ch1,
           "R7 & Safe pruning & Any pool reduction leaves the optimal value, every counterfactual value and every payment unchanged for every admissible report profile.\\\\",
           "R7 & Safe pruning & The frontier preserves the main and counterfactual values; payments also agree when the selected allocation is compatible.\\\\",
           "R7")
ch1 = once(ch1,
           "R8 & Tractability & The complete pipeline finishes within 300 seconds per instance up to 30 orders on a single CPU thread, and route generation remains tractable for instances of 100 orders or more.\\\\",
           "R8 & Computational assessment & Measure resource use and scale on the specified instances, reporting the hardware and completed coverage.\\\\",
           "R8")
ch1 = between(ch1, "\\paragraph{Instances and data.}",
              "\n\\subsection{Main assumptions}",
              r"""\paragraph{Instances and data.} The core research-question instances are
synthetic and are generated on an $8\times8$ km plane; their locations are
not copied from the Mendeley benchmark. The sourced baseline has 120-minute
time windows, a 23-minute OD detour allowance, 4-minute service at each
stop, speed 19.2 km/h, distance coefficient $\kappa=0.45$ and
$\theta_i\sim U[18,25]$. The FD price for pickup--delivery distance $d$
is $q(d)=9.75+0.466\max\{0,d-8.05\}$. The report interval is $[18,25]$.
The separate Li--Zhang benchmark uses its own documented public-data
setting and is not the source of the core coordinates.

The RQ1 and RQ2 grid crosses target alignments
$\{0.10,0.30,0.50,0.70,0.90\}$, order counts $\{10,15,20\}$ and four
workforce mixes with 25 replications per cell, for 1,500 block records.
The remaining research questions and scale extension have different
registered coverage, stated in Chapter~5. Target alignment affects the
generated spatial and temporal distributions and is not itself a
measured overlap. The first two target levels share generator controls.

\paragraph{Instance size and tools.} The separate sourced scale study
contains 442 successful unique keys with $B\in\{3,4,5\}$ and differing
order-count ranges. The core runs used CPython 3.7.16 and CPLEX 12.10,
one solver thread, and zero requested relative and absolute MIP gaps.
Measurements and solver conclusions remain subject to numerical
tolerances and to the recorded machine and runtime conditions.
""", "scope instances")
ch1 = between(ch1, "\\item \\emph{Synthetic data.}",
              "\\item \\emph{Information structure.}",
              r"""\item \emph{Synthetic data.} Core instances are synthetic and static;
they do not reproduce Mendeley coordinates. Their generator and outside
option determine how competitive the crowd is, so results are reported
by profile, target and observed fixed-fleet share.
""", "synthetic limitation")
ch1 = between(ch1, "\\item \\emph{Scale.}",
              "\\item \\emph{Out of scope.}",
              r"""\item \emph{Scale.} Economic and scale studies cover different
pre-specified grids. Counts of label extensions are not directly elapsed
time, and scale results should not be generalized beyond the tested
bundle caps and parameter settings.
\item \emph{Implementation.} The C5h implementation integrates the
completed-route frontier test in route generation; no price-based
partial-label rule is included. Payment decomposition requires an
additive outside option without shared capacity.
""", "scale and implementation limitations")
ch1 = once(ch1, "safety theorem, payment computation, the results planned for the final\n"
           "thesis, a complete numerical example, the implementation and a comparison of",
           "safety theorem, payment computation, the further theoretical results,\n"
           "a complete numerical example, the implementation and a comparison of",
           "thesis structure")
save("chapters/ch1_introduction.tex", ch1)

ch2 = load("chapters/ch2_related_works.tex")
ch2 = once(ch2, "exactly, because working time is priced and waiting is allowed; this is why\n"
           "the rule of Section~\\ref{sec:sd-label} needs a correction.",
           "exactly, because working time is priced and waiting is allowed.\n"
           "The locked C5h method does not use this partial-label rule;\n"
           "Section~\\ref{sec:sd-label} instead treats in-loop tests of\n"
           "completed bundles.", "literature rollback")
ch2 = once(ch2,
           "Whether the frontier is also minimal over all local\n"
           "bid-independent rules is planned for the final thesis. The label rule\n"
           "shares the idea of rollback pruning with \\citet{lozano2016exact}, but must\n"
           "correct for waiting.",
           "Its minimality over the stated class of local bid-independent rules is\n"
           "established in Section~\\ref{sec:sd-pol}, subject to the stated\n"
           "assumptions and abstract-market scope. Rollback pruning motivates a\n"
           "separate line of inquiry, but is not a layer of C5h.",
           "literature planned")
save("chapters/ch2_related_works.tex", ch2)

ch3 = load("chapters/ch3_methodology.tex")
ch3 = once(ch3,
           "its cost. Table~\\ref{tab:cmp-gen} summarises the evidence.",
           "its cost. Table~\\ref{tab:cmp-gen} summarises historical development\n"
           "checks, not the sourced-profile main experiment; the figures in\n"
           "this table should be read under their original test conditions.",
           "historical generation")
ch3 = once(ch3, "Post-processing; minimality planned\\\\",
           "Completed-route frontier; minimality under stated assumptions\\\\",
           "frontier table")
ch3 = once(ch3, "FD-completion label rule & Yes & Yes (in audit) & Reaches the same frontier & Planned; saves label extensions\\\\",
           "Partial-label cost rule & Research variant & Not claimed for C5h & -- & Not part of the locked method\\\\",
           "label table")
ch3 = once(ch3,
           "\\textbf{Selected: the local FD-completion frontier $\\Pi^\\star$ as a\n"
           "post-processing step}, with the FD-completion label rule as a planned\n"
           "accelerator that reaches the same frontier.",
           "\\textbf{Selected: the local FD-completion frontier $\\Pi^\\star$},\n"
           "computed for completed bundles in the route-generation loop.\n"
           "The implementation does not apply the proposed partial-label cost rule.",
           "selected frontier")
ch3 = once(ch3,
           "Naive re-solving is exact, simple and verifiable, and on the instance sizes\n"
           "of this study its cost is small compared with route generation (at most\n"
           "0.66 seconds median per instance at $n=20$). Component decomposition is",
           "Re-solving the exact winner-removal problems is simple and verifiable.\n"
           "Its time depends on the instance and computational environment.\n"
           "Component decomposition is",
           "payment timing")
save("chapters/ch3_methodology.tex", ch3)

ch4 = load("chapters/ch4_solution_development.tex")
ch4 = once(ch4,
           "worst-case size, the label rule, payment computation, a complete small",
           "worst-case size, in-loop computation, payment computation, a complete small",
           "ch4 overview")
ch4 = between(ch4, "\\begin{table}[t]\n\\centering\n"
              "\\caption{Parameter values of the computational study}",
              "\n\\subsection{Assumptions and constraints}",
              r"""\begin{table}[t]
\centering
\caption{Parameter values of the sourced computational study}
\label{tab:params}
\small
\begin{tabular}{P{5.8cm}P{8.6cm}}
\toprule
Parameter & Sourced core value\\
\midrule
Region and travel & $8\times8$ km; Euclidean distance; 19.2 km/h\\
Order counts & 10, 15, 20 in the core grid; separate sensitivity and scale grids\\
Supply mix $(|G|,|C|)$ & $(2,2),(2,3),(3,2),(3,3)$ in the core grid\\
Bundle cap $B$ & 3 baseline; restricted $B=1,2$ and selected $B=4$ comparisons\\
Time window; service & 120 min; 4 min per stop\\
OD detour allowance & 23 min in the baseline\\
Distance coefficient & 0.45 cost units/km\\
Value of time and report domain & $\theta_i\sim U[18,25]$; $\Theta=[18,25]$\\
FD price & $9.75+0.466\max(0,d-8.05)$, distance $d$ in km\\
Alignment target & 0.10, 0.30, 0.50, 0.70, 0.90 in RQ1 and RQ2\\
Replications & 25 per RQ1/RQ2 main-grid cell; other blocks have separate designs\\
\bottomrule
\end{tabular}
\end{table}
""", "parameter table")
ch4 = between(ch4, "\\paragraph{Why one private parameter suffices.}",
              "\n\\subsection{Winner-determination model}",
              r"""\paragraph{Scope of one private parameter.} The formulation treats the
distance coefficient as public and the time-cost rate as the driver's
only private parameter. This single-parameter assumption permits the
fixed-range VCG analysis; it is a modeling restriction rather than a
claim that real drivers have no private distance-related costs. A
multi-parameter extension would need its own incentive analysis.
""", "private parameter")
ch4 = once(ch4,
           "Ties are broken deterministically and independently of reports: among\n"
           "optimal solutions the model minimises the number of orders sent to FD and\n"
           "then chooses lexicographically by route identifier.",
           "The mathematical mechanism can use a report-independent tie rule.\n"
           "The reported core implementation uses the optimum selected by CPLEX;\n"
           "it does not add a minimum-FD or lexicographic tie-breaking solve.\n"
           "Claims comparing individual payments across pools require the\n"
           "compatible allocation conditions stated below.",
           "solver tie rule")
ch4 = once(ch4, "\\section{Solution Development}\n\\label{sec:development}",
           "The next section restates the model in the manuscript's notation.\n"
           "There, $\\mathcal G=G$ and $\\mathcal D=C$; the symbols describe\n"
           "the same two driver classes.\n\n"
           "\\input{chapters/ch4_model_from_manuscript}\n\n"
           "\\section{Solution Development}\n\\label{sec:development}",
           "insert explicit manuscript model")
ch4 = once(ch4, "Theorem~\\ref{thm:frontier}, does not change any outcome.",
           "Theorem~\\ref{thm:frontier}, preserves the optimum and removal values;\n"
           "payment equality also requires the allocation conditions in\n"
           "Corollary~\\ref{cor:vcg}.", "outcome tie condition")
ch4 = once(ch4,
           "\\State publish a hash of $(R_i)_{i\\in N}$; collect one report $b_i\\in\\Theta$ per driver",
           "\\State fix the pools before collecting one report $b_i\\in\\Theta$ per driver",
           "hash publication")
ch4 = between(ch4, "\\subsection{Algorithm A: bid-independent route generation}",
              "\\subsection{The local pruning frontier}",
              "\\input{chapters/ch4_algorithm_detailed}\n\n"
              "% ---------------------------------------------------------------------\n",
              "replace outdated Algorithm A")
ch4 = between(ch4, "\\subsection{Further results planned for the final thesis}",
              "\\subsection{A small numerical solution}",
              "\\input{chapters/ch4_frontier_developments}\n\n"
              "% ---------------------------------------------------------------------\n",
              "replace planned proofs")
ch4 = once(ch4,
           "All numbers are\nillustrative; they were chosen so that every step can be checked by hand,\n"
           "and every value below was recomputed by exhaustive enumeration.",
           "All numbers are illustrative; the listed route coefficients form a\n"
           "small abstract pool rather than a fully specified spatial instance.\n"
           "The allocation and counterfactual values were independently checked\n"
           "by exhaustive enumeration of that listed pool.",
           "example scope")
ch4 = between(ch4, "\\paragraph{Step 1: route generation (Algorithm A).}",
              "\n\\begin{table}[t]\n\\centering\n"
              "\\caption{Route pool of the numerical example",
              r"""\paragraph{Step 1: illustrative route pool.} For a fully specified
physical instance, Algorithm~A would determine the feasible sequences
from the coordinates, windows and driver constraints. To make the auction
calculation inspectable without prescribing a complete road network, this
example starts from the nine public route alternatives in
Table~\ref{tab:ex-pool}. The listed distances and times are illustrative
coefficients; no claim is made that the omitted coordinates uniquely
generate this exact pool. The remaining steps solve the auction on this
explicitly stated range.
""", "example route provenance")
ch4 = once(ch4,
           "conflict graph is a single component, so the planned decomposition of",
           "conflict graph is a single component, so the decomposition of",
           "example decomposition")
ch4 = between(ch4, "The pipeline is implemented in Python~3.7.7.",
              "\n\\paragraph{Verification.}",
              r"""The core pipeline is implemented in Python 3.7. Table~\ref{tab:modules}
maps the reported components to the current code base.

\begin{table}[t]
\centering
\caption{Implementation of the core components}
\label{tab:modules}
\small
\begin{tabular}{P{3.7cm}P{6.6cm}P{4.0cm}}
\toprule
Component & Module (function) & Role\\
\midrule
Core instance generator & \texttt{hica.data.rq\_instances.make\_rq1\_instance} & Locked generation profile\\
Algorithm A & \texttt{hica.algorithm\_a.generate.generate\_routes} & C5h; integrated completed-route frontier\\
Reference Pareto pool & \texttt{hica.algorithm\_a.generate.full\_pool} & Same-bundle reference $R$\\
Winner determination & \texttt{hica.algorithm\_b.wdp.solve} & Exact CPLEX model\\
Clarke-pivot payments & \texttt{hica.algorithm\_c.vcg.vcg} & Winner-removal re-solves\\
Range audit helper & \texttt{hica.allocation\_range\_hash} & Additional bid-independence audit\\
\bottomrule
\end{tabular}
\end{table}

\paragraph{Solver settings and tie-breaking.} The sourced core used CPLEX
12.10 with one solver thread and zero requested relative and absolute MIP
gaps. The mathematical results assume exact optimization; numerical
results are subject to solver tolerances. The core implementation accepts
the CPLEX optimum and does not run a separate minimum-FD or lexicographic
tie-breaking optimization.

\paragraph{Bid independence.} The C5h generator takes public route data,
prices and the public report interval, but does not take a driver's
reported value of time. The additional range audit compares canonical
signatures across bid profiles. This audit is a diagnostic, not a claim
that a production platform has published a cryptographic commitment.
""", "implementation and tie")
ch4 = once(ch4,
           "8 & Rollback pruning transferred directly & Unsafe when waiting is priced & Corrected\\\\\n"
           "9 & Label rule with junction and absorption terms & Frontier unchanged in audit; slower in pure Python & Planned (Section~\\ref{sec:sd-label})\\\\",
           "8 & Partial-label rollback cost rule & Does not directly cover waiting and this cost model & Not used in C5h\\\\\n"
           "9 & In-loop completed-bundle frontier & Same frontier under Proposition~\\ref{prop:inloop-detail} & Adopted\\\\",
           "history rows")
ch4 = once(ch4, "10 & Component decomposition of payments & Exact under separability; fails with shared FD capacity & Planned (Section~\\ref{sec:sd-decomp})\\\\",
           "10 & Component decomposition of payments & Exact under separability; fails with shared FD capacity & Alternative (Section~\\ref{sec:sd-decomp})\\\\",
           "history decomposition")
ch4 = once(ch4,
           "Whether any other\nlocal rule can do better is the subject of the minimality result planned in\n"
           "Section~\\ref{sec:sd-pol}.",
           "The scope of whether another local rule can do better is given by\n"
           "the minimality result in Section~\\ref{sec:sd-pol}.",
           "minimality status")
ch4 = once(ch4,
           "In\nthe computational study, larger bundles reduced the share of orders sent to\n"
           "the fixed fleet from 0.897 (single-order routes) to 0.731 with $B=3$.",
           "Changes in allocation can affect total distance, but an emissions\n"
           "benefit requires direct measurement; the sourced study does not by\n"
           "itself establish an emissions reduction.",
           "emissions numbers")
ch4 = once(ch4,
           "Publishing a hash of the route pool before\n"
           "bidding lets drivers verify that the allocation range was not changed after\n"
           "the bids were seen.",
           "A public commitment to the route pool could let drivers verify that\n"
           "the allocation range was not changed after bids were seen; the reported\n"
           "experiment is an internal range audit.",
           "hash publication social")
save("chapters/ch4_solution_development.tex", ch4)

print("Focused edits applied to the restored original chapters.")
