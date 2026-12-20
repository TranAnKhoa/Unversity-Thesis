exec(open('gen.py').read().split('# A: screening flow')[0])
W,H=4.7,4.7
def card(x,y,title,icon,text,verdict,kind):
    st={'sel':r'draw=sel,line width=1.5pt,fill=sel!7','ok':r'draw=black!65,line width=0.7pt','no':r'draw=bad,line width=0.8pt,dashed','hard':r'draw=black!65,line width=0.8pt,dashed'}[kind]
    col={'sel':'sel','ok':'black','no':'bad','hard':'black'}[kind]
    return (r'\begin{scope}[shift={(%s,%s)}]'%(x,y)+'\n'
      +r'\draw[%s,rounded corners=2mm] (0,0) rectangle (%s,%s);'%(st,W,H)+'\n'
      +r'\node[anchor=north] at (2.35,4.6) {\textbf{%s}};'%title+'\n'
      +r'\begin{scope}[shift={(0.85,2.15)}]'+icon+r'\end{scope}'+'\n'
      +r'\node[anchor=north,align=center,text width=44mm] at (2.35,1.6) {%s};'%text+'\n'
      +r'\node[anchor=south,text=%s] at (2.35,0.07) {\textbf{%s}};'%(col,verdict)+'\n'
      +r'\end{scope}'+'\n')
ax=r'\draw[->,black!60] (0,0)--(2.95,0) node[right,font=\scriptsize]{km};\draw[->,black!60] (0,0)--(0,1.65) node[left,font=\scriptsize]{time};'
def dot(x,y): return r'\fill[black!75] (%s,%s) circle (2.3pt);'%(x,y)
def cross(x,y): return r'\draw[black!70,fill=white] (%s,%s) circle (2.3pt);\draw[bad,line width=0.9pt] (%s,%s)--(%s,%s) (%s,%s)--(%s,%s);'%(x,y,x-.11,y-.11,x+.11,y+.11,x-.11,y+.11,x+.11,y-.11)
pts=[(0.4,1.4),(1.0,0.9),(2.1,0.35),(1.7,1.25),(2.4,0.95)]
i_none=ax+''.join(dot(*p) for p in pts)
i_par=ax+r'\draw[black!40,dashed](0.4,1.4)--(1.0,1.4)--(1.0,0.9)--(2.1,0.9)--(2.1,0.35);'+''.join(dot(*p) for p in pts[:3])+''.join(cross(*p) for p in pts[3:])
i_hull=ax+dot(0.8,0.55)+r'\node[font=\scriptsize,anchor=north] at (0.8,0.48){orders 1,2};'+cross(2.0,1.2)+r'\node[font=\scriptsize,anchor=south] at (2.0,1.3){orders 3,4};\draw[->,bad,line width=0.8pt](0.93,0.62)--(1.83,1.11);'
i_key=r'\node[draw,rounded corners,font=\scriptsize](a) at (0.15,1.35){delivered 1};\node[draw,rounded corners,font=\scriptsize](b) at (0.15,0.25){delivered 2};\node[draw=bad,circle,inner sep=1pt,font=\scriptsize](m) at (1.6,0.8){same};\draw[->](a)--(m);\draw[->](b)--(m);\node[font=\scriptsize](c) at (2.75,1.35){\{1,3\}};\node[font=\scriptsize](d) at (2.75,0.25){\{2,3\}};\draw[->,black!55,dashed](m)--(c);\draw[->,black!55,dashed](m)--(d);'
i_non=r'\foreach \n/\x/\y in {1/0.2/1.4,2/1.5/1.65,3/2.8/1.35,4/0.65/0.2,5/2.3/0.2}{\node[circle,draw,fill=black!8,inner sep=1.2pt,font=\scriptsize](d\n) at (\x,\y){$i_\n$};}\foreach \a/\b in {1/2,2/3,1/4,4/5,5/3,2/4,2/5,1/5,3/4,1/3}{\draw[black!45](d\a)--(d\b);}'
i_fr=(r'\fill[black!6](0.2,0) rectangle (2.7,1.7);\fill[sel!25](0.794,0.845)--(1.1,1.1)--(1.8,1.35)--(2.7,1.4)--(2.7,1.15)--cycle;'
  r'\draw[->,black!60] (0,0)--(2.95,0) node[right,font=\scriptsize]{$b$};\draw[->,black!60] (0,0)--(0,1.75) node[left,font=\scriptsize]{cost};'
  r'\draw[black!75,dashed,line width=0.9pt](0.2,0.35)--(1.1,1.1)--(1.8,1.35)--(2.7,1.4);\draw[sel,line width=1.1pt](0.2,0.75)--(2.7,1.15);'
  r'\node[font=\scriptsize,anchor=south,text=black!75] at (1.7,1.36){substitute + FD};\node[font=\scriptsize,anchor=north,text=sel] at (1.95,0.98){route $r$};\node[font=\scriptsize,anchor=north] at (1.45,0){$\Theta$};')
o=r'\begin{tikzpicture}[font=\footnotesize,>={Stealth[length=1.8mm]}]'+'\n'
o+=r'\node[anchor=west,font=\small] at (0,5.45) {\textbf{Safe and local}};\draw[->,line width=0.8pt] (5.2,5.45)--node[above,font=\scriptsize]{removes more}(14.7,5.45);'+'\n'
o+=card(0,0.3,'No reduction',i_none,'Keeps every route.',r'$\checkmark$ safe, removes nothing','ok')
o+=card(5,0.3,'Same-bundle Pareto',i_par,'Compares routes of one bundle only.',r'$\checkmark$ safe, weak (used as a filter)','ok')
o+=card(10,0.3,'Local FD frontier',i_fr,'Keeps $r$ if it beats every substitute somewhere in $\\Theta$.',r'$\checkmark$ selected','sel')
o+=r'\node[anchor=west,font=\small,text=bad] at (0,-0.3) {\textbf{Rejected}};\draw[black!35] (2,-0.3)--(14.7,-0.3);'+'\n'
o+=card(0,-5.4,'Per-driver hull',i_hull,'Compares different orders without charging FD for them.',r'$\times$ unsafe','no')
o+=card(5,-5.4,'Coarser label key',i_key,'Merges labels that can end in different bundles.',r'$\times$ unsafe','no')
o+=card(10,-5.4,'Non-local exact rule',i_non,'Removes the most, but needs all drivers at once.',r'$\times$ NP-hard','hard')
o+=r'\end{tikzpicture}'+'\n'
open('D_hybrid.tex','w').write(HEAD+o+TAIL)
