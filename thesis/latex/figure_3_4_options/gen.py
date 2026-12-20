HEAD=r'''\documentclass[border=4pt]{standalone}
\usepackage{times,amsmath,amssymb,tikz}
\usetikzlibrary{arrows.meta,calc,positioning}
\definecolor{good}{HTML}{1B7F5A}\definecolor{bad}{HTML}{B23A2E}\definecolor{sel}{HTML}{1F4E9A}
\begin{document}
'''
TAIL=r'\end{document}'+'\n'
# A: screening flow
A=r'''\begin{tikzpicture}[font=\footnotesize,>={Stealth[length=2mm]},
 gate/.style={draw=black!75,rounded corners=1.5mm,fill=black!5,align=center,text width=62mm,minimum height=9mm},
 rej/.style={draw=bad!80,rounded corners=1.5mm,fill=bad!6,align=left,text width=62mm,inner sep=2mm},
 win/.style={draw=sel,line width=1.2pt,rounded corners=1.5mm,fill=sel!8,align=center,text width=62mm,inner sep=2.5mm}]
\node[gate] (s) at (0,0) {\textbf{6 candidate rules}\\ all are bid-independent};
\node[gate] (g1) at (0,-1.9) {\textbf{Test 1. Is it safe?}\\ no outcome can change};
\node[rej] (r1) at (7.6,-1.9) {\textcolor{bad}{$\times$} \textbf{Per-driver hull}: drops a route another bundle beats\\ \textcolor{bad}{$\times$} \textbf{Coarser label key}: merges labels with different futures};
\node[gate] (g2) at (0,-4.0) {\textbf{Test 2. Can it be computed?}\\ one driver at a time};
\node[rej] (r2) at (7.6,-4.0) {\textcolor{bad}{$\times$} \textbf{Non-local exact rule}: strongest, but must reason about all drivers (NP-hard)};
\node[gate] (g3) at (0,-6.1) {\textbf{Test 3. How much does it remove?}};
\node[rej,draw=black!45,fill=white] (r3) at (7.6,-6.1) {\textbf{No reduction}: nothing\\ \textbf{Same-bundle Pareto}: little};
\node[win] (w) at (0,-8.1) {\textbf{Selected: local FD-completion frontier}\\ safe, computable per driver, strong};
\draw[->] (s)--(g1); \draw[->] (g1)--node[right]{pass}(g2); \draw[->] (g2)--node[right]{pass}(g3); \draw[->] (g3)--node[right]{most}(w);
\draw[->,bad] (g1)--node[above]{fail}(r1); \draw[->,bad] (g2)--node[above]{fail}(r2); \draw[->,black!60] (g3)--node[above]{less}(r3);
\end{tikzpicture}
'''
# B: map
B=r'''\begin{tikzpicture}[font=\footnotesize,>={Stealth[length=2.2mm]},
 c/.style={draw,rounded corners=1.5mm,align=center,text width=29mm,inner sep=1.6mm,fill=white}]
\fill[good!7] (0,0) rectangle (14.4,3.4); \fill[bad!7] (0,-3.0) rectangle (14.4,0);
\draw[black!50,dashed] (0,0)--(14.4,0);
\node[anchor=north west,text=good] at (0.1,3.35) {\textbf{SAFE}: outcomes unchanged};
\node[anchor=south west,text=bad] at (0.1,-2.95) {\textbf{UNSAFE}: can change the optimum};
\draw[->,line width=0.8pt] (0,-3.0)--(14.7,-3.0);
\foreach \x/\l in {1.8/none,5.4/weak,9.0/strong,12.6/strongest} {\draw (\x,-2.93)--(\x,-3.07) node[below]{\l};}
\node at (7.2,-3.85) {Share of the route pool removed};
\node[c] at (1.8,1.5) {\textbf{No reduction}\\ keeps every route};
\node[c] at (5.4,1.5) {\textbf{Same-bundle Pareto}\\ compares routes of one bundle only};
\node[c,draw=sel,line width=1.3pt,fill=sel!9] (w) at (9.0,1.5) {\textbf{Local FD-completion frontier}\\ one driver at a time\\ \textcolor{sel}{\textbf{selected}}};
\node[c,draw=black!55,dashed] at (12.6,1.5) {\textbf{Non-local exact rule}\\ needs all drivers:\\ NP-hard};
\node[c,draw=bad] at (7.3,-1.35) {\textbf{Per-driver hull}\\ drops a route beaten by another bundle};
\node[c,draw=bad] at (10.7,-1.35) {\textbf{Coarser label key}\\ merges labels with different futures};
\end{tikzpicture}
'''
# C: card grid with pictograms
def card(x,y,title,verdict,col,text,icon,sel=False):
    lw='1.4pt' if sel else '0.6pt'
    fill='sel!7' if sel else 'white'
    return (r'\begin{scope}[shift={(%s,%s)}]'%(x,y)+'\n'
      +r'\draw[%s,line width=%s,rounded corners=2mm,fill=%s] (0,0) rectangle (4.7,4.5);'%(col,lw,fill)+'\n'
      +r'\node[anchor=north,align=center,text width=43mm] at (2.35,4.4) {\textbf{%s}};'%title+'\n'
      +r'\begin{scope}[shift={(0.9,1.7)}]'+icon+r'\end{scope}'+'\n'
      +r'\node[anchor=north,align=center,text width=43mm] at (2.35,1.55) {%s};'%text+'\n'
      +r'\node[anchor=south,text=%s] at (2.35,0.08) {\textbf{%s}};'%(col,verdict)+'\n'
      +r'\end{scope}'+'\n')
def dot(x,y,keep=True):
    return (r'\fill[sel] (%s,%s) circle (2.2pt);' if keep else r'\draw[black!55,fill=white] (%s,%s) circle (2.2pt);\draw[bad,line width=0.7pt] ($(%s,%s)+(-0.1,-0.1)$)--+(0.2,0.2);')%((x,y) if keep else (x,y,x,y))
ax=r'\draw[->,black!60] (0,0)--(2.9,0) node[right,font=\scriptsize]{km};\draw[->,black!60] (0,0)--(0,1.65) node[above,font=\scriptsize]{time};'
pts=[(0.4,1.4),(1.0,0.9),(2.1,0.35),(1.7,1.25),(2.4,0.95)]
i_none=ax+''.join(dot(*p) for p in pts)
i_par=ax+r'\draw[black!40,dashed](0.4,1.4)--(1.0,1.4)--(1.0,0.9)--(2.1,0.9)--(2.1,0.35);'+''.join(dot(x,y,n<3) for n,(x,y) in enumerate(pts))
i_hull=r'\node[draw,rounded corners,font=\scriptsize] (a) at (0.45,1.1){bundle A};\node[draw,rounded corners,font=\scriptsize] (b) at (2.45,1.1){bundle B};\draw[->,bad,line width=0.9pt](a.south) to[bend right=40] node[below,font=\scriptsize]{deletes}(b.south);\node[text=bad,font=\Large] at (1.45,1.45){!};'
i_key=r'\node[circle,draw,inner sep=1.5pt,font=\scriptsize](a) at (0.3,1.4){L1};\node[circle,draw,inner sep=1.5pt,font=\scriptsize](b) at (0.3,0.35){L2};\node[draw,rounded corners,font=\scriptsize](m) at (2.0,0.88){same key};\draw[->](a)--(m);\draw[->](b)--(m);\node[text=bad,font=\Large] at (2.95,0.9){?};'
i_non=r'\foreach \n/\x/\y in {1/0.2/1.4,2/1.5/1.6,3/2.7/1.3,4/0.6/0.3,5/2.2/0.3}{\node[circle,draw,fill=black!8,inner sep=1.2pt,font=\scriptsize](d\n) at (\x,\y){$i_\n$};}\foreach \a/\b in {1/2,2/3,1/4,4/5,5/3,2/4,2/5,1/5,3/4}{\draw[black!45](d\a)--(d\b);}'
i_fr=r'\draw[->,black!60] (0,0)--(2.9,0) node[right,font=\scriptsize]{$b$};\draw[->,black!60] (0,0)--(0,1.65) node[above,font=\scriptsize]{cost};\draw[sel,line width=0.9pt](0,0.25)--(2.7,1.55);\draw[sel,line width=0.9pt](0,0.75)--(2.7,1.0);\draw[black!45,dashed](0,1.15)--(2.7,1.65);'
C=r'\begin{tikzpicture}[font=\footnotesize]'+'\n'
C+=card(0,0,'No reduction','Safe, removes nothing','black!60','Keep every route.',i_none)
C+=card(5,0,'Same-bundle Pareto','Safe, weak','black!60','Drop a route beaten on both km and time by its own bundle.',i_par)
C+=card(10,0,'Per-driver hull','Unsafe','bad','Deletes routes by comparing different bundles.',i_hull)
C+=card(0,-4.8,'Coarser label key','Unsafe','bad','Treats labels with different futures as equal.',i_key)
C+=card(5,-4.8,'Non-local exact rule','Safe, but NP-hard','black!60','Must reason about all drivers together.',i_non)
C+=card(10,-4.8,'Local FD-completion frontier','Selected: safe and strong','sel','Keep a route only if it can win for some report $b$.',i_fr,True)
C+=r'\end{tikzpicture}'+'\n'
for n,body in (('A_screening',A),('B_map',B),('C_cards',C)):
    open(n+'.tex','w').write(HEAD+body+TAIL)
