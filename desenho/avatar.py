STAR="M0 -66 C 4 -12, 12 -4, 66 0 C 12 4, 4 12, 0 66 C -4 12, -12 4, -66 0 C -12 -4, -4 -12, 0 -66 Z"
# medidas do olho da Liz no canto (traço 2, íris 9, pupila 3,6 numa caixa de 64) e na abertura (traço 3,2, íris 40, numa de 248)
def avatar(pre, filtro, k=1, w=2.4, fino=1.5, hach='hachura', esboco=False, X=19.5, n=1.8):
    f=lambda v:f'{v*k:.2f}'.rstrip('0').rstrip('.')
    def c(t):   # escala um caminho
        import re; return re.sub(r'-?\d*\.?\d+',lambda m:f(float(m[0])),t)
    ARO=c("M0 -15 C 8.7 -15.2, 15.2 -8.4, 15 .2 C 14.8 8.8, 8.3 15.2, -.2 15 C -8.8 14.8, -15.2 8.3, -15 -.4 C -14.8 -8.8, -8.5 -14.8, 0 -15 Z")
    def lente(x,s):
        eb=f'<path d="{ARO}" fill="none" stroke-width="{w*.44:.2f}" opacity=".6" transform="translate({f(.55)} {f(-.7)}) rotate(6)"/>' if esboco else ''
        return f'''<g transform="translate({f(x)} 0)"><g transform="scale({s} 1)" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="{c("M13.2 -7.6 C 15.4 -9.2, 17.4 -9.5, 19.6 -9.1 L 19.3 -5")}" stroke-width="{w}"/><path class="haste" d="{c("M19.2 -5 C 19.2 -1.4, 18.6 2, 17.4 5")}" stroke-width="{fino}" opacity=".6"/></g>
  <path class="papel" d="{ARO}" transform="scale({s} 1)"/>
  <g clip-path="url(#{pre}-c)"><g class="olhar"><circle r="{f(8.4)}" style="fill:url(#{hach})" stroke-width="{fino}"/><circle class="pupila" r="{f(3.1)}"/>{f'<circle class="papel" cx="{f(-3.1)}" cy="{f(-3.3)}" r="{f(1.1)}" style="stroke:var(--m-tinta)" stroke-width="1.4"/>' if esboco else ''}</g></g>
  <g transform="scale({s} 1)" fill="none"><path d="{ARO}" stroke-width="{w}" stroke-linejoin="round"/>{eb}</g></g>'''
    ene=''.join(f'<path pathLength="1" d="{c(d)}"/>' for d in ("M-5.4 -4 C -4.7 -4.9, -3.8 -5.2, -2.8 -5","M2.8 -5 C 3.8 -5.2, 4.7 -4.9, 5.4 -4","M-2.8 4.6 L-2.8 -5 L2.8 4.6 L2.8 -5"))
    raio=f'<circle r="{f(14.6)}"/>'
    return f'''<defs><clipPath id="{pre}-c">{raio}</clipPath></defs><g class="oc" filter="url(#{filtro})">{lente(-X,-1)}{lente(X,1)}<g class="ene" fill="none" stroke-width="{n}" stroke-linecap="round" stroke-linejoin="round">{ene}</g></g>
  {''.join(f'<g class="lado" transform="translate({f(x)} 0)"><g class="segue {l}"><g class="pulsa"><g class="estrela"><path transform="scale({k*15/66:.4f})" d="{STAR}"/></g></g></g></g>' for x,l in ((-X,'esq'),(X,'dir')))}'''
def filtro(id,f,s): return f'<filter id="{id}" x="-10%" y="-20%" width="120%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="{f}" numOctaves="2" seed="3" result="r"><animate attributeName="seed" values="3;8;13" dur=".42s" repeatCount="indefinite" calcMode="discrete"/></feTurbulence><feDisplacementMap in="SourceGraphic" in2="r" scale="{s}" xChannelSelector="R" yChannelSelector="G"/></filter>'
